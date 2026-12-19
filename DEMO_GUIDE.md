# 分布式数据库课程项目 — 演示视频拍摄脚本与完整操作指南（DEMO_GUIDE）

> 本文档面向 **Demo 现场演示 / 演示视频录制（人工录屏或自动化录制工具）**，汇总了课程全部题目要求、系统环境、分镜脚本、具体操作步骤、预期画面效果以及解说字幕要点。
>
> **提示**：项目目录下已附带两版完全同步的 **1080p @ 24fps 高清演示视频（2 分 27 秒，极简单行解说 + 浮动数据标签 + 动态光标点击动效 + 6 章节全功能覆盖 F1–F5 与 A1–A4）**：
> - **英文提交版**：`demo_walkthrough_en.mp4`（全英文界面字幕，运行 `node scripts/record_demo.mjs --lang en` 生成）
> - **中文保留版**：`demo_walkthrough.mp4`（中文单行字幕，运行 `node scripts/record_demo.mjs` 生成）

---

## 一、课程题目要求与本系统覆盖对照表

作业评分中 **Demo 占 30%**，**Report & Manual 占 30%**（合计占课程总成绩 60%）。

### 1.1 五张表的分片与副本规则（必须清晰展示验证）

| 表名 | 数据量 | 分片策略与副本位置 | 实际数据行数验证（Seed 42） |
|---|---|---|---|
| **User** | 10,000 | 按 `region` 水平分片（无副本）：`Beijing` → **DBMS1**，`Hong Kong` → **DBMS2** | DBMS1: `5,957`；DBMS2: `4,043` |
| **Article** | 10,000 | 按 `category` 分片（带副本）：`science` → **DBMS1 & DBMS2（双副本）**，`technology` → **DBMS2** | DBMS1: `4,500`；DBMS2: `10,000` |
| **Read** (`user_read`) | 1,000,000 | 派生自 `User`（按用户所在地区分片，无副本） | DBMS1: `565,705`；DBMS2: `434,295` |
| **Be-Read** (`be_read`) | 10,000 | 派生自 `Article`（带副本）：`science` → **DBMS1 & DBMS2**，`technology` → **DBMS2** | DBMS1: `4,500`；DBMS2: `10,000` |
| **Popular-Rank** | 139 桶 | 按 `temporalGranularity` 分片：`daily` → **DBMS1**，`weekly`/`monthly` → **DBMS2** | DBMS1: `117` (daily)；DBMS2: `22` (17 weekly + 5 monthly) |
| **非结构化媒体** | 16 GB | 文章正文（`.txt`）、图片（1–3 张 `.jpg`）、视频（5% 含 `.flv`）存入跨机 **Hadoop HDFS**（2 副本） | NameNode (`qjh000`) + DN1 (`qjh000`) + DN2 (`qjh002`) |

### 1.2 必做功能（F1–F5）与全部可选加分项（A1–A4）

| 编号 | 题目要求 | 本系统实现与演示入口 |
|---|---|---|
| **F1** | Bulk Load（含分片与副本考虑） | 并行分片 `LOAD DATA LOCAL INFILE`（102 万行 18.22 s）+ 跨机 WebHDFS 并发上传（255.7 MB/s） |
| **F2** | 高效分布式增删改查与跨节点 JOIN | Tab 2 SQL 工作台（支持分区裁剪、副本感知、同地连接下推、Semi-Hash Join、Redis 缓存及开关对比） |
| **F3** | 计算并填充 `Be-Read` 表 | 两阶段分布式聚合下推（1.66 s），Tab 4 可一键重算 |
| **F4** | 查询日/周/月 Top-5 热门文章（含图文视频） | Tab 3 Top-5 页面（关联 `Popular-Rank + Be-Read + Article + HDFS`，原生内嵌 HTML5 视频播放） |
| **F5** | 实时监控 DBMS 状态、数据量/位置、负载 | Tab 1 实时监控面板（5 个 MySQL 节点 + GTID 同步状态 + Redis 命中率 + HDFS JMX + 延迟 P50/P95） |
| **A1（加分）** | Hot/Cold Standby 容错 | Tab 4 一键模拟 `DBMS1`/`DBMS2` 宕机 → ~20 ms 自动切换跨机 GTID 热备 → 零丢失回切 |
| **A2（加分）** | 动态扩容（新 DBMS 节点加入） | Tab 4 一键加入 `DBMS3`（`qjh002:23305`）并在线迁移 4 个分片共 11,022 行（~683 ms） |
| **A3（加分）** | 任意优雅下线 DBMS 节点 | Tab 4 一键排空并下线 `DBMS3`，所有数据无损回迁 `DBMS2`（~741 ms） |
| **A4（加分）** | 跨节点/跨数据中心数据迁移 | 含 `DBMS3` 扩缩容在线迁移 + `UPDATE user SET region=...` 单用户跨分片迁移（连带迁移 `Read`） |

