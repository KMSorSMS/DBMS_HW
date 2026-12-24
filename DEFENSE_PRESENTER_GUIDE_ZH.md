# 面向跨地域文章阅读的分布式数据库系统 — 9 分钟联合答辩指南

Ziwei Yuan (Liam) 2026310771  /  Pablo Biedma 2026380020  /  2026 年 12 月 29 日

9 分钟双人联合答辩方案（实测约 8 分 45 秒，预留 15 秒缓冲，严格不超过 9 分钟）。Liam 主讲第 1–6 页（3 分 00 秒），Pablo 主讲第 7–11 页（3 分 05 秒），随后在第 12 页播放 2 分 27 秒无声英文演示视频：Liam 解说 00:00–01:13（73 秒），Pablo 接手解说 01:13–02:27（74 秒）。两人发言时长近乎 50/50 均分（Liam 4 分 13 秒，Pablo 4 分 19 秒）。以下英文讲稿与两版 PPT 演讲者备注完全一致。

第 6–11 页已直接内嵌自动循环播放的实机演示 GIF 动画，配合极简机制图与核心指标讲解；第 12 页保留完整 02:27 无声英文演示视频（放映模式下点击离线播放，备用文件：[demo_walkthrough_en.mp4](demo_walkthrough_en.mp4)）。

| 阶段 | 主讲人 | 时间窗口 | 时长 |
|---|---|---|---|
| 第 1–6 页（场景、双机架构、五表分片、批量导入、实时监控动图） | Ziwei Yuan (Liam) | 00:00–03:00 | 3 分 00 秒 |
| 第 7–11 页（查询优化/Q4、XA 2PC、HDFS/Top-5、高可用、扩缩容——均含实机动图） | Pablo Biedma | 03:00–06:05 | 3 分 05 秒 |
| 第 12 页完整视频上半场（监控、SQL 裁剪与连接、Be-Read、日榜与视频） | Ziwei Yuan (Liam) | 视频 00:00–01:13 | 1 分 13 秒 |
| 第 12 页完整视频下半场（周/月榜、XA 写与迁区、主备切换、DBMS3 扩缩容） | Pablo Biedma | 视频 01:13–02:27 | 1 分 14 秒 |
| **合计（含约 15 秒切页与启动视频缓冲）** | **50/50 均分** | **约 08:45** | **严格 ≤ 9:00** |

## Liam   /   上半场主讲稿（Slides 1–6 · 00:00–03:00）

从第 1 页开始；第 6 页讲完自然交棒给 Pablo 并翻到第 7 页。

### 00:00–00:20   1. A Distributed Database for Article Readership
> *开场自我介绍与分工预告（约 18 秒，放慢语速、清晰自然）。*

Hello everyone. I'm Liam, and this is Pablo. We built a two-host distributed database for cross-region article readership. I will cover our architecture, sharding, bulk load, and monitor, and Pablo will cover query optimization, XA transactions, media, failover, and scaling.

### 00:20–00:50   2. Where Should a Single Read Event Go?
> *手势依次指向右侧三个蓝色/青色/琥珀色卡片，强调「人+读同地、大媒体不进 MySQL」。*

Let's start with a simple example. A Beijing reader opens a technology article with text, images, and video. Our coordinator routes this request along three paths. First, the user and read record stay together on DBMS1 for fast local joins. Second, technology articles stay on DBMS2 as one copy. Third, heavy media stays outside MySQL and streams from HDFS.

### 00:50–01:24   3. Two Physical Hosts Share Every Role
> *从左上协调器 → 中间双向交叉热备箭头 → 底部双机 HDFS 数据节点，依次带过。*

Here is our live deployment across two Linux servers, qjh000 and qjh002. On host one, our coordinator parses SQL with sqlglot, stores the 11-fragment catalog in SQLite, and caches repeated reads in Redis 7. Each host runs one MySQL 8 primary and a cross-host GTID hot standby for the other primary, plus DBMS3 on host two for scaling. Below, two HDFS DataNodes replicate every media block across both hosts.

### 01:24–02:00   4. Where the Five Tables Live Across Both Sites
> *按上（User+Read 派生同地）→ 中（绿色双副本桥梁 Science）→ 下（日/周月榜）三层讲解。*

