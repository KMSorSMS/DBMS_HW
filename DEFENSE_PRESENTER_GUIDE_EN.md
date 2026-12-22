# Distributed Database Systems (DDBS) — Defense Handoff & Presenter Guide

> **Historical presenter notes.** Use [the revised demo checks](DEMO_CHECKS.md) for the current system. The 20 ms figure covers simulated promotion only. Asynchronous replication can lose recent writes. The Q4 ratio compares against a full table transfer. Confirm HDFS coverage from the manifest. The revised coordinator uses XA and pauses traffic during migration.

> **Slide Deck**: `DDB_Defense_EN.pptx` (12 fully editable native vector slides; Slide 12 natively embeds the 2m 27s 1080p English live demo `demo_walkthrough_en.mp4`)  
> **Report & Manual**: `report/report_and_manual.pdf` (18-page revised report + system operations manual)
> **Presenters**: Ziwei Yuan (`2026310771`) & Pablo Biedma  
> **Target Duration**: **~5 minutes** (~2m 50s slides + 2m 27s embedded demo; a 3.5–4 min compact timing option is also included below)  
> **How to Read This Guide**: There is **no giant upfront glossary to memorize and no cross-page jumping**. Every technical term, acronym, and mechanism is explained directly in plain engineering English **right where it appears**. Simply read top to bottom and you will be completely ready to present and defend every detail.

---

## 0. 30-Minute Prep Roadmap

1. **First 10 minutes (Part 1)**: Understand the exact course assignment requirements, our physical two-host deployment across 10 containers, and the 5-table sharding & replication rules.
2. **Next 12 minutes (Part 2, alongside `DDB_Defense_EN.pptx`)**: Walk through Slides 1–12 one by one using the slide thumbnails, inline concept explanations, word-for-word English scripts, and on-the-spot Q&As.
3. **Final 8 minutes (Parts 3 & 4)**: Review the **8 starred (⭐) high-frequency professor questions** and the one-page metrics cheat sheet so every number is effortless and every engineering tradeoff is honest and sharp.

---

# Part 1: Assignment Specification & System Overview

## 1.1 Exact Course Assignment Requirements

### 1. Course Context & Grading
This 2-person project for *Distributed Database Systems* accounts for **60%** of the final course grade:
1. **Live / Recorded Demo (30%)**: Demonstrate the running system end-to-end (sharded bulk loading, distributed CRUD and cross-node multi-table `JOIN`s, Top-5 popular articles with text/images/video from HDFS, live cluster monitoring, and bonus features).
2. **Academic Report & System Manual (30%)**: A formal paper-format English report (Title, Abstract, Problem Background & Motivation, Existing Solutions, Problem Definition, Proposed Solutions, Solution Evaluation, Conclusion & Future Work, References) plus a System Manual covering installation, configuration, and operation.

### 2. Business Scenario & Dataset
The assignment models a **cross-region content reading platform** spanning **Beijing** and **Hong Kong** data centers, managing both structured relational tables and unstructured media files:
1. **Structured Data (5 relational tables stored in MySQL 8.0)**:
   - The provided generator (`db-generation.rar`, supporting 10G / 50G / 100G tiers) produces **3 base tables**:
     - **`User` (10,000 rows)**: One row per user (`uid`, `name`, `gender`, `email`, `dept`, `obtainedCredits`, and the sharding key `region`: `Beijing` or `Hong Kong`).
     - **`Article` (10,000 rows)**: One row per article (`aid`, `title`, `authors`, `language`, and the sharding key `category`: `science` or `technology`).
     - **`Read` (1,000,000 rows, named `user_read` in MySQL)**: One row per reading interaction (`uid`, `aid`, `timestamp`, `readTimeLength`, `agreeOrNot`, `commentOrNot`, `shareOrNot`). We named the MySQL table `user_read` because `READ` is a reserved SQL keyword in MySQL.
   - **2 derived tables start empty** and must be computed via distributed aggregation from the 1 million `user_read` rows:
     - **`Be-Read` (10,000 rows)**: Per-article totals (`readNum`, `commentNum`, `agreeNum`, `shareNum`) plus comma-separated UID lists of participating users.
     - **`Popular-Rank` (139 rows)**: Top-5 most-read articles per time bucket across three granularities (`daily`: 117 buckets, `weekly`: 17 buckets, `monthly`: 5 buckets).
2. **Unstructured Media (~16 GB stored in Hadoop HDFS)**:
   - Every article includes 1 body text file (`.txt`), 1–5 images (`.jpg`), and ~5% of articles include a video (`.flv`).
   - **Why store media in HDFS instead of MySQL?** MySQL is optimized for structured rows, B+ tree indexes, and relational joins. Storing 16 GB of binary images and videos inside MySQL bloats buffer pools and severely degrades SQL latency. Separating structured metadata (MySQL) from large media files (**HDFS**, Hadoop Distributed File System) keeps both paths fast.

### 3. Mandatory 5-Table Sharding & Replication Rules

Three core terms explained directly from the table schemas:
- **Horizontal Fragmentation (Sharding)**: Splitting a table by rows across multiple database nodes using a column that exists in the table itself (e.g., `User.region`, `Article.category`).
- **Derived Horizontal Fragmentation**: A table that does **not** have the sharding column itself (for example, `user_read` only has `uid` and has no `region` column; `be_read` only has `aid` and has no `category` column). On insert, the coordinator looks up the parent row (`User` or `Article`) via the foreign key (`uid` or `aid`) and places the child row on the **exact same database node** as its parent. This guarantees that a user and all of their reading records sit on the same MySQL instance, allowing local `JOIN`s without cross-host network shuffles.
- **2× Replication**: Storing identical copies of a fragment on two different database nodes for local read performance and redundancy.

![5-Table Sharding, Derived Placement & 2× Replication Flow](slides_assets/concept_5tables_sharding_en.png)

Matching the diagram above, the 5 mandatory rules (modeled in code as **11 logical fragments** in `coordinator/config.py`) are:
1. **`User` (horizontal sharding, no replica)**: By `region` — `Beijing` (5,957 rows) on **DBMS1**, `Hong Kong` (4,043 rows) on **DBMS2**.
2. **`Article` (horizontal sharding, 2× replica on `science`)**: By `category` — `science` (4,500 rows) stored on **both DBMS1 and DBMS2**, `technology` (5,500 rows) stored only on **DBMS2** (so DBMS2 holds all 10,000 articles while DBMS1 holds 4,500).
3. **`Read / user_read` (derived sharding, no replica)**: No `region` column; follows `User` via `uid` — Beijing reads (565,705 rows) on **DBMS1**, Hong Kong reads (434,295 rows) on **DBMS2**.
4. **`Be-Read` (derived sharding, 2× replica on `science`)**: No `category` column; follows `Article` via `aid` — `science` stats (4,500 rows) on **both DBMS1 and DBMS2**, `technology` stats (5,500 rows) on **DBMS2**.
5. **`Popular-Rank` (horizontal sharding, no replica)**: By `temporalGranularity` — `daily` (117 rows) on **DBMS1**, `weekly` (17 rows) and `monthly` (5 rows) on **DBMS2**.

### 4. All 9 Required & Bonus Features (9 / 9 Verified on Two Physical Hosts)

| Tier | ID | Specification Requirement | Our Verified Two-Host Result |
|---|---|---|---|
| **Core** | **F1** | **Bulk Load**: Load `User`, `Article`, `Read`, and 16 GB media following all sharding/replica rules | ✅ 1.02M rows in **18.22 s**; WebHDFS 8-worker peak **255.7 MB/s** |
| **Core** | **F2** | **CRUD & Distributed SQL**: Fast `INSERT`/`UPDATE`/`DELETE`/`SELECT`, especially cross-node multi-table `JOIN`s | ✅ Q4 3-way JOIN **20,538×** faster (3.38 ms); cached **90,707×** (0.77 ms); **721.9 QPS** at 32t |
| **Core** | **F3** | **Compute & Populate `Be-Read`**: Aggregate 1M `user_read` rows and write back following `Article` placement | ✅ Two-phase pushdown cuts traffic **99%**, full pipeline **1.66 s** |
| **Core** | **F4** | **Top-5 Popular Articles + Media**: Query daily/weekly/monthly Top-5, join `Be-Read`/`Article`, render text/images/video | ✅ Cold **~20 ms**, cached **0.19 ms**, lossless `.flv`→MP4 browser playback |
| **Core** | **F5** | **Live Cluster Monitor**: Track DBMS health, table row counts, fragment locations, replication lag, workload, HDFS | ✅ 4-tab live Web Console (`:28080`) + interactive SQL CLI |
| **Bonus** | **A1** | **Hot/Cold Standby Failover**: Automatic/manual standby promotion with zero data loss on recovery | ✅ Cross-host GTID, **20.4 ms** promote, **2.2 s** reverse-GTID failback, **RPO = 0** |
| **Bonus** | **A2** | **DBMS-Level Scale-Out**: Dynamically join a new DBMS node (`DBMS3`) and rebalance fragments online | ✅ **683 ms** live migration of 4 fragments (11,022 rows); 3-node queries stay exact |
| **Bonus** | **A3** | **Drop DBMS Node at Will**: Safely drain all fragments off a node before dropping it | ✅ **742 ms** zero-loss drain back to DBMS2 with zero downtime |
| **Bonus** | **A4** | **Cross-DC Data Migration**: Relocate a user and associated records when `region` changes | ✅ **6.8 ms** bundled co-migration of `User` + all linked `user_read` rows |