---

## 二、运行环境与录制前准备

### 2.1 两台物理服务器与容器分布

- **DC1 — `qjh000` (`172.31.32.2`)**：
  - `ddb-dbms1` (`:23301`, MySQL 8.0 Primary)
  - `ddb-dbms2-standby` (`:23304`, MySQL 8.0 GTID 热备)
  - `ddb-redis` (`:26379`, Redis 7 Cache)
  - `ddb-hdfs-nn` (`:29000` / `:29870`, HDFS NameNode) + `ddb-hdfs-dn1` (`:29864`, DataNode 1)
  - `ddb-coordinator` (`:28080`, FastAPI Coordinator & Web Console)
- **DC2 — `qjh002` (`172.31.35.36`)**：
  - `ddb-dbms2` (`:23302`, MySQL 8.0 Primary)
  - `ddb-dbms1-standby` (`:23303`, MySQL 8.0 GTID 热备)
  - `ddb-dbms3` (`:23305`, 弹性扩展节点)
  - `ddb-hdfs-dn2` (`:29865`, DataNode 2)

### 2.2 录制前检查（30 秒完成）

1. **在本地电脑建立 SSH 端口转发**（保持终端开启）：
   ```bash
   ssh -N -L 28080:172.31.32.2:28080 qjh000
   ```
2. **确认集群在线且处于干净初始状态**：
   ```bash
   curl -s http://localhost:28080/api/health
   # 预期输出: {"status":"ok","redis":true,"nodes":5}
   ```
3. **清空 Redis 缓存**（确保演示「冷查询 vs 缓存命中」效果清晰）：
   ```bash
   curl -X POST http://localhost:28080/api/cache/flush
   ```
4. **打开浏览器**：
   - 推荐使用 Chrome / Edge，窗口设为 **1920 × 1080（或 1440 × 900，100% 缩放）**，访问：
     ```
     http://localhost:28080
     ```

---

## 三、完整演示视频分镜脚本（建议总时长 3.5 – 5 分钟）

### Scene 1：系统架构与双机集群实时监控（约 45 秒）【覆盖 F1 + F5】

- **画面位置**：打开 `http://localhost:28080` → 默认进入 **Tab 1: `1. Cluster Monitor & Shards`**（可选先切终端跑一下 `ssh qjh000 docker ps` 和 `ssh qjh002 docker ps` 证明是两台真实物理机）。
- **操作步骤**：
  1. 展示顶部 4 张 KPI 卡片：`Active DBMS Nodes (5/5)`、`Redis Cache Hit Rate`、`Hadoop HDFS Cluster (2 Live DNs)`、`Coordinator Query Latency`。
  2. 重点停留在中间的 **DBMS Storage Nodes** 表格，用鼠标依次指明：
     - `dbms1` (`172.31.32.2:23301`)：`User=5,957`，`Article=4,500`，`Read=565,705`，`Be-Read=4,500`，`Popular-Rank=117`
     - `dbms2` (`172.31.35.36:23302`)：`User=4,043`，`Article=10,000`，`Read=434,295`，`Be-Read=10,000`，`Popular-Rank=22`
     - `dbms1_standby` (`qjh002`) 和 `dbms2_standby` (`qjh000`)：行数与主库 **100% 一致**，且右侧显示 `GTID IO:Yes SQL:Yes Lag:0s`（跨机实时双向热备）。
     - `dbms3` (`qjh002:23305`)：状态 `available`，待命用于后续动态扩容。
  3. 向下滚动展示左下角 **Dynamic Fragmentation & Replication Catalog**（11 个逻辑分片的实时归属）和右下角 **Hadoop HDFS Live DataNodes**（`172.31.32.2:29866` 与 `172.31.35.36:29868` 两台物理机各存 3,376 个块，实现 2 副本跨机容灾）。