This diagram shows all five course placement rules. At the top, User is split by region, and Read follows User so every reader's records stay on the same node. In the middle, science articles and Be-Read statistics are replicated on both DBMS1 and DBMS2, while technology stays on DBMS2. At the bottom, Popular-Rank puts daily rankings on DBMS1 and weekly or monthly on DBMS2. Replicating science lets both sites join locally.

### 02:00–02:28   5. Loading and Verifying 1.02 Million Rows
> *强调顶部三个数字卡片（18.22 s、1,000,000、10,000），点出 14,500 物理行去重为 10,000 逻辑行。*

For bulk loading, parallel LOAD DATA ingests 1.02 million structured rows in 18.22 seconds. Beijing receives 5,957 users and 565,705 reads, and Hong Kong holds the rest. We verify integrity immediately: joining User and Read returns exactly one million rows, and counting Article returns ten thousand logical rows—not 14,500 physical rows—even with pruning off.

### 02:28–03:00   6. Real-Time Telemetry Across All Five Nodes
> *最后一句同时引出第 7 页（查询加速）与第 8–11 页（XA 原子性、HDFS 媒体、容错与扩容），微笑交棒给 Pablo！*

Our live Web Console tracks the whole cluster on one screen. The top table shows all five MySQL nodes, matching standby row counts, zero-second GTID lag, and an idle DBMS3 ready to join. Below it sit our 11-fragment catalog and both HDFS DataNodes at 30,496 blocks. Next, Pablo will show how we speed up queries, keep replicas atomic, serve media, and handle failures and scaling.

## Liam   /   演示视频上半场解说（Slide 12 · 视频 00:00–01:13）

点击第 12 页视频开始计时，按画面触发点从容解说，01:11 前讲完并交棒给 Pablo。

**00:00** *[开场卡片淡出进入监控页]*  You're looking at our two live lab servers. Let's start with the monitor.

**00:07** *[绿色框高亮 5 节点表与下方分片目录]*  Here are both primaries and their cross-host GTID standbys at zero-second lag. Below are the 11 fragment owners and both 30,496-block HDFS nodes.

**00:21** *[SQL 页顶部优化复选框先关后开]*  In the SQL Workbench, toggling optimizations off and on shows the plan shift—separate from our paired Q4 benchmark.

**00:32** *[蓝色北京裁剪框 → 科学三表本地连接 → Redis 命中]*  A Beijing filter skips DBMS2. For science, both sites join locally, and repeating the query hits Redis.

**00:47** *[橙色 HYBRID 框（全类别混合连接）]*  Adding technology triggers our hybrid cross-shard join.

**00:53** *[GROUP BY region 两阶段聚合结果出现]*  Next, two-phase pushdown merges the regional counts.

**00:57** *[Tab 4 绿色框显示 Be-Read 重建完成（2.12 秒）]*  Be-Read rebuilds from one million reads in 2.1 seconds.

**01:01** *[Tab 3 日榜前五图文加载完成]*  Daily Top-5 loads on DBMS1 with strict HDFS media.

**01:05** *[Tab 3 内嵌 HDFS 视频开始播放（在 01:11 前讲完交棒）]*  This video streams live from HDFS. Next, Pablo takes over.

## Pablo   /   下半场主讲稿（Slides 7–11 · 03:00–06:05）

从第 7 页接手；第 11 页讲完切到第 12 页点击视频，交由 Liam 开启演示解说。

### 03:00–03:40   7. Local Joins Cut Q4 from 7.40 s to 7.18 ms
> *强调公平对照（关闭 Redis、交替 10 轮、严格 Top-20 一致）与 4,500 > 1,000 阈值解释，再点出 Redis 721.9 QPS。*

Thanks Liam. Our sqlglot optimizer applies shard pruning, replica deduplication, weighted two-phase aggregation, and local join pushdown. On Q4, ten alternating pairs with Redis off verified identical top-20 rows. Because 4,500 science articles exceed our 1,000-ID semijoin cap, the hybrid plan pushes User-Read locally and hash-joins in Python in 7.4 seconds. Pushing the full three-way join sends at most 20 rows per site—7.2 milliseconds, over a thousand times faster. Our O(1) table-version Redis cache lifts peak throughput to 721.9 QPS.

