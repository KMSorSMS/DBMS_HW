# 面向跨地域文章阅读的分布式数据库系统 — 零基础全景答辩手册（9 分钟版）

> **团队成员**：Ziwei Yuan (Liam) `2026310771`（组长 · Slides 1–6 & 视频 00:00–01:13） / Pablo Biedma `2026380020`（Slides 7–11 & 视频 01:13–02:27）  
> **答辩日期**：2026 年 12 月 29 日  ｜  **目标时长**：约 **8 分 45 秒**（为 10 分钟答辩留出 1 分钟以上现场缓冲）

**阅读说明**：这本手册专门为零数据库基础的同学设计——**开头不放死记硬背的术语表**，每个专业机制都会在用到它的那一段讲透「**是什么 → 会出什么问题 → 我们怎么解决**」；每一章、每一道 Q&A 都 100% 独立自洽，假设你只看这一份文档就能完全听懂整套系统怎么工作、上台怎么讲、以及老师会怎么问。

---

## 第一章：从零看懂全局——这门作业要做什么？我们搭了一套什么系统？

### 1.1 题目背景与五张核心表：各看一行真实样例就秒懂

想象一个像知乎或学术资讯网站一样的在线阅读平台：来自**北京（Beijing）**和**香港（Hong Kong）**的读者每天都在上面看文章、点赞、评论和分享。这个平台同时要管两类截然不同的数据：

- **第一类：结构化表格数据（5 张整整齐齐的关系表）**——就像严格规定好列名的 Excel 表格，适合存进**关系型数据库管理系统（DBMS，Database Management System；我们用的是行业主流的 MySQL 8.0）**。用户和程序通过 **SQL**（结构化查询语言，一种接近英语的标准数据库指令）向数据库发命令，完成增删改查、汇总统计，或者按共同编号把几张表拼在一起查（叫 **JOIN 关联查询**）。每张表都有一列叫**主键（Primary Key）**，相当于每一行独一无二的「身份证号」，绝不能重复。
- **第二类：非结构化大文件（正文、图片、视频）**——每篇文章除了标题和作者，还配有一份 `.txt` 正文文本、若干 `.jpg` 图片（全套共 **19,987 张**，平均每篇约 2 张），其中约 5% 的文章还附带一段 `.flv` 视频（共 **509 段**）。三类文件合计 **30,496 个文件**，逻辑总大小 **15.57 GiB**（计算机按 1024 进制算的吉字节，折合日常按 1000 进制算约 **16.72 GB**）。

老师提供的数据生成脚本帮我们造出了前 **3 张基础表**（用户、文章、阅读记录），但最后 **2 张统计表**（文章被阅读汇总、热门排行榜）一开始是空的，必须由我们的系统自己从 100 万条阅读记录里算出来并持续维护。下面把这 5 张表各拿一行真实结构摆出来，一眼就能看明白谁存什么、以及为什么 `User` 和 `Read` **根本不是同一张表**：

| 表名（库里实际表名） | 数据量 | 主键（身份证列） | 一行真实数据长什么样（关键列节选） | 特别注意 |
|---|---|---|---|---|
| **User** (`user`) | 10,000 行 | `uid` | `uid='101'`, `name='Alice'`, **`region='Beijing'`**, `dept='CS'`, `obtainedCredits=42` | 存「人」的档案，自带地区列 `region`（Beijing 或 Hong Kong）。 |
| **Article** (`article`) | 10,000 行 | `aid` | `aid='2048'`, `title='title2048'`, **`category='science'`**, `text='text_a2048.txt'`, `image='img1.jpg,...'`, `video='v.flv'` | 只存文章「名片」（也叫**元数据 Metadata**）和文件名指针，不把大照片/大视频塞进 MySQL。 |
| **Read** (`user_read`) | 1,000,000 行 | `id` | `id='r8821'`, **`uid='101'`**, **`aid='2048'`**, `readTimeLength=35`, `agreeOrNot=1`, `commentOrNot=0`, `shareOrNot=1` | 存每一次「阅读动作」（1 人可读上百篇）。**注意：它自己没有 `region` 地区列！** |
| **Be-Read** (`be_read`) | 10,000 行（衍生） | `aid` | `id='br2048'`, **`aid='2048'`**, `readNum=112`, `readUidList='101,305,...'`, `agreeNum=28`, `commentNum=9`, `shareNum=6` | 原始数据里为空；汇总每篇文章累计被阅读/点赞/评论/分享的**次数**及用户列表。 |
| **Popular-Rank** (`popular_rank`) | 139 期（衍生） | `id` | `id='daily_1506...'`, **`temporalGranularity='daily'`**, `articleAidList='2048,519,99,4102,77'` | 原始数据里为空；按日（117 期）/周（17 期）/月（5 期）记录每期最火的前 5 篇文章 ID。 |

### 1.2 为什么不能全塞进一台普通 MySQL？一条请求的三条通路

如果把 100 万条阅读记录和 16.72 GB 图片视频全部硬塞进一台普通 MySQL，立刻会撞上三个死穴：① **单机扛不住、坏了全瘫**——一台机器断电或崩溃，整个平台直接下线；② **大媒体拖垮表格查询**——把几百兆视频和上万张图片塞进数据库，会把 MySQL 用来加速表格查询的内存挤爆；③ **跨地域延迟高**——两地读者全挤去连远端同一台机器，网络绕路慢。

因此，分布式数据库的核心思路是「**分工合作 + 就近存放 + 互相备份**」。我们在所有数据库前面写了一个 Python 总调度大脑——**协调器（Coordinator）**。当一位北京读者点开一篇科技文章时，协调器会自动把这一次请求拆成三条互不拖累的通路：

![图 1：北京读者打开一篇科技文章时，协调器自动将请求分流至 DBMS1（人+读同地）、DBMS2（文章元数据）与 HDFS（大文件流式传输）](slides_assets/v4/zh/diag_s02.png)
*图 1：北京读者打开一篇科技文章时，协调器自动将请求分流至 DBMS1（人+读同地）、DBMS2（文章元数据）与 HDFS（大文件流式传输）*

- **通路 1（北京用户档案 + 他的阅读记录 → `DBMS1`）**：把北京用户的资料和他的阅读记录放在北京节点同一台库里，以后做 `User` 和 `Read` 的关联查询完全在本地完成，不用跨网线搬数据。
- **通路 2（科技类文章名片 → `DBMS2`）**：MySQL 里只存轻巧的标题、分类、作者和文件路径，几毫秒即可查回。
- **通路 3（正文、图片、视频大文件 → `Hadoop HDFS`）**：全部交由专门的分布式文件系统保存并通过**流式传输**（像在线视频那样边传边看，不用等整段下载完）直接发给前端，彻底不侵入 MySQL。

### 1.3 两台物理机、十个 Docker 容器：我们的真实集群长什么样？

我们在实验室的**两台真实 Linux 物理服务器**上搭起了整套系统：主机 1 叫 **`qjh000`**（模拟**北京数据中心 `DC1`**，`DC` 就是 Data Center 数据中心的缩写），主机 2 叫 **`qjh002`**（模拟**香港数据中心 `DC2`**）。为了在一台物理机上干净地同时运行多个互不打架的软件，我们把每个组件都装进了独立的 **Docker 容器**（可以理解成彼此隔离的轻量化独立运行盒），两台主机一共运行了 **10 个容器**：

![图 2：DC1（qjh000）与 DC2（qjh002）上的 10 个容器分布、跨机 SQL/XA 通信、交叉 GTID 热备与 HDFS 双副本](slides_assets/v4/zh/diag_s03.png)
*图 2：DC1（qjh000）与 DC2（qjh002）上的 10 个容器分布、跨机 SQL/XA 通信、交叉 GTID 热备与 HDFS 双副本*

- **1 个总调度大脑 + 持久化随身账本（主机 1：`Coordinator`，端口 `:28080`）**：端口 `:28080` 就是对外开门的「网络门牌号」，网页监控控制台、SQL 工作台和命令行客户端全都连这一个入口。协调器内部把一个轻量级本地数据库文件 **SQLite**（`coordinator.sqlite3`）挂载在宿主机的**持久化硬盘卷**（`ddb_coordinator_state`）上——为什么不能放内存里？因为 Docker 容器一旦重启或重建，内存和临时目录会瞬间清空，如果只放内存，重启后协调器就会「失忆」：既忘掉「科技分片已经搬去 `DBMS3`」，又忘掉「刚才断电前那笔跨机写入到底决定提交还是撤销」。存在宿主机硬盘卷后，协调器随时重启都能自动恢复记忆。
- **1 个高速记忆本（主机 1：`Redis 7` 内存缓存）**：把刚刚算出来的热门查询结果暂存在超快的服务器内存里。下次有人查同一条语句，不用麻烦 MySQL 重新算，0.2–1 毫秒直接吐回结果。
- **5 台 MySQL 8.0 数据库实例（DBMS）**：`DBMS1`（主机 1）和 `DBMS2`（主机 2）是日常干活的两台主力库；`DBMS1-Standby`（放在主机 2）和 `DBMS2-Standby`（放在主机 1）构成了**交叉热备**——把主机 1 主库的实时影子备份放在对端主机 2、把主机 2 主库的实时影子备份放在对端主机 1，两台备库时刻开机同步跟跑（平时延迟 `0 秒`），一旦哪台主库突然**宕机**（故障停机），对端物理机上的热备库就能立刻顶班；此外主机 2 还预留了平时空闲待命的 **`DBMS3`**，专门用来一键演示在线扩容和优雅下线。
- **3 个分布式媒体网盘容器（`Hadoop HDFS 3.3.6`）**：HDFS 把职责拆成两个角色：主机 1 跑 **NameNode（总目录管家，只记录每个文件被切成的「文件块」存在哪台机器，不存文件内容本身）**，主机 1 和主机 2 各跑一台 **DataNode（真正把文件块存进硬盘的数据仓库，`DN1` + `DN2`）**。为什么要拆开？因为如果一台机器既管目录又扛全部 16.72 GB 图片视频读写，网卡和磁盘很快会被撑爆且没法横向加机器；拆开后目录管家轻巧极快，存储容量则可以随时加 DataNode 扩展。同时我们开启**双副本策略（`RF=2`，Replication Factor = 2）**：如果只存 1 份，哪台主机硬盘坏了照片视频就永久丢了；开启双副本后两台物理机各存完整一份 30,496 个块，坏一台也不丢文件。

> **对照课程评分清单：我们 100% 做齐了全部 5 项必做（F1–F5）+ 全部 4 项加分（A1–A4）**  
> **必做核心功能**：`F1` 按规分片并批量导入 102 万行表数据与 30,496 个 HDFS 媒体文件；`F2` 支持分布式增删改查与跨站多表 JOIN 优化；`F3` 从 100 万条阅读计算并实时维护 `Be-Read` 统计表；`F4` 按日/周/月查询 Top-5 热门文章并展示正文、图片与视频；`F5` 实时 Web 控制台监控五台数据库、分片目录与 HDFS 状态。  
> **选做高分加分项**：`A1` 跨物理机热备自动容错与安全回切；`A2` 在线加入新节点扩容（`+DBMS3`）；`A3` 零丢失优雅下线节点（`-DBMS3`）；`A4` 跨物理数据中心（`qjh000 → qjh002`）在线迁移用户及其全部派生阅读记录。

### 1.4 实战漫游：在网页点一下按钮，后台 10 个容器怎么接力？

光看静态架构图还不够，下面用「**一次读**」和「**一次写**」两个最日常的按钮点击，带你亲眼走一遍请求在后台是怎么接力跑完的：

**场景 A（一次读）：点开「日榜 Top-5 热门文章」**

1. 浏览器把请求发给主机 1 的协调器（`:28080`）。
2. 协调器先问旁边的 **Redis 7**：「今天日榜有没有现成缓存？」如果有，**0.19–0.36 毫秒**直接返回；如果没有（第一次「冷查」），继续往下走。
3. 协调器查自己的 **SQLite 分片目录**，知道日榜（`daily`）全放在 **`DBMS1`**，于是只去问 `DBMS1` 拿到前 5 篇文章的编号 `aid`。
4. 拿到 5 个 `aid` 后，协调器去它们各自所属的 MySQL 节点（如果日榜里包含科技文章，就同时查 `DBMS1` 和 `DBMS2`）拉出标题、作者、统计数字和媒体文件名。
5. 协调器通过 **WebHDFS** 问 NameNode 文件在哪，直连 DataNode 取回这 5 篇文章的 `.txt` 正文预览——整个接口在 **16.6–32.1 毫秒**内返回给浏览器。
6. 浏览器把文字卡片展示出来，同时按图片和视频 URL 单独去拉 `.jpg` 高清图和流式播放 `.flv → MP4` 视频。

**场景 B（一次写）：新增一篇「科学类文章」**

1. 写入请求到达主机 1 的协调器，协调器查 **SQLite 目录**发现：科学类文章要求在 **`DBMS1` 和 `DBMS2` 双副本存放**，必须同时改两台物理机。
2. 协调器先在全局操作门 **`OperationGate`**（一把「写优先的全局读写锁」：平时允许很多条读一起跑，但要写入时会等手头正在跑的读和写全部收尾、并让新进来的读写短暂排队几十毫秒，既防写打架又防慢读把旧数据塞进缓存）拿到排他权，并在 SQLite 账本里先记一条「待处理（`commit=false`）」。
3. **第一阶段（Prepare 准备）**：通知主机 1 的 `DBMS1` 和主机 2 的 `DBMS2` 先各自把新文章写入硬盘日志锁好（但暂不公开），两边都汇报「准备好了」。
4. **落盘决策**：协调器在 SQLite 账本里把这条记录强制刷盘改成「决定提交（`commit=true`）」。
5. **第二阶段（Commit 提交）**：通知两台 MySQL 正式生效；随后把 **Redis** 里 `article` 表的版本号加 1，旧缓存瞬间失效。
6. 整个严格双机落盘过程耗时 **47.6 毫秒**；后台两台主库再通过 **GTID**（MySQL 给每笔提交贴上的全球唯一递增流水号）把新文章异步同步给对端主机上的两台热备库。

---

## 第二章：核心实现机制拆解——七个关键模块一次讲透

### 2.1 五张表怎么切分？「派生水平分片」、11 个分片与并行导入

新手最容易绕晕的三个词就是「水平分片」「派生水平分片」和「双副本」。对照下面图 3，每一种切法都讲清「是什么」和「不这么做会出什么问题」：

![图 3：五张关系表的水平分片、派生同地与科学类双副本（×2）规则——全部严格落实课程规范](slides_assets/v4/zh/diag_s04.png)
*图 3：五张关系表的水平分片、派生同地与科学类双副本（×2）规则——全部严格落实课程规范*

1. **什么是「水平分片」？（`User` 用户表 & `Popular-Rank` 榜单表）**
   把一张大表按「行」横着切成几段，每一段的列完全相同，只是按规则放到不同机器。`User` 表按 `region`（地区）切成 2 片：5,957 位北京用户放 `DBMS1`，4,043 位香港用户放 `DBMS2`；`Popular-Rank` 榜单按时间粒度 `temporalGranularity` 切成 3 片：117 期日榜（`daily`）放 `DBMS1`，17 期周榜（`weekly`）和 5 期月榜（`monthly`）放 `DBMS2`。
2. **什么是「派生水平分片」？不这么切会出什么问题？（`Read` 阅读表 & `Be-Read` 统计表）**
   `User` 存的是「人」（1 万行），`Read`（库里表名 `user_read`）存的是「每次阅读动作」（100 万行）——它们是两张完全不同的表！关键在于：`user_read` 表里**自己没有 `region`（地区）这一列**，只有用户编号 `uid`。**如果不跟着 `User` 切**（比如按阅读编号随便切），那北京用户 Alice 的资料在 `DBMS1`，她的 100 条阅读记录却一半在 `DBMS1`、一半在 `DBMS2`，每次把两张表拼起来查（数据库里用符号 **`⋈`** 表示 **JOIN 连接**，如 `User ⋈ Read`）就必须跨网线把几十万行数据搬来搬去，查询会慢几十倍！
   **我们的做法**：导入和写入每条阅读记录时，先查出这个 `uid` 在 `User` 表里属于北京还是香港——北京用户的 565,705 条阅读全放 `DBMS1`，香港用户的 434,295 条阅读全放 `DBMS2`。这种「自己不带分类列，但严格跟着另一张主表位置切分」就叫**派生水平分片**（`Be-Read` 同样没有 `category` 列，严格跟着 `Article` 切分）。这样人和他的阅读永远住在同一台机器上，关联查询 100% 本地完成！
3. **什么是「双副本（×2）」？（`Article` 科学类 & `Be-Read` 科学类）**
   `Article` 按类别 `category` 切成 2 片：5,500 篇科技文章（`technology`）只在 `DBMS2` 存一份；而 **4,500 篇科学文章（`science`）同时在 `DBMS1` 和 `DBMS2` 各存一模一样的一份**（`Be-Read` 的科学类统计也同步双副本存放）。这样两台主机本地都有「当地用户 + 当地阅读 + 全部科学文章」，查科学类三表连接时各自在本地算完就行，性能直接飙升上千倍！

> **算一下账：为什么总说我们管理着「11 个逻辑分片」？**  
> 把 5 张表切出来的片数加起来正好是 **11 个逻辑分片**：`User` 2 片（`user_beijing`, `user_hongkong`）+ `user_read` 2 片（`read_beijing`, `read_hongkong`）+ `Article` 2 片（`article_science` 双副本, `article_technology`）+ `Be-Read` 2 片（`beread_science` 双副本, `beread_technology`）+ `Popular-Rank` 3 片（`popular_daily`, `popular_weekly`, `popular_monthly`）= **11 个分片**！协调器的 SQLite 持久化目录里实时维护着这 11 个分片的最新归属节点。

