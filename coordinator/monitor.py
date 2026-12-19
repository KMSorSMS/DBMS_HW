"""Real-Time Distributed Cluster Monitoring & Telemetry Collector."""

from __future__ import annotations

import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any, Deque, Dict, List

import pymysql

from coordinator.cache_manager import CacheManager
from coordinator.cluster_manager import ClusterManager
from coordinator.config import MYSQL_DATABASE, MYSQL_PASSWORD, MYSQL_USER
from coordinator.hdfs_client import HDFSClient
from coordinator.schema import ALL_TABLES


class ClusterMonitor:
    """Collects live DBMS, Replication, Redis, HDFS, and Query Workload telemetry."""

    def __init__(self, cluster: ClusterManager, cache: CacheManager, hdfs: HDFSClient):
        self.cluster = cluster
        self.cache = cache
        self.hdfs = hdfs
        self._lock = threading.Lock()
        self.query_history: Deque[Dict[str, Any]] = deque(maxlen=200)
        self.latencies_ms: Deque[float] = deque(maxlen=500)
        self.total_queries = 0
        self.start_time = time.time()

    def record_query(self, sql: str, result: Dict[str, Any]) -> None:
        total_ms = float(result.get("timing_ms", {}).get("total_ms", 0.0))
        plan = result.get("plan", {})
        entry = {
            "time": datetime.utcnow().strftime("%H:%M:%S"),
            "type": result.get("type", "SELECT"),
            "sql": sql[:140],
            "strategy": plan.get("strategy", ""),
            "target_shards": plan.get("target_shards", []),
            "cache_hit": bool(plan.get("cache_hit", False)),
            "row_count": result.get("row_count", result.get("rows_inserted", result.get("total_rows_affected", 0))),
            "total_ms": round(total_ms, 2),
        }
        with self._lock:
            self.total_queries += 1
            self.latencies_ms.append(total_ms)
            self.query_history.appendleft(entry)

    def _inspect_mysql_node(self, node_id: str) -> Dict[str, Any]:
        ep = self.cluster.nodes[node_id]
        info: Dict[str, Any] = {
            "node_id": node_id,
            "host": ep.host,
            "port": ep.port,
            "dc_label": ep.dc_label,
            "role": ep.role,
            "status": ep.status,
            "active_node_id": ep.active_node_id,
            "standby_id": ep.standby_id,
            "standby_for": ep.standby_for,
            "online": False,
            "ping_ms": None,
            "tables": {},
            "total_rows": 0,
            "total_size_mb": 0.0,
            "workload": {},
            "replication": None,
        }
        if node_id in self.cluster.simulated_down:
            info["status"] = "down"
            info["error"] = "Simulated node failure"
            return info

        t0 = time.perf_counter()
        try:
            conn = pymysql.connect(
                host=ep.host,
                port=ep.port,
                user=MYSQL_USER,
                password=MYSQL_PASSWORD,
                database=MYSQL_DATABASE,
                connect_timeout=2,
                read_timeout=5,
                autocommit=True,
                cursorclass=pymysql.cursors.DictCursor,
            )
            ping_ms = round((time.perf_counter() - t0) * 1000, 2)
            info["online"] = True
            info["ping_ms"] = ping_ms

            with conn.cursor() as cur:
                # Workload status variables
                cur.execute(
                    """
                    SHOW GLOBAL STATUS WHERE Variable_name IN (
                        'Questions', 'Threads_connected', 'Threads_running',
                        'Uptime', 'Bytes_sent', 'Bytes_received',
                        'Innodb_buffer_pool_pages_data', 'Innodb_buffer_pool_pages_total',
                        'Com_select', 'Com_insert', 'Com_update', 'Com_delete'
                    )
                    """
                )
                status_vars = {r["Variable_name"]: r["Value"] for r in cur.fetchall()}
                uptime = max(1, int(status_vars.get("Uptime", 1)))
                questions = int(status_vars.get("Questions", 0))
                info["workload"] = {
                    "uptime_sec": uptime,
                    "questions_total": questions,
                    "avg_qps": round(questions / uptime, 2),
                    "threads_connected": int(status_vars.get("Threads_connected", 0)),
                    "threads_running": int(status_vars.get("Threads_running", 0)),
                    "com_select": int(status_vars.get("Com_select", 0)),
                    "com_insert": int(status_vars.get("Com_insert", 0)),
                    "com_update": int(status_vars.get("Com_update", 0)),
                    "com_delete": int(status_vars.get("Com_delete", 0)),
                    "bytes_sent_mb": round(int(status_vars.get("Bytes_sent", 0)) / (1024**2), 2),
                    "bytes_recv_mb": round(int(status_vars.get("Bytes_received", 0)) / (1024**2), 2),
                }

                # Table sizes from information_schema
                cur.execute(
                    """
                    SELECT TABLE_NAME,
                           ROUND((DATA_LENGTH + INDEX_LENGTH) / 1024 / 1024, 3) AS size_mb
                    FROM information_schema.TABLES
                    WHERE TABLE_SCHEMA = %s
                    """,
                    (MYSQL_DATABASE,),
                )
                size_map = {r["TABLE_NAME"]: float(r["size_mb"] or 0.0) for r in cur.fetchall()}

                total_rows = 0
                total_size = 0.0
                for tbl in ALL_TABLES:
                    if tbl in size_map:
                        cur.execute(f"SELECT COUNT(*) AS c FROM `{tbl}`")
                        cnt = int(cur.fetchone()["c"])
                        sz = size_map[tbl]
                        info["tables"][tbl] = {"rows": cnt, "size_mb": sz}
                        total_rows += cnt
                        total_size += sz
                    else:
                        info["tables"][tbl] = {"rows": 0, "size_mb": 0.0}
                info["total_rows"] = total_rows
                info["total_size_mb"] = round(total_size, 2)

                # Replication status if standby
                if ep.role == "standby" or ep.standby_for:
                    cur.execute("SHOW REPLICA STATUS")
                    st = cur.fetchone()
                    if st:
                        info["replication"] = {
                            "source": f"{st.get('Source_Host')}:{st.get('Source_Port')}",
                            "io_running": st.get("Replica_IO_Running"),
                            "sql_running": st.get("Replica_SQL_Running"),
                            "seconds_behind": st.get("Seconds_Behind_Source"),
                        }
            conn.close()
        except Exception as exc:
            info["online"] = False
            info["error"] = str(exc)
        return info

    def get_full_metrics(self) -> Dict[str, Any]:
        node_ids = list(self.cluster.nodes.keys())
        with ThreadPoolExecutor(max_workers=len(node_ids) + 2) as pool:
            node_futs = {nid: pool.submit(self._inspect_mysql_node, nid) for nid in node_ids}
            redis_fut = pool.submit(self.cache.get_stats)
            hdfs_fut = pool.submit(self.hdfs.get_cluster_metrics)

            nodes_metrics = {nid: fut.result() for nid, fut in node_futs.items()}
            redis_metrics = redis_fut.result()
            hdfs_metrics = hdfs_fut.result()

        with self._lock:
            lats = sorted(self.latencies_ms)
            n = len(lats)
            p50 = round(lats[int(n * 0.50)], 2) if n else 0.0
            p95 = round(lats[min(n - 1, int(n * 0.95))], 2) if n else 0.0
            p99 = round(lats[min(n - 1, int(n * 0.99))], 2) if n else 0.0
            coord_stats = {
                "uptime_sec": round(time.time() - self.start_time, 1),
                "total_queries": self.total_queries,
                "latency_ms": {"p50": p50, "p95": p95, "p99": p99},
                "recent_queries": list(self.query_history)[:20],
            }

        return {
            "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
            "dbms_nodes": nodes_metrics,
            "fragments": self.cluster.get_topology_snapshot()["fragments"],
            "redis": redis_metrics,
            "hdfs": hdfs_metrics,
            "coordinator": coord_stats,
            "events": self.cluster.get_topology_snapshot()["recent_events"],
        }