- **解说要点**：
  > 本系统通过 Docker Compose 部署在两台真实物理服务器 `qjh000` 和 `qjh002` 上。所有 5 张表的分片、派生分片和双副本完全符合题目要求，同时实现了双向跨机 MySQL GTID 热备与跨机 2 副本 Hadoop HDFS。

---

### Scene 2：分布式 SQL 工作台、查询优化消融对比与 DML（约 70 秒）【覆盖 F2】

- **画面位置**：点击顶部导航 **Tab 2: `2. Distributed SQL Workbench`**。
- **操作步骤**：
  1. **演示分区裁剪（Partition Pruning）**：
     - 点击预设按钮 **`Pruned: Beijing Users`**，先取消勾选 `Redis Cache` → 点击 **`Execute SQL`**。
     - 展示下方执行计划标签：`Strategy: SINGLE_SHARD_PUSHDOWN`、`Target Shards: dbms1`、`Pruned: dbms2`，耗时约 `1–2 ms`，下方展开推送到 `dbms1` 的子查询与返回结果表。
  2. **演示副本感知三表同地 JOIN + Redis 缓存加速**：
     - 勾选 `Redis Cache`、`Partition Pruning`、`Predicate & Join Pushdown`。
     - 点击预设按钮 **`Replica-Aware 3-Way JOIN`**（`user JOIN user_read JOIN article WHERE agreeOrNot=1 AND category='science'`）→ 点击 **`Execute SQL`**。
     - 展示 `Strategy: REPLICA_AWARE_COLOCATED_3WAY_JOIN`（因 `science` 文章在两节点均有副本，整条三表连接在两端本地并行完成，零跨节点 Shuffle），耗时仅 **`~3 ms`**。
     - **立刻再次点击 `Execute SQL`** → 绿色标签变为 **`REDIS CACHE HIT`**，总耗时骤降至 **`< 1 ms`**！
  3. **（高光加分画面）现场消融对比 — 关掉优化看差距**：
     - 取消勾选 `Redis Cache`、`Partition Pruning`、`Predicate & Join Pushdown`，点击 **`Co-located JOIN: User ⋈ Read`** 或 **`Cross-Shard 3-Way JOIN`** 并点击 **`Execute SQL`**（提示：全表拉取 baseline 约需 40 秒，可提前录或用剪辑加速，或者演示 `Pruned: Beijing Users` 无优化 ~210 ms vs 有优化 ~1.5 ms，秒级出结果、对比直观！）。
     - **推荐快速现场消融演示**：对 **`Pruned: Beijing Users`**（或 **`Top Articles (Article ⋈ Be-Read)`**）取消全部 3 个勾选运行（约 210–450 ms，`BASELINE_FULL_PULL_HASH_JOIN`）→ 再重新勾选 3 个优化运行（约 1.5–2 ms，加速 140x–220x！），画面流畅无需漫长等待！
  4. **演示两阶段分布式聚合**：
     - 点击预设 **`Distributed GROUP BY Agg`**（`SELECT region, COUNT(*), AVG(obtainedCredits) FROM user GROUP BY region`）→ 点击 **`Execute SQL`**。
     - 展示 `TWO_PHASE_AGGREGATION_PUSHDOWN`，精确合并返回 `Beijing (5957)` 与 `Hong Kong (4043)`。
  5. **演示分布式双副本写入（DML）与缓存自动失效**：
     - 点击预设 **`INSERT Science (Dual Replica)`** → 点击 **`Execute SQL`**。
     - 展示 JSON 结果：`"shard_writes": {"dbms1": 1, "dbms2": 1}`，`"cache_invalidated": ["article"]`（$O(1)$ 版本号失效机制）。
     - （可选清理：执行 `DELETE FROM article WHERE aid = '99999'`，展示双副本同步删除）。