### 03:40–04:18   8. Keeping Both Sites Atomic with MySQL XA 2PC
> *沿左侧 XA 2PC 协议流程（Gate → Phase 1 Prepare → SQLite 决策点 → Phase 2 Commit）配合右侧四项双 1 延迟指标讲解。*

Fast local joins require synchronized science copies. For any two-site write—like a science article or a read updating dual Be-Read rows—the coordinator acquires OperationGate, writes an in-branch receipt, and runs MySQL XA PREPARE under flush-on-commit durability. One durable SQLite decision gates XA COMMIT, and recovery checks server UUIDs and receipts. Single-site inserts take 17 milliseconds, dual-site reads with Be-Read updates take 44 milliseconds, and a full XA Be-Read rebuild finishes in 2.34 seconds.

### 04:18–04:53   9. 30,496 Verified HDFS Files & Top-5 Media Streaming
> *左侧讲 30,496/30,496 校验与 RF=2 双机占用；右侧讲 F4 日/周月路由、17–32 ms 为查询与正文预览耗时，图片与 HTTP 206 视频单独流式传输。*

MySQL stores only media references while HDFS serves every byte. With local fallback off, our WebHDFS SHA-256 audit matched all 30,496 files—10,000 texts, 19,987 images, and 509 videos: 15.6 gibibytes logical and 31.5 gibibytes physical at replication factor two, with zero missing blocks. Top-5 queries route daily to DBMS1 and weekly or monthly to DBMS2, returning results and text previews in 17 to 32 milliseconds cold, or under 0.4 cached, while images and HTTP 206 video stream separately.

### 04:53–05:29   10. Real Outage Auto-Failover in 2.21 Seconds
> *语气自信客观：先给真实宕机 2.21 s / 24.83 ms / 1.19 s 时间线，再坦诚点出异步 GTID 权衡与视频模拟切换的区别。*

To test real fault tolerance, we stopped the DBMS1 container on host one during active reads. After two missed heartbeats at 1.54 seconds, the coordinator checked XA RECOVER on the standby, promoted it on host two in 25 milliseconds, and resumed verified reads of 5,957 Beijing users in 2.21 seconds. GTID-subset failback took 1.19 seconds. Because async GTID avoids commit-path RTT, abrupt crashes still risk recent writes; our video separately shows a simulated promotion.

### 05:29–06:05   11. Atomic +DBMS3 / -DBMS3 & Cross-DC Migration
> *上半讲 +DBMS3/重启验证/-DBMS3，下半讲真正的跨机迁移（qjh000→qjh002，49.0 ms），最后自然引出第 12 页视频！*

Finally, we support elastic scaling and cross-host migration under OperationGate and XA. Joining DBMS3 moves four paired fragments—11,022 technology and ranking rows—in 901 milliseconds with read-back checks. After a coordinator restart, SQLite restores the three-node layout and still counts ten thousand articles; draining DBMS3 takes one second. Separately, updating a user's region atomically migrates that user and their reads across hosts in 49 milliseconds. Now let's watch the live demo—Liam will start us off.

## Pablo   /   演示视频下半场解说（Slide 12 · 视频 01:13–02:27）

01:13 画面切到周榜（绿色 DBMS2 框）时接手；注意模拟故障卡片在 01:43 才弹出，不要抢拍。

**01:13** *[绿色框切到周榜（DBMS2）→ 月榜 → 精选视频]*  Weekly and monthly rankings route to DBMS2, hit Redis on repeat, and list featured HDFS videos across both sites.

**01:23** *[Tab 2 依次执行科学文章增改删与用户迁区]*  Next, we insert, update, and delete a science article via XA across both sites, then update a user's region to migrate that user and any reads they have across hosts.

**01:43** *[Tab 4 红色模拟故障卡片弹出（注意 01:43 才开口，勿抢拍！）]*  This simulated promotion skips detection—separate from our 2.21-second container stop—and routes Beijing traffic to the host-two standby.