我们使用课程数据生成脚本并固定随机种子 **Seed 42**（固定随机数起点，保证每次生成完全一致的 102 万条数据，方便复现核验）。批量导入这 102 万行数据时，普通做法是每 2,000 行拼成一条批量 `INSERT` 语句去执行，但 MySQL 仍要反复解析海量 SQL 文本并做约束校验（耗时 23.02 秒）；我们改用 MySQL 原生并行 **`LOAD DATA LOCAL INFILE`**——先流式切出每台分片的 `.tsv` 制表符文件，导入期间临时关闭唯一/外键重复校验，两台主机并行把文件流直灌进数据表，绕过 SQL 解析瓶颈，总计仅用 **18.22 秒**（比 2,000 行批量写入快 **1.26 倍**，省时 21%）。导入后立刻校验：`User ⋈ Read` 跨站连接精确返回 **1,000,000 行**（零丢失、零重复）；`Article` 虽然在两台机器硬盘上物理存了 `4,500 + 10,000 = 14,500` 行，但系统自动去重精确返回逻辑总数 **10,000 篇**。

![图 4：Seed 42 全量数据在 DBMS1 与 DBMS2 的实际比例分布与完整性校验结果](slides_assets/v4/zh/diag_s05.png)
*图 4：Seed 42 全量数据在 DBMS1 与 DBMS2 的实际比例分布与完整性校验结果*

### 2.2 查询优化器与 Redis 7 缓存：Q4 到底是什么？为什么能快 1,030 倍？

先把最容易让人一头雾水的代号讲透：**答辩里反复提到的「Q4」到底是什么？**  
为了科学评测分布式查询优化器，我们在基准测试集里设计了 6 条由浅入深的标准 SQL（编号 `Q1` 到 `Q6`）。其中 **Q4** 是最考验跨机三表连接能力的核心查询，真实 SQL 如下：

```sql
SELECT u.uid, u.name, a.aid, a.title, a.category, r.id AS read_id
FROM user u
JOIN user_read r ON u.uid = r.uid
JOIN article a ON r.aid = a.aid
WHERE a.category = 'science' AND r.agreeOrNot = 1
ORDER BY read_id LIMIT 20
```

**用大白话翻译 Q4**：把「用户表 `user` + 阅读记录表 `user_read` + 文章表 `article`」三张表按编号拼在一起，找出全站**所有「读了科学类文章（`category='science'`）并且点了赞（`agreeOrNot=1`）」的记录**，按阅读编号 `read_id` 从小到大排好序，只取最前面的 **20 条（`LIMIT 20`）**。

用户只管像用单机数据库一样把 SQL 发给协调器。协调器先用 **`sqlglot`**（一个 SQL 解析工具库）把英文 SQL 拆成结构化的**抽象语法树（AST）**——就像给句子画主谓宾结构图一样看懂你要查哪张表、筛哪个地区、怎么排序——然后自动施加四层优化：

- **① 分片裁剪（Partition Pruning）**：
  **问题是什么**：如果不做裁剪，哪怕只想找北京用户，协调器也要把查询广播给全部数据库节点，白白浪费跨机网络往返和磁盘扫描，整体延迟还会被最慢的远端机器拖死。
  **我们怎么解决**：看到 `WHERE region = 'Beijing'`（甚至按 `uid` 或 `aid` 精确点查时通过内存路由表反查归属），协调器一看目录就知道目标只在 `DBMS1`，压根不去打扰 `DBMS2`。
- **② 副本去重（Replica Deduplication）**：
  **问题是什么**：4,500 篇科学文章在 `DBMS1` 和 `DBMS2` 各存了一份，如果不做去重直接把两台的 `COUNT(*)` 相加（`4,500 + 10,000`），系统就会把科学文章数两遍，静默返回错误的 **`14,500`**（查文章列表更会把每篇科学文章吐出两遍）。
  **我们怎么解决（两层防线）**：正常情况下用贪心集合覆盖算法挑出刚好覆盖全部 1 万篇且不重叠的最小节点组（2 节点只查自带全量的 `DBMS2`；扩容 `DBMS3` 后查 1 个科学副本 + `DBMS3`）；即便在对比测试里把裁剪和下推全关了，协调器拉回数据后仍会按文章主键 `aid` 去重再计数，确保永远精确返回 **`10,000`**。
- **③ 两阶段加权聚合下推 + 精确分页/去重（为什么不能乱下推 `OFFSET` 和 `DISTINCT`？）**：
  **什么是「下推（Pushdown）」**：把筛选、分组、计数、排序这些计算直接发给数据所在的 MySQL 本地算完，只传几个汇总数字回来，不把几十万原始行拉回协调器。
  **聚合问题与解法**：算跨分片平均值 `AVG` 时，如果两台库各自算完平均分直接相加除以二会算错（例如北京 90 人均分 100、香港 10 人均分 0，总均分是 90 而不是 50）；因此 `_exec_distributed_aggregation` 让各分片返回局部总和 `SUM` 和非空个数 `COUNT`，协调器用「总和 ÷ 总个数」算精确全局均值（`GROUP BY` 同样下推局部汇总再全局合并）。
  **`OFFSET/LIMIT` 与 `DISTINCT` 为什么会切偏（看个数字反例就懂！）**：假设主机 1 存编号 `[1, 3, 5, 7]`，主机 2 存 `[2, 4, 6, 8]`，全站排好序是 `[1, 2, 3, 4, 5, 6, 7, 8]`，要查第 2 页「跳过前 2 条取 2 条」（`OFFSET 2 LIMIT 2`），正确答案必须是 **`[3, 4]`**。但如果你直接把 `OFFSET 2 LIMIT 2` 下推给两台库，主机 1 扔掉 `1, 3` 返回 `[5, 7]`，主机 2 扔掉 `2, 4` 返回 `[6, 8]`——正确答案 `3` 和 `4` 在传回协调器前就被双双丢掉了！同样，北京和香港用户可能都读了 `aid=7`，单机 `DISTINCT`（去重）挡不住跨机器重复。因此我们的 `_scatter_sql` 一旦发现 SQL 含 `OFFSET` 或 `DISTINCT`，就**剥离分片 SQL 里的 `LIMIT/OFFSET`**（保留单机 `DISTINCT` 压掉本机重复），汇总到协调器做完全局去重、全局排序后再精确切片；只有既没 `OFFSET` 又没 `DISTINCT` 的纯 `LIMIT k` 才会直接下推（因为全站前 `k` 名必然落在两地各自的前 `k` 名里）。
- **④ 副本感知的本地三表连接下推（Q4 从 7.40 秒降到 7.18 毫秒的秘密！）**：
  我们在**全程关闭 Redis 缓存**、热身后交替跑 10 轮且逐轮校验 20 行有序结果一字不差的公平条件下对比两种方案：
  • **混合方案（Hybrid）为什么花了 7.40 秒？** 协调器本来有一招叫**「`IN` 列表半连接」**（先把满足条件的文章 ID 查出来，只传编号拼成 `WHERE r.aid IN (...)` 发给阅读表预筛，不用传整行文章）。但如果把 4,500 甚至 1 万个 ID 全塞进 `IN (...)`，SQL 语句会长达几十 KB，把 MySQL 语法解析和优化器估算拖垮、甚至放弃索引退化成全表扫描，所以代码设了 **`≤ 1,000` 个 ID** 的安全上限。Q4 命中的全部科学文章有 **4,500 篇**超过上限，混合方案只能退回到在 Python 里做**哈希连接（Hash Join）**——把 4,500 篇文章按 `aid` 建成 Python 字典一步查表（避免 25.9 万 × 4,500 ≈ 11.6 亿次笨循环）。但慢的根本原因不是查字典，而是为了能在 Python 拼表排序，必须**跨网拉回约 25.9 万条点赞记录并在 Python 内存里组装全量排序**，中位数耗时 **7,404.08 ms（7.40 秒）**！
  • **本地三表下推（Co-located）为什么只要 7.18 毫秒？** 它利用两台主机本地都有全部科学文章双副本的优势，把整条三表连接 + `ORDER BY read_id LIMIT 20` 直接下推给两台 MySQL 本地执行，每台最多只回传 **20 行**，协调器把最多 40 行合并挑前 20 条，延迟暴降到 **7.18 ms**——实测加速 **1,030.7 倍**！（12 月 23 日 PR #2 合并后复测 `7,259.62 ms` vs `7.05 ms` = **1,029.4 倍**。）

![图 5：关闭 Redis 后的 Q4 公平对照实测——混合方案（~25.9 万行回传）7.40 s vs 本地三表下推（每站 ≤20 行）7.18 ms](slides_assets/v4/zh/diag_s07_mini.png)
*图 5：关闭 Redis 后的 Q4 公平对照实测——混合方案（~25.9 万行回传）7.40 s vs 本地三表下推（每站 ≤20 行）7.18 ms*

**Redis 7 缓存的三道防线（峰值吞吐 721.9 QPS，防脏读、防投毒、防抖动）**：  
这里的 **`QPS`**（Queries Per Second）指每秒能处理多少条查询。开启 Redis 7 后，混合负载峰值吞吐量直接涨 **50%**（`481.3 → 721.9 QPS`），缓存命中的 SQL（Q1–Q6）只需 `0.50–1.15 ms`，Top-5 低至 `0.19–0.36 ms`。光快不够，我们还解决了缓存最经典的三个坑：

- **防线 1：`O(1)` 表版本号即时失效**——**问题是什么**：传统缓存要么设固定过期时间（`TTL`，过期前一直读旧数据），要么改表时把缓存里成千上万条键名全扫出来删掉（有 N 条就扫 N 步，叫 **`O(N)`**，越积越慢）。**怎么解决**：给每张表记一个整数版本号并拼进缓存键里；哪张表提交了修改，只需把对应版本号加 1（固定一步操作，耗时 **`O(1)`** 瞬间完成），新查询拼出新键名就自动绕过所有旧缓存。
- **防线 2：用 `OperationGate` 堵死「并发缓存投毒（Cache Poisoning Race）」**——**问题是什么（看真实出错时序！）**：假设读请求 A 查文章（当前版本 `v5`），缓存没命中去 MySQL 读到**旧标题 `"V1"`**；还没来得及塞回 Redis，写请求 B 提交了**新标题 `"V2"`**并把 Redis 版本号升成 `v6`；接着慢吞吞的读 A 执行写入缓存，它读到当前最新版本已是 `v6`，结果把过期的旧标题 **`"V1"` 写进了 `v6` 的缓存键下**！接下来 300 秒内所有新用户都会从 `v6` 读到脏数据 `"V1"`！**怎么解决**：读请求从查缓存、查 MySQL 到回填缓存全程持读锁 `OperationGate(write=False)`，写请求从改 MySQL 到升版本号全程持排他写锁 `OperationGate(write=True)`，两者绝不交错，彻底消灭投毒竞态。
- **防线 3：`UUID epoch` 前缀令牌防 Redis 短暂抖动**——**问题是什么**：万一写事务已经在 MySQL 提交成功，但在给 Redis 升版本号那一瞬间 **Redis 短暂失联/报错**，版本号没升上去；几秒后 Redis 恢复，旧缓存还躺在旧版本号下，后续读就会读到写之前的脏数据！**怎么解决**：协调器启动时在内存生成一串随机令牌 `epoch` 拼在每个 Redis 键最前面（`ddb:{epoch}:...`）；一旦 `invalidate_tables()` 捕获任何 Redis 异常，协调器立刻把内存里的 `epoch` 换成全新随机 UUID，从此所有新请求只认新前缀，Redis 里残留的一切旧键瞬间作废。

### 2.3 跨站点写原子性：MySQL XA 两阶段提交（2PC）与 Be-Read 实时同步

**问题是什么？为什么不能先在 `DBMS1` 提交、再去 `DBMS2` 提交？**  
因为科学类文章和科学类 `Be-Read` 统计在主机 1（`DBMS1`）和主机 2（`DBMS2`）各存一份。如果简单粗暴地先让 `DBMS1` 直接提交生效，紧接着网络断了或者 `DBMS2` 报错（比如主键冲突、磁盘满），此时 `DBMS1` 的改动已经覆水难收、撤不回来了，两台机器的数据就会**永久分裂对不上**！  
我们需要的是**原子性（Atomicity）**：要么两台机器都改成功，要么两边都彻底撤销不改。为此我们在 `coordinator/transactions.py` 实现了标准的 **MySQL XA 两阶段提交（2PC）**，每一步都是为了堵住一个具体的崩溃漏洞：

![图 6：MySQL XA 两阶段提交核心协议流（OperationGate → XA PREPARE → SQLite 持久化决策点 → XA COMMIT + 缓存失效）](slides_assets/v4/zh/diag_s08_mini.png)
*图 6：MySQL XA 两阶段提交核心协议流（OperationGate → XA PREPARE → SQLite 持久化决策点 → XA COMMIT + 缓存失效）*

1. **第 0 步：`OperationGate` 全局读写门**——读可以多条并发，但写事务、全量重建、分片搬家和主备切换拿排他写锁排队串行，杜绝并发写打架、死锁以及缓存投毒。
2. **第 1 步：事前在 SQLite 账本记 `'pending'`（`commit=false`）**——在通知两台 MySQL 开始 `XA START` 之前，先在本地持久化 SQLite 日志卷里登记「这笔跨机事务开始干活了，但还没批准提交」，同时记下每个参与库独一无二的身份码 **`@@server_uuid`**。
3. **第 2 步：第一阶段 `XA PREPARE`（落盘锁定 + 写回执表 `ddb_xa_receipt`）**——协调器给 `DBMS1` 和 `DBMS2` 分别开一个 XA 分支，执行业务 SQL 并顺带往每台库的回执表 `ddb_xa_receipt` 插入一条以事务号为身份证的凭证行（和业务数据同生共死），然后调用 `XA PREPARE`。
   • **为什么要开启 MySQL「双 1 持久化」？** MySQL 内部有**两本不同用途的日志**：**InnoDB 重做日志（redo log）**负责**本机**断电重启不丢已写数据；**二进制日志（binlog）**记录所有变更流水，负责**把主库改动同步给对端热备库**。如果只开内存缓冲（不是双 1）：`innodb_flush_log_at_trx_commit ≠ 1` 时，MySQL 刚回答「准备好了」就断电，重启后准备分支凭空消失，另一台库却提交了→双副本分裂！`sync_binlog ≠ 1` 时，本机落盘了但 binlog 没刷盘就断电→重启后主库有这条记录、对端热备库永远收不到→主备脱节！因此我们 5 台 MySQL 全部开启最严格双 1（`innodb_flush_log_at_trx_commit=1` + `sync_binlog=1`），每步真正落进物理硬盘才算完。
4. **第 3 步：持久化决策点（SQLite `PRAGMA synchronous=FULL`）与精准崩溃恢复**——只有两台 MySQL 都确认 `PREPARE` 成功，协调器才把 SQLite 账本里的状态强制刷盘更新为 `commit=true`（如果 SQLite 不强制刷盘，发出提交命令后断电重启会误以为是 `commit=false` 而去回滚另一台，造成一边提交一边回滚！）。
   • **崩溃后怎么分清哪边交了哪边没交？为什么必须同时核对 `@@server_uuid`、`XA RECOVER` 和 `ddb_xa_receipt`？**
     ① **为什么核对 `@@server_uuid`**：防止协调器宕机期间目标端点被换成了备库或其他机器，绝不把发给老主库的提交指令错发到新机器上。
     ② **为什么必须写 `ddb_xa_receipt` 回执表**：假设 `commit=true` 落盘后发出 `XA COMMIT` 时断电，重启后去查 `DBMS2` 的 `XA RECOVER`（查看还有哪些卡在半路的准备态事务），结果返回**空**——此时单看 `XA RECOVER` 根本分不清两种截然相反的情况：「A. `DBMS2` 其实已经提交成功，只是回信丢了」vs「B. `DBMS2` 异常丢失或被人工回滚了分支」！有了同事务写入的 `ddb_xa_receipt` 铁证，查一下回执行在不在，就能 100% 确证！
     ③ **什么是「2PC 阻塞特性」**：万一 `commit=true` 落盘后某台参与库彻底失联无法对账，此时放行对外读写会让用户看到两边不一致的分裂数据；因此协调器主动锁停全部读写（`/api/health` 返回 `HTTP 503`），宁可暂时停服也不乱猜，直到失联库恢复完成对账再自动解锁。
5. **第 4 步：第二阶段 `XA COMMIT` + 缓存失效**——通知两台 MySQL 正式对外提交生效，并 `O(1)` 递增对应表的 Redis 版本号。

**`Be-Read` 统计表如何保持实时一致？** 每当新增、修改或删除一条 `user_read` 阅读记录时，协调器在**同一个 XA 事务内部**调用 `refresh_articles()`：跨分片扫描这篇文章当前的全部阅读记录，重新精确汇总它的阅读/点赞/评论/分享**次数**、对应**用户 ID 列表**以及最新时间戳，再用 `REPLACE INTO be_read` 原子写回它所属的所有分片（若是科学文章则双站同步更新）。  
**开启严格双 1 落盘后的真实写入延迟**：单站点插入用户 **`17.3 ms`**；双站点插入阅读并同步刷新双端 `Be-Read` **`44.4 ms`**；双站点插入科学文章 **`47.6 ms`**；从 100 万条阅读记录里用单一 XA 事务全量重建整张 `Be-Read` 表耗时 **`2.34 秒`**（双站精确对齐 4,500 / 10,000 行）。

### 2.4 非结构化媒体：100% HDFS SHA-256 核验与 Top-5 流式播放

所有 **30,496 个媒体文件**（10,000 篇 `.txt` 正文 + 19,987 张 `.jpg` 图片 + 509 段 `.flv` 视频）全部存储在跨主机的 **Hadoop HDFS 3.3.6** 中。单份文件总大小（逻辑总量）是 **`15.57 GiB`**（约 `16.72 GB`）；在主机 1（DN1）和主机 2（DN2）开启双副本（`RF=2`）外加块校验元数据后，双机物理占用 **`31.53 GiB`**，全部块完好无损——**0 缺失块、0 欠副本**（所谓「欠副本」就是本该存 2 份却只存了 1 份的异常块）。

