#!/usr/bin/env python3
"""Single source of truth for the 9-minute co-presented DDBS defense package.

Generates synchronized content for:
  - DDB_Defense_EN.pptx & DDB_Defense_ZH.pptx (slides + speaker notes)
  - DEFENSE_PRESENTER_GUIDE_EN.md/.pdf & DEFENSE_PRESENTER_GUIDE_ZH.md/.pdf
  - SCRIPT_LIAM.pdf & SCRIPT_PABLO.pdf
"""

META = {
    "title_en": "A Distributed Database for Article Readership",
    "subtitle_en": "Two-Host Containerized DDBMS · Query Optimization, MySQL XA 2PC & Cross-Host HA",
    "title_zh": "面向跨地域文章阅读的分布式数据库系统",
    "subtitle_zh": "双机容器化 DDBMS · 查询优化、MySQL XA 2PC 事务与跨主机高可用",
    "authors": [
        {"name": "Ziwei Yuan (Liam)", "id": "2026310771", "role_en": "Leading Role · 55% Project Load · Slides 1–6 & Demo 00:00–01:13", "role_zh": "组长 · 55% 工作量 · 第 1–6 页与视频 00:00–01:13"},
        {"name": "Pablo Biedma", "id": "2026380020", "role_en": "45% Project Load · Slides 7–11 & Demo 01:13–02:27", "role_zh": "45% 工作量 · 第 7–11 页与视频 01:13–02:27"},
    ],
    "date_en": "29 December 2026",
    "date_zh": "2026 年 12 月 29 日",
    "budget_en": (
        "Nine-minute defense plan (~8 min 45 sec total, leaving 15 s buffer under the 9:00 cap). "
        "Liam covers Slides 1–6 (3:00), Pablo covers Slides 7–11 (3:05), then we launch the 2:27 silent English recording on Slide 12: "
        "Liam narrates 00:00–01:13 (73 s) and Pablo narrates 01:13–02:27 (74 s). "
        "Total speaking time is balanced 50/50 (Liam 4:13, Pablo 4:19)."
    ),
    "budget_zh": (
        "9 分钟双人联合答辩方案（实测约 8 分 45 秒，预留 15 秒缓冲，严格不超过 9 分钟）。"
        "Liam 主讲第 1–6 页（3 分 00 秒），Pablo 主讲第 7–11 页（3 分 05 秒），随后在第 12 页播放 2 分 27 秒无声英文演示视频："
        "Liam 解说 00:00–01:13（73 秒），Pablo 接手解说 01:13–02:27（74 秒）。"
        "两人发言时长近乎 50/50 均分（Liam 4 分 13 秒，Pablo 4 分 19 秒）。以下英文讲稿与两版 PPT 演讲者备注完全一致。"
    ),
}

