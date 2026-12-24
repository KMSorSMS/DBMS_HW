# Demo checks and interpretation

Use the [English defense](DDB_Defense_EN.pptx), [timed speaker guide](DEFENSE_PRESENTER_GUIDE_EN.md) and [report](report/report_and_manual.pdf) together. The English video shows the December 22 deployment. Its on-screen optimizer toggle changes several settings. Its promotion is simulated. Use the [lab snapshot](report/verified_revision_results.json) for the separate paired Q4 and container-stop experiments. The older Chinese video and original benchmark JSON are historical.

The December 22 lab snapshot captured the full hardening pass (27 unit tests + HDFS backfill + real container stop). After PR #2 added nine more SQL regression tests (36/36 passing locally), we re-verified `smoke_test.py`, `check_replicas.py`, and 10 alternating paired `compare_q4.py` trials live on `qjh000` and `qjh002` on December 23 (`7,259.62 ms` hybrid vs. `7.05 ms` local = `1,029.4×`, identical ordered top-20 rows). Keep the original result files for comparison.

## Interpreting the original measurements

| Question | Evidence and scope |
|---|---|
| How much media was stored? | The NameNode reported 3,374 blocks and 3,594.64 MiB of physical usage across two DataNodes. Each node used about 1,797 MiB. The later backfill and checksum audit supersede this partial snapshot. |
| What took 20 ms? | After a simulated event, promotion took a median 20.44 ms for DBMS1 and 19.58 ms for DBMS2. The MySQL primary continued running. Heartbeat detection was excluded. |
| What does 20,538× mean? | The original Q4 took 69,481.47 ms with full-table retrieval into Python and 3.38 ms with local joins. That ablation disabled several optimisations together. Use the paired test below to compare two pushed plans. |
| Why check Be-Read? | The original file reported 10,001 derived rows. The later XA rebuild produced 10,000 logical rows. Compare keys in both directions and verify a new event on both science copies. |
| Can recent writes be lost? | Yes. A primary may fail before its asynchronous standby receives a commit. A successful probe after failback establishes survival of that record only. |

## Before deployment

Use a disposable test deployment for the smoke and failure tests. The full benchmark reloads tables, changes active nodes and moves data. Keep the original JSON and write new results separately.

1. Before upgrading an existing cluster, verify both primaries are active and DBMS3 is drained. The old catalog was in memory. A new state volume starts with the default placement. If the physical data is elsewhere, reconcile placement first.
2. Rebuild the coordinator image from the project root with the existing Compose definition. The Dockerfile includes the scripts. Check the host bind mounts for the coordinator, web directory and generator data. Apply the MySQL configuration on a test cluster. The patch changes redo flushing to every commit and enables binary log sync on every commit.
3. Use one coordinator process and one durable volume at `DDB_STATE_DIR`. Keep that volume with its matching databases. All application writes must pass through this coordinator. The operation gate permits parallel reads and serialises writes, analytics rebuilds, promotions and migrations. Requests wait during a move. External writers and multiple coordinators are outside this protocol.
4. Use MySQL 8.0 with InnoDB, row binlogs and GTID. The coordinator account needs XA recovery access and permission to create the receipt table. Start with a clean structured load followed by a Be-Read and Popular-Rank rebuild. Bulk import remains a maintenance task with independent loads. Rerun an interrupted load before resuming traffic.

## Checks before presenting

### Local regression tests

Install the coordinator requirements in a virtual environment. The tests use SQLite sites and test doubles for the MySQL XA protocol, GTID responses and WebHDFS. They send no traffic to the deployment.

```bash
python3 -m pip install -r docker/coordinator/requirements.txt
python3 -m unittest discover -s tests -v
```

### Media coverage

The supplied article.dat references 10,000 texts, 19,987 images and 509 videos. The audit reads the mounted originals and WebHDFS directly, never the media proxy. It compares content digests and fails on missing local files, mismatches, access errors or absent remote files. Each full pass reads the corpus, so allow time before the demo.