---

## 1.2 Physical Deployment: DC, DBMS, Mutual Standby, and HDFS

![Physical Topology: Two Hosts, Five MySQL Nodes, Mutual Standby, HDFS](slides_assets/concept_dc_dbms_hdfs_en.png)

The six core infrastructure relationships shown above:
1. **What are DC1 and DC2?**  
   **DC** stands for **Data Center**. Rather than simulating everything on one laptop, we deployed across two real LAN-connected physical Linux servers: **DC1** = `qjh000` (`172.31.32.2`, Beijing DC) and **DC2** = `qjh002` (`172.31.35.36`, Hong Kong DC).
2. **What is a DBMS and how does it relate to a DC?**  
   **DBMS** stands for **Database Management System** — here, **MySQL 8.0**. A **DC** is a physical server host, while a **DBMS** is an independent MySQL database instance running inside a Docker container on that host (isolated by port number). DC1 runs 2 MySQL instances (`DBMS1 Primary :23301` and `DBMS2 Standby :23304`); DC2 runs 3 MySQL instances (`DBMS2 Primary :23302`, `DBMS1 Standby :23303`, and `DBMS3 Elastic Node :23305`).
3. **What is Cross-Host Mutual Hot Standby?**  
   A **Hot Standby** stays online and continuously replicates every primary transaction in real time (held read-only during normal operation). Placing a primary and its standby on the same physical machine would lose both if that host lost power. Therefore, DC1's `DBMS1` replicates across the network to `DBMS1 Standby` on **DC2**, and DC2's `DBMS2` replicates to `DBMS2 Standby` on **DC1** — forming the amber **X** in the center of the diagram.
4. **Coordinator (`:28080`)**: Our Python FastAPI proxy running on DC1. Clients send standard SQL without knowing shard locations; the Coordinator parses SQL, consults the dynamic catalog, pushes subqueries to MySQL nodes in parallel, merges results, runs heartbeat failover, orchestrates scaling, and serves the HDFS video proxy.
5. **Redis 7 (`:26379`)**: In-memory key-value cache on DC1 using a **Look-Aside** pattern — read queries check Redis first (sub-millisecond hit); misses query MySQL and cache the result with a 300-second **TTL** (Time To Live).
6. **Hadoop HDFS**: Distributed file system storing all 16 GB of article `.txt`, `.jpg`, and `.flv` files across both hosts. **NameNode (NN, DC1 `:29870`)** manages the directory tree and block locations; **DataNode 1 (DC1 `:29864`)** and **DataNode 2 (DC2 `:29865`)** store the actual file blocks with replication factor **RF = 2** (3,376 replicated blocks across both hosts).

---

# Part 2: Slide-by-Slide Script & On-the-Spot Q&A (5-Minute Timing)

## 2.1 Timing Plan

- **Standard ~5-Minute Version (Recommended)**: Slides 1–11 in **~2m 55s** + Slide 12 embedded video **2m 27s** ≈ **5 minutes**.
- **Compact 3.5–4-Minute Version (If pressed for time)**: Deliver Slides 1–11 in 2m 55s, then on Slide 12 scrub directly to the 3 highest-impact demo clips (`00:17` SQL Ablation, `00:54` Top-5 Video, `01:40` 20ms Failover + Scaling — ~1 min total).

| Slide | Title | Target | Cumulative | Core Goal |
|---|---|---|---|---|
| **P1** | Cover: Containerized Multi-Host DDBMS | 15 s | 0:15 | Introduce team + real 2-host 9/9 delivery |
| **P2** | Assignment Inputs & Full 9/9 Blueprint | 15 s | 0:30 | Show complete coverage of F1–F5 + A1–A4 |
| **P3** | Two-Host Containerized Architecture | 15 s | 0:45 | Match Spec Fig.1; highlight mutual standby + host-net HDFS |
| **P4** | Co-Located Sharding & 2-Level Catalog | 20 s | 1:05 | Establish 2 co-location invariants + 2-level routing indirection |
| **P5** | Streaming Bulk Load & HDFS Sweet Spot (F1) | 15 s | 1:20 | Report 18.22s + explain Amdahl 6s bound & 8w NameNode peak |
| **P6** | Set-Cover, 0-Shuffle JOIN & Exact AVG (F2) | 25 s | 1:45 | **Technical centerpiece** — 3 classic DDBS correctness/perf wins |
| **P7** | ROWA Writes, O(1) Cache & 25K× Cut (F2) | 15 s | 2:00 | Explain root cause of 20,538× speedup + Redis `INCR` |
| **P8** | 99% Traffic-Cut Agg & Lossless Video (F3/F4) | 15 s | 2:15 | `GROUP_CONCAT=1MB` bug fix + zero-transcode `-c copy` proxy |
| **P9** | Cross-Host Failover & Reverse GTID (A1/F5) | 20 s | 2:35 | Prove how outage-period writes survive failback (`RPO = 0`) |
| **P10** | Dependency-Ordered Scaling & Cross-DC (A2–A4) | 15 s | 2:50 | Explain why `beread_tech` must move before `article_tech` |
| **P11** | Scorecard & Production Upgrades | 15 s | 3:05 | 9/9 scorecard + 4 honest empirical bottlenecks & upgrades |
| **P12** | Embedded 1080p Live Demo & Q&A | 1:00–2:27 | ~5:00 | Play embedded English walkthrough + open Q&A |

---

## 2.2 Slide-by-Slide Visual Breakdown, Inline Concepts, Script & On-the-Spot Q&A

---

### 【P1】Cover: Containerized Multi-Host Distributed Database System (15 s)

- **What's on screen**: Left: title, green `9 / 9 All Core (F1–F5) + All Bonus (A1–A4) Verified` banner, presenter names (`Ziwei Yuan (2026310771) & Pablo Biedma`). Right: two-host topology preview (`DC1 qjh000` ⇄ `DC2 qjh002`). Bottom: 4 tech badges (`5× MySQL 8.0`, `O(1) Redis 7`, `2× Hadoop HDFS`, `20K× sqlglot`).
- **Key terms on this slide**:
  - **Containerized**: All 10 services (Coordinator, Redis, 5 MySQL instances, HDFS NN/DN1/DN2) run in isolated Docker containers orchestrated via Docker Compose across two physical Linux hosts.
  - **`sqlglot`**: Open-source Python SQL parser that converts raw SQL strings into an Abstract Syntax Tree (AST) so our optimizer can inspect predicates, prune shards, and rewrite queries.
- **Word-for-Word Script**:
  > "Hello everyone! I'm Pablo Biedma, presenting our Distributed Database Systems course project together with Ziwei Yuan. We deployed the entire system as a real multi-host Docker cluster across two physical Linux servers, `qjh000` and `qjh002`, completing all 5 mandatory requirements and all 4 bonus challenges. Over the next five minutes, I'll walk through our key distributed systems design decisions and tradeoffs, followed by an embedded live demo."
- **Transition**: Let's start with the assignment inputs and our 9-for-9 implementation blueprint.

---

### 【P2】Assignment Inputs & Full 9/9 Feature Blueprint (15 s)

- **What's on screen**: Left card shows the assignment inputs — 3 solid cylinders for generated base tables (`User 10K`, `Article 10K`, `Read 1M`), purple arrow `Must Compute` pointing to 2 dashed derived tables (`Be-Read 10K`, `Popular 139`), plus 16 GB media (`TXT`, `JPG`, `FLV`) and the 2-host deployment. Right cards show all 5 Core (`F1–F5`) and all 4 Bonus (`A1–A4`) deliverables with verified metrics.
- **Word-for-Word Script**:
  > "Here is the assignment scope at a glance. On the left are the inputs: three generated base tables including 1 million Read records, two empty derived tables (`Be-Read` and `Popular-Rank`) that we compute via distributed aggregation, plus 16 GB of article text, images, and `.flv` videos. On the right is our 9-for-9 implementation blueprint — all five mandatory requirements and all four bonus challenges verified on real hardware."
- **Transition**: Next, let's look at how these components deploy across our two physical servers.

---

### 【P3】Two-Host Containerized Deployment Architecture (15 s)