![图 7：30,496 个媒体文件全量 SHA-256 核验零失败，双副本物理占用 31.53 GiB（0 缺失块）](slides_assets/v4/zh/diag_s09_mini.png)
*图 7：30,496 个媒体文件全量 SHA-256 核验零失败，双副本物理占用 31.53 GiB（0 缺失块）*

- **堵死「偷偷读本地硬盘」的作弊漏洞**：生产环境强制把 `DDB_ALLOW_LOCAL_MEDIA` 设为 `0`——只要 HDFS 里缺任何一个文件，接口直接报 `HTTP 404`（找不到），绝不悄悄回退读本地磁盘。同时我们写了独立审计脚本 `scripts/media_audit.py`，绕过应用代理直连 **WebHDFS**（通过标准 HTTP 读写 HDFS 的接口），逐个给全部 30,496 个文件计算 **`SHA-256` 数字指纹**（把整个文件内容算成一串独一无二的 64 位摘要，改一个字节指纹就全变），与原始数据集逐一核对，**30,496 / 30,496（100%）零失败匹配**！
- **Top-5 路由与 WebHDFS `HTTP 307` 直连（冷查 `16.6–32.1 ms`）**：查日榜时，`Popular-Rank` 榜单查找严格路由到 **`DBMS1`**（117 期），查周榜（17 期）和月榜（5 期）严格路由到 **`DBMS2`**；拿到前 5 篇 `aid` 后再去各自所属分片（日榜若含科技文章则同时查 `DBMS1` 和 `DBMS2`）关联 `Be-Read` 和 `Article` 表。
  **为什么 WebHDFS 要走 `HTTP 307` 重定向？** 如果让所有大图片和大视频都从唯一的总目录管家 NameNode 中转，NameNode 的网卡和内存会瞬间堵死，失去分布式吞吐优势。因此协调器先问 NameNode 拿到 `HTTP 307` 跳转地址，直接连对应的 DataNode（DN1 或 DN2）拉字节——整个 **`/api/analytics/popular/top5`** 接口（DB 关联 + 拉回 5 篇 `.txt` 正文预览）冷查仅需 **`16.6–32.1 ms`**（开启 Redis 缓存后 **`0.19–0.36 ms`**）。
- **高清图片与老式 `.flv` 视频的无损浏览器流式播放（`ffmpeg` + `HTTP 206`）**：前端拿到媒体 URL 后，通过 **`/api/media/article/{aid}/{filename}`** 单独加载图片和视频（正文和图片响应头标示 `X-Storage-Source: hdfs`）。
  • **为什么要 `ffmpeg -c copy -movflags +faststart`？** 视频分「里面的画音编码（H.264/AAC）」和「外面的包装壳（`.flv`/`.mp4`）」，现代浏览器其实认识里面的编码，只是拒绝老式 `.flv` 外壳。如果做普通重新转码会逐帧重压、耗光 CPU 且降画质；而且普通 MP4 把播放索引（`moov`）放在文件**最末尾**，浏览器必须把整段视频 100% 下完才能播第一帧！我们的 `-c copy` 不重编码、毫秒级无损换上 MP4 壳，`-movflags +faststart` 把索引搬到文件最开头实现秒开，并按内容 SHA-256 缓存在 `/tmp/ddb_mp4_cache`。
  • **为什么要用 `HTTP 206` 字节范围传输？** 普通 `HTTP 200` 必须从头下到尾，观众无法点击进度条快进拖动；`HTTP 206` 按浏览器请求的字节区间只发观众当前看到的那一小段，支持秒级拖拽，响应头标示 `X-Storage-Source: hdfs->mp4_copy`。

### 2.5 跨主机高可用（A1）：真把主库停掉，2.21 秒怎么自动恢复？什么是「脑裂」和「历史分叉」？

MySQL 8.0 的 **GTID（Global Transaction Identifier，全局事务编号）** 会给主库上每一笔提交分配带服务器身份的全球唯一递增流水号。主机 1 的 `DBMS1` 和主机 2 的 `DBMS1-Standby` 之间持续运行**异步 GTID 复制**（主库提交完立刻回复用户，后台异步把变更日志发给对端备库追平，正常延迟 `0 秒`）。协调器后台有一个**心跳（Heartbeat）线程**，每隔 1.5 秒轻轻敲门检查每台 MySQL「是否还活着」。

![图 8：真实执行 docker stop ddb-dbms1 停掉主机 1 主库后的端到端自动故障切换与安全回切时间线](slides_assets/v4/zh/diag_s10_mini.png)
*图 8：真实执行 docker stop ddb-dbms1 停掉主机 1 主库后的端到端自动故障切换与安全回切时间线*

为了检验真实容错，我们在外部直接执行 `docker stop ddb-dbms1` 强行杀掉主机 1 的主库容器，由独立脚本 `scripts/observe_ha.py` 计时，系统完整走完以下 4 步：

1. **自动故障检测（`1.54 s`）**：从**第 1 次心跳失联**开始计时，等待一个 1.5 秒周期发生第 2 次失联，再额外做一次物理连通性复核确认真的连不上，耗时 `1,536.26 ms` 后自动触发切主。
2. **未决 XA 安全检查 + 极速升主（`24.83 ms`）**：
   • **问题是什么？** 假如主库刚做完跨站科学文章写入的第一阶段 `XA PREPARE`（但还没做第二阶段 `XA COMMIT`），这笔「卡在半路、锁着数据行」的准备态事务会被同步进备库；如果此时盲目把备库升主，① 备库上这笔半成品事务会一直占着行锁卡死业务；② 协调器崩溃恢复绑死的是老主库的 `@@server_uuid`，它绝不会把老主库的决策错发给换了身份的新主库，从而造成**跨站事务状态分裂与孤立准备态分支**。
   • **我们怎么解决**：升主前先停备库接收线程、把已收到的日志全部应用完，再在备库上执行 **`XA RECOVER`**——只要发现哪怕 1 条未决准备态 XA 事务，**立刻中止自动升主**交人工对账；确认清空后才解除只读（`super_read_only=OFF, read_only=OFF`），24.83 ms 完成升主！
3. **业务恢复读通（端到端总计 `2.21 s`）**：从客户端第一次读报错，到在主机 2 上成功读回全部 **5,957 位北京用户**，端到端耗时 **2.21 秒**！期间我们还在升主后的备库直接写入一条测试账号（叫**探针数据**），验证新主库可正常写入。
4. **两步 GTID 防分叉回切（`1.19 s`）——什么是「历史分叉」？看个编号例子立刻秒懂！**
   • **是什么 & 问题是什么**：假设老主库的流水号前缀叫 `AAA`，备库前缀叫 `BBB`。故障前两边都同步到了 `AAA:1-100`；备库升主顶班后新写了 3 笔，备库历史变成 `{AAA:1-100, BBB:1-3}`。如果老主库重启回来还是 `{AAA:1-100}`，它完全包含在备库历史里（无分叉）。但假如老主库断电前那一毫秒刚提交了 **`AAA:101`** 却还没来得及传给备库就断电了，那老主库历史是 `{AAA:1-101}`、备库是 `{AAA:1-100, BBB:1-3}`——两边从第 100 笔之后走出两条互不包含的岔路，这就叫**历史分叉（Diverged History）**！如果不检查直接强行同步切回，两头冲突写入要么把复制卡死、要么悄悄覆盖丢数据。
   • **我们怎么解决（两步安全锁）**：① **第一步先查分叉**——执行 `GTID_SUBSET(老主库, 备库)`，只有返回 `1`（证明老主库没有任何备库没见过的分叉提交）才允许继续，否则**立刻中止回切报错**，绝不静默覆盖；② **第二步再追平**——让老主库临时反向连向升主备库拉取 `BBB:1-3`，并用 **`WAIT_FOR_EXECUTED_GTID_SET`** 阻塞等待 100% 追平（15 秒超时则保持原路由不动），确认全追平后才把流量切回老主库并重挂备库（1.19 秒）。

> **彻底讲透最常被追问的三大核心概念：① 什么是「脑裂」；② 为什么 Paxos 至少要 3 台机；③ 异步 GTID 与模拟切换的区别**  
> **① 什么是「脑裂（Split-Brain）」？（注意它和上面 `XA RECOVER` 防的是两件不同的事！）**  
> • **是什么**：主库和备库在同一时间**都以为「我才是唯一可写主库」**，各自独立接收客户端写入，就像一个人的大脑裂成两半、左手右手各记一本互不通气的账。  
> • **问题是什么**：假设主机 1 和主机 2 之间**网线断了（网络分区）**，其实主机 1 的老主库 `DBMS1` 根本没死，只是连不上了。如果此时主机 2 把备库升成可写主库，同时还有人继续往活着的老 `DBMS1` 里写数据，两台机器立刻产生两套互相打架的账本，网络恢复后谁覆盖谁都会丢数据！  
> • **我们怎么解决（及 2 台物理机的诚实边界）**：在本系统里，全部流量只经过主机 1 的唯一协调器，切主在 `OperationGate` 内原子切换路由，正常容器停机（`docker stop`）绝不会发生双写；万一外部异常导致老主库多出分叉提交，回切前的 `GTID_SUBSET` 也会立刻拦截。但我们也诚实说明边界：若发生极端网络分区且有外部客户端直连老主库，单靠 2 台主机无法自动防脑裂，生产级方案需要 3 节点共识投票或外部硬件断电隔离（Fencing / STONITH）。  
> **② 为什么自动防脑裂的 Paxos / Raft 至少需要 3 台物理机（2 台为什么不行）？**  
> • 多数派规则要求「超过半数投票同意才能当主」。**3 台机（A/B/C）**过半只需 **2 票**——A 断网后，B+C 凑齐 2 票合法选主继续干活，孤立的 A 只有 1 票自动拒绝写入，天然防脑裂；而 **2 台机**过半必须 **2 票全票**——一旦网线断了，两边各自只有 1 票，要么两边全停写（没有高可用），要么允许 1 票当主（直接脑裂）！  
> **③ 异步 GTID 权衡与模拟切换区分**：  
> • **半同步复制（Semi-Sync）**要求主库每次提交必须等对端备库收到 binlog 回信才回复用户（能大幅减少丢数据，但每次提交和 XA 每阶段都多付一次跨机网络往返 `RTT`）。我们采用异步 GTID 换取日常低延迟，代价是主库骤停前几毫秒内尚未传到备库的最新提交存在丢失风险（行业叫 **`RPO > 0`**，RPO 即故障允许丢失的数据时间窗口）。  
> • **视频模拟 vs 真实停机**：视频里点击界面红色按钮看到的 `28.1 ms`（结尾卡片 `Sim 39 ms`）是**界面模拟升主**（不关 MySQL、跳过心跳检测）；而真正的 `docker stop` 容器停机端到端恢复是 **`2.21 s`**。

### 2.6 弹性扩缩容（A2·A3）与真正的跨物理机迁移（A4）

**问题是什么？为什么很多人的分片搬家程序会把新数据误删掉？**  
看一个真实的并发翻车场景：假设系统正在把 `DBMS2` 里的 5,500 篇科技文章搬去 `DBMS3`——① 先把这 5,500 篇复制过去；② 就在搬到一半的瞬间，有用户往 `DBMS2` 新发了**第 5,501 篇**科技文章；③ 复制完后如果代码图省事，在 `DBMS2` 执行宽泛条件删 `DELETE FROM article WHERE category='technology'`，就会把根本没搬过去的第 5,501 篇一锅端误删，数据永久人间蒸发！

![图 9：分片级弹性扩缩容（DBMS2 ↔ DBMS3，11,022 行）与跨物理机用户+阅读原子迁移（qjh000 → qjh002，49.0 ms）](slides_assets/v4/zh/diag_s11_mini.png)
*图 9：分片级弹性扩缩容（DBMS2 ↔ DBMS3，11,022 行）与跨物理机用户+阅读原子迁移（qjh000 → qjh002，49.0 ms）*

- **分片级在线扩缩容（`+DBMS3` 900.8 ms / `-DBMS3` 优雅排空 1,007.9 ms）——我们的 4 层防丢防线**：
  在主机 2（`qjh002`）上把 `DBMS2` 的 4 个分片共 **11,022 行**搬到 `DBMS3`：包括**成对绑定**的科技文章 `article_technology`（5,500 行）与科技统计 `beread_technology`（5,500 行，必须成对搬迁，否则查科技类 `Article ⋈ Be-Read` 会被迫跨节点搬数据），外加周榜 `popular_weekly`（17 行）和月榜 `popular_monthly`（5 行）。
  我们用 4 道铁闸彻底堵死误删和丢失：① `OperationGate(write=True)` 排空在途请求并让新请求短暂排队（不到 1 秒）；② 在单一 XA 事务里用 `SELECT ... FOR UPDATE` 锁住源行，按 1,000 行分批执行严格 `INSERT`（不用 `REPLACE`，防止意外覆盖目标库冲突主键）；③ 从目标库把刚写入的批次**整行回读、逐列比对**确认一字不差（比只核对主键存在更严！）；④ 只执行 **`DELETE FROM table WHERE pk IN (核验通过的精确主键列表)`** 并校验删除行数 `rowcount == len(keys)`，绝不做宽泛条件删，最后原子持久化更新 SQLite 分片目录卷！
  实测扩容后立刻重启协调器，它从 SQLite 卷恢复 3 节点拓扑，查 `article COUNT(*)` 依然精确返回 **10,000**！点击 `-DBMS3` 执行**优雅排空**（先停新流量、等在途请求做完、把全部 11,022 行安全搬回 `DBMS2` 再下线）仅需 **`1,007.9 ms`**。
- **真正的跨物理机数据迁移（`DC1 qjh000 → DC2 qjh002`，`49.0 ms`）**：
  **如果不连带搬走阅读记录会怎样？** 因为 `User ⋈ Read` 总是假定「人和他的阅读记录在同一台库」而在本地连接，如果只把北京用户搬去了主机 2，却把他的历史阅读留在主机 1（叫**孤立阅读**），以后查这位用户的阅读关联记录会直接返回 **0 行**，历史记录逻辑上凭空消失！
  **我们的做法**：执行带 `WHERE` 条件的 `UPDATE user SET region = 'Hong Kong' WHERE uid = '...'` 时，协调器在单一 XA 事务内把这位用户本人以及他在 `user_read` 表里的全部派生阅读记录一起原子搬到主机 2，既无孤立阅读，也防止搬到一半断电造成「两边都没了」或「主键重复」。

### 2.7 自动化测试与双物理机可复现记录

- **本地 36 项自动化单元测试（`0.35 秒` 全通过）**：用轻量级内存 SQLite 数据库和专门模拟 MySQL XA、GTID、WebHDFS 行为的**协议模拟桩（测试替身）**，自动校验分片裁剪、关裁剪去重、`DISTINCT`、`OFFSET/LIMIT` 分页、XA 崩溃恢复和备库升主保护。**为什么非要协议模拟桩？** 因为在真机上几乎不可能精准在「XA 决策落盘后、第二台库提交前」那一毫秒拔电源，而测试替身可以 0.35 秒确定性复现这些极端崩溃现场，且每次改代码都能秒级**防回归**（确保新改动没把旧功能改坏）。
- **两份完整双物理机真机实测原始快照**：12 月 22 日全套加固基线快照（[verified_revision_results.json](report/verified_revision_results.json)）+ 12 月 23 日合并最后一批 SQL 修复后的复测原始记录（[post_pr2_verification_2026_12_23.json](report/post_pr2_verification_2026_12_23.json)，包含 **`smoke_test.py` 冒烟检查**——把全链路核心增删改查快速通跑一遍确认通电无故障——以及 `check_replicas.py` 双副本一致性核对和 10 轮交替 `compare_q4.py` 全部原始采样值 `1,029.4×`）。

---

## 第三章：9 分钟双人答辩实操讲稿（含逐页中文意译、动作提示与术语小贴士）

9 分钟双人联合答辩方案（实测约 8 分 45 秒，预留 15 秒缓冲，严格不超过 9 分钟）。Liam 主讲第 1–6 页（3 分 00 秒），Pablo 主讲第 7–11 页（3 分 05 秒），随后在第 12 页播放 2 分 27 秒无声英文演示视频：Liam 解说 00:00–01:13（73 秒），Pablo 接手解说 01:13–02:27（74 秒）。两人发言时长近乎 50/50 均分（Liam 4 分 13 秒，Pablo 4 分 19 秒）。以下英文讲稿与两版 PPT 演讲者备注完全一致。

第 6–11 页已直接内嵌 **1.5× 速自动循环的实机演示 GIF 动图**；第 12 页保留完整 **02:27 无声英文演示视频**（在 PowerPoint 放映模式下点击离线播放，备用文件：[demo_walkthrough_en.mp4](demo_walkthrough_en.mp4)）。问答阶段停留在第 12 页即可。下表中的 **`WPM`** 指每分钟讲的英文词数（Words Per Minute），日常从容演讲一般在 110–130 WPM 之间。

| 阶段 | 主讲人 | 时间窗口 | 时长 | 语速参考（WPM = 每分钟英文词数） |
|---|---|---|---|---|
| 第 1–6 页（封面、三通路、双机架构、五表分片、批量导入、实时监控动图） | **Ziwei Yuan (Liam)** | `00:00–03:00` | 3 分 00 秒 | ~119 WPM（从容自然） |
| 第 7–11 页（查询优化/Q4、XA 2PC、HDFS/Top-5、高可用、扩缩容——均含实机动图） | **Pablo Biedma** | `03:00–06:05` | 3 分 05 秒 | ~123 WPM（紧凑清晰） |
| 第 12 页完整视频上半场（监控、SQL 裁剪/连接、Be-Read、日榜与视频） | **Ziwei Yuan (Liam)** | 视频 `00:00–01:13` | 1 分 13 秒 | ~93 WPM（留有余量） |
| 第 12 页完整视频下半场（周/月榜、XA 写与迁区、主备切换、DBMS3 扩缩容） | **Pablo Biedma** | 视频 `01:13–02:27` | 1 分 14 秒 | ~105 WPM（留有余量） |
| **合计（含约 15 秒切页与启动视频缓冲）** | **50/50 均分** | **约 08:45** | **留 1 分钟+ 现场缓冲** | **稳稳控制在 10 分钟内** |

