"""Redis Look-Aside Cache Manager with O(1) Table-Version Invalidation."""

from __future__ import annotations

import hashlib
import json
import threading
import uuid
from typing import Any, Dict, Iterable, Optional

import redis

from coordinator.config import REDIS_HOST, REDIS_PORT


class CacheManager:
    """Manages query and analytical result caching in Redis with table-level versioning."""

    def __init__(self, host: str = REDIS_HOST, port: int = REDIS_PORT, default_ttl: int = 300):
        self.host = host
        self.port = port
        self.default_ttl = default_ttl
        self.client = redis.Redis(
            host=host,
            port=port,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0
        self.invalidations = 0
        self.enabled = True
        self.epoch = uuid.uuid4().hex

    def ping(self) -> bool:
        try:
            return bool(self.client.ping())
        except Exception:
            return False

    def _table_versions(self, tables: Iterable[str]) -> str:
        tlist = sorted(set(tables))
        if not tlist:
            return "v0"
        try:
            keys = [f"ddb:ver:{t}" for t in tlist]
            vals = self.client.mget(keys)
            parts = [f"{t}={v or '0'}" for t, v in zip(tlist, vals)]
            return "|".join(parts)
        except Exception:
            return "v0"

    def make_key(self, namespace: str, payload: str, tables: Iterable[str]) -> str:
        ver = self._table_versions(tables)
        digest = hashlib.sha256(f"{ver}::{payload}".encode("utf-8")).hexdigest()[:32]
        return f"ddb:{self.epoch}:{namespace}:{digest}"

    def get(self, namespace: str, payload: str, tables: Iterable[str]) -> Optional[Any]:
        if not self.enabled:
            return None
        key = self.make_key(namespace, payload, tables)
        try:
            raw = self.client.get(key)
            if raw is not None:
                with self._lock:
                    self.hits += 1
                return json.loads(raw)
            with self._lock:
                self.misses += 1
            return None
        except Exception:
            return None

    def set(
        self,
        namespace: str,
        payload: str,
        tables: Iterable[str],
        value: Any,
        ttl: Optional[int] = None,
    ) -> None:
        if not self.enabled:
            return
        key = self.make_key(namespace, payload, tables)
        try:
            serialized = json.dumps(value, default=str)
            self.client.setex(key, ttl or self.default_ttl, serialized)
        except Exception:
            pass

    def invalidate_tables(self, tables: Iterable[str]) -> None:
        """O(1) logical invalidation by incrementing monotonic per-table version keys."""
        tlist = sorted(set(tables))
        if not tlist:
            return
        try:
            pipe = self.client.pipeline()
            for t in tlist:
                pipe.incr(f"ddb:ver:{t}")
            pipe.execute()
            with self._lock:
                self.invalidations += len(tlist)
        except Exception:
            # Never reuse pre-write answers after a failed invalidation or a restart.
            self.epoch = uuid.uuid4().hex

    def flush_all(self) -> None:
        try:
            self.client.flushdb()
            with self._lock:
                self.hits = 0
                self.misses = 0
                self.invalidations = 0
        except Exception:
            pass

    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            total = self.hits + self.misses
            hit_rate = (self.hits / total * 100.0) if total > 0 else 0.0
            stats: Dict[str, Any] = {
                "enabled": self.enabled,
                "online": False,
                "host": self.host,
                "port": self.port,
                "hits": self.hits,
                "misses": self.misses,
                "invalidations": self.invalidations,
                "hit_rate_pct": round(hit_rate, 2),
            }
        try:
            info = self.client.info()
            stats.update(
                {
                    "online": True,
                    "used_memory_mb": round(info.get("used_memory", 0) / (1024 * 1024), 2),
                    "connected_clients": info.get("connected_clients", 0),
                    "total_keys": self.client.dbsize(),
                    "ops_per_sec": info.get("instantaneous_ops_per_sec", 0),
                    "uptime_seconds": info.get("uptime_in_seconds", 0),
                }
            )
        except Exception as exc:
            stats["error"] = str(exc)
        return stats