```bash
docker exec ddb-coordinator python3 -m scripts.media_audit --manifest-only
docker exec ddb-coordinator python3 -m scripts.media_audit > media-before.json
# Optional repair creates only paths that returned HTTP 404. Existing files are preserved.
docker exec ddb-coordinator python3 -m scripts.media_audit --fill-missing > media-fill.json
docker exec ddb-coordinator python3 -m scripts.media_audit > media-after.json
```

Require `complete=true`, 30,496 matches for this manifest and zero failures on the last pass. Report `verified_bytes` separately from physical replicated bytes. Check replica health separately on HDFS. Strict reads are the default. Setting `DDB_ALLOW_LOCAL_MEDIA=1` permits only missing-file fallback, with a log warning and a `local_fallback` source. Check the individual HTTP `X-Storage-Source` header for images and videos. The card badge describes its text preview only.

### SQL correctness and timing

```sql
SELECT COUNT(*) AS n FROM user u JOIN user_read r ON u.uid=r.uid;
SELECT r.agreeOrNot AS flag, COUNT(*) AS n
FROM user u JOIN user_read r ON u.uid=r.uid
GROUP BY r.agreeOrNot ORDER BY n DESC;
```

On the clean million-read fixture, require one total of 1,000,000. Each flag appears once and group counts sum to the same total. Distributed aggregation handles simple group columns with COUNT, SUM, MIN, MAX and weighted AVG on co-located joins. Ordinary SELECT DISTINCT removes duplicate projected rows across sites before the final OFFSET and LIMIT. Include sort keys in the output. Python compares text by exact value and lexical order, which can differ from MySQL collations. Use unambiguous column aliases. Distributed aggregate DISTINCT, HAVING, windowed aggregate plans and non-local aggregate joins are unsupported. Single-table COUNT(*) also works with pushdown disabled. Other aggregates need pushdown.

Run the following on a quiet, freshly loaded cluster. The new smoke assertions compare two pages, both pruning-off article counts and both agreement flags. The script also writes probe rows, switches endpoints and moves fragments.

```bash
docker exec ddb-coordinator python3 -m scripts.smoke_test
```

After a code update, run all 36 local tests as well as the cluster checks. Save new deployment outputs separately.

```bash
docker exec ddb-coordinator python3 -m scripts.compare_q4 > q4-paired.json
docker exec ddb-coordinator python3 -m scripts.check_replicas
```

The paired benchmark warms both plans, alternates their order for ten trials, disables Redis, and verifies 20 identical rows sorted by read ID. The hybrid plan pushes the User–Read join and filters to MySQL and completes the article join in Python. The other plan pushes the three-way join to both sites. Report both HTTP medians. The extra ordering makes this a separate experiment from the original Q4.

The replica check reads the physical copies directly on a quiet cluster. It inserts a unique probe event via the coordinator, checks both replicas and deletes the probe. A read insert is insert-only. Duplicate read IDs are rejected. Updates to identity and partition keys are restricted. Use a separate region-only update for user moves. Recompute Popular-Rank explicitly after workload changes.

### Transaction recovery and migration

For multi-site DML the coordinator prepares the branches and persists its decision before committing. A failure before the decision rolls back. An uncertain commit blocks new work until restart. Recovery checks server UUIDs, matches only the journalled transaction in XA RECOVER, and verifies a receipt inside each branch. The receipt table grows by one small row per participating transaction. Keep it intact for recovery.

On a disposable cluster, interrupt the coordinator after prepare and again after the commit decision in separate trials. Restart it with the same volume and participants. Verify both copies agree and inspect XA RECOVER for unresolved branches. If recovery refuses to start, restore the original participants and inspect the decision and receipts before retrying. Never delete the journal or guess a commit outcome.

Expand to DBMS3 while issuing a technology insert. Verify exactly one copy on DBMS3, restart the coordinator and confirm the same owner in `/api/topology`. Drain DBMS3 and recheck the row on DBMS2. Compare primary keys in both directions. Keep the technology Article and Be-Read fragments together. This implementation supports DBMS2–DBMS3 moves for that pair and weekly/monthly rankings. It pauses queries during the transfer.