- **What's on screen**: Top: Web Monitor Console (`:28080`) and CLI/Test Suite. Bottom: `DC1 · qjh000 (172.31.32.2)` on the left and `DC2 · qjh002 (172.31.35.36)` on the right, linked by 4 cross-host arrows (`SQL Route`, `GTID 0s`, `Cross-DC`, `HDFS 2×`).
- **Key concepts explained inline**:
  - **Cross-Host Mutual Hot Standby**: `DBMS1 Primary` (DC1) replicates continuously to `DBMS1 Standby` on DC2 (`:23303`), while `DBMS2 Primary` (DC2) replicates to `DBMS2 Standby` on DC1 (`:23304`), ensuring a single-host power outage never destroys both primary and standby.
  - **WebHDFS 307 Redirects & `network_mode: host`**: Reading or writing HDFS over HTTP (WebHDFS) takes two steps — the client contacts NameNode (`:29870`), which replies with an **HTTP 307 Redirect** pointing directly to a DataNode's IP:Port. In Docker's default bridge network, DataNodes register private container IPs (like `172.18.0.x`) that are unreachable from the other physical host. Running HDFS in **`host` networking mode** binds DataNodes directly to real LAN IPs (`172.31.32.2` and `172.31.35.36`), fixing cross-host 307 redirects and eliminating container NAT overhead.
  - **Control-Plane / Data-Plane Separation**: Relational SQL runs over MySQL; 16 GB media byte streams transfer directly via WebHDFS DataNodes so large files never block SQL queries.
- **Word-for-Word Script**:
  > "Matching Figure 1 of the specification, we run 10 Docker containers across two physical hosts. Two deployment choices stand out: first, **cross-host mutual hot standby** — DBMS1 in DC1 replicates to its standby in DC2, and DBMS2 in DC2 replicates to DC1, preventing single-host failure from taking down both primary and backup. Second, **Hadoop HDFS runs in host networking mode** so WebHDFS 307 redirects point directly to real LAN IPs, cleanly separating relational SQL from 16 GB media transfers."
- **On-the-Spot Q&A**:
  - **Q: Why did you need `network_mode: host` for Hadoop HDFS?**
    > **A**: Because WebHDFS uses a two-step HTTP 307 redirect from NameNode to DataNode. With default Docker bridge networking, DataNodes advertise private container IPs that the remote host cannot reach. Host networking exposes the real LAN IPs (`172.31.32.2` / `172.31.35.36`), making cross-host 307 redirects work cleanly without container NAT overhead.

---

### 【P4】Co-Located Sharding & 2-Level Catalog (20 s)

- **What's on screen**: Top card shows proportional horizontal bars for all 5 tables across DBMS1 (blue), DBMS2 (purple), and `science` 2× replicas (amber), with green badges highlighting `Invariant ①` (`User ↔ Read`) and `Invariant ②` (`Article ↔ Be-Read`). Bottom card shows our **2-Level Dynamic Routing** (`11 Logical Frags` ➔ `[Scaling Flips]` ➔ `Logical Shard ID` ➔ `[Failover Flips]` ➔ `Active Endpoint IP:Port`).
- **Key concepts explained inline**:
  - **Two Co-Location Invariants**:
    1. **Invariant ①**: `User` (sharded by `region`) and `user_read` (derived via `uid`, no `region` column) always reside on the same MySQL node — 5,957 Beijing users + 565,705 reads on DBMS1; 4,043 HK users + 434,295 reads on DBMS2. Local `User JOIN user_read` requires zero cross-host data movement.
    2. **Invariant ②**: `Article` (`science` 2× replica) and `Be-Read` (derived via `aid`, no `category` column) always reside together.
  - **2-Level Dynamic Catalog**: SQL planning never hardcodes physical IPs. Level 1 maps each of the 11 logical fragments (e.g., `article_technology`) to a logical shard (`dbms2` → `dbms3`, flipped only during **scaling/draining**). Level 2 maps each logical shard to its currently active physical `IP:Port` (primary ⇄ remote standby, flipped only during **failover**). Thus query optimization, scaling, and failover stay cleanly decoupled.
- **Word-for-Word Script**:
  > "All query speedups rest on two co-location invariants and a two-level dynamic catalog. At the top, the 5 tables split into 11 logical fragments so `User` and 1 million `Read` records always live on the same MySQL node, and `Be-Read` mirrors `Article` with `science` replicated 2x. At the bottom, SQL queries never hardcode host IPs — Level 1 maps fragments to logical shards (flipped during scaling), while Level 2 maps logical shards to active physical endpoints (flipped during failover), completely decoupling routing from topology changes."
- **On-the-Spot Q&A**:
  - **Q: Where is this 2-level catalog stored? What happens if the Coordinator restarts?**
    > **A**: In our current prototype, the catalog and `uid→region` / `aid→category` maps live in Coordinator memory guarded by a `threading.RLock`, and basic routing maps rebuild from MySQL on startup. However, dynamic scaling or failover state would reset on crash — in production, we would externalize this catalog to **etcd** for durable consensus and stateless multi-Coordinator scaling.

---

### 【P5】Streaming Bulk Load & HDFS Sweet Spot (F1, 15 s)

- **What's on screen**: Top-right KPIs: `18.22 s` (1.02M rows, `-20.8%`), `-34.5%` (pure DB write gain), `255.7 MB/s` (8-worker HDFS peak). Middle row: JSON→TSV streaming pipeline with `6.0 s Bound` & `Amdahl Cap: 20.8%` on the left; 16 GB (`Avg File 608 KB`) → `8w Peak` → `16w Hits NameNode Write-Lock Drop` on the right. Bottom: dual benchmark charts (`fig1_bulkload_hdfs.png`).
- **Key concepts explained inline**:
  - **Streaming JSON → TSV (Zero OOM)**: Instead of loading giant JSON files fully into RAM (which risks **OOM** — Out-Of-Memory crashes), we stream line-by-line into sharded tab-separated temporary files (**TSV**) and run parallel **`LOAD DATA LOCAL INFILE`**, which bypasses per-statement SQL parsing in MySQL and speeds up pure DB ingestion by **34.5%** (`17.49 s → 11.46 s` on DBMS1).
  - **Amdahl's Law Bottleneck**: Even though pure MySQL writes sped up 34.5%, end-to-end load time improved 20.8% (`23.02 s → 18.22 s`) because single-threaded Python JSON parsing before `INFILE` took a fixed **~6.0 seconds**, and all 4 secondary indexes plus GTID replication binlogs stayed active during loading.
  - **NameNode Metadata Write-Lock Contention**: In our HDFS scaling benchmark (100 articles = 310 files, 188.7 MB total, average file size just **608 KB**), every small file requires a metadata write lock on the single NameNode before 307 redirect. Concurrency saturates cleanly at **8 workers (255.7 MB/s, 420 files/s)**, then drops at **16 workers (171.0 MB/s)** due to NameNode lock contention and JVM garbage collection jitter.
- **Word-for-Word Script**:
  > "For F1 bulk loading, we stream JSON into sharded TSV files for zero OOM and run parallel `LOAD DATA LOCAL INFILE`, loading 1.02 million rows in 18.22 seconds. Two empirical insights stand out: first, pure MySQL write time dropped **34.5%**, yet end-to-end improved **20.8%** due to a 6-second single-threaded Python JSON parsing bottleneck — classic **Amdahl's Law**. Second, WebHDFS peaks at **8 workers (255.7 MB/s)** and drops at 16 workers because 608 KB small files contend heavily on NameNode's single metadata write lock."
- **On-the-Spot Q&A**:
  - **Q: How would you push bulk-load throughput even further?**
    > **A**: On the relational side, replacing single-threaded Python JSON parsing with multi-process parsing or `orjson` cuts 4–5 seconds off the 6-second serial bound. On the HDFS side, packing small article files into **HAR archives** (or moving to S3/MinIO object storage) eliminates NameNode small-file lock contention.

---

### 【P6】Zero-Double-Count Set-Cover, 0-Shuffle JOIN & Exact AVG (F2 Core, 25 s) ⭐ Centerpiece

