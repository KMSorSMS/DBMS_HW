# A Distributed Database for Article Readership

Ziwei Yuan (Liam) 2026310771  /  Pablo Biedma 2026380020  /  29 December 2026

Nine-minute defense plan (~8 min 45 sec total, leaving 15 s buffer under the 9:00 cap). Liam covers Slides 1–6 (3:00), Pablo covers Slides 7–11 (3:05), then we launch the 2:27 silent English recording on Slide 12: Liam narrates 00:00–01:13 (73 s) and Pablo narrates 01:13–02:27 (74 s). Total speaking time is balanced 50/50 (Liam 4:13, Pablo 4:19).

Slides 6–11 embed auto-looping live demo GIFs directly beside each mechanism diagram. Slide 12 holds the full 02:27 silent recording (click in PowerPoint Slide Show; backup: [demo_walkthrough_en.mp4](demo_walkthrough_en.mp4)).

| Segment | Speaker | Clock | Duration |
|---|---|---|---|
| Slides 1–6 (Overview, Architecture, Sharding, Bulk Load, Live Monitor GIF) | Ziwei Yuan (Liam) | 00:00–03:00 | 3m 00s |
| Slides 7–11 (Optimizer/Q4, XA 2PC, HDFS/Top-5, HA, Scaling — each w/ Live GIF) | Pablo Biedma | 03:00–06:05 | 3m 05s |
| Slide 12 Full Demo Part 1 (Monitor, SQL, Be-Read, Daily Top-5 + Video) | Ziwei Yuan (Liam) | Video 00:00–01:13 | 1m 13s |
| Slide 12 Full Demo Part 2 (Wk/Mo, XA CRUD, Outage, +DBMS3/-DBMS3) | Pablo Biedma | Video 01:13–02:27 | 1m 14s |
| **Total (including ~15 s slide/video transition buffer)** | **50/50 Split** | **~08:45** | **≤ 9:00** |

## Liam   /   Main Talk (Slides 1–6 · 00:00–03:00)

Begin on Slide 1. At the end of Slide 6, hand over smoothly to Pablo and advance to Slide 7.

### 00:00–00:20   1. A Distributed Database for Article Readership

Hello everyone. I'm Liam, and this is Pablo. We built a two-host distributed database for cross-region article readership. I will cover our architecture, sharding, bulk load, and monitor, and Pablo will cover query optimization, XA transactions, media, failover, and scaling.

### 00:20–00:50   2. Where Should a Single Read Event Go?

Let's start with a simple example. A Beijing reader opens a technology article with text, images, and video. Our coordinator routes this request along three paths. First, the user and read record stay together on DBMS1 for fast local joins. Second, technology articles stay on DBMS2 as one copy. Third, heavy media stays outside MySQL and streams from HDFS.

### 00:50–01:24   3. Two Physical Hosts Share Every Role

Here is our live deployment across two Linux servers, qjh000 and qjh002. On host one, our coordinator parses SQL with sqlglot, stores the 11-fragment catalog in SQLite, and caches repeated reads in Redis 7. Each host runs one MySQL 8 primary and a cross-host GTID hot standby for the other primary, plus DBMS3 on host two for scaling. Below, two HDFS DataNodes replicate every media block across both hosts.

### 01:24–02:00   4. Where the Five Tables Live Across Both Sites

This diagram shows all five course placement rules. At the top, User is split by region, and Read follows User so every reader's records stay on the same node. In the middle, science articles and Be-Read statistics are replicated on both DBMS1 and DBMS2, while technology stays on DBMS2. At the bottom, Popular-Rank puts daily rankings on DBMS1 and weekly or monthly on DBMS2. Replicating science lets both sites join locally.

### 02:00–02:28   5. Loading and Verifying 1.02 Million Rows

For bulk loading, parallel LOAD DATA ingests 1.02 million structured rows in 18.22 seconds. Beijing receives 5,957 users and 565,705 reads, and Hong Kong holds the rest. We verify integrity immediately: joining User and Read returns exactly one million rows, and counting Article returns ten thousand logical rows—not 14,500 physical rows—even with pruning off.