# Exact spoken lines for Slides 1–11 (Main Talk: Liam 00:00–03:00, Pablo 03:00–06:05).
# NOTE: Every string in `spoken` is placed verbatim in PPT notes AND in both EN/ZH guides so check_defense.py passes 100%.
MAIN_SLIDES = [
    {
        "num": 1,
        "theme": "dark",
        "speaker": "Liam",
        "time": "00:00–00:20",
        "dur_s": 20,
        "kicker_en": "DISTRIBUTED DATABASE SYSTEMS · FINAL DEFENSE",
        "kicker_zh": "分布式数据库系统 · 课程大作业答辩",
        "badge_en": "INTRO",
        "badge_zh": "开场",
        "title_en": "A Distributed Database for Article Readership",
        "title_zh": "面向跨地域文章阅读的分布式数据库系统",
        "subtitle_en": "Two-Host Containerized DDBMS · Query Optimization, MySQL XA 2PC & Cross-Host HA",
        "subtitle_zh": "双机容器化 DDBMS · 查询优化、MySQL XA 2PC 事务与跨主机高可用",
        "spoken": (
            "Hello everyone. I'm Liam, and this is Pablo. "
            "We built a two-host distributed database for cross-region article readership. "
            "I will cover our architecture, sharding, bulk load, and monitor, "
            "and Pablo will cover query optimization, XA transactions, media, failover, and scaling."
        ),
        "cue_zh": "开场自我介绍与分工预告（约 18 秒，放慢语速、清晰自然）。",
        "sources": "Team roster (Ziwei Yuan 2026310771, Pablo Biedma 2026380020); report/report_and_manual.pdf.",
    },
    {
        "num": 2,
        "theme": "light",
        "speaker": "Liam",
        "time": "00:20–00:50",
        "dur_s": 30,
        "kicker_en": "01 · PROBLEM & DATAPATH SEPARATION",
        "kicker_zh": "01 · 业务场景与数据面分离",
        "badge_en": "OVERVIEW",
        "badge_zh": "场景概览",
        "title_en": "Where Should a Single Read Event Go?",
        "title_zh": "一次阅读请求涉及的三条数据通路",
        "subtitle_en": "A single reader interaction spans regional user shards, category-sharded articles, and multi-gigabyte media.",
        "subtitle_zh": "北京读者打开科技文章时，请求同时跨越地域分片、类别分片与大容量非结构化媒体存储。",
        "spoken": (
            "Let's start with a simple example. "
            "A Beijing reader opens a technology article with text, images, and video. "
            "Our coordinator routes this request along three paths. "
            "First, the user and read record stay together on DBMS1 for fast local joins. "
            "Second, technology articles stay on DBMS2 as one copy. "
            "Third, heavy media stays outside MySQL and streams from HDFS."
        ),
        "cue_zh": "手势依次指向右侧三个蓝色/青色/琥珀色卡片，强调「人+读同地、大媒体不进 MySQL」。",
        "sources": "Course specification Figure 1; coordinator/query_engine.py; coordinator/hdfs_client.py.",
    },
    {
        "num": 3,
        "theme": "dark",
        "speaker": "Liam",
        "time": "00:50–01:24",
        "dur_s": 34,
        "kicker_en": "02 · TWO-HOST CONTAINER ARCHITECTURE",
        "kicker_zh": "02 · 双物理机容器化集群架构",
        "badge_en": "F1 · F5",
        "badge_zh": "系统架构",
        "title_en": "Two Physical Hosts Share Every Role",
        "title_zh": "两台物理主机协同承载计算、互备与媒体存储",
        "subtitle_en": "Ten Docker containers across qjh000 (DC1) and qjh002 (DC2) linked over the lab LAN with cross-host redundancy.",
        "subtitle_zh": "十个容器分布于 qjh000（DC1）与 qjh002（DC2），通过局域网实现跨机互备与双副本存储。",
        "spoken": (
            "Here is our live deployment across two Linux servers, qjh000 and qjh002. "
            "On host one, our coordinator parses SQL with sqlglot, stores the 11-fragment catalog in SQLite, "
            "and caches repeated reads in Redis 7. "
            "Each host runs one MySQL 8 primary and a cross-host GTID hot standby for the other primary, "
            "plus DBMS3 on host two for scaling. "
            "Below, two HDFS DataNodes replicate every media block across both hosts."
        ),
        "cue_zh": "从左上协调器 → 中间双向交叉热备箭头 → 底部双机 HDFS 数据节点，依次带过。",
        "sources": "docker/docker-compose.dc1.yml; docker/docker-compose.dc2.yml; report/verified_revision_results.json.",
    },
    {
        "num": 4,
        "theme": "light",
        "speaker": "Liam",
        "time": "01:24–02:00",
        "dur_s": 36,
        "kicker_en": "03 · FIVE-TABLE FRAGMENTATION & REPLICATION",
        "kicker_zh": "03 · 五张关系表的分片与副本规则",
        "badge_en": "CORE F1",
        "badge_zh": "核心 F1",
        "title_en": "Where the Five Tables Live Across Both Sites",
        "title_zh": "五张核心表的水平分片、派生同地与双副本布局",
        "subtitle_en": "Derived co-location keeps User ⋈ Read local, while dual Science replicas unlock local 3-way joins on both hosts.",
        "subtitle_zh": "派生同地分片让用户与阅读本地连接，科学类双副本让两台主机都能本地完成三表连接。",
        "spoken": (
            "This diagram shows all five course placement rules. "
            "At the top, User is split by region, and Read follows User so every reader's records stay on the same node. "
            "In the middle, science articles and Be-Read statistics are replicated on both DBMS1 and DBMS2, "
            "while technology stays on DBMS2. "
            "At the bottom, Popular-Rank puts daily rankings on DBMS1 and weekly or monthly on DBMS2. "
            "Replicating science lets both sites join locally."
        ),
        "cue_zh": "按上（User+Read 派生同地）→ 中（绿色双副本桥梁 Science）→ 下（日/周月榜）三层讲解。",
        "sources": "Course specification Table 1; coordinator/catalog.py (11 fragments).",
    },
    {
        "num": 5,
        "theme": "light",
        "speaker": "Liam",
        "time": "02:00–02:28",
        "dur_s": 28,
        "kicker_en": "04 · PARALLEL BULK LOAD & DATA INTEGRITY",
        "kicker_zh": "04 · 并行批量导入与一致性校验",
        "badge_en": "CORE F1",
        "badge_zh": "核心 F1",
        "title_en": "Loading and Verifying 1.02 Million Rows",
        "title_zh": "18.22 秒完成 102 万行并行导入与零误差核验",
        "subtitle_en": "Parallel LOAD DATA partitions Seed 42 records cleanly, verified by cross-site join and replica-deduplicated counts.",
        "subtitle_zh": "并行 LOAD DATA 精准写入 Seed 42 全量记录，经跨节点连接与去重计数严格校验。",
        "spoken": (
            "For bulk loading, parallel LOAD DATA ingests 1.02 million structured rows in 18.22 seconds. "
            "Beijing receives 5,957 users and 565,705 reads, and Hong Kong holds the rest. "
            "We verify integrity immediately: joining User and Read returns exactly one million rows, "
            "and counting Article returns ten thousand logical rows—not 14,500 physical rows—even with pruning off."
        ),
        "cue_zh": "强调顶部三个数字卡片（18.22 s、1,000,000、10,000），点出 14,500 物理行去重为 10,000 逻辑行。",
        "sources": "report/benchmark_results.json (bulk_load: 18.218 s); report/verified_revision_results.json (cross_site_aggregates).",
    },
    {
        "num": 6,
        "theme": "dark",
        "speaker": "Liam",
        "time": "02:28–03:00",
        "dur_s": 32,
        "kicker_en": "05 · LIVE TELEMETRY & CLUSTER MONITORING",
        "kicker_zh": "05 · 全集群实时状态与分片拓扑监控",
        "badge_en": "CORE F5",
        "badge_zh": "核心 F5",
        "title_en": "Real-Time Telemetry Across All Five Nodes",
        "title_zh": "五节点数据库、11 分片目录与双机 HDFS 实时监控",
        "subtitle_en": "Live Web Console snapshot from qjh000 and qjh002 verifying 0s GTID lag, fragment ownership, and 100% HDFS blocks.",
        "subtitle_zh": "双物理机控制台实拍：实时呈现主备零延迟同步、SQLite 分片目录及 30,496 块全量媒体副本。",
        "spoken": (
            "Our live Web Console tracks the whole cluster on one screen. "
            "The top table shows all five MySQL nodes, matching standby row counts, zero-second GTID lag, and an idle DBMS3 ready to join. "
            "Below it sit our 11-fragment catalog and both HDFS DataNodes at 30,496 blocks. "
            "Next, Pablo will show how we speed up queries, keep replicas atomic, serve media, and handle failures and scaling."
        ),
        "cue_zh": "最后一句同时引出第 7 页（查询加速）与第 8–11 页（XA 原子性、HDFS 媒体、容错与扩容），微笑交棒给 Pablo！",
        "sources": "Live Web Console capture (report/figures/ui/ui_01_monitor.png); coordinator/monitor.py.",
    },
    {
        "num": 7,
        "theme": "light",
        "speaker": "Pablo",
        "time": "03:00–03:40",
        "dur_s": 40,
        "kicker_en": "06 · QUERY OPTIMIZER, REDIS CACHE & PAIRED Q4",
        "kicker_zh": "06 · 查询优化器、Redis 缓存与 Q4 公平对照",
        "badge_en": "CORE F2",
        "badge_zh": "核心 F2",
        "title_en": "Local Joins Cut Q4 from 7.40 s to 7.18 ms",
        "title_zh": "本地三表连接下推将 Q4 延迟从 7.40 秒降至 7.18 毫秒",
        "subtitle_en": "sqlglot AST pruning, co-located pushdown, weighted two-phase aggregation, and O(1) Redis table-version caching.",
        "subtitle_zh": "sqlglot 语法树裁剪、同地连接下推、加权两阶段聚合与 O(1) 表版本号 Redis 缓存。",
        "spoken": (
            "Thanks Liam. Our sqlglot optimizer applies shard pruning, replica deduplication, weighted two-phase aggregation, and local join pushdown. "
            "On Q4, ten alternating pairs with Redis off verified identical top-20 rows. "
            "Because 4,500 science articles exceed our 1,000-ID semijoin cap, the hybrid plan pushes User-Read locally and hash-joins in Python in 7.4 seconds. "
            "Pushing the full three-way join sends at most 20 rows per site—7.2 milliseconds, over a thousand times faster. "
            "Our O(1) table-version Redis cache lifts peak throughput to 721.9 QPS."
        ),
        "cue_zh": "强调公平对照（关闭 Redis、交替 10 轮、严格 Top-20 一致）与 4,500 > 1,000 阈值解释，再点出 Redis 721.9 QPS。",
        "sources": "report/verified_revision_results.json (paired_q4_benchmark: 7,404.08 vs 7.18 ms = 1,030.7×; post-PR2 Dec 23 re-check: 7,259.62 vs 7.05 ms = 1,029.4×); report/benchmark_results.json (721.9 QPS).",
    },
    {
        "num": 8,
        "theme": "light",
        "speaker": "Pablo",
        "time": "03:40–04:18",
        "dur_s": 38,
        "kicker_en": "07 · MYSQL XA 2PC & BE-READ CONSISTENCY",
        "kicker_zh": "07 · MySQL XA 两阶段提交与 Be-Read 强一致",
        "badge_en": "CORE F2 · F3",
        "badge_zh": "核心 F2 · F3",
        "title_en": "Keeping Both Sites Atomic with MySQL XA 2PC",
        "title_zh": "基于 MySQL XA 2PC 与持久化日志保障跨站点写原子性",
        "subtitle_en": "OperationGate, SQLite journaling (synchronous=FULL), and strict InnoDB/binlog durability synchronize replicated writes and Be-Read.",
        "subtitle_zh": "操作门序列化、SQLite 持久化日志（synchronous=FULL）与双 1 落盘，保障跨站点文章、阅读与 Be-Read 统计原子更新。",
        "spoken": (
            "Fast local joins require synchronized science copies. "
            "For any two-site write—like a science article or a read updating dual Be-Read rows—the coordinator acquires OperationGate, "
            "writes an in-branch receipt, and runs MySQL XA PREPARE under flush-on-commit durability. "
            "One durable SQLite decision gates XA COMMIT, and recovery checks server UUIDs and receipts. "
            "Single-site inserts take 17 milliseconds, dual-site reads with Be-Read updates take 44 milliseconds, "
            "and a full XA Be-Read rebuild finishes in 2.34 seconds."
        ),
        "cue_zh": "沿左侧 XA 2PC 协议流程（Gate → Phase 1 Prepare → SQLite 决策点 → Phase 2 Commit）配合右侧四项双 1 延迟指标讲解。",
        "sources": "coordinator/transactions.py; coordinator/analytics.py; report/verified_revision_results.json (xa_timings).",
    },
    {
        "num": 9,
        "theme": "dark",
        "speaker": "Pablo",
        "time": "04:18–04:53",
        "dur_s": 35,
        "kicker_en": "08 · 100% HDFS AUDIT & TOP-5 POPULAR MEDIA",
        "kicker_zh": "08 · 全量 HDFS 校验与 Top-5 热门图文视频流",
        "badge_en": "CORE F1 · F4",
        "badge_zh": "核心 F1 · F4",
        "title_en": "30,496 Verified HDFS Files & Top-5 Media Streaming",
        "title_zh": "30,496 个媒体文件 100% SHA-256 核验与 Top-5 热门流式分发",
        "subtitle_en": "Strict WebHDFS delivery (zero local fallback) paired with temporal-sharded Popular-Rank joins and HTTP 206 video.",
        "subtitle_zh": "禁用本地回退严格走 WebHDFS 跨机双副本，结合时间粒度分片榜单与 HTTP 206 无损视频流。",
        "spoken": (
            "MySQL stores only media references while HDFS serves every byte. "
            "With local fallback off, our WebHDFS SHA-256 audit matched all 30,496 files—10,000 texts, 19,987 images, and 509 videos: "
            "15.6 gibibytes logical and 31.5 gibibytes physical at replication factor two, with zero missing blocks. "
            "Top-5 queries route daily to DBMS1 and weekly or monthly to DBMS2, returning results and text previews in 17 to 32 milliseconds cold, or under 0.4 cached, while images and HTTP 206 video stream separately."
        ),
        "cue_zh": "左侧讲 30,496/30,496 校验与 RF=2 双机占用；右侧讲 F4 日/周月路由、17–32 ms 为查询与正文预览耗时，图片与 HTTP 206 视频单独流式传输。",
        "sources": "report/verified_revision_results.json (hdfs_manifest_audit); report/report_and_manual.tex (F4 Top-5 API query + text previews: 16.6–32.1 ms cold, 0.19–0.36 ms cached; images & HTTP 206 video streamed separately).",
    },
    {
        "num": 10,
        "theme": "light",
        "speaker": "Pablo",
        "time": "04:53–05:29",
        "dur_s": 36,
        "kicker_en": "09 · CROSS-HOST GTID HIGH AVAILABILITY",
        "kicker_zh": "09 · 跨物理机 GTID 热备自动故障切换",
        "badge_en": "BONUS A1",
        "badge_zh": "加分项 A1",
        "title_en": "Real Outage Auto-Failover in 2.21 Seconds",
        "title_zh": "真实容器宕机 2.21 秒自动恢复与 1.19 秒 GTID 安全回切",
        "subtitle_en": "Independently stopping ddb-dbms1 on qjh000 triggers heartbeat detection, XA RECOVER check, and standby cutover on qjh002.",
        "subtitle_zh": "真实停止 qjh000 主库容器后，经心跳探测与 XA RECOVER 检查自动升主，并在主库恢复后校验 GTID 回切。",
        "spoken": (
            "To test real fault tolerance, we stopped the DBMS1 container on host one during active reads. "
            "After two missed heartbeats at 1.54 seconds, the coordinator checked XA RECOVER on the standby, promoted it on host two in 25 milliseconds, "
            "and resumed verified reads of 5,957 Beijing users in 2.21 seconds. "
            "GTID-subset failback took 1.19 seconds. "
            "Because async GTID avoids commit-path RTT, abrupt crashes still risk recent writes; our video separately shows a simulated promotion."
        ),
        "cue_zh": "语气自信客观：先给真实宕机 2.21 s / 24.83 ms / 1.19 s 时间线，再坦诚点出异步 GTID 权衡与视频模拟切换的区别。",
        "sources": "report/verified_revision_results.json (real_outage_docker_stop_dbms1: 1,536.26 ms detect, 24.83 ms promo, 2,206.24 ms total, 1,185.7 ms failback); scripts/observe_ha.py.",
    },
    {
        "num": 11,
        "theme": "light",
        "speaker": "Pablo",
        "time": "05:29–06:05",
        "dur_s": 36,
        "kicker_en": "10 · ELASTIC SCALING & CROSS-DC MIGRATION",
        "kicker_zh": "10 · 弹性扩缩容与跨数据中心在线迁移",
        "badge_en": "BONUS A2–A4",
        "badge_zh": "加分项 A2–A4",
        "title_en": "Atomic +DBMS3 / -DBMS3 & Cross-DC Migration",
        "title_zh": "XA 原子弹性扩缩容（11,022 行）与跨主机用户记录在线迁移",
        "subtitle_en": "Fragment-level XA scale-out/drain with persistent SQLite routing, plus true cross-host User + Read tuple migration.",
        "subtitle_zh": "分片级 XA 扩容/优雅下线配合 SQLite 目录持久化，以及真正的跨物理机（DC1→DC2）用户+阅读原子迁移。",
        "spoken": (
            "Finally, we support elastic scaling and cross-host migration under OperationGate and XA. "
            "Joining DBMS3 moves four paired fragments—11,022 technology and ranking rows—in 901 milliseconds with read-back checks. "
            "After a coordinator restart, SQLite restores the three-node layout and still counts ten thousand articles; draining DBMS3 takes one second. "
            "Separately, updating a user's region atomically migrates that user and their reads across hosts in 49 milliseconds. "
            "Now let's watch the live demo—Liam will start us off."
        ),
        "cue_zh": "上半讲 +DBMS3/重启验证/-DBMS3，下半讲真正的跨机迁移（qjh000→qjh002，49.0 ms），最后自然引出第 12 页视频！",
        "sources": "report/verified_revision_results.json (scale_out_dbms3_ms: 900.83, scale_in_dbms3_ms: 1,007.91, rows_migrated: 11,022, migrate_user_region_xa: 49.0 ms).",
    },
]

