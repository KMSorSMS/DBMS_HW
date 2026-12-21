"""High-Speed Sharded Bulk Loader (LOAD DATA LOCAL INFILE + Parallel HDFS Upload)."""

from __future__ import annotations

import json
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Tuple

from coordinator.cache_manager import CacheManager
from coordinator.cluster_manager import ClusterManager
from coordinator.config import DATA_DIR, normalize_region
from coordinator.hdfs_client import HDFSClient
from coordinator.schema import TABLE_COLUMNS


def _tsv_escape(val: Any) -> str:
    if val is None:
        return "\\N"
    s = str(val)
    return s.replace("\\", "\\\\").replace("\t", " ").replace("\n", " ").replace("\r", " ")


class BulkLoader:
    """Loads User, Article, and Read tables with strict fragmentation & replica allocation."""

    def __init__(self, cluster: ClusterManager, cache: CacheManager, hdfs: HDFSClient):
        self.cluster = cluster
        self.cache = cache
        self.hdfs = hdfs

    def _load_tsv_to_shard(self, shard_id: str, table: str, tsv_path: str) -> Dict[str, Any]:
        t0 = time.perf_counter()
        cols = ", ".join(f"`{c}`" for c in TABLE_COLUMNS[table])
        conn = self.cluster.get_connection(shard_id)
        try:
            with conn.cursor() as cur:
                cur.execute("SET FOREIGN_KEY_CHECKS = 0")
                cur.execute("SET UNIQUE_CHECKS = 0")
                cur.execute(
                    f"""
                    LOAD DATA LOCAL INFILE %s
                    REPLACE INTO TABLE `{table}`
                    CHARACTER SET utf8mb4
                    FIELDS TERMINATED BY '\t'
                    LINES TERMINATED BY '\n'
                    ({cols})
                    """,
                    (tsv_path,),
                )
                rowcount = cur.rowcount
                cur.execute("SET UNIQUE_CHECKS = 1")
                cur.execute("SET FOREIGN_KEY_CHECKS = 1")
        finally:
            conn.close()
        return {
            "shard": shard_id,
            "rows_loaded": rowcount,
            "elapsed_sec": round(time.perf_counter() - t0, 3),
        }

    def _truncate_table_all_shards(self, table: str) -> None:
        for shard in self.cluster.get_owners_for_table(table):
            self.cluster.execute_on_shard(shard, f"TRUNCATE TABLE `{table}`", fetch=False)

    def load_users(
        self,
        data_dir: str = DATA_DIR,
        truncate: bool = True,
        method: str = "load_data",
    ) -> Dict[str, Any]:
        """Bulk load User table: Beijing -> user_beijing owners, Hong Kong -> user_hongkong owners."""
        t0 = time.perf_counter()
        user_file = os.path.join(data_dir, "user.dat")
        if truncate:
            self._truncate_table_all_shards("user")
            self.cluster.uid_region_map.clear()

        bj_shards = self.cluster.get_owners_for_fragment("user_beijing")
        hk_shards = self.cluster.get_owners_for_fragment("user_hongkong")
        cols = TABLE_COLUMNS["user"]

        shard_rows: Dict[str, List[Tuple[Any, ...]]] = {}
        for s in set(bj_shards + hk_shards):
            shard_rows[s] = []

        total = 0
        bj_cnt = 0
        hk_cnt = 0
        with open(user_file, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                region = normalize_region(rec["region"])
                rec["region"] = region
                self.cluster.uid_region_map[str(rec["uid"])] = region
                row = tuple(rec[c] for c in cols)
                targets = bj_shards if region == "Beijing" else hk_shards
                if region == "Beijing":
                    bj_cnt += 1
                else:
                    hk_cnt += 1
                for s in targets:
                    shard_rows[s].append(row)
                total += 1

        shard_stats = self._write_partitioned("user", shard_rows, method=method)
        self.cache.invalidate_tables(["user"])
        elapsed = round(time.perf_counter() - t0, 3)
        return {
            "table": "user",
            "method": method,
            "total_records": total,
            "beijing_records": bj_cnt,
            "hongkong_records": hk_cnt,
            "shards": shard_stats,
            "elapsed_sec": elapsed,
            "rows_per_sec": round(total / elapsed, 1) if elapsed > 0 else 0,
        }

    def load_articles(
        self,
        data_dir: str = DATA_DIR,
        truncate: bool = True,
        method: str = "load_data",
    ) -> Dict[str, Any]:
        """Bulk load Article table: science -> DBMS1 & DBMS2 (replica), technology -> DBMS2."""
        t0 = time.perf_counter()
        article_file = os.path.join(data_dir, "article.dat")
        if truncate:
            self._truncate_table_all_shards("article")
            self.cluster.aid_category_map.clear()

        sci_shards = self.cluster.get_owners_for_fragment("article_science")
        tech_shards = self.cluster.get_owners_for_fragment("article_technology")
        cols = TABLE_COLUMNS["article"]

        shard_rows: Dict[str, List[Tuple[Any, ...]]] = {}
        for s in set(sci_shards + tech_shards):
            shard_rows[s] = []

        total = 0
        sci_cnt = 0
        tech_cnt = 0
        with open(article_file, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                cat = rec["category"].strip().lower()
                rec["category"] = cat
                self.cluster.aid_category_map[str(rec["aid"])] = cat
                row = tuple(rec[c] for c in cols)
                targets = sci_shards if cat == "science" else tech_shards
                if cat == "science":
                    sci_cnt += 1
                else:
                    tech_cnt += 1
                for s in targets:
                    shard_rows[s].append(row)
                total += 1

        shard_stats = self._write_partitioned("article", shard_rows, method=method)
        self.cache.invalidate_tables(["article"])
        elapsed = round(time.perf_counter() - t0, 3)
        return {
            "table": "article",
            "method": method,
            "total_records": total,
            "science_records_replicated": sci_cnt,
            "technology_records": tech_cnt,
            "shards": shard_stats,
            "elapsed_sec": elapsed,
            "rows_per_sec": round(total / elapsed, 1) if elapsed > 0 else 0,
        }

    def load_reads(
        self,
        data_dir: str = DATA_DIR,
        truncate: bool = True,
        method: str = "load_data",
        limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Bulk load Read table derived from User fragmentation (uid -> region, no replica)."""
        t0 = time.perf_counter()
        if not self.cluster.uid_region_map:
            self.cluster.load_routing_maps_from_db()

        read_file = os.path.join(data_dir, "read.dat")
        if truncate:
            self._truncate_table_all_shards("user_read")

        bj_shards = self.cluster.get_owners_for_fragment("read_beijing")
        hk_shards = self.cluster.get_owners_for_fragment("read_hongkong")
        cols = TABLE_COLUMNS["user_read"]
        uid_map = self.cluster.uid_region_map

        total = 0
        bj_cnt = 0
        hk_cnt = 0

        if method == "load_data":
            # Stream directly into per-shard temporary TSV files to keep RAM low & throughput high
            tmp_files: Dict[str, str] = {}
            handles: Dict[str, Any] = {}
            for s in set(bj_shards + hk_shards):
                fd, path = tempfile.mkstemp(prefix=f"ddb_read_{s}_", suffix=".tsv")
                os.close(fd)
                tmp_files[s] = path
                handles[s] = open(path, "w", encoding="utf-8", buffering=1024 * 1024)
            try:
                with open(read_file, "r", encoding="utf-8") as f:
                    for line in f:
                        if limit is not None and total >= limit:
                            break
                        if not line.strip():
                            continue
                        rec = json.loads(line)
                        region = uid_map.get(str(rec["uid"]), "Beijing")
                        targets = bj_shards if region == "Beijing" else hk_shards
                        if region == "Beijing":
                            bj_cnt += 1
                        else:
                            hk_cnt += 1
                        tsv_line = "\t".join(_tsv_escape(rec[c]) for c in cols) + "\n"
                        for s in targets:
                            handles[s].write(tsv_line)
                        total += 1
                for h in handles.values():
                    h.close()

                with ThreadPoolExecutor(max_workers=len(tmp_files)) as pool:
                    futs = {
                        s: pool.submit(self._load_tsv_to_shard, s, "user_read", p)
                        for s, p in tmp_files.items()
                    }
                    shard_stats = {s: fut.result() for s, fut in futs.items()}
            finally:
                for h in handles.values():
                    if not h.closed:
                        h.close()
                for p in tmp_files.values():
                    if os.path.exists(p):
                        os.remove(p)
        else:
            # Batched INSERT baseline (for scientific benchmark comparison)
            shard_rows: Dict[str, List[Tuple[Any, ...]]] = {s: [] for s in set(bj_shards + hk_shards)}
            with open(read_file, "r", encoding="utf-8") as f:
                for line in f:
                    if limit is not None and total >= limit:
                        break
                    if not line.strip():
                        continue
                    rec = json.loads(line)
                    region = uid_map.get(str(rec["uid"]), "Beijing")
                    targets = bj_shards if region == "Beijing" else hk_shards
                    if region == "Beijing":
                        bj_cnt += 1
                    else:
                        hk_cnt += 1
                    row = tuple(rec[c] for c in cols)
                    for s in targets:
                        shard_rows[s].append(row)
                    total += 1
            shard_stats = self._write_partitioned("user_read", shard_rows, method="batched_insert")

        self.cache.invalidate_tables(["user_read"])
        elapsed = round(time.perf_counter() - t0, 3)
        return {
            "table": "user_read",
            "method": method,
            "total_records": total,
            "beijing_records": bj_cnt,
            "hongkong_records": hk_cnt,
            "shards": shard_stats,
            "elapsed_sec": elapsed,
            "rows_per_sec": round(total / elapsed, 1) if elapsed > 0 else 0,
        }

    def _write_partitioned(
        self,
        table: str,
        shard_rows: Dict[str, List[Tuple[Any, ...]]],
        method: str = "load_data",
    ) -> Dict[str, Any]:
        cols = TABLE_COLUMNS[table]
        if method == "load_data":
            tmp_files: Dict[str, str] = {}
            try:
                for s, rows in shard_rows.items():
                    fd, path = tempfile.mkstemp(prefix=f"ddb_{table}_{s}_", suffix=".tsv")
                    os.close(fd)
                    tmp_files[s] = path
                    with open(path, "w", encoding="utf-8", buffering=1024 * 1024) as f:
                        for row in rows:
                            f.write("\t".join(_tsv_escape(v) for v in row) + "\n")
                with ThreadPoolExecutor(max_workers=max(1, len(tmp_files))) as pool:
                    futs = {
                        s: pool.submit(self._load_tsv_to_shard, s, table, p)
                        for s, p in tmp_files.items()
                    }
                    return {s: fut.result() for s, fut in futs.items()}
            finally:
                for p in tmp_files.values():
                    if os.path.exists(p):
                        os.remove(p)
        else:
            col_list = ", ".join(f"`{c}`" for c in cols)
            ph = ", ".join(["%s"] * len(cols))
            sql = f"REPLACE INTO `{table}` ({col_list}) VALUES ({ph})"

            def _batch_worker(s: str, rows: List[Tuple[Any, ...]]) -> Dict[str, Any]:
                t0 = time.perf_counter()
                batch_size = 2000
                loaded = 0
                for i in range(0, len(rows), batch_size):
                    self.cluster.executemany_on_shard(s, sql, rows[i : i + batch_size])
                    loaded += len(rows[i : i + batch_size])
                return {"shard": s, "rows_loaded": loaded, "elapsed_sec": round(time.perf_counter() - t0, 3)}

            with ThreadPoolExecutor(max_workers=max(1, len(shard_rows))) as pool:
                futs = {s: pool.submit(_batch_worker, s, rows) for s, rows in shard_rows.items()}
                return {s: fut.result() for s, fut in futs.items()}

    def bulk_load_all(
        self,
        data_dir: str = DATA_DIR,
        method: str = "load_data",
        upload_hdfs: bool = False,
        hdfs_limit_articles: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Full pipeline: load User -> Article -> Read (and optionally upload unstructured files to HDFS)."""
        t0 = time.perf_counter()
        res_u = self.load_users(data_dir=data_dir, truncate=True, method=method)
        res_a = self.load_articles(data_dir=data_dir, truncate=True, method=method)
        res_r = self.load_reads(data_dir=data_dir, truncate=True, method=method)
        result: Dict[str, Any] = {
            "user": res_u,
            "article": res_a,
            "user_read": res_r,
            "structured_total_sec": round(time.perf_counter() - t0, 3),
        }
        if upload_hdfs:
            articles_dir = os.path.join(data_dir, "articles")
            result["hdfs_upload"] = self.hdfs.upload_articles_directory(
                articles_dir=articles_dir,
                max_workers=24,
                limit_articles=hdfs_limit_articles,
                include_videos=True,
            )
        result["total_sec"] = round(time.perf_counter() - t0, 3)
        return result