- **What's on screen**: 3 visual panels — Top-left **① Min Set-Cover** contrasting 2-node (`DBMS2` only) vs 3-node (`DBMS1 + DBMS3`, `DBMS2` pruned → exact `10,000`); Top-right **② 3-Way JOIN** contrasting `Q4` (`0 Shuffle`, `3.38 ms`) vs `Q5` (`≤10K Art` → `aid Semi-Join` → `Local U ⋈ R` → `Hash ⋈`, `85 ms`); Bottom **③ Algebraic 2-Phase Agg** rewriting `AVG` into `(SUM, COUNT)` partials across 60/40 skewed shards.
- **Key concepts explained inline**:
  - **Greedy Minimum Set-Cover (Zero Double-Count)**: Because `science` (4,500 articles) is replicated on both DBMS1 and DBMS2, naively querying every node for `SELECT COUNT(*) FROM article` would return `4,500 + 10,000 = 14,500`. Our planner computes the required logical fragments from `WHERE`, then greedily picks the fewest shards with **strictly disjoint fragment assignments**: in 2-node mode it queries **only DBMS2** (`10,000`); after scaling `technology` to DBMS3 (3-node mode), it picks **DBMS1 (`science`) + DBMS3 (`technology`)** and **automatically prunes DBMS2**, always returning an exact `10,000`.
  - **0-Shuffle Local 3-Way JOIN (Q4) vs Hybrid Semi-Hash JOIN (Q5)**: **Shuffle** means shipping large intermediate tables across the network to join them. In **Q4** (`science` articles), both co-location invariants plus the 2× `science` replica mean every node has all 3 tables locally, so each MySQL runs the full 3-way JOIN locally with **0 Shuffle (3.38 ms)**. In **Q5** (all categories), DBMS1 lacks `technology` articles — so the Coordinator first fetches ≤10K `Article` rows via set-cover, injects `r.aid IN (...)` (**semi-join**) when selective (≤1,000 matches), pushes local `User ⋈ Read` down to both shards (never pulling 1M rows), and finishes with an in-memory **Hash Join** on `aid` in **85 ms**.
  - **Algebraic `AVG → (SUM, COUNT)` & Stripping Shard `LIMIT`**: Because Beijing has 59.6% of users and Hong Kong has 40.4%, taking `(AVG₁ + AVG₂) / 2` gives wrong equal weights. `sqlglot` rewrites `AVG(x)` into partial `(SUM, COUNT)` pushdowns and computes `(SUM₁ + SUM₂) / (CNT₁ + CNT₂)` at the Coordinator. For `GROUP BY` / `ORDER BY` + `LIMIT`, we also **strip `LIMIT` from shard queries** so no shard prematurely drops a globally top group before final merge.
- **Word-for-Word Script**:
  > "Slide 6 covers three classic distributed SQL correctness and optimization pitfalls we solved. Top-left: **greedy minimum set-cover** prevents double-counting `science` replicas — querying only DBMS2 in 2-node mode, and automatically selecting disjoint DBMS1 plus DBMS3 (pruning DBMS2) after scaling to 3 nodes, always returning an exact 10,000. Top-right: **Q4** executes a zero-shuffle local 3-way JOIN in **3.38 ms**, while all-category **Q5** fetches at most 10K articles first, injects an `aid IN` semi-join when selective, and pushes local `User-Read` joins (**85 ms**). Bottom: under 60/40 regional skew, `sqlglot` rewrites `AVG` into two-phase `(SUM, COUNT)` partials and strips shard `LIMIT`s to prevent truncation."
- **On-the-Spot Q&A**:
  - **Q: In Q5, what if there is no selective filter on `Article` (so more than 1,000 articles match)? Doesn't it pull 1 million `Read` rows?**
    > **A**: No — the `User ⋈ Read` side still executes locally inside MySQL with pushed-down `Read` predicates (like `agreeOrNot = 1`), and when a query has a `LIMIT` without global ordering, the planner applies a safe over-fetch cap (`LIMIT max(limit*5, 500)`) so we never pull 1 million rows into Python memory, keeping Q5 at 84.95 ms.

---

### 【P7】ROWA Writes, O(1) Cache & 25K× Cut (F2 Evaluation, 15 s)

- **What's on screen**: Top-right KPIs: `20,538×` (Q4 Opt), `90,707×` (Redis hit), `721.9 QPS` (`32t · 4.2× Lower P95`). Middle-left: parallel `sci Write` (2.4 ms) to D1 & D2 → Redis `INCR ver:T` (`v4 ✕ ➔ v5 ✓ No KEYS*`). Middle-right: root-cause funnel `Baseline: 1.02M ➔ Pushdown: ≤40 ✓`. Bottom: 6-query log-scale ablation chart (`fig2_ablation_queries.png`).
- **Key concepts explained inline**:
  - **ROWA (Read-One-Write-All)**: Replicated `science` writes execute in parallel across both DBMS1 and DBMS2 via a thread pool (`2.47 ms`), keeping replicas consistent.
  - **O(1) Versioned Cache Invalidation (`INCR` vs `KEYS *`)**: Scanning Redis with `KEYS *table*` on every write is `O(N)` and blocks single-threaded Redis. Instead, we maintain a monotonic counter `ddb:ver:{table}` per table and hash those versions into every cache key (`SHA-256(ver::sql)`). Any write runs a single **`O(1)` Redis `INCR`** (`v4 → v5`), logically invalidating all stale keys instantaneously while old entries expire via 300s TTL. Because slow readers bind the version read at query start, stale cache backfills land on the obsolete key and cannot poison the new version.
  - **Ablation Study & Metrics**: Comparing **Baseline** (full-table pull without pruning/pushdown), **Optimized** (pruning + pushdown), and **Full Stack** (+ Redis) across Q1–Q6. **QPS** = Queries Per Second; **P95** = 95th-percentile tail latency (caching cuts 32-thread P95 by **4.2×**, from `252 ms` to `59.7 ms`).
- **Word-for-Word Script**:
  > "For writes and caching, `science` updates use parallel ROWA dual-writes (**2.4 ms**) followed by an **`O(1)` Redis table-version `INCR`**, avoiding blocking `KEYS *` scans. In the 6-query ablation chart below, Q4's **20,538×** speedup isn't a trick — the physical root cause is cutting cross-host network rows by **25,000×**, from pulling 1.02 million rows down to at most 40 pushed-down rows. Adding Redis reaches **90,707×** and **721.9 QPS** at 32 threads with **4.2×** lower P95 tail latency."
- **On-the-Spot Q&A**:
  - **Q: Is comparing against a 69.5-second baseline fair for Q4?**
    > **A**: Yes, because that baseline directly measures naive federated execution without partition pruning or join pushdown — pulling 1.02 million rows across the LAN into Coordinator memory. Pushdown cuts cross-host rows from 1.02M to ≤40 (25,000× less data). Even on Q5 where full co-location isn't possible, our hybrid semi-join still delivers a solid **538×** speedup.
  - **Q: What if the network drops halfway through a parallel `science` dual-write?**
    > **A**: Currently each shard executes an independent local transaction (`autocommit=True`), leaving a brief partial-write window on mid-flight network partition. In production we would wrap dual-writes in **MySQL XA 2PC** or a WAL-backed retry queue.

---

### 【P8】99% Traffic-Cut Aggregation & Lossless HDFS Video (F3/F4, 15 s)

- **What's on screen**: Top-left (F3): DBMS1 (566K) + DBMS2 (434K) → `Σ` → `10K Partials · GROUP_CONCAT=1MB Safe`, total `1.66 s`. Mid-left (F4): `Day→D1 · Wk/Mo→D2` (`3-Way JOIN: 2.4 ms`) and `WebHDFS 307` → `-c copy +faststart (206)`. Bottom-left KPIs: `~20 ms` cold (`DB 2.4 + HDFS 18 ms`) and `0.19 ms` cached. Right: live Web Console screenshot showing article text, thumbnails, and the playing `Our Tsinghua 2018` video.
- **Key concepts explained inline**:
  - **99% Traffic Cut + `GROUP_CONCAT = 1 MB`**: Pushing `GROUP BY aid` onto both shards shrinks 1,000,000 `user_read` rows down to ~10,000 partial rows (99% less cross-host data), merging in **35 ms** and bulk-loading back in **0.40 s** (`1.66 s` total). Crucially, MySQL defaults `group_concat_max_len` to just **1,024 bytes**, which **silently truncates** popular articles' reader UID lists without raising an error! We explicitly execute `SET SESSION group_concat_max_len = 1048576` (1 MB) on every shard session to prevent silent data corruption.
  - **Zero-Transcode Remuxing (`ffmpeg -c copy +faststart`) & HTTP 206**: Modern browsers dropped legacy `.flv` playback, yet the dataset's `.flv` files already contain browser-native H.264/AAC bitstreams. Instead of CPU-heavy transcoding, `/api/media/article/{aid}/{filename}` runs `ffmpeg -c copy -movflags +faststart` — losslessly repackaging into MP4 in milliseconds, placing the `moov` index atom at the front, and serving cached MP4s via FastAPI `FileResponse` with **HTTP 206 Byte-Range seeking**, while HDFS keeps the original `.flv` untouched.