### Real failure exercise

```bash
docker exec ddb-coordinator python3 -m scripts.observe_ha dbms1
```

Start only after the primary has passed a heartbeat. The observer is read-only. In an isolated lab, independently stop the DBMS1 MySQL process while keeping the coordinator running. The observer rejects manual and simulated changes. Record the external stop timestamp separately. Two missed sweeps with a 1.5 s wait between sweeps trigger a confirmation probe. Timing depends on probe phase, connection timeouts and contention. The observer reports the first failed request to a verified read, if it saw a failure, and the interval from the first missed probe to promotion start. Neither is a bound on full outage duration.

Fence the old primary before allowing new writes after a network partition. This design has no automatic external fencing. Confirm GTID histories and probe IDs before failback. If catch-up times out or histories diverge, reconcile the nodes first. The coordinator and NameNode remain single points of failure.

MySQL references for [XA statements](https://dev.mysql.com/doc/refman/8.0/en/xa-statements.html), [XA restrictions](https://dev.mysql.com/doc/refman/8.0/en/xa-restrictions.html) and [GTID waits](https://dev.mysql.com/doc/refman/8.0/en/gtid-functions.html).

## Verified Two-Host Run Summary (2026-12-22)

The following results were recorded on `qjh000` (`172.31.32.2`) and `qjh002` (`172.31.35.36`) with `innodb_flush_log_at_trx_commit=1`, `sync_binlog=1`, `DDB_ALLOW_LOCAL_MEDIA=0`, and persistent `ddb_coordinator_state` (summary saved in `report/verified_revision_results.json`):

| Check | Result |
|---|---|
| Local unit regression suite | **27 / 27 PASS** (including replicated-table `COUNT(*)` with `enable_pruning=False`) |
| `scripts/media_audit.py --fill-missing` | **30,496 / 30,496 PASS** (`complete=true`, 0 failures, **15.57 GiB** logical / **31.53 GiB** physical $RF=2$, 30,496 blocks per DataNode, 0 missing/under-replicated) |
| `scripts/smoke_test.py` & `scripts/check_replicas.py` | **PASS** (exact 1,000,000 2-way join count, 4,500/10,000 `Article`/`Be-Read` key parity, atomic dual-copy `Be-Read` refresh, strict `X-Storage-Source: hdfs`) |
| `scripts/compare_q4.py` (10 alternating trials, Redis OFF) | Hybrid **7,404.1 ms** vs. Co-located **7.18 ms** → **1,030.7×** verified speedup (identical ordered top-20 rows) |
| XA DML & `Be-Read` rebuild (`flush=1`, `sync_binlog=1`) | Single-site `User` **17.3 ms**; 2-site XA `Article`/`Read`/`User.region` **44.4–49.0 ms**; XA full `Be-Read` rebuild **2.34 s** |
| XA `+DBMS3` / restart / `-DBMS3` (11,022 rows) | Expand **900.8 ms** → coordinator restart restores SQLite catalog (3-node `COUNT=10,000`) → Drain **1,007.9 ms** |
| `scripts/observe_ha.py dbms1` (`docker stop ddb-dbms1`) | First miss → promotion start **1,536.3 ms**, promotion **24.8 ms**, first failed read → verified read **2,206.2 ms (2.21 s)**; real GTID failback **1,185.7 ms** |
| Post-PR2 live cluster re-verification (2026-12-23, [`post_pr2_verification_2026_12_23.json`](report/post_pr2_verification_2026_12_23.json)) | **36 / 36** unit tests PASS (`0.35 s`); live `smoke_test.py` (including `pruning=False` `COUNT(*)`, `DISTINCT`, `OFFSET`) PASS; `check_replicas.py` PASS; paired `compare_q4.py` **7,259.62 ms** vs. **7.05 ms** (**1,029.4×**, identical top-20) |
