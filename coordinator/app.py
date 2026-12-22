"""FastAPI Distributed Database Coordinator Server + Web Dashboard + Media Proxy."""

from __future__ import annotations

import hashlib
import mimetypes
import os
import subprocess
import tempfile
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from coordinator.schema import ALL_TABLES
from coordinator.analytics import AnalyticsEngine
from coordinator.bulk_loader import BulkLoader
from coordinator.cache_manager import CacheManager
from coordinator.cluster_manager import ClusterManager
from coordinator.config import DATA_DIR
from coordinator.hdfs_client import HDFSClient
from coordinator.monitor import ClusterMonitor
from coordinator.query_engine import DistributedQueryEngine


# Global singletons
cluster = ClusterManager()
cache = CacheManager()
cluster.on_route_change = lambda: cache.invalidate_tables(ALL_TABLES)
hdfs = HDFSClient()
bulk_loader = BulkLoader(cluster, cache, hdfs)
query_engine = DistributedQueryEngine(cluster, cache)
analytics = AnalyticsEngine(cluster, cache, hdfs)
monitor = ClusterMonitor(cluster, cache, hdfs)


@asynccontextmanager
async def lifespan(app: FastAPI):
    cluster.recover()
    # Warm routing catalog on startup and start background health-check thread
    try:
        cluster.load_routing_maps_from_db()
    except Exception:
        pass
    cluster.start_heartbeat()
    yield
    cluster.stop_heartbeat()


app = FastAPI(
    title="DDBMS Distributed Data Center Coordinator",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------------
# Request Models
# ------------------------------------------------------------------

class SQLRequest(BaseModel):
    sql: str
    enable_cache: bool = True
    enable_pruning: bool = True
    enable_pushdown: bool = True
    enable_colocated: bool = True


class BulkLoadRequest(BaseModel):
    method: str = "load_data"  # "load_data" or "batched_insert"
    upload_hdfs: bool = False
    hdfs_limit_articles: Optional[int] = None


class HDFSUploadRequest(BaseModel):
    limit_articles: Optional[int] = 200
    include_videos: bool = True
    max_workers: int = 24
    aids_subset: Optional[List[str]] = None


class ExpandRequest(BaseModel):
    node_id: str = "dbms3"
    fragments: Optional[List[str]] = None


class DropRequest(BaseModel):
    node_id: str = "dbms3"
    target_shard: str = "dbms2"


# ------------------------------------------------------------------
# Web UI & Health Endpoints
# ------------------------------------------------------------------

WEB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "web")