# Frame-exact verified narration cues for Slide 12 (demo_walkthrough_en.mp4, 146.75 s = 02:27, silent).
# Verified against extracted frames: 00:07 Monitor, 00:21 Ablation toggle, 00:32 Pruning/Local/Redis,
# 00:47 Hybrid, 00:54 GROUP BY, 00:57 Be-Read done, 01:01 Daily Top-5, 01:05 HDFS Video,
# 01:13 Weekly/Monthly handoff, 01:23 XA CRUD + region move, 01:43 Simulated outage + 01:47 Monitor down,
# 01:51 Live INSERT + failback + read-back, 02:05 +DBMS3 + 3-node COUNT, 02:18 -DBMS3 drain, 02:22 Closing scorecard.
DEMO_CUES = [
    {
        "speaker": "Liam",
        "ts": "00:00",
        "trigger_en": "Intro banner fades into Tab 1",
        "trigger_zh": "开场卡片淡出进入监控页",
        "spoken": "You're looking at our two live lab servers. Let's start with the monitor.",
    },
    {
        "speaker": "Liam",
        "ts": "00:07",
        "trigger_en": "Green spotlight on 5-node table & fragment catalog",
        "trigger_zh": "绿色框高亮 5 节点表与下方分片目录",
        "spoken": "Here are both primaries and their cross-host GTID standbys at zero-second lag. Below are the 11 fragment owners and both 30,496-block HDFS nodes.",
    },
    {
        "speaker": "Liam",
        "ts": "00:21",
        "trigger_en": "Tab 2 SQL Workbench — checkboxes toggle OFF then ON",
        "trigger_zh": "SQL 页顶部优化复选框先关后开",
        "spoken": "In the SQL Workbench, toggling optimizations off and on shows the plan shift—separate from our paired Q4 benchmark.",
    },
    {
        "speaker": "Liam",
        "ts": "00:32",
        "trigger_en": "Blue Beijing pruning box → science 3-way → Redis HIT",
        "trigger_zh": "蓝色北京裁剪框 → 科学三表本地连接 → Redis 命中",
        "spoken": "A Beijing filter skips DBMS2. For science, both sites join locally, and repeating the query hits Redis.",
    },
    {
        "speaker": "Liam",
        "ts": "00:47",
        "trigger_en": "Orange HYBRID box for all-category join",
        "trigger_zh": "橙色 HYBRID 框（全类别混合连接）",
        "spoken": "Adding technology triggers our hybrid cross-shard join.",
    },
    {
        "speaker": "Liam",
        "ts": "00:53",
        "trigger_en": "Tab 2 GROUP BY region (5,957 & 4,043)",
        "trigger_zh": "GROUP BY region 两阶段聚合结果出现",
        "spoken": "Next, two-phase pushdown merges the regional counts.",
    },
    {
        "speaker": "Liam",
        "ts": "00:57",
        "trigger_en": "Tab 4 green Be-Read rebuild completes (2.12 s)",
        "trigger_zh": "Tab 4 绿色框显示 Be-Read 重建完成（2.12 秒）",
        "spoken": "Be-Read rebuilds from one million reads in 2.1 seconds.",
    },
    {
        "speaker": "Liam",
        "ts": "01:01",
        "trigger_en": "Tab 3 Daily Top-5 loads with text & images",
        "trigger_zh": "Tab 3 日榜前五图文加载完成",
        "spoken": "Daily Top-5 loads on DBMS1 with strict HDFS media.",
    },
    {
        "speaker": "Liam",
        "ts": "01:05",
        "trigger_en": "Tab 3 live HDFS video begins playing",
        "trigger_zh": "Tab 3 内嵌 HDFS 视频开始播放（在 01:11 前讲完交棒）",
        "spoken": "This video streams live from HDFS. Next, Pablo takes over.",
    },
    {
        "speaker": "Pablo",
        "ts": "01:13",
        "trigger_en": "Green Weekly → Routed to DBMS2 spotlight",
        "trigger_zh": "绿色框切到周榜（DBMS2）→ 月榜 → 精选视频",
        "spoken": "Weekly and monthly rankings route to DBMS2, hit Redis on repeat, and list featured HDFS videos across both sites.",
    },
    {
        "speaker": "Pablo",
        "ts": "01:23",
        "trigger_en": "Tab 2 XA INSERT / UPDATE / DELETE + User region move",
        "trigger_zh": "Tab 2 依次执行科学文章增改删与用户迁区",
        "spoken": "Next, we insert, update, and delete a science article via XA across both sites, then update a user's region to migrate that user and any reads they have across hosts.",
    },
    {
        "speaker": "Pablo",
        "ts": "01:43",
        "trigger_en": "Tab 4 red Simulated Outage result → 01:47 Monitor purple promoted",
        "trigger_zh": "Tab 4 红色模拟故障卡片弹出（注意 01:43 才开口，勿抢拍！）",
        "spoken": "This simulated promotion skips detection—separate from our 2.21-second container stop—and routes Beijing traffic to the host-two standby.",
    },
    {
        "speaker": "Pablo",
        "ts": "01:51",
        "trigger_en": "Tab 2 live INSERT uid=99992 → GTID failback → read-back",
        "trigger_zh": "Tab 2 备库写入 99992 → 回切 → 主库读回验证",
        "spoken": "We write a probe user to the standby, run GTID failback when DBMS1 returns, and read that exact user back on the primary.",
    },
    {
        "speaker": "Pablo",
        "ts": "02:05",
        "trigger_en": "Tab 4 blue +DBMS3 expansion → Tab 1 active → 3-node COUNT=10,000",
        "trigger_zh": "Tab 4 蓝色扩容卡片 → 监控页激活 → 三节点精确计数 10,000",
        "spoken": "Expanding to DBMS3 atomically moves all 11,022 technology and ranking rows in under a second, while article count stays at ten thousand.",
    },
    {
        "speaker": "Pablo",
        "ts": "02:18",
        "trigger_en": "Tab 4 orange -DBMS3 drain completes → 02:22 Closing 9-card scorecard",
        "trigger_zh": "Tab 4 橙色排空审计完成 → 02:22 九宫格总结页收尾",
        "spoken": "Draining DBMS3 returns every row cleanly. That covers all core and bonus features—thank you, and we welcome your questions.",
    },
]