## Liam   /   上半场主讲稿（Slides 1–6 · 00:00–03:00）

从第 1 页封面开始，放轻松、照着自然语速讲；第 6 页最后一句微笑交棒给 Pablo 并翻到第 7 页。

### 00:00–00:20   1. A Distributed Database for Article Readership（面向跨地域文章阅读的分布式数据库系统）

Hello everyone. I'm Liam, and this is Pablo. We built a two-host distributed database for cross-region article readership. I will cover our architecture, sharding, bulk load, and monitor, and Pablo will cover query optimization, XA transactions, media, failover, and scaling.

- **这句话你在讲什么（中文意译）**：大家好，我是 Liam，旁边是我的队友 Pablo。我们搭建了一套跑在两台服务器上的分布式数据库，用来支撑跨地区的文章阅读平台。前半段我来讲整体架构、数据怎么切分存放、怎么批量导入以及实时监控；后半段由 Pablo 来讲查询加速、跨机事务、媒体存储、故障切换和弹性扩容。
- **现场动作与视线**：面带微笑、语速放慢（约 20 秒）。说到 Pablo 时自然抬手示意一下队友。封面非常干净，不用指屏幕上的文字。
- **本页术语秒懂**：**two-host distributed database**：双主机分布式数据库（一套数据库同时跑在两台独立的 Linux 物理服务器上，对外像一台统一数据库一样工作）。
- **本页术语秒懂**：**sharding**：分片（把一张大表按规则切成几块，分别存到不同的数据库服务器上）。
- **本页术语秒懂**：**XA transactions**：跨库原子事务（保证同时改两台数据库时，要么两边都成功，要么两边都撤销，不会只改成功一半）。

### 00:20–00:50   2. Where Should a Single Read Event Go?（一次阅读请求涉及的三条数据通路）

Let's start with a simple example. A Beijing reader opens a technology article with text, images, and video. Our coordinator routes this request along three paths. First, the user and read record stay together on DBMS1 for fast local joins. Second, technology articles stay on DBMS2 as one copy. Third, heavy media stays outside MySQL and streams from HDFS.

- **这句话你在讲什么（中文意译）**：先看一个最具体的例子：一位北京读者打开了一篇科技文章，里面既有正文、也有多张图片和视频。我们的协调器会把这一次请求拆成三条路处理：第一，这位用户的信息和他的阅读记录一起放在北京节点 DBMS1，方便本地快速关联；第二，科技类文章只在 DBMS2 存一份；第三，大体积的文本、图片、视频根本不塞进 MySQL 数据库，而是直接从分布式文件系统 HDFS 流式读取。
- **现场动作与视线**：手势顺着屏幕从左往右划过：左侧「北京读者」→ 中间黑色「协调器」→ 右侧三条彩色卡片（蓝 DBMS1、绿 DBMS2、黄 HDFS）。
- **本页术语秒懂**：**coordinator**：协调器（我们自己写的 Python 总调度服务，站在最前面接收 SQL 请求，决定找哪几台库、最后把结果拼好返回）。
- **本页术语秒懂**：**local joins**：本地连接（需要把两张表按相同编号拼在一起时，两张表刚好在同一台数据库里，不用跨网线把海量数据搬来搬去）。
- **本页术语秒懂**：**HDFS**：Hadoop 分布式文件系统（专门用来存照片、视频、大文本这类非结构化大文件的分布式网盘，避免把关系型数据库撑爆）。

### 00:50–01:24   3. Two Physical Hosts Share Every Role（两台物理主机协同承载计算、互备与媒体存储）

Here is our live deployment across two Linux servers, qjh000 and qjh002. On host one, our coordinator parses SQL with sqlglot, stores the 11-fragment catalog in SQLite, and caches repeated reads in Redis 7. Each host runs one MySQL 8 primary and a cross-host GTID hot standby for the other primary, plus DBMS3 on host two for scaling. Below, two HDFS DataNodes replicate every media block across both hosts.

- **这句话你在讲什么（中文意译）**：这是我们在实验室两台真实 Linux 服务器 `qjh000` 和 `qjh002` 上的部署全景。主机一跑着核心协调器——用 `sqlglot` 解析 SQL 语句，用 SQLite 持久化保存 11 个分片的归属目录，并用 Redis 7 缓存高频查询结果。每台主机都各跑一个 MySQL 8 主数据库，同时替对方主机跑一个实时同步的 GTID 热备库；主机二还额外预留了 DBMS3 用来随时扩容。最下面两个 HDFS 数据节点把所有媒体文件跨机存成双副本。
- **现场动作与视线**：按「左上角协调器 + Redis → 中间黄色虚线交叉热备箭头 → 右侧紫色 DBMS3 → 底部两台 HDFS 节点」顺序轻轻点一下即可。
- **本页术语秒懂**：**sqlglot**：一个 SQL 语法解析工具库，能把用户敲进来的一行英文 SQL 拆成结构化语法树，方便协调器看懂你要查哪张表、筛哪个地区。
- **本页术语秒懂**：**SQLite 11-fragment catalog**：挂载在宿主机持久化硬盘卷上的 SQLite「11 块分片花名册」，记录每块数据目前归哪台 MySQL 管，容器重启也不会失忆。
- **本页术语秒懂**：**GTID hot standby**：基于全局事务编号（GTID）的实时热备库。主库每写一笔账都有唯一流水号，备库一直在线同步跟跑，一旦主库挂了能立刻顶班。

### 01:24–02:00   4. Where the Five Tables Live Across Both Sites（五张核心表的水平分片、派生同地与双副本布局）

This diagram shows all five course placement rules. At the top, User is split by region, and Read follows User so every reader's records stay on the same node. In the middle, science articles and Be-Read statistics are replicated on both DBMS1 and DBMS2, while technology stays on DBMS2. At the bottom, Popular-Rank puts daily rankings on DBMS1 and weekly or monthly on DBMS2. Replicating science lets both sites join locally.

- **这句话你在讲什么（中文意译）**：这张图完整展示了课程要求的五张表放置规则。最上面，User 用户表按地区切分（北京去 DBMS1，香港去 DBMS2），Read 阅读记录表紧跟 User 走派生分片，确保每个人的阅读记录都在他自己所在的那台机器上。中间，科学类文章和它的被阅读统计表 Be-Read 在 DBMS1 和 DBMS2 各存一份双副本，而科技类只放在 DBMS2。最下面，热门排行榜 Popular-Rank 按时间窗口切分，日榜放 DBMS1，周榜和月榜放 DBMS2。给科学类留双副本，是为了让两台主机都能在本地直接完成三表连接。
- **现场动作与视线**：按上（蓝/绿两块）→ 中（整行绿色大框 + `XA 2PC` 双箭头）→ 下（黄色日/周月榜）三层从上到下讲，非常直观。
- **本页术语秒懂**：**Read follows User（派生分片）**：阅读记录表本身没有「北京/香港」地区列，只写了用户 ID（`uid`）；导入和写入时先查这个用户属于哪座城市，就把他的阅读记录放到哪台机器——否则同一人的资料和阅读分居两台机器，联表查询会被跨网搬运拖慢几十倍。
- **本页术语秒懂**：**Be-Read**：文章被阅读汇总表，统计每篇文章累计的阅读**次数**（不是去重人数）以及点赞、评论、分享次数和用户列表。
- **本页术语秒懂**：**three-way joins locally**：三表本地连接（把 User、Read、Article 三张表拼在一起查；因为三张表在两台机器本地都齐全，各自算完就行，不用跨网传几十万行数据）。

### 02:00–02:28   5. Loading and Verifying 1.02 Million Rows（18.22 秒完成 102 万行并行导入与零误差核验）

For bulk loading, parallel LOAD DATA ingests 1.02 million structured rows in 18.22 seconds. Beijing receives 5,957 users and 565,705 reads, and Hong Kong holds the rest. We verify integrity immediately: joining User and Read returns exactly one million rows, and counting Article returns ten thousand logical rows—not 14,500 physical rows—even with pruning off.

- **这句话你在讲什么（中文意译）**：批量导入阶段，我们用并行的 `LOAD DATA LOCAL INFILE` 管道在 18.22 秒内把 102 万条结构化数据切分导入两台主机：北京节点分到 5,957 位用户和 565,705 条阅读记录，香港节点存其余部分。导完后我们立刻做数据核验：把用户表和阅读表跨节点连起来查，精确返回 100 万条（零丢失、零重复）；统计文章总数时，即使物理上两台库一共存了 14,500 行，哪怕把优化开关里的分片裁剪关掉，系统依然准确返回逻辑总数 10,000 篇。
- **现场动作与视线**：手指点过上方三个大号数字（`18.22 s`、`1,000,000`、`10,000`），再顺手扫一下下方三条彩色比例柱即可。
- **本页术语秒懂**：**LOAD DATA**：MySQL 原生的高速批量导文件命令（完整语法 `LOAD DATA LOCAL INFILE`），两台主机并行把切好的 `.tsv` 数据文件直灌进表里，绕过 SQL 解析开销，比 2,000 行批量 `INSERT`（23.02 s）快 1.26 倍。
- **本页术语秒懂**：**logical rows vs physical rows**：逻辑行数 vs 物理行数。1 万篇文章里，4,500 篇科学文章在两边各存了一份，所以两台机器硬盘上加起来有 `4,500 + 10,000 = 14,500` 物理行，但对外回答「系统里一共有多少篇文章」时必须去重回答 10,000。
- **本页术语秒懂**：**with pruning off**：即使关闭「分片裁剪」优化，系统也会按分片覆盖或主键 `aid` 去重计数，绝不把科学类双副本算两遍。

### 02:28–03:00   6. Real-Time Telemetry Across All Five Nodes（五节点数据库、11 分片目录与双机 HDFS 实时监控）

Our live Web Console tracks the whole cluster on one screen. The top table shows all five MySQL nodes, matching standby row counts, zero-second GTID lag, and an idle DBMS3 ready to join. Below it sit our 11-fragment catalog and both HDFS DataNodes at 30,496 blocks. Next, Pablo will show how we speed up queries, keep replicas atomic, serve media, and handle failures and scaling.

- **这句话你在讲什么（中文意译）**：我们自研的实时 Web 控制台把整个集群的状态浓缩在一块屏幕上。上方表格实时展示全部 5 个 MySQL 节点，可以看到两个热备库的行数和主库完全一致、GTID 同步延迟为 0 秒，同时扩展节点 DBMS3 处于空闲待命状态。下方还能实时查看 11 个分片的归属目录，以及两台 HDFS 数据节点各自存满 30,496 个数据块。接下来由 Pablo 为大家介绍我们如何加速查询、保证双副本写原子性、分发媒体，以及应对故障和动态扩容。
- **现场动作与视线**：左边正在自动循环播放真实集群监控动图！顺着动图点出上方 5 节点表和下方分片目录，最后一句微笑转向 Pablo，切到第 7 页完成交棒。
- **本页术语秒懂**：**zero-second GTID lag**：备库追赶主库的延迟为 0 秒，说明主库写完的数据备库已经立刻同步好了。
- **本页术语秒懂**：**30,496 blocks**：我们全套媒体一共有 30,496 个文件（10,000 文本 + 19,987 图片 + 509 视频），在 HDFS 里每个文件对应一个数据块，两台物理机各存满 30,496 块，一份都不缺。

## Liam   /   演示视频上半场解说（Slide 12 · 视频 00:00–01:13）

切到第 12 页点击视频后开始计时。不需要死盯秒表，**直接看屏幕上的画面变化开口就行**，01:11 前说完交棒给 Pablo。

**00:00** *[开场卡片淡出进入监控页]*  You're looking at our two live lab servers. Let's start with the monitor.
> 中文意思：屏幕上是我们在实验室运行的两台真实服务器，我们先从集群监控页看起。

**00:07** *[绿色框高亮 5 节点表与下方分片目录]*  Here are both primaries and their cross-host GTID standbys at zero-second lag. Below are the 11 fragment owners and both 30,496-block HDFS nodes.
> 中文意思：最上面两行是主库，接着两行是它们跨主机的热备库、延迟 0 秒；下面展示的是 11 个分片归属和两个存满 30,496 块的 HDFS 节点。

**00:21** *[SQL 页顶部优化复选框先关后开]*  In the SQL Workbench, toggling optimizations off and on shows the plan shift—separate from our paired Q4 benchmark.
> 中文意思：切到 SQL 工作台，这里先关再开优化开关来直观演示「执行计划」（数据库决定怎么查数据的路线图）的变化——注意这和刚才 Pablo 讲的公平 Q4 对比实验是分开的。

**00:32** *[蓝色北京裁剪框 → 科学三表本地连接 → Redis 命中]*  A Beijing filter skips DBMS2. For science, both sites join locally, and repeating the query hits Redis.
> 中文意思：加上北京过滤条件会直接跳过 DBMS2；查科学类文章时，两端本地完成三表连接，再点一次直接命中 Redis 缓存。

**00:47** *[橙色 HYBRID 框（全类别混合连接）]*  Adding technology triggers our hybrid cross-shard join.
> 中文意思：把科技类文章也放进来时（科技类只在 DBMS2 有一份，主机 1 本地没有），系统自动切换成跨分片「混合连接」（各算一部分再回协调器拼接）。

**00:53** *[GROUP BY region 两阶段聚合结果出现]*  Next, two-phase pushdown merges the regional counts.
> 中文意思：接着两阶段聚合下推把北京（5,957 位）和香港（4,043 位）两个地区的用户数干净地汇总成两条精确分组结果。

**00:57** *[Tab 4 绿色框显示 Be-Read 重建完成（2.12 秒）]*  Be-Read rebuilds from one million reads in 2.1 seconds.
> 中文意思：这里从 100 万条阅读里用 2.1 秒全量重建了 Be-Read 统计表。

**01:01** *[Tab 3 日榜前五图文加载完成]*  Daily Top-5 loads on DBMS1 with strict HDFS media.
> 中文意思：进入日榜 Top-5（日榜榜单走 DBMS1），里面的正文和图片全部严格从 HDFS 读取。

**01:05** *[Tab 3 内嵌 HDFS 视频开始播放（在 01:11 前讲完交棒）]*  This video streams live from HDFS. Next, Pablo takes over.
> 中文意思：这段视频也是直接从 HDFS 流式播出来的。接下来交给 Pablo 讲解后半段演示。

## Pablo   /   下半场主讲稿（Slides 7–11 · 03:00–06:05）

以下为 Pablo 主讲内容（保留完整英文原稿，并附上每页中文梗概与术语速解，方便你听懂衔接、在第 11 页结束时顺畅接回第 12 页视频）。

### 03:00–03:40   7. Local Joins Cut Q4 from 7.40 s to 7.18 ms（本地三表连接下推将 Q4 延迟从 7.40 秒降至 7.18 毫秒）

Thanks Liam. Our sqlglot optimizer applies shard pruning, replica deduplication, weighted two-phase aggregation, and local join pushdown. On Q4, ten alternating pairs with Redis off verified identical top-20 rows. Because 4,500 science articles exceed our 1,000-ID semijoin cap, the hybrid plan pushes User-Read locally and hash-joins in Python in 7.4 seconds. Pushing the full three-way join sends at most 20 rows per site—7.2 milliseconds, over a thousand times faster. Our O(1) table-version Redis cache lifts peak throughput to 721.9 QPS.

- **本页大意与衔接**：【Pablo 部分，帮你听懂上下文】Pablo 会先承接你的交棒，讲 `sqlglot` 查询优化器怎么做分片裁剪、副本去重、两阶段加权聚合和本地连接下推。然后重点讲 Q4（查全站「读了科学文章且点赞」按阅读号排前 20 条的三表连接查询）公平对照实验——关掉 Redis、交替跑 10 组、校验前 20 行完全一致：混合方案把 25.9 万条候选阅读拉回 Python 内存做哈希连接排序花了 7.4 秒，而利用科学双副本把三表连接直接下推到两台 MySQL 本地排序只各回传最多 20 行，延迟暴降到 7.2 毫秒（快 1,030.7 倍）；最后点出开启 Redis 7 `O(1)` 缓存后峰值吞吐提升到 721.9 QPS。
- **你的配合提示**：你站在一旁放松倾听，熟悉 Pablo 讲到的数字，同时准备第 12 页视频开头。
- **关键术语速解**：**semijoin cap（1,000-ID 阈值）**：不超过 1,000 篇文章时，协调器把文章 ID 拼成 `IN (...)` 发给数据库先筛；超过 1,000 个 ID 会让 SQL 长达几十 KB、拖慢 MySQL 解析甚至退化全表扫描，而 Q4 命中 4,500 篇科学文章超过上限，所以混合方案退回到拉回 Python 做哈希连接。
- **关键术语速解**：**hash-joins（哈希连接）**：把 4,500 篇文章建成 Python 字典一步查表（避免 11.6 亿次笨循环）；混合方案慢到 7.4 秒的真正原因是跨网拉回 ~25.9 万条阅读并在 Python 内存里全量排序，而不是查表本身慢。
- **关键术语速解**：**O(1) & QPS**：`O(1)` 表示改表时只需把版本号加 1 这固定一步就能让旧缓存瞬间失效，不用全量扫描；`QPS` 是每秒处理的查询次数（Queries Per Second）。

### 03:40–04:18   8. Keeping Both Sites Atomic with MySQL XA 2PC（基于 MySQL XA 2PC 与持久化日志保障跨站点写原子性）

Fast local joins require synchronized science copies. For any two-site write—like a science article or a read updating dual Be-Read rows—the coordinator acquires OperationGate, writes an in-branch receipt, and runs MySQL XA PREPARE under flush-on-commit durability. One durable SQLite decision gates XA COMMIT, and recovery checks server UUIDs and receipts. Single-site inserts take 17 milliseconds, dual-site reads with Be-Read updates take 44 milliseconds, and a full XA Be-Read rebuild finishes in 2.34 seconds.