**01:51** *[Tab 2 备库写入 99992 → 回切 → 主库读回验证]*  We write a probe user to the standby, run GTID failback when DBMS1 returns, and read that exact user back on the primary.

**02:05** *[Tab 4 蓝色扩容卡片 → 监控页激活 → 三节点精确计数 10,000]*  Expanding to DBMS3 atomically moves all 11,022 technology and ranking rows in under a second, while article count stays at ten thousand.

**02:18** *[Tab 4 橙色排空审计完成 → 02:22 九宫格总结页收尾]*  Draining DBMS3 returns every row cleanly. That covers all core and bonus features—thank you, and we welcome your questions.

## 老师核心答辩问答库（22 题深度预案）

以下全部实测数据均来自 `qjh000` 与 `qjh002` 双物理机验证快照（12 月 22 日 `verified_revision_results.json` 及 12 月 23 日 PR2 合并后双机复测：36/36 单元测试通过、Q4 复测 1,029.4×）。

### 一、分片放置、查询优化与缓存

#### Q1. 为什么在两个站点都保存科学文章，而不是只存一份？  `[Liam / Pablo]`

题目规范明确要求 science 分片在 DBMS1 和 DBMS2 双副本存储。因为 User 和 Read 已经按地区共置在各自站点，本地拥有 science 副本可以让两台主机都在本地完成三表连接（User ⋈ Read ⋈ Article），彻底消除跨主机行传输。代价是写入 science 文章和统计表时必须用 XA 2PC 保持双副本一致。

#### Q2. 物理上共有 14,500 行文章，为什么即便关闭分片裁剪，COUNT(*) 依然精确返回 10,000？  `[Liam / Pablo]`

规划器依据动态分片目录为每个逻辑分片只选一个权威拥有者：初始双节点下 DBMS2 已覆盖全部分片；扩容 DBMS3 后则组合一个 science 副本与 DBMS3 的 technology 分片。即便在消融开关关闭裁剪时，协调器也会按分片范围或主键去重，杜绝科学类双副本被重复计数。

#### Q3. 跨分片 AVG、GROUP BY 和 OFFSET/LIMIT 如何保证数学与分页精确性？  `[Pablo]`

AVG 采用两阶段加权聚合：各分片返回局部 SUM 与非空 COUNT，协调器将总和除以总个数（避免对均值再求均值产生偏差）。GROUP BY 先在分片局部聚合再按键归并。对于包含 OFFSET、DISTINCT 或多片聚合的查询，_scatter_sql 会先剥离分片 SQL 中的 LIMIT/OFFSET，汇总匹配候选行在协调器完成全局去重、排序与最终分页切片（仅无 OFFSET/DISTINCT 的纯 LIMIT k 会下推至各分片）。

#### Q4. 为什么 Q4 的混合方案花了 7.40 秒且没走 IN 半连接？所有查询都能加速 1,030.7 倍吗？  `[Pablo]`

在 query_engine.py 中，为避免超长 SQL 谓词，IN 列表半连接下推阈值设为 ≤1,000 篇文章；Q4 命中的科学类文章有 4,500 篇超过阈值，因此混合方案将 User⋈Read 下推后，将约 25.9 万条候选阅读拉回 Python 做哈希连接和排序（7,404.08 ms）。而本地三表方案在两端直接完成连接并 LIMIT 20，每端最多传回 20 行（7.18 ms，加速 1,030.7 倍；PR2 合并后实测 7,259.62 vs 7.05 ms = 1,029.4 倍）。并非所有查询都有千倍加速，它取决于副本共置、选择率与小 Top-K 限制。

#### Q5. Q4 加速是否依赖了 Redis？你们的 O(1) 缓存失效如何防止脏读与并发缓存投毒？  `[Pablo]`

Q4 对照实验全程关闭 Redis（热身后交替 10 组并逐次核对 20 行完全一致）。开启 Redis 后，混合负载峰值吞吐提升 50%（481.3 → 721.9 QPS），Top-5 延迟降至 0.19–0.36 ms。我们不依赖 TTL 过期或 O(N) 的 SCAN+DEL，而是把查询涉及每张表的版本号编码进缓存键；写事务提交时 O(1) 递增对应表版本号即可瞬间失效旧键。同时 OperationGate 在写期间阻塞并发读回填，避免慢读将旧值回写污染缓存；若 Redis 短暂故障，协调器还会轮换进程内 UUID epoch 令牌隔离潜在旧键。