### 02:28–03:00   6. Real-Time Telemetry Across All Five Nodes

Our live Web Console tracks the whole cluster on one screen. The top table shows all five MySQL nodes, matching standby row counts, zero-second GTID lag, and an idle DBMS3 ready to join. Below it sit our 11-fragment catalog and both HDFS DataNodes at 30,496 blocks. Next, Pablo will show how we speed up queries, keep replicas atomic, serve media, and handle failures and scaling.

## Liam   /   Demo Narration (Slide 12 · Video 00:00–01:13)

Start the video clock at playback. Follow the exact on-screen triggers below and hand over to Pablo cleanly by 01:11–01:13.

**00:00** *[Intro banner fades into Tab 1]*  You're looking at our two live lab servers. Let's start with the monitor.

**00:07** *[Green spotlight on 5-node table & fragment catalog]*  Here are both primaries and their cross-host GTID standbys at zero-second lag. Below are the 11 fragment owners and both 30,496-block HDFS nodes.

**00:21** *[Tab 2 SQL Workbench — checkboxes toggle OFF then ON]*  In the SQL Workbench, toggling optimizations off and on shows the plan shift—separate from our paired Q4 benchmark.

**00:32** *[Blue Beijing pruning box → science 3-way → Redis HIT]*  A Beijing filter skips DBMS2. For science, both sites join locally, and repeating the query hits Redis.

**00:47** *[Orange HYBRID box for all-category join]*  Adding technology triggers our hybrid cross-shard join.

**00:53** *[Tab 2 GROUP BY region (5,957 & 4,043)]*  Next, two-phase pushdown merges the regional counts.

**00:57** *[Tab 4 green Be-Read rebuild completes (2.12 s)]*  Be-Read rebuilds from one million reads in 2.1 seconds.

**01:01** *[Tab 3 Daily Top-5 loads with text & images]*  Daily Top-5 loads on DBMS1 with strict HDFS media.

**01:05** *[Tab 3 live HDFS video begins playing]*  This video streams live from HDFS. Next, Pablo takes over.

## Pablo   /   Main Talk (Slides 7–11 · 03:00–06:05)

Take over on Slide 7. After Slide 11, advance to Slide 12, click the embedded video, and let Liam start the demo narration.

### 03:00–03:40   7. Local Joins Cut Q4 from 7.40 s to 7.18 ms

Thanks Liam. Our sqlglot optimizer applies shard pruning, replica deduplication, weighted two-phase aggregation, and local join pushdown. On Q4, ten alternating pairs with Redis off verified identical top-20 rows. Because 4,500 science articles exceed our 1,000-ID semijoin cap, the hybrid plan pushes User-Read locally and hash-joins in Python in 7.4 seconds. Pushing the full three-way join sends at most 20 rows per site—7.2 milliseconds, over a thousand times faster. Our O(1) table-version Redis cache lifts peak throughput to 721.9 QPS.

### 03:40–04:18   8. Keeping Both Sites Atomic with MySQL XA 2PC

Fast local joins require synchronized science copies. For any two-site write—like a science article or a read updating dual Be-Read rows—the coordinator acquires OperationGate, writes an in-branch receipt, and runs MySQL XA PREPARE under flush-on-commit durability. One durable SQLite decision gates XA COMMIT, and recovery checks server UUIDs and receipts. Single-site inserts take 17 milliseconds, dual-site reads with Be-Read updates take 44 milliseconds, and a full XA Be-Read rebuild finishes in 2.34 seconds.

### 04:18–04:53   9. 30,496 Verified HDFS Files & Top-5 Media Streaming