- **本页大意与衔接**：【Pablo 部分】本地三表连接快的前提是两边的科学类副本不能出现一高一低的数据不一致。Pablo 会解释每当写入波及两台机器时（比如新增科学文章，或新增一条阅读同时同步刷新两边的 Be-Read 统计），协调器如何通过全局操作门 `OperationGate` + MySQL XA 两阶段提交 + SQLite 持久化决策日志来保证两边同生共死，并报出开启严格双 1 落盘后的真实写入耗时（单站 17 ms、双站阅读+统计 44 ms、百万行全量 Be-Read 重建 2.34 秒）。
- **你的配合提示**：左侧动图会实时播放科学文章在 DBMS1 和 DBMS2 双站同时增删改的过程。
- **关键术语速解**：**OperationGate（写优先全局读写锁）**：允许多条读查询并发通过，但写入、统计重建、分片迁移和切主会等正在跑的读写收尾并让新读写短暂排队，既防写冲突又防慢读把旧数据塞进缓存投毒。
- **关键术语速解**：**in-branch receipt（分支内回执 `ddb_xa_receipt`）**：万一协调器断电重启后查 `XA RECOVER` 返回空，单凭空列表根本分不清「早已提交但回信丢了」还是「分支异常丢失/被回滚」；查同事务写入的回执行在不在，就能 100% 确证！
- **关键术语速解**：**flush-on-commit durability（双 1 落盘）**：MySQL 开启 `innodb_flush_log_at_trx_commit=1`（保本机断电不丢已准备/已提交数据）和 `sync_binlog=1`（保变更流水不丢、防主备永久脱节）。

### 04:18–04:53   9. 30,496 Verified HDFS Files & Top-5 Media Streaming（30,496 个媒体文件 100% SHA-256 核验与 Top-5 热门流式分发）

MySQL stores only media references while HDFS serves every byte. With local fallback off, our WebHDFS SHA-256 audit matched all 30,496 files—10,000 texts, 19,987 images, and 509 videos: 15.6 gibibytes logical and 31.5 gibibytes physical at replication factor two, with zero missing blocks. Top-5 queries route daily to DBMS1 and weekly or monthly to DBMS2, returning results and text previews in 17 to 32 milliseconds cold, or under 0.4 cached, while images and HTTP 206 video stream separately.

- **本页大意与衔接**：【Pablo 部分】这一页讲非结构化媒体与 Top-5 榜单。MySQL 只存文件路径指针，HDFS 真正存所有字节。关掉本地磁盘兜底后，我们对全部 30,496 个文件逐一做了 SHA-256 指纹核验，100% 一致（逻辑 15.6 GiB，双副本物理 31.5 GiB，0 丢失块）。Top-5 榜单日榜查榜走 DBMS1、周/月榜走 DBMS2，冷查返回接口结果和正文预览只要 17–32 ms（Redis 缓存下 <0.4 ms），图片和 HTTP 206 视频再单独流式播放。
- **你的配合提示**：左侧动图里真正的 HDFS 视频会直接在 PPT 页面中流畅播放！
- **关键术语速解**：**SHA-256**：给每个文件算出来的 64 位唯一「数字 DNA 指纹」，哪怕改动一个字节指纹就会全变，用来 100% 验真文件完好无损。
- **关键术语速解**：**gibibytes（GiB）**：按 1024 进制计算的容量单位（`15.57 GiB ≈ 16.72 GB`），和 HDFS 监控界面的单位完全对齐。
- **关键术语速解**：**HTTP 206**：字节范围分段传输协议——普通 `HTTP 200` 必须从头下完才能拖进度条，`HTTP 206` 只按播放位置发一小段字节，支持秒开和随意快进拖动。

### 04:53–05:29   10. Real Outage Auto-Failover in 2.21 Seconds（真实容器宕机 2.21 秒自动恢复与 1.19 秒 GTID 安全回切）

To test real fault tolerance, we stopped the DBMS1 container on host one during active reads. After two missed heartbeats at 1.54 seconds, the coordinator checked XA RECOVER on the standby, promoted it on host two in 25 milliseconds, and resumed verified reads of 5,957 Beijing users in 2.21 seconds. GTID-subset failback took 1.19 seconds. Because async GTID avoids commit-path RTT, abrupt crashes still risk recent writes; our video separately shows a simulated promotion.

- **本页大意与衔接**：【Pablo 部分】这一页讲高可用容错。为了做真实测试，我们直接用 `docker stop` 强行杀掉了主机一的 DBMS1 容器。从第一次心跳失联算起经过 1.54 秒确认失联，协调器先在备库跑 `XA RECOVER` 确认没有卡在半路的准备态事务，再用 25 毫秒把主机二的热备库升为主库，从客户端首次读失败到成功读回全部 5,957 位北京用户一共只花了 2.21 秒；主库重启后先经 `GTID_SUBSET` 校验无历史分叉、再追平备库新事务，1.19 秒安全回切。同时坦诚交代异步 GTID 避免了每次提交的跨机网络往返，并区分真实停机实验与视频里的界面模拟升主。
- **你的配合提示**：左侧动图展示备库升主、监控翻紫并在备库直接写入新用户的真实画面。
- **关键术语速解**：**`XA RECOVER` 检查 vs 脑裂（千万别混！）**：`XA RECOVER` 防的是「备库留着卡在半路、锁着数据行的准备态 XA 分支」导致跨站事务状态分裂；而**脑裂（Split-Brain）**指的是网络断开时两台库**同时都以为自己是可写主库**各自乱写——本系统正常靠单一协调器路由避免双写，极端网络分区防脑裂则需 3 节点多数派或硬件断电隔离。
- **关键术语速解**：**GTID_SUBSET & 回切追平**：假设老主库断电前多交了一笔未同步的 `AAA:101`，而备库顶班写了 `BBB:1-3`，这就叫**历史分叉**；回切第一步先用 `GTID_SUBSET(旧主库, 备库)` 查清绝无分叉（分叉就中止），第二步再用 `WAIT_FOR_EXECUTED_GTID_SET` 等待老主库 100% 追平 `BBB:1-3`。
- **关键术语速解**：**commit-path RTT**：每次提交路径上必须等待的跨机网络往返时间（Round-Trip Time）；异步 GTID 不在提交路径上等对端回信，所以日常写入更快，但极端断电时存在丢最新几毫秒提交的风险。

### 05:29–06:05   11. Atomic +DBMS3 / -DBMS3 & Cross-DC Migration（XA 原子弹性扩缩容（11,022 行）与跨主机用户记录在线迁移）

Finally, we support elastic scaling and cross-host migration under OperationGate and XA. Joining DBMS3 moves four paired fragments—11,022 technology and ranking rows—in 901 milliseconds with read-back checks. After a coordinator restart, SQLite restores the three-node layout and still counts ten thousand articles; draining DBMS3 takes one second. Separately, updating a user's region atomically migrates that user and their reads across hosts in 49 milliseconds. Now let's watch the live demo—Liam will start us off.

- **本页大意与衔接**：【Pablo 部分】最后一页技术页讲弹性扩缩容和跨机迁移。加入 DBMS3 会把科技文章、科技 Be-Read 以及周/月榜这 4 个分片共 11,022 行在 901 毫秒内原子搬过去，并做目标端整行回读核验；重启协调器后靠 SQLite 持久化目录依然精准返回 10,000 篇文章；优雅排空下线 DBMS3 回迁耗时约 1 秒。另外，把某位用户的地区从北京改成香港，系统用 49 毫秒通过 XA 2PC 把用户本人和他的全部阅读记录真正跨物理主机从 `qjh000` 搬到 `qjh002`。最后 Pablo 会点名交给你开启第 12 页的完整演示视频！
- **你的配合提示**：听到 Pablo 说 “Now let's watch the live demo—Liam will start us off.” 时，准备好切到第 12 页点击视频播放，开启你的 73 秒视频解说！
- **关键术语速解**：**read-back checks（整行回读核验）**：分片按批复制到目标库后，把刚写入的**整行数据逐列回读比对**确认一字不差，再只用 `DELETE WHERE pk IN (...)` 精确删源库（绝不用 `WHERE category='technology'` 宽泛条件删，防误删搬迁期间的新数据）。
- **关键术语速解**：**draining（优雅排空）**：下线 DBMS3 时不是粗暴断电，而是先停新请求、等手头在途请求做完、把全部 11,022 行安全搬回 DBMS2 才把节点标记下线。

## Pablo   /   演示视频下半场解说（Slide 12 · 视频 01:13–02:27）

01:13 画面切到周榜（绿色 `DBMS2` 框）时 Pablo 接手；01:43 红色模拟故障卡片弹出后讲解；02:22 九宫格总结收尾并邀请老师提问。

**01:13** *[绿色框切到周榜（DBMS2）→ 月榜 → 精选视频]*  Weekly and monthly rankings route to DBMS2, hit Redis on repeat, and list featured HDFS videos across both sites.
> 中文意思：【Pablo】切到周榜和月榜时自动路由到 DBMS2，重复查询命中 Redis，还能跨双站点搜索带视频的文章。

**01:23** *[Tab 2 依次执行科学文章增改删与用户迁区]*  Next, we insert, update, and delete a science article via XA across both sites, then update a user's region to migrate that user and any reads they have across hosts.
> 中文意思：【Pablo】接下来通过 XA 2PC 在两台主库同步新增、修改、删除科学文章，再修改用户地区，把用户和他的阅读记录一起跨主机迁移。

**01:43** *[Tab 4 红色模拟故障卡片弹出（注意 01:43 才开口，勿抢拍！）]*  This simulated promotion skips detection—separate from our 2.21-second container stop—and routes Beijing traffic to the host-two standby.
> 中文意思：【Pablo】点击模拟升主（跳过心跳检测，区别于单独的 2.21 秒真停容器实验），监控页立刻把北京流量切到主机二的热备库。

**01:51** *[Tab 2 备库写入 99992 → 回切 → 主库读回验证]*  We write a probe user to the standby, run GTID failback when DBMS1 returns, and read that exact user back on the primary.
> 中文意思：【Pablo】在升主后的备库写入一条用于验证的测试探针用户（`uid=99992`），等 DBMS1 恢复后执行 GTID 回切，最后在恢复的主库把这位用户原样读回验证。

**02:05** *[Tab 4 蓝色扩容卡片 → 监控页激活 → 三节点精确计数 10,000]*  Expanding to DBMS3 atomically moves all 11,022 technology and ranking rows in under a second, while article count stays at ten thousand.
> 中文意思：【Pablo】接着把 DBMS3 加入集群，1 秒内原子搬走 11,022 行科技与榜单数据，此时三节点查文章总数依然精确等于 10,000。

**02:18** *[Tab 4 橙色排空审计完成 → 02:22 九宫格总结页收尾]*  Draining DBMS3 returns every row cleanly. That covers all core and bonus features—thank you, and we welcome your questions.
> 中文意思：【Pablo】优雅下线排空 DBMS3 把所有数据安全搬回。到这里全部核心与加分功能演示完毕，谢谢大家，欢迎老师提问。

---

## 第四章：老师高频追问 22 题深度预案（每题 100% 独立自洽、零回跳）

下面 22 道题覆盖了分布式数据库老师最爱问的全部核心与刁钻角度。**每一道题都 100% 独立自洽**——里面提到的任何概念（Q4、脑裂、历史分叉、XA、GTID、HDFS、Redis 等）都会就地讲清「是什么、会出什么问题、我们怎么解决」，不需要前后翻找。标着 `[Liam]` 或 `[Liam / Pablo]` 的题目建议你优先看熟；标着 `[Pablo]` 的看懂白话原理即可，真被点名也能稳稳接住！

### 一、分片放置、查询优化与缓存

#### Q1. 为什么在两个站点都保存科学文章，而不是只存一份？  `[推荐主答：Liam / Pablo]`
*（英文问法：Why replicate science articles on both sites instead of keeping one copy?）*

- **白话先懂原理**：你可以这样想：北京用户的个人信息（`User`）和他的阅读记录（`Read`）住在主机 1 的 `DBMS1`，香港用户的住在主机 2 的 `DBMS2`。如果有一条查询要把「用户表 + 阅读表 + 科学文章表」三张表按编号拼在一起（即三表 `JOIN`），假如科学文章只在主机 2 存一份，那主机 1 就得把几十万条北京阅读记录通过网线全传给主机 2 才能拼起来，非常慢。所以在两台机器各存一份科学文章（双副本），两台机器就能各查各的、完全不用跨网搬数据。**代价与解法**：双副本最怕改写时「主机 1 改完了、主机 2 断电没改上」导致两边永久对不上，所以我们用 **MySQL XA 两阶段提交（2PC）** 保证每次改写科学文章要么两台都成功、要么两台都撤销。
- **答辩严谨回答（中文）**：题目规范明确要求 science 分片在 DBMS1 和 DBMS2 双副本存储。因为 User 和 Read 已经按地区共置在各自站点，本地拥有 science 副本可以让两台主机都在本地完成三表连接（User ⋈ Read ⋈ Article），彻底消除跨主机行传输。代价是写入 science 文章和统计表时必须用 XA 2PC 保持双副本一致。
- **英文速答参考**：The schema requires science articles on both sites so DC1 and DC2 can each run the 3-way User-Read-Article join locally without shuffling reads across hosts. The trade-off is coordinating writes across both replicas via XA 2PC so one host never commits while the other fails.

#### Q2. 物理上共有 14,500 行文章，为什么即便关闭分片裁剪，COUNT(*) 依然精确返回 10,000？  `[推荐主答：Liam / Pablo]`
*（英文问法：Why does SELECT COUNT(*) FROM article return 10,000 instead of 14,500—even with pruning turned off?）*

- **白话先懂原理**：**问题是什么**：系统总共有 **10,000 篇**逻辑文章（4,500 篇科学 + 5,500 篇科技）。因为科学文章在 `DBMS1` 和 `DBMS2` 各存了一份，两台机器硬盘上加起来有 `4,500 + 10,000 = 14,500` 物理行；如果不去重直接两台各自数完相加，就会把那 4,500 篇科学文章数两遍，错误返回 `14,500`！
  **我们怎么解决（两层防线）**：① 正常情况（含关闭裁剪但保留下推）下，规划器查 SQLite 分片目录，用集合覆盖算法挑出刚好覆盖全部 1 万篇且不重叠的节点组合（2 节点时只查自带全量的 `DBMS2`；扩容 `DBMS3` 后查 1 个科学副本 + `DBMS3` 的科技分片）；② 哪怕把裁剪和下推**全部关掉**，协调器把各站数据拉回来后，依然会按文章主键 `aid` 去重再计数，确保永远精确返回 **10,000**。
- **答辩严谨回答（中文）**：规划器依据动态分片目录为每个逻辑分片只选一个权威拥有者：初始双节点下 DBMS2 已覆盖全部分片；扩容 DBMS3 后则组合一个 science 副本与 DBMS3 的 technology 分片。即便在消融开关关闭裁剪时，协调器也会按分片范围或主键去重，杜绝科学类双副本被重复计数。
- **英文速答参考**：Our planner picks a deduplicated shard cover from the catalog—DBMS2 alone in 2-node mode, or one science replica plus DBMS3 after scaling—and even with pruning and pushdown both off, the coordinator deduplicates fetched rows by primary key aid so science rows are never double-counted.

#### Q3. 跨分片 AVG、GROUP BY 和 OFFSET/LIMIT 如何保证数学与分页精确性？  `[推荐主答：Pablo]`
*（英文问法：How do you compute a distributed AVG, GROUP BY, or OFFSET/LIMIT accurately across shards?）*

- **白话先懂原理**：两个最容易踩坑的地方，各看一个具体数字例子就秒懂：
  • **① 分布式平均值 `AVG` 为什么不能「平均分再求平均」？** 假设北京 90 人均分 100，香港 10 人均分 0，全站总均分应是 `(90×100 + 10×0) ÷ 100 = 90`，直接 `(100+0)÷2 = 50` 就大错特错！所以我们让每台库返回局部总和 `SUM` 和非空个数 `COUNT`，协调器用总和除以总个数（`GROUP BY` 同样由 `_exec_distributed_aggregation` 下推局部汇总再全局合并，不拉原始明细）。
  • **② 分布式分页 `OFFSET/LIMIT` 和去重 `DISTINCT` 为什么不能直接下推？** 假设主机 1 存编号 `[1, 3, 5, 7]`，主机 2 存 `[2, 4, 6, 8]`，全站排序是 `[1, 2, 3, 4, 5, 6, 7, 8]`，要查第 2 页「跳过前 2 条取 2 条」（`OFFSET 2 LIMIT 2`），正确答案是 **`[3, 4]`**。但如果你把 `OFFSET 2 LIMIT 2` 直接发给两台库，主机 1 扔掉 `1, 3` 返回 `[5, 7]`，主机 2 扔掉 `2, 4` 返回 `[6, 8]`——正确答案 `3` 和 `4` 被双双扔掉了！同样，北京和香港用户可能都读了文章 `aid=7`，单机 `DISTINCT` 挡不住跨机器重复。
  • **我们怎么解决**：`_scatter_sql` 遇到 `OFFSET` 或 `DISTINCT` 时，保留单机 `DISTINCT` 压掉本机重复，但**剥离分片 SQL 的 `LIMIT/OFFSET`**，汇总到协调器做完全局去重与排序后再精确切片（只有既没 `OFFSET` 又没 `DISTINCT` 的纯 `LIMIT k` 才安全下推，因为全站前 `k` 名必然落在两地各自的前 `k` 名里）。
- **答辩严谨回答（中文）**：AVG 采用两阶段加权聚合：各分片返回局部 SUM 与非空 COUNT，协调器将总和除以总个数（避免对均值再求均值产生偏差）。GROUP BY 及多片聚合由 _exec_distributed_aggregation 下推到各分片局部汇总后合并，不拉取原始明细行。对于包含 OFFSET 或 DISTINCT 的明细查询，_scatter_sql 会先剥离分片 SQL 中的 LIMIT/OFFSET，汇总匹配候选行在协调器完成全局去重、排序与最终分页切片（仅无 OFFSET/DISTINCT 的纯 LIMIT k 会下推至各分片）。
- **英文速答参考**：For AVG, each shard returns partial SUM and non-null COUNT, and the coordinator divides global SUM by global COUNT. Multi-shard GROUP BY runs via pushed-down partial aggregation (_exec_distributed_aggregation) without pulling raw rows. For OFFSET or DISTINCT detail queries, _scatter_sql strips shard-level LIMIT/OFFSET—preventing missed rows—and deduplicates, sorts, and slices globally.