#### Q6. 分布式 SQL 引擎支持哪些语法，消融开关关闭时正确性如何保证？  `[Pablo]`

引擎支持单/多表 SELECT、WHERE、JOIN、GROUP BY、COUNT/SUM/MIN/MAX/加权 AVG、DISTINCT、ORDER BY、LIMIT/OFFSET 及分布式增删改，已通过 36 项本地单元测试与双机联调测试。关闭下推时单表 COUNT(*) 仍可通过去重行计数保持精确；分组聚合依赖下推，聚合连接依赖共置分片。此外 Python 侧文本去重排序采用精确字面比较，与 MySQL 不区分大小写的排序规则略有差异。

### 二、MySQL XA 两阶段提交、崩溃恢复与并发控制

#### Q7. 协调器在 XA 2PC 中途宕机会怎样？单机 SQLite 日志本身不是单点故障（SPOF）吗？  `[Pablo]`

在 SQLite 持久化日志（PRAGMA synchronous=FULL）写入 'pending'（commit=true）决定之前崩溃，重启恢复会安全回滚所有已准备分支；一旦记录 commit=true，重启后必须推动所有参与节点完成提交——通过核对 @@server_uuid、XA RECOVER 与分支内写入的 ddb_xa_receipt 凭证表，精确判断每个分支是否已提交。若某参与节点失联导致无法确证，系统宁可阻塞写入口也不猜测状态（经典 2PC 阻塞特性）。确实，单协调器上的 SQLite 卷属于单点，生产环境应将事务日志与分片目录迁移至 Raft/etcd 复制状态机。

#### Q8. MySQL 8.0 的 XA PREPARE 与 GTID 主备切换如何交互？切主时会导致未提交的准备分支孤立吗？  `[Pablo]`

非常关键的问题。在 MySQL 8.0 中，已 PREPARE 未 COMMIT 的 XA 事务持有行锁并写入 binlog，但尚未最终提交。因此 cluster_manager.py 在执行备库升主前，会显式在备库上运行 XA RECOVER 检查是否存在未决准备分支；一旦发现未决 XA 分支则中止自动升主，防止事务状态分裂。同时 transactions.py 在恢复时严格校验 @@server_uuid，绝不会把原本发给主库的 XA 分支错误提交到另一台已升主实例上。

#### Q9. 为什么采用全局 OperationGate 写锁而非分片级细粒度锁？为什么 XA 写延迟从 ~2 ms 升到 44–49 ms？  `[Pablo]`

延迟增加源于两方面：一是启用了最严格的 MySQL 双 1 持久化（flush_log=1、sync_binlog=1），每次 XA PREPARE 与 COMMIT 都在双机落盘；二是协调器顺序执行两站点 XA 阶段并同步写 SQLite 持久化日志（synchronous=FULL）。OperationGate 允许读请求高度并发，但串行化写事务、统计重建、迁移与切主，以写并发度换取无死锁、无迁移删行竞态与无缓存投毒的简洁正确性；高并发写场景下可进一步演进为分片级意向锁。

#### Q10. 新插入一条 Read 阅读记录时，Be-Read 和 Popular-Rank 都会自动实时更新吗？  `[Pablo]`

每条 Read 的增删改都会在同一个 XA 2PC 事务内同步增量更新对应文章的 Be-Read 统计（若为科学类文章则同时更新 DBMS1 和 DBMS2 双副本，中位数 44.4 ms）；全量百万行 XA 重建 Be-Read 用时 2.34 秒且精确对齐 4,500/10,000 键。Popular-Rank 榜单则按日/周/月桶设计为显式批处理重建，避免单次阅读触发全榜重排。

### 三、Top-5 榜单、全量 HDFS 校验与流媒体

#### Q11. Top-5 热门文章如何计算排名，出现同票时如何打破平局？  `[Pablo]`

