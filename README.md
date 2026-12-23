# Containerized Multi-Host Distributed Database System (DDBMS)

> **Authors**: Ziwei Yuan (`2026310771`) & Pablo Biedma (`2026380020`)

A containerized, cross-host Distributed Database Management System deployed across two physical Linux servers (`qjh000` / `172.31.32.2` and `qjh002` / `172.31.35.36`) with MySQL 8.0 sharding & GTID hot-standby replication, Redis 7 look-aside caching with $O(1)$ table-version invalidation, cross-host Hadoop HDFS 3.3.6 multimedia storage (replication factor 2), a `sqlglot`-powered distributed SQL optimizer, live monitoring Web Console, and interactive CLI.

## December 29 defense

Open the [English PowerPoint](DDB_Defense_EN.pptx) in desktop PowerPoint. Plan for a **9-minute co-presented defense** (~8 min 45 sec total): Liam presents Slides 1–6 (3:00), Pablo presents Slides 7–11 (3:05)—with **auto-looping live demo GIFs** embedded right inside Slides 6–11 beside clean visual diagrams—then click the full-screen recording on Slide 12 (2:27 offline, silent so both speakers can narrate). Keep the [standalone MP4](demo_walkthrough_en.mp4) available as a backup.

All 12 slides include English speaker notes. Use PowerPoint **Presenter View** to see them on your own screen. On slide 12, start the video and follow its playback clock. Pablo takes over at **01:13** when the Weekly ranking appears.

| Speaker | Main talk | Video time | Print |
|---|---|---|---|
| Ziwei Yuan (Liam) | Slides 1–6, 3:00 (00:00–03:00) | 00:00–01:13 (1:13) | [Liam’s script](SCRIPT_LIAM.pdf) |
| Pablo Biedma | Slides 7–11, 3:05 (03:00–06:05) | 01:13–02:27 (1:14) | [Pablo’s script](SCRIPT_PABLO.pdf) |

- [Report and operating manual](report/report_and_manual.pdf) with [LaTeX source](report/report_and_manual.tex). The team table records the 55/45 project workload; speaking time is balanced 50/50 (~4:13 vs. ~4:19).
- [Both scripts and 22 rehearsal questions](DEFENSE_PRESENTER_GUIDE_EN.pdf) with a [Markdown copy](DEFENSE_PRESENTER_GUIDE_EN.md). Every slide also carries synchronized speaker notes.
- [中文幻灯片](DDB_Defense_ZH.pptx) and [中文答辩指南](DEFENSE_PRESENTER_GUIDE_ZH.pdf) ([Markdown](DEFENSE_PRESENTER_GUIDE_ZH.md)). Both decks share the same visual diagrams, English recording, and spoken script. The [original Chinese recording](demo_walkthrough.mp4) is historical.
- [Demo instructions](DEMO_GUIDE.md) and [deployment checks](DEMO_CHECKS.md). Use disposable data for writes, migration and recovery exercises.

## What we measured

The [December 22 lab snapshot](report/verified_revision_results.json) records the paired comparison, HDFS audit, transactions and real container stop. [Earlier performance results](report/benchmark_results.json) cover the original configuration, including the bulk load, full-transfer baseline and throughput sweep.

| Experiment | Result and scope |
|---|---|
| Ordered science query (Q4) | 7,404.08 ms hybrid and 7.18 ms local median HTTP latency, a 1,030.7× ratio using unrounded values (re-verified post-PR2 on Dec 23 at 7,259.62 vs. 7.05 ms = 1,029.4×). Ten measured pairs, same 20 ordered rows, Redis off. |
| HDFS | 30,496 files matched by SHA-256. 15.57 GiB logical, 31.53 GiB physical across two DataNodes. No missing or under-replicated blocks. |
| Writes and migration | 2.34 s for a full Be-Read rebuild. Adding DBMS3 moved 11,022 rows in 900.8 ms. Returning them took 1,007.9 ms. Requests wait during a move. |
| DBMS1 container stop | 2.21 s from the first failed request to a verified read, including 24.83 ms promotion. Subsequent failback took 1.19 s. The video shows a separate simulation. Asynchronous replication can lose recent writes. |

All **36 / 36** local regression tests pass (`0.35 s`), and post-PR2 live cluster checks (`smoke_test.py`, `check_replicas.py`, and paired `compare_q4.py`) were re-verified on `qjh000` and `qjh002` on December 23 (`1,029.4×`, identical ordered top-20 rows). The decks and scripts can be rebuilt deterministically from `scripts/defense_content.py` via `scripts/render_slide_diagrams.py` and `scripts/build_defense_package.py`.

```bash
python3 -m pip install -r docker/coordinator/requirements.txt
python3 -m unittest discover -s tests -v
python3 scripts/check_defense.py
```

The editable PPTX files are the current presentation sources. Use [the release instructions](DEMO_GUIDE.md) to update the embedded video. The scripts under `scripts/legacy/` reproduce the previous design only.

## Architecture Overview

- **DC1 (`qjh000` / `172.31.32.2`)**:
  - `ddb-dbms1` (`:23301`): Primary shard for `User(Beijing)`, `Read(Beijing)`, `Article(science)` replica, `Be-Read(science)` replica, `Popular-Rank(daily)`
  - `ddb-dbms2-standby` (`:23304`): Cross-host MySQL 8.0 GTID Hot Standby of `DBMS2`
  - `ddb-redis` (`:26379`): Redis 7 cache (`2GB`, `allkeys-lru`)
  - `ddb-hdfs-nn` (`:29000`, `:29870`) & `ddb-hdfs-dn1` (`:29864`, `:29866`, `:29867`): Hadoop HDFS 3.3.6 NameNode & DataNode 1
  - `ddb-coordinator` (`:28080`): FastAPI Coordinator, Distributed SQL Engine & Web Console
- **DC2 (`qjh002` / `172.31.35.36`)**:
  - `ddb-dbms2` (`:23302`): Primary shard for `User(Hong Kong)`, `Read(Hong Kong)`, `Article(science+technology)`, `Be-Read(science+technology)`, `Popular-Rank(weekly, monthly)`
  - `ddb-dbms1-standby` (`:23303`): Cross-host MySQL 8.0 GTID Hot Standby of `DBMS1`
  - `ddb-dbms3` (`:23305`): Elastic expansion node for coordinated expansion and drain
  - `ddb-hdfs-dn2` (`:29865`, `:29868`, `:29869`): Hadoop HDFS 3.3.6 DataNode 2 (cross-host replica)

## Quick Start & Demo Access

1. **Open the Live Web Console** (via SSH port forwarding from your laptop):
   ```bash
   ssh -N -L 28080:172.31.32.2:28080 qjh000
   # Open http://localhost:28080
   ```
2. **Interactive SQL CLI**:
   ```bash
   python3 cli/ddb_cli.py --url http://172.31.32.2:28080
   ```
3. **End-to-End Verification Suite on a disposable cluster**:
   ```bash
   python3 scripts/smoke_test.py
   ```
4. **Run the historical workload for comparison** (reloads data and changes routing on the test cluster):
   ```bash
   docker exec -e BENCH_OUT_DIR=/tmp/report ddb-coordinator python3 -m scripts.run_benchmarks
   ```
5. **Recompile Report & System Manual PDF**:
   ```bash
   cd report && tectonic report_and_manual.tex
   ```
