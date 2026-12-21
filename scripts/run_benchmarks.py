#!/usr/bin/env python3
"""Comprehensive Scientific Benchmark Suite & Figure Generator for DDBMS Report."""

from __future__ import annotations

import json
import os
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import requests

BASE = os.getenv("DDB_URL", "http://172.31.32.2:28080")
OUT_DIR = os.getenv("BENCH_OUT_DIR", "/app/report")
FIG_DIR = os.path.join(OUT_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

# Clean academic styling
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.grid": True,
    "grid.alpha": 0.28,
    "grid.linestyle": "--",
    "figure.dpi": 220,
})


def post_query(sql: str, cache: bool = False, pruning: bool = True, pushdown: bool = True) -> Dict[str, Any]:
    r = requests.post(
        f"{BASE}/api/query",
        json={"sql": sql, "enable_cache": cache, "enable_pruning": pruning, "enable_pushdown": pushdown},
        timeout=180,
    )
    r.raise_for_status()
    return r.json()


def bench_query_median(sql: str, runs: int = 5, cache: bool = False, pruning: bool = True, pushdown: bool = True) -> Dict[str, Any]:
    times = []
    last = None
    for _ in range(runs):
        res = post_query(sql, cache=cache, pruning=pruning, pushdown=pushdown)
        times.append(res["timing_ms"]["total_ms"])
        last = res
    return {
        "median_ms": round(statistics.median(times), 3),
        "mean_ms": round(statistics.mean(times), 3),
        "min_ms": round(min(times), 3),
        "max_ms": round(max(times), 3),
        "strategy": last["plan"]["strategy"],
        "target_shards": last["plan"]["target_shards"],
        "row_count": last.get("row_count", 0),
    }