MySQL stores only media references while HDFS serves every byte. With local fallback off, our WebHDFS SHA-256 audit matched all 30,496 files—10,000 texts, 19,987 images, and 509 videos: 15.6 gibibytes logical and 31.5 gibibytes physical at replication factor two, with zero missing blocks. Top-5 queries route daily to DBMS1 and weekly or monthly to DBMS2, returning results and text previews in 17 to 32 milliseconds cold, or under 0.4 cached, while images and HTTP 206 video stream separately.

### 04:53–05:29   10. Real Outage Auto-Failover in 2.21 Seconds

To test real fault tolerance, we stopped the DBMS1 container on host one during active reads. After two missed heartbeats at 1.54 seconds, the coordinator checked XA RECOVER on the standby, promoted it on host two in 25 milliseconds, and resumed verified reads of 5,957 Beijing users in 2.21 seconds. GTID-subset failback took 1.19 seconds. Because async GTID avoids commit-path RTT, abrupt crashes still risk recent writes; our video separately shows a simulated promotion.

### 05:29–06:05   11. Atomic +DBMS3 / -DBMS3 & Cross-DC Migration

Finally, we support elastic scaling and cross-host migration under OperationGate and XA. Joining DBMS3 moves four paired fragments—11,022 technology and ranking rows—in 901 milliseconds with read-back checks. After a coordinator restart, SQLite restores the three-node layout and still counts ten thousand articles; draining DBMS3 takes one second. Separately, updating a user's region atomically migrates that user and their reads across hosts in 49 milliseconds. Now let's watch the live demo—Liam will start us off.

## Pablo   /   Demo Narration (Slide 12 · Video 01:13–02:27)

Take over at 01:13 when the Weekly (DBMS2) green spotlight appears. Wait until 01:43 for the simulated outage card.

**01:13** *[Green Weekly → Routed to DBMS2 spotlight]*  Weekly and monthly rankings route to DBMS2, hit Redis on repeat, and list featured HDFS videos across both sites.

**01:23** *[Tab 2 XA INSERT / UPDATE / DELETE + User region move]*  Next, we insert, update, and delete a science article via XA across both sites, then update a user's region to migrate that user and any reads they have across hosts.

**01:43** *[Tab 4 red Simulated Outage result → 01:47 Monitor purple promoted]*  This simulated promotion skips detection—separate from our 2.21-second container stop—and routes Beijing traffic to the host-two standby.

**01:51** *[Tab 2 live INSERT uid=99992 → GTID failback → read-back]*  We write a probe user to the standby, run GTID failback when DBMS1 returns, and read that exact user back on the primary.

**02:05** *[Tab 4 blue +DBMS3 expansion → Tab 1 active → 3-node COUNT=10,000]*  Expanding to DBMS3 atomically moves all 11,022 technology and ranking rows in under a second, while article count stays at ten thousand.

**02:18** *[Tab 4 orange -DBMS3 drain completes → 02:22 Closing 9-card scorecard]*  Draining DBMS3 returns every row cleanly. That covers all core and bonus features—thank you, and we welcome your questions.

## Professor Q&A Bank (22 Key Technical Questions)

All measured timings below come from the verified two-host lab snapshot (`report/verified_revision_results.json`, Dec 22) and our live post-PR2 verification on `qjh000` & `qjh002` (Dec 23: 36/36 unit tests, live smoke/replica checks, paired Q4 `1,029.4×`).

### 1. Fragmentation, Placement & Query Optimization

#### Q1. Why replicate science articles on both sites instead of keeping one copy?  `[Liam / Pablo]`

The course schema mandates science copies on both DBMS1 and DBMS2. Because User and Read are co-located by region on each site, having a local science copy allows both DC1 and DC2 to execute the full three-way join User ⋈ Read ⋈ Article(science) locally with zero cross-host row shuffling. The trade-off is that writes to science articles and science Be-Read rows must be coordinated atomically via XA 2PC.

#### Q2. Why does SELECT COUNT(*) FROM article return 10,000 instead of 14,500—even with pruning turned off?  `[Liam / Pablo]`

