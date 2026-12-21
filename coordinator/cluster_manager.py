"""Cluster Manager: Connection Pooling, GTID Replication, Auto-Failover & Dynamic Scaling."""

from __future__ import annotations

import logging
import os
import threading
import time
from contextlib import closing
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import pymysql
from dbutils.pooled_db import PooledDB

from coordinator.config import (
    MYSQL_DATABASE,
    MYSQL_PASSWORD,
    MYSQL_USER,
    REPL_PASSWORD,
    REPL_USER,
    FragmentSpec,
    NodeEndpoint,
    default_fragments,
    default_nodes,
    normalize_region,
)
from coordinator.schema import DDL_STATEMENTS, PRIMARY_KEYS, TABLE_COLUMNS
from coordinator.transactions import Transactions


class ClusterManager:
    """Manages MySQL storage nodes, dynamic fragment routing, GTID hot-standby failover, and live scaling."""

    def __init__(self, state_dir=None) -> None:
        self._lock = threading.RLock()
        self.nodes: Dict[str, NodeEndpoint] = default_nodes()
        self.fragments: Dict[str, FragmentSpec] = default_fragments()
        self._pools: Dict[str, PooledDB] = {}
        self._failure_counts: Dict[str, int] = {}
        self._seen_healthy: set[str] = set()
        self.simulated_down: set[str] = set()
        self.events: List[Dict[str, Any]] = []
        self.auto_failover_enabled: bool = True

        # In-memory routing caches for derived fragmentation (uid -> region, aid -> category)
        self.uid_region_map: Dict[str, str] = {}
        self.aid_category_map: Dict[str, str] = {}

        self._stop_hb = threading.Event()
        self._hb_thread: Optional[threading.Thread] = None

        self.tx = Transactions(state_dir or os.getenv("DDB_STATE_DIR", ".ddb-state"), self._connect_tx)
        self._restore_routes(self.tx.journal.read("routes"))
        self._first_miss = {}
        self.on_route_change = lambda: None

    def _routes(self):
        return {"owners": {k: list(v.owners) for k, v in self.fragments.items()},
                "active": {k: self.nodes[k].active_node_id for k in ("dbms1", "dbms2")}}

    def _restore_routes(self, routes):
        if routes is None:
            return
        with self._lock:
            if routes["owners"].keys() != self.fragments.keys():
                raise RuntimeError("Incompatible fragment catalog")
            for fid, owners in routes["owners"].items():
                if not owners or any(n not in ("dbms1", "dbms2", "dbms3") for n in owners):
                    raise RuntimeError(f"Invalid owners for {fid}")
                self.fragments[fid].owners = list(owners)
            for logical, active in routes["active"].items():
                n, physical = self.nodes[logical], self.nodes[active]
                n.active_node_id, n.active_host, n.active_port = active, physical.host, physical.port
                if logical != active:
                    n.status, physical.status = "down", "promoted"
            expanded = any("dbms3" in f.owners for f in self.fragments.values())
            node = self.nodes["dbms3"]
            node.role, node.status = ("primary", "healthy") if expanded else ("expansion", "dropped")

    def recover(self):
        self.tx.recover()
        self._restore_routes(self.tx.journal.read("routes"))

    def _connect_tx(self, shard_id):
        host, port, active = self.resolve_shard_endpoint(shard_id)
        if active in self.simulated_down:
            raise ConnectionError(f"Active server {active} offline")
        return pymysql.connect(host=host, port=port, user=MYSQL_USER, password=MYSQL_PASSWORD,
                               database=MYSQL_DATABASE, autocommit=True, charset="utf8mb4",
                               connect_timeout=3, read_timeout=120, write_timeout=120,
                               cursorclass=pymysql.cursors.DictCursor)

    def _log_event(self, event_type: str, detail: str, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        ev = {
            "time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "type": event_type,
            "detail": detail,
            "extra": extra or {},
        }
        with self._lock:
            self.events.insert(0, ev)
            self.events = self.events[:100]
        return ev

    # ------------------------------------------------------------------
    # Connection Pool & Direct Execution
    # ------------------------------------------------------------------

    def _make_pool(self, host: str, port: int) -> PooledDB:
        return PooledDB(
            creator=pymysql,
            maxconnections=40,
            mincached=2,
            maxcached=16,
            blocking=True,
            ping=1,
            host=host,
            port=port,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE,
            charset="utf8mb4",
            autocommit=True,
            local_infile=True,
            connect_timeout=3,
            read_timeout=120,
            write_timeout=120,
            cursorclass=pymysql.cursors.DictCursor,
        )

    def _pool_key(self, host: str, port: int) -> str:
        return f"{host}:{port}"

    def resolve_shard_endpoint(self, shard_id: str) -> Tuple[str, int, str]:
        """Resolve a logical shard_id ('dbms1', 'dbms2', 'dbms3') to its currently active (host, port, physical_id)."""
        with self._lock:
            ep = self.nodes[shard_id]
            return ep.active_host, ep.active_port, ep.active_node_id

    def get_connection(self, shard_id: str, physical: bool = False):
        """Return a pooled pymysql connection for either a logical shard or a physical node_id."""
        with self._lock:
            ep = self.nodes[shard_id]
            if physical:
                host, port = ep.host, ep.port
                if shard_id in self.simulated_down:
                    raise ConnectionError(f"Node {shard_id} is simulated offline")
            else:
                host, port = ep.active_host, ep.active_port
                if ep.active_node_id in self.simulated_down:
                    raise ConnectionError(f"Active node {ep.active_node_id} for {shard_id} is offline")
            key = self._pool_key(host, port)
            if key not in self._pools:
                self._pools[key] = self._make_pool(host, port)
            pool = self._pools[key]
        return pool.connection()

    def execute_on_shard(
        self,
        shard_id: str,
        sql: str,
        params: Optional[Tuple[Any, ...]] = None,
        fetch: bool = True,
        physical: bool = False,
    ) -> List[Dict[str, Any]]:
        conn = self.get_connection(shard_id, physical=physical)
        try:
            with conn.cursor() as cur:
                cur.execute(sql, params or ())
                if fetch:
                    return list(cur.fetchall())
                return []
        finally:
            conn.close()

    def executemany_on_shard(
        self,
        shard_id: str,
        sql: str,
        rows: List[Tuple[Any, ...]],
        physical: bool = False,
    ) -> int:
        if not rows:
            return 0
        conn = self.get_connection(shard_id, physical=physical)
        try:
            with conn.cursor() as cur:
                cur.executemany(sql, rows)
                return cur.rowcount
        finally:
            conn.close()

    def ping_physical(self, node_id: str) -> Tuple[bool, float, Optional[str]]:
        if node_id in self.simulated_down:
            return False, 0.0, "Simulated node failure"
        ep = self.nodes[node_id]
        t0 = time.perf_counter()
        try:
            conn = pymysql.connect(
                host=ep.host,
                port=ep.port,
                user=MYSQL_USER,
                password=MYSQL_PASSWORD,
                connect_timeout=2,
                read_timeout=2,
                autocommit=True,
            )
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
            conn.close()
            return True, round((time.perf_counter() - t0) * 1000, 2), None
        except Exception as exc:
            return False, 0.0, str(exc)

    # ------------------------------------------------------------------
    # Schema & GTID Replication Initialization
    # ------------------------------------------------------------------

    def init_schemas(self, include_standbys: bool = False) -> Dict[str, Any]:
        """Create database & all 5 tables on active writable nodes (standbys receive DDL via GTID replication)."""
        targets = ["dbms1", "dbms2", "dbms3"]
        if include_standbys:
            targets += ["dbms1_standby", "dbms2_standby"]
        results: Dict[str, str] = {}
        for nid in targets:
            ep = self.nodes[nid]
            try:
                conn = pymysql.connect(
                    host=ep.host,
                    port=ep.port,
                    user=MYSQL_USER,
                    password=MYSQL_PASSWORD,
                    charset="utf8mb4",
                    autocommit=True,
                    connect_timeout=5,
                )
                with conn.cursor() as cur:
                    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}`")
                    cur.execute(f"USE `{MYSQL_DATABASE}`")
                    for ddl in DDL_STATEMENTS.values():
                        cur.execute(ddl)
                conn.close()
                results[nid] = "ok"
            except Exception as exc:
                results[nid] = f"error: {exc}"
        self._log_event("SCHEMA_INIT", f"Initialized schemas across nodes: {results}")
        return results

    def setup_gtid_replication(self, only=None) -> Dict[str, Any]:
        """Configure cross-host MySQL 8.0 GTID replication for DBMS1->DBMS1-Standby and DBMS2->DBMS2-Standby."""
        pairs = [
            ("dbms1", "dbms1_standby"),
            ("dbms2", "dbms2_standby"),
        ]
        report: Dict[str, Any] = {}
        for primary_id, standby_id in pairs:
            if only and primary_id != only:
                continue
            if self.nodes[primary_id].active_node_id != primary_id:
                raise RuntimeError("Cannot reset replication on a promoted node")
            p = self.nodes[primary_id]
            s = self.nodes[standby_id]
            try:
                # 1. Ensure replication user exists on Primary
                pconn = pymysql.connect(
                    host=p.host,
                    port=p.port,
                    user=MYSQL_USER,
                    password=MYSQL_PASSWORD,
                    autocommit=True,
                    connect_timeout=5,
                )
                with pconn.cursor() as cur:
                    cur.execute(
                        f"CREATE USER IF NOT EXISTS '{REPL_USER}'@'%' IDENTIFIED WITH caching_sha2_password BY '{REPL_PASSWORD}'"
                    )
                    cur.execute(f"GRANT REPLICATION SLAVE, REPLICATION CLIENT ON *.* TO '{REPL_USER}'@'%'")
                    cur.execute("FLUSH PRIVILEGES")
                pconn.close()

                # 2. Configure Standby to replicate from Primary using GTID auto-positioning
                sconn = pymysql.connect(
                    host=s.host,
                    port=s.port,
                    user=MYSQL_USER,
                    password=MYSQL_PASSWORD,
                    autocommit=True,
                    connect_timeout=5,
                    cursorclass=pymysql.cursors.DictCursor,
                )
                with sconn.cursor() as cur:
                    cur.execute("STOP REPLICA")
                    cur.execute("RESET REPLICA ALL")
                    cur.execute(
                        f"""
                        CHANGE REPLICATION SOURCE TO
                            SOURCE_HOST='{p.host}',
                            SOURCE_PORT={p.port},
                            SOURCE_USER='{REPL_USER}',
                            SOURCE_PASSWORD='{REPL_PASSWORD}',
                            SOURCE_AUTO_POSITION=1,
                            GET_SOURCE_PUBLIC_KEY=1
                        """
                    )
                    cur.execute("SET GLOBAL read_only = ON")
                    cur.execute("START REPLICA")
                    time.sleep(1.0)
                    cur.execute("SHOW REPLICA STATUS")
                    st = cur.fetchone() or {}
                sconn.close()
                report[f"{primary_id}->{standby_id}"] = {
                    "io_running": st.get("Replica_IO_Running"),
                    "sql_running": st.get("Replica_SQL_Running"),
                    "seconds_behind": st.get("Seconds_Behind_Source"),
                    "last_io_error": st.get("Last_IO_Error", ""),
                    "last_sql_error": st.get("Last_SQL_Error", ""),
                }
            except Exception as exc:
                report[f"{primary_id}->{standby_id}"] = {"error": str(exc)}
        self._log_event("REPLICATION_SETUP", "Configured cross-host MySQL GTID Hot Standby replication", report)
        return report

    def get_replication_status(self, standby_id: str) -> Dict[str, Any]:
        ep = self.nodes[standby_id]
        try:
            conn = pymysql.connect(
                host=ep.host,
                port=ep.port,
                user=MYSQL_USER,
                password=MYSQL_PASSWORD,
                connect_timeout=2,
                read_timeout=2,
                autocommit=True,
                cursorclass=pymysql.cursors.DictCursor,
            )
            with conn.cursor() as cur:
                cur.execute("SHOW REPLICA STATUS")
                st = cur.fetchone()
            conn.close()
            if not st:
                return {"configured": False}
            return {
                "configured": True,
                "source_host": st.get("Source_Host"),
                "source_port": st.get("Source_Port"),
                "io_running": st.get("Replica_IO_Running"),
                "sql_running": st.get("Replica_SQL_Running"),
                "seconds_behind": st.get("Seconds_Behind_Source"),
                "executed_gtid_set": st.get("Executed_Gtid_Set", ""),
            }
        except Exception as exc:
            return {"configured": False, "error": str(exc)}

    # ------------------------------------------------------------------
    # Heartbeat & Automatic Hot-Standby Failover / Failback
    # ------------------------------------------------------------------

    def start_heartbeat(self) -> None:
        if self._hb_thread and self._hb_thread.is_alive():
            return
        self._stop_hb.clear()
        self._hb_thread = threading.Thread(target=self._heartbeat_loop, daemon=True, name="ddb-heartbeat")
        self._hb_thread.start()

    def stop_heartbeat(self) -> None:
        self._stop_hb.set()

    def _heartbeat_loop(self) -> None:
        self._stop_hb.wait(3.0)
        while not self._stop_hb.is_set():
            for shard_id in ("dbms1", "dbms2"):
                ep = self.nodes[shard_id]
                active_id = ep.active_node_id
                ok, _, _ = self.ping_physical(active_id)
                if ok:
                    self._first_miss.pop(shard_id, None)
                    self._failure_counts[shard_id] = 0
                    self._seen_healthy.add(shard_id)
                    if self.nodes[active_id].status == "down":
                        self.nodes[active_id].status = "healthy"
                else:
                    self._first_miss.setdefault(shard_id, time.perf_counter())
                    self._failure_counts[shard_id] = self._failure_counts.get(shard_id, 0) + 1
                    self.nodes[active_id].status = "down"
                    if (
                        self.auto_failover_enabled
                        and shard_id in self._seen_healthy
                        and self._failure_counts[shard_id] >= 2
                        and active_id == shard_id
                        and ep.standby_id
                    ):
                        try:
                            self.promote_standby(shard_id, "Two missed probes", mode="heartbeat")
                        except Exception:
                            logging.exception("Promotion failed for %s", shard_id)
            self._stop_hb.wait(1.5)

    @staticmethod
    def _wait_gtid(cur, target):
        if not target:
            raise RuntimeError("Missing GTID watermark")
        cur.execute("SELECT WAIT_FOR_EXECUTED_GTID_SET(%s, 15)", (target,))
        result = cur.fetchone()
        if not result or result[0] != 0:
            raise RuntimeError("GTID wait failed or timed out. Routing unchanged.")

    def promote_standby(self, shard_id, reason="Manual switchover", mode="manual"):
        with self.tx.gate.access(write=True), self._lock:
            primary = self.nodes[shard_id]
            if not primary.standby_id or primary.active_node_id != shard_id:
                raise ValueError("Expected an active primary with a standby")
            if mode == "heartbeat" and self.ping_physical(shard_id)[0]:
                return {"status": "primary_recovered"}
            standby = self.nodes[primary.standby_id]
            t0 = time.perf_counter()
            first = self._first_miss.get(shard_id)
            delay = round((t0 - first) * 1000, 2) if mode == "heartbeat" and first else None
            watermark = None
            if mode != "heartbeat":
                with closing(self._connect_tx(shard_id)) as conn, conn.cursor() as cur:
                    cur.execute("SELECT @@GLOBAL.gtid_executed AS watermark")
                    watermark = cur.fetchone()["watermark"]
            with closing(pymysql.connect(host=standby.host, port=standby.port, user=MYSQL_USER,
                                         password=MYSQL_PASSWORD, autocommit=True, connect_timeout=3,
                                         read_timeout=20)) as conn, conn.cursor() as cur:
                if mode != "heartbeat":
                    self._wait_gtid(cur, watermark)
                cur.execute("STOP REPLICA IO_THREAD")
                cur.execute("SHOW REPLICA STATUS")
                status = cur.fetchone()
                if not status:
                    raise RuntimeError("Standby replication is not configured")
                st = dict(zip([d[0] for d in cur.description], status))
                if st.get("Replica_SQL_Running") != "Yes" or st.get("Last_SQL_Errno"):
                    raise RuntimeError("Standby applier is unhealthy")
                if st.get("Retrieved_Gtid_Set"):
                    self._wait_gtid(cur, st["Retrieved_Gtid_Set"])
                cur.execute("XA RECOVER")
                if cur.fetchall():
                    raise RuntimeError("Prepared XA branches require reconciliation before promotion")
                cur.execute("STOP REPLICA")
                cur.execute("SET GLOBAL super_read_only = OFF")
                cur.execute("SET GLOBAL read_only = OFF")
            routes = self._routes()
            routes["active"][shard_id] = standby.node_id
            self.tx.journal.save("routes", routes)
            self._restore_routes(routes)
            if mode == "simulation":
                self.simulated_down.add(shard_id)
            self._failure_counts[shard_id] = 0
            self._first_miss.pop(shard_id, None)
            self.on_route_change()
            ms = round((time.perf_counter() - t0) * 1000, 2)
            metrics = dict(shard_id=shard_id, promoted=standby.node_id, mode=mode, reason=reason,
                           promotion_ms=ms, first_miss_to_promotion_start_ms=delay)
            event = self._log_event("FAILOVER", f"{mode}: promoted {standby.node_id} in {ms} ms", metrics)
            return dict(status="promoted", active_node=standby.node_id, event=event,
                        failover_ms=ms, **metrics)  # legacy alias measures promotion only

    def simulate_node_failure(self, shard_id):
        return self.promote_standby(shard_id, "Simulated routing change, MySQL remains online", "simulation")

    def failback_primary(self, shard_id):
        """Hold coordinator writes through the GTID fence and endpoint switch."""
        t0 = time.perf_counter()
        with self.tx.gate.access(write=True), self._lock:
            primary = self.nodes[shard_id]
            if primary.active_node_id != primary.standby_id:
                raise ValueError("No promoted standby to fail back from")
            self.simulated_down.discard(shard_id)
            standby_id = primary.standby_id
            if not standby_id:
                raise ValueError(f"Shard {shard_id} has no standby")
            standby = self.nodes[standby_id]

            ok, _, err = self.ping_physical(shard_id)
            if not ok:
                raise RuntimeError(f"Original primary {shard_id} is still unreachable: {err}")

            # Catch up original primary from promoted standby via temporary GTID replication
            # Verify the recorded watermark before moving coordinator traffic.
            sconn = pymysql.connect(
                host=standby.host, port=standby.port, user=MYSQL_USER, password=MYSQL_PASSWORD, autocommit=True
            )
            with closing(sconn), sconn.cursor() as cur:
                cur.execute(
                    f"CREATE USER IF NOT EXISTS '{REPL_USER}'@'%' IDENTIFIED WITH caching_sha2_password BY '{REPL_PASSWORD}'"
                )
                cur.execute(f"GRANT REPLICATION SLAVE, REPLICATION CLIENT ON *.* TO '{REPL_USER}'@'%'")
                cur.execute("FLUSH PRIVILEGES")
                cur.execute("SHOW MASTER STATUS")
                mstatus = cur.fetchone()
                executed_gtid = mstatus[4] if mstatus and len(mstatus) > 4 else ""

            pconn = pymysql.connect(
                host=primary.host, port=primary.port, user=MYSQL_USER, password=MYSQL_PASSWORD, autocommit=True
            )
            with closing(pconn), pconn.cursor() as cur:
                cur.execute("SELECT GTID_SUBSET(@@GLOBAL.gtid_executed, %s)", (executed_gtid,))
                if cur.fetchone()[0] != 1:
                    raise RuntimeError("Diverging GTID histories. Reconcile the original primary first.")
                cur.execute("STOP REPLICA")
                cur.execute("RESET REPLICA ALL")
                cur.execute(
                    f"""
                    CHANGE REPLICATION SOURCE TO
                        SOURCE_HOST='{standby.host}',
                        SOURCE_PORT={standby.port},
                        SOURCE_USER='{REPL_USER}',
                        SOURCE_PASSWORD='{REPL_PASSWORD}',
                        SOURCE_AUTO_POSITION=1,
                        GET_SOURCE_PUBLIC_KEY=1
                    """
                )
                cur.execute("START REPLICA")
                self._wait_gtid(cur, executed_gtid)
                cur.execute("STOP REPLICA")
                cur.execute("RESET REPLICA ALL")
                cur.execute("SET GLOBAL super_read_only = OFF")
                cur.execute("SET GLOBAL read_only = OFF")
            routes = self._routes()
            routes["active"][shard_id] = shard_id
            self.tx.journal.save("routes", routes)
            # Switch traffic back to Primary
            primary.active_host = primary.host
            primary.active_port = primary.port
            primary.active_node_id = primary.node_id
            primary.status = "healthy"
            standby.status = "healthy"

            # Re-arm Standby -> Primary replication
            self.on_route_change()
            status = self.setup_gtid_replication(only=shard_id)
            pair = status[f"{shard_id}->{standby_id}"]
            if pair.get("io_running") != "Yes" or pair.get("sql_running") != "Yes":
                raise RuntimeError(f"Primary restored but standby needs repair: {pair}")
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            ev = self._log_event(
                "FAILBACK",
                f"Recovered {shard_id} after GTID catch-up and re-armed {standby_id} in {elapsed_ms} ms",
                {"shard_id": shard_id, "failback_ms": elapsed_ms},
            )
            return {"status": "restored", "shard_id": shard_id, "failback_ms": elapsed_ms, "event": ev}

    # ------------------------------------------------------------------
    # Fragment Routing Helpers
    # ------------------------------------------------------------------

    def get_fragments_for_table(self, table: str) -> List[FragmentSpec]:
        return [f for f in self.fragments.values() if f.table == table]

    def get_owners_for_table(self, table: str) -> List[str]:
        owners: List[str] = []
        for f in self.fragments.values():
            if f.table == table:
                for o in f.owners:
                    if o not in owners:
                        owners.append(o)
        return owners

    def get_owners_for_fragment(self, fragment_id: str) -> List[str]:
        return list(self.fragments[fragment_id].owners)

    def get_user_region(self, uid: str) -> Optional[str]:
        uid_s = str(uid)
        if uid_s in self.uid_region_map:
            return self.uid_region_map[uid_s]
        for shard in self.get_owners_for_table("user"):
            rows = self.execute_on_shard(shard, "SELECT region FROM `user` WHERE uid = %s LIMIT 1", (uid_s,))
            if rows:
                reg = normalize_region(rows[0]["region"])
                self.uid_region_map[uid_s] = reg
                return reg
        return None

    def get_article_category(self, aid: str) -> Optional[str]:
        aid_s = str(aid)
        if aid_s in self.aid_category_map:
            return self.aid_category_map[aid_s]
        for shard in self.get_owners_for_table("article"):
            rows = self.execute_on_shard(shard, "SELECT category FROM `article` WHERE aid = %s LIMIT 1", (aid_s,))
            if rows:
                cat = rows[0]["category"].strip().lower()
                self.aid_category_map[aid_s] = cat
                return cat
        return None

    def load_routing_maps_from_db(self, strict=False) -> Dict[str, int]:
        """Warm in-memory uid->region and aid->category lookup tables from DBMS shards."""
        u_map: Dict[str, str] = {}
        for shard in self.get_owners_for_table("user"):
            try:
                rows = self.execute_on_shard(shard, "SELECT uid, region FROM `user`")
                for r in rows:
                    u_map[str(r["uid"])] = normalize_region(r["region"])
            except Exception:
                if strict:
                    raise
        a_map: Dict[str, str] = {}
        for shard in self.get_owners_for_table("article"):
            try:
                rows = self.execute_on_shard(shard, "SELECT aid, category FROM `article`")
                for r in rows:
                    a_map[str(r["aid"])] = str(r["category"]).strip().lower()
            except Exception:
                if strict:
                    raise
        with self._lock:
            self.uid_region_map = u_map
            self.aid_category_map = a_map
        return {"users_indexed": len(self.uid_region_map), "articles_indexed": len(self.aid_category_map)}

    # ------------------------------------------------------------------
    # Dynamic DBMS Expansion (Join Node) & Dropping (Remove Node) + Data Migration
    # ------------------------------------------------------------------

    def _fragment_filter_sql(self, frag: FragmentSpec) -> Tuple[str, Tuple[Any, ...]]:
        if frag.table == "user":
            return "region = %s", (frag.shard_key_value,)
        if frag.table == "article":
            return "category = %s", (frag.shard_key_value,)
        if frag.table == "popular_rank":
            return "temporalGranularity = %s", (frag.shard_key_value,)
        if frag.table == "user_read":
            return "1 = 1", ()  # user_read is exclusively partitioned per region on its shard
        if frag.table == "be_read":
            if frag.shard_key_value == "technology":
                return "aid IN (SELECT aid FROM `article` WHERE category = 'technology')", ()
            return "aid IN (SELECT aid FROM `article` WHERE category = 'science')", ()
        return "1 = 1", ()

    def _copy_fragment(self, cursors, fragment_id, source, target):
        """Lock source rows, verify the copied values, then delete just those keys."""
        start = time.perf_counter()
        frag = self.fragments[fragment_id]
        table = frag.table
        src, dst = cursors[source], cursors[target]
        cols = TABLE_COLUMNS[table]
        pk = PRIMARY_KEYS[table]
        names = ", ".join(f"`{c}`" for c in cols)
        where, params = self._fragment_filter_sql(frag)
        src.execute(f"SELECT {names} FROM `{table}` WHERE {where} FOR UPDATE", params)
        rows = src.fetchall()
        marks = ", ".join(["%s"] * len(cols))
        # A conflicting target row is an error. REPLACE could erase another unique key.
        for i in range(0, len(rows), 1000):
            batch = rows[i:i + 1000]
            keys = tuple(r[pk] for r in batch)
            predicate = f"`{pk}` IN (" + ",".join(["%s"] * len(keys)) + ")"
            dst.executemany(f"INSERT INTO `{table}` ({names}) VALUES ({marks})",
                            [tuple(r[c] for c in cols) for r in batch])
            dst.execute(f"SELECT {names} FROM `{table}` WHERE {predicate}", keys)
            if {r[pk]: r for r in dst.fetchall()} != {r[pk]: r for r in batch}:
                raise RuntimeError(f"Copy verification failed for {fragment_id}")
            src.execute(f"DELETE FROM `{table}` WHERE {predicate}", keys)
            if src.rowcount != len(keys):
                raise RuntimeError(f"Source changed during migration of {fragment_id}")
        return dict(fragment_id=fragment_id, table=table, source_shard=source, target_shard=target,
                    rows_migrated=len(rows), elapsed_ms=round((time.perf_counter() - start) * 1000, 2))

    def _rebalance(self, fragments, source, target):
        # Preserve the co-location rules used by the SQL optimizer. A technology
        # move must include its derived rows, even after coordinator restart.
        allowed = {"beread_technology", "article_technology", "popular_weekly", "popular_monthly"}
        pair = {"beread_technology", "article_technology"}
        requested = set(fragments)
        if requested - allowed or (requested & pair and not pair <= requested):
            raise ValueError("Move both technology fragments together and/or weekly, monthly rankings")
        if {source, target} != {"dbms2", "dbms3"}:
            raise ValueError("Only DBMS2 / DBMS3 rebalancing is supported")
        routes = self._routes()
        order = sorted(requested, key=lambda f: (f != "beread_technology", f))
        moves = [f for f in order if routes["owners"][f] != [target]]
        for fid in moves:
            if routes["owners"][fid] != [source]:
                raise ValueError(f"Unexpected owner for {fid}")
            routes["owners"][fid] = [target]
        if not moves:
            return []
        with self.tx.write([source, target], routes=routes) as cursors:
            results = [self._copy_fragment(cursors, f, source, target) for f in moves]
        self._restore_routes(routes)
        for item in results:
            self._log_event("DATA_MIGRATION", f"{item['fragment_id']} moved to {target}", item)
        return results

    def migrate_fragment(self, fragment_id, source_shard, target_shard):
        with self.tx.gate.access(write=True):
            results = self._rebalance([fragment_id], source_shard, target_shard)
            return results[0] if results else dict(fragment_id=fragment_id, rows_migrated=0, elapsed_ms=0.0)

    def expand_cluster_add_node(self, new_node_id="dbms3", fragments_to_move=None):
        with self.tx.gate.access(write=True):
            t0 = time.perf_counter()
            if new_node_id != "dbms3":
                raise ValueError("DBMS3 is the configured expansion node")
            for ddl in DDL_STATEMENTS.values():
                self.execute_on_shard(new_node_id, ddl, fetch=False)
            requested = fragments_to_move or [
                "beread_technology", "article_technology", "popular_weekly", "popular_monthly"
            ]
            results = self._rebalance(requested, "dbms2", new_node_id)
            return self._scale_result("expanded", results, t0)

    def drop_cluster_node(self, node_id="dbms3", target_shard="dbms2"):
        with self.tx.gate.access(write=True):
            t0 = time.perf_counter()
            if (node_id, target_shard) != ("dbms3", "dbms2"):
                raise ValueError("Drain DBMS3 to DBMS2")
            owned = [fid for fid, f in self.fragments.items() if node_id in f.owners]
            results = self._rebalance(owned, node_id, target_shard)
            return self._scale_result("dropped", results, t0)

    def _scale_result(self, status, migrations, start):
        total = sum(r["rows_migrated"] for r in migrations)
        ms = round((time.perf_counter() - start) * 1000, 2)
        event = self._log_event("SCALE_OUT" if status == "expanded" else "SCALE_IN",
                                f"DBMS3 {status}, {total} rows in {ms} ms",
                                {"node_id": "dbms3", "total_rows": total, "elapsed_ms": ms})
        return dict(status=status, node_id="dbms3", migrations=migrations,
                    total_rows_migrated=total, elapsed_ms=ms, event=event)

    def get_topology_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "nodes": {
                    nid: {
                        "node_id": n.node_id,
                        "host": n.host,
                        "port": n.port,
                        "dc_label": n.dc_label,
                        "role": n.role,
                        "status": n.status,
                        "standby_id": n.standby_id,
                        "standby_for": n.standby_for,
                        "active_node_id": n.active_node_id,
                        "active_host": n.active_host,
                        "active_port": n.active_port,
                        "simulated_down": nid in self.simulated_down,
                    }
                    for nid, n in self.nodes.items()
                },
                "fragments": {
                    fid: {
                        "fragment_id": f.fragment_id,
                        "table": f.table,
                        "predicate": f.predicate_desc,
                        "owners": list(f.owners),
                    }
                    for fid, f in self.fragments.items()
                },
                "auto_failover_enabled": self.auto_failover_enabled,
                "recovery_required": self.tx.gate.blocked,
                "recent_events": list(self.events[:25]),
            }