def run_all_benchmarks() -> Dict[str, Any]:
    results: Dict[str, Any] = {}

    # ------------------------------------------------------------------
    # Exp 1: Bulk Load Comparison (LOAD DATA vs Batched INSERT) + HDFS Thread Scaling
    # ------------------------------------------------------------------
    print("[Exp 1] Bulk Load & HDFS Parallel Upload...")
    # Test Batched INSERT on User(10K) + Article(10K) + Read(50K sample extrapolated & exact 50K measured)
    # To avoid losing full 1M Read dataset, we test LOAD DATA full 1M (already measured, we re-measure cleanly!)
    r_load_full = requests.post(
        f"{BASE}/api/bulk-load",
        json={"method": "load_data", "upload_hdfs": False},
        timeout=300,
    ).json()

    # Measure Batched INSERT on User(10K) & Article(10K) directly via bulk_loader endpoint?
    # Let's test Batched INSERT on full User(10K) + Article(10K) + Read(1M)? Batched INSERT of 1M rows takes ~65s, totally doable!
    t0 = time.perf_counter()
    r_batch_full = requests.post(
        f"{BASE}/api/bulk-load",
        json={"method": "batched_insert", "upload_hdfs": False},
        timeout=300,
    ).json()
    print(f"  Batched INSERT full (10K+10K+1M): {r_batch_full['structured_total_sec']}s")
    print(f"  LOAD DATA full (10K+10K+1M):      {r_load_full['structured_total_sec']}s")

    # Re-populate Be-Read & Popular-Rank so tables are fresh & measure them cleanly
    r_beread = requests.post(f"{BASE}/api/analytics/populate-beread", timeout=180).json()
    r_pop = requests.post(f"{BASE}/api/analytics/populate-popular-rank", timeout=180).json()
    print(f"  Be-Read: {r_beread['timing_sec']} | Popular-Rank: {r_pop['elapsed_sec']}s")

    # HDFS parallel upload scaling (100 articles across 1, 4, 8, 16, 24 threads)
    hdfs_scaling = []
    for w in (1, 4, 8, 16, 24):
        hr = requests.post(
            f"{BASE}/api/hdfs/upload",
            json={"limit_articles": 100, "include_videos": True, "max_workers": w},
            timeout=180,
        ).json()
        if hr.get("errors") or not hr.get("files_uploaded"):
            raise RuntimeError(f"Incomplete media sample: {hr}")
        hdfs_scaling.append({"workers": w, **hr})
        print(f"  HDFS upload (100 arts, workers={w:2d}): {hr['elapsed_sec']}s, {hr['throughput_mb_s']} MB/s, {hr['files_per_sec']} files/s")

    results["bulk_load"] = {
        "load_data": r_load_full,
        "batched_insert": r_batch_full,
        "hdfs_scaling": hdfs_scaling,
    }
    results["analytics_populate"] = {
        "be_read": r_beread,
        "popular_rank": r_pop,
    }

    # ------------------------------------------------------------------
    # Exp 2: Single-Record DML Performance (INSERT / UPDATE / DELETE / Cross-Shard Migration)
    # ------------------------------------------------------------------
    print("\n[Exp 2] Single-Record DML Benchmarks...")
    dml_bench = {}
    # User INSERT/UPDATE/DELETE
    u_ins_t, u_upd_t, u_mig_t, u_del_t = [], [], [], []
    for i in range(10):
        uid = str(90000 + i)
        r1 = post_query(f"INSERT INTO user (timestamp, id, uid, name, gender, email, phone, dept, grade, language, region, role, preferTags, obtainedCredits) VALUES (1700000000000, 'u{uid}', '{uid}', 'bench_u{i}', 'male', 'e{i}@b', '100{i}', 'dept1', 'grade1', 'zh', 'Beijing', 'role1', 'tags1', 42)")
        u_ins_t.append(r1["timing_ms"]["total_ms"])
        r2 = post_query(f"UPDATE user SET obtainedCredits = 95 WHERE uid = '{uid}'")
        u_upd_t.append(r2["timing_ms"]["total_ms"])
        r3 = post_query(f"UPDATE user SET region = 'Hong Kong' WHERE uid = '{uid}'")
        u_mig_t.append(r3["timing_ms"]["total_ms"])
        r4 = post_query(f"DELETE FROM user WHERE uid = '{uid}'")
        u_del_t.append(r4["timing_ms"]["total_ms"])

    # Article(science, dual-replica) INSERT/UPDATE/DELETE
    a_ins_t, a_upd_t, a_del_t = [], [], []
    for i in range(10):
        aid = str(90000 + i)
        r1 = post_query(f"INSERT INTO article (timestamp, id, aid, title, category, abstract, articleTags, authors, language, text, image, video) VALUES (1700000000000, 'a{aid}', '{aid}', 'bench_sci{i}', 'science', 'abs', 'tags1', 'auth1', 'en', 't.txt', 'i.jpg,', '')")
        a_ins_t.append(r1["timing_ms"]["total_ms"])
        r2 = post_query(f"UPDATE article SET title = 'bench_sci_upd{i}' WHERE aid = '{aid}'")
        a_upd_t.append(r2["timing_ms"]["total_ms"])
        r3 = post_query(f"DELETE FROM article WHERE aid = '{aid}'")
        a_del_t.append(r3["timing_ms"]["total_ms"])

    # Read INSERT/UPDATE/DELETE (derived shard routing via uid->region)
    r_ins_t, r_upd_t, r_del_t = [], [], []
    for i in range(10):
        rid = f"rb{i}"
        r1 = post_query(f"INSERT INTO user_read (timestamp, id, uid, aid, readTimeLength, agreeOrNot, commentOrNot, shareOrNot, commentDetail) VALUES (1700000000000, '{rid}', '0', '0', 55, 1, 0, 1, 'bench')")
        r_ins_t.append(r1["timing_ms"]["total_ms"])
        r2 = post_query(f"UPDATE user_read SET readTimeLength = 88 WHERE id = '{rid}'")
        r_upd_t.append(r2["timing_ms"]["total_ms"])
        r3 = post_query(f"DELETE FROM user_read WHERE id = '{rid}'")
        r_del_t.append(r3["timing_ms"]["total_ms"])

    dml_bench = {
        "user": {
            "insert_ms": round(statistics.median(u_ins_t), 2),
            "update_ms": round(statistics.median(u_upd_t), 2),
            "cross_shard_migrate_ms": round(statistics.median(u_mig_t), 2),
            "delete_ms": round(statistics.median(u_del_t), 2),
        },
        "article_science_replicated": {
            "insert_ms": round(statistics.median(a_ins_t), 2),
            "update_ms": round(statistics.median(a_upd_t), 2),
            "delete_ms": round(statistics.median(a_del_t), 2),
        },
        "user_read": {
            "insert_ms": round(statistics.median(r_ins_t), 2),
            "update_ms": round(statistics.median(r_upd_t), 2),
            "delete_ms": round(statistics.median(r_del_t), 2),
        },
    }
    results["dml"] = dml_bench
    print("  DML medians (ms):", json.dumps(dml_bench))

    # ------------------------------------------------------------------
    # Exp 3: Query Optimization Ablation Study (Baseline vs Optimized vs +Redis Cache)
    # ------------------------------------------------------------------
    print("\n[Exp 3] Query Optimization Ablation Study...")
    requests.post(f"{BASE}/api/cache/flush", timeout=10)

    ablation_queries = [
        (
            "Q1: User (Beijing)",
            "SELECT uid, name, region, dept, obtainedCredits FROM user WHERE region = 'Beijing' AND obtainedCredits > 80 LIMIT 20",
        ),
        (
            "Q2: Article (Science)",
            "SELECT aid, title, category, authors FROM article WHERE category = 'science' AND language = 'en' LIMIT 20",
        ),
        (
            "Q3: User JOIN Read (Cond)",
            "SELECT u.uid, u.name, u.region, r.aid, r.readTimeLength FROM user u JOIN user_read r ON u.uid = r.uid WHERE u.region = 'Beijing' AND r.agreeOrNot = 1 LIMIT 20",
        ),
        (
            "Q4: 3-Way JOIN (Science)",
            "SELECT u.uid, u.name, a.aid, a.title, a.category FROM user u JOIN user_read r ON u.uid = r.uid JOIN article a ON r.aid = a.aid WHERE a.category = 'science' AND r.agreeOrNot = 1 LIMIT 20",
        ),
        (
            "Q5: 3-Way JOIN (All)",
            "SELECT u.uid, u.name, u.region, a.aid, a.title, a.category FROM user u JOIN user_read r ON u.uid = r.uid JOIN article a ON r.aid = a.aid WHERE r.agreeOrNot = 1 LIMIT 20",
        ),
        (
            "Q6: Article JOIN Be-Read",
            "SELECT a.aid, a.title, a.category, b.readNum, b.agreeNum FROM article a JOIN be_read b ON a.aid = b.aid ORDER BY b.readNum DESC LIMIT 10",
        ),
    ]

    ablation_results = []
    for label, sql in ablation_queries:
        # 1) Baseline: no pruning, no pushdown, no cache (use 2 runs for heavy joins to keep benchmark reasonable)
        base_runs = 2 if "JOIN" in label else 4
        b_res = bench_query_median(sql, runs=base_runs, cache=False, pruning=False, pushdown=False)
        # 2) Optimized (Pruning + Pushdown, no cache)
        o_res = bench_query_median(sql, runs=5, cache=False, pruning=True, pushdown=True)
        # 3) Full Stack (+ Redis Cache: warm once, then measure 10 hits)
        post_query(sql, cache=True, pruning=True, pushdown=True)
        c_res = bench_query_median(sql, runs=10, cache=True, pruning=True, pushdown=True)

        speedup_opt = round(b_res["median_ms"] / max(0.01, o_res["median_ms"]), 1)
        speedup_cache = round(b_res["median_ms"] / max(0.01, c_res["median_ms"]), 1)
        item = {
            "label": label,
            "sql": sql,
            "baseline_ms": b_res["median_ms"],
            "optimized_ms": o_res["median_ms"],
            "cached_ms": c_res["median_ms"],
            "opt_strategy": o_res["strategy"],
            "speedup_opt": speedup_opt,
            "speedup_cache": speedup_cache,
        }
        ablation_results.append(item)
        print(
            f"  {label:26s} | Base={b_res['median_ms']:8.2f}ms | Opt={o_res['median_ms']:7.2f}ms ({speedup_opt:5.1f}x) "
            f"| Cached={c_res['median_ms']:5.2f}ms ({speedup_cache:6.1f}x)"
        )
    results["ablation"] = ablation_results
    # The full-pull ablation is a stress control. Compare two pushed plans separately.
    if __package__:
        from .compare_q4 import compare
    else:
        from compare_q4 import compare
    results["q4_pushed_plans"] = compare(BASE)

    # ------------------------------------------------------------------
    # Exp 4: Top-5 Popular Articles + HDFS End-to-End (Cold vs Cached)
    # ------------------------------------------------------------------
    print("\n[Exp 4] Top-5 Popular Articles + HDFS Retrieval...")
    requests.post(f"{BASE}/api/cache/flush", timeout=10)
    top5_bench = {}
    for gran in ("daily", "weekly", "monthly"):
        cold_db, cold_hdfs, cold_tot = [], [], []
        for _ in range(5):
            r = requests.get(f"{BASE}/api/analytics/popular/top5", params={"granularity": gran, "enable_cache": False}, timeout=30).json()
            cold_db.append(r["timing_ms"]["db_join_ms"])
            cold_hdfs.append(r["timing_ms"]["hdfs_fetch_ms"])
            cold_tot.append(r["timing_ms"]["total_ms"])
        # Warm cache once then measure 10 cached calls
        requests.get(f"{BASE}/api/analytics/popular/top5", params={"granularity": gran, "enable_cache": True}, timeout=30)
        cached_tot = []
        for _ in range(10):
            r = requests.get(f"{BASE}/api/analytics/popular/top5", params={"granularity": gran, "enable_cache": True}, timeout=30).json()
            cached_tot.append(r["timing_ms"]["total_ms"])
        top5_bench[gran] = {
            "db_join_ms": round(statistics.median(cold_db), 2),
            "hdfs_fetch_ms": round(statistics.median(cold_hdfs), 2),
            "cold_total_ms": round(statistics.median(cold_tot), 2),
            "cached_total_ms": round(statistics.median(cached_tot), 2),
        }
        print(f"  Top-5 {gran:7s}: {top5_bench[gran]}")
    results["top5_popular"] = top5_bench

    # ------------------------------------------------------------------
    # Exp 5: Concurrent Throughput & Latency Scalability (Cache OFF vs Cache ON)
    # ------------------------------------------------------------------
    print("\n[Exp 5] Concurrent Scalability (1, 4, 8, 16, 32, 64 threads)...")
    workload_sqls = [
        "SELECT uid, name, region, obtainedCredits FROM user WHERE region = 'Beijing' LIMIT 10",
        "SELECT aid, title, category FROM article WHERE category = 'science' LIMIT 10",
        "SELECT u.uid, u.name, r.aid, r.readTimeLength FROM user u JOIN user_read r ON u.uid = r.uid WHERE u.region = 'Hong Kong' AND r.agreeOrNot = 1 LIMIT 10",
        "SELECT a.aid, a.title, b.readNum FROM article a JOIN be_read b ON a.aid = b.aid ORDER BY b.readNum DESC LIMIT 10",
        "SELECT region, COUNT(*) AS cnt FROM user GROUP BY region",
    ]
    concurrency_results = []
    for cache_mode in (False, True):
        if cache_mode:
            # Warm cache
            for s in workload_sqls:
                post_query(s, cache=True)
        for workers in (1, 4, 8, 16, 32, 64):
            total_reqs = max(40, workers * 8)
            lats: List[float] = []

            def _task(idx: int) -> float:
                sql = workload_sqls[idx % len(workload_sqls)]
                t_req = time.perf_counter()
                post_query(sql, cache=cache_mode, pruning=True, pushdown=True)
                return (time.perf_counter() - t_req) * 1000.0

            t0 = time.perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as pool:
                lats = list(pool.map(_task, range(total_reqs)))
            elapsed = time.perf_counter() - t0
            lats.sort()
            qps = round(total_reqs / elapsed, 1)
            p50 = round(lats[int(len(lats) * 0.50)], 2)
            p95 = round(lats[min(len(lats) - 1, int(len(lats) * 0.95))], 2)
            rec = {"cache": cache_mode, "workers": workers, "qps": qps, "p50_ms": p50, "p95_ms": p95}
            concurrency_results.append(rec)
            print(f"  cache={str(cache_mode):5s} workers={workers:2d} -> QPS={qps:7.1f} | P50={p50:6.2f}ms | P95={p95:6.2f}ms")
    results["concurrency"] = concurrency_results

    # ------------------------------------------------------------------
    # Exp 6: High Availability (Cross-Host Hot-Standby Failover/Failback) & Elastic Scaling
    # ------------------------------------------------------------------
    print("\n[Exp 6] Simulated promotion/Failback & Dynamic Expansion/Dropping...")
    ha_trials = []
    for shard in ("dbms1", "dbms2"):
        fo_times, fb_times = [], []
        for _ in range(3):
            r_fo = requests.post(f"{BASE}/api/cluster/failover/{shard}", params={"simulate_outage": True}, timeout=30).json()
            if r_fo.get("mode") != "simulation":
                raise RuntimeError(f"Expected a simulated promotion: {r_fo}")
            fo_times.append(r_fo["promotion_ms"])
            # Verify query still works during outage
            post_query("SELECT COUNT(*) AS c FROM user", cache=False)
            r_fb = requests.post(f"{BASE}/api/cluster/failback/{shard}", timeout=60).json()
            fb_times.append(r_fb["failback_ms"])
            time.sleep(0.5)
        ha_trials.append({
            "shard": shard,
            "mode": "simulation", "includes_detection": False,
            "failover_median_ms": round(statistics.median(fo_times), 2),
            "failover_runs_ms": fo_times,
            "failback_median_ms": round(statistics.median(fb_times), 2),
            "failback_runs_ms": fb_times,
        })
        print(f"  HA {shard}: simulated promotion={statistics.median(fo_times):.2f}ms, failback={statistics.median(fb_times):.2f}ms")

    # Scale-out & Scale-in trials (n=3)
    exp_runs, drop_runs = [], []
    last_exp_detail, last_drop_detail = None, None
    for _ in range(3):
        r_e = requests.post(f"{BASE}/api/cluster/expand", json={"node_id": "dbms3"}, timeout=120).json()
        exp_runs.append(r_e["elapsed_ms"])
        last_exp_detail = r_e
        r_d = requests.post(f"{BASE}/api/cluster/drop", json={"node_id": "dbms3", "target_shard": "dbms2"}, timeout=120).json()
        drop_runs.append(r_d["elapsed_ms"])
        last_drop_detail = r_d

    scaling_res = {
        "expand_median_ms": round(statistics.median(exp_runs), 2),
        "expand_runs_ms": exp_runs,
        "expand_rows": last_exp_detail["total_rows_migrated"],
        "expand_fragments": last_exp_detail["migrations"],
        "drop_median_ms": round(statistics.median(drop_runs), 2),
        "drop_runs_ms": drop_runs,
        "drop_rows": last_drop_detail["total_rows_migrated"],
        "drop_fragments": last_drop_detail["migrations"],
    }
    print(f"  Scale-out (+DBMS3): {scaling_res['expand_median_ms']}ms ({scaling_res['expand_rows']} rows)")
    print(f"  Scale-in  (-DBMS3): {scaling_res['drop_median_ms']}ms ({scaling_res['drop_rows']} rows)")

    results["ha_and_scaling"] = {"failover": ha_trials, "scaling": scaling_res}

    # Final cluster snapshot
    results["cluster_snapshot"] = requests.get(f"{BASE}/api/monitor", timeout=20).json()

    out_json = os.path.join(OUT_DIR, "benchmark_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved raw benchmark results to {out_json}")
    return results