The physical table holds 4,500 science rows on DBMS1 and 10,000 rows (4,500 science + 5,500 technology) on DBMS2. Our planner uses the dynamic fragment catalog to choose a deduplicated shard cover so every logical fragment is counted once: in the 2-node layout DBMS2 alone covers both categories; after +DBMS3 expansion it queries one science owner plus DBMS3. Even with pruning disabled, the coordinator fetches fragment-scoped or deduplicated rows so replicated science rows are never double-counted.

#### Q3. How do you compute a distributed AVG, GROUP BY, or OFFSET/LIMIT accurately across shards?  `[Pablo]`

For AVG, each shard returns a partial SUM and non-null COUNT, and the coordinator divides the global sum by the global count—never averaging shard averages. For GROUP BY and multi-shard aggregates, _exec_distributed_aggregation pushes partial aggregation down to each shard and merges groups globally without fetching raw rows. For global ORDER BY + OFFSET/LIMIT or DISTINCT, _scatter_sql strips LIMIT and OFFSET on the shard queries whenever OFFSET or DISTINCT is present, fetching matching candidates per shard before global deduplication, sorting, and final slicing (only plain LIMIT k without OFFSET or DISTINCT is pushed per shard).

#### Q4. Why did the hybrid Q4 plan take 7.40 s without using an IN-list semijoin, and can every query get 1,030.7×?  `[Pablo]`

In coordinator/query_engine.py, our IN-list semijoin pushdown activates when the matching article set is at most 1,000 IDs to avoid oversized SQL predicates. Because Q4 matches all 4,500 science articles (4,500 > 1,000), the hybrid baseline pushes User ⋈ Read locally on each shard (~259K agreed reads) and finishes the article hash join and sort in Python (7,404.08 ms). The co-located 3-way plan pushes the entire join plus ORDER BY r.id LIMIT 20 to both sites so each ships at most 20 rows (7.18 ms = 1,030.7×; re-verified post-PR2 at 7,259.62 vs 7.05 ms = 1,029.4×). No, not every query gets 1,030×—it depends on replication, selectivity, and a small ordered LIMIT.

#### Q5. Was Redis responsible for the Q4 speedup, and how does your O(1) cache invalidation prevent stale reads or cache poisoning?  `[Pablo]`

Redis was strictly OFF for both Q4 plans (10 alternating pairs after warm-up, verifying identical ordered top-20 rows). When enabled, Redis lifts mixed-workload peak throughput by 50% (481.3 → 721.9 QPS) and cuts cached Top-5 latency to 0.19–0.36 ms. Instead of TTL staleness or O(N) SCAN+DEL sweeps, every cache key embeds the current integer version of every referenced table (e.g., ver:user, ver:article); any committed write bumps those table versions in O(1) time. To prevent the classic look-aside race (a slow reader writing stale pre-commit data into Redis after a concurrent write commits), OperationGate holds a reader/writer barrier during writes, and if Redis fails transiently, an in-process UUID epoch token rotates to isolate stale keys.

#### Q6. What SQL features are supported, and what happens when optimization switches are toggled?  `[Pablo]`

We support single- and multi-table SELECT with WHERE, JOIN, GROUP BY, COUNT/SUM/MIN/MAX/weighted AVG, DISTINCT, ORDER BY, LIMIT, and OFFSET, plus distributed INSERT, UPDATE, and DELETE—verified by 36 automated unit tests plus live smoke tests. Single-table COUNT(*) remains accurate even with pushdown disabled; grouped aggregates require pushdown and aggregate joins require co-located placement. Python DISTINCT/ORDER BY uses exact lexical comparison, which can differ from case-insensitive MySQL collations.

### 2. MySQL XA 2PC, Crash Recovery & Locking

#### Q7. What happens if the coordinator crashes during XA 2PC, and isn't the SQLite journal a single point of failure?  `[Pablo]`