# 22 Professor-Grade Defense Q&As (upgraded: removes PR-diff trivia, adds 5 tough DDBS examiner Qs + timing/UI clarifications).
QA_GROUPS = [
    {
        "group_en": "1. Fragmentation, Placement & Query Optimization",
        "group_zh": "一、分片放置、查询优化与缓存",
        "items": [
            {
                "num": 1,
                "owner": "Liam / Pablo",
                "q_en": "Why replicate science articles on both sites instead of keeping one copy?",
                "a_en": "The course schema mandates science copies on both DBMS1 and DBMS2. Because User and Read are co-located by region on each site, having a local science copy allows both DC1 and DC2 to execute the full three-way join User ⋈ Read ⋈ Article(science) locally with zero cross-host row shuffling. The trade-off is that writes to science articles and science Be-Read rows must be coordinated atomically via XA 2PC.",
                "q_zh": "为什么在两个站点都保存科学文章，而不是只存一份？",
                "a_zh": "题目规范明确要求 science 分片在 DBMS1 和 DBMS2 双副本存储。因为 User 和 Read 已经按地区共置在各自站点，本地拥有 science 副本可以让两台主机都在本地完成三表连接（User ⋈ Read ⋈ Article），彻底消除跨主机行传输。代价是写入 science 文章和统计表时必须用 XA 2PC 保持双副本一致。",
            },
            {
                "num": 2,
                "owner": "Liam / Pablo",
                "q_en": "Why does SELECT COUNT(*) FROM article return 10,000 instead of 14,500—even with pruning turned off?",
                "a_en": "The physical table holds 4,500 science rows on DBMS1 and 10,000 rows (4,500 science + 5,500 technology) on DBMS2. Our planner uses the dynamic fragment catalog to choose a deduplicated shard cover so every logical fragment is counted once: in the 2-node layout DBMS2 alone covers both categories; after +DBMS3 expansion it queries one science owner plus DBMS3. Even with pruning disabled, the coordinator fetches fragment-scoped or deduplicated rows so replicated science rows are never double-counted.",
                "q_zh": "物理上共有 14,500 行文章，为什么即便关闭分片裁剪，COUNT(*) 依然精确返回 10,000？",
                "a_zh": "规划器依据动态分片目录为每个逻辑分片只选一个权威拥有者：初始双节点下 DBMS2 已覆盖全部分片；扩容 DBMS3 后则组合一个 science 副本与 DBMS3 的 technology 分片。即便在消融开关关闭裁剪时，协调器也会按分片范围或主键去重，杜绝科学类双副本被重复计数。",
            },
            {
                "num": 3,
                "owner": "Pablo",
                "q_en": "How do you compute a distributed AVG, GROUP BY, or OFFSET/LIMIT accurately across shards?",
                "a_en": "For AVG, each shard returns a partial SUM and non-null COUNT, and the coordinator divides the global sum by the global count—never averaging shard averages. For GROUP BY and multi-shard aggregates, _exec_distributed_aggregation pushes partial aggregation down to each shard and merges groups globally without fetching raw rows. For global ORDER BY + OFFSET/LIMIT or DISTINCT, _scatter_sql strips LIMIT and OFFSET on the shard queries whenever OFFSET or DISTINCT is present, fetching matching candidates per shard before global deduplication, sorting, and final slicing (only plain LIMIT k without OFFSET or DISTINCT is pushed per shard).",
                "q_zh": "跨分片 AVG、GROUP BY 和 OFFSET/LIMIT 如何保证数学与分页精确性？",
                "a_zh": "AVG 采用两阶段加权聚合：各分片返回局部 SUM 与非空 COUNT，协调器将总和除以总个数（避免对均值再求均值产生偏差）。GROUP BY 及多片聚合由 _exec_distributed_aggregation 下推到各分片局部汇总后合并，不拉取原始明细行。对于包含 OFFSET 或 DISTINCT 的明细查询，_scatter_sql 会先剥离分片 SQL 中的 LIMIT/OFFSET，汇总匹配候选行在协调器完成全局去重、排序与最终分页切片（仅无 OFFSET/DISTINCT 的纯 LIMIT k 会下推至各分片）。",
            },
            {
                "num": 4,
                "owner": "Pablo",
                "q_en": "Why did the hybrid Q4 plan take 7.40 s without using an IN-list semijoin, and can every query get 1,030.7×?",
                "a_en": "In coordinator/query_engine.py, our IN-list semijoin pushdown activates when the matching article set is at most 1,000 IDs to avoid oversized SQL predicates. Because Q4 matches all 4,500 science articles (4,500 > 1,000), the hybrid baseline pushes User ⋈ Read locally on each shard (~259K agreed reads) and finishes the article hash join and sort in Python (7,404.08 ms). The co-located 3-way plan pushes the entire join plus ORDER BY r.id LIMIT 20 to both sites so each ships at most 20 rows (7.18 ms = 1,030.7×; re-verified post-PR2 at 7,259.62 vs 7.05 ms = 1,029.4×). No, not every query gets 1,030×—it depends on replication, selectivity, and a small ordered LIMIT.",
                "q_zh": "为什么 Q4 的混合方案花了 7.40 秒且没走 IN 半连接？所有查询都能加速 1,030.7 倍吗？",
                "a_zh": "在 query_engine.py 中，为避免超长 SQL 谓词，IN 列表半连接下推阈值设为 ≤1,000 篇文章；Q4 命中的科学类文章有 4,500 篇超过阈值，因此混合方案将 User⋈Read 下推后，将约 25.9 万条候选阅读拉回 Python 做哈希连接和排序（7,404.08 ms）。而本地三表方案在两端直接完成连接并 LIMIT 20，每端最多传回 20 行（7.18 ms，加速 1,030.7 倍；PR2 合并后实测 7,259.62 vs 7.05 ms = 1,029.4 倍）。并非所有查询都有千倍加速，它取决于副本共置、选择率与小 Top-K 限制。",
            },
            {
                "num": 5,
                "owner": "Pablo",
                "q_en": "Was Redis responsible for the Q4 speedup, and how does your O(1) cache invalidation prevent stale reads or cache poisoning?",
                "a_en": "Redis was strictly OFF for both Q4 plans (10 alternating pairs after warm-up, verifying identical ordered top-20 rows). When enabled, Redis lifts mixed-workload peak throughput by 50% (481.3 → 721.9 QPS) and cuts cached Top-5 latency to 0.19–0.36 ms. Instead of TTL staleness or O(N) SCAN+DEL sweeps, every cache key embeds the current integer version of every referenced table (e.g., ver:user, ver:article); any committed write bumps those table versions in O(1) time. To prevent the classic look-aside race (a slow reader writing stale pre-commit data into Redis after a concurrent write commits), OperationGate holds a reader/writer barrier during writes, and if Redis fails transiently, an in-process UUID epoch token rotates to isolate stale keys.",
                "q_zh": "Q4 加速是否依赖了 Redis？你们的 O(1) 缓存失效如何防止脏读与并发缓存投毒？",
                "a_zh": "Q4 对照实验全程关闭 Redis（热身后交替 10 组并逐次核对 20 行完全一致）。开启 Redis 后，混合负载峰值吞吐提升 50%（481.3 → 721.9 QPS），Top-5 延迟降至 0.19–0.36 ms。我们不依赖 TTL 过期或 O(N) 的 SCAN+DEL，而是把查询涉及每张表的版本号编码进缓存键；写事务提交时 O(1) 递增对应表版本号即可瞬间失效旧键。同时 OperationGate 在写期间阻塞并发读回填，避免慢读将旧值回写污染缓存；若 Redis 短暂故障，协调器还会轮换进程内 UUID epoch 令牌隔离潜在旧键。",
            },
            {
                "num": 6,
                "owner": "Pablo",
                "q_en": "What SQL features are supported, and what happens when optimization switches are toggled?",
                "a_en": "We support single- and multi-table SELECT with WHERE, JOIN, GROUP BY, COUNT/SUM/MIN/MAX/weighted AVG, DISTINCT, ORDER BY, LIMIT, and OFFSET, plus distributed INSERT, UPDATE, and DELETE—verified by 36 automated unit tests plus live smoke tests. Single-table COUNT(*) remains accurate even with pushdown disabled; grouped aggregates require pushdown and aggregate joins require co-located placement. Python DISTINCT/ORDER BY uses exact lexical comparison, which can differ from case-insensitive MySQL collations.",
                "q_zh": "分布式 SQL 引擎支持哪些语法，消融开关关闭时正确性如何保证？",
                "a_zh": "引擎支持单/多表 SELECT、WHERE、JOIN、GROUP BY、COUNT/SUM/MIN/MAX/加权 AVG、DISTINCT、ORDER BY、LIMIT/OFFSET 及分布式增删改，已通过 36 项本地单元测试与双机联调测试。关闭下推时单表 COUNT(*) 仍可通过去重行计数保持精确；分组聚合依赖下推，聚合连接依赖共置分片。此外 Python 侧文本去重排序采用精确字面比较，与 MySQL 不区分大小写的排序规则略有差异。",
            },
        ],
    },
    {
        "group_en": "2. MySQL XA 2PC, Crash Recovery & Locking",
        "group_zh": "二、MySQL XA 两阶段提交、崩溃恢复与并发控制",
        "items": [
            {
                "num": 7,
                "owner": "Pablo",
                "q_en": "What happens if the coordinator crashes during XA 2PC, and isn't the SQLite journal a single point of failure?",
                "a_en": "Before XA START, the coordinator writes a 'pending' (commit=false) record to its SQLite journal (PRAGMA synchronous=FULL); any crash before all prepares finish rolls back prepared XA branches cleanly on restart. Once all XA PREPARE calls succeed and SQLite durably updates the record to commit=true, startup recovery MUST finish XA COMMIT on every participant—using each node's @@server_uuid, XA RECOVER, and the in-branch ddb_xa_receipt row to verify whether a branch already committed before the crash. If a participant is unreachable or evidence is missing, the coordinator deliberately blocks all service (reads, writes, and /api/health HTTP 503) rather than guessing (classic 2PC blocking property). Yes, single-node SQLite on one coordinator is a coordinator SPOF; in production we would replicate the transaction log and fragment catalog over Raft/etcd.",
                "q_zh": "协调器在 XA 2PC 中途宕机会怎样？单机 SQLite 日志本身不是单点故障（SPOF）吗？",
                "a_zh": "协调器在 XA START 之前先向 SQLite 持久化日志（PRAGMA synchronous=FULL）登记一条 commit=false 的 'pending' 记录；若在所有分支完成 PREPARE 并更新为 commit=true 之前崩溃，重启恢复会安全回滚所有已准备分支。一旦 commit=true 落盘，重启后必须推动所有参与节点完成提交——通过核对 @@server_uuid、XA RECOVER 与分支内写入的 ddb_xa_receipt 凭证表，精确判断每个分支是否已提交。若某参与节点失联导致无法确证，系统宁可阻塞全部读写服务（/api/health 返回 HTTP 503）也不猜测状态（经典 2PC 阻塞特性）。确实，单协调器上的 SQLite 卷属于单点，生产环境应将事务日志与分片目录迁移至 Raft/etcd 复制状态机。",
            },
            {
                "num": 8,
                "owner": "Pablo",
                "q_en": "How does MySQL 8.0 XA PREPARE interact with GTID failover? Could failover orphan or lose a prepared branch?",
                "a_en": "Excellent question. In MySQL 8.0, a prepared-but-uncommitted XA transaction holds row locks and writes an XA PREPARE event into the binary log, but is not yet committed on the primary or standby. Therefore, before promoting a standby, cluster_manager.py explicitly drains received GTIDs and executes XA RECOVER on the standby—aborting automatic promotion if any unresolved prepared XA branches exist, preventing orphaned prepared branches and cross-site transaction divergence. Additionally, transactions.py pins each XA participant by @@server_uuid so recovery never commits a transaction intended for a primary onto a different promoted server.",
                "q_zh": "MySQL 8.0 的 XA PREPARE 与 GTID 主备切换如何交互？切主时会导致未提交的准备分支孤立吗？",
                "a_zh": "非常关键的问题。在 MySQL 8.0 中，已 PREPARE 未 COMMIT 的 XA 事务持有行锁并写入 binlog，但尚未最终提交。因此 cluster_manager.py 在执行备库升主前，会显式在备库上运行 XA RECOVER 检查是否存在未决准备分支；一旦发现未决 XA 分支则中止自动升主，防止事务状态分裂。同时 transactions.py 在恢复时严格校验 @@server_uuid，绝不会把原本发给主库的 XA 分支错误提交到另一台已升主实例上。",
            },
            {
                "num": 9,
                "owner": "Pablo",
                "q_en": "Why use a global OperationGate write lock instead of per-shard locking, and why did XA writes rise from ~2 ms to 44–49 ms?",
                "a_en": "Two factors explain the latency jump from ~2 ms (original non-XA, relaxed flush) to 44–49 ms: (1) we hardened MySQL to strict durability (innodb_flush_log_at_trx_commit=1 and sync_binlog=1), so every XA PREPARE and XA COMMIT fsyncs redo and binlogs across both hosts; (2) XA runs sequentially across participant branches with durable SQLite journal logging (synchronous=FULL). OperationGate allows concurrent reads in parallel while serializing writers, rebuilds, migrations, and failovers—trading write concurrency for simple deadlock-free isolation and race-free migration/cache invalidation. Replacing it with two-phase per-shard intent locks is a clear next step for write-heavy workloads.",
                "q_zh": "为什么采用全局 OperationGate 写锁而非分片级细粒度锁？为什么 XA 写延迟从 ~2 ms 升到 44–49 ms？",
                "a_zh": "延迟增加源于两方面：一是启用了最严格的 MySQL 双 1 持久化（innodb_flush_log_at_trx_commit=1、sync_binlog=1），每次 XA PREPARE 与 COMMIT 都在双机落盘；二是协调器顺序执行两站点 XA 阶段并同步写 SQLite 持久化日志（synchronous=FULL）。OperationGate 允许读请求高度并发，但串行化写事务、统计重建、迁移与切主，以写并发度换取无死锁、无迁移删行竞态与无缓存投毒的简洁正确性；高并发写场景下可进一步演进为分片级意向锁。",
            },
            {
                "num": 10,
                "owner": "Pablo",
                "q_en": "Does inserting a new Read update both Be-Read and Popular-Rank automatically?",
                "a_en": "Every Read INSERT, UPDATE, or DELETE atomically updates the affected Be-Read row(s)—on both DBMS1 and DBMS2 if it is a science article—inside the exact same XA 2PC transaction (44.4 ms median). Full Be-Read recomputation across 1M reads takes 2.34 s inside one XA transaction and yields exact 4,500 / 10,000 key parity. Popular-Rank is deliberately materialized via an explicit rebuild job (daily/weekly/monthly buckets) rather than recomputing global top-5 rankings on every individual read.",
                "q_zh": "新插入一条 Read 阅读记录时，Be-Read 和 Popular-Rank 都会自动实时更新吗？",
                "a_zh": "每条 Read 的增删改都会在同一个 XA 2PC 事务内同步增量更新对应文章的 Be-Read 统计（若为科学类文章则同时更新 DBMS1 和 DBMS2 双副本，中位数 44.4 ms）；全量百万行 XA 重建 Be-Read 用时 2.34 秒且精确对齐 4,500/10,000 键。Popular-Rank 榜单则按日/周/月桶设计为显式批处理重建，避免单次阅读触发全榜重排。",
            },
        ],
    },
    {
        "group_en": "3. Top-5 Rankings, HDFS Verification & Media Streaming",
        "group_zh": "三、Top-5 榜单、全量 HDFS 校验与流媒体",
        "items": [
            {
                "num": 11,
                "owner": "Pablo",
                "q_en": "How are Top-5 popular articles ranked, and how are ties broken?",
                "a_en": "Read records are grouped by daily, weekly, or monthly timestamp bucket across both shards via two-phase aggregation. Articles are ranked descending by read event count (COUNT(*)), then descending by agree count, and finally ascending by numeric article ID for deterministic tie-breaking. The Popular-Rank lookup routes Daily (117 buckets) strictly to DBMS1 and Weekly (17) / Monthly (5) strictly to DBMS2, then fetches matching Be-Read and Article details from their owning shards.",
                "q_zh": "Top-5 热门文章如何计算排名，出现同票时如何打破平局？",
                "a_zh": "系统按日、周、月时间桶对双分片百万条阅读记录做两阶段聚合，按阅读次数（COUNT(*)）降序、点赞数降序排列，平局时按文章数字 ID 升序确定性打破平局。查询时 Popular-Rank 榜单查找按粒度精准路由（日榜 117 期去 DBMS1，周榜 17 期和月榜 5 期去 DBMS2），随后再到各所属分片关联 Be-Read 与 Article 返回详情。",
            },
            {
                "num": 12,
                "owner": "Liam / Pablo",
                "q_en": "How did you prove all 30,496 media files actually live in HDFS rather than falling back to local disk?",
                "a_en": "First, we set DDB_ALLOW_LOCAL_MEDIA=0 in production so any missing HDFS file returns HTTP 404 rather than silently reading local disk. Second, scripts/media_audit.py reads every path directly via WebHDFS (bypassing our app proxy) and compares its SHA-256 digest against the mounted original: 3,386 existing files matched, 27,110 missing files were backfilled, and the final pass verified 30,496 / 30,496 matches with zero failures. Every HTTP response also exposes X-Storage-Source: hdfs.",
                "q_zh": "如何证明 30,496 个媒体文件确实都在 HDFS 里，而不是悄悄回退读了本地磁盘？",
                "a_zh": "第一，部署配置强制 DDB_ALLOW_LOCAL_MEDIA=0，任何 HDFS 缺失文件都会直接报错而不回退本地磁盘；第二，scripts/media_audit.py 绕过应用代理直连 WebHDFS，逐一比对远程文件与原始文件的 SHA-256 摘要，补齐 27,110 个缺失文件后全量 30,496/30,496 校验零失败。同时每个媒体 HTTP 响应头都显式返回 X-Storage-Source: hdfs。",
            },
            {
                "num": 13,
                "owner": "Liam / Pablo",
                "q_en": "Why does HDFS report 31.53 GiB physical usage for a 15.57 GiB corpus—and why did #2 title4844 in the video show weird characters in its text preview?",
                "a_en": "The logical sum of all 30,496 files is 15.57 GiB (16,721,884,904 bytes). With replication factor 2 across DN1 (qjh000) and DN2 (qjh002), each DataNode stores all 30,496 blocks (~15.77 GiB including HDFS block/checksum metadata), totaling 31.53 GiB physical with zero missing or under-replicated blocks. (We did not benchmark a MySQL BLOB alternative.) Regarding title4844 in the Weekly video clip: the course's original dataset archive contained a macOS AppleDouble ._ metadata file for that article's text, and our SHA-256 audit faithfully preserved the exact raw bytes of the dataset.",
                "q_zh": "为什么 15.57 GiB 逻辑媒体在 HDFS 占用了 31.53 GiB？视频里周榜第 2 名 title4844 正文预览为什么出现乱码字符？",
                "a_zh": "30,496 个文件逻辑总大小为 15.57 GiB（16.72 GB），在双机 RF=2 副本策略下，DN1 和 DN2 各存储完整 30,496 个块（含校验元数据），物理合计 31.53 GiB 且零缺失/零欠副本。至于视频周榜 #2 title4844 的预览字符，那是课程原始压缩包自带的 macOS AppleDouble（._）元文件字节，我们的 SHA-256 严格核验忠实保留了原始数据集字节。",
            },
            {
                "num": 14,
                "owner": "Pablo",
                "q_en": "How do you serve HDFS texts, images, and .flv videos smoothly inside modern browsers?",
                "a_en": "Inside the coordinator, HDFSClient.download_bytes talks to the HDFS NameNode over WebHDFS and follows the server-side HTTP 307 redirect directly to the hosting DataNode (qjh000 or qjh002). The 16.6–32.1 ms cold Top-5 latency (0.19–0.36 ms cached) measures the /api/analytics/popular/top5 response itself (DB join + WebHDFS text previews + media references). Images are fetched separately via FastAPI /api/media/article/{aid}/{filename} with header X-Storage-Source: hdfs (compatible with single-port SSH tunneling). Because browsers dropped Flash/FLV, .flv files are downloaded from HDFS, losslessly remuxed via ffmpeg -c copy -movflags +faststart (no re-encoding), cached by SHA-256 hash in /tmp/ddb_mp4_cache, and streamed separately via Starlette FileResponse with HTTP 206 byte-range support (X-Storage-Source: hdfs->mp4_copy).",
                "q_zh": "现代浏览器不支持 .flv，系统如何高效分发 HDFS 中的正文、图片与视频？",
                "a_zh": "在服务端，HDFSClient.download_bytes 访问 NameNode 后跟随服务端 WebHDFS HTTP 307 重定向直连对应 DataNode（qjh000 或 qjh002）拉取字节流。Top-5 的 16.6–32.1 ms 冷查耗时（缓存 0.19–0.36 ms）测量的是 /api/analytics/popular/top5 接口本身（DB 连接 + WebHDFS 正文预览 + 媒体路径）；图片通过 FastAPI /api/media/article/{aid}/{filename} 单独拉取（附带 X-Storage-Source: hdfs 响应头，兼容单端口 SSH 隧道）。针对浏览器不支持的 .flv 视频，协调器下载后用 ffmpeg -c copy -movflags +faststart 无损重封装为 faststart MP4（不重新编码），按 SHA-256 哈希缓存在 /tmp/ddb_mp4_cache，再通过 Starlette FileResponse 单独以 HTTP 206 字节范围流式播放（X-Storage-Source: hdfs->mp4_copy）。",
            },
        ],
    },
    {
        "group_en": "4. Cross-Host High Availability, GTID Trade-offs & Elastic Scaling",
        "group_zh": "四、跨主机高可用、GTID 权衡与弹性扩缩容",
        "items": [
            {
                "num": 15,
                "owner": "Pablo",
                "q_en": "Why does the demo video show 28.1 ms while the closing card says Sim 39 ms and Slide 10 says 2.21 s and 24.83 ms?",
                "a_en": "Three distinct measurements: (1) 28.1 ms is the live UI-triggered simulated promotion captured during video recording (and 38.7 ms is the median of the Dec 22 simulated benchmark shown on the closing card)—both skip failure detection while MySQL stays up. (2) 2.21 s (2,206.2 ms) is the separate real outage test where we ran docker stop ddb-dbms1 on qjh000: 1.54 s from the first missed probe to promotion start (one 1.5 s sweep interval + second miss + confirmation probe) plus 24.83 ms standby promotion until the first verified read of 5,957 Beijing users succeeded on qjh002. (3) 1.19 s is the subsequent GTID-fenced failback. (Similarly, the live video captures a 2.12 s Be-Read rebuild vs. the 2.34 s Dec 22 benchmark snapshot—normal run-to-run variance on two separate runs.)",
                "q_zh": "为什么视频中升主显示 28.1 ms、结尾卡片写 Sim 39 ms，而第 10 页说 2.21 秒和 24.83 ms？",
                "a_zh": "这是三组不同实验指标：（1）28.1 ms 是录屏当天点击界面「模拟升主」的单次实测，结尾卡片上的 Sim 39 ms（38.7 ms）是 12 月 22 日模拟基准中位数——两者均跳过心跳检测且主库进程仍在运行；（2）2.21 秒（2,206.2 ms）是独立执行的真实宕机实验（docker stop ddb-dbms1），包含从首次心跳失联起算的 1.54 秒检测（等待 1.5 秒间隔后第二次失联并复核）与 24.83 ms 备库升主，直至在 qjh002 上成功验证读出 5,957 名北京用户；（3）1.19 秒是主库重启后的 GTID 校验回切耗时。（同理，视频中 Be-Read 实测 2.12 s 与 12 月 22 日基准快照 2.34 s 也是两次独立运行的正常波动。）",
            },
            {
                "num": 16,
                "owner": "Pablo",
                "q_en": "Why use asynchronous GTID replication instead of MySQL Semi-Sync or Group Replication (Paxos)? Could an acknowledged write be lost?",
                "a_en": "Yes—with asynchronous GTID, if a primary crashes abruptly before shipping its latest binlog event to the standby, that acknowledged commit can be lost (RPO > 0), and a network partition requires external fencing to prevent split-brain writes. We chose async GTID deliberately for two reasons: (1) MySQL Group Replication (Paxos) requires at least 3 independent failure domains for quorum, whereas we have 2 physical hosts; (2) Semi-Sync adds a synchronous cross-host RTT to every single commit and XA phase. On failback, we first check GTID_SUBSET(old_primary, standby) to catch any divergent history on the returning primary, and only then replicate from the promoted standby and block on WAIT_FOR_EXECUTED_GTID_SET until all failover writes are caught up.",
                "q_zh": "为什么选择异步 GTID 复制而非半同步（Semi-Sync）或 Group Replication（Paxos）？已提交数据会丢吗？",
                "a_zh": "会的——异步 GTID 下，若主库在最新 binlog 送达备库前突然崩溃，已确认的写入可能丢失（RPO > 0），网络分区时也需要外部隔离（fencing）防脑裂。我们在双机环境下选择异步 GTID 出于两点工程权衡：（1）Paxos / Group Replication 至少需要 3 个独立故障域才能形成多数派仲裁，两台物理机无法自动防脑裂；（2）半同步会在每次提交和 XA 阶段叠加跨主机同步 RTT。回切时系统先用 GTID_SUBSET(旧主库, 备库) 检测回归主库是否含有分叉历史（一旦分叉即中止回切而非静默覆盖），确认无分叉后再从备库反向复制并用 WAIT_FOR_EXECUTED_GTID_SET 等待追平所有故障期间新写入。",
            },
            {
                "num": 17,
                "owner": "Liam / Pablo",
                "q_en": "Does this system survive losing an entire physical host—like unplugging qjh000?",
                "a_en": "Stopping a MySQL primary container (dbms1 or dbms2) recovers automatically in ~2.2 s because each primary's hot standby runs on the opposite host. However, losing host qjh000 completely would also take down our single Coordinator container, Redis, and HDFS NameNode, which remain single points of failure. A production upgrade would deploy active-passive or Raft-backed coordinators, Redis Sentinel, and HDFS NameNode HA with JournalNodes across at least three hosts.",
                "q_zh": "如果整台物理机（例如 qjh000）断电宕机，系统能自动存活吗？",
                "a_zh": "单个 MySQL 主库容器宕机可自动在 2.2 秒左右切换到对端主机备库；但如果 qjh000 整机失联，部署其上的单实例协调器、Redis 和 HDFS NameNode 也会中断，仍存在控制面单点。生产级演进需要在至少三台主机上部署多副本协调器、Redis Sentinel 与基于 JournalNodes 的 HDFS NameNode HA。",
            },
            {
                "num": 18,
                "owner": "Pablo",
                "q_en": "What exactly moved when adding DBMS3, and how is that different from cross-DC migration?",
                "a_en": "We implemented both levels of migration. First, elastic scaling (+DBMS3 in 900.8 ms / -DBMS3 drain in 1,007.9 ms) moves four paired fragments totaling 11,022 rows between DBMS2 and DBMS3 (both on qjh002): article_technology (5,500), beread_technology (5,500), popular_weekly (17), and popular_monthly (5). Keeping article_technology and beread_technology together preserves local Article ⋈ Be-Read joins. Second, true cross-datacenter migration (qjh000 ↔ qjh002) is demonstrated by UPDATE user SET region='Hong Kong' WHERE uid='...', which atomically moves the User row and all derived user_read rows across hosts in 49.0 ms via XA 2PC.",
                "q_zh": "加入 DBMS3 具体迁移了哪些数据？这和跨数据中心迁移有什么区别？",
                "a_zh": "我们同时实现了两种迁移：一是分片级弹性扩缩容（+DBMS3 900.8 ms / -DBMS3 排空 1,007.9 ms），在同属 qjh002 的 DBMS2 与 DBMS3 间成组迁移 4 个分片共 11,022 行（科技文章 5,500、科技 Be-Read 5,500、周榜 17、月榜 5），成对搬迁保障文章与统计本地连接；二是真正的跨物理主机迁移（DC1 qjh000 ↔ DC2 qjh002），通过 UPDATE user SET region='Hong Kong' WHERE uid='...' 经 XA 2PC 原子搬迁该用户及其全部派生阅读记录，耗时 49.0 ms。",
            },
            {
                "num": 19,
                "owner": "Pablo",
                "q_en": "How do you prevent concurrent writes from being lost or deleted during fragment migration—and what survives a coordinator restart?",
                "a_en": "OperationGate drains in-flight requests and pauses new traffic for the sub-second transfer window, eliminating mid-migration write races completely. Within a single XA transaction, the coordinator copies rows in batches, reads back and verifies batch keys on the target, deletes only verified source keys (never broad range deletes), and commits atomically alongside updating the persistent SQLite fragment catalog volume (ddb_coordinator_state). When we restart the coordinator after +DBMS3, it reloads the SQLite catalog and immediately routes technology queries to DBMS3 with exact 10,000 article counts.",
                "q_zh": "分片迁移期间如何防止并发写入被误删？协调器重启后动态分片路由会丢吗？",
                "a_zh": "OperationGate 在亚秒级迁移窗口内排空在途请求并暂停新请求，彻底消除迁移竞态。整个搬迁封装在单一 XA 事务内：分批复制、目标端回读核验主键、按核验主键精确删除源行（绝不做宽泛范围删），并原子持久化更新 SQLite 分片目录卷（ddb_coordinator_state）。我们在扩容后实测重启协调器，系统自动恢复 3 节点目录并精确返回 10,000 篇文章。",
            },
        ],
    },
    {
        "group_en": "5. Bulk Load, Verification & Team Engineering",
        "group_zh": "五、批量导入、测试验证与工程细节",
        "items": [
            {
                "num": 20,
                "owner": "Liam",
                "q_en": "Why did you choose LOAD DATA LOCAL INFILE over batched INSERT, and how does bulk load durability differ from online XA?",
                "a_en": "Parallel LOAD DATA LOCAL INFILE ingested all 1.02 million rows in 18.22 s (57,277 reads/s)—1.26× faster than batched multi-row INSERT (23.02 s, a 21% shorter load time) by bypassing SQL parsing overhead. Bulk load is designed as an offline maintenance initialization step before serving traffic: if interrupted mid-load, operators truncate and rerun cleanly before running Be-Read and Popular-Rank rebuilds, whereas online DML uses strict XA 2PC.",
                "q_zh": "为什么用 LOAD DATA LOCAL INFILE 而不是批量 INSERT？批量导入的事务模型与在线 XA 有何不同？",
                "a_zh": "并行 LOAD DATA LOCAL INFILE 在 18.22 秒内导入 102 万行（读表吞吐 57,277 行/秒），绕过 SQL 解析开销，速度达到批量 INSERT（23.02 秒）的 1.26 倍（耗时缩短 21%）。批量导入定位为上线前的离线初始化维护步骤（若中断可清表重跑，随后重建 Be-Read 与榜单），而在线业务写入全部走严格的 XA 2PC 协议。",
            },
            {
                "num": 21,
                "owner": "Liam",
                "q_en": "How did you verify system correctness across both unit tests and the live two-host cluster?",
                "a_en": "We maintain a 36-test offline unit suite (SQLite sites plus MySQL XA, GTID, and WebHDFS protocol doubles, running in 0.35 s) covering SQL routing, pruning-off deduplication, DISTINCT, OFFSET/LIMIT, XA crash recovery, and HA fencing. On the live two-host cluster (qjh000 + qjh002), we re-ran smoke_test.py, check_replicas.py, media_audit.py (30,496/30,496 SHA-256), observe_ha.py (real docker stop), and compare_q4.py (10 alternating pairs, confirming 1,030.7× on Dec 22 and 1,029.4× post-PR2 on Dec 23).",
                "q_zh": "你们如何通过自动化测试与双机实测验证系统正确性？",
                "a_zh": "本地维护 36 项自动化单元测试（0.35 秒跑完），覆盖裁剪去重、DISTINCT、分页、XA 崩溃恢复与主备隔离；在双物理机（qjh000 + qjh002）实测中，全部通过 smoke_test、check_replicas、30,496 文件全量 SHA-256 校验、真实 docker stop 故障观测以及 10 组交替 Q4 公平对照（12 月 22 日 1,030.7 倍，PR2 合并后 12 月 23 日复测 1,029.4 倍）。",
            },
            {
                "num": 22,
                "owner": "Liam / Pablo",
                "q_en": "If you had one more month, what would be your top three architectural improvements?",
                "a_en": "(1) High-availability control plane: replicate the coordinator state (XA journal + fragment catalog) via Raft/etcd across 3+ nodes and add HDFS NameNode HA so no single host loss interrupts service. (2) Fine-grained per-fragment locking and online change-data-capture migration so writes do not pause during large fragment moves. (3) Automated external STONITH fencing and optional semi-sync replication for zero-RPO critical tables.",
                "q_zh": "如果再给一个月时间，你们最优先做哪三项架构升级？",
                "a_zh": "（1）控制面高可用：将 XA 决策日志与分片目录迁移至 3+ 节点 Raft/etcd 集群，并启用 HDFS NameNode HA，消除单机控制面单点；（2）细粒度分片级锁与基于 CDC 的在线双写迁移，使大规模分片搬迁期间不阻塞写流量；（3）接入外部 STONITH 隔离机制，并为高价值表提供可选半同步复制以实现零 RPO。",
            },
        ],
    },
]