- **Word-for-Word Script**:
  > "For F3 and F4: recomputing `Be-Read` pushes `GROUP BY` locally onto both shards, cutting cross-host traffic by **99%** (1M rows to 10K partials), while raising `group_concat_max_len` to **1 MB** prevents MySQL's silent 1 KB truncation — finishing in **1.66 seconds**. For Top-5 articles, the 3-way DB JOIN takes just **2.4 ms**, cold fetches take **~20 ms** (mostly sequential HDFS reads), and Redis hits return in **0.19 ms**. To play legacy `.flv` videos natively in browsers, our proxy remuxes H.264/AAC into MP4 via `ffmpeg -c copy +faststart` with HTTP 206 seeking and zero transcoding."
- **On-the-Spot Q&A**:
  - **Q: How long does recomputing `Popular-Rank` take, and why is it slower than `Be-Read`?**
    > **A**: `Popular-Rank` takes **12.07 seconds** because our current implementation runs 6 separate `GROUP BY` scans (daily, weekly, and monthly across both shards, producing 117 + 17 + 5 = 139 buckets). Since weekly and monthly rankings are strict supersets of daily counts, running **1 daily scan** and rolling up weekly/monthly in memory (**Roll-up**) cuts scans by 2/3 and brings latency down to ~3–4 seconds.

---

### 【P9】Cross-Host Failover & Reverse GTID (A1/F5, 20 s) ⭐ HA Centerpiece

- **What's on screen**: Top-right KPIs: `20.4 ms` (Standby Promote), `0 s` (Steady GTID Lag), `RPO = 0` (Reverse Catch-Up). 3-scene storyboard: ① Steady Mutual ROW-GTID (`Lag 0s`) → ② Outage (`20.4 ms` writable promote, `Delta Writes` land on Standby) → ③ Reverse GTID (`WAIT_GTID` catches original primary up before switching back). Middle: live F5 monitor screenshot during failover (`dbms1 down`, `dbms1_standby promoted`). Bottom: 5 F5 monitoring pills.
- **Key concepts explained inline**:
  - **ROW-GTID Replication**: **GTID** (Global Transaction Identifier) assigns every committed MySQL transaction a globally unique ID; **ROW** binlog format logs exact row changes. Remote standbys continuously replay transactions at **0 s steady-state lag**.
  - **Failover Promotion (`20.4 ms`) vs Detection Time (`3–7 s`)**: **20.4 ms** measures the exact promotion and cutover step (`STOP REPLICA` → `RESET REPLICA ALL` → `super_read_only = OFF` / `read_only = OFF` → Level-2 endpoint flip). For real hardware outages, our background heartbeat probes every **1.5 s** (2 s connect timeout) and requires **2 consecutive missed heartbeats** before auto-promoting (preventing false failovers / **split-brain** on transient network blips), giving an end-to-end real-outage **RTO** of **3–7 seconds**.
  - **Reverse-GTID Failback & `RPO = 0`**: **RPO** (Recovery Point Objective) is the maximum acceptable data loss. During an outage, new writes go to the promoted standby. When the original primary returns, we never blindly switch back — we fetch the standby's `Executed_Gtid_Set`, temporarily attach the recovered primary as a **reverse replica** (`SOURCE_AUTO_POSITION = 1`), and block on **`SELECT WAIT_FOR_EXECUTED_GTID_SET(gtid, 15)`** until every outage-period write is synced and read-back verified (**strict `RPO = 0`** for failback, total failback **2.2 s**).
- **Word-for-Word Script**:
  > "For A1 high availability, the critical question is: when a primary fails and new writes go to the promoted standby, how do we avoid losing those writes on failback? Under normal operation, cross-host ROW-GTID runs at **0 s lag**; on outage, we promote the remote standby in **20.4 ms**; when the original primary recovers, we temporarily attach it as a **reverse replica** and block on `WAIT_FOR_EXECUTED_GTID_SET` until every outage-period transaction catches up, verifying strict **RPO = 0** before switching back. Below is our live F5 monitoring console during failover."
- **On-the-Spot Q&A**:
  - **Q: Does 20.4 ms include failure detection? What if the primary suffers an instant power cut under async GTID?**
    > **A**: Two clear distinctions: ① **20.4 ms** is pure promotion and routing cutover; real outage detection adds `1.5 s × 2` missed heartbeats (~3–7 s total RTO). ② Our reverse-GTID protocol guarantees **RPO = 0** for all outage-period writes on failback; for an instant primary power cut, standard async GTID has a tiny millisecond replication-flight window, which production deployments close by enabling **MySQL Semi-Sync replication** (requiring at least 1 standby ACK before commit returns).

---

### 【P10】Dependency-Ordered Scaling & Co-Migrated Cross-DC (A2–A4, 15 s)

- **What's on screen**: Top-left (A2/A3): `DBMS2 ⇄ DBMS3` (`+Scale 683 ms`, `-Drain 742 ms`, 4 fragments / 11,022 rows) with numbered dependency steps (`① Move beread_tech 1st` → `② Move article_tech 2nd` → `③ Move weekly/monthly` → `④ 3-Node 10K Exact ✓`) and safety badge `Verify ➔ Atomic Flip ➔ Cleanup`. Top-right (A4): `DC1·D1 User(BJ)+Read` ➔ `region➔HK 6.8ms` ➔ `DC2·D2 User(HK)+Read`. Bottom: HA & per-fragment scaling latency charts (`fig5_ha_scaling.png`).
- **Key concepts explained inline**:
  - **Why `beread_technology` MUST migrate BEFORE `article_technology`**: `be_read` has only `aid` and **no `category` column**, so extracting `beread_technology` requires a subquery against `article` on the source node (`WHERE aid IN (SELECT aid FROM article WHERE category='technology')`). If `article_technology` were migrated and deleted first, `beread_technology` extraction would return **0 rows**! Both scale-out (`683 ms`) and graceful node drop (`742 ms`) strictly sort `be_read` before `article`, and follow `Copy → Verify row count ≥ source → Atomic catalog flip + cache invalidation → Source cleanup`.
  - **Cross-DC Co-Migration (`6.8 ms`)**: When `UPDATE user SET region='Hong Kong'` runs, moving only the `User` row would leave its `user_read` rows stranded on DBMS1 and break Invariant ① (local `User JOIN Read`). The Coordinator intercepts the update and migrates both the `User` row and all associated `user_read` rows together in **6.81 ms**.
- **Word-for-Word Script**:
  > "For A2–A4 elastic scaling and migration, dependency order matters: because `be_read` has no `category` column and filters via a subquery on `article`, both **683 ms scale-out** and **742 ms graceful drain** strictly migrate `beread_technology` **before** `article_technology`, verifying row counts before atomically flipping the catalog. On the right, when a user updates `region` from Beijing to Hong Kong, we co-migrate both the `User` row and all associated `Read` rows in **6.8 ms** to preserve our co-located JOIN invariant."
- **On-the-Spot Q&A**:
  - **Q: What if concurrent writes hit `article_technology` during that 683 ms migration window?**
    > **A**: Our prototype uses snapshot copy + row-count verification + atomic catalog flip without a dual-write interceptor lock, so concurrent writes to the migrating fragment during those 683 ms could be missed. In production, we would use standard online lock-free migration: **enable dual-write buffer → copy snapshot → catch up via binlog → brief atomic flip**.

---

### 【P11】Full Verification Scorecard & Production Upgrades (15 s)

- **What's on screen**: Left: 3×3 green-check scorecard (`F1–F5` + `A1–A4` all verified on two hosts; zero team-split text). Right: 4 honest `Empirical Bottleneck ➔ Production Upgrade` pairs. Bottom navy banner summarizes highlights and transitions to the live demo.
- **Key concepts explained inline (Right-side 4 upgrades)**:
  1. **32t QPS Ceiling (`1-Worker GIL · Pre-AST`) ➔ `AST LRU + etcd + Multi-Worker`**: The Coordinator runs as a single Python process (`uvicorn --workers 1`), so threads contend on Python's **GIL** (Global Interpreter Lock, limiting execution to 1 CPU core), and `sqlglot.parse_one()` currently runs **before** checking Redis (saturating 1 core at 32t = 721.9 QPS, dipping to 687.3 QPS at 64t alongside the 40-connection pool cap). Adding a pre-parse raw-SQL hash / **LRU** (Least Recently Used) AST cache, **etcd** catalog, and multi-worker processes unlocks linear multi-core QPS.
  2. **Write Atomicity (`Async GTID · No XA 2PC`) ➔ `Semi-Sync + XA 2PC`**: Closes both the async power-cut replication window (**Semi-Sync**) and dual-write partial-failure window (**XA Two-Phase Commit**).
  3. **Agg & Cold Read (`6 Scans 12s · Serial HDFS`) ➔ `Day→Wk/Mo Roll-up + 5w HDFS`**: Cuts `Popular-Rank` from 12s to ~3s via in-memory roll-up and speeds up Top-5 cold reads ~3× via 5-way parallel HDFS fetches.
  4. **100M+ Scale (`In-Mem Map · Small Files`) ➔ `Shard-Prefix ID + HAR / S3`**: Encodes shard keys into ID prefixes (e.g., `bj_10001`) for stateless `O(1)` routing without huge in-memory maps, and packs small media files into **HAR archives** or S3/MinIO to keep NameNode memory low.