#### Q4. 为什么 Q4 的混合方案花了 7.40 秒且没走 IN 半连接？所有查询都能加速 1,030.7 倍吗？  `[推荐主答：Pablo]`
*（英文问法：Why did the hybrid Q4 plan take 7.40 s without using an IN-list semijoin, and can every query get 1,030.7×?）*

- **白话先懂原理**：• **先说清楚什么是 Q4**：在我们用来测试查询性能的 6 条标准 SQL（编号 `Q1` 到 `Q6`）里，**Q4** 是最考验跨机三表连接的核心查询——把「用户表 `user` + 阅读记录表 `user_read` + 文章表 `article`」拼在一起，筛选出全站「**读了科学类文章且点了赞（`agreeOrNot=1`）**」的记录，按阅读编号 `read_id` 排序取最前面的 **20 条（`LIMIT 20`）**。
  • **什么是「`IN` 列表半连接」？为什么上限设 1,000 个 ID？** 先把满足条件的文章 ID 查出来，只传编号拼成 `WHERE r.aid IN (1, 2, ...)` 发给阅读表预筛（不用传整行文章，所以叫「半」连接）。但如果把 4,500 甚至 1 万个 ID 全塞进 `IN (...)`，SQL 语句会长达几十 KB，把 MySQL 解析和优化器范围估算拖垮，甚至放弃索引退化成全表扫描，因此 `query_engine.py` 设了 **`≤ 1,000` 个 ID** 的安全上限。
  • **为什么混合方案花了 7.40 秒，而本地三表只要 7.18 毫秒？** Q4 命中的全部科学文章有 **4,500 篇**超过上限，**混合方案（Hybrid）**只能退回到在 Python 做**哈希连接（Hash Join）**（把 4,500 篇文章建成字典一步查表，避免 25.9 万 × 4,500 ≈ 11.6 亿次双层循环），但真正的性能杀手是**跨网拉回 ~25.9 万条点赞记录并在 Python 内存里全量排序**，耗时 **7.40 秒（7,404.08 ms）**！反观**本地三表方案（Co-located）**利用双副本把整条三表连接 + 排序 + `LIMIT 20` 直接下推给两台 MySQL 本地跑完，每台最多只传回 **20 行**，耗时仅 **7.18 ms**——关闭 Redis 公平对照快 **1,030.7 倍**（12 月 23 日 PR #2 复测 **1,029.4 倍**）。
  • **所有查询都能快一千倍吗？不能！** 只有同时满足「用得上本地副本 + 过滤后中间结果很大 + 最终只需要很少几条有序结果（如 `LIMIT 20`）」时，才能拉开千倍差距。
- **答辩严谨回答（中文）**：在 query_engine.py 中，为避免超长 SQL 谓词，IN 列表半连接下推阈值设为 ≤1,000 篇文章；Q4 命中的科学类文章有 4,500 篇超过阈值，因此混合方案将 User⋈Read 下推后，将约 25.9 万条候选阅读拉回 Python 做哈希连接和排序（7,404.08 ms）。而本地三表方案在两端直接完成连接并 LIMIT 20，每端最多传回 20 行（7.18 ms，加速 1,030.7 倍；PR2 合并后实测 7,259.62 vs 7.05 ms = 1,029.4 倍）。并非所有查询都有千倍加速，它取决于副本共置、选择率与小 Top-K 限制。
- **英文速答参考**：Q4 is our 3-way User-Read-Article join for agreed science reads ordered by read_id LIMIT 20. Our IN-list semijoin caps at 1,000 article IDs to avoid huge SQL predicates, and Q4 matches 4,500 science articles—so the hybrid plan transfers and sorts ~259K User-Read rows in Python (7.40 s), while local 3-way pushdown ships at most 20 rows per site (7.18 ms = 1,030.7×; 1,029.4× post-PR2). Not every query gets 1,000×; it depends on local replicas and a small ordered LIMIT.

#### Q5. Q4 加速是否依赖了 Redis？你们的 O(1) 缓存失效如何防止脏读与并发缓存投毒？  `[推荐主答：Pablo]`
*（英文问法：Was Redis responsible for the Q4 speedup, and how does your O(1) cache invalidation prevent stale reads or cache poisoning?）*

- **白话先懂原理**：**Q4 加速完全没用 Redis！** Q4 对照实验（1,030.7×）全程关闭了 **Redis 7**（内存高速缓存），纯靠两种执行计划的差距。平时开启 Redis 后，混合负载峰值吞吐（**`QPS`**，每秒查询数）还能再涨 50%（`481.3 → 721.9 QPS`），Top-5 缓存延迟降至 `0.19–0.36 ms`。我们的缓存靠三道机制保证绝对不读脏数据：
  • **① `O(1)` 表版本号即时失效**：传统做法要么靠固定过期时间（`TTL`，过期前一直读旧数据），要么改表时把缓存里 N 条键全扫出来删（`SCAN+DEL`，耗时 **`O(N)`** 越积越慢）。我们把每张表的整数版本号直接拼进缓存键里，写提交时把对应表版本号加 1（固定一步 **`O(1)`** 瞬间完成），新查询自动拼出新键名绕过全部旧缓存。
  • **② 用 `OperationGate` 堵死「并发缓存投毒」**：**问题是什么？** 想象读 A 查文章（版本 `v5`），去 MySQL 读到**旧标题 `"V1"`**；还没来得及写回 Redis，写 B 提交了**新标题 `"V2"`**并把版本号升成 `v6`；接着慢吞吞的读 A 执行 `cache.set()`，它此时读到最新版本号已是 `v6`，结果把旧标题 **`"V1"` 塞进了 `v6` 的缓存键下**，让后面 300 秒的新请求全都读到脏数据！**解法**：读请求全程持读锁 `OperationGate(write=False)`，写请求全程持排他写锁 `OperationGate(write=True)`，读写绝不交错。
  • **③ `UUID epoch` 前缀令牌防 Redis 抖动**：**问题是什么？** 万一 MySQL 已提交，但在给 Redis 升版本号那一瞬间 **Redis 短暂失联报错**，版本号没升上去，Redis 恢复后旧缓存就变脏数据！**解法**：每个缓存键最前面都拼着内存随机前缀 `self.epoch`；只要升版本号时 Redis 报错，协调器立刻把 `epoch` 换成全新 UUID，旧前缀下的一切缓存瞬间全部作废。
- **答辩严谨回答（中文）**：Q4 对照实验全程关闭 Redis（热身后交替 10 组并逐次核对 20 行完全一致）。开启 Redis 后，混合负载峰值吞吐提升 50%（481.3 → 721.9 QPS），Top-5 延迟降至 0.19–0.36 ms。我们不依赖 TTL 过期或 O(N) 的 SCAN+DEL，而是把查询涉及每张表的版本号编码进缓存键；写事务提交时 O(1) 递增对应表版本号即可瞬间失效旧键。同时 OperationGate 在写期间阻塞并发读回填，避免慢读将旧值回写污染缓存；若 Redis 短暂故障，协调器还会轮换进程内 UUID epoch 令牌隔离潜在旧键。
- **英文速答参考**：Redis was strictly OFF for Q4. When enabled, it lifts peak throughput 50% to 721.9 QPS. Each cache key embeds table version numbers so writes invalidate in O(1) without TTL staleness or O(N) SCAN+DEL; OperationGate prevents look-aside cache-poisoning races (a slow reader writing stale data under a bumped version); and a UUID epoch prefix rotates on any Redis invalidation error to isolate stale keys.

#### Q6. 分布式 SQL 引擎支持哪些语法，消融开关关闭时正确性如何保证？  `[推荐主答：Pablo]`
*（英文问法：What SQL features are supported, and what happens when optimization switches are toggled?）*

- **白话先懂原理**：我们的 SQL 引擎用 **`sqlglot`** 把用户敲的 SQL 拆成结构化语法树，支持日常核心语法：单/多表 `SELECT`、`WHERE` 过滤、两表和三表 `JOIN`、`GROUP BY` 分组统计、`COUNT/SUM/MIN/MAX/加权 AVG`、`DISTINCT` 去重、`ORDER BY` 排序、`LIMIT/OFFSET` 分页，以及分布式 `INSERT/UPDATE/DELETE`，全套 **36 项**本地单测与双机实测全通过。
  网页里还提供**消融开关**（专门用来逐个关掉裁剪、下推、本地连接等优化项，观察执行计划和速度变化的对比开关）：关掉下推时单表 `COUNT(*)` 依然会按主键去重保证精确；分组聚合依赖下推，带聚合的连接依赖表在同一站点。唯一小差异是 Python 侧字符串排序/去重严格区分大小写，而 MySQL 默认排序规则不区分大小写。
- **答辩严谨回答（中文）**：引擎支持单/多表 SELECT、WHERE、JOIN、GROUP BY、COUNT/SUM/MIN/MAX/加权 AVG、DISTINCT、ORDER BY、LIMIT/OFFSET 及分布式增删改，已通过 36 项本地单元测试与双机联调测试。关闭下推时单表 COUNT(*) 仍可通过去重行计数保持精确；分组聚合依赖下推，聚合连接依赖共置分片。此外 Python 侧文本去重排序采用精确字面比较，与 MySQL 不区分大小写的排序规则略有差异。
- **英文速答参考**：We support SELECT with WHERE, JOIN, GROUP BY, COUNT/SUM/MIN/MAX/weighted AVG, DISTINCT, ORDER BY, LIMIT/OFFSET, and distributed DML—verified by 36 unit tests and live smoke checks. Single-table COUNT(*) stays accurate even with pushdown off; grouped/join aggregates rely on pushdown and co-location.

### 二、MySQL XA 两阶段提交、崩溃恢复与并发控制

#### Q7. 协调器在 XA 2PC 中途宕机会怎样？单机 SQLite 日志本身不是单点故障（SPOF）吗？  `[推荐主答：Pablo]`
*（英文问法：What happens if the coordinator crashes during XA 2PC, and isn't the SQLite journal a single point of failure?）*

- **白话先懂原理**：先说流程：**MySQL XA 两阶段提交（2PC）**把双机写入拆成「① 先在本地持久化 **SQLite** 账本记 `'pending'`（`commit=false`）并记下两台库的 `@@server_uuid` → ② 第一阶段让两台库 `XA PREPARE` 落盘锁定并写回执表 `ddb_xa_receipt` → ③ 两边都准备好后，SQLite 刷盘改写 `commit=true` → ④ 第二阶段发 `XA COMMIT`」。每一层设计都对应一个具体的崩溃难题：
  • **为什么 SQLite 必须开 `PRAGMA synchronous=FULL`（强制落盘）？** 如果协调器发出 `XA COMMIT` 后突然断电、内存里的 `commit=true` 没落盘丢失，重启后会误以为是 `commit=false` 去把另一台库回滚，造成一边提交一边回滚！
  • **为什么单靠 `XA RECOVER` 不够，还要写 `ddb_xa_receipt` 回执表？** 如果 `commit=true` 落盘后发提交时断电，重启连上 `DBMS2` 查 `XA RECOVER` 返回**空**——此时根本分不清「`DBMS2` 早就提交成功只是回信丢了」还是「`DBMS2` 异常丢失/被人工回滚了分支」！查同事务写入的回执行在不在，就能 100% 确证！
  • **为什么要核对 `@@server_uuid`？** 每台 MySQL 的全球唯一身份证，防止宕机期间端点被换成了备库或新机器，绝不错把老主库的提交发给新机器。
  • **什么是「2PC 阻塞特性」？** 如果 `commit=true` 落盘后某台参与库彻底失联无法对账，此时放行对外读写会让用户看到分裂数据；所以系统主动锁停**全部读写服务**（`/api/health` 返回 `HTTP 503`），宁可暂时停服也不乱猜，直到失联库恢复完成对账。
  • **SQLite 确实是单点故障（SPOF）吗？** 是的，坦诚承认！双机实验只有一台协调器，生产级做法是把事务日志与分片目录迁到 3+ 节点的 **Raft / etcd** 集群（每条日志经多数派投票复制到多台机器，坏掉 1 台剩下 2 台自动选主继续服务）。
- **答辩严谨回答（中文）**：协调器在 XA START 之前先向 SQLite 持久化日志（PRAGMA synchronous=FULL）登记一条 commit=false 的 'pending' 记录；若在所有分支完成 PREPARE 并更新为 commit=true 之前崩溃，重启恢复会安全回滚所有已准备分支。一旦 commit=true 落盘，重启后必须推动所有参与节点完成提交——通过核对 @@server_uuid、XA RECOVER 与分支内写入的 ddb_xa_receipt 凭证表，精确判断每个分支是否已提交。若某参与节点失联导致无法确证，系统宁可阻塞全部读写服务（/api/health 返回 HTTP 503）也不猜测状态（经典 2PC 阻塞特性）。确实，单协调器上的 SQLite 卷属于单点，生产环境应将事务日志与分片目录迁移至 Raft/etcd 复制状态机。
- **英文速答参考**：Before XA START, our SQLite journal (synchronous=FULL) logs pending (commit=false); crashes before commit=true is persisted roll back all prepared branches. After commit=true is durable, recovery checks @@server_uuid, XA RECOVER, and ddb_xa_receipt (disambiguating committed-with-lost-ack from missing branches) to finish commits—blocking all service (reads, writes, HTTP 503 health) if a participant is unreachable (classic 2PC blocking). In production, we'd replicate the journal via Raft/etcd to remove the coordinator SPOF.

#### Q8. MySQL 8.0 的 XA PREPARE 与 GTID 主备切换如何交互？切主时会导致未提交的准备分支孤立吗？  `[推荐主答：Pablo]`
*（英文问法：How does MySQL 8.0 XA PREPARE interact with GTID failover? Could failover orphan or lose a prepared branch?）*

- **白话先懂原理**：先澄清一个极其重要、容易混淆的概念：**`XA RECOVER` 检查防的不是「两台主库同时对外双写的脑裂（Split-Brain）」，而是「备库带着卡在半路的准备态 XA 事务升主，引发跨站事务状态分裂与孤立分支」**！
  • **是什么 & 会出什么灾难？** 在 MySQL 8.0 里，当一笔跨站 XA 事务做完第一阶段 `XA PREPARE`（还没做第二阶段 `XA COMMIT`）时，它正锁着数据行、并把 `XA PREPARE` 写进了 **binlog**（主备同步流水日志），同步到对端备库后也在备库里处于「悬在半空、锁着行」的准备态。如果主库恰巧这一瞬间挂了、备库稀里糊涂直接升主：① 备库上这笔半成品事务会一直**占着行锁卡死业务**；② 协调器崩溃恢复严格绑死老主库的 `@@server_uuid`，它绝不会把老主库的提交/回滚指令错发给换了身份的新主库，结果一边提交/回滚、另一边挂着永远解不开的孤立分支！
  • **我们怎么解决的**：`cluster_manager.py` 在备库升主前，先停备库接收线程、等已收到的日志全应用完，再显式在备库执行 **`XA RECOVER`**——只要发现哪怕 1 条未决准备态 XA 事务，**立刻中止自动升主**交人工对账；同时 `transactions.py` 恢复时严格校验 `@@server_uuid`，双保险守住一致性。
- **答辩严谨回答（中文）**：非常关键的问题。在 MySQL 8.0 中，已 PREPARE 未 COMMIT 的 XA 事务持有行锁并写入 binlog，但尚未最终提交。因此 cluster_manager.py 在执行备库升主前，会显式在备库上运行 XA RECOVER 检查是否存在未决准备分支；一旦发现未决 XA 分支则中止自动升主，防止事务状态分裂。同时 transactions.py 在恢复时严格校验 @@server_uuid，绝不会把原本发给主库的 XA 分支错误提交到另一台已升主实例上。
- **英文速答参考**：Before promoting a standby, cluster_manager.py drains received GTIDs and runs XA RECOVER on the standby, aborting automatic promotion if any prepared XA branches are unresolved—preventing orphaned prepared branches, stuck row locks, and cross-site transaction divergence (distinct from dual-primary network-partition split-brain). Transactions also pin each participant by @@server_uuid so recovery never commits onto a different server.

#### Q9. 为什么采用全局 OperationGate 写锁而非分片级细粒度锁？为什么 XA 写延迟从 ~2 ms 升到 44–49 ms？  `[推荐主答：Pablo]`
*（英文问法：Why use a global OperationGate write lock instead of per-shard locking, and why did XA writes rise from ~2 ms to 44–49 ms?）*

- **白话先懂原理**：写延迟从最初无事务版的 ~2 ms 涨到 44–49 ms，以及为什么选全局读写锁 `OperationGate`，背后的工程账非常清楚：
  • **为什么必须开 MySQL「双 1 持久化」？（两本日志缺一不可！）** MySQL 内部有两本不同用途的日志——**InnoDB 重做日志**（`innodb_flush_log_at_trx_commit=1`）保**本机**断电重启不丢已准备/已提交数据；**二进制变更日志 binlog**（`sync_binlog=1`）保**同步给对端热备库的流水**不丢。如果只开 InnoDB 不开 binlog，断电重启后主库有这条记录、备库永远收不到→主备永久脱节；如果只开 binlog 不开 InnoDB，刚答完 `XA PREPARE` 断电重启分支就没了→双副本分裂！全部 5 台库双 1 落盘 + 跨站两轮 XA + SQLite 强制刷盘，实打实的物理磁盘与网络耗时就是 44–49 ms。
  • **为什么用全局 `OperationGate` 而不是更细的「分片级意向锁」？** `OperationGate` 是写优先的全局读写锁（多条读可并发，写/重建/迁移/切主排队串行）。这样做天然不会发生**死锁**（例如事务 1 锁住 `DBMS1` 等 `DBMS2`，事务 2 锁住 `DBMS2` 等 `DBMS1`，两人永久互等卡死），也同时顺手堵死了并发缓存投毒和迁移删行竞态。如果未来写并发很高，可以升级成**分片级意向锁**——让北京写和香港写只锁各自的分片互不阻挡，全表大操作再通过意向标志快速检查子分片锁冲突（代价是要加锁顺序规范或死锁检测，复杂度更高）。