Before XA START, the coordinator writes a 'pending' (commit=false) record to its SQLite journal (PRAGMA synchronous=FULL); any crash before all prepares finish rolls back prepared XA branches cleanly on restart. Once all XA PREPARE calls succeed and SQLite durably updates the record to commit=true, startup recovery MUST finish XA COMMIT on every participant—using each node's @@server_uuid, XA RECOVER, and the in-branch ddb_xa_receipt row to verify whether a branch already committed before the crash. If a participant is unreachable or evidence is missing, the coordinator deliberately blocks all service (reads, writes, and /api/health HTTP 503) rather than guessing (classic 2PC blocking property). Yes, single-node SQLite on one coordinator is a coordinator SPOF; in production we would replicate the transaction log and fragment catalog over Raft/etcd.

#### Q8. How does MySQL 8.0 XA PREPARE interact with GTID failover? Could failover orphan or lose a prepared branch?  `[Pablo]`

Excellent question. In MySQL 8.0, a prepared-but-uncommitted XA transaction holds row locks and writes an XA PREPARE event into the binary log, but is not yet committed on the primary or standby. Therefore, before promoting a standby, cluster_manager.py explicitly drains received GTIDs and executes XA RECOVER on the standby—aborting automatic promotion if any unresolved prepared XA branches exist, preventing orphaned prepared branches and cross-site transaction divergence. Additionally, transactions.py pins each XA participant by @@server_uuid so recovery never commits a transaction intended for a primary onto a different promoted server.

#### Q9. Why use a global OperationGate write lock instead of per-shard locking, and why did XA writes rise from ~2 ms to 44–49 ms?  `[Pablo]`

Two factors explain the latency jump from ~2 ms (original non-XA, relaxed flush) to 44–49 ms: (1) we hardened MySQL to strict durability (innodb_flush_log_at_trx_commit=1 and sync_binlog=1), so every XA PREPARE and XA COMMIT fsyncs redo and binlogs across both hosts; (2) XA runs sequentially across participant branches with durable SQLite journal logging (synchronous=FULL). OperationGate allows concurrent reads in parallel while serializing writers, rebuilds, migrations, and failovers—trading write concurrency for simple deadlock-free isolation and race-free migration/cache invalidation. Replacing it with two-phase per-shard intent locks is a clear next step for write-heavy workloads.

#### Q10. Does inserting a new Read update both Be-Read and Popular-Rank automatically?  `[Pablo]`

Every Read INSERT, UPDATE, or DELETE atomically updates the affected Be-Read row(s)—on both DBMS1 and DBMS2 if it is a science article—inside the exact same XA 2PC transaction (44.4 ms median). Full Be-Read recomputation across 1M reads takes 2.34 s inside one XA transaction and yields exact 4,500 / 10,000 key parity. Popular-Rank is deliberately materialized via an explicit rebuild job (daily/weekly/monthly buckets) rather than recomputing global top-5 rankings on every individual read.

### 3. Top-5 Rankings, HDFS Verification & Media Streaming

#### Q11. How are Top-5 popular articles ranked, and how are ties broken?  `[Pablo]`

Read records are grouped by daily, weekly, or monthly timestamp bucket across both shards via two-phase aggregation. Articles are ranked descending by read event count (COUNT(*)), then descending by agree count, and finally ascending by numeric article ID for deterministic tie-breaking. The Popular-Rank lookup routes Daily (117 buckets) strictly to DBMS1 and Weekly (17) / Monthly (5) strictly to DBMS2, then fetches matching Be-Read and Article details from their owning shards.

#### Q12. How did you prove all 30,496 media files actually live in HDFS rather than falling back to local disk?  `[Liam / Pablo]`

First, we set DDB_ALLOW_LOCAL_MEDIA=0 in production so any missing HDFS file returns HTTP 404 rather than silently reading local disk. Second, scripts/media_audit.py reads every path directly via WebHDFS (bypassing our app proxy) and compares its SHA-256 digest against the mounted original: 3,386 existing files matched, 27,110 missing files were backfilled, and the final pass verified 30,496 / 30,496 matches with zero failures. Every HTTP response also exposes X-Storage-Source: hdfs.

