#!/usr/bin/env python3
"""Interactive CLI client for the Distributed Database Coordinator."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import requests
from tabulate import tabulate


def print_result(data: dict[str, Any]) -> None:
    if data.get("type") == "SELECT":
        plan = data.get("plan", {})
        tm = data.get("timing_ms", {})
        print(
            f"[Strategy: {plan.get('strategy')}] "
            f"Shards={plan.get('target_shards')} Pruned={plan.get('pruned_shards')} "
            f"CacheHit={plan.get('cache_hit')} Time={tm.get('total_ms')} ms"
        )
        rows = data.get("rows", [])
        if rows:
            print(tabulate(rows[:50], headers="keys", tablefmt="github"))
            if len(rows) > 50:
                print(f"... ({len(rows)} total rows, showing first 50)")
        else:
            print("(0 rows)")
    else:
        print(json.dumps(data, indent=2, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description="DDBMS Distributed SQL CLI Client")
    parser.add_argument("--url", default="http://172.31.32.2:28080", help="Coordinator base URL")
    parser.add_argument("-e", "--execute", help="Execute a single SQL query and exit")
    parser.add_argument("--no-cache", action="store_true", help="Disable Redis cache")
    parser.add_argument("--no-pruning", action="store_true", help="Disable partition pruning")
    parser.add_argument("--no-pushdown", action="store_true", help="Disable predicate/join pushdown")
    args = parser.parse_args()

    base = args.url.rstrip("/")

    def run_one(sql: str) -> None:
        r = requests.post(
            f"{base}/api/query",
            json={
                "sql": sql,
                "enable_cache": not args.no_cache,
                "enable_pruning": not args.no_pruning,
                "enable_pushdown": not args.no_pushdown,
            },
            timeout=120,
        )
        if r.status_code != 200:
            print(f"ERROR ({r.status_code}): {r.text}", file=sys.stderr)
            return
        print_result(r.json())

    if args.execute:
        run_one(args.execute)
        return

    print(f"Connected to DDBMS Coordinator at {base}")
    print("Commands: SQL statements, :monitor, :top5 [daily|weekly|monthly], :quit")
    while True:
        try:
            line = input("ddb> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        if line in (":quit", ":q", "exit", "quit"):
            break
        if line == ":monitor":
            r = requests.get(f"{base}/api/monitor", timeout=15).json()
            rows = []
            for nid, n in r["dbms_nodes"].items():
                t = n.get("tables", {})
                rows.append(
                    {
                        "Node": nid,
                        "Host:Port": f"{n['host']}:{n['port']}",
                        "Role": n["role"],
                        "Status": n["status"],
                        "User": t.get("user", {}).get("rows", 0),
                        "Article": t.get("article", {}).get("rows", 0),
                        "Read": t.get("user_read", {}).get("rows", 0),
                        "BeRead": t.get("be_read", {}).get("rows", 0),
                        "PopRank": t.get("popular_rank", {}).get("rows", 0),
                    }
                )
            print(tabulate(rows, headers="keys", tablefmt="github"))
            print("Redis:", r["redis"])
            print("HDFS:", f"online={r['hdfs']['online']}, live_datanodes={len(r['hdfs']['live_datanodes'])}, files={r['hdfs']['files_total']}, used_mb={r['hdfs']['used_mb']}")
            continue
        if line.startswith(":top5"):
            parts = line.split()
            gran = parts[1] if len(parts) > 1 else "daily"
            r = requests.get(f"{base}/api/analytics/popular/top5", params={"granularity": gran}, timeout=30).json()
            print(f"Top-5 ({gran}, shard={r.get('popular_rank_shard')}, time={r.get('timing_ms')}):")
            for a in r.get("articles", []):
                print(f"  #{a['rank']} [aid={a['aid']}, {a['category']}] {a['title']} | reads={a['stats']['readNum']} | imgs={len(a['media']['images'])} | video={bool(a['media']['video'])}")
            continue
        run_one(line)


if __name__ == "__main__":
    main()
