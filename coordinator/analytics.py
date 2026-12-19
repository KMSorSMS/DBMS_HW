"""Distributed Analytical Engine: Be-Read Aggregation & Popular-Rank Top-5 with HDFS Media."""

from __future__ import annotations

import os
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from coordinator.bulk_loader import _tsv_escape
from coordinator.cache_manager import CacheManager
from coordinator.cluster_manager import ClusterManager
from coordinator.hdfs_client import HDFSClient
from coordinator.schema import TABLE_COLUMNS


class AnalyticsEngine:
    """Computes Be-Read and Popular-Rank via Two-Phase Distributed Aggregation & fetches Top-5 media."""

    def __init__(self, cluster: ClusterManager, cache: CacheManager, hdfs: HDFSClient):
        self.cluster = cluster
        self.cache = cache
        self.hdfs = hdfs

    # ------------------------------------------------------------------
    # 1. Populate Be-Read Table (Two-Phase Distributed Aggregation)
    # ------------------------------------------------------------------

    def populate_be_read(self) -> Dict[str, Any]:
        """
        Phase 1 (Pushdown): Execute per-shard GROUP BY aid aggregation on DBMS1 & DBMS2 in parallel.
        Phase 2 (Merge): Combine partial counts and UID lists at Coordinator.
        Phase 3 (Fragment & Load): Write science -> DBMS1 & DBMS2 (replica), technology -> DBMS2 (or dbms3).
        """
        t0 = time.perf_counter()
        if not self.cluster.aid_category_map:
            self.cluster.load_routing_maps_from_db()

        read_shards = self.cluster.get_owners_for_table("user_read")
        agg_sql = """
            SELECT
                aid,
                MAX(`timestamp`) AS max_ts,
                COUNT(*) AS readNum,
                GROUP_CONCAT(uid SEPARATOR ',') AS readUidList,
                SUM(commentOrNot) AS commentNum,
                GROUP_CONCAT(CASE WHEN commentOrNot = 1 THEN uid END SEPARATOR ',') AS commentUidList,
                SUM(agreeOrNot) AS agreeNum,
                GROUP_CONCAT(CASE WHEN agreeOrNot = 1 THEN uid END SEPARATOR ',') AS agreeUidList,
                SUM(shareOrNot) AS shareNum,
                GROUP_CONCAT(CASE WHEN shareOrNot = 1 THEN uid END SEPARATOR ',') AS shareUidList
            FROM `user_read`
            GROUP BY aid
        """

        def _shard_agg(shard_id: str) -> List[Dict[str, Any]]:
            conn = self.cluster.get_connection(shard_id)
            try:
                with conn.cursor() as cur:
                    cur.execute("SET SESSION group_concat_max_len = 1048576")
                    cur.execute(agg_sql)
                    return list(cur.fetchall())
            finally:
                conn.close()

        t_agg = time.perf_counter()
        with ThreadPoolExecutor(max_workers=len(read_shards)) as pool:
            futs = [pool.submit(_shard_agg, s) for s in read_shards]
            partials = [f.result() for f in futs]
        agg_sec = round(time.perf_counter() - t_agg, 3)

        # Merge partial aggregates across shards
        t_merge = time.perf_counter()
        merged: Dict[str, Dict[str, Any]] = {}
        for rows in partials:
            for r in rows:
                aid = str(r["aid"])
                if aid not in merged:
                    merged[aid] = {
                        "aid": aid,
                        "timestamp": int(r["max_ts"] or 0),
                        "readNum": int(r["readNum"] or 0),
                        "readUids": [r["readUidList"]] if r["readUidList"] else [],
                        "commentNum": int(r["commentNum"] or 0),
                        "commentUids": [r["commentUidList"]] if r["commentUidList"] else [],
                        "agreeNum": int(r["agreeNum"] or 0),
                        "agreeUids": [r["agreeUidList"]] if r["agreeUidList"] else [],
                        "shareNum": int(r["shareNum"] or 0),
                        "shareUids": [r["shareUidList"]] if r["shareUidList"] else [],
                    }
                else:
                    m = merged[aid]
                    m["timestamp"] = max(m["timestamp"], int(r["max_ts"] or 0))
                    m["readNum"] += int(r["readNum"] or 0)
                    if r["readUidList"]:
                        m["readUids"].append(r["readUidList"])
                    m["commentNum"] += int(r["commentNum"] or 0)
                    if r["commentUidList"]:
                        m["commentUids"].append(r["commentUidList"])
                    m["agreeNum"] += int(r["agreeNum"] or 0)
                    if r["agreeUidList"]:
                        m["agreeUids"].append(r["agreeUidList"])
                    m["shareNum"] += int(r["shareNum"] or 0)
                    if r["shareUidList"]:
                        m["shareUids"].append(r["shareUidList"])

        # Include articles with zero reads so every article has a Be-Read entry
        now_ms = int(time.time() * 1000)
        for aid in self.cluster.aid_category_map.keys():
            if aid not in merged:
                merged[aid] = {
                    "aid": aid,
                    "timestamp": now_ms,
                    "readNum": 0,
                    "readUids": [],
                    "commentNum": 0,
                    "commentUids": [],
                    "agreeNum": 0,
                    "agreeUids": [],
                    "shareNum": 0,
                    "shareUids": [],
                }
        merge_sec = round(time.perf_counter() - t_merge, 3)

        # Fragment & bulk load Be-Read (science -> DBMS1 & DBMS2, technology -> DBMS2/DBMS3)
        t_load = time.perf_counter()
        sci_shards = self.cluster.get_owners_for_fragment("beread_science")
        tech_shards = self.cluster.get_owners_for_fragment("beread_technology")
        all_target_shards = list(dict.fromkeys(sci_shards + tech_shards))

        for s in all_target_shards:
            self.cluster.execute_on_shard(s, "TRUNCATE TABLE `be_read`", fetch=False)

        tmp_files: Dict[str, str] = {}
        handles: Dict[str, Any] = {}
        shard_counts: Dict[str, int] = {s: 0 for s in all_target_shards}
        for s in all_target_shards:
            fd, path = tempfile.mkstemp(prefix=f"ddb_beread_{s}_", suffix=".tsv")
            os.close(fd)
            tmp_files[s] = path
            handles[s] = open(path, "w", encoding="utf-8", buffering=1024 * 1024)

        sci_cnt = 0
        tech_cnt = 0
        try:
            for aid, m in merged.items():
                cat = self.cluster.aid_category_map.get(aid, "technology")
                targets = sci_shards if cat == "science" else tech_shards
                if cat == "science":
                    sci_cnt += 1
                else:
                    tech_cnt += 1
                row = (
                    f"br{aid}",
                    m["timestamp"],
                    aid,
                    m["readNum"],
                    ",".join(m["readUids"]),
                    m["commentNum"],
                    ",".join(m["commentUids"]),
                    m["agreeNum"],
                    ",".join(m["agreeUids"]),
                    m["shareNum"],
                    ",".join(m["shareUids"]),
                )
                line = "\t".join(_tsv_escape(v) for v in row) + "\n"
                for s in targets:
                    handles[s].write(line)
                    shard_counts[s] += 1
            for h in handles.values():
                h.close()

            cols = ", ".join(f"`{c}`" for c in TABLE_COLUMNS["be_read"])

            def _load_one(s: str, path: str) -> None:
                conn = self.cluster.get_connection(s)
                try:
                    with conn.cursor() as cur:
                        cur.execute(
                            f"""
                            LOAD DATA LOCAL INFILE %s
                            REPLACE INTO TABLE `be_read`
                            CHARACTER SET utf8mb4
                            FIELDS TERMINATED BY '\t'
                            LINES TERMINATED BY '\n'
                            ({cols})
                            """,
                            (path,),
                        )
                finally:
                    conn.close()

            with ThreadPoolExecutor(max_workers=len(all_target_shards)) as pool:
                futs = [pool.submit(_load_one, s, tmp_files[s]) for s in all_target_shards]
                for f in futs:
                    f.result()
        finally:
            for h in handles.values():
                if not h.closed:
                    h.close()
            for p in tmp_files.values():
                if os.path.exists(p):
                    os.remove(p)

        load_sec = round(time.perf_counter() - t_load, 3)
        self.cache.invalidate_tables(["be_read"])
        total_sec = round(time.perf_counter() - t0, 3)
        return {
            "total_articles_aggregated": len(merged),
            "science_replicated": sci_cnt,
            "technology_count": tech_cnt,
            "shard_row_counts": shard_counts,
            "timing_sec": {
                "shard_pushdown_agg": agg_sec,
                "coordinator_merge": merge_sec,
                "sharded_bulk_write": load_sec,
                "total": total_sec,
            },
        }

    # ------------------------------------------------------------------
    # 2. Populate Popular-Rank Table (daily -> DBMS1, weekly/monthly -> DBMS2)
    # ------------------------------------------------------------------

    def populate_popular_rank(self) -> Dict[str, Any]:
        """
        Compute daily, weekly, and monthly Top-5 popular articles via parallel per-shard SQL aggregation.
        Fragmentation: daily -> popular_daily owners (DBMS1), weekly & monthly -> DBMS2 (or DBMS3).
        """
        t0 = time.perf_counter()
        read_shards = self.cluster.get_owners_for_table("user_read")

        # Push temporal bucketing + partial read counts down to each MySQL shard
        queries = {
            "daily": """
                SELECT
                    DATE_FORMAT(FROM_UNIXTIME(`timestamp` / 1000), '%%Y-%%m-%%d') AS bucket,
                    MIN(`timestamp`) AS min_ts,
                    aid,
                    COUNT(*) AS cnt,
                    SUM(agreeOrNot) AS agrees
                FROM `user_read`
                GROUP BY bucket, aid
            """,
            "weekly": """
                SELECT
                    DATE_FORMAT(FROM_UNIXTIME(`timestamp` / 1000), '%%x-W%%v') AS bucket,
                    MIN(`timestamp`) AS min_ts,
                    aid,
                    COUNT(*) AS cnt,
                    SUM(agreeOrNot) AS agrees
                FROM `user_read`
                GROUP BY bucket, aid
            """,
            "monthly": """
                SELECT
                    DATE_FORMAT(FROM_UNIXTIME(`timestamp` / 1000), '%%Y-%%m') AS bucket,
                    MIN(`timestamp`) AS min_ts,
                    aid,
                    COUNT(*) AS cnt,
                    SUM(agreeOrNot) AS agrees
                FROM `user_read`
                GROUP BY bucket, aid
            """,
        }

        def _run_bucket_query(shard_id: str, gran: str) -> Tuple[str, List[Dict[str, Any]]]:
            rows = self.cluster.execute_on_shard(shard_id, queries[gran])
            return gran, rows

        with ThreadPoolExecutor(max_workers=len(read_shards) * 3) as pool:
            futs = [
                pool.submit(_run_bucket_query, s, gran)
                for s in read_shards
                for gran in ("daily", "weekly", "monthly")
            ]
            # gran -> bucket -> aid -> [cnt, agrees, min_ts]
            merged: Dict[str, Dict[str, Dict[str, List[int]]]] = {
                "daily": defaultdict(dict),
                "weekly": defaultdict(dict),
                "monthly": defaultdict(dict),
            }
            bucket_ts: Dict[str, Dict[str, int]] = {
                "daily": {},
                "weekly": {},
                "monthly": {},
            }
            for fut in futs:
                gran, rows = fut.result()
                for r in rows:
                    b = str(r["bucket"])
                    aid = str(r["aid"])
                    cnt = int(r["cnt"])
                    agrees = int(r["agrees"] or 0)
                    ts = int(r["min_ts"] or 0)
                    if b not in bucket_ts[gran] or ts < bucket_ts[gran][b]:
                        bucket_ts[gran][b] = ts
                    cur_val = merged[gran][b].get(aid)
                    if cur_val is None:
                        merged[gran][b][aid] = [cnt, agrees]
                    else:
                        cur_val[0] += cnt
                        cur_val[1] += agrees

        # Truncate popular_rank on all shards owning it
        for s in self.cluster.get_owners_for_table("popular_rank"):
            self.cluster.execute_on_shard(s, "TRUNCATE TABLE `popular_rank`", fetch=False)

        insert_sql = (
            "REPLACE INTO `popular_rank` (`id`, `timestamp`, `temporalGranularity`, `articleAidList`) "
            "VALUES (%s, %s, %s, %s)"
        )

        counts_by_gran: Dict[str, int] = {}
        frag_map = {
            "daily": "popular_daily",
            "weekly": "popular_weekly",
            "monthly": "popular_monthly",
        }
        for gran in ("daily", "weekly", "monthly"):
            records: List[Tuple[Any, ...]] = []
            for b in sorted(merged[gran].keys()):
                top5 = sorted(
                    merged[gran][b].items(),
                    key=lambda kv: (-kv[1][0], -kv[1][1], int(kv[0]) if kv[0].isdigit() else 0),
                )[:5]
                aid_list = ",".join(aid for aid, _ in top5)
                rec_id = f"pr_{gran[0]}_{b}"
                records.append((rec_id, bucket_ts[gran][b], gran, aid_list))
            owners = self.cluster.get_owners_for_fragment(frag_map[gran])
            for s in owners:
                self.cluster.executemany_on_shard(s, insert_sql, records)
            counts_by_gran[gran] = len(records)

        self.cache.invalidate_tables(["popular_rank"])
        return {
            "granularity_buckets": counts_by_gran,
            "total_rank_records": sum(counts_by_gran.values()),
            "routing": {
                gran: self.cluster.get_owners_for_fragment(frag_map[gran])
                for gran in ("daily", "weekly", "monthly")
            },
            "elapsed_sec": round(time.perf_counter() - t0, 3),
        }

    # ------------------------------------------------------------------
    # 3. Query Top-5 Popular Articles + Join Be-Read & Article + HDFS Media
    # ------------------------------------------------------------------

    def list_time_buckets(self, granularity: str) -> List[Dict[str, Any]]:
        gran = granularity.strip().lower()
        frag_id = f"popular_{gran}"
        shard = self.cluster.get_owners_for_fragment(frag_id)[0]
        rows = self.cluster.execute_on_shard(
            shard,
            "SELECT id, `timestamp`, articleAidList FROM `popular_rank` WHERE temporalGranularity = %s ORDER BY `timestamp` DESC",
            (gran,),
        )
        # Find which articles have videos so the UI can highlight video-bearing buckets
        vid_aids: set[str] = set()
        for s in self.cluster.get_owners_for_table("article"):
            for vr in self.cluster.execute_on_shard(s, "SELECT aid FROM `article` WHERE video IS NOT NULL AND video != ''"):
                vid_aids.add(str(vr["aid"]))

        out = []
        for r in rows:
            aids = [a.strip() for a in (r["articleAidList"] or "").split(",") if a.strip()]
            v_in_bucket = [a for a in aids if a in vid_aids]
            out.append(
                {
                    "id": r["id"],
                    "bucket": r["id"].split("_", 2)[-1],
                    "timestamp": r["timestamp"],
                    "date_utc": datetime.fromtimestamp(int(r["timestamp"]) / 1000, tz=timezone.utc).strftime("%Y-%m-%d"),
                    "articleAidList": r["articleAidList"],
                    "has_video": len(v_in_bucket) > 0,
                    "video_aids": v_in_bucket,
                }
            )
        return out

    def get_top_video_articles(self, limit: int = 5) -> Dict[str, Any]:
        """Return the top-read articles that include HDFS video streams, joined with Be-Read."""
        t0 = time.perf_counter()
        sci_owner = self.cluster.get_owners_for_fragment("article_science")[0]
        tech_owner = self.cluster.get_owners_for_fragment("article_technology")[0]
        join_shards = list(dict.fromkeys([sci_owner, tech_owner]))
        sql = """
            SELECT
                a.aid, a.id, a.title, a.category, a.abstract, a.articleTags,
                a.authors, a.language, a.text, a.image, a.video,
                b.readNum, b.commentNum, b.agreeNum, b.shareNum
            FROM `article` a
            LEFT JOIN `be_read` b ON a.aid = b.aid
            WHERE a.video IS NOT NULL AND a.video != ''
            ORDER BY b.readNum DESC
            LIMIT %s
        """
        rows_by_aid: Dict[str, Dict[str, Any]] = {}
        for s in join_shards:
            for r in self.cluster.execute_on_shard(s, sql, (limit * 2,)):
                r["source_shard"] = s
                rows_by_aid[str(r["aid"])] = r
        top_rows = sorted(rows_by_aid.values(), key=lambda r: int(r.get("readNum") or 0), reverse=True)[:limit]

        articles_out = []
        for rank_idx, rec in enumerate(top_rows, start=1):
            aid = str(rec["aid"])
            images = [img.strip() for img in (rec.get("image") or "").split(",") if img.strip()]
            video_file = (rec.get("video") or "").strip()
            text_file = (rec.get("text") or "").strip()
            text_content = ""
            storage_source = "hdfs"
            if text_file:
                try:
                    raw_bytes, storage_source = self.hdfs.read_article_file(aid, text_file)
                    text_content = raw_bytes.decode("utf-8", errors="replace")
                except Exception as exc:
                    text_content = f"[Unable to read {text_file}: {exc}]"
            articles_out.append(
                {
                    "rank": rank_idx,
                    "aid": aid,
                    "title": rec["title"],
                    "category": rec["category"],
                    "abstract": rec["abstract"],
                    "authors": rec["authors"],
                    "language": rec["language"],
                    "articleTags": rec["articleTags"],
                    "source_shard": rec["source_shard"],
                    "stats": {
                        "readNum": int(rec.get("readNum") or 0),
                        "agreeNum": int(rec.get("agreeNum") or 0),
                        "commentNum": int(rec.get("commentNum") or 0),
                        "shareNum": int(rec.get("shareNum") or 0),
                    },
                    "media": {
                        "storage_source": storage_source,
                        "text_file": text_file,
                        "text_content": text_content[:1500],
                        "images": [{"filename": img, "url": f"/api/media/article/{aid}/{img}"} for img in images],
                        "video": {
                            "filename": video_file,
                            "url": f"/api/media/article/{aid}/{video_file}?stream=mp4",
                            "raw_url": f"/api/media/article/{aid}/{video_file}?stream=raw",
                        },
                    },
                }
            )
        return {
            "granularity": "video_featured",
            "popular_rank_shard": "all_article_shards",
            "join_shards": join_shards,
            "cache_hit": False,
            "articles": articles_out,
            "timing_ms": {"db_join_ms": 0.0, "hdfs_fetch_ms": 0.0, "total_ms": round((time.perf_counter() - t0) * 1000, 2)},
        }

    def get_top5_popular_articles(
        self,
        granularity: str = "daily",
        bucket_id: Optional[str] = None,
        include_text_preview: bool = True,
        enable_cache: bool = True,
    ) -> Dict[str, Any]:
        """
        End-to-end Requirement #4:
        1) Prune Popular-Rank to exact shard (daily->DBMS1, weekly/monthly->DBMS2)
        2) Join Be-Read & Article across owning shards
        3) Retrieve unstructured article text/image/video metadata & content from Hadoop HDFS
        """
        t0 = time.perf_counter()
        gran = granularity.strip().lower()
        if gran not in ("daily", "weekly", "monthly"):
            raise ValueError("granularity must be one of: daily, weekly, monthly")

        cache_key = f"top5:{gran}:{bucket_id or 'latest'}:{include_text_preview}"
        if enable_cache:
            cached = self.cache.get("popular", cache_key, ["popular_rank", "be_read", "article"])
            if cached is not None:
                cached["cache_hit"] = True
                cached["timing_ms"]["total_ms"] = round((time.perf_counter() - t0) * 1000, 2)
                return cached

        frag_id = f"popular_{gran}"
        pop_shard = self.cluster.get_owners_for_fragment(frag_id)[0]

        t_db = time.perf_counter()
        if bucket_id:
            pop_rows = self.cluster.execute_on_shard(
                pop_shard,
                "SELECT * FROM `popular_rank` WHERE temporalGranularity = %s AND (id = %s OR id LIKE %s) LIMIT 1",
                (gran, bucket_id, f"%_{bucket_id}"),
            )
        else:
            pop_rows = self.cluster.execute_on_shard(
                pop_shard,
                "SELECT * FROM `popular_rank` WHERE temporalGranularity = %s ORDER BY `timestamp` DESC LIMIT 1",
                (gran,),
            )

        if not pop_rows:
            return {
                "granularity": gran,
                "error": "No Popular-Rank records found. Run populate_popular_rank first.",
                "articles": [],
            }

        pop_rec = pop_rows[0]
        aids = [a.strip() for a in pop_rec["articleAidList"].split(",") if a.strip()][:5]
        ph = ",".join(["%s"] * len(aids))

        # Join Article + Be-Read on shards that hold them (avoid duplicate scans using fragment owners)
        article_shards = self.cluster.get_owners_for_table("article")
        # Prefer DBMS2 if it owns both science & technology; otherwise scatter to distinct fragment owners
        sci_owner = self.cluster.get_owners_for_fragment("article_science")[0]
        tech_owner = self.cluster.get_owners_for_fragment("article_technology")[0]
        join_shards = list(dict.fromkeys([sci_owner, tech_owner]))

        join_sql = f"""
            SELECT
                a.aid, a.id, a.title, a.category, a.abstract, a.articleTags,
                a.authors, a.language, a.text, a.image, a.video,
                b.readNum, b.commentNum, b.agreeNum, b.shareNum
            FROM `article` a
            LEFT JOIN `be_read` b ON a.aid = b.aid
            WHERE a.aid IN ({ph})
        """
        joined_by_aid: Dict[str, Dict[str, Any]] = {}
        with ThreadPoolExecutor(max_workers=len(join_shards)) as pool:
            futs = {s: pool.submit(self.cluster.execute_on_shard, s, join_sql, tuple(aids)) for s in join_shards}
            for s, fut in futs.items():
                for r in fut.result():
                    r["source_shard"] = s
                    joined_by_aid[str(r["aid"])] = r
        db_ms = round((time.perf_counter() - t_db) * 1000, 2)

        # Fetch unstructured text & construct media links from HDFS
        t_hdfs = time.perf_counter()
        articles_out: List[Dict[str, Any]] = []
        for rank_idx, aid in enumerate(aids, start=1):
            rec = joined_by_aid.get(aid)
            if not rec:
                continue
            images = [img.strip() for img in (rec.get("image") or "").split(",") if img.strip()]
            video_file = (rec.get("video") or "").strip()
            text_file = (rec.get("text") or "").strip()

            text_content = ""
            storage_source = "hdfs"
            if include_text_preview and text_file:
                try:
                    raw_bytes, storage_source = self.hdfs.read_article_file(aid, text_file)
                    text_content = raw_bytes.decode("utf-8", errors="replace")
                except Exception as exc:
                    text_content = f"[Unable to read {text_file}: {exc}]"
                    storage_source = "unavailable"

            articles_out.append(
                {
                    "rank": rank_idx,
                    "aid": aid,
                    "title": rec["title"],
                    "category": rec["category"],
                    "abstract": rec["abstract"],
                    "authors": rec["authors"],
                    "language": rec["language"],
                    "articleTags": rec["articleTags"],
                    "source_shard": rec["source_shard"],
                    "stats": {
                        "readNum": int(rec.get("readNum") or 0),
                        "agreeNum": int(rec.get("agreeNum") or 0),
                        "commentNum": int(rec.get("commentNum") or 0),
                        "shareNum": int(rec.get("shareNum") or 0),
                    },
                    "media": {
                        "storage_source": storage_source,
                        "text_file": text_file,
                        "text_content": text_content[:1500],
                        "images": [
                            {"filename": img, "url": f"/api/media/article/{aid}/{img}"}
                            for img in images
                        ],
                        "video": (
                            {
                                "filename": video_file,
                                "url": f"/api/media/article/{aid}/{video_file}?stream=mp4",
                                "raw_url": f"/api/media/article/{aid}/{video_file}?stream=raw",
                            }
                            if video_file
                            else None
                        ),
                    },
                }
            )
        hdfs_ms = round((time.perf_counter() - t_hdfs) * 1000, 2)

        resp = {
            "granularity": gran,
            "rank_record_id": pop_rec["id"],
            "bucket": pop_rec["id"].split("_", 2)[-1],
            "timestamp": pop_rec["timestamp"],
            "popular_rank_shard": pop_shard,
            "join_shards": join_shards,
            "cache_hit": False,
            "articles": articles_out,
            "timing_ms": {
                "db_join_ms": db_ms,
                "hdfs_fetch_ms": hdfs_ms,
                "total_ms": round((time.perf_counter() - t0) * 1000, 2),
            },
        }
        if enable_cache:
            self.cache.set("popular", cache_key, ["popular_rank", "be_read", "article"], resp, ttl=300)
        return resp
