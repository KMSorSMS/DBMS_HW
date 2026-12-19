#!/usr/bin/env python3
"""Regenerate all 6 publication-quality figures from benchmark_results.json with polished layout."""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

IN_JSON = sys.argv[1] if len(sys.argv) > 1 else "/tmp/benchmark_results.json"
FIG_DIR = sys.argv[2] if len(sys.argv) > 2 else "/tmp/figures_out"
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.8,
    "axes.titlesize": 11.2,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.0,
    "axes.edgecolor": "#475569",
    "axes.linewidth": 0.9,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
    "grid.color": "#94a3b8",
    "figure.dpi": 260,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.12,
})


def generate_figures(res: Dict[str, Any]) -> None:
    # =========================================================================
    # Fig 1: Bulk Load (LOAD DATA vs Batched INSERT) + HDFS Parallel Upload Scaling
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.35))
    tables = ["User\n(10K rows)", "Article\n(10K, 2x sci)", "Read\n(1M rows)"]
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
    b1 = ax1.bar(x - w / 2, bi, w, label="Batched INSERT (2K/batch, 23.02s total)", color="#94a3b8", edgecolor="#334155", linewidth=0.9, zorder=3)
    b2 = ax1.bar(x + w / 2, ld, w, label="Parallel LOAD DATA INFILE (18.22s total)", color="#0284c7", edgecolor="#0f172a", linewidth=0.9, zorder=3)
    ax1.set_xticks(x)
    ax1.set_xticklabels(tables)
    ax1.set_ylabel("Bulk Load Duration (seconds)")
    ax1.set_ylim(0, 26.8)
    ax1.set_title("(a) Structured Sharded Bulk Load (1.02M Rows)", pad=10)
    ax1.legend(frameon=True, facecolor="white", framealpha=0.95, fontsize=8.3, loc="upper left")
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax1.annotate(
            f"{h:.2f}s",
            (bar.get_x() + bar.get_width() / 2, h),
            ha="center", va="bottom", fontsize=8.3, fontweight="bold",
            color="#1e293b", xytext=(0, 3), textcoords="offset points",
        )
    ax1.annotate(
        "-20.8% faster\n(57.3K rows/s on Read)",
        xy=(2 + w / 2, ld[2] + 0.3), xytext=(0.22, 13.8),
        fontsize=8.3, fontweight="bold", color="#0369a1",
        bbox=dict(boxstyle="round,pad=0.35", fc="#e0f2fe", ec="#0284c7", lw=0.9),
        arrowprops=dict(arrowstyle="-|>", color="#0284c7", lw=1.2, connectionstyle="arc3,rad=-0.16"),
    )

    # Panel (b): Clean single-metric bars for Throughput with both MB/s & files/s annotated (zero line-text overlap!)
    hs = res["bulk_load"]["hdfs_scaling"]
    ws = [d["workers"] for d in hs]
    mbps = [d["throughput_mb_s"] for d in hs]
    fps = [d["files_per_sec"] for d in hs]
    x2 = np.arange(len(ws))
    bar_colors = ["#14b8a6" if wv != 8 else "#0f766e" for wv in ws]
    bars2 = ax2.bar(x2, mbps, width=0.56, color=bar_colors, edgecolor="#134e4a", linewidth=0.95, alpha=0.92, zorder=3)
    ax2.set_xticks(x2)
    ax2.set_xticklabels([f"{wv}w" for wv in ws])
    ax2.set_xlabel("Concurrent WebHDFS Upload Workers")
    ax2.set_ylabel("Upload Throughput (MB/s)")
    ax2.set_ylim(0, 326)
    ax2.set_title("(b) Cross-Host HDFS Upload Scaling (RF = 2)", pad=10)
    for idx, (bar, m, f) in enumerate(zip(bars2, mbps, fps)):
        h = bar.get_height()
        lbl = f"{m:.1f} MB/s\n({f:.0f} f/s)"
        ax2.annotate(
            lbl,
            (bar.get_x() + bar.get_width() / 2, h),
            ha="center", va="bottom", fontsize=7.8,
            fontweight="bold" if ws[idx] == 8 else "normal",
            color="#0f766e" if ws[idx] == 8 else "#1e293b",
            xytext=(0, 4), textcoords="offset points",
        )
    ax2.annotate(
        "Peak: 4.6x vs 1w\n(Optimal 8 workers)",
        xy=(1.72, mbps[2] + 6), xytext=(0.02, 260),
        fontsize=8.2, fontweight="bold", color="#0f766e",
        bbox=dict(boxstyle="round,pad=0.32", fc="#ccfbf1", ec="#0d9488", lw=0.9),
        arrowprops=dict(arrowstyle="-|>", color="#0d9488", lw=1.2, connectionstyle="arc3,rad=-0.10"),
    )

    plt.tight_layout(w_pad=2.2)
    plt.savefig(os.path.join(FIG_DIR, "fig1_bulkload_hdfs.png"), dpi=260)
    plt.close()

    # =========================================================================
    # Fig 2: Query Optimization Ablation Study (Log Scale + Speedup Badges)
    # =========================================================================
    fig, ax = plt.subplots(figsize=(11.2, 4.7))
    abl = res["ablation"]
    labels = [
        "Q1: User\n(Beijing, >80)",
        "Q2: Article\n(Science, en)",
        "Q3: User ⋈ Read\n(BJ, agree=1)",
        "Q4: 3-Way JOIN\n(Science, agree=1)",
        "Q5: 3-Way JOIN\n(All Categories)",
        "Q6: Article ⋈\nBe-Read Top-10",
    ]
    base_v = [a["baseline_ms"] for a in abl]
    opt_v = [a["optimized_ms"] for a in abl]
    cac_v = [a["cached_ms"] for a in abl]
    sp_opt = [a["speedup_opt"] for a in abl]

    x = np.arange(len(labels))
    w = 0.26
    r1 = ax.bar(x - w, base_v, w, label="Baseline (Full Table Pull, No Pruning/Pushdown)", color="#ef4444", edgecolor="#991b1b", linewidth=0.8, alpha=0.88, zorder=3)
    r2 = ax.bar(x, opt_v, w, label="Optimized (Partition Pruning + Replica-Aware Co-located Pushdown)", color="#0284c7", edgecolor="#075985", linewidth=0.8, alpha=0.94, zorder=3)
    r3 = ax.bar(x + w, cac_v, w, label="Full Stack (+ Redis 7 O(1) Versioned Cache)", color="#16a34a", edgecolor="#166534", linewidth=0.8, alpha=0.94, zorder=3)

    ax.set_yscale("log")
    ax.set_ylim(0.22, 6.8e5)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.8)
    ax.set_ylabel("Median Query Latency (ms, log scale)")
    ax.set_title("Distributed SQL Query Optimization Ablation Study (Cross-Host qjh000 <-> qjh002)", pad=32)
    ax.legend(
        frameon=True, facecolor="white", edgecolor="#cbd5e1", framealpha=0.98,
        loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=3, fontsize=8.0, columnspacing=1.2,
    )

    for bars in (r1, r2, r3):
        for bar in bars:
            h = bar.get_height()
            txt = f"{h:,.0f}" if h >= 100 else (f"{h:.1f}" if h >= 10 else f"{h:.2f}")
            ax.annotate(
                txt,
                (bar.get_x() + bar.get_width() / 2, h),
                ha="center", va="bottom", fontsize=7.6, fontweight="bold",
                color="#0f172a", xytext=(0, 3), textcoords="offset points",
            )

    # Crisp speedup pills above each query group
    for idx, (bv, sp) in enumerate(zip(base_v, sp_opt)):
        sp_txt = f"{sp:,.0f}x Opt" if sp >= 1000 else f"{sp:.0f}x Opt"
        y_pill = bv * 2.8 if bv > 1000 else bv * 3.4
        ax.text(
            x[idx], y_pill, sp_txt,
            ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#075985",
            bbox=dict(boxstyle="round,pad=0.22", fc="#e0f2fe", ec="#0284c7", lw=0.85),
        )

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig2_ablation_queries.png"), dpi=260)
    plt.close()

    # =========================================================================
    # Fig 3: Concurrent Throughput & Tail Latency Scalability
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.3))
    c_off = [c for c in res["concurrency"] if not c["cache"]]
    c_on = [c for c in res["concurrency"] if c["cache"]]
    ws = [c["workers"] for c in c_off]
    q_off = [c["qps"] for c in c_off]
    q_on = [c["qps"] for c in c_on]

    ax1.fill_between(ws, q_off, q_on, where=[a >= b for a, b in zip(q_on, q_off)], color="#22c55e", alpha=0.10)
    ax1.plot(ws, q_off, marker="o", linewidth=2.3, markersize=6.5, color="#0284c7", label="DB Direct (Cache OFF)", zorder=3)
    ax1.plot(ws, q_on, marker="s", linewidth=2.3, markersize=6.5, color="#16a34a", label="Redis Cache ON", zorder=4)
    ax1.set_xlabel("Concurrent Client Threads")
    ax1.set_ylabel("Throughput (Queries / sec)")
    ax1.set_ylim(230, 835)
    ax1.set_title("(a) System Throughput Scaling", pad=10)
    ax1.set_xticks(ws)
    ax1.legend(frameon=True, facecolor="white", framealpha=0.95, loc="lower right", fontsize=8.6)
    ax1.annotate(
        "Peak: 721.9 QPS\n(+50% vs DB Direct)",
        xy=(32, 721.9), xytext=(15, 760),
        fontsize=8.3, fontweight="bold", color="#15803d",
        bbox=dict(boxstyle="round,pad=0.3", fc="#dcfce7", ec="#16a34a", lw=0.9),
        arrowprops=dict(arrowstyle="-|>", color="#16a34a", lw=1.2),
    )

    ax2.plot(ws, [c["p50_ms"] for c in c_off], marker="o", linewidth=2.1, color="#0284c7", label="Cache OFF (P50)")
    ax2.plot(ws, [c["p95_ms"] for c in c_off], marker="^", linestyle="--", linewidth=2.0, color="#f59e0b", label="Cache OFF (P95)")
    ax2.plot(ws, [c["p50_ms"] for c in c_on], marker="s", linewidth=2.1, color="#16a34a", label="Cache ON (P50)")
    ax2.plot(ws, [c["p95_ms"] for c in c_on], marker="v", linestyle="--", linewidth=2.0, color="#10b981", label="Cache ON (P95)")
    ax2.set_xlabel("Concurrent Client Threads")
    ax2.set_ylabel("End-to-End Latency (ms)")
    ax2.set_ylim(-12, 375)
    ax2.set_title("(b) Tail Latency under Concurrent Load", pad=10)
    ax2.set_xticks(ws)
    ax2.legend(frameon=True, facecolor="white", framealpha=0.95, loc="upper left", fontsize=8.3)
    ax2.annotate(
        "P95 reduced 4.2x\n(252ms -> 59.7ms)",
        xy=(32, 59.7), xytext=(22, 168),
        fontsize=8.1, fontweight="bold", color="#0f766e",
        bbox=dict(boxstyle="round,pad=0.3", fc="#f0fdfa", ec="#10b981", lw=0.9),
        arrowprops=dict(arrowstyle="-|>", color="#10b981", lw=1.2),
    )

    plt.tight_layout(w_pad=2.2)
    plt.savefig(os.path.join(FIG_DIR, "fig3_concurrency_scaling.png"), dpi=260)
    plt.close()

    # =========================================================================
    # Fig 4: Analytical Procedures & Top-5 Popular Articles Breakdown
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.35))
    br = res["analytics_populate"]["be_read"]["timing_sec"]
    pr_sec = res["analytics_populate"]["popular_rank"]["elapsed_sec"]
    stages = ["Shard Pushdown\nAgg", "Coordinator\nMerge", "Sharded Bulk\nWrite", "Be-Read\nTotal", "Popular-Rank\n(139 Buckets)"]
    vals = [br["shard_pushdown_agg"], br["coordinator_merge"], br["sharded_bulk_write"], br["total"], pr_sec]
    colors = ["#38bdf8", "#818cf8", "#0284c7", "#0f766e", "#7c3aed"]
    bars = ax1.bar(stages, vals, color=colors, edgecolor="#1e293b", linewidth=0.9, width=0.56, zorder=3)
    ax1.set_ylabel("Execution Time (seconds)")
    ax1.set_ylim(0, 14.5)
    ax1.set_title("(a) Derived Table Computation (1M Read Records)", pad=10)
    ax1.tick_params(axis="x", labelsize=8.2)
    for bar in bars:
        h = bar.get_height()
        ax1.annotate(
            f"{h:.2f}s",
            (bar.get_x() + bar.get_width() / 2, h),
            ha="center", va="bottom", fontsize=8.3, fontweight="bold",
            color="#0f172a", xytext=(0, 3), textcoords="offset points",
        )
    ax1.axvline(3.5, color="#94a3b8", linestyle=":", linewidth=1.2)
    ax1.text(1.5, 12.6, "Be-Read Pipeline (1.66s total)", ha="center", fontsize=8.2, fontweight="bold", color="#0f766e",
             bbox=dict(boxstyle="round,pad=0.25", fc="#f0fdfa", ec="#0f766e", lw=0.8))

    grans = ["Daily\n(DBMS1)", "Weekly\n(DBMS2)", "Monthly\n(DBMS2)"]
    gkeys = ["daily", "weekly", "monthly"]
    db_j = [res["top5_popular"][k]["db_join_ms"] for k in gkeys]
    hd_f = [res["top5_popular"][k]["hdfs_fetch_ms"] for k in gkeys]
    ca_t = [res["top5_popular"][k]["cached_total_ms"] for k in gkeys]
    x = np.arange(len(grans))
    w = 0.34
    ax2.bar(x - w / 2, db_j, w, label="DB Join (Pop + Be-Read + Article)", color="#0284c7", edgecolor="#075985", linewidth=0.8, zorder=3)
    ax2.bar(x - w / 2, hd_f, w, bottom=db_j, label="Cross-Host HDFS Media Fetch", color="#f59e0b", edgecolor="#b45309", linewidth=0.8, zorder=3)
    ax2.bar(x + w / 2, ca_t, w, label="Redis Cached End-to-End", color="#16a34a", edgecolor="#166534", linewidth=0.8, zorder=3)
    ax2.set_xticks(x)
    ax2.set_xticklabels(grans)
    ax2.set_ylabel("End-to-End Latency (ms)")
    ax2.set_ylim(0, 26.8)
    ax2.set_title("(b) Top-5 Popular Articles + HDFS Retrieval", pad=10)
    ax2.legend(frameon=True, facecolor="white", framealpha=0.96, fontsize=8.0, loc="center right")
    for i in range(len(grans)):
        tot = db_j[i] + hd_f[i]
        sp = tot / max(0.01, ca_t[i])
        ax2.annotate(f"{tot:.1f}ms", (x[i] - w / 2, tot), ha="center", va="bottom", fontsize=8.2, fontweight="bold",
                     color="#0f172a", xytext=(0, 3), textcoords="offset points")
        ax2.annotate(f"{ca_t[i]:.2f}ms\n({sp:.0f}x)", (x[i] + w / 2, ca_t[i]), ha="center", va="bottom", fontsize=7.8,
                     fontweight="bold", color="#15803d", xytext=(0, 3), textcoords="offset points")

    plt.tight_layout(w_pad=2.2)
    plt.savefig(os.path.join(FIG_DIR, "fig4_analytics_top5.png"), dpi=260)
    plt.close()

    # =========================================================================
    # Fig 5: High Availability Failover & Elastic Scaling Migration
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.35))
    fo_list = res["ha_and_scaling"]["failover"]
    sh_labels = ["DBMS1\n(qjh000 -> qjh002)", "DBMS2\n(qjh002 -> qjh000)"]
    fo_ms = [f["failover_median_ms"] for f in fo_list]
    fb_ms = [f["failback_median_ms"] for f in fo_list]
    x = np.arange(2)
    w = 0.34
    b1 = ax1.bar(x - w / 2, fo_ms, w, label="Standby Failover Promotion", color="#ef4444", edgecolor="#991b1b", linewidth=0.9, zorder=3)
    b2 = ax1.bar(x + w / 2, fb_ms, w, label="Zero-Loss GTID Failback (RPO=0)", color="#10b981", edgecolor="#065f46", linewidth=0.9, zorder=3)
    ax1.set_yscale("log")
    ax1.set_ylim(5, 11000)
    ax1.set_xticks(x)
    ax1.set_xticklabels(sh_labels)
    ax1.set_ylabel("Duration (ms, log scale)")
    ax1.set_title("(a) Cross-Host Hot Standby Failover & Failback", pad=10)
    ax1.legend(frameon=True, facecolor="white", framealpha=0.95, fontsize=8.3, loc="upper left")
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax1.annotate(
            f"{h:.1f} ms",
            (bar.get_x() + bar.get_width() / 2, h),
            ha="center", va="bottom", fontsize=8.3, fontweight="bold",
            color="#0f172a", xytext=(0, 4), textcoords="offset points",
        )

    sc = res["ha_and_scaling"]["scaling"]
    frags = ["beread_\ntechnology\n(5,500)", "article_\ntechnology\n(5,500)", "popular_\nweekly\n(17)", "popular_\nmonthly\n(5)"]
    exp_f_ms = [m["elapsed_ms"] for m in sc["expand_fragments"]]
    drop_map = {m["fragment_id"]: m["elapsed_ms"] for m in sc["drop_fragments"]}
    drop_f_ms = [drop_map.get(m["fragment_id"], 0) for m in sc["expand_fragments"]]
    x2 = np.arange(len(frags))
    b3 = ax2.bar(x2 - w / 2, exp_f_ms, w, label=f"Scale-Out (DBMS2->DBMS3, {sc['expand_median_ms']:.0f}ms total)", color="#0284c7", edgecolor="#075985", linewidth=0.9, zorder=3)
    b4 = ax2.bar(x2 + w / 2, drop_f_ms, w, label=f"Scale-In (DBMS3->DBMS2, {sc['drop_median_ms']:.0f}ms total)", color="#f59e0b", edgecolor="#b45309", linewidth=0.9, zorder=3)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(frags, fontsize=8.0)
    ax2.set_ylabel("Online Migration Time (ms)")
    ax2.set_ylim(0, 565)
    ax2.set_title(f"(b) Live Fragment Migration ({sc['expand_rows']:,} Total Rows)", pad=10)
    ax2.legend(frameon=True, facecolor="white", framealpha=0.95, fontsize=8.0, loc="upper right")
    for bar in list(b3) + list(b4):
        h = bar.get_height()
        ax2.annotate(
            f"{h:.0f}ms",
            (bar.get_x() + bar.get_width() / 2, h),
            ha="center", va="bottom", fontsize=8.0, fontweight="bold",
            color="#0f172a", xytext=(0, 3), textcoords="offset points",
        )

    plt.tight_layout(w_pad=2.2)
    plt.savefig(os.path.join(FIG_DIR, "fig5_ha_scaling.png"), dpi=260)
    plt.close()

    # =========================================================================
    # Fig 6: Publication-Quality Two-Host System Architecture Diagram (Zero Overlaps!)
    # =========================================================================
    fig, ax = plt.subplots(figsize=(12.6, 7.4))
    ax.set_xlim(0, 12.6)
    ax.set_ylim(0, 7.55)
    ax.axis("off")

    def draw_box(x, y, w, h, title, body, fc="#f8fafc", ec="#334155", tc="#0f172a", title_size=8.7, body_size=7.6, lw=1.5):
        rect = mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.04,rounding_size=0.12",
            facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.14, title, ha="center", va="top",
                fontsize=title_size, fontweight="bold", color=tc, zorder=4)
        if body:
            ax.text(x + w / 2, y + (h - 0.30) / 2 + 0.02, body, ha="center", va="center",
                    fontsize=body_size, color="#334155", linespacing=1.32, zorder=4)

    # Main diagram title
    ax.text(6.3, 7.40, "Two-Host Containerized Distributed Database System Architecture",
            ha="center", va="top", fontsize=13.0, fontweight="bold", color="#0f172a")

    # Top Client Layer (y = 6.18 .. 7.02)
    draw_box(0.30, 6.18, 5.55, 0.84, "Web Console & Live Monitoring Dashboard (:28080)",
             "Cluster Telemetry  |  SQL Plan & Ablation Workbench  |  Top-5 HDFS Media & Video  |  HA & Scaling",
             fc="#e0f2fe", ec="#0284c7", tc="#0c4a6e", title_size=8.9, body_size=7.5)
    draw_box(6.75, 6.18, 5.55, 0.84, "Interactive SQL CLI, REST API & Benchmark Harness",
             "Distributed SQL Shell (ddb_cli.py)  |  Concurrent Load Driver  |  Automated Verification Suite",
             fc="#e0f2fe", ec="#0284c7", tc="#0c4a6e", title_size=8.9, body_size=7.5)

    # Clean horizontal bus between Client Layer and DC1 Coordinator (y = 5.82) — completely ABOVE DC1 header!
    ax.plot([3.07, 9.52], [5.84, 5.84], color="#334155", lw=1.5, zorder=2)
    ax.plot([3.07, 3.07], [6.14, 5.84], color="#334155", lw=1.5, zorder=2)
    ax.plot([9.52, 9.52], [6.14, 5.84], color="#334155", lw=1.5, zorder=2)
    # Single clean vertical arrow from bus into Coordinator at x = 2.00 (passes cleanly beside left-aligned DC1 ribbon? Even better: put DC1 title banner at bottom OR right side of DC1 top strip!)
    # Let's place DC1 container at y=0.22..5.52 and put a sleek header badge on the RIGHT half of DC1 top (x=2.45..5.45) and full-width on DC2 top (x=7.25..12.30)!
    # Wait: even cleaner! Drop the client arrow cleanly at x=1.95 into Coordinator (x=0.45..3.50), and place DC1's label cleanly at the BOTTOM border (or top ribbon with an explicit gap/white pill)!
    # Actually: putting DC1 container y=0.20..5.42 with a sleek top ribbon y=5.06..5.42, and routing the arrow cleanly into the LEFT side of Coordinator or placing the HTTP/SQL pill right on the line at x=1.95 with DC1 title aligned right (x=3.95) means ZERO text overlap! Let's check exact coordinates:
    # DC1 box: x=0.25..5.55 (width 5.30), y=0.20..5.48
    # DC2 box: x=7.05..12.35 (width 5.30), y=0.20..5.48
    # Center corridor: x=5.55..7.05 (1.50 units WIDE — spacious for bidirectional GTID, 10G LAN SQL, HDFS 2x!)

    dc1 = mpatches.FancyBboxPatch((0.25, 0.20), 5.30, 5.26, boxstyle="round,pad=0.04,rounding_size=0.16",
                                  facecolor="#f8fafc", edgecolor="#0369a1", linewidth=1.8, linestyle="--", zorder=1)
    ax.add_patch(dc1)
    # Put DC1 header pill on the right-center (x=2.35..5.42) so the incoming arrow at x=1.45 passes cleanly to the left with ZERO overlap!
    dc1_hdr = mpatches.FancyBboxPatch((2.18, 5.04), 3.24, 0.34, boxstyle="round,pad=0.02,rounding_size=0.08",
                                      facecolor="#e0f2fe", edgecolor="#0369a1", linewidth=1.0, zorder=3)
    ax.add_patch(dc1_hdr)
    ax.text(3.80, 5.21, "DC1: qjh000 (172.31.32.2 · Docker)", ha="center", va="center",
            fontsize=8.6, fontweight="bold", color="#0369a1", zorder=4)

    dc2 = mpatches.FancyBboxPatch((7.05, 0.20), 5.30, 5.26, boxstyle="round,pad=0.04,rounding_size=0.16",
                                  facecolor="#f8fafc", edgecolor="#6d28d9", linewidth=1.8, linestyle="--", zorder=1)
    ax.add_patch(dc2)
    dc2_hdr = mpatches.FancyBboxPatch((7.85, 5.04), 3.70, 0.34, boxstyle="round,pad=0.02,rounding_size=0.08",
                                      facecolor="#ede9fe", edgecolor="#6d28d9", linewidth=1.0, zorder=3)
    ax.add_patch(dc2_hdr)
    ax.text(9.70, 5.21, "DC2: qjh002 (172.31.35.36 · Docker)", ha="center", va="center",
            fontsize=8.6, fontweight="bold", color="#6d28d9", zorder=4)

    # Clean arrow from client bus (y=5.84) straight down at x=1.45 into Coordinator top (y=4.84)
    ax.plot([1.45, 3.07], [5.84, 5.84], color="#334155", lw=1.5, zorder=2)
    ax.annotate("", xy=(1.45, 4.86), xytext=(1.45, 5.84),
                arrowprops=dict(arrowstyle="-|>", lw=1.7, color="#0284c7"), zorder=5)
    ax.text(1.45, 5.42, "HTTP / SQL", ha="center", va="center", fontsize=7.2, fontweight="bold", color="#0369a1",
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#0284c7", lw=0.8), zorder=6)

    # --- Inside DC1 (x=0.45..5.35) ---
    # Row 1: Coordinator + Redis (y=3.68..4.82)
    draw_box(0.45, 3.68, 3.00, 1.14, "Distributed Coordinator (:28080)",
             "sqlglot AST Optimizer · Partition Pruning\nCo-located / Semi-Join · Heartbeat Failover\nDynamic 11-Fragment Catalog",
             fc="#ede9fe", ec="#7c3aed", tc="#4c1d95", title_size=8.6, body_size=7.3)
    draw_box(3.92, 3.68, 1.43, 1.14, "Redis 7 Cache",
             ":26379 (2 GB)\nO(1) Table-Ver\nInvalidation",
             fc="#dcfce7", ec="#16a34a", tc="#14532d", title_size=8.4, body_size=7.3)
    # Clean green bidirectional arrow between Coordinator and Redis (x=3.49..3.88)
    ax.annotate("", xy=(3.90, 4.25), xytext=(3.47, 4.25),
                arrowprops=dict(arrowstyle="<->", lw=1.8, color="#16a34a"), zorder=5)

    # Row 2: DBMS1 Primary + DBMS2-Standby (y=1.96..3.26)
    draw_box(0.45, 1.96, 2.32, 1.30, "DBMS1 Primary (:23301)",
             "User (Beijing) · Read (BJ)\nArticle (sci) · Be-Read (sci)\nPopular-Rank (daily)\n580.8K rows · 182.9 MB",
             fc="#dbeafe", ec="#2563eb", tc="#1e3a8a", title_size=8.4, body_size=7.2)
    draw_box(2.98, 1.96, 2.37, 1.30, "DBMS2-Standby (:23304)",
             "MySQL 8.0 Hot Standby\nGTID Replica of DBMS2\n(0s Lag · Auto-Promote)\n458.4K rows · 153.6 MB",
             fc="#fef3c7", ec="#d97706", tc="#78350f", title_size=8.4, body_size=7.2)

    # Row 3: HDFS NN + DN1 (y=0.42..1.52)
    draw_box(0.45, 0.42, 4.90, 1.10, "Hadoop HDFS 3.3.6 — NameNode (:29870) + DataNode 1 (:29864)",
             "WebHDFS Datapath Separation · Replication Factor = 2 · 3,376 Blocks\n16 GB Unstructured Text (.txt), JPEG Images & H.264/AAC Video (.flv)",
             fc="#ccfbf1", ec="#0d9488", tc="#134e4a", title_size=8.2, body_size=7.3)

    # Subtle internal vertical arrows in DC1: Coordinator -> DBMS1 and Coordinator -> HDFS
    ax.annotate("", xy=(1.55, 3.28), xytext=(1.55, 3.66),
                arrowprops=dict(arrowstyle="<->", lw=1.4, color="#2563eb"), zorder=5)
    ax.annotate("", xy=(0.72, 1.54), xytext=(0.72, 1.94),
                arrowprops=dict(arrowstyle="-", lw=0.0, color="#0d9488"), zorder=5)

    # --- Inside DC2 (x=7.25..12.15) ---
    # Row 1: DBMS2 Primary + DBMS1-Standby (y=3.52..4.82)
    draw_box(7.25, 3.52, 2.35, 1.30, "DBMS2 Primary (:23302)",
             "User (HK) · Read (HK)\nArticle (sci+tech) · Be-Read\nPop-Rank (weekly/monthly)\n458.4K rows · 153.6 MB",
             fc="#dbeafe", ec="#2563eb", tc="#1e3a8a", title_size=8.4, body_size=7.2)
    draw_box(9.80, 3.52, 2.35, 1.30, "DBMS1-Standby (:23303)",
             "MySQL 8.0 Hot Standby\nGTID Replica of DBMS1\n(0s Lag · Cross-Host HA)\n580.8K rows · 182.9 MB",
             fc="#fef3c7", ec="#d97706", tc="#78350f", title_size=8.4, body_size=7.2)

    # Row 2: DBMS3 Elastic Expansion Node (y=1.96..3.12)
    draw_box(7.25, 1.96, 4.90, 1.16, "DBMS3 Elastic Expansion Node (:23305)",
             "Dynamic Scale-Out (+DBMS3: Online Migration of 4 Fragments / 11,022 Rows in 683 ms)\nGraceful Node Drop (-DBMS3: Zero-Loss Drain Back to DBMS2 in 742 ms)",
             fc="#fce7f3", ec="#db2777", tc="#831843", title_size=8.5, body_size=7.3)

    # Row 3: HDFS DN2 (y=0.42..1.52)
    draw_box(7.25, 0.42, 4.90, 1.10, "Hadoop HDFS 3.3.6 — DataNode 2 (:29865)",
             "Cross-Host Block Replica 2 (3,376 Replicated Blocks · 3.59 GB Stored)\nHost-Networked Direct WebHDFS 307 Redirect Streaming",
             fc="#ccfbf1", ec="#0d9488", tc="#134e4a", title_size=8.3, body_size=7.3)

    # --- Clean, Spacious Inter-DC Links inside x = 5.55 .. 7.05 ---
    # 1) SQL / Coordinator <-> DC2 Primaries (blue solid) at y = 4.48
    ax.annotate("", xy=(7.22, 4.48), xytext=(5.55, 4.48),
                arrowprops=dict(arrowstyle="<->", lw=1.8, color="#2563eb"), zorder=5)
    ax.text(6.30, 4.78, "10G LAN\nSQL Routing", ha="center", va="center", fontsize=7.1, fontweight="bold", color="#1d4ed8",
            bbox=dict(boxstyle="round,pad=0.18", fc="#eff6ff", ec="#2563eb", lw=0.85), zorder=6)

    # 2) Bidirectional Cross-Host GTID Replication (orange dashed, cleanly between DBMS1/DBMS2 & Standbys!)
    ax.annotate("", xy=(5.38, 3.05), xytext=(7.22, 3.85),
                arrowprops=dict(arrowstyle="<->", lw=1.8, color="#d97706", linestyle="--"), zorder=5)
    ax.text(6.30, 3.45, "Bidirectional\nCross-Host\nGTID Sync", ha="center", va="center", fontsize=6.9, fontweight="bold", color="#9a3412",
            bbox=dict(boxstyle="round,pad=0.20", fc="#fffbeb", ec="#d97706", lw=0.9), zorder=6)

    # 3) Online Fragment Migration / Scale-Out & Scale-In (pink solid) pointing into DBMS3
    ax.annotate("", xy=(7.22, 2.38), xytext=(5.55, 2.38),
                arrowprops=dict(arrowstyle="<->", lw=1.7, color="#db2777"), zorder=5)
    ax.text(6.30, 2.08, "Scale-Out /\nMigration", ha="center", va="center", fontsize=7.0, fontweight="bold", color="#9d174d",
            bbox=dict(boxstyle="round,pad=0.18", fc="#fdf2f8", ec="#db2777", lw=0.85), zorder=6)

    # 4) Cross-Host HDFS Block Replication (teal solid) at y = 0.97
    ax.annotate("", xy=(7.22, 0.97), xytext=(5.38, 0.97),
                arrowprops=dict(arrowstyle="<->", lw=2.0, color="#0d9488"), zorder=5)
    ax.text(6.30, 1.32, "HDFS 2x\nBlocks", ha="center", va="center", fontsize=7.2, fontweight="bold", color="#0f766e",
            bbox=dict(boxstyle="round,pad=0.20", fc="#f0fdfa", ec="#0d9488", lw=0.85), zorder=6)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig6_architecture.png"), dpi=260)
    plt.close()

    print(f"Successfully generated all 6 upgraded figures in {FIG_DIR}")


if __name__ == "__main__":
    with open(IN_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    generate_figures(data)