if __name__ == "__main__":
    def ts_to_sec(ts):
        m, s = ts.split(":")
        return int(m) * 60 + int(s)

    liam_main = sum(len(s["spoken"].split()) for s in MAIN_SLIDES if s["speaker"] == "Liam")
    pablo_main = sum(len(s["spoken"].split()) for s in MAIN_SLIDES if s["speaker"] == "Pablo")
    liam_demo = sum(len(c["spoken"].split()) for c in DEMO_CUES if c["speaker"] == "Liam")
    pablo_demo = sum(len(c["spoken"].split()) for c in DEMO_CUES if c["speaker"] == "Pablo")
    print(f"Liam  Main (Slides 1-6, 180s): {liam_main} words ({liam_main/3.0:.1f} WPM)")
    print(f"Pablo Main (Slides 7-11, 185s): {pablo_main} words ({pablo_main/(185/60):.1f} WPM)")
    print(f"Liam  Demo (00:00-01:13, 73s): {liam_demo} words ({liam_demo/(73/60):.1f} WPM)")
    print(f"Pablo Demo (01:13-02:27, 74s): {pablo_demo} words ({pablo_demo/(74/60):.1f} WPM)")
    print("\n--- Per-Slide Main Talk WPM ---")
    for s in MAIN_SLIDES:
        wc = len(s["spoken"].split())
        print(f"  S{s['num']:02d} ({s['speaker']:5s} {s['dur_s']:2d}s): {wc:3d}w -> {wc/(s['dur_s']/60):5.1f} WPM")
    print("\n--- Per-Cue Demo WPM ---")
    for idx, c in enumerate(DEMO_CUES):
        t0 = ts_to_sec(c["ts"])
        t1 = ts_to_sec(DEMO_CUES[idx + 1]["ts"]) if idx + 1 < len(DEMO_CUES) else 147
        dt = t1 - t0
        wc = len(c["spoken"].split())
        print(f"  {c['ts']}-{t1//60:02d}:{t1%60:02d} ({c['speaker']:5s} {dt:2d}s): {wc:2d}w -> {wc/(dt/60):5.1f} WPM")
    print(f"\nTotal words: {liam_main+pablo_main+liam_demo+pablo_demo}, Q&As: {sum(len(g['items']) for g in QA_GROUPS)}")
