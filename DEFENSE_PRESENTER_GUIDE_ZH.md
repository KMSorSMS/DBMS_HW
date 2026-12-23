# 分布式文章阅读数据库答辩指南

Ziwei Yuan (Liam) 2026310771  /  Pablo Biedma 2026380020

按五分钟排练。两人各讲 75 秒，再点击第 12 页嵌入的英文视频。Liam 解说到 01:13，Pablo 接着讲到 02:27。以下英文讲稿与演示文稿备注一致。

视频无声，请使用 PowerPoint 放映模式点击播放。如失败，请打开[单独的 MP4](demo_walkthrough_en.mp4)。

## Liam   /   主讲稿

00:00–01:15     /     Slides 1–6

从封面开始，在第 6 页结束时切到第 7 页并交给 Pablo。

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

## Liam   /   视频解说

00:00–01:13     /     Slide 12

以下时间从无声视频开始播放算起。若播放失败，打开 demo_walkthrough_en.mp4。

**00:00**  You’re looking at the two lab servers. We’ll start with the cluster monitor.

**00:07**  The first two rows are the primaries. The next two are their standbys. Below them, you can see where each fragment lives.

**00:21**  Here we switch several optimizations off and on. This illustrates the plan change. The ten paired trials we discussed were a separate experiment.

**00:32**  A Beijing filter lets us skip the second site. Now watch the science join. Both sites work locally, and repeating the query hits Redis.

**00:47**  When we include technology, some rows must cross sites. The next query combines the regional counts into one result.

**00:55**  We rebuild article statistics from a million reads. Here are the daily top five, with text and images.

**01:05**  This video comes from HDFS. Watch the target change when we switch to weekly and monthly rankings.

01:13 榜单切换时交给 Pablo。

## Pablo   /   主讲稿

01:15–02:30     /     Slides 7–11

从第 7 页接手。第 11 页讲完后切到第 12 页，点击全屏视频，交由 Liam 解说。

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

## Pablo   /   视频解说

01:13–02:27     /     Slide 12

以下时间从无声视频开始播放算起。若播放失败，打开 demo_walkthrough_en.mp4。

**01:13**  Weekly and monthly rankings live on the second site. We can also find articles with video across the two sites.

**01:23**  We insert a science article, update it, then remove it. Check the two affected sites. Changing a user’s region also moves their reads.

**01:41**  This button simulates promotion while MySQL stays up. It skips detection. The monitor now routes Beijing traffic to the standby.

**01:51**  We write a test user there, let the original primary catch up, then read that user again. This confirms that particular write survived.

**02:05**  Now the third database takes the technology rows and the longer rankings. Watch the article count stay at ten thousand.

**02:16**  Draining returns the rows. We get faster local joins, at the cost of coordinating writes. Thank you. What would you like to see again?

留在最后一页回答问题。2.21 秒来自另一次停止主库容器的实验。

## 分片与查询计划

答辩问答    /    1–5

部署计时取自 12 月 22 日的双机实验。提交版新增了本地 SQL 回归测试。

### 1. 为什么要在两站点保存科学文章？

题目要求两个站点都有科学文章副本。用户、阅读和科学文章能在本地连接，代价是需要协调两边的写入。

### 2. 为什么 14,500 行只算 10,000 篇？

初始状态下 DBMS2 覆盖全部文章。扩容后，选择一个科学分片副本和 DBMS3 的科技分片，避免重复计数。

### 3. 如何计算跨站点平均值？

各站点分别返回总和与非空值个数，协调器将总和相加后除以总个数。不能简单平均两个站点的平均值。

### 4. Q4 查询什么？

连接用户、阅读和文章表，筛选科学类且赞同标记为 1 的记录，按阅读 ID 取前 20 行。449,809 是未筛选赞同标记时的科学类阅读数。

### 5. 所有查询都能加速 1,030.7 倍吗？

该结果只对应本次 Q4。混合方案要传回大量候选行进行连接和排序，而本地方案每站点最多发送 20 行。

## SQL 与事务恢复

答辩问答    /    6–10

部署计时取自 12 月 22 日的双机实验。提交版新增了本地 SQL 回归测试。

### 6. 缓存是否影响了对比？

两种方案都关闭 Redis，开启裁剪和下推。预热后交替执行十组，逐次检查执行计划和 20 行有序结果。

### 7. SQL 支持哪些范围？

关闭下推时可计算过滤及去重后的单表 COUNT(*)。分组需要下推，聚合连接需要数据共置。

### 8. 提交版增加了哪些测试？

新增九项本地回归测试，包括空集计数、分页、去重、排序和两种 Q4 计划的一致性。文本比较与 MySQL 排序规则可能不同。

### 9. 协调器在事务中途宕机怎么办？

持久化决定之前可回滚已准备的分支。记录提交决定后必须继续完成提交。若缺少凭证，系统会阻塞以等待恢复。需要保留原 SQLite 卷。

### 10. 如何使旧缓存失效？

缓存键包含相关表的版本。写入后版本号增加，后续请求就不会命中旧键。开销取决于涉及的表数。

## 统计、媒体和计时

答辩问答    /    11–15

部署计时取自 12 月 22 日的双机实验。提交版新增了本地 SQL 回归测试。

### 11. 新增阅读会更新所有榜单吗？

写入时同步更新受影响的 Be-Read 统计。Popular-Rank 需要单独重建。要展示新榜单，先重新计算。

### 12. 如何选出前五篇文章？

按日、周或月聚合各分片的阅读数，再按阅读数、赞同数降序排列，最后按文章编号升序打破平局。

### 13. 如何验证 HDFS 内容？

通过 WebHDFS 对比原文件与远程文件的 SHA-256。已有 3,386 个文件，补齐 27,110 个，全部匹配。没有丢失或副本不足的块。

### 14. 为什么实际占用 31.53 GiB？

清单中的逻辑内容为 15.57 GiB。实际占用来自两个节点的 HDFS 统计，副本因子为 2。没有直接与 MySQL BLOB 方案对比吞吐量。

### 15. 为什么视频中显示 28.1 毫秒？

视频为模拟升主。另一次停止主库容器的实验中，升主耗时 24.83 毫秒，从首次失败到验证读成功共 2.21 秒。随后回切耗时 1.19 秒。

## 可靠性与扩容

答辩问答    /    16–20

部署计时取自 12 月 22 日的双机实验。提交版新增了本地 SQL 回归测试。

### 16. 已提交的记录会丢失吗？

可能。异步复制未送达的事务有丢失风险。验证一条探针写入只能证明该记录保留。网络分区需要外部隔离机制。

### 17. 可以容忍整台主机宕机吗？

本次只停止 MySQL 容器。协调器和 NameNode 仍是单点，整机故障可能中断服务。

### 18. DBMS3 接收了什么？

5,500 篇科技文章、5,500 条统计记录和 22 条周榜或月榜记录。DBMS3 位于第二台主机。用户地区变更另外演示了跨主机迁移。

### 19. 迁移期间如何处理并发写入？

等待在途操作结束，暂停新请求。分批核对复制结果后删除源记录。重启后从 SQLite 恢复目录。所有写请求必须经过同一个协调器。

### 20. 哪些结果可以本地复现？

36 项本地测试使用 SQLite 和协议模拟。12 月 22 日的记录包含当时的 27 项测试及双机结果。合并后应在测试集群复测。

[Report](report/report_and_manual.pdf)  /  [Two-host results](report/verified_revision_results.json)  /  [Checks](DEMO_CHECKS.md)  /  [Recording](demo_walkthrough_en.mp4)
