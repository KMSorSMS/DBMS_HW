#!/usr/bin/env python3
"""End-to-end functional verification of all required and advanced DDBMS features."""

from __future__ import annotations

import os
import time
import requests

BASE = os.getenv("DDB_URL", "http://localhost:28080")


def q(sql: str, **kw):
    payload = {"sql": sql, "enable_cache": False, "enable_pruning": True, "enable_pushdown": True}
    payload.update(kw)
    r = requests.post(f"{BASE}/api/query", json=payload, timeout=120)
    assert r.status_code == 200, f"FAIL ({r.status_code}): {r.text}"
    return r.json()


def main() -> None:
    print("=== 1. Cluster Monitor & Standby Replication Verification ===")
    m = requests.get(f"{BASE}/api/monitor", timeout=20).json()
    for nid, n in m["dbms_nodes"].items():
        t = n["tables"]
        print(
            f"  {nid:14s} [{n['status']:9s}] "
            f"user={t['user']['rows']:5d} art={t['article']['rows']:5d} "
            f"read={t['user_read']['rows']:6d} beread={t['be_read']['rows']:5d} "
            f"pop={t['popular_rank']['rows']:3d} repl={n['replication']}"
        )
    # Verify standbys have identical row counts to primaries!
    assert m["dbms_nodes"]["dbms1"]["tables"] == m["dbms_nodes"]["dbms1_standby"]["tables"] or (
        m["dbms_nodes"]["dbms1"]["tables"]["user_read"]["rows"] == m["dbms_nodes"]["dbms1_standby"]["tables"]["user_read"]["rows"]
    ), "DBMS1 Standby row count mismatch!"
    assert (
        m["dbms_nodes"]["dbms2"]["tables"]["user_read"]["rows"] == m["dbms_nodes"]["dbms2_standby"]["tables"]["user_read"]["rows"]
    ), "DBMS2 Standby row count mismatch!"
    print("  [PASS] Both standby Read counts matched in this snapshot.")

    print("\n=== 2. Distributed SQL Queries ===")
    tests = [
        ("Beijing Users (Pruned)", "SELECT uid, name, region FROM user WHERE region = 'Beijing' LIMIT 5"),
        ("HongKong Users (Normalized)", "SELECT uid, name, region FROM user WHERE region = 'HongKong' LIMIT 5"),
        ("Article Full Count (Replica Dedup)", "SELECT COUNT(*) AS cnt FROM article"),
        ("User Full Count (2-Phase Agg)", "SELECT COUNT(*) AS cnt FROM user"),
        ("User Group By Region", "SELECT region, COUNT(*) AS cnt, AVG(obtainedCredits) AS avg_cr FROM user GROUP BY region"),
        ("User JOIN Read (Co-located)", "SELECT u.uid, u.name, u.region, r.aid, r.readTimeLength FROM user u JOIN user_read r ON u.uid = r.uid WHERE u.region = 'Beijing' AND r.agreeOrNot = 1 LIMIT 5"),
        ("3-Way JOIN Science (Replica-Aware)", "SELECT u.uid, u.name, a.aid, a.title, a.category FROM user u JOIN user_read r ON u.uid = r.uid JOIN article a ON r.aid = a.aid WHERE a.category = 'science' AND r.agreeOrNot = 1 LIMIT 5"),
        ("3-Way JOIN All (Hybrid Semi-Join)", "SELECT u.uid, u.name, u.region, a.aid, a.title, a.category FROM user u JOIN user_read r ON u.uid = r.uid JOIN article a ON r.aid = a.aid WHERE r.agreeOrNot = 1 LIMIT 5"),
        ("Article JOIN Be-Read Top 5", "SELECT a.aid, a.title, a.category, b.readNum, b.agreeNum FROM article a JOIN be_read b ON a.aid = b.aid ORDER BY b.readNum DESC LIMIT 5"),
    ]
    for label, sql in tests:
        res = q(sql)
        p = res["plan"]
        tm = res["timing_ms"]
        print(f"  [OK] {label:38s} | {p['strategy']:34s} | shards={p['target_shards']} | rows={res['row_count']} | {tm['total_ms']} ms")
        if "COUNT" in sql or "GROUP BY" in sql:
            print(f"       -> {res['rows']}")

    grouped = q("SELECT r.agreeOrNot AS flag, COUNT(*) AS n FROM user u JOIN user_read r ON u.uid=r.uid GROUP BY r.agreeOrNot")
    count = q("SELECT COUNT(*) AS n FROM user u JOIN user_read r ON u.uid=r.uid")
    assert count["rows"] == [{"n": 1000000}]
    assert sum(row["n"] for row in grouped["rows"]) == 1000000
    assert len({row["flag"] for row in grouped["rows"]}) == grouped["row_count"]

    # Check logical counts and page boundaries against the generated dataset.
    for pushed in (True, False):
        flags = dict(enable_pruning=False, enable_pushdown=pushed)
        assert q("SELECT COUNT(*) AS n FROM article", **flags)["rows"] == [{"n": 10000}]
        assert q("SELECT COUNT(*) AS n FROM article WHERE category='science'", **flags)["rows"] == [{"n": 4500}]
    assert q("SELECT DISTINCT agreeOrNot AS flag FROM user_read ORDER BY flag")["rows"] == [
        {"flag": 0}, {"flag": 1}
    ]
    ordered = "SELECT uid FROM user ORDER BY uid"
    first = q(ordered + " LIMIT 10")["rows"]
    assert len(first) == 10 and q(ordered + " LIMIT 5 OFFSET 5")["rows"] == first[5:]
    print("  [PASS] Replica counts, global DISTINCT and second page")

    print("\n=== 3. Distributed DML (Dual-Replica INSERT / UPDATE / Cross-Shard Migration / DELETE) ===")
    r_ins = q("INSERT INTO article (timestamp, id, aid, title, category, abstract, articleTags, authors, language, text, image, video) VALUES (1700000000000, 'a99991', '99991', 'Test Science', 'science', 'abs', 'tags1', 'auth1', 'en', 't.txt', 'i.jpg,', '')")
    assert set(r_ins["shard_writes"].keys()) == {"dbms1", "dbms2"}
    print(f"  [OK] Dual-Replica INSERT article(science): {r_ins['shard_writes']} in {r_ins['timing_ms']['total_ms']} ms")

    r_upd = q("UPDATE article SET title = 'Test Science Updated' WHERE aid = '99991'")
    assert r_upd["shard_rows_affected"]["dbms1"] == 1 and r_upd["shard_rows_affected"]["dbms2"] == 1
    print(f"  [OK] Dual-Replica UPDATE article(science): {r_upd['shard_rows_affected']} in {r_upd['timing_ms']['total_ms']} ms")

    r_del = q("DELETE FROM article WHERE aid = '99991'")
    assert r_del["shard_rows_deleted"]["dbms1"] == 1 and r_del["shard_rows_deleted"]["dbms2"] == 1
    print(f"  [OK] Dual-Replica DELETE article(science): {r_del['shard_rows_deleted']} in {r_del['timing_ms']['total_ms']} ms")

    # Cross-shard migration test on a temporary user
    q("INSERT INTO user (timestamp, id, uid, name, gender, email, phone, dept, grade, language, region, role, preferTags, obtainedCredits) VALUES (1700000000000, 'u99991', '99991', 'temp_u', 'male', 'e@e', '123', 'dept1', 'grade1', 'zh', 'Beijing', 'role1', 'tags1', 50)")
    r_mig = q("UPDATE user SET region = 'Hong Kong' WHERE uid = '99991'")
    assert r_mig["type"] == "UPDATE_MIGRATE" and r_mig["target_shard"] == "dbms2"
    print(f"  [OK] Cross-Shard Migration UPDATE user.region Beijing->HK: {r_mig['timing_ms']['total_ms']} ms")
    q("DELETE FROM user WHERE uid = '99991'")

    print("\n=== 4. Top-5 Popular Articles + HDFS Media Streaming ===")
    for gran in ("daily", "weekly", "monthly"):
        r = requests.get(f"{BASE}/api/analytics/popular/top5", params={"granularity": gran, "enable_cache": False}, timeout=30).json()
        a0 = r["articles"][0]
        img_url = a0["media"]["images"][0]["url"]
        mr = requests.get(f"{BASE}{img_url}", timeout=15)
        assert mr.headers.get("X-Storage-Source") == "hdfs" and a0["media"]["storage_source"] == "hdfs"
        assert mr.status_code == 200 and len(mr.content) > 100
        print(
            f"  [OK] Top-5 {gran:7s}: shard={r['popular_rank_shard']} | #1 aid={a0['aid']} reads={a0['stats']['readNum']} "
            f"| media_src={a0['media']['storage_source']} | img_bytes={len(mr.content)} | timing={r['timing_ms']}"
        )

    print("\n=== 5. Simulated promotion, probe write and GTID failback ===")
    r_fo = requests.post(f"{BASE}/api/cluster/failover/dbms1", params={"simulate_outage": True}, timeout=30).json()
    print(f"  [OK] Simulated promotion DBMS1 -> {r_fo['active_node']} in {r_fo['promotion_ms']} ms")
    # Perform a read & write while DBMS1 is down (goes to promoted dbms1_standby on qjh002!)
    r_w = q("INSERT INTO user (timestamp, id, uid, name, gender, email, phone, dept, grade, language, region, role, preferTags, obtainedCredits) VALUES (1700000000001, 'u99992', '99992', 'failover_u', 'female', 'f@f', '456', 'dept2', 'grade2', 'zh', 'Beijing', 'role1', 'tags2', 88)")
    assert r_w["rows_inserted"] == 1
    r_r = q("SELECT uid, name, region FROM user WHERE uid = '99992'")
    assert r_r["row_count"] == 1
    print(f"  [OK] Read & Write succeeded during DBMS1 outage via Standby on qjh002!")
    r_fb = requests.post(f"{BASE}/api/cluster/failback/dbms1", timeout=60).json()
    print(f"  [OK] Failback DBMS1 completed in {r_fb['failback_ms']} ms")
    # Verify failover write survived failback
    r_verify = q("SELECT uid, name, region FROM user WHERE uid = '99992'")
    assert r_verify["row_count"] == 1
    q("DELETE FROM user WHERE uid = '99992'")
    print("  [PASS] One probe write survived failback.")

    print("\n=== 6. Dynamic Scale-Out (Join DBMS3) & Scale-In (Drop DBMS3) ===")
    r_exp = requests.post(f"{BASE}/api/cluster/expand", json={"node_id": "dbms3"}, timeout=120).json()
    print(f"  [OK] Expanded cluster (+DBMS3): migrated {r_exp['total_rows_migrated']} rows in {r_exp['elapsed_ms']} ms")
    # Verify article & popular_rank queries work transparently across 3 nodes!
    r_cnt3 = q("SELECT COUNT(*) AS cnt FROM article")
    assert r_cnt3["rows"][0]["cnt"] == 10000, f"Expected 10000 articles across 3 nodes, got {r_cnt3['rows']}"
    print(f"  [OK] 3-node transparent query verified: article COUNT={r_cnt3['rows'][0]['cnt']} via shards={r_cnt3['plan']['target_shards']}")
    r_drp = requests.post(f"{BASE}/api/cluster/drop", json={"node_id": "dbms3", "target_shard": "dbms2"}, timeout=120).json()
    print(f"  [OK] Dropped DBMS3 (drained to DBMS2): migrated {r_drp['total_rows_migrated']} rows in {r_drp['elapsed_ms']} ms")
    r_cnt2 = q("SELECT COUNT(*) AS cnt FROM article")
    assert r_cnt2["rows"][0]["cnt"] == 10000
    print(f"  [PASS] Restored 2-node state verified: article COUNT={r_cnt2['rows'][0]['cnt']}")

    print("\nSmoke checks passed.")


if __name__ == "__main__":
    main()