- **答辩严谨回答（中文）**：延迟增加源于两方面：一是启用了最严格的 MySQL 双 1 持久化（innodb_flush_log_at_trx_commit=1、sync_binlog=1），每次 XA PREPARE 与 COMMIT 都在双机落盘；二是协调器顺序执行两站点 XA 阶段并同步写 SQLite 持久化日志（synchronous=FULL）。OperationGate 允许读请求高度并发，但串行化写事务、统计重建、迁移与切主，以写并发度换取无死锁、无迁移删行竞态与无缓存投毒的简洁正确性；高并发写场景下可进一步演进为分片级意向锁。
- **英文速答参考**：The 44–49 ms latency comes from strict MySQL durability (innodb_flush_log_at_trx_commit=1 for local crash safety and sync_binlog=1 for primary-standby parity on every XA phase across hosts) plus durable SQLite journaling. OperationGate lets reads run concurrently while serializing writes, migrations, and failovers—trading write concurrency for simple deadlock-free isolation and race-free cache/migration safety; per-shard intent locks are the natural upgrade for write-heavy workloads.

#### Q10. 新插入一条 Read 阅读记录时，Be-Read 和 Popular-Rank 都会自动实时更新吗？  `[推荐主答：Pablo]`
*（英文问法：Does inserting a new Read update both Be-Read and Popular-Rank automatically?）*

- **白话先懂原理**：要把两张衍生统计表区分开来答：
  • **`Be-Read`（文章被阅读汇总表）是实时强一致自动更新的**：每当新增、修改或删除一条 `user_read` 阅读记录时，协调器在**同一个 XA 2PC 事务内部**调用 `refresh_articles()`——自动跨分片查出这篇文章当前的全部阅读记录，重新精确算出它的阅读/点赞/评论/分享**次数**、对应用户 ID 列表和最新时间戳，并用 `REPLACE INTO be_read` 原子写回它所属的所有分片（如果是科学类文章，同时更新 `DBMS1` 和 `DBMS2` 双副本，中位数耗时 **44.4 ms**）。全量从 100 万条阅读用单一 XA 事务重建整张 `Be-Read` 表也只要 **2.34 秒**（内部用 `DELETE + INSERT` 而不是 `TRUNCATE`，因为 MySQL 里 `TRUNCATE` 会隐式提交、破坏 XA 原子性），双站精确对齐 4,500 / 10,000 行。
  • **`Popular-Rank`（日/周/月热门排行榜）**：如果用户每读一篇文章都要扫全站重排日/周/月榜，写压力会大到不可接受；因此设计成显式的批处理重建任务，按需一键重算即可。
- **答辩严谨回答（中文）**：每条 Read 的增删改都会在同一个 XA 2PC 事务内同步增量更新对应文章的 Be-Read 统计（若为科学类文章则同时更新 DBMS1 和 DBMS2 双副本，中位数 44.4 ms）；全量百万行 XA 重建 Be-Read 用时 2.34 秒且精确对齐 4,500/10,000 键。Popular-Rank 榜单则按日/周/月桶设计为显式批处理重建，避免单次阅读触发全榜重排。
- **英文速答参考**：Every Read mutation recomputes and replaces affected Be-Read rows—on both sites for science articles—inside the same XA transaction (44.4 ms), and a full 1M-row XA Be-Read rebuild (using DELETE+INSERT to stay XA-atomic) takes 2.34 s. Popular-Rank is intentionally materialized via an explicit rebuild job to avoid re-ranking on every single read.

### 三、Top-5 榜单、全量 HDFS 校验与流媒体

#### Q11. Top-5 热门文章如何计算排名，出现同票时如何打破平局？  `[推荐主答：Pablo]`
*（英文问法：How are Top-5 popular articles ranked, and how are ties broken?）*

- **白话先懂原理**：算 Top-5 热门文章的规则非常清晰：先把 100 万条阅读记录按「每天 / 每周 / 每月」的时间桶分组，在两台 MySQL 上各自做局部汇总（两阶段下推）再合并。排序规则是完全确定、绝不随机抖动的：先比谁的**阅读次数**（`COUNT(*)`，注意是阅读行为次数而非去重人数）最多（降序），阅读次数打平就比**点赞次数**（降序），还打平就按**文章数字编号从小到大**打破平局。查询时，`Popular-Rank` 榜单表查找严格按时间粒度路由——日榜（117 期）只查 `DBMS1`，周榜（17 期）和月榜（5 期）只查 `DBMS2`；拿到前 5 篇文章 ID 后，再去它们各自所属的 MySQL 分片关联 `Be-Read` 和 `Article` 表拿到统计数字和媒体路径。
- **答辩严谨回答（中文）**：系统按日、周、月时间桶对双分片百万条阅读记录做两阶段聚合，按阅读次数（COUNT(*)）降序、点赞数降序排列，平局时按文章数字 ID 升序确定性打破平局。查询时 Popular-Rank 榜单查找按粒度精准路由（日榜 117 期去 DBMS1，周榜 17 期和月榜 5 期去 DBMS2），随后再到各所属分片关联 Be-Read 与 Article 返回详情。
- **英文速答参考**：We aggregate reads per daily/weekly/monthly bucket via two-phase pushdown, ordering by read event count (COUNT(*)) descending, agrees descending, and numeric article ID ascending for deterministic tie-breaking. Popular-Rank routes Daily to DBMS1 and Weekly/Monthly to DBMS2, then joins Be-Read and Article on their owning shards.

#### Q12. 如何证明 30,496 个媒体文件确实都在 HDFS 里，而不是悄悄回退读了本地磁盘？  `[推荐主答：Liam / Pablo]`
*（英文问法：How did you prove all 30,496 media files actually live in HDFS rather than falling back to local disk?）*

- **白话先懂原理**：很多同学做分布式存储作业容易踩一个坑：文件其实没传全进 **HDFS**（Hadoop 分布式文件系统），代码偷偷读了本地硬盘还以为成功了（我们早期版本也曾只上传了子集，后来复查发现漏传了 27,110 个文件，立刻全量补齐并上了硬校验）。
  我们靠两把硬锁彻底堵死漏洞：① 生产配置强制设 `DDB_ALLOW_LOCAL_MEDIA=0`，彻底关掉本地硬盘回退——只要 HDFS 少了一个文件，接口立刻报 **`HTTP 404`**（找不到）而不悄悄读本地；② 独立审计脚本 `scripts/media_audit.py` 绕过应用代理直连 **WebHDFS**（HTTP 读写接口），把全部 30,496 个文件全拉一遍，逐个计算 **`SHA-256` 数字指纹**（相当于文件的唯一 DNA，改一个字节指纹就全变）和原始数据集一一比对，最终 **30,496 / 30,496（100%）零失败通过**！同时每个媒体 HTTP 响应头都明确返回来源：`X-Storage-Source: hdfs`（正文/图片）或 `X-Storage-Source: hdfs->mp4_copy`（无损转封装视频）。
- **答辩严谨回答（中文）**：第一，部署配置强制 DDB_ALLOW_LOCAL_MEDIA=0，任何 HDFS 缺失文件都会直接报错而不回退本地磁盘；第二，scripts/media_audit.py 绕过应用代理直连 WebHDFS，逐一比对远程文件与原始文件的 SHA-256 摘要，补齐 27,110 个缺失文件后全量 30,496/30,496 校验零失败。同时每个媒体 HTTP 响应头都显式返回 X-Storage-Source: hdfs。
- **英文速答参考**：We disable local fallback (DDB_ALLOW_LOCAL_MEDIA=0) and ran scripts/media_audit.py directly against WebHDFS to compare SHA-256 digests of all 30,496 files against the originals (after backfilling 27,110 initially missing files)—30,496/30,496 matched with zero failures, and every response sets X-Storage-Source: hdfs (or hdfs->mp4_copy for remuxed video).

#### Q13. 为什么 15.57 GiB 逻辑媒体在 HDFS 占用了 31.53 GiB？视频里周榜第 2 名 title4844 正文预览为什么出现乱码字符？  `[推荐主答：Liam / Pablo]`
*（英文问法：Why does HDFS report 31.53 GiB physical usage for a 15.57 GiB corpus—and why did #2 title4844 in the video show weird characters in its text preview?）*

- **白话先懂原理**：两个细节一次答清：① 为什么 `15.57 GiB` 文件在 HDFS 里占了 `31.53 GiB`？先区分单位：**`GiB`** 是计算机按 1024 进制算的容量，`15.57 GiB` 换算成日常按 1000 进制算就是 **`16.72 GB`**，这是 30,496 个文件本身的单份大小（逻辑总量）。我们在主机 1（DN1）和主机 2（DN2）上开启了双副本（`RF=2`），每台数据节点都存了完整一份 30,496 个块外加少量块校验元数据，两台加起来就是 `31.53 GiB` 物理占用，零缺失块、零**欠副本**（该存 2 份却少存了的异常块）。② 细心的观众在视频周榜第 2 名 `title4844` 正文预览里可能看到一串奇怪符号，那不是我们的乱码 bug，而是课程原始压缩包在 macOS 上打包时夹带的 **AppleDouble 隐藏元文件**（以 `._` 开头），我们的 SHA-256 严格核验忠实保留了原始数据集字节。
- **答辩严谨回答（中文）**：30,496 个文件逻辑总大小为 15.57 GiB（16.72 GB），在双机 RF=2 副本策略下，DN1 和 DN2 各存储完整 30,496 个块（含校验元数据），物理合计 31.53 GiB 且零缺失/零欠副本。至于视频周榜 #2 title4844 的预览字符，那是课程原始压缩包自带的 macOS AppleDouble（._）元文件字节，我们的 SHA-256 严格核验忠实保留了原始数据集字节。
- **英文速答参考**：15.57 GiB (16.72 GB) is the logical sum of all 30,496 files; with replication factor 2 across DN1 and DN2 plus block checksum metadata, physical usage is 31.53 GiB with zero missing or under-replicated blocks. The odd header in title4844 comes from a macOS AppleDouble file inside the original course dataset archive, preserved verbatim by our SHA-256 audit.

#### Q14. 现代浏览器不支持 .flv，系统如何高效分发 HDFS 中的正文、图片与视频？  `[推荐主答：Pablo]`
*（英文问法：How do you serve HDFS texts, images, and .flv videos smoothly inside modern browsers?）*

- **白话先懂原理**：把延迟口径和流媒体链路按「问题是什么 → 怎么解决」拆成三步讲透：
  • **① 接口延迟口径**：Top-5 的 **`16.6–32.1 ms` 冷查耗时**（开 Redis 缓存后 **`0.19–0.36 ms`**）测的是 **`/api/analytics/popular/top5`** 接口本身（DB 关联 + WebHDFS 取回 5 篇正文预览 + 返回媒体路径），高清图片和视频由前端拿到路径后再通过 **`/api/media/article/{aid}/{filename}`** 单独请求与流式加载（仅需转发 `:28080` 一个端口即可顺畅看图）。
  • **② 为什么 WebHDFS 要走 `HTTP 307` 重定向？** 如果让所有大图片大视频都从唯一的总目录管家 NameNode 中转，NameNode 的网卡和内存瞬间就堵死了；跟随服务端 `HTTP 307` 直连真正存文件的 DataNode（DN1 或 DN2），既释放了 NameNode 又吃满双机带宽。
  • **③ 为什么要用 `ffmpeg -c copy -movflags +faststart` 和 `HTTP 206`？** 现代浏览器早已不支持老式 `.flv` 外壳，但其实认识里面的 H.264/AAC 画音编码：如果重新转码会耗光 CPU 且降画质，而且普通 MP4 把播放索引（`moov`）放在文件最末尾，浏览器必须下完整个文件才能播第一帧！`-c copy` 不重编码毫秒级无损换壳，`-movflags +faststart` 把索引搬到开头实现秒开（按 SHA-256 缓存在 `/tmp/ddb_mp4_cache`）；再用 **`HTTP 206` 字节范围分段传输**代替必须从头下到尾的 `HTTP 200`，支持秒开和随意拖动进度条（响应头标示 `X-Storage-Source: hdfs->mp4_copy`）。
- **答辩严谨回答（中文）**：在服务端，HDFSClient.download_bytes 访问 NameNode 后跟随服务端 WebHDFS HTTP 307 重定向直连对应 DataNode（qjh000 或 qjh002）拉取字节流。Top-5 的 16.6–32.1 ms 冷查耗时（缓存 0.19–0.36 ms）测量的是 /api/analytics/popular/top5 接口本身（DB 连接 + WebHDFS 正文预览 + 媒体路径）；图片通过 FastAPI /api/media/article/{aid}/{filename} 单独拉取（附带 X-Storage-Source: hdfs 响应头，兼容单端口 SSH 隧道）。针对浏览器不支持的 .flv 视频，协调器下载后用 ffmpeg -c copy -movflags +faststart 无损重封装为 faststart MP4（不重新编码），按 SHA-256 哈希缓存在 /tmp/ddb_mp4_cache，再通过 Starlette FileResponse 单独以 HTTP 206 字节范围流式播放（X-Storage-Source: hdfs->mp4_copy）。
- **英文速答参考**：The 16.6–32.1 ms cold Top-5 latency (0.19–0.36 ms cached) covers /api/analytics/popular/top5 (DB join + WebHDFS text previews + media URLs); images and videos stream separately via /api/media/article/{aid}/{filename}. Server-side WebHDFS follows the NameNode HTTP 307 redirect straight to the DataNode to keep NameNode off the byte path, and .flv videos are losslessly remuxed via ffmpeg -c copy -movflags +faststart (no re-encode, front-loaded moov index), cached by SHA-256, and streamed over HTTP 206 for instant seeking.

### 四、跨主机高可用、GTID 权衡与弹性扩缩容

#### Q15. 为什么视频中升主显示 28.1 ms、结尾卡片写 Sim 39 ms，而第 10 页说 2.21 秒和 24.83 ms？  `[推荐主答：Pablo]`
*（英文问法：Why does the demo video show 28.1 ms while the closing card says Sim 39 ms and Slide 10 says 2.21 s and 24.83 ms?）*

- **白话先懂原理**：答辩时看到三个不同的切换时间千万别慌，它们测的是三件完全不同的实验：
  • **① `28.1 ms` / `Sim 39 ms`（界面模拟升主）**：视频里点击网页红色按钮看到的 `28.1 ms`（以及结尾卡片 `Sim 39 ms`，即 12 月 22 日模拟基准中位数 `38.7 ms`），是界面触发的模拟切换——MySQL 进程其实没关，跳过了心跳故障检测，纯测切换路由的动作；
  • **② `2.21 s`（2,206.2 ms，真实容器宕机实验）**：我们在外部真执行 `docker stop ddb-dbms1` 强行杀掉主机 1 的主库容器，从**第 1 次心跳失联起算**经过一个 1.5 秒周期发生第 2 次失联并复核确认（共 `1.54 s` 触发切主）+ **`24.83 ms`** 备库升主，一直计时到客户端在主机 2 成功读回全部 5,957 名北京用户才算恢复；
  • **③ `1.19 s`（安全回切）**：老主库重启后经 GTID 校验无分叉、追平故障期新事务并切回的耗时。（视频里 Be-Read 重建 2.12 秒 vs 第 8 页基准快照 2.34 秒，也是两次独立运行的正常波动。）
- **答辩严谨回答（中文）**：这是三组不同实验指标：（1）28.1 ms 是录屏当天点击界面「模拟升主」的单次实测，结尾卡片上的 Sim 39 ms（38.7 ms）是 12 月 22 日模拟基准中位数——两者均跳过心跳检测且主库进程仍在运行；（2）2.21 秒（2,206.2 ms）是独立执行的真实宕机实验（docker stop ddb-dbms1），包含从首次心跳失联起算的 1.54 秒检测（等待 1.5 秒间隔后第二次失联并复核）与 24.83 ms 备库升主，直至在 qjh002 上成功验证读出 5,957 名北京用户；（3）1.19 秒是主库重启后的 GTID 校验回切耗时。（同理，视频中 Be-Read 实测 2.12 s 与 12 月 22 日基准快照 2.34 s 也是两次独立运行的正常波动。）
- **英文速答参考**：28.1 ms (live video) and 38.7 ms (Dec 22 benchmark) measure UI-triggered simulated promotion only, skipping detection while MySQL stays up. 2.21 s is our separate real docker stop ddb-dbms1 outage test—1.54 s from the first missed probe (one 1.5 s sweep + second miss + confirmation) plus 24.83 ms promotion until 5,957 Beijing users read cleanly—followed by 1.19 s GTID failback.

#### Q16. 为什么选择异步 GTID 复制而非半同步（Semi-Sync）或 Group Replication（Paxos）？已提交数据会丢吗？  `[推荐主答：Pablo]`
*（英文问法：Why use asynchronous GTID replication instead of MySQL Semi-Sync or Group Replication (Paxos)? Could an acknowledged write be lost?）*

