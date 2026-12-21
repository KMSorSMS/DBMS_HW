"""Hadoop HDFS WebHDFS Client & JMX Telemetry Collector."""

from __future__ import annotations

import json
import logging
import re
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, Iterator, List, Optional, Tuple

import requests
from requests.adapters import HTTPAdapter

from coordinator.config import DATA_DIR, HDFS_BASE_DIR, HDFS_URL, HDFS_USER


class HDFSClient:
    """Thread-safe WebHDFS client supporting parallel uploads, streaming reads, and JMX monitoring."""

    def __init__(self, base_url: str = HDFS_URL, user: str = HDFS_USER, base_dir: str = HDFS_BASE_DIR):
        self.base_url = base_url.rstrip("/")
        self.user = user
        self.base_dir = base_dir.rstrip("/")
        self.allow_local = os.getenv("DDB_ALLOW_LOCAL_MEDIA", "0") == "1"
        self.session = requests.Session()
        adapter = HTTPAdapter(pool_connections=64, pool_maxsize=64)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def _webhdfs_url(self, hdfs_path: str) -> str:
        clean = "/" + hdfs_path.lstrip("/")
        return f"{self.base_url}/webhdfs/v1{clean}"

    def mkdirs(self, hdfs_path: str) -> bool:
        try:
            resp = self.session.put(
                self._webhdfs_url(hdfs_path),
                params={"op": "MKDIRS", "user.name": self.user},
                timeout=10,
            )
            return resp.status_code == 200 and resp.json().get("boolean", False)
        except Exception:
            return False

    def exists(self, hdfs_path: str) -> bool:
        try:
            resp = self.session.get(
                self._webhdfs_url(hdfs_path),
                params={"op": "GETFILESTATUS", "user.name": self.user},
                timeout=5,
            )
            return resp.status_code == 200
        except Exception:
            return False

    def upload_bytes(self, hdfs_path: str, data: bytes, overwrite: bool = True) -> bool:
        url = self._webhdfs_url(hdfs_path)
        params = {
            "op": "CREATE",
            "overwrite": "true" if overwrite else "false",
            "user.name": self.user,
        }
        r1 = self.session.put(url, params=params, allow_redirects=False, timeout=15)
        if r1.status_code != 307 or "Location" not in r1.headers:
            raise RuntimeError(f"WebHDFS CREATE redirect failed ({r1.status_code}): {r1.text[:200]}")
        redirect_url = r1.headers["Location"]
        r2 = self.session.put(
            redirect_url,
            data=data,
            headers={"Content-Type": "application/octet-stream"},
            timeout=60,
        )
        if r2.status_code not in (200, 201):
            raise RuntimeError(f"WebHDFS PUT data failed ({r2.status_code}): {r2.text[:200]}")
        return True

    def upload_file(self, local_path: str, hdfs_path: str, overwrite: bool = True) -> int:
        with open(local_path, "rb") as f:
            data = f.read()
        self.upload_bytes(hdfs_path, data, overwrite=overwrite)
        return len(data)

    def download_bytes(self, hdfs_path: str) -> bytes:
        resp = self.session.get(
            self._webhdfs_url(hdfs_path),
            params={"op": "OPEN", "user.name": self.user},
            allow_redirects=True,
            timeout=30,
        )
        if resp.status_code == 404:
            raise FileNotFoundError(hdfs_path)
        resp.raise_for_status()
        return resp.content

    def stream_file(self, hdfs_path: str, chunk_size: int = 131072) -> Iterator[bytes]:
        with self.session.get(
            self._webhdfs_url(hdfs_path),
            params={"op": "OPEN", "user.name": self.user},
            allow_redirects=True,
            stream=True,
            timeout=60,
        ) as resp:
            if resp.status_code != 200:
                raise FileNotFoundError(f"HDFS file not found ({resp.status_code}): {hdfs_path}")
            for chunk in resp.iter_content(chunk_size=chunk_size):
                if chunk:
                    yield chunk

    def read_article_file(self, aid: str, filename: str) -> Tuple[bytes, str]:
        """Local reads require an explicit opt-in and only follow a genuine 404."""
        if not re.fullmatch(r"[A-Za-z0-9_-]+", aid) or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", filename):
            raise ValueError("Invalid article media path")
        hdfs_path = f"{self.base_dir}/article{aid}/{filename}"
        try:
            return self.download_bytes(hdfs_path), "hdfs"
        except FileNotFoundError:
            if not self.allow_local:
                raise
            local_path = os.path.join(DATA_DIR, "articles", f"article{aid}", filename)
            with open(local_path, "rb") as f:
                logging.warning("HDFS missing %s, serving local fallback", hdfs_path)
                return f.read(), "local_fallback"

    def upload_articles_directory(
        self,
        articles_dir: str,
        max_workers: int = 24,
        limit_articles: Optional[int] = None,
        include_videos: bool = True,
        aids_subset: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Parallel upload of article text, image, and video files into HDFS."""
        t0 = time.perf_counter()
        self.mkdirs(self.base_dir)

        tasks: List[Tuple[str, str]] = []
        if aids_subset is not None:
            if any(not re.fullmatch(r"[0-9]+", aid) for aid in aids_subset):
                raise ValueError("Expected numeric article IDs")
            dirs = [f"article{aid}" for aid in aids_subset]
        else:
            dirs = sorted(
                [d for d in os.listdir(articles_dir) if d.startswith("article")],
                key=lambda x: int(x.replace("article", "")) if x.replace("article", "").isdigit() else 0,
            )
            if limit_articles is not None:
                dirs = dirs[:limit_articles]

        for d in dirs:
            local_dir = os.path.join(articles_dir, d)
            if not os.path.isdir(local_dir):
                continue
            for fname in os.listdir(local_dir):
                if not include_videos and fname.endswith(".flv"):
                    continue
                local_path = os.path.join(local_dir, fname)
                if os.path.isfile(local_path):
                    tasks.append((local_path, f"{self.base_dir}/{d}/{fname}"))

        uploaded_files = 0
        uploaded_bytes = 0
        errors = 0

        def _worker(item: Tuple[str, str]) -> int:
            lp, hp = item
            return self.upload_file(lp, hp, overwrite=True)

        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = [pool.submit(_worker, t) for t in tasks]
            for fut in as_completed(futures):
                try:
                    uploaded_bytes += fut.result()
                    uploaded_files += 1
                except Exception:
                    errors += 1

        elapsed = time.perf_counter() - t0
        mb = uploaded_bytes / (1024 * 1024)
        return {
            "articles_processed": len(dirs),
            "files_uploaded": uploaded_files,
            "errors": errors,
            "total_mb": round(mb, 2),
            "elapsed_sec": round(elapsed, 3),
            "throughput_mb_s": round(mb / elapsed, 2) if elapsed > 0 else 0.0,
            "files_per_sec": round(uploaded_files / elapsed, 2) if elapsed > 0 else 0.0,
        }

    def get_cluster_metrics(self) -> Dict[str, Any]:
        """Fetch live HDFS NameNode & DataNode telemetry via NameNode JMX API."""
        metrics: Dict[str, Any] = {
            "online": False,
            "namenode_url": self.base_url,
            "live_datanodes": [],
            "dead_datanodes": [],
            "capacity_gb": 0.0,
            "used_mb": 0.0,
            "remaining_gb": 0.0,
            "files_total": None,
            "blocks_total": 0,
            "under_replicated_blocks": 0,
        }
        try:
            r = self.session.get(
                f"{self.base_url}/jmx",
                params={"qry": "Hadoop:service=NameNode,name=NameNodeInfo"},
                timeout=5,
            )
            if r.status_code != 200:
                return metrics
            beans = r.json().get("beans", [])
            if not beans:
                return metrics
            b = beans[0]
            metrics["online"] = True
            metrics["capacity_gb"] = round(b.get("Total", 0) / (1024**3), 2)
            metrics["used_mb"] = round(b.get("Used", 0) / (1024**2), 2)
            metrics["remaining_gb"] = round(b.get("Free", 0) / (1024**3), 2)
            metrics["files_total"] = b.get("FilesTotal", b.get("TotalFiles"))
            metrics["blocks_total"] = b.get("TotalBlocks", 0)
            metrics["under_replicated_blocks"] = b.get("UnderReplicatedBlocks")
            metrics["missing_blocks"] = b.get("NumberOfMissingBlocks")

            live_raw = json.loads(b.get("LiveNodes", "{}"))
            for name, info in live_raw.items():
                metrics["live_datanodes"].append(
                    {
                        "name": name,
                        "xferaddr": info.get("xferaddr", ""),
                        "infoAddr": info.get("infoAddr", ""),
                        "used_mb": round(info.get("usedSpace", 0) / (1024**2), 2),
                        "capacity_gb": round(info.get("capacity", 0) / (1024**3), 2),
                        "num_blocks": info.get("numBlocks", 0),
                        "admin_state": info.get("adminState", "In Service"),
                        "last_contact_sec": info.get("lastContact", 0),
                    }
                )
            dead_raw = json.loads(b.get("DeadNodes", "{}"))
            metrics["dead_datanodes"] = list(dead_raw.keys())
        except Exception as exc:
            metrics["error"] = str(exc)
        return metrics
