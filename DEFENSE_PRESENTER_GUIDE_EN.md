# A distributed database for article readership

Ziwei Yuan (Liam) 2026310771  /  Pablo Biedma 2026380020

Five-minute rehearsal. Speak for 75 seconds each before starting the video on slide 12. Liam narrates until 01:13 and Pablo finishes at 02:27. Each speaker has about 2:29 in total.

The English recording is silent. Click it in PowerPoint Slide Show. If playback fails, open [the standalone MP4](demo_walkthrough_en.mp4). Keep the slideshow on the last slide during questions.

## Liam   /   Main talk

00:00–01:15     /     Slides 1–6

Begin on the cover. At the end of slide 6, hand over to Pablo and advance to slide 7.

### 00:00–00:10   1. A distributed database for article readership

Hi, I’m Liam, and this is Pablo. We built a distributed database to track what people read across two regions.

### 00:10–00:22   2. Where should a read go?

Imagine a Beijing reader opening a technology article. We keep the read with the user, even though the article lives on the other server.

### 00:22–00:36   3. Two hosts share the workload

One coordinator routes each query. Each server runs a primary database and a standby for the opposite server. Both servers also store media in HDFS.

### 00:36–00:50   4. Where the five tables live

Science articles are different. We keep a copy on both sites, so each site can join its own readers to science articles locally.

### 00:50–01:02   5. How we check the bulk load

Our loader partitions a million reads. Joining them back to users returns exactly a million rows. Each read appears once.

### 01:02–01:15   6. What the monitor tells us

The monitor shows where each fragment lives. Those extra science copies help queries, but we have to keep them consistent. Pablo will show how.

## Liam   /   Demo narration

00:00–01:13     /     Slide 12

Start the video clock at playback. If the player fails, open demo_walkthrough_en.mp4.

**00:00**  You’re looking at the two lab servers. We’ll start with the cluster monitor.

**00:07**  The first two rows are the primaries. The next two are their standbys. Below them, you can see where each fragment lives.

**00:21**  Here we switch several optimizations off and on. This illustrates the plan change. The ten paired trials we discussed were a separate experiment.

**00:32**  A Beijing filter lets us skip the second site. Now watch the science join. Both sites work locally, and repeating the query hits Redis.

**00:47**  When we include technology, some rows must cross sites. The next query combines the regional counts into one result.

**00:55**  We rebuild article statistics from a million reads. Here are the daily top five, with text and images.

**01:05**  This video comes from HDFS. Watch the target change when we switch to weekly and monthly rankings.

Hand over to Pablo at 01:13 as the rankings change.

## Pablo   /   Main talk

01:15–02:30     /     Slides 7–11

Take over on slide 7. After slide 11, advance once and click the full-screen video. Liam starts the narration.

### 01:15–01:31   7. Local joins cut Q4 latency to 7.18 ms

For the same twenty results, the hybrid plan took seven point four seconds. Local joins took about seven milliseconds. Each site could sort locally and send only its best twenty candidates.

### 01:31–01:47   8. One read can change both sites

Suppose that reader opens a science article. Both sites hold its statistics. With two-phase commit, the coordinator asks each site to prepare and records one durable decision before either site commits.

### 01:47–02:00   9. The HDFS audit matched all 30,496 files

MySQL keeps the file references. HDFS serves the media. We compared every file with its original by checksum, with local fallback disabled. All matched.

### 02:00–02:16   10. Reads resumed in 2.21 seconds

We stopped the primary container. Reads recovered after two point two one seconds. Promotion took only twenty-five milliseconds of that time. Asynchronous replication still puts recent writes at risk.

### 02:16–02:30   11. Adding DBMS3 moved 11,022 rows

We moved four fragments while requests waited. After a restart, the coordinator still found all ten thousand articles. Let’s see the system in action.

## Pablo   /   Demo narration

01:13–02:27     /     Slide 12

Start the video clock at playback. Listen for Liam to mention weekly and monthly rankings. Take over at 01:13.

**01:13**  Weekly and monthly rankings live on the second site. We can also find articles with video across the two sites.

**01:23**  We insert a science article, update it, then remove it. Check the two affected sites. Changing a user’s region also moves their reads.

**01:41**  This button simulates promotion while MySQL stays up. It skips detection. The monitor now routes Beijing traffic to the standby.

**01:51**  We write a test user there, let the original primary catch up, then read that user again. This confirms that particular write survived.

**02:05**  Now the third database takes the technology rows and the longer rankings. Watch the article count stay at ten thousand.

**02:16**  Draining returns the rows. We get faster local joins, at the cost of coordinating writes. Thank you. What would you like to see again?

Stay on the final screen for questions. The 2.21 s result came from a separate container stop.

## Placement and query plans