- **白话先懂原理**：这道题直接拆成四个最清晰的小点回答，老师听了立刻知道你真懂分布式系统：
  • **① 已提交数据会丢吗？（异步 GTID vs 半同步 & `RPO > 0`）** **是的，可能丢！** 异步 GTID 下，主库提交完立刻回复用户，后台把 binlog 发给备库——如果主库在最新几毫秒变更还没传给备库时突然断电，那笔最新提交就会丢失（行业称 **`RPO > 0`**，即恢复点目标大于零）。换**半同步复制（Semi-Sync）**要求主库每次提交必须等对端备库收到 binlog 回信才回复用户，能大幅降低丢数风险，但代价是每一次提交和每一轮 XA 都要多付一次跨机网络往返（RTT），拖慢日常写入。
  • **② 什么是「脑裂（Split-Brain）」与「隔离（Fencing）」？** 脑裂就是主备两台库在同一时间**都认为自己是可写主库**、各自对外写两本冲突的账（例如两台主机间网线断了但老主库其实没死，备库升主的同时还有人继续往老主库写）。彻底防网络分区脑裂需要外部**隔离（Fencing）**——升主前强制切断老主库的电源或网络，确保老主库绝不再写。
  • **③ 为什么 Paxos / MySQL Group Replication 至少要 3 台物理机（2 台不行）？** 多数派投票规则要求「过半同意才能当主」：**3 台机**过半需 **2 票**，1 台断网后剩下 2 台合法选主，孤立的 1 台自动停写，天然防脑裂；而 **2 台机**过半必须 **2 票全票**——网一断，各自只有 1 票，要么全停写（没高可用），要么允许 1 票当主（直接脑裂）！我们实验室只有 2 台主机，所以不硬上 Paxos。
  • **④ 回切时怎么防「历史分叉」？** 假设老主库断电前多交了一笔未同步的 `AAA:101`，而备库顶班新写了 `BBB:1-3`，两边从第 100 笔后走出两条互不包含的岔路（历史分叉），强行切回会覆盖丢数据或卡死复制。我们回切严格分两步：第一步先跑 **`GTID_SUBSET(老主库, 备库)`** 查清绝无分叉（分叉就中止回切人工处理）；第二步确认无分叉后，反向同步并用 **`WAIT_FOR_EXECUTED_GTID_SET`** 阻塞等到老主库 100% 追平 `BBB:1-3` 再切回！
- **答辩严谨回答（中文）**：会的——异步 GTID 下，若主库在最新 binlog 送达备库前突然崩溃，已确认的写入可能丢失（RPO > 0），网络分区时也需要外部隔离（fencing）防脑裂。我们在双机环境下选择异步 GTID 出于两点工程权衡：（1）Paxos / Group Replication 至少需要 3 个独立故障域才能形成多数派仲裁，两台物理机无法自动防脑裂；（2）半同步会在每次提交和 XA 阶段叠加跨主机同步 RTT。回切时系统先用 GTID_SUBSET(旧主库, 备库) 检测回归主库是否含有分叉历史（一旦分叉即中止回切而非静默覆盖），确认无分叉后再从备库反向复制并用 WAIT_FOR_EXECUTED_GTID_SET 等待追平所有故障期间新写入。
- **英文速答参考**：Yes—with async GTID, commits not yet shipped before an abrupt crash can be lost (RPO > 0), and network partitions need external fencing to prevent dual-primary split-brain. We chose async GTID because 2 hosts cannot form a 3-node Paxos quorum (2-of-3 tolerates 1 partition; 2-of-2 cannot) and semi-sync adds cross-host RTT to every commit/XA phase. On failback, GTID_SUBSET catches any divergent history on the returning primary before WAIT_FOR_EXECUTED_GTID_SET confirms full catch-up.

#### Q17. 如果整台物理机（例如 qjh000）断电宕机，系统能自动存活吗？  `[推荐主答：Liam / Pablo]`
*（英文问法：Does this system survive losing an entire physical host—like unplugging qjh000?）*

- **白话先懂原理**：要分清「**单个数据库容器挂了**」和「**主机 1 整台物理机拔电源**」：
  • **单数据库容器故障（可自动恢复）**：不管是主机 1 的 `DBMS1` 还是主机 2 的 `DBMS2` 容器挂了，因为它们的热备库都在**对端另一台物理机**上，系统能在约 2.2 秒自动切过去继续服务。
  • **整台主机 1（`qjh000`）断电（控制面会中断）**：负责路由、缓存和目录调度的三件套——单实例协调器、Redis 和 HDFS NameNode（统称**控制面 Control Plane**）目前都跑在主机 1 上，整机断电它们会一起停服。这是两机实验架构的客观边界。
  • **生产级 3+ 台主机怎么消除控制面单点？** ① 协调器用 3+ 节点 **Raft/etcd** 存目录与事务日志；② 缓存用 **Redis Sentinel（哨兵）**——至少 3 个哨兵盯梢主从 Redis，主 Redis 挂了多数哨兵投票自动把从库升主并通知协调器切地址；③ 媒体目录用 **HDFS NameNode HA + JournalNodes**——一主一备两台 NameNode 共用至少 3 台 JournalNodes 存目录变更日志（每次改目录过半落盘、备机实时同步），主 NameNode 挂了备机无缝接管且绝不目录脑裂。
- **答辩严谨回答（中文）**：单个 MySQL 主库容器宕机可自动在 2.2 秒左右切换到对端主机备库；但如果 qjh000 整机失联，部署其上的单实例协调器、Redis 和 HDFS NameNode 也会中断，仍存在控制面单点。生产级演进需要在至少三台主机上部署多副本协调器、Redis Sentinel 与基于 JournalNodes 的 HDFS NameNode HA。
- **英文速答参考**：A single MySQL container crash recovers automatically in ~2.2 s via the opposite-host standby. Losing all of qjh000 would interrupt the single Coordinator, Redis, and HDFS NameNode (control plane). In production across 3+ hosts, we would deploy Raft-backed coordinators, Redis Sentinel (quorum-based automatic Redis failover), and HDFS NameNode HA backed by 3+ JournalNodes.

#### Q18. 加入 DBMS3 具体迁移了哪些数据？这和跨数据中心迁移有什么区别？  `[推荐主答：Pablo]`
*（英文问法：What exactly moved when adding DBMS3, and how is that different from cross-DC migration?）*

- **白话先懂原理**：我们实现了**两种不同层次**的迁移，正好分别对应加分项 A2/A3 和 A4：
  • **① 分片级弹性扩缩容（`+DBMS3` 900.8 ms / `-DBMS3` 优雅排空 1,007.9 ms）**：把 4 个分片一共 **11,022 行**从 `DBMS2` 搬到 `DBMS3`（两台都在主机 2 `qjh002` 上），包括**成对绑定**的科技文章 `article_technology`（5,500 行）和科技统计 `beread_technology`（5,500 行——如果不成对搬走，以后查科技类 `Article ⋈ Be-Read` 就得跨节点搬数据），加上周榜 `popular_weekly`（17 行）和月榜 `popular_monthly`（5 行）。
  • **② 真正的跨物理主机迁移（`DC1 qjh000 → DC2 qjh002`，49.0 ms）**：执行带 `WHERE` 条件的 `UPDATE user SET region='Hong Kong' WHERE uid='...'` 时，系统通过 XA 2PC 把这位用户本人和他在 `user_read` 表里的全部派生阅读记录一起原子搬到主机 2——如果不连带搬走阅读记录（造成孤立阅读），以后按同地假定查 `User ⋈ Read` 会直接查出 **0 行**！
- **答辩严谨回答（中文）**：我们同时实现了两种迁移：一是分片级弹性扩缩容（+DBMS3 900.8 ms / -DBMS3 排空 1,007.9 ms），在同属 qjh002 的 DBMS2 与 DBMS3 间成组迁移 4 个分片共 11,022 行（科技文章 5,500、科技 Be-Read 5,500、周榜 17、月榜 5），成对搬迁保障文章与统计本地连接；二是真正的跨物理主机迁移（DC1 qjh000 ↔ DC2 qjh002），通过 UPDATE user SET region='Hong Kong' WHERE uid='...' 经 XA 2PC 原子搬迁该用户及其全部派生阅读记录，耗时 49.0 ms。
- **英文速答参考**：+DBMS3 / -DBMS3 moves 4 fragments (paired article_technology 5,500 + beread_technology 5,500 so Article ⋈ Be-Read stays local, plus 22 weekly/monthly ranks = 11,022 rows) between DBMS2 and DBMS3 on qjh002 in 900.8 / 1,007.9 ms. True cross-host migration (qjh000 → qjh002) is demonstrated by UPDATE user SET region='Hong Kong' WHERE uid='...', moving User and derived user_read rows via XA in 49.0 ms so no reads become orphaned.

#### Q19. 分片迁移期间如何防止并发写入被误删？协调器重启后动态分片路由会丢吗？  `[推荐主答：Pablo]`
*（英文问法：How do you prevent concurrent writes from being lost or deleted during fragment migration—and what survives a coordinator restart?）*

- **白话先懂原理**：先说清楚**不加防线会出什么事故**：假设把 `DBMS2` 的 5,500 篇科技文章搬到 `DBMS3`——① 先复制 5,500 篇过去；② 搬到一半时，有新请求往 `DBMS2` 插了**第 5,501 篇**科技文章；③ 复制完如果图省事执行宽泛删除 `DELETE FROM article WHERE category='technology'`，就会把没搬过去的第 5,501 篇一锅端误删、数据永久消失！此外如果分片目录只放内存，搬完家协调器一重启就会失忆跑回老节点找数据。
  **我们的 4 层防线把两个坑彻底填平**：
  1. 全局读写门 **`OperationGate(write=True)`** 排空在途请求并让新请求短暂排队（不到 1 秒），消除边搬边写竞态；
  2. 包在单一 **MySQL XA 事务**内：源库 `SELECT ... FOR UPDATE` 锁行，分批用严格 `INSERT`（不用 `REPLACE`）复制到目标库；
  3. 从目标库把刚写入的批次**整行回读、逐列比对**确认一字不差（比只核对主键存在更严！）；
  4. 只按核验通过的精确主键执行 **`DELETE WHERE pk IN (...)`** 并核对删除行数 `rowcount == len(keys)`，最后原子更新宿主机持久化磁盘卷（`ddb_coordinator_state`）里的 **SQLite 分片目录**——实测扩容后立刻重启协调器，三节点下查文章总数照样精确等于 **10,000**！
- **答辩严谨回答（中文）**：OperationGate 在亚秒级迁移窗口内排空在途请求并暂停新请求，彻底消除迁移竞态。整个搬迁封装在单一 XA 事务内：分批复制、目标端回读核验主键、按核验主键精确删除源行（绝不做宽泛范围删），并原子持久化更新 SQLite 分片目录卷（ddb_coordinator_state）。我们在扩容后实测重启协调器，系统自动恢复 3 节点目录并精确返回 10,000 篇文章。
- **英文速答参考**：OperationGate drains in-flight work and pauses new traffic during the sub-second transfer so concurrent writes cannot race with migration. Inside one XA transaction we lock source rows (FOR UPDATE), batch-INSERT to target, read back and verify full row equality column-by-column, delete only verified source keys via WHERE pk IN (...) (never a broad category delete that could wipe new rows), and persist placement in the SQLite volume—surviving coordinator restart with COUNT=10,000.

### 五、批量导入、测试验证与工程细节

#### Q20. 为什么用 LOAD DATA LOCAL INFILE 而不是批量 INSERT？批量导入的事务模型与在线 XA 有何不同？  `[推荐主答：Liam]`
*（英文问法：Why did you choose LOAD DATA LOCAL INFILE over batched INSERT, and how does bulk load durability differ from online XA?）*

- **白话先懂原理**：批量导入是系统正式对外服务前，把 102 万条初始数据灌进空表的离线初始化步骤。普通做法哪怕把每 2,000 行拼成一条批量 `INSERT`，MySQL 仍要反复解析海量 SQL 文本并做约束校验（23.02 秒）；而 MySQL 原生命令 **`LOAD DATA LOCAL INFILE`** 先流式切出每台分片的 `.tsv` 数据文件，在两台主机并行直灌进表里（导入期临时关闭唯一/外键重复校验），绕过 SQL 解析瓶颈，**18.22 秒**导完（读表吞吐 57,277 行/秒），比 2,000 行批量写入快 **1.26 倍**（省时 21%）。**为什么批量导入不用 XA？** 因为离线初始化面对的是静态原始数据集——万一中途断电，清空表重跑一次即可，随后再算 `Be-Read` 和榜单；而系统上线后用户的每次实时增删改不可重来，因此所有在线业务写入全部严格走 **XA 2PC** 原子事务。
- **答辩严谨回答（中文）**：并行 LOAD DATA LOCAL INFILE 在 18.22 秒内导入 102 万行（读表吞吐 57,277 行/秒），绕过 SQL 解析开销，速度达到批量 INSERT（23.02 秒）的 1.26 倍（耗时缩短 21%）。批量导入定位为上线前的离线初始化维护步骤（若中断可清表重跑，随后重建 Be-Read 与榜单），而在线业务写入全部走严格的 XA 2PC 协议。
- **英文速答参考**：Parallel LOAD DATA LOCAL INFILE ingests 1.02M rows in 18.22 s (1.26× faster than 2,000-row batched INSERT at 23.02 s, 21% shorter) by bypassing SQL parsing. It is an offline initialization step (truncate and rerun cleanly if interrupted), whereas irreversible online DML uses strict XA 2PC.

#### Q21. 你们如何通过自动化测试与双机实测验证系统正确性？  `[推荐主答：Liam]`
*（英文问法：How did you verify system correctness across both unit tests and the live two-host cluster?）*

- **白话先懂原理**：我们同时建设了「本地秒级自动单测」和「双物理机真机实测」两道质量防线：
  • **① 本地 36 项单元测试（0.35 秒全通过）**：用内存 SQLite 和模拟 MySQL XA、GTID、WebHDFS 响应的**协议模拟桩（测试替身）**，自动覆盖分片裁剪、关裁剪去重、`DISTINCT`、`OFFSET/LIMIT`、XA 崩溃恢复和备库升主保护。**为什么必须用模拟桩？** 因为真机上几乎没法精准在「XA 决策落盘后、第二台库提交前」那一毫秒拔电，而测试替身可以 0.35 秒确定性复现这些极端崩溃现场，每次改代码都能防回归。
  • **② 双物理机真机实测（`qjh000` + `qjh002`）**：12 月 22 日跑完完整加固快照（`verified_revision_results.json`），12 月 23 日合并 PR #2 后又重跑了全链路**冒烟检查 `smoke_test.py`**（把核心增删改查快速通跑一遍确认通电无故障）、双副本核对 `check_replicas.py` 和 10 组交替 `compare_q4.py`（`7,259.62 ms` vs `7.05 ms` = `1,029.4×`，原始数据保存在 `post_pr2_verification_2026_12_23.json`）。
- **答辩严谨回答（中文）**：本地维护 36 项自动化单元测试（0.35 秒跑完），覆盖裁剪去重、DISTINCT、分页、XA 崩溃恢复与主备隔离；在双物理机（qjh000 + qjh002）实测中，全部通过 smoke_test、check_replicas、30,496 文件全量 SHA-256 校验、真实 docker stop 故障观测以及 10 组交替 Q4 公平对照（12 月 22 日 1,030.7 倍，PR2 合并后 12 月 23 日复测 1,029.4 倍）。
- **英文速答参考**：We verify with 36 automated unit tests using SQLite and protocol doubles (0.35 s, deterministically testing mid-XA crashes and HA promotion guards) plus full two-host live runs on qjh000 & qjh002: smoke_test, check_replicas, 30,496-file SHA-256 media_audit, real docker stop observe_ha, and paired compare_q4 (1,030.7× Dec 22; 1,029.4× post-PR2 Dec 23 in post_pr2_verification_2026_12_23.json).

#### Q22. 如果再给一个月时间，你们最优先做哪三项架构升级？  `[推荐主答：Liam / Pablo]`
*（英文问法：If you had one more month, what would be your top three architectural improvements?）*

- **白话先懂原理**：这种开放架构题按优先级答清三点（每点讲清「解决什么瓶颈 + 具体怎么做」），最能展现工程深度：
  • **① 消除单机控制面单点（`Raft/etcd` + `HDFS NameNode HA`）**：当前主机 1 整机断电会连带中断单实例协调器与 NameNode；升级成 3+ 台物理机后，用 **Raft/etcd** 多数派集群持久化分片目录与 XA 日志，配合基于 JournalNodes 的 **HDFS NameNode HA**，实现整机拔电不中断服务。
  • **② 不停写的大规模在线迁移（分片级锁 + `CDC`）**：当前迁移 1.1 万行只暂停写入不到 1 秒完全可接受，但若未来单分片有 1 亿行，暂停写入半小时业务就瘫了！升级方向是把全局 `OperationGate` 细化成分片级锁，并引入 **CDC（Change Data Capture，变更数据捕获）**——后台慢慢搬存量数据的同时，持续监听源库 binlog 把搬迁期间的新增改动同步追到目标库，最后只需几毫秒无缝切换路由，做到真正不停写迁移。
  • **③ 自动硬件隔离防脑裂（`STONITH`）+ 可选零丢失（`RPO = 0`）**：网络分区时为防失联老主库复活双写，接入带外电源/网络切断机制 **STONITH**（直译「一枪干掉失联节点」，升主前确保旧主库物理断电/断网）；同时为高价值关键表开启**可选半同步复制**，等备库落盘回信再返回用户，实现零数据丢失（`RPO = 0`）。
- **答辩严谨回答（中文）**：（1）控制面高可用：将 XA 决策日志与分片目录迁移至 3+ 节点 Raft/etcd 集群，并启用 HDFS NameNode HA，消除单机控制面单点；（2）细粒度分片级锁与基于 CDC 的在线双写迁移，使大规模分片搬迁期间不阻塞写流量；（3）接入外部 STONITH 隔离机制，并为高价值表提供可选半同步复制以实现零 RPO。
- **英文速答参考**：Top three upgrades: (1) Raft/etcd-backed coordinator state and HDFS NameNode HA across 3+ hosts to remove control-plane SPOFs; (2) per-fragment locking and binlog/CDC-based online migration so moving 100M-row shards never pauses writes; (3) external STONITH fencing (hard power/network cutoff on partitions) and optional semi-sync replication for zero-RPO critical tables.

---
[完整学术报告与操作手册](report/report_and_manual.pdf)  /  [12/22 双机快照](report/verified_revision_results.json)  /  [12/23 复测快照](report/post_pr2_verification_2026_12_23.json)  /  [部署核对清单](DEMO_CHECKS.md)  /  [英文演示视频](demo_walkthrough_en.mp4)