- **解说要点**：
  > 协调层基于 `sqlglot` 实现完整 SQL AST 解析与优化，支持分区裁剪、副本感知路由、同地连接下推、两阶段聚合和 $O(1)$ 表版本号 Redis 缓存失效；写入 `science` 文章时自动保持双副本一致并即时失效缓存。

---

### Scene 3：Top-5 热门文章与 HDFS 图文视频在线播放（约 55 秒）【覆盖 F3 + F4】

- **画面位置**：点击顶部导航 **Tab 3: `3. Top-5 Popular Articles (HDFS Media)`**。
- **操作步骤**：
  1. 进入页面后，默认粒度为 **`Daily (DBMS1)`**，下拉框已自动选中带 `[VIDEO]` 标记的最新时间桶（如 `2018-01-18 [VIDEO]`）。
  2. 展示顶部元数据条：`Popular-Rank Shard: dbms1`、`Article ⋈ Be-Read Shards: dbms1, dbms2`、耗时拆解（`DB Join ~2.4 ms · HDFS ~19 ms`）。
  3. 展示 Top-5 文章卡片（含 `Be-Read` 统计标签 `Reads / Agrees / Comments / Shares`、从 HDFS 读取的完整新闻正文、多张高清 JPEG 配图）。
  4. **向下滚动至带 `HDFS Video` 标签的文章（如 `#5 title8130`）**：
     - 展示 **`Live HDFS Video Player: video_a8130_video.flv (Lossless H.264/AAC Stream)`**。
     - **点击视频播放按钮**，流畅播放 5–8 秒，并拖动一下进度条证明支持 `HTTP 206` 分段流式加载（同时展示右侧 `Download Raw .flv` 原始文件链接）。
  5. 回到顶部，将粒度切换为 **`Weekly (DBMS2)`** 和 **`Monthly (DBMS2)`**：
     - 展示 `Popular-Rank Shard` 自动路由变为 **`dbms2`**，体现 `Popular-Rank` 的时间粒度分片规则。
  6. （可选）点击橙色按钮 **`Featured HDFS Videos`**，展示全库阅读量最高的 5 篇带视频文章。
- **解说要点**：
  > Top-5 榜单按日/周/月精准路由至 DBMS1 或 DBMS2，联合 `Be-Read` 和 `Article` 表完成分布式 JOIN，并通过数据面分离（Datapath Separation）直接从跨机 Hadoop HDFS 流式读取文本、图片和无损 H.264/AAC 视频。

---

### Scene 4：加分项 — 跨机热备容错与零丢失回切（约 45 秒）【覆盖 A1】

- **画面位置**：点击顶部导航 **Tab 4: `4. High Availability & Dynamic Scaling`**。
- **操作步骤**：
  1. 点击红色按钮 **`Simulate DBMS1 Outage (Failover)`**。
  2. 展示 `Last Operation Result` JSON：`"status": "promoted"`, `"active_node": "dbms1_standby"`, **`"failover_ms": ~20 ms`**。
  3. 切回 **Tab 1（Monitor）**（或切到 Tab 2 执行一次查询）：
     - 在 Tab 1 看到 `dbms1` 状态变为红色 **`down`**，而 `qjh002` 上的 `dbms1_standby` 变为紫色 **`promoted`** 并接管流量（`FAILOVER -> dbms1_standby`）。
     - （可选）切到 Tab 2 查询 Beijing 用户，依然毫秒级正常返回！
  4. 回到 **Tab 4**，点击绿色按钮 **`Recover & Failback DBMS1`**。
  5. 等待约 2.2 秒，展示 `"status": "restored"`, `"failback_ms": ~2200 ms`，以及底部 **Cluster Audit & Event Log** 记录的 `FAILOVER` 和 `FAILBACK`（GTID 追平，保证故障期间写入零丢失 RPO = 0）。
- **解说要点**：
  > 我们配置了跨物理机的 MySQL 8.0 GTID 双向热备。当 `qjh000` 上的 `DBMS1` 发生故障时，系统在约 20 毫秒内自动提升 `qjh002` 上的热备节点接管全部读写；主库恢复后通过 GTID 自动追平并无损回切。