Questions for rehearsal    /    1–5

Use the December 22 lab results for measured timings. The submission includes additional local SQL tests.

### 1. Why keep two science copies?

The course requires both sites to store science. This lets each site join its readers locally. Updating the copies requires coordination.

### 2. Why does COUNT(*) return 10,000 instead of 14,500?

The planner selects owners that cover each fragment once. In the initial layout DBMS2 covers both categories. After expansion, use one science owner plus DBMS3.

### 3. How does a global average work?

Each shard returns a sum and the count of non-null values. Divide the combined sum by the combined count. Equal weighting of shard averages would bias the result.

### 4. What did Q4 ask for?

Join users, reads and articles. Keep science reads with agreeOrNot equal to 1, order by unique read ID, and take the first 20. The 449,809 science reads in the separate count include both agreement flags.

### 5. Can every query get a 1,030.7× speedup?

No. Q4 exploits a replicated category and a small ordered limit. The hybrid implementation transfers many candidates for a Python join. Other filters and result sizes change this cost.

## SQL and transaction recovery

Questions for rehearsal    /    6–10

Use the December 22 lab results for measured timings. The submission includes additional local SQL tests.

### 6. Was Redis responsible for the Q4 difference?

Redis was off for both plans. Both used pruning and pushdown. The script alternates order after a warm-up and checks the strategy and all 20 ordered rows on every request.

### 7. How do the SQL switches affect correctness?

With pushdown off, the coordinator can count filtered, deduplicated rows for plain COUNT(*). Grouped queries need pushdown. Use co-located plans for aggregate joins.

### 8. Which SQL cases did you add?

The nine new local tests cover counts and filters, duplicate projection, ordering, offsets and agreement between Q4 plans. DISTINCT uses exact row equality. Text comparisons in Python can differ from MySQL collations.

### 9. What happens when the coordinator crashes during XA?

Before a durable commit decision it can roll back prepared branches. After a commit decision it must finish the commit. Missing evidence can block service for recovery. Preserve the same SQLite volume.

### 10. How do you keep the cache current?

Cache keys include versions of the tables involved. Writes advance versions so lookups skip old results. The cost depends on how many tables change, not how many results are cached.

## Analytics, HDFS and timing

Questions for rehearsal    /    11–15

Use the December 22 lab results for measured timings. The submission includes additional local SQL tests.

### 11. Does a read refresh every ranking?

A read mutation updates affected Be-Read statistics in the write transaction. Popular-Rank is a separate rebuild. Recompute it before demonstrating new rankings.

### 12. How does the system choose five articles?

It groups reads by daily, weekly or monthly bucket and sums the shard counts. It orders by reads, then agreements, then numeric article ID. It joins those IDs with details and media references.

### 13. How did you verify HDFS?

The audit read each expected path directly from WebHDFS and compared its SHA-256 with the mounted original. It matched 3,386 existing files and added 27,110 missing ones. The cluster reported no missing or under-replicated blocks.

### 14. Why does HDFS use 31.53 GiB?

The logical sum is 15.57 GiB. HDFS reports physical usage across two DataNodes at replication factor two. Filesystem accounting and the manifest measure different things. We did not benchmark a MySQL BLOB alternative.

### 15. Why does the video show 28.1 ms?

That click measures simulated promotion only. The separate container stop took 24.83 ms for promotion and 2,206.24 ms from the first failed request to a verified read. The 1.19 s failback was later.

## Reliability and scale

Questions for rehearsal    /    16–20

Use the December 22 lab results for measured timings. The submission includes additional local SQL tests.

### 16. Could an acknowledged write disappear?

Yes. The primary can fail before an asynchronous standby receives a commit. The probe demonstrates survival of one write. Network partitions also need external fencing to prevent two writers.

### 17. Does this survive either host failing?

The experiment stopped a MySQL container. A lost coordinator or NameNode can still interrupt service. A production deployment would need redundant coordinators and metadata services.

### 18. What moved to DBMS3?

5,500 technology articles, 5,500 Be-Read rows and 22 ranking rows. DBMS3 is on the second server. The region update demonstrates a separate transfer between hosts.

### 19. What happens to writes during migration?

The coordinator waits for active work and pauses new requests. It verifies copied batches before deleting keys. A persistent catalog restores placement after restart. Single-coordinator access is essential.

### 20. Which results can you reproduce locally?

The 36 tests use SQLite sites and protocol doubles. The dated lab snapshot contains 27 tests and the deployed timings. After a code change, rerun smoke, replica and paired checks before quoting fresh timings.

[Report](report/report_and_manual.pdf)  /  [Two-host results](report/verified_revision_results.json)  /  [Checks](DEMO_CHECKS.md)  /  [Recording](demo_walkthrough_en.mp4)