#### Q13. Why does HDFS report 31.53 GiB physical usage for a 15.57 GiB corpus—and why did #2 title4844 in the video show weird characters in its text preview?  `[Liam / Pablo]`

The logical sum of all 30,496 files is 15.57 GiB (16,721,884,904 bytes). With replication factor 2 across DN1 (qjh000) and DN2 (qjh002), each DataNode stores all 30,496 blocks (~15.77 GiB including HDFS block/checksum metadata), totaling 31.53 GiB physical with zero missing or under-replicated blocks. (We did not benchmark a MySQL BLOB alternative.) Regarding title4844 in the Weekly video clip: the course's original dataset archive contained a macOS AppleDouble ._ metadata file for that article's text, and our SHA-256 audit faithfully preserved the exact raw bytes of the dataset.

#### Q14. How do you serve HDFS texts, images, and .flv videos smoothly inside modern browsers?  `[Pablo]`

Inside the coordinator, HDFSClient.download_bytes talks to the HDFS NameNode over WebHDFS and follows the server-side HTTP 307 redirect directly to the hosting DataNode (qjh000 or qjh002). The 16.6–32.1 ms cold Top-5 latency (0.19–0.36 ms cached) measures the /api/analytics/popular/top5 response itself (DB join + WebHDFS text previews + media references). Images are fetched separately via FastAPI /api/media/article/{aid}/{filename} with header X-Storage-Source: hdfs (compatible with single-port SSH tunneling). Because browsers dropped Flash/FLV, .flv files are downloaded from HDFS, losslessly remuxed via ffmpeg -c copy -movflags +faststart (no re-encoding), cached by SHA-256 hash in /tmp/ddb_mp4_cache, and streamed separately via Starlette FileResponse with HTTP 206 byte-range support (X-Storage-Source: hdfs->mp4_copy).

### 4. Cross-Host High Availability, GTID Trade-offs & Elastic Scaling

#### Q15. Why does the demo video show 28.1 ms while the closing card says Sim 39 ms and Slide 10 says 2.21 s and 24.83 ms?  `[Pablo]`

Three distinct measurements: (1) 28.1 ms is the live UI-triggered simulated promotion captured during video recording (and 38.7 ms is the median of the Dec 22 simulated benchmark shown on the closing card)—both skip failure detection while MySQL stays up. (2) 2.21 s (2,206.2 ms) is the separate real outage test where we ran docker stop ddb-dbms1 on qjh000: 1.54 s from the first missed probe to promotion start (one 1.5 s sweep interval + second miss + confirmation probe) plus 24.83 ms standby promotion until the first verified read of 5,957 Beijing users succeeded on qjh002. (3) 1.19 s is the subsequent GTID-fenced failback. (Similarly, the live video captures a 2.12 s Be-Read rebuild vs. the 2.34 s Dec 22 benchmark snapshot—normal run-to-run variance on two separate runs.)

#### Q16. Why use asynchronous GTID replication instead of MySQL Semi-Sync or Group Replication (Paxos)? Could an acknowledged write be lost?  `[Pablo]`

Yes—with asynchronous GTID, if a primary crashes abruptly before shipping its latest binlog event to the standby, that acknowledged commit can be lost (RPO > 0), and a network partition requires external fencing to prevent split-brain writes. We chose async GTID deliberately for two reasons: (1) MySQL Group Replication (Paxos) requires at least 3 independent failure domains for quorum, whereas we have 2 physical hosts; (2) Semi-Sync adds a synchronous cross-host RTT to every single commit and XA phase. On failback, we first check GTID_SUBSET(old_primary, standby) to catch any divergent history on the returning primary, and only then replicate from the promoted standby and block on WAIT_FOR_EXECUTED_GTID_SET until all failover writes are caught up.

#### Q17. Does this system survive losing an entire physical host—like unplugging qjh000?  `[Liam / Pablo]`

