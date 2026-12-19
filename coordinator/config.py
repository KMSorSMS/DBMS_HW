"""Cluster configuration, node topology, and dynamic fragment routing catalog."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional


QJH000_IP = os.getenv("DDB_QJH000_IP", "172.31.32.2")
QJH002_IP = os.getenv("DDB_QJH002_IP", "172.31.35.36")
MYSQL_USER = os.getenv("DDB_MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("DDB_MYSQL_PASSWORD", "ddb_root_pass")
MYSQL_DATABASE = os.getenv("DDB_MYSQL_DATABASE", "ddb")
REPL_USER = os.getenv("DDB_REPL_USER", "repl")
REPL_PASSWORD = os.getenv("DDB_REPL_PASSWORD", "ddb_repl_pass")

REDIS_HOST = os.getenv("DDB_REDIS_HOST", QJH000_IP)
REDIS_PORT = int(os.getenv("DDB_REDIS_PORT", "26379"))

HDFS_URL = os.getenv("DDB_HDFS_URL", f"http://{QJH000_IP}:29870")
HDFS_USER = os.getenv("DDB_HDFS_USER", "hadoop")
HDFS_BASE_DIR = os.getenv("DDB_HDFS_BASE_DIR", "/ddb/articles")

DATA_DIR = os.getenv("DDB_DATA_DIR", "/data_gen")
COORDINATOR_PORT = int(os.getenv("DDB_PORT", "28080"))


@dataclass
class NodeEndpoint:
    node_id: str
    host: str
    port: int
    dc_label: str
    role: str  # "primary", "standby", "expansion"
    standby_for: Optional[str] = None
    standby_id: Optional[str] = None
    status: str = "healthy"  # "healthy", "down", "promoted", "dropped", "available"
    active_host: str = ""
    active_port: int = 0
    active_node_id: str = ""

    def __post_init__(self) -> None:
        if not self.active_host:
            self.active_host = self.host
        if not self.active_port:
            self.active_port = self.port
        if not self.active_node_id:
            self.active_node_id = self.node_id


def default_nodes() -> Dict[str, NodeEndpoint]:
    return {
        "dbms1": NodeEndpoint(
            node_id="dbms1",
            host=QJH000_IP,
            port=23301,
            dc_label="DC1-qjh000 (Beijing)",
            role="primary",
            standby_id="dbms1_standby",
            status="healthy",
        ),
        "dbms2": NodeEndpoint(
            node_id="dbms2",
            host=QJH002_IP,
            port=23302,
            dc_label="DC2-qjh002 (Hong Kong)",
            role="primary",
            standby_id="dbms2_standby",
            status="healthy",
        ),
        "dbms1_standby": NodeEndpoint(
            node_id="dbms1_standby",
            host=QJH002_IP,
            port=23303,
            dc_label="DC2-qjh002 (Hot Standby of DBMS1)",
            role="standby",
            standby_for="dbms1",
            status="healthy",
        ),
        "dbms2_standby": NodeEndpoint(
            node_id="dbms2_standby",
            host=QJH000_IP,
            port=23304,
            dc_label="DC1-qjh000 (Hot Standby of DBMS2)",
            role="standby",
            standby_for="dbms2",
            status="healthy",
        ),
        "dbms3": NodeEndpoint(
            node_id="dbms3",
            host=QJH002_IP,
            port=23305,
            dc_label="DC2-qjh002 (Elastic Expansion Node)",
            role="expansion",
            status="available",
        ),
    }


@dataclass
class FragmentSpec:
    fragment_id: str
    table: str
    predicate_desc: str
    shard_key_value: str
    owners: List[str] = field(default_factory=list)  # logical shard IDs, e.g., ["dbms1"], ["dbms1", "dbms2"]


def default_fragments() -> Dict[str, FragmentSpec]:
    """Exact fragmentation & replication schema defined by the course specification."""
    return {
        "user_beijing": FragmentSpec(
            fragment_id="user_beijing",
            table="user",
            predicate_desc="region = 'Beijing'",
            shard_key_value="Beijing",
            owners=["dbms1"],
        ),
        "user_hongkong": FragmentSpec(
            fragment_id="user_hongkong",
            table="user",
            predicate_desc="region = 'Hong Kong'",
            shard_key_value="Hong Kong",
            owners=["dbms2"],
        ),
        "article_science": FragmentSpec(
            fragment_id="article_science",
            table="article",
            predicate_desc="category = 'science'",
            shard_key_value="science",
            owners=["dbms1", "dbms2"],
        ),
        "article_technology": FragmentSpec(
            fragment_id="article_technology",
            table="article",
            predicate_desc="category = 'technology'",
            shard_key_value="technology",
            owners=["dbms2"],
        ),
        "read_beijing": FragmentSpec(
            fragment_id="read_beijing",
            table="user_read",
            predicate_desc="user.region = 'Beijing'",
            shard_key_value="Beijing",
            owners=["dbms1"],
        ),
        "read_hongkong": FragmentSpec(
            fragment_id="read_hongkong",
            table="user_read",
            predicate_desc="user.region = 'Hong Kong'",
            shard_key_value="Hong Kong",
            owners=["dbms2"],
        ),
        "beread_science": FragmentSpec(
            fragment_id="beread_science",
            table="be_read",
            predicate_desc="article.category = 'science'",
            shard_key_value="science",
            owners=["dbms1", "dbms2"],
        ),
        "beread_technology": FragmentSpec(
            fragment_id="beread_technology",
            table="be_read",
            predicate_desc="article.category = 'technology'",
            shard_key_value="technology",
            owners=["dbms2"],
        ),
        "popular_daily": FragmentSpec(
            fragment_id="popular_daily",
            table="popular_rank",
            predicate_desc="temporalGranularity = 'daily'",
            shard_key_value="daily",
            owners=["dbms1"],
        ),
        "popular_weekly": FragmentSpec(
            fragment_id="popular_weekly",
            table="popular_rank",
            predicate_desc="temporalGranularity = 'weekly'",
            shard_key_value="weekly",
            owners=["dbms2"],
        ),
        "popular_monthly": FragmentSpec(
            fragment_id="popular_monthly",
            table="popular_rank",
            predicate_desc="temporalGranularity = 'monthly'",
            shard_key_value="monthly",
            owners=["dbms2"],
        ),
    }


def normalize_region(region: str) -> str:
    val = (region or "").strip()
    if val.lower().replace(" ", "") == "hongkong":
        return "Hong Kong"
    if val.lower() == "beijing":
        return "Beijing"
    return val


def normalize_table_name(name: str) -> str:
    key = name.strip().strip("`").strip('"').lower()
    aliases = {
        "user": "user",
        "users": "user",
        "article": "article",
        "articles": "article",
        "read": "user_read",
        "user_read": "user_read",
        "reads": "user_read",
        "be_read": "be_read",
        "be-read": "be_read",
        "beread": "be_read",
        "popular_rank": "popular_rank",
        "popular-rank": "popular_rank",
        "popularrank": "popular_rank",
    }
    return aliases.get(key, key)
