# Containerized Multi-Host Distributed Database System (DDBMS)

> **Authors**: Ziwei Yuan (`2026310771`) & Pablo Biedma (`2026380020`)

A containerized, cross-host Distributed Database Management System deployed across two physical Linux servers (`qjh000` / `172.31.32.2` and `qjh002` / `172.31.35.36`) with MySQL 8.0 sharding & GTID hot-standby replication, Redis 7 look-aside caching with $O(1)$ table-version invalidation, cross-host Hadoop HDFS 3.3.6 multimedia storage (replication factor 2), a `sqlglot`-powered distributed SQL optimizer, live monitoring Web Console, and interactive CLI.

## December 29 defense

Open the [English PowerPoint](DDB_Defense_EN.pptx) in desktop PowerPoint. In Slide Show, click the full-screen recording on slide 12. It runs offline for 2 minutes 27 seconds. The recording is silent so both speakers can narrate. Keep the [standalone MP4](demo_walkthrough_en.mp4) available as a backup.

| Speaker | Main talk | Video time | Print |
|---|---|---|---|
| Ziwei Yuan (Liam) | Slides 1–6, 75 seconds | 00:00–01:13 | [Liam’s script](SCRIPT_LIAM.pdf) |
| Pablo Biedma | Slides 7–11, 75 seconds | 01:13–02:27 | [Pablo’s script](SCRIPT_PABLO.pdf) |

- [Report and operating manual](report/report_and_manual.pdf) with [LaTeX source](report/report_and_manual.tex). The team table records the 55/45 project workload. Speaking time is split equally.
- [Both scripts and 20 rehearsal questions](DEFENSE_PRESENTER_GUIDE_EN.pdf) with a [Markdown copy](DEFENSE_PRESENTER_GUIDE_EN.md). The presentation also has speaker notes.
- [中文幻灯片](DDB_Defense_ZH.pptx) and [中文答辩指南](DEFENSE_PRESENTER_GUIDE_ZH.pdf) ([Markdown](DEFENSE_PRESENTER_GUIDE_ZH.md)). Both decks use the same English recording and spoken script. The [original Chinese recording](demo_walkthrough.mp4) is historical.
- [Demo instructions](DEMO_GUIDE.md) and [deployment checks](DEMO_CHECKS.md). Use disposable data for writes, migration and recovery exercises.

## What we measured

The [December 22 lab snapshot](report/verified_revision_results.json) records the paired comparison, HDFS audit, transactions and real container stop. [Earlier performance results](report/benchmark_results.json) cover the original configuration, including the bulk load, full-transfer baseline and throughput sweep.

| Experiment | Result and scope |
|---|---|
| Ordered science query (Q4) | 7,404.08 ms hybrid and 7.18 ms local median HTTP latency, a 1,030.7× ratio using unrounded values. Ten measured pairs, same 20 ordered rows, Redis off. |
| HDFS | 30,496 files matched by SHA-256. 15.57 GiB logical, 31.53 GiB physical across two DataNodes. No missing or under-replicated blocks. |
| Writes and migration | 2.34 s for a full Be-Read rebuild. Adding DBMS3 moved 11,022 rows in 900.8 ms. Returning them took 1,007.9 ms. Requests wait during a move. |
| DBMS1 container stop | 2.21 s from the first failed request to a verified read, including 24.83 ms promotion. Subsequent failback took 1.19 s. The video shows a separate simulation. Asynchronous replication can lose recent writes. |

The recorded deployment passed 27 tests. The submission adds nine local regression tests for a total of **36**. Those tests use SQLite fixtures and protocol doubles. Rerun the deployment checks after updating the lab cluster before attributing any new measurements to this version.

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