---

### Scene 5：加分项 — 动态扩容（加入 `DBMS3`）、在线迁移与优雅缩容（约 55 秒）【覆盖 A2 + A3 + A4】

- **画面位置**：保持在 **Tab 4: `4. High Availability & Dynamic Scaling`**。
- **操作步骤**：
  1. 点击蓝色按钮 **`+ Expand Cluster (Join DBMS3)`**。
  2. 等待不到 1 秒，展示 JSON 输出：在线迁移 4 个分片（`beread_technology` 5,500 行、`article_technology` 5,500 行、`popular_weekly` 17 行、`popular_monthly` 5 行，合计 **11,022 行**），总耗时约 **`~680 ms`**。
  3. **立刻切回 Tab 1（Cluster Monitor）**，清晰展示变化：
     - `dbms3` (`qjh002:23305`) 角色变为 **`primary / healthy`**，表格中赫然显示 `Article=5,500`、`Be-Read=5,500`、`Popular-Rank=22`；
     - `dbms2` 同步减少为 `Article=4,500`、`Be-Read=4,500`、`Popular-Rank=0`（且 `dbms2_standby` 零延迟同步！）；
     - 左下角分片目录表中这 4 个分片的 `Owning Shard(s)` 已动态更新为 **`dbms3`**。
  4. （可选）切到 **Tab 2** 执行 `SELECT COUNT(*) AS cnt FROM article`，展示 `Target Shards: dbms1, dbms3`，结果精确为 **`10000`**，证明三节点完全透明！
  5. 回到 **Tab 4**，点击橙色按钮 **`- Drop DBMS3 (Drain to DBMS2)`**。
  6. 约 740 ms 完成排空回迁，展示底部 **Cluster Audit & Event Log** 完整记录的 `SCALE_OUT` / `DATA_MIGRATION` / `SCALE_IN` 审计日志，集群无损恢复 2 节点初始架构。
- **解说要点**：
  > 依托动态分片目录，系统支持在线接入新数据库节点 `DBMS3` 并自动完成数据迁移与负载均衡；也可以随时优雅下线节点，在排空校验所有数据后再移出集群，全程对 SQL 客户端透明、零数据丢失。

---

### Scene 6（可选收尾）：命令行 CLI 与自动化端到端验证（约 20 秒）

在终端中快速展示（适合展现工程严谨性）：
```bash
# 方式 1：交互式 CLI 客户端
python3 cli/ddb_cli.py --url http://172.31.32.2:28080 -e "SELECT region, COUNT(*) AS cnt FROM user GROUP BY region"

# 方式 2：一键运行全量端到端自动化测试（验证 F1-F5 + A1-A4 全部 PASS）
ssh qjh000 'python3 /home/yzwliam/ddb-project/scripts/smoke_test.py'
```

---

## 四、录制完成后收尾检查与常用速查

1. **确保集群回到干净的 2 节点健康状态**（如果刚才在 Tab 4 停留在扩容或故障状态）：
   - 确认 `dbms1` / `dbms2` 为 `healthy`，`dbms3` 为 `dropped`/`available`；
   - 如果演示中插入了测试文章 `aid='99999'`，记得删掉保持 10,000 篇精确行数：
     ```bash
     curl -s -X POST http://localhost:28080/api/query \
       -H "Content-Type: application/json" \
       -d '{"sql":"DELETE FROM article WHERE aid = '\''99999'\''"}'
     ```
2. **重要交付文件清单**：
   - 论文报告 + 系统操作手册 PDF：`ddb-project/report/report_and_manual.pdf`（源码 `report_and_manual.tex`）
   - 6 张实验结果高清图表：`ddb-project/report/figures/fig1~fig6.png`
   - 原始压测数据：`ddb-project/report/benchmark_results.json`
   - 自动录制版 1080p 演示视频（英文版 & 中文版）：`ddb-project/demo_walkthrough_en.mp4`、`ddb-project/demo_walkthrough.mp4`
   - 本操作与录屏指南：`ddb-project/DEMO_GUIDE.md`