系统按日、周、月时间桶对双分片百万条阅读记录做两阶段聚合，按阅读数降序、点赞数降序排列，平局时按文章数字 ID 升序确定性打破平局。查询时日榜（117 期）精准路由到 DBMS1，周榜（17 期）和月榜（5 期）路由到 DBMS2，再关联 Be-Read 与 Article 返回详情。

#### Q12. 如何证明 30,496 个媒体文件确实都在 HDFS 里，而不是悄悄回退读了本地磁盘？  `[Liam / Pablo]`

第一，部署配置强制 DDB_ALLOW_LOCAL_MEDIA=0，任何 HDFS 缺失文件都会直接报错而不回退本地磁盘；第二，scripts/media_audit.py 绕过应用代理直连 WebHDFS，逐一比对远程文件与原始文件的 SHA-256 摘要，补齐 27,110 个缺失文件后全量 30,496/30,496 校验零失败。同时每个媒体 HTTP 响应头都显式返回 X-Storage-Source: hdfs。

#### Q13. 为什么 15.57 GiB 逻辑媒体在 HDFS 占用了 31.53 GiB？视频里周榜第 2 名 title4844 正文预览为什么出现乱码字符？  `[Liam / Pablo]`

30,496 个文件逻辑总大小为 15.57 GiB（16.72 GB），在双机 RF=2 副本策略下，DN1 和 DN2 各存储完整 30,496 个块（含校验元数据），物理合计 31.53 GiB 且零缺失/零欠副本。至于视频周榜 #2 title4844 的预览字符，那是课程原始压缩包自带的 macOS AppleDouble（._）元文件字节，我们的 SHA-256 严格核验忠实保留了原始数据集字节。

#### Q14. 现代浏览器不支持 .flv，系统如何高效分发 HDFS 中的正文、图片与视频？  `[Pablo]`

在服务端，HDFSClient.download_bytes 访问 NameNode 后跟随服务端 WebHDFS HTTP 307 重定向直连对应 DataNode（qjh000 或 qjh002）拉取字节流。Top-5 的 16.6–32.1 ms 冷查耗时（缓存 0.19–0.36 ms）测量的是 /api/popular/top5 接口本身（DB 连接 + WebHDFS 正文预览 + 媒体路径）；图片通过 FastAPI /api/media 单独拉取（附带 X-Storage-Source: hdfs 响应头，兼容单端口 SSH 隧道）。针对浏览器不支持的 .flv 视频，协调器下载后用 ffmpeg -c copy -movflags +faststart 无损重封装为 faststart MP4（不重新编码），按 SHA-256 哈希缓存在 /tmp/ddb_mp4_cache，再通过 Starlette FileResponse 单独以 HTTP 206 字节范围流式播放（X-Storage-Source: hdfs->mp4_copy）。

### 四、跨主机高可用、GTID 权衡与弹性扩缩容

#### Q15. 为什么视频中升主显示 28.1 ms、结尾卡片写 Sim 39 ms，而第 10 页说 2.21 秒和 24.83 ms？  `[Pablo]`

这是三组不同实验指标：（1）28.1 ms 是录屏当天点击界面「模拟升主」的单次实测，结尾卡片上的 Sim 39 ms（38.7 ms）是 12 月 22 日模拟基准中位数——两者均跳过心跳检测且主库进程仍在运行；（2）2.21 秒（2,206.2 ms）是独立执行的真实宕机实验（docker stop ddb-dbms1），包含 1.54 秒心跳检测（连续两次丢失 1.5 秒心跳）与 24.83 ms 备库升主，直至在 qjh002 上成功验证读出 5,957 名北京用户；（3）1.19 秒是主库重启后的 GTID 校验回切耗时。（同理，视频中 Be-Read 实测 2.12 s 与 12 月 22 日基准快照 2.34 s 也是两次独立运行的正常波动。）

#### Q16. 为什么选择异步 GTID 复制而非半同步（Semi-Sync）或 Group Replication（Paxos）？已提交数据会丢吗？  `[Pablo]`

会的——异步 GTID 下，若主库在最新 binlog 送达备库前突然崩溃，已确认的写入可能丢失（RPO > 0），网络分区时也需要外部隔离（fencing）防脑裂。我们在双机环境下选择异步 GTID 出于两点工程权衡：（1）Paxos / Group Replication 至少需要 3 个独立故障域才能形成多数派仲裁，两台物理机无法自动防脑裂；（2）半同步会在每次提交和 XA 阶段叠加跨主机同步 RTT。回切时系统强制执行 GTID_SUBSET 校验，一旦检测到历史分叉即中止回切而非静默覆盖。