- **Word-for-Word Script**:
  > "To wrap up, all 9 requirements passed on our live two-host cluster. Equally important, stress testing exposed four real boundaries with clear production upgrades: the 32-thread QPS plateau comes from single-worker Python GIL plus pre-cache AST parsing — solved by AST LRU, `etcd`, and multi-worker processes; async GTID and ROWA upgrade to Semi-Sync and XA 2PC; `Popular-Rank`'s 6 scans shrink via daily-to-weekly/monthly roll-up plus 5-way HDFS reads; and 100M-row scale replaces in-memory maps with shard-prefix IDs and HAR archiving. Let's watch the live demo."

---

### 【P12】End-to-End Live Cluster Walkthrough (1080p Embedded Video, 1:00–2:27)

- **What's on screen**: Left: embedded 1080p English H.264 MP4 (`demo_walkthrough_en.mp4`, 12.5 MB — **works completely offline**). Right: 6 chapter timestamps (`00:04`–`02:02`).
- **Live One-Line Voiceover Cues (if narrating lightly over the video)**:
  - **`00:04` (01 Monitor & Shards, F1/F5)**: "Live two-host monitor: 5 MySQL nodes healthy, 1.02M rows sharded per spec, 0 s GTID lag, 3,376 HDFS blocks across 2 DataNodes."
  - **`00:17` (02 SQL Ablation, F2)**: "SQL Workbench comparing Q4 3-way JOIN — from tens of seconds unoptimized down to ~3 ms pushed down, and sub-millisecond with Redis."
  - **`00:54` (03 Top-5 Video, F3/F4)**: "Top-5 leaderboard pulling text, images, and lossless remuxed `.flv` video directly from HDFS with instant browser seeking."
  - **`01:21` (04 CRUD / Migrate, F2/A4)**: "Live CRUD plus updating a Beijing user to Hong Kong, co-migrating User and linked Read rows in 6.8 ms."
  - **`01:40` (05 20ms Failover, A1)**: "Simulated DBMS1 outage — 20 ms remote standby promotion accepting new writes, then reverse-GTID recovery verifying zero data loss."
  - **`02:02` (06 Scale & Audit, A2/A3)**: "One-click scale-out to DBMS3 (683 ms, 11,022 rows), verifying exact 10,000 article count across 3 nodes, then graceful drain back to zero."
- **Closing Line**:
  > "That concludes our presentation and live walkthrough — we can jump to any timestamp on the right during Q&A. Thank you for listening, and I'm happy to take your questions!"

---

# Part 3: Professor Defense Q&A Bank (20 Self-Contained Questions)

> Prioritize the **8 starred (⭐) high-frequency questions** first. Every answer is self-contained with exact code and benchmark evidence.

---

## Group A: Sharding, Replication & Catalog (Q1–Q3)

### Q1 ⭐: Why are the two co-location invariants so important? What breaks without them?
- **🎯 What the examiner tests**: Understanding how data placement governs distributed `JOIN` communication cost.
- **🗣️ 30-Second Model Answer**:
  > "The assignment's rules encode two powerful co-location invariants: first, `User` and 1 million `user_read` rows always sit on the same MySQL node by `uid`, turning `User JOIN user_read` into a zero-network local join; second, `Article` and `Be-Read` sit together with `science` replicated 2×, so all 3 tables are locally present on both nodes for `science` 3-way joins (3.38 ms, zero shuffle). Without co-location, joins require shipping hundreds of thousands of rows across the LAN, pushing latency from milliseconds to tens of seconds."
- **🔍 Evidence**: `coordinator/config.py:110–190`; Q3 local `User ⋈ Read` = `2.59 ms` vs pull baseline `42.68 s`.
- **⚠️ Watchout**: Never claim *all* 3-way joins are zero-shuffle — only `science` (Q4) is fully local; all-category Q5 uses hybrid semi-hash join (`85 ms`).

### Q2: Where is the 2-level catalog stored? What happens if the Coordinator crashes and restarts?
- **🎯 What the examiner tests**: Metadata durability and single-point-of-failure awareness.
- **🗣️ 30-Second Model Answer**:
  > "In our prototype, the 2-level catalog and `uid→region` / `aid→category` maps live in Coordinator memory protected by `threading.RLock`, and startup rebuilds base routing maps from MySQL. We explicitly recognize this boundary: if the Coordinator crashes after dynamic scaling or failover, in-memory topology resets to default. Production deployment moves this catalog into **etcd** for durable Raft-backed storage and stateless multi-Coordinator scaling."
- **🔍 Evidence**: `coordinator/cluster_manager.py:32–44`.

### Q3: How do dual-replica `science` writes stay consistent? What if DBMS2 disconnects mid-write?
- **🎯 What the examiner tests**: ROWA vs distributed transaction atomicity (XA 2PC).
- **🗣️ 30-Second Model Answer**:
  > "We use **ROWA (Read-One-Write-All)**: `science` writes execute in parallel across DBMS1 and DBMS2 via a thread pool (`2.47 ms`), followed by an `O(1)` Redis version `INCR`. Honestly, each shard currently commits an independent local transaction (`autocommit=True`) without XA two-phase commit, so a network partition between the two writes leaves a brief partial-write window. Wrapping dual-writes in **MySQL XA 2PC** or a WAL-backed retry queue eliminates that window in production."
- **🔍 Evidence**: `benchmark_results.json:234–238` (`insert: 2.47 ms`, `update: 2.31 ms`, `delete: 2.28 ms`).

---

## Group B: Bulk Loading & HDFS Storage (Q4–Q6)