# ======================================================================
# Publication-Quality Figure Generation
# ======================================================================

def generate_figures(res: Dict[str, Any]) -> None:
    # Fig 1: Bulk Load (LOAD DATA vs Batched INSERT) + HDFS Parallel Upload Scaling
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
    tables = ["User\n(10K)", "Article\n(10K)", "Read\n(1M)"]
    ld = [
        res["bulk_load"]["load_data"]["user"]["elapsed_sec"],
        res["bulk_load"]["load_data"]["article"]["elapsed_sec"],
        res["bulk_load"]["load_data"]["user_read"]["elapsed_sec"],
    ]
    bi = [
        res["bulk_load"]["batched_insert"]["user"]["elapsed_sec"],
        res["bulk_load"]["batched_insert"]["article"]["elapsed_sec"],
        res["bulk_load"]["batched_insert"]["user_read"]["elapsed_sec"],
    ]
    x = np.arange(len(tables))
    w = 0.35
    b1 = ax1.bar(x - w / 2, bi, w, label="Batched INSERT (2K/batch)", color="#94a3b8", edgecolor="#334155")
    b2 = ax1.bar(x + w / 2, ld, w, label="Parallel LOAD DATA INFILE", color="#0284c7", edgecolor="#0f172a")
    ax1.set_xticks(x)
    ax1.set_xticklabels(tables)
    ax1.set_ylabel("Bulk Load Time (seconds)")
    ax1.set_title("(a) Structured Sharded Bulk Load Performance")
    ax1.legend(frameon=True, fontsize=8.5)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax1.annotate(f"{h:.2f}s", (bar.get_x() + bar.get_width() / 2, h),
                     ha="center", va="bottom", fontsize=8, xytext=(0, 2), textcoords="offset points")

    hs = res["bulk_load"]["hdfs_scaling"]
    ws = [d["workers"] for d in hs]
    mbps = [d["throughput_mb_s"] for d in hs]
    fps = [d["files_per_sec"] for d in hs]
    ax2.plot(ws, mbps, marker="o", linewidth=2.2, color="#0d9488", label="Throughput (MB/s)")
    ax2.set_xlabel("Concurrent WebHDFS Upload Workers")
    ax2.set_ylabel("Throughput (MB/s)", color="#0d9488")
    ax2.tick_params(axis="y", labelcolor="#0d9488")
    ax2.set_xticks(ws)
    ax2.set_title("(b) Cross-Host HDFS Upload Scaling (2x Replicated)")
    ax2b = ax2.twinx()
    ax2b.plot(ws, fps, marker="s", linestyle="--", linewidth=2.0, color="#7c3aed", label="Files/sec")
    ax2b.set_ylabel("Files / sec", color="#7c3aed")
    ax2b.tick_params(axis="y", labelcolor="#7c3aed")
    ax2b.grid(False)
    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2b.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, loc="lower right", fontsize=8.5)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig1_bulkload_hdfs.png"), dpi=220)
    plt.close()

    # Fig 2: Query Optimization Ablation Study (Log Scale)
    fig, ax = plt.subplots(figsize=(10.5, 4.3))
    abl = res["ablation"]
    labels = [a["label"].replace(": ", "\n") for a in abl]
    base_v = [a["baseline_ms"] for a in abl]
    opt_v = [a["optimized_ms"] for a in abl]
    cac_v = [a["cached_ms"] for a in abl]
    x = np.arange(len(labels))
    w = 0.26
    r1 = ax.bar(x - w, base_v, w, label="Baseline (No Pruning/Pushdown)", color="#ef4444", alpha=0.85)
    r2 = ax.bar(x, opt_v, w, label="Optimized (Pruning + Pushdown/Co-located)", color="#0284c7", alpha=0.92)
    r3 = ax.bar(x + w, cac_v, w, label="Full Stack (+ Redis Cache)", color="#16a34a", alpha=0.92)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("Query Latency (ms, log scale)")
    ax.set_title("Distributed SQL Query Optimization Ablation Study (Cross-Host qjh000 <-> qjh002)")
    ax.legend(frameon=True, loc="upper left", fontsize=8.5)
    for bars in (r1, r2, r3):
        for bar in bars:
            h = bar.get_height()
            txt = f"{h:.0f}" if h >= 100 else (f"{h:.1f}" if h >= 10 else f"{h:.2f}")
            ax.annotate(txt, (bar.get_x() + bar.get_width() / 2, h),
                        ha="center", va="bottom", fontsize=7.2, xytext=(0, 2), textcoords="offset points")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig2_ablation_queries.png"), dpi=220)
    plt.close()

    # Fig 3: Concurrent Throughput & Latency Scalability
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
    c_off = [c for c in res["concurrency"] if not c["cache"]]
    c_on = [c for c in res["concurrency"] if c["cache"]]
    ws = [c["workers"] for c in c_off]
    ax1.plot(ws, [c["qps"] for c in c_off], marker="o", linewidth=2.2, color="#0284c7", label="DB Direct (Cache OFF)")
    ax1.plot(ws, [c["qps"] for c in c_on], marker="s", linewidth=2.2, color="#16a34a", label="Redis Cache ON")
    ax1.set_xlabel("Concurrent Client Threads")
    ax1.set_ylabel("Throughput (Queries / sec)")
    ax1.set_title("(a) System Throughput Scaling")
    ax1.set_xticks(ws)
    ax1.legend()

    ax2.plot(ws, [c["p50_ms"] for c in c_off], marker="o", linewidth=2.0, color="#0284c7", label="Cache OFF (P50)")
    ax2.plot(ws, [c["p95_ms"] for c in c_off], marker="^", linestyle="--", linewidth=1.8, color="#f59e0b", label="Cache OFF (P95)")
    ax2.plot(ws, [c["p50_ms"] for c in c_on], marker="s", linewidth=2.0, color="#16a34a", label="Cache ON (P50)")
    ax2.plot(ws, [c["p95_ms"] for c in c_on], marker="v", linestyle="--", linewidth=1.8, color="#10b981", label="Cache ON (P95)")
    ax2.set_xlabel("Concurrent Client Threads")
    ax2.set_ylabel("End-to-End Latency (ms)")
    ax2.set_title("(b) Tail Latency under Concurrent Load")
    ax2.set_xticks(ws)
    ax2.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig3_concurrency_scaling.png"), dpi=220)
    plt.close()

    # Fig 4: Analytical Procedures & Top-5 Popular Articles Breakdown
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
    br = res["analytics_populate"]["be_read"]["timing_sec"]
    pr_sec = res["analytics_populate"]["popular_rank"]["elapsed_sec"]
    stages = ["Shard Pushdown\nAgg", "Coordinator\nMerge", "Sharded Bulk\nWrite", "Be-Read\nTotal", "Popular-Rank\n(139 Buckets)"]
    vals = [br["shard_pushdown_agg"], br["coordinator_merge"], br["sharded_bulk_write"], br["total"], pr_sec]
    colors = ["#38bdf8", "#818cf8", "#0284c7", "#0f766e", "#7c3aed"]
    bars = ax1.bar(stages, vals, color=colors, edgecolor="#1e293b", width=0.58)
    ax1.set_ylabel("Execution Time (seconds)")
    ax1.set_title("(a) Derived Table Computation (1M Read Records)")
    ax1.tick_params(axis="x", labelsize=8)
    for bar in bars:
        h = bar.get_height()
        ax1.annotate(f"{h:.2f}s", (bar.get_x() + bar.get_width() / 2, h),
                     ha="center", va="bottom", fontsize=8, xytext=(0, 2), textcoords="offset points")

    grans = ["Daily\n(DBMS1)", "Weekly\n(DBMS2)", "Monthly\n(DBMS2)"]
    gkeys = ["daily", "weekly", "monthly"]
    db_j = [res["top5_popular"][k]["db_join_ms"] for k in gkeys]
    hd_f = [res["top5_popular"][k]["hdfs_fetch_ms"] for k in gkeys]
    ca_t = [res["top5_popular"][k]["cached_total_ms"] for k in gkeys]
    x = np.arange(len(grans))
    w = 0.34
    ax2.bar(x - w / 2, db_j, w, label="DB Join (Pop+BeRead+Art)", color="#0284c7")
    ax2.bar(x - w / 2, hd_f, w, bottom=db_j, label="HDFS Media Fetch", color="#f59e0b")
    b_c = ax2.bar(x + w / 2, ca_t, w, label="Redis Cached End-to-End", color="#16a34a")
    ax2.set_xticks(x)
    ax2.set_xticklabels(grans)
    ax2.set_ylabel("Latency (ms)")
    ax2.set_title("(b) Top-5 Popular Articles + HDFS Retrieval")
    ax2.legend(fontsize=8)
    for i in range(len(grans)):
        tot = db_j[i] + hd_f[i]
        ax2.annotate(f"{tot:.1f}ms", (x[i] - w / 2, tot), ha="center", va="bottom", fontsize=8, xytext=(0, 2), textcoords="offset points")
        ax2.annotate(f"{ca_t[i]:.2f}ms", (x[i] + w / 2, ca_t[i]), ha="center", va="bottom", fontsize=8, xytext=(0, 2), textcoords="offset points")

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig4_analytics_top5.png"), dpi=220)
    plt.close()

    # Fig 5: High Availability Failover & Elastic Scaling Migration
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
    fo_list = res["ha_and_scaling"]["failover"]
    sh_labels = ["DBMS1\n(qjh000 -> qjh002)", "DBMS2\n(qjh002 -> qjh000)"]
    fo_ms = [f["failover_median_ms"] for f in fo_list]
    fb_ms = [f["failback_median_ms"] for f in fo_list]
    x = np.arange(2)
    w = 0.34
    b1 = ax1.bar(x - w / 2, fo_ms, w, label="Simulated promotion", color="#ef4444")
    b2 = ax1.bar(x + w / 2, fb_ms, w, label="GTID failback", color="#10b981")
    ax1.set_yscale("log")
    ax1.set_xticks(x)
    ax1.set_xticklabels(sh_labels)
    ax1.set_ylabel("Duration (ms, log scale)")
    ax1.set_title("(a) Simulated promotion and GTID failback")
    ax1.legend(fontsize=8.5)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax1.annotate(f"{h:.1f}ms", (bar.get_x() + bar.get_width() / 2, h),
                     ha="center", va="bottom", fontsize=8, xytext=(0, 2), textcoords="offset points")

    sc = res["ha_and_scaling"]["scaling"]
    frags = [m["fragment_id"].replace("_", "\n") for m in sc["expand_fragments"]]
    exp_f_ms = [m["elapsed_ms"] for m in sc["expand_fragments"]]
    # Match drop fragments by fragment_id
    drop_map = {m["fragment_id"]: m["elapsed_ms"] for m in sc["drop_fragments"]}
    drop_f_ms = [drop_map.get(m["fragment_id"], 0) for m in sc["expand_fragments"]]
    x2 = np.arange(len(frags))
    b3 = ax2.bar(x2 - w / 2, exp_f_ms, w, label="Scale-Out (DBMS2 -> DBMS3)", color="#0284c7")
    b4 = ax2.bar(x2 + w / 2, drop_f_ms, w, label="Scale-In (DBMS3 -> DBMS2)", color="#f59e0b")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(frags, fontsize=8)
    ax2.set_ylabel("Migration Time (ms)")
    ax2.set_title(f"(b) Live Fragment Migration ({sc['expand_rows']:,} Total Rows)")
    ax2.legend(fontsize=8)
    for bar in list(b3) + list(b4):
        h = bar.get_height()
        ax2.annotate(f"{h:.0f}ms", (bar.get_x() + bar.get_width() / 2, h),
                     ha="center", va="bottom", fontsize=7.5, xytext=(0, 2), textcoords="offset points")

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig5_ha_scaling.png"), dpi=220)
    plt.close()

    # Fig 6: System Architecture Diagram (Two-Host Distributed Data Center)
    fig, ax = plt.subplots(figsize=(11.4, 6.4))
    ax.set_xlim(0, 11.4)
    ax.set_ylim(0, 6.5)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc="#f8fafc", ec="#334155", tc="#0f172a", title_size=8.8):
        rect = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.12",
                                       facecolor=fc, edgecolor=ec, linewidth=1.5)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.16, title, ha="center", va="top", fontsize=title_size, fontweight="bold", color=tc)
        if body:
            ax.text(x + w / 2, y + (h - 0.34) / 2 + 0.04, body, ha="center", va="center", fontsize=7.5, color="#334155")

    ax.text(5.7, 6.32, "System Architecture of the Two-Host Containerized Distributed Database System",
            ha="center", va="top", fontsize=12.0, fontweight="bold", color="#0f172a")

    # Top Client Layer
    box(0.35, 5.10, 5.0, 0.85, "Web Console & Live Monitoring Dashboard (:28080)",
        "Cluster Telemetry  |  SQL Plan Visualizer  |  Top-5 HDFS Media  |  HA & Scaling", fc="#e0f2fe", ec="#0284c7")
    box(6.05, 5.10, 5.0, 0.85, "Interactive CLI Client & Benchmark Suite",
        "Distributed SQL Shell  |  Concurrent Load Driver  |  REST / JSON API", fc="#e0f2fe", ec="#0284c7")

    # DC1 Container Box (qjh000)
    dc1 = mpatches.FancyBboxPatch((0.25, 0.25), 5.05, 4.45, boxstyle="round,pad=0.06,rounding_size=0.15",
                                  facecolor="#f8fafc", edgecolor="#0369a1", linewidth=1.9, linestyle="--")
    ax.add_patch(dc1)
    ax.text(2.775, 4.58, "Data Center 1: Host qjh000 (172.31.32.2 · Docker Compose)",
            ha="center", va="top", fontsize=9.0, fontweight="bold", color="#0369a1")

    # DC2 Container Box (qjh002)
    dc2 = mpatches.FancyBboxPatch((6.10, 0.25), 5.05, 4.45, boxstyle="round,pad=0.06,rounding_size=0.15",
                                  facecolor="#f8fafc", edgecolor="#6d28d9", linewidth=1.9, linestyle="--")
    ax.add_patch(dc2)
    ax.text(8.625, 4.58, "Data Center 2: Host qjh002 (172.31.35.36 · Docker Compose)",
            ha="center", va="top", fontsize=9.0, fontweight="bold", color="#6d28d9")

    # Inside DC1
    box(0.45, 3.30, 3.00, 0.98, "Distributed Coordinator (:28080)",
        "sqlglot Parser · Partition Pruning\nPredicate/Join Pushdown · Auto-Failover", fc="#ede9fe", ec="#7c3aed")
    box(3.65, 3.30, 1.45, 0.98, "Redis 7 Cache",
        ":26379\nO(1) Version\nInvalidation", fc="#dcfce7", ec="#16a34a")
    box(0.45, 1.75, 2.25, 1.25, "DBMS1 Primary (:23301)",
        "User (Beijing) · Read (BJ)\nArticle (sci) · Be-Read (sci)\nPopular-Rank (daily)", fc="#dbeafe", ec="#2563eb")
    box(2.85, 1.75, 2.25, 1.25, "DBMS2-Standby (:23304)",
        "MySQL 8.0 Hot Standby\nGTID Replica of DBMS2\n(Auto-Promote on Outage)", fc="#fef3c7", ec="#d97706")
    box(0.45, 0.45, 4.65, 1.00, "Hadoop HDFS 3.3.6 — NameNode (:29870) + DataNode 1 (:29864)",
        "WebHDFS Datapath Separation · Replication Factor = 2 · Text / Images / Video", fc="#ccfbf1", ec="#0d9488")

    # Inside DC2 (align Standby on left & Primary on right? Even cleaner: DBMS1-Standby top-left, DBMS2 top-right!)
    box(6.30, 3.05, 2.25, 1.23, "DBMS2 Primary (:23302)",
        "User (HK) · Read (HK)\nArticle (sci+tech) · Be-Read\nPop-Rank (weekly/monthly)", fc="#dbeafe", ec="#2563eb")
    box(8.70, 3.05, 2.25, 1.23, "DBMS1-Standby (:23303)",
        "MySQL 8.0 Hot Standby\nGTID Replica of DBMS1\n(Cross-Host Failover)", fc="#fef3c7", ec="#d97706")
    box(6.30, 1.75, 4.65, 1.05, "DBMS3 Elastic Expansion Node (:23305)",
        "Dynamic Scale-Out (Join Cluster + Online Fragment Migration) & Graceful Drop", fc="#fce7f3", ec="#db2777")
    box(6.30, 0.45, 4.65, 1.00, "Hadoop HDFS 3.3.6 — DataNode 2 (:29865)",
        "Cross-Host Block Replica 2 · Direct WebHDFS 307 Redirect Streaming", fc="#ccfbf1", ec="#0d9488")

    # Clean non-overlapping arrows
    arrow_kw = dict(arrowstyle="-|>", lw=1.4, color="#334155")
    ax.annotate("", xy=(1.95, 4.34), xytext=(2.85, 5.04), arrowprops=arrow_kw)
    ax.annotate("", xy=(2.40, 4.34), xytext=(8.55, 5.04), arrowprops=arrow_kw)
    ax.annotate("", xy=(3.60, 3.79), xytext=(3.50, 3.79), arrowprops=dict(arrowstyle="<->", lw=1.5, color="#16a34a"))

    # Center Inter-DC Link Badges (in the clean 5.30..6.10 corridor!)
    ax.annotate("", xy=(6.24, 3.65), xytext=(5.15, 2.55),
                arrowprops=dict(arrowstyle="<-", lw=1.7, color="#d97706", linestyle="--"))
    ax.annotate("", xy=(6.24, 2.38), xytext=(5.15, 2.38),
                arrowprops=dict(arrowstyle="<->", lw=1.5, color="#2563eb"))
    ax.annotate("", xy=(6.24, 0.95), xytext=(5.15, 0.95),
                arrowprops=dict(arrowstyle="<->", lw=1.8, color="#0d9488"))

    ax.text(5.70, 3.92, "Cross-Host\nGTID\nSync", ha="center", va="center", fontsize=7.0, fontweight="bold", color="#b45309",
            bbox=dict(boxstyle="round,pad=0.2", fc="#fffbeb", ec="#d97706", lw=0.8))
    ax.text(5.70, 2.10, "10G LAN\nSQL/Mig", ha="center", va="center", fontsize=7.0, fontweight="bold", color="#1d4ed8",
            bbox=dict(boxstyle="round,pad=0.2", fc="#eff6ff", ec="#2563eb", lw=0.8))
    ax.text(5.70, 1.28, "HDFS 2x\nBlocks", ha="center", va="center", fontsize=7.0, fontweight="bold", color="#0f766e",
            bbox=dict(boxstyle="round,pad=0.2", fc="#f0fdfa", ec="#0d9488", lw=0.8))

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig6_architecture.png"), dpi=220)
    plt.close()
    print(f"Generated all 6 publication-quality figures in {FIG_DIR}")


if __name__ == "__main__":
    data = run_all_benchmarks()
    generate_figures(data)