@app.get("/", response_class=HTMLResponse)
def serve_dashboard():
    index_path = os.path.join(WEB_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse("<h1>DDBMS Coordinator Online</h1><p>Dashboard index.html not found.</p>")


@app.get("/api/health")
def health():
    if cluster.tx.gate.blocked:
        raise HTTPException(status_code=503, detail="XA recovery required")
    return {"status": "ok", "redis": cache.ping(), "nodes": len(cluster.nodes)}


# ------------------------------------------------------------------
# Cluster Setup & Monitoring Endpoints
# ------------------------------------------------------------------

@app.post("/api/admin/init")
def init_cluster():
    with cluster.tx.gate.access(write=True):
        schema_res = cluster.init_schemas(include_standbys=False)
        repl_res = cluster.setup_gtid_replication()
        return {"schemas": schema_res, "replication": repl_res}


@app.get("/api/monitor")
def get_monitor():
    return monitor.get_full_metrics()


@app.get("/api/topology")
def get_topology():
    return cluster.get_topology_snapshot()


# ------------------------------------------------------------------
# Bulk Load & HDFS Upload Endpoints
# ------------------------------------------------------------------

@app.post("/api/bulk-load")
def run_bulk_load(req: BulkLoadRequest):
    with cluster.tx.gate.access(write=True):
        try:
            return bulk_loader.bulk_load_all(
                data_dir=DATA_DIR,
                method=req.method,
                upload_hdfs=req.upload_hdfs,
                hdfs_limit_articles=req.hdfs_limit_articles,
            )
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/hdfs/upload")
def upload_to_hdfs(req: HDFSUploadRequest):
    try:
        articles_dir = os.path.join(DATA_DIR, "articles")
        return hdfs.upload_articles_directory(
            articles_dir=articles_dir,
            max_workers=req.max_workers,
            limit_articles=req.limit_articles,
            include_videos=req.include_videos,
            aids_subset=req.aids_subset,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ------------------------------------------------------------------
# Distributed SQL Query & DML Endpoint
# ------------------------------------------------------------------

@app.post("/api/query")
def execute_query(req: SQLRequest):
    try:
        result = query_engine.execute_sql(
            req.sql,
            enable_cache=req.enable_cache,
            enable_pruning=req.enable_pruning,
            enable_pushdown=req.enable_pushdown,
            enable_colocated=req.enable_colocated,
        )
        monitor.record_query(req.sql, result)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ------------------------------------------------------------------
# Analytical Procedures: Be-Read & Popular-Rank Top-5 + HDFS Media
# ------------------------------------------------------------------

@app.post("/api/analytics/populate-beread")
def populate_beread():
    with cluster.tx.gate.access(write=True):
        try:
            return analytics.populate_be_read()
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/analytics/populate-popular-rank")
def populate_popular_rank():
    with cluster.tx.gate.access(write=True):
        try:
            return analytics.populate_popular_rank()
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/analytics/popular/buckets")
def get_popular_buckets(granularity: str = Query("daily")):
    with cluster.tx.gate.access(write=False):
        try:
            return {"granularity": granularity, "buckets": analytics.list_time_buckets(granularity)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/analytics/popular/top5")
def get_popular_top5(
    granularity: str = Query("daily"),
    bucket_id: Optional[str] = Query(None),
    enable_cache: bool = Query(True),
):
    with cluster.tx.gate.access(write=False):
        try:
            return analytics.get_top5_popular_articles(
                granularity=granularity,
                bucket_id=bucket_id,
                include_text_preview=True,
                enable_cache=enable_cache,
            )
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/analytics/video-articles")
def get_video_articles(limit: int = Query(5, ge=1, le=20)):
    with cluster.tx.gate.access(write=False):
        try:
            return analytics.get_top_video_articles(limit=limit)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc))


MP4_CACHE_DIR = "/tmp/ddb_mp4_cache"
os.makedirs(MP4_CACHE_DIR, exist_ok=True)


def _get_ffmpeg_exe() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


@app.get("/api/media/article/{aid}/{filename}")
def get_article_media(aid: str, filename: str, stream: str = Query("mp4")):
    """Stream unstructured article text, image, or HTML5-playable video directly from Hadoop HDFS."""
    if ".." in filename or "/" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    try:
        # For .flv videos requested in browser HTML5 mode, losslessly remux H.264/AAC FLV -> MP4 (+faststart)
        if filename.endswith(".flv") and stream == "mp4":
            data, source = hdfs.read_article_file(aid, filename)
            safe_mp4 = os.path.join(MP4_CACHE_DIR, hashlib.sha256(data).hexdigest() + ".mp4")
            if not os.path.exists(safe_mp4):
                fd_in, tmp_flv = tempfile.mkstemp(suffix=".flv", dir=MP4_CACHE_DIR)
                os.close(fd_in)
                tmp_mp4 = tmp_flv + ".mp4"
                try:
                    with open(tmp_flv, "wb") as f:
                        f.write(data)
                    ffmpeg = _get_ffmpeg_exe()
                    proc = subprocess.run(
                        [ffmpeg, "-y", "-i", tmp_flv, "-c", "copy", "-movflags", "+faststart", tmp_mp4],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        timeout=30,
                    )
                    if proc.returncode != 0:
                        raise RuntimeError(proc.stderr.decode("utf-8", errors="replace")[-300:])
                    os.replace(tmp_mp4, safe_mp4)
                finally:
                    if os.path.exists(tmp_flv):
                        os.remove(tmp_flv)
                    if os.path.exists(tmp_mp4):
                        os.remove(tmp_mp4)
            return FileResponse(
                safe_mp4,
                media_type="video/mp4",
                headers={"X-Storage-Source": f"{source}->mp4_copy"},
            )

        data, source = hdfs.read_article_file(aid, filename)
        media_type, _ = mimetypes.guess_type(filename)
        if filename.endswith(".flv"):
            media_type = "video/x-flv"
        elif filename.endswith(".txt"):
            media_type = "text/plain; charset=utf-8"
        elif not media_type:
            media_type = "application/octet-stream"
        return Response(
            content=data,
            media_type=media_type,
            headers={"X-Storage-Source": source},
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ------------------------------------------------------------------
# Cache Control Endpoints
# ------------------------------------------------------------------

@app.post("/api/cache/flush")
def flush_cache():
    cache.flush_all()
    return {"status": "flushed"}


@app.post("/api/cache/toggle")
def toggle_cache(enabled: bool = Query(True)):
    cache.enabled = enabled
    return {"enabled": cache.enabled}


# ------------------------------------------------------------------
# Advanced Features: Hot-Standby Failover, Failback, Dynamic Expand & Drop
# ------------------------------------------------------------------

@app.post("/api/cluster/failover/{shard_id}")
def trigger_failover(shard_id: str, simulate_outage: bool = Query(True)):
    try:
        if simulate_outage:
            res = cluster.simulate_node_failure(shard_id)
        else:
            res = cluster.promote_standby(shard_id, reason="Manual switchover")
        return res
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/cluster/failback/{shard_id}")
def trigger_failback(shard_id: str):
    try:
        return cluster.failback_primary(shard_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/cluster/expand")
def expand_node(req: ExpandRequest):
    try:
        res = cluster.expand_cluster_add_node(new_node_id=req.node_id, fragments_to_move=req.fragments)
        cache.invalidate_tables(["user", "article", "user_read", "be_read", "popular_rank"])
        return res
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/cluster/drop")
def drop_node(req: DropRequest):
    try:
        res = cluster.drop_cluster_node(node_id=req.node_id, target_shard=req.target_shard)
        cache.invalidate_tables(["user", "article", "user_read", "be_read", "popular_rank"])
        return res
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
