# Containerized Multi-Host Distributed Database System (DDBMS)

> **Authors**: Ziwei Yuan (`2026310771`) & Pablo Biedma

A containerized, cross-host Distributed Database Management System deployed across two physical Linux servers (`qjh000` / `172.31.32.2` and `qjh002` / `172.31.35.36`) with MySQL 8.0 sharding & GTID hot-standby replication, Redis 7 look-aside caching with $O(1)$ table-version invalidation, cross-host Hadoop HDFS 3.3.6 multimedia storage (replication factor 2), a `sqlglot`-powered distributed SQL optimizer, live monitoring Web Console, and interactive CLI.

## Demo readiness

Read [the deployment checklist](DEMO_CHECKS.md) before upgrading or presenting. The revised report separates original measurements from the new transaction and query paths. The recordings, decks and presenter handoffs are historical. The original simulation timed promotion alone. The original Q4 ratio uses full-table transfers. Run the manifest audit before claiming complete HDFS storage.

## Defense Materials, Report & Demo Videos

| Deliverable | English Version | Chinese Version |
|---|---|---|
| **12-Slide Editable Defense PPT** (with embedded 1080p demo video) | [`DDB_Defense_EN.pptx`](./DDB_Defense_EN.pptx) | [`DDB_Defense_ZH.pptx`](./DDB_Defense_ZH.pptx) |
| **Presenter Handoff & Q&A Guide (PDF)** (24 pages, slide thumbnails + 20 Q&As) | [`DEFENSE_PRESENTER_GUIDE_EN.pdf`](./DEFENSE_PRESENTER_GUIDE_EN.pdf) | [`DEFENSE_PRESENTER_GUIDE_ZH.pdf`](./DEFENSE_PRESENTER_GUIDE_ZH.pdf) |
| **Presenter Handoff Guide (Markdown)** | [`DEFENSE_PRESENTER_GUIDE_EN.md`](./DEFENSE_PRESENTER_GUIDE_EN.md) | [`DEFENSE_PRESENTER_GUIDE_ZH.md`](./DEFENSE_PRESENTER_GUIDE_ZH.md) |
| **1080p End-to-End Live Demo Video** (2m 27s) | [`demo_walkthrough_en.mp4`](./demo_walkthrough_en.mp4) | [`demo_walkthrough.mp4`](./demo_walkthrough.mp4) |
| **Academic Report & System Manual (18 pages)** | [`report/report_and_manual.pdf`](./report/report_and_manual.pdf) | — |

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
  - `ddb-dbms3` (`:23305`): Elastic expansion node for online Scale-Out & Graceful Drop
  - `ddb-hdfs-dn2` (`:29865`, `:29868`, `:29869`): Hadoop HDFS 3.3.6 DataNode 2 (cross-host replica)

## Quick Start & Demo Access

1. **Open the Live Web Console** (via SSH port forwarding from your laptop):
   ```bash
   ssh -L 28080:172.31.32.2:28080 qjh000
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
4. **Reproduce Benchmarks & Report Figures** (reloads data and changes routing on the test cluster):
   ```bash
   docker exec -e BENCH_OUT_DIR=/tmp/report ddb-coordinator python3 -m scripts.run_benchmarks
   ```
5. **Recompile Report & System Manual PDF**:
   ```bash
   cd report && tectonic report_and_manual.tex
   ```