### Q4 ⭐: Pure MySQL writes sped up 34.5% with `LOAD DATA INFILE`, so why was end-to-end only 20.8% faster?
- **🎯 What the examiner tests**: Real profiling literacy (Amdahl's Law).
- **🗣️ 30-Second Model Answer**:
  > "That's classic **Amdahl's Law**. On 1 million `user_read` rows, DBMS1 dropped from `17.49 s` with batched `INSERT` to `11.46 s` with `LOAD DATA LOCAL INFILE` — a genuine **34.5%** pure-DB gain. However, single-threaded Python JSON parsing to split rows into TSV files took a fixed **~6.0 seconds** before MySQL even started, and 4 secondary indexes plus GTID binlogs stayed active. Switching JSON parsing to multiprocessing or `orjson` would shave another 4–5 seconds off end-to-end load time."
- **🔍 Evidence**: `benchmark_results.json:46–69, 113–136` (`23.015 s → 18.218 s` total = `-20.8%`).

### Q5 ⭐: Why did WebHDFS peak at 8 workers (255.7 MB/s), drop at 16 workers (171 MB/s), and partially recover at 24?
- **🎯 What the examiner tests**: HDFS internals (single NameNode metadata lock + small-file overhead).
- **🗣️ 30-Second Model Answer**:
  > "Our benchmark uploaded 100 articles = 310 files totaling 188.7 MB — an average file size of just **608 KB**, far smaller than HDFS's 128 MB block size. Every WebHDFS upload must acquire the single NameNode's metadata write lock before redirecting to a DataNode. Eight workers saturated the two-host NIC/disk pipeline (`255.7 MB/s`, 420 files/s); at 16 workers, concurrent short-lived connections caused heavy NameNode lock contention and JVM GC jitter, dropping throughput to `171.0 MB/s`; 24 workers overlapped more I/O (`236.7 MB/s`) but remained below the 8-worker sweet spot. Production solves small-file contention via **HAR archiving** or object storage."
- **🔍 Evidence**: `benchmark_results.json:137–188` (`0` errors across all runs).

### Q6: What broke when deploying HDFS across two Docker hosts, and why use `network_mode: host`?
- **🎯 What the examiner tests**: Genuine hands-on multi-host deployment experience.
- **🗣️ 30-Second Model Answer**:
  > "WebHDFS works in two hops: NameNode (`:29870`) replies with an **HTTP 307 Redirect** pointing the client to a DataNode. Under default Docker bridge networking, DataNodes register private container IPs (`172.18.0.x`) that the other physical host cannot reach. Setting **`network_mode: host`** on NameNode and both DataNodes binds them directly to real LAN IPs (`172.31.32.2` and `172.31.35.36`), fixing cross-host 307 redirects and removing container NAT overhead."
- **🔍 Evidence**: `docker/dc1-qjh000/docker-compose.yml`, `docker/dc2-qjh002/docker-compose.yml`, `coordinator/hdfs_client.py`.

---

## Group C: SQL Optimization, JOINs & Caching (Q7–Q11)

### Q7 ⭐: How do you prevent double-counting `science` replicas on `COUNT(*)`, especially after scaling to 3 nodes?
- **🎯 What the examiner tests**: Replication transparency under dynamic topology.
- **🗣️ 30-Second Model Answer**:
  > "Our planner runs a **greedy minimum set-cover algorithm** over required logical fragments and assigns each selected shard a strictly disjoint subset of fragments: in **2-node mode**, DBMS2 alone covers both `article_science` and `article_technology`, so DBMS1 is pruned and we get an exact `10,000`. After scaling `technology` to **DBMS3 (3-node mode)**, DBMS1 and DBMS2 both hold `science` (4,500) while DBMS3 holds `technology` (5,500) — the algorithm selects **DBMS1 (`science`) + DBMS3 (`technology`)** and **automatically prunes DBMS2**, still returning an exact `10,000` instead of `14,500`."
- **🔍 Evidence**: `coordinator/query_engine.py:292–310` (`_choose_minimal_covering_shards`).

### Q8 ⭐: Is Q4's 20,538× speedup (69.5 s → 3.38 ms) fair? How was the baseline measured?
- **🎯 What the examiner tests**: Critical evaluation of benchmark claims.
- **🗣️ 30-Second Model Answer**:
  > "We are completely transparent about the baseline: it disables pruning and pushdown, forcing the Coordinator to pull all 3 tables (**1.02 million rows**) over the LAN into Python memory for joining (`69.5 s`). With optimization enabled, replica-aware routing pushes the entire 3-way JOIN, `agreeOrNot = 1`, and `LIMIT 20` down to MySQL indexes on both nodes, returning **at most 40 rows** (`3.38 ms`). The physical root cause of the 20,538× speedup is cutting cross-host network rows by **25,000×** (1.02M → ≤40). Even on Q5 where full co-location isn't possible, semi-join still achieves a solid **538×** speedup."
- **🔍 Evidence**: `benchmark_results.json:277–295` (Q4: `69,481.5 ms → 3.383 ms`; Q5: `45,710.7 ms → 84.951 ms`).

### Q9: How does all-category Q5 run in 85 ms instead of 45 seconds?
- **🎯 What the examiner tests**: Non-co-located distributed JOIN execution (Semi-Join + Hash Join).
- **🗣️ 30-Second Model Answer**:
  > "Since DBMS1 lacks `technology` articles, Q5 uses **Hybrid Co-located Semi-Hash Join**: first, it fetches matching `Article` rows via minimal set-cover (≤10K rows, a few milliseconds); second, if selective predicates match **≤1,000 articles**, it injects `r.aid IN (...)` as a semi-join filter; third, `User ⋈ Read` still executes locally inside MySQL on both shards with pushed predicates and a safe over-fetch `LIMIT`, never pulling 1M `Read` rows; finally, the Coordinator performs an in-memory Hash Join on `aid` (`84.95 ms` total)."
- **🔍 Evidence**: `coordinator/query_engine.py:931–1003` (`HYBRID_COLOCATED_SEMI_HASH_JOIN`).

### Q10: Why can't you push `AVG()` down directly and average the two shard results?
- **🎯 What the examiner tests**: Algebraic vs distributive aggregation theory.
- **🗣️ 30-Second Model Answer**:
  > "`COUNT/SUM/MIN/MAX` are distributive, but `AVG` is algebraic — because our shards have a **60/40 regional skew** (5,957 Beijing vs 4,043 Hong Kong), `(AVG₁ + AVG₂) / 2` misweights both regions at 50%. `sqlglot` rewrites `AVG(x)` into partial `SUM(x)` and `COUNT(x)` pushdowns, and the Coordinator computes `(SUM₁ + SUM₂) / (CNT₁ + CNT₂)`. We also strip shard-level `LIMIT` clauses on `GROUP BY`/`ORDER BY` queries so no shard truncates a globally top group before merging."
- **🔍 Evidence**: `coordinator/query_engine.py:585–588`.

### Q11 ⭐: How does Redis avoid stale reads after writes without blocking `KEYS *`? What about cache races?
- **🎯 What the examiner tests**: Versioned cache invalidation and concurrency safety.
- **🗣️ 30-Second Model Answer**:
  > "Scanning with `KEYS *` is `O(N)` and stalls single-threaded Redis. We store a monotonic version key `ddb:ver:{table}` per table and hash those versions into every cache key (`SHA-256(ver::sql)`). Any write pipelines a single **`O(1)` `INCR`**, instantaneously invalidating all stale queries while old entries expire via 300s TTL. Because slow readers bind the version fetched *before* reading MySQL, any delayed cache backfill writes to the obsolete version key and cannot corrupt the new version."
- **🔍 Evidence**: `coordinator/cache_manager.py:41–104`.

---

## Group D: Analytics & Multimedia Streaming (Q12–Q14)

### Q12: Why does recomputing `Be-Read` take only 1.66 s, and what did `GROUP_CONCAT=1MB` fix?
- **🎯 What the examiner tests**: Two-phase distributed aggregation and real MySQL pitfalls.
- **🗣️ 30-Second Model Answer**:
  > "First, pushing `GROUP BY aid` locally onto DBMS1 (566K rows) and DBMS2 (434K rows) compresses 1,000,000 rows into ~10,000 partial rows — a **99% cross-host traffic reduction** — merging in **35 ms** and bulk-loading back via `INFILE` in **0.40 s** (`1.66 s` total). Second, MySQL's default `group_concat_max_len` is only **1,024 bytes**, which **silently truncates** popular articles' reader UID lists without throwing an error. Explicitly setting `SET SESSION group_concat_max_len = 1048576` (1 MB) prevents silent data corruption."
- **🔍 Evidence**: `coordinator/analytics.py:63`; `benchmark_results.json:191–205`.

### Q13: Why does `Popular-Rank` take 12.07 s compared to `Be-Read`'s 1.66 s?
- **🎯 What the examiner tests**: Bottleneck diagnosis and optimization reasoning.
- **🗣️ 30-Second Model Answer**:
  > "`Be-Read` scans `user_read` once, whereas `Popular-Rank` currently runs 6 separate `GROUP BY` scans (daily, weekly, and monthly across both shards, yielding 117 + 17 + 5 = 139 buckets). Because weekly and monthly totals are exact supersets of daily counts, switching to **1 daily scan** plus an in-memory **Roll-up** for weekly and monthly cuts scans by 2/3 and drops runtime to ~3–4 seconds."
- **🔍 Evidence**: `benchmark_results.json:206–225`.

### Q14 ⭐: Browsers can't play `.flv` natively — how does video playback seek smoothly, and where do the 20 ms go on cold Top-5?
- **🎯 What the examiner tests**: Multimodal datapath separation and media proxy mechanics.
- **🗣️ 30-Second Model Answer**:
  > "On cold daily Top-5 (`22.0 ms`), the 3-way MySQL JOIN takes just **2.38 ms**, while **19.64 ms (88%)** is sequential HDFS fetching across 5 articles (parallelizing 5 HDFS threads cuts that to ~6 ms); Redis hits return in **0.19 ms**. For `.flv` playback, the files already contain browser-native H.264/AAC streams inside a legacy FLV container. Our proxy runs **`ffmpeg -c copy -movflags +faststart`** — lossless container remuxing with **zero video re-encoding** — caches the MP4, and serves it via FastAPI `FileResponse` with **HTTP 206 Byte-Range seeking**, keeping HDFS's original `.flv` untouched."
- **🔍 Evidence**: `coordinator/app.py:256–293`; `benchmark_results.json:307–325`.

---

## Group E: High Availability & Elastic Scaling (Q15–Q18)

### Q15 ⭐: Does 20.4 ms failover include failure detection? How long if you unplug a real server?
- **🎯 What the examiner tests**: Detection time vs promotion time.
- **🗣️ 30-Second Model Answer**:
  > "**20.4 ms** is specifically the promotion and routing cutover time once failure is confirmed (`STOP REPLICA` → `RESET REPLICA ALL` → disable read-only → flip Level-2 endpoint). For a real power/network cut, our background heartbeat pings every **1.5 s** (2 s timeout) and requires **2 consecutive missed heartbeats** before promoting to prevent transient-blip split-brain — giving a real-outage **RTO** of **3–7 seconds**."
- **🔍 Evidence**: `coordinator/cluster_manager.py:320–384`; `benchmark_results.json:414–445`.

### Q16 ⭐: How do you guarantee `RPO = 0` on failback, and what about an instant power cut under async GTID?
- **🎯 What the examiner tests**: Failback consistency vs async replication limits.
- **🗣️ 30-Second Model Answer**:
  > "Two distinct guarantees: ① **Outage-period writes on failback**: strictly **`RPO = 0`**. When the primary returns, we read the promoted standby's `Executed_Gtid_Set`, attach the primary as a temporary **reverse replica**, and block on **`SELECT WAIT_FOR_EXECUTED_GTID_SET(gtid, 15)`** until every outage write syncs and verifies before flipping traffic back (`2.2 s`). ② **Instant primary power-cut window**: standard async GTID has a tiny millisecond in-flight window before binlogs reach the remote host; production deployments close that last millisecond by enabling **MySQL Semi-Sync replication**."
- **🔍 Evidence**: `coordinator/cluster_manager.py:394–466` (line 444).

### Q17 ⭐: Why must `beread_technology` migrate before `article_technology`, and what about concurrent writes during migration?
- **🎯 What the examiner tests**: Derived schema dependencies and online migration concurrency.
- **🗣️ 30-Second Model Answer**:
  > "First, `be_read` has no `category` column — extracting `beread_technology` requires a subquery on `article` (`WHERE aid IN (SELECT aid FROM article WHERE category='technology')`). Deleting `article_technology` first would return **0 rows** for `beread_technology`! So both scale-out (`683 ms`) and drain (`742 ms`) strictly sort `be_read` before `article`, verifying row counts before atomically flipping the catalog. Second, during that 683 ms window our prototype copies a snapshot without a dual-write lock; production upgrades to **dual-write buffer → snapshot copy → binlog catch-up → atomic flip**."
- **🔍 Evidence**: `coordinator/cluster_manager.py:643–648, 686`; `benchmark_results.json:446–529`.

### Q18: Why co-migrate `user_read` when a user changes `region`? What if a power user has 100K reads?
- **🎯 What the examiner tests**: Maintaining co-location invariants and handling skewed heavy-hitter users.
- **🗣️ 30-Second Model Answer**:
  > "Moving `User` alone leaves their `user_read` rows stranded on the old shard, breaking Invariant ① so local `User JOIN user_read` silently misses their history. Our `UPDATE user SET region=...` handler co-migrates both `User` and all linked `user_read` rows (`6.81 ms` for typical ~100 reads). For a heavy-hitter user with 100K reads, production would switch to **async batched migration (2,000 rows/batch)** with a temporary cross-shard fallback route until completion."
- **🔍 Evidence**: `coordinator/query_engine.py:1425–1504`; `benchmark_results.json:231`.

---

## Group F: Concurrency Bottlenecks & Large-Scale Roadmap (Q19–Q20)

### Q19 ⭐: Why did cached throughput peak at 32 workers (721.9 QPS) and dip at 64 workers (687.3 QPS)?
- **🎯 What the examiner tests**: Source-level bottleneck diagnosis.
- **🗣️ 30-Second Model Answer**:
  > "Three code-verified factors: ① Coordinator runs as a single process (`uvicorn --workers 1`), so threads contend on Python's **GIL** (1 CPU core); ② `query_engine.py` currently runs CPU-bound **`sqlglot.parse_one()`** *before* checking Redis, charging a parse tax even on cache hits; ③ our MySQL connection pool caps at `maxconnections=40`, queuing cache misses at 64 threads. Adding a pre-parse SQL hash / AST LRU cache plus multi-worker stateless Coordinators scales QPS linearly into the thousands."
- **🔍 Evidence**: `benchmark_results.json:398–411`; `coordinator/cluster_manager.py:68`.

### Q20: If data grows 100× (100M reads / 1M users / 160 GB media), what breaks first and how do you evolve?
- **🎯 What the examiner tests**: Scale-out architectural maturity.
- **🗣️ 30-Second Model Answer**:
  > "Three components hit limits first: ① **In-memory routing maps** (`uid_region_map`) grow to tens of GB at 100M users → encode shard keys in **ID prefixes** (`bj_10001`) or consistent hashing for stateless `O(1)` routing; ② **HDFS NameNode RAM** saturates under 3M+ 600 KB small files → pack per-article assets into **HAR archives** or migrate media to **MinIO / S3**; ③ **Single Coordinator** → move the 2-level catalog into **etcd** behind an L4 load balancer with multiple stateless Coordinator replicas."

---

# Part 4: 10-Minute Pre-Talk Cheat Sheet

## 4.1 Exact Numbers One-Pager

| Category | Exact Verified Metrics |
|---|---|
| **Deployment** | **2 physical hosts** (`qjh000` / `qjh002`), **10 Docker containers**, **5× MySQL 8.0**, **11 logical fragments** |
| **Dataset (Seed 42)** | User `10,000` (BJ `5,957` 60% / HK `4,043` 40%); Article `10,000` (sci `4,500` 2× / tech `5,500`); Read `1,000,000` (BJ `565,705` / HK `434,295`); Be-Read `10,000`; Popular `139` (daily 117 / wk 17 / mo 5); Media `16 GB` (3,376 HDFS blocks, RF=2) |
| **F1 Bulk Load** | 1.02M rows in **`18.22 s`** (`-20.8%` E2E, **`-34.5%`** pure DB, `6.0 s` JSON parse); HDFS 8w peak **`255.7 MB/s`** (`608 KB` avg file) |
| **F2 SQL & Cache** | Q4 **`20,538×`** (`69.5 s → 3.38 ms`, `1.02M → ≤40 rows` = **25,000×** less data); Q5 **`85 ms`** (`538×`); Redis **`90,707×`** (`0.77 ms`); 32t **`721.9 QPS`** (`4.2×` lower P95); dual-write **`2.4 ms`** |
| **F3 / F4** | `Be-Read` **`1.66 s`** (**99%** traffic cut, `35 ms` merge, `GROUP_CONCAT=1MB`); `Popular-Rank` `12.07 s`; Top-5 cold **`~20 ms`** (DB `2.4 ms` + HDFS `18 ms`), cached **`0.19 ms`** |
| **A1 Failover** | Promote **`20.4 ms`** (D1) / **`19.6 ms`** (D2); steady GTID **`0 s`**; reverse-GTID failback **`2.2 s`**, **`RPO = 0`**; heartbeat `1.5 s × 2` (3–7 s real RTO) |
| **A2 / A3 / A4** | Scale-out DBMS3 **`683 ms`** (4 frags, `11,022` rows); graceful drain **`742 ms`**; cross-DC user+read migrate **`6.8 ms`** |

## 4.2 Code Quick-Jump Map (If Asked to Open Code Live)

| Topic | File | Function / Line |
|---|---|---|
| 11 fragments & 5-node topology | `coordinator/config.py` | `default_nodes()`, `default_fragments()` |
| Greedy min set-cover (anti-double-count) | `coordinator/query_engine.py` | `_choose_minimal_covering_shards()` (~L292) |
| `AVG → (SUM, COUNT)` AST rewrite | `coordinator/query_engine.py` | `exp.Avg` handling (~L585) |
| Q4 0-shuffle & Q5 hybrid semi-join | `coordinator/query_engine.py` | `HYBRID_COLOCATED_SEMI_HASH_JOIN` (~L883–1035) |
| Cross-DC `User + Read` co-migration | `coordinator/query_engine.py` | `_migrate_user_cross_shard()` (~L1425) |
| Redis `O(1)` table-version invalidation | `coordinator/cache_manager.py` | `make_key()`, `invalidate_tables()` (L41–104) |
| 2-phase `Be-Read` + `GROUP_CONCAT=1MB` | `coordinator/analytics.py` | `populate_be_read()` (L32–200, L63) |
| Lossless `.flv`→MP4 proxy + HTTP 206 | `coordinator/app.py` | `get_article_media()` (L256–294) |
| Heartbeat, 20ms promote, reverse GTID | `coordinator/cluster_manager.py` | `_heartbeat_loop` (L320), `promote_standby` (L345), `failback_primary` (L394, L444) |
| Dependency-ordered scaling (`be_read` 1st) | `coordinator/cluster_manager.py` | `expand_cluster` (L625), `drop_cluster_node` (L675, L686) |
| Streaming TSV + parallel `INFILE` | `coordinator/bulk_loader.py` | `load_all()`, `_load_table_infile()` |

## 4.3 3-Minute Pre-Flight Checklist

1. **Test Slide 12 Video**: Open `DDB_Defense_EN.pptx` on the presentation laptop, flip to Slide 12, click play, and test scrubbing — the H.264 MP4 is embedded inside the `.pptx` and **plays offline with zero external dependencies**.
2. **Enable Presenter View**: If dual displays are available, PowerPoint Presenter View displays concise English speaker notes under every slide.
3. **Live Cluster URL (Optional)**: `http://172.31.32.2:28080` (reachable on campus/lab LAN). If no lab LAN is available in the classroom, seamlessly use Slide 12's 6 chapter timestamps as live proof.
4. **Golden Q&A Rule**: Give a **1-sentence direct conclusion first → mechanism & exact number → code location** (within 30 seconds). For out-of-scope production questions, never bluff — state the prototype boundary honestly and cite the exact production upgrade (`etcd`, `Semi-Sync`, `XA 2PC`, shard-prefix IDs, `HAR`).