Stopping a MySQL primary container (dbms1 or dbms2) recovers automatically in ~2.2 s because each primary's hot standby runs on the opposite host. However, losing host qjh000 completely would also take down our single Coordinator container, Redis, and HDFS NameNode, which remain single points of failure. A production upgrade would deploy active-passive or Raft-backed coordinators, Redis Sentinel, and HDFS NameNode HA with JournalNodes across at least three hosts.

#### Q18. What exactly moved when adding DBMS3, and how is that different from cross-DC migration?  `[Pablo]`

We implemented both levels of migration. First, elastic scaling (+DBMS3 in 900.8 ms / -DBMS3 drain in 1,007.9 ms) moves four paired fragments totaling 11,022 rows between DBMS2 and DBMS3 (both on qjh002): article_technology (5,500), beread_technology (5,500), popular_weekly (17), and popular_monthly (5). Keeping article_technology and beread_technology together preserves local Article ⋈ Be-Read joins. Second, true cross-datacenter migration (qjh000 ↔ qjh002) is demonstrated by UPDATE user SET region='Hong Kong' WHERE uid='...', which atomically moves the User row and all derived user_read rows across hosts in 49.0 ms via XA 2PC.

#### Q19. How do you prevent concurrent writes from being lost or deleted during fragment migration—and what survives a coordinator restart?  `[Pablo]`

OperationGate drains in-flight requests and pauses new traffic for the sub-second transfer window, eliminating mid-migration write races completely. Within a single XA transaction, the coordinator copies rows in batches, reads back and verifies batch keys on the target, deletes only verified source keys (never broad range deletes), and commits atomically alongside updating the persistent SQLite fragment catalog volume (ddb_coordinator_state). When we restart the coordinator after +DBMS3, it reloads the SQLite catalog and immediately routes technology queries to DBMS3 with exact 10,000 article counts.

### 5. Bulk Load, Verification & Team Engineering

#### Q20. Why did you choose LOAD DATA LOCAL INFILE over batched INSERT, and how does bulk load durability differ from online XA?  `[Liam]`

Parallel LOAD DATA LOCAL INFILE ingested all 1.02 million rows in 18.22 s (57,277 reads/s)—1.26× faster than batched multi-row INSERT (23.02 s, a 21% shorter load time) by bypassing SQL parsing overhead. Bulk load is designed as an offline maintenance initialization step before serving traffic: if interrupted mid-load, operators truncate and rerun cleanly before running Be-Read and Popular-Rank rebuilds, whereas online DML uses strict XA 2PC.

#### Q21. How did you verify system correctness across both unit tests and the live two-host cluster?  `[Liam]`

We maintain a 36-test offline unit suite (SQLite sites plus MySQL XA, GTID, and WebHDFS protocol doubles, running in 0.35 s) covering SQL routing, pruning-off deduplication, DISTINCT, OFFSET/LIMIT, XA crash recovery, and HA fencing. On the live two-host cluster (qjh000 + qjh002), we re-ran smoke_test.py, check_replicas.py, media_audit.py (30,496/30,496 SHA-256), observe_ha.py (real docker stop), and compare_q4.py (10 alternating pairs, confirming 1,030.7× on Dec 22 and 1,029.4× post-PR2 on Dec 23).

#### Q22. If you had one more month, what would be your top three architectural improvements?  `[Liam / Pablo]`

(1) High-availability control plane: replicate the coordinator state (XA journal + fragment catalog) via Raft/etcd across 3+ nodes and add HDFS NameNode HA so no single host loss interrupts service. (2) Fine-grained per-fragment locking and online change-data-capture migration so writes do not pause during large fragment moves. (3) Automated external STONITH fencing and optional semi-sync replication for zero-RPO critical tables.

[Report & Manual](report/report_and_manual.pdf)  /  [Two-Host Results](report/verified_revision_results.json)  /  [Checks](DEMO_CHECKS.md)  /  [Recording](demo_walkthrough_en.mp4)