#### Q17. 如果整台物理机（例如 qjh000）断电宕机，系统能自动存活吗？  `[Liam / Pablo]`

单个 MySQL 主库容器宕机可自动在 2.2 秒左右切换到对端主机备库；但如果 qjh000 整机失联，部署其上的单实例协调器、Redis 和 HDFS NameNode 也会中断，仍存在控制面单点。生产级演进需要在至少三台主机上部署多副本协调器、Redis Sentinel 与基于 JournalNodes 的 HDFS NameNode HA。

#### Q18. 加入 DBMS3 具体迁移了哪些数据？这和跨数据中心迁移有什么区别？  `[Pablo]`

我们同时实现了两种迁移：一是分片级弹性扩缩容（+DBMS3 900.8 ms / -DBMS3 排空 1,007.9 ms），在同属 qjh002 的 DBMS2 与 DBMS3 间成组迁移 4 个分片共 11,022 行（科技文章 5,500、科技 Be-Read 5,500、周榜 17、月榜 5），成对搬迁保障文章与统计本地连接；二是真正的跨物理主机迁移（DC1 qjh000 ↔ DC2 qjh002），通过 UPDATE user SET region='Hong Kong' 经 XA 2PC 原子搬迁该用户及其全部派生阅读记录，耗时 49.0 ms。

#### Q19. 分片迁移期间如何防止并发写入被误删？协调器重启后动态分片路由会丢吗？  `[Pablo]`

OperationGate 在亚秒级迁移窗口内排空在途请求并暂停新请求，彻底消除迁移竞态。整个搬迁封装在单一 XA 事务内：分批复制、目标端回读核验主键、按核验主键精确删除源行（绝不做宽泛范围删），并原子持久化更新 SQLite 分片目录卷（ddb_coordinator_state）。我们在扩容后实测重启协调器，系统自动恢复 3 节点目录并精确返回 10,000 篇文章。

### 五、批量导入、测试验证与工程细节

#### Q20. 为什么用 LOAD DATA 而不是批量 INSERT？批量导入的事务模型与在线 XA 有何不同？  `[Liam]`

并行 LOAD DATA 在 18.22 秒内导入 102 万行（读表吞吐 57,277 行/秒），绕过 SQL 解析开销，速度达到批量 INSERT（23.02 秒）的 1.26 倍（耗时缩短 21%）。批量导入定位为上线前的离线初始化维护步骤（若中断可清表重跑，随后重建 Be-Read 与榜单），而在线业务写入全部走严格的 XA 2PC 协议。

#### Q21. 你们如何通过自动化测试与双机实测验证系统正确性？  `[Liam]`

本地维护 36 项自动化单元测试（0.35 秒跑完），覆盖裁剪去重、DISTINCT、分页、XA 崩溃恢复与主备隔离；在双物理机（qjh000 + qjh002）实测中，全部通过 smoke_test、check_replicas、30,496 文件全量 SHA-256 校验、真实 docker stop 故障观测以及 10 组交替 Q4 公平对照（12 月 22 日 1,030.7 倍，PR2 合并后 12 月 23 日复测 1,029.4 倍）。

#### Q22. 如果再给一个月时间，你们最优先做哪三项架构升级？  `[Liam / Pablo]`

（1）控制面高可用：将 XA 决策日志与分片目录迁移至 3+ 节点 Raft/etcd 集群，并启用 HDFS NameNode HA，消除单机控制面单点；（2）细粒度分片级锁与基于 CDC 的在线双写迁移，使大规模分片搬迁期间不阻塞写流量；（3）接入外部 STONITH 隔离机制，并为高价值表提供可选半同步复制以实现零 RPO。

[Report & Manual](report/report_and_manual.pdf)  /  [Two-Host Results](report/verified_revision_results.json)  /  [Checks](DEMO_CHECKS.md)  /  [Recording](demo_walkthrough_en.mp4)
