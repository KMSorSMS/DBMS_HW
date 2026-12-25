#!/usr/bin/env python3
"""Single-source generator for the beginner-friendly Chinese defense handbook:
  - DEFENSE_PRESENTER_GUIDE_ZH.md
  - DEFENSE_PRESENTER_GUIDE_ZH.pdf (illustrated book-grade tutorial via headless Chrome)

Design guarantees:
  1. Single source of truth: Chapters 1-4 render BOTH Markdown and HTML/PDF from the same
     Python structures so MD and PDF never drift.
  2. Zero raw Markdown leaks in PDF: md_inline_to_html() converts **bold**, *italic*,
     `code`, and [links](url) cleanly, enforced by a strict post-render assertion.
  3. Zero upfront glossary table & zero cross-section callbacks: every technical term is
     explained naturally inline where it appears, and every Q&A is 100% self-contained.
  4. 100% verbatim synchronization with scripts/defense_content.py so scripts/check_defense.py
     passes on both DDB_Defense_EN.pptx and DDB_Defense_ZH.pptx.
"""
import base64
import html as html_lib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import defense_content as dc  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
DIAG_ZH = ROOT / "slides_assets" / "v4" / "zh"


# =============================================================================
# Inline Markdown -> HTML converter + strict zero-leak assertion
# =============================================================================

_CODE_SPLIT_RE = re.compile(r"(`[^`\n]+`)")
_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_BOLD_RE = re.compile(r"\*\*([^*\n]+?)\*\*")
_ITALIC_RE = re.compile(r"(?<!\*)\*([^*\n]+?)\*(?!\*)")


def md_inline_to_html(text: str) -> str:
    """Safely convert inline Markdown (`code`, **bold**, *italic*, [a](b)) to HTML,
    including **bold** spans that wrap inline `code`."""
    codes: list[str] = []

    def _stash_code(m: re.Match) -> str:
        idx = len(codes)
        codes.append(f"<code>{html_lib.escape(m.group(1))}</code>")
        return f"\x00CODE{idx}\x00"

    stashed = re.sub(r"`([^`\n]+)`", _stash_code, text)
    escaped = html_lib.escape(stashed)
    escaped = _LINK_RE.sub(lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', escaped)
    escaped = _BOLD_RE.sub(r"<strong>\1</strong>", escaped)
    escaped = _ITALIC_RE.sub(r"<em>\1</em>", escaped)
    for idx, code_html in enumerate(codes):
        escaped = escaped.replace(f"\x00CODE{idx}\x00", code_html)
    return escaped


def assert_no_raw_markdown(html_doc: str) -> None:
    """Fail loudly if any raw ** or backtick leaked outside <style>, <pre>, or <code>."""
    cleaned = re.sub(r"<style>.*?</style>", "", html_doc, flags=re.S)
    cleaned = re.sub(r"<pre[^>]*>.*?</pre>", "", cleaned, flags=re.S)
    cleaned = re.sub(r"<code[^>]*>.*?</code>", "", cleaned, flags=re.S)
    bad_bold = cleaned.count("**")
    bad_tick = cleaned.count("`")
    if bad_bold or bad_tick:
        raise RuntimeError(
            f"Raw Markdown leak detected in PDF HTML! raw '**'={bad_bold}, raw '`'={bad_tick}"
        )


def img_b64(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


# =============================================================================
# Shared Structured Content for Chapters 1 & 2 (renders BOTH MD and HTML/PDF)
# =============================================================================

CHAPTER_1_BLOCKS = [
    {"type": "chapter", "title": "第一章：从零看懂全局——这门作业要做什么？我们搭了一套什么系统？"},

    {"type": "section", "title": "1.1 题目背景与五张核心表：各看一行真实样例就秒懂"},
    {
        "type": "p",
        "text": (
            "想象一个像知乎或学术资讯网站一样的在线阅读平台：来自**北京（Beijing）**和**香港（Hong Kong）**的读者每天都在上面看文章、点赞、评论和分享。"
            "这个平台同时要管两类截然不同的数据："
        ),
    },
    {
        "type": "bullets",
        "items": [
            (
                "**第一类：结构化表格数据（5 张整整齐齐的关系表）**——就像严格规定好列名的 Excel 表格，适合存进**关系型数据库管理系统（DBMS，Database Management System；我们用的是行业主流的 MySQL 8.0）**。"
                "用户和程序通过 **SQL**（结构化查询语言，一种接近英语的标准数据库指令）向数据库发命令，完成增删改查、汇总统计，或者按共同编号把几张表拼在一起查（叫 **JOIN 关联查询**）。"
                "每张表都有一列叫**主键（Primary Key）**，相当于每一行独一无二的「身份证号」，绝不能重复。"
            ),
            (
                "**第二类：非结构化大文件（正文、图片、视频）**——每篇文章除了标题和作者，还配有一份 `.txt` 正文文本、若干 `.jpg` 图片（全套共 **19,987 张**，平均每篇约 2 张），其中约 5% 的文章还附带一段 `.flv` 视频（共 **509 段**）。"
                "三类文件合计 **30,496 个文件**，逻辑总大小 **15.57 GiB**（计算机按 1024 进制算的吉字节，折合日常按 1000 进制算约 **16.72 GB**）。"
            ),
        ],
    },
    {
        "type": "p",
        "text": (
            "老师提供的数据生成脚本帮我们造出了前 **3 张基础表**（用户、文章、阅读记录），但最后 **2 张统计表**（文章被阅读汇总、热门排行榜）一开始是空的，必须由我们的系统自己从 100 万条阅读记录里算出来并持续维护。"
            "下面把这 5 张表各拿一行真实结构摆出来，一眼就能看明白谁存什么、以及为什么 `User` 和 `Read` **根本不是同一张表**："
        ),
    },
    {
        "type": "table",
        "headers": ["表名（库里实际表名）", "数据量", "主键（身份证列）", "一行真实数据长什么样（关键列节选）", "特别注意"],
        "rows": [
            [
                "**User** (`user`)",
                "10,000 行",
                "`uid`",
                "`uid='101'`, `name='Alice'`, **`region='Beijing'`**, `dept='CS'`, `obtainedCredits=42`",
                "存「人」的档案，自带地区列 `region`（Beijing 或 Hong Kong）。",
            ],
            [
                "**Article** (`article`)",
                "10,000 行",
                "`aid`",
                "`aid='2048'`, `title='title2048'`, **`category='science'`**, `text='text_a2048.txt'`, `image='img1.jpg,...'`, `video='v.flv'`",
                "只存文章「名片」（也叫**元数据 Metadata**）和文件名指针，不把大照片/大视频塞进 MySQL。",
            ],
            [
                "**Read** (`user_read`)",
                "1,000,000 行",
                "`id`",
                "`id='r8821'`, **`uid='101'`**, **`aid='2048'`**, `readTimeLength=35`, `agreeOrNot=1`, `commentOrNot=0`, `shareOrNot=1`",
                "存每一次「阅读动作」（1 人可读上百篇）。**注意：它自己没有 `region` 地区列！**",
            ],
            [
                "**Be-Read** (`be_read`)",
                "10,000 行（衍生）",
                "`aid`",
                "`id='br2048'`, **`aid='2048'`**, `readNum=112`, `readUidList='101,305,...'`, `agreeNum=28`, `commentNum=9`, `shareNum=6`",
                "原始数据里为空；汇总每篇文章累计被阅读/点赞/评论/分享的**次数**及用户列表。",
            ],
            [
                "**Popular-Rank** (`popular_rank`)",
                "139 期（衍生）",
                "`id`",
                "`id='daily_1506...'`, **`temporalGranularity='daily'`**, `articleAidList='2048,519,99,4102,77'`",
                "原始数据里为空；按日（117 期）/周（17 期）/月（5 期）记录每期最火的前 5 篇文章 ID。",
            ],
        ],
    },

    {"type": "section", "title": "1.2 为什么不能全塞进一台普通 MySQL？一条请求的三条通路"},
    {
        "type": "p",
        "text": (
            "如果把 100 万条阅读记录和 16.72 GB 图片视频全部硬塞进一台普通 MySQL，立刻会撞上三个死穴："
            "① **单机扛不住、坏了全瘫**——一台机器断电或崩溃，整个平台直接下线；"
            "② **大媒体拖垮表格查询**——把几百兆视频和上万张图片塞进数据库，会把 MySQL 用来加速表格查询的内存挤爆；"
            "③ **跨地域延迟高**——两地读者全挤去连远端同一台机器，网络绕路慢。"
        ),
    },
    {
        "type": "p",
        "text": (
            "因此，分布式数据库的核心思路是「**分工合作 + 就近存放 + 互相备份**」。"
            "我们在所有数据库前面写了一个 Python 总调度大脑——**协调器（Coordinator）**。"
            "当一位北京读者点开一篇科技文章时，协调器会自动把这一次请求拆成三条互不拖累的通路："
        ),
    },
    {
        "type": "figure",
        "img": "diag_s02.png",
        "dark": False,
        "width": "100%",
        "caption": "图 1：北京读者打开一篇科技文章时，协调器自动将请求分流至 DBMS1（人+读同地）、DBMS2（文章元数据）与 HDFS（大文件流式传输）",
    },
    {
        "type": "bullets",
        "items": [
            "**通路 1（北京用户档案 + 他的阅读记录 → `DBMS1`）**：把北京用户的资料和他的阅读记录放在北京节点同一台库里，以后做 `User` 和 `Read` 的关联查询完全在本地完成，不用跨网线搬数据。",
            "**通路 2（科技类文章名片 → `DBMS2`）**：MySQL 里只存轻巧的标题、分类、作者和文件路径，几毫秒即可查回。",
            "**通路 3（正文、图片、视频大文件 → `Hadoop HDFS`）**：全部交由专门的分布式文件系统保存并通过**流式传输**（像在线视频那样边传边看，不用等整段下载完）直接发给前端，彻底不侵入 MySQL。",
        ],
    },

    {"type": "section", "title": "1.3 两台物理机、十个 Docker 容器：我们的真实集群长什么样？"},
    {
        "type": "p",
        "text": (
            "我们在实验室的**两台真实 Linux 物理服务器**上搭起了整套系统：主机 1 叫 **`qjh000`**（模拟**北京数据中心 `DC1`**，`DC` 就是 Data Center 数据中心的缩写），"
            "主机 2 叫 **`qjh002`**（模拟**香港数据中心 `DC2`**）。"
            "为了在一台物理机上干净地同时运行多个互不打架的软件，我们把每个组件都装进了独立的 **Docker 容器**（可以理解成彼此隔离的轻量化独立运行盒），两台主机一共运行了 **10 个容器**："
        ),
    },
    {
        "type": "figure",
        "img": "diag_s03.png",
        "dark": True,
        "width": "100%",
        "caption": "图 2：DC1（qjh000）与 DC2（qjh002）上的 10 个容器分布、跨机 SQL/XA 通信、交叉 GTID 热备与 HDFS 双副本",
    },
    {
        "type": "bullets",
        "items": [
            (
                "**1 个总调度大脑 + 随身小账本（主机 1：`Coordinator`，端口 `:28080`）**："
                "端口 `:28080` 就是对外开门的「网络门牌号」，网页监控控制台、SQL 工作台和命令行客户端全都连这一个入口。"
                "协调器自己还挂了一个轻量级本地数据库文件 **SQLite**（相当于协调器贴身带着的「随身小账本」，存在持久化硬盘卷里），专门记两件重启也不能忘的事：① 哪块分片目前归哪台 MySQL 管（「11 分片目录」）；② 跨机器写入事务进行到哪一步（「提交决策日志」）。"
            ),
            (
                "**1 个高速记忆本（主机 1：`Redis 7` 内存缓存）**："
                "把刚刚算出来的热门查询结果暂存在超快的服务器内存里。下次有人查同一条语句，不用麻烦 MySQL 重新算，0.2–1 毫秒直接吐回结果。"
            ),
            (
                "**5 台 MySQL 8.0 数据库实例（DBMS）**："
                "`DBMS1`（主机 1）和 `DBMS2`（主机 2）是日常干活的两台主力库；"
                "`DBMS1-Standby`（放在主机 2）和 `DBMS2-Standby`（放在主机 1）构成了**交叉热备**——意思就是把主机 1 主库的实时影子备份放在对端主机 2、把主机 2 主库的实时影子备份放在对端主机 1，两台备库时刻开机同步跟跑（平时延迟 `0 秒`），一旦哪台主库突然**宕机**（机器故障停机），对端物理机上的热备库就能立刻顶班；"
                "此外主机 2 还预留了平时空闲待命的 **`DBMS3`**，专门用来一键演示在线扩容和优雅下线。"
            ),
            (
                "**3 个分布式媒体网盘容器（`Hadoop HDFS 3.3.6`）**："
                "HDFS 是专门存海量照片、视频、大文本的分布式文件系统。主机 1 跑着 **NameNode（总目录管家，只记录每个文件被切成的「文件块」存在哪台机器，不存文件内容本身）**，"
                "主机 1 和主机 2 各跑一台 **DataNode（真正把文件块存进硬盘的数据仓库，`DN1` + `DN2`）**。"
                "我们开启了**双副本策略（`RF=2`，Replication Factor = 2）**，全部 30,496 个媒体文件在两台物理机上各存完整一份。"
            ),
        ],
    },
    {
        "type": "callout",
        "title": "对照课程评分清单：我们 100% 做齐了全部 5 项必做（F1–F5）+ 全部 4 项加分（A1–A4）",
        "text": (
            "**必做核心功能**：`F1` 按规分片并批量导入 102 万行表数据与 30,496 个 HDFS 媒体文件；"
            "`F2` 支持分布式增删改查与跨站多表 JOIN 优化；"
            "`F3` 从 100 万条阅读计算并实时维护 `Be-Read` 统计表；"
            "`F4` 按日/周/月查询 Top-5 热门文章并展示正文、图片与视频；"
            "`F5` 实时 Web 控制台监控五台数据库、分片目录与 HDFS 状态。  \n"
            "**选做高分加分项**：`A1` 跨物理机热备自动容错与安全回切；"
            "`A2` 在线加入新节点扩容（`+DBMS3`）；"
            "`A3` 零丢失优雅下线节点（`-DBMS3`）；"
            "`A4` 跨物理数据中心（`qjh000 → qjh002`）在线迁移用户及其全部派生阅读记录。"
        ),
    },

    {"type": "section", "title": "1.4 实战漫游：在网页点一下按钮，后台 10 个容器怎么接力？"},
    {
        "type": "p",
        "text": "光看静态架构图还不够，下面用「**一次读**」和「**一次写**」两个最日常的按钮点击，带你亲眼走一遍请求在后台是怎么跑的：",
    },
    {
        "type": "two_col",
        "left_title": "场景 A（一次读）：点开「日榜 Top-5 热门文章」",
        "left_text": (
            "1. 浏览器把请求发给主机 1 的协调器（`:28080`）。\n"
            "2. 协调器先问旁边的 **Redis 7**：「今天日榜有没有现成缓存？」如果有，**0.19–0.36 毫秒**直接返回；如果没有（第一次「冷查」），继续往下走。\n"
            "3. 协调器查自己的 **SQLite 分片目录**，知道日榜（`daily`）全放在 **`DBMS1`**，于是只去问 `DBMS1` 拿到前 5 篇文章的编号 `aid`。\n"
            "4. 拿到 5 个 `aid` 后，协调器去它们各自所属的 MySQL 节点（如果日榜里包含科技文章，就同时查 `DBMS1` 和 `DBMS2`）拉出标题、作者、统计数字和媒体文件名。\n"
            "5. 协调器通过 **WebHDFS** 问 NameNode 文件在哪，直连 DataNode 取回这 5 篇文章的 `.txt` 正文预览——整个接口在 **16.6–32.1 毫秒**内返回给浏览器。\n"
            "6. 浏览器把文字卡片展示出来，同时按图片和视频 URL 单独去拉 `.jpg` 高清图和流式播放 `.flv → MP4` 视频。"
        ),
        "right_title": "场景 B（一次写）：新增一篇「科学类文章」",
        "right_text": (
            "1. 写入请求到达主机 1 的协调器，协调器查 **SQLite 目录**发现：科学类文章要求在 **`DBMS1` 和 `DBMS2` 双副本存放**，必须同时改两台物理机。\n"
            "2. 协调器先在全局操作门 **`OperationGate`** 拿到写入排他权（让其他写操作排队，避免互相打架），并在 SQLite 小账本里先记一条「待处理（`commit=false`）」。\n"
            "3. **第一阶段（Prepare 准备）**：通知主机 1 的 `DBMS1` 和主机 2 的 `DBMS2` 先各自把新文章写入硬盘日志锁好（但暂不公开），两边都汇报「准备好了」。\n"
            "4. **落盘决策**：协调器在 SQLite 小账本里把这条记录强制刷盘改成「决定提交（`commit=true`）」。\n"
            "5. **第二阶段（Commit 提交）**：通知两台 MySQL 正式生效；随后把 **Redis** 里 `article` 表的版本号加 1，旧缓存瞬间失效。\n"
            "6. 整个严格双机落盘过程耗时 **47.6 毫秒**；后台两台主库再通过 **GTID** 异步把新文章实时同步给对端主机上的两台热备库。"
        ),
    },
]


CHAPTER_2_BLOCKS = [
    {"type": "chapter", "title": "第二章：核心实现机制拆解——七个关键模块一次讲透"},

    {"type": "section", "title": "2.1 五张表怎么切分？「派生水平分片」、11 个分片与并行导入"},
    {
        "type": "p",
        "text": "新手最容易绕晕的三个词就是「水平分片」「派生水平分片」和「双副本」。对照下面图 3，用三句话就能彻底分清：",
    },
    {
        "type": "figure",
        "img": "diag_s04.png",
        "dark": False,
        "width": "100%",
        "caption": "图 3：五张关系表的水平分片、派生同地与科学类双副本（×2）规则——全部严格落实课程规范",
    },
    {
        "type": "numbered",
        "items": [
            (
                "**什么是「水平分片」？（`User` 用户表 & `Popular-Rank` 榜单表）**  \n"
                "就是把一张大表按「行」横着切成几段，每一段的列完全相同，只是按规则放到不同机器。"
                "`User` 表按 `region`（地区）切成 2 片：5,957 位北京用户放 `DBMS1`，4,043 位香港用户放 `DBMS2`；"
                "`Popular-Rank` 榜单按时间粒度 `temporalGranularity` 切成 3 片：117 期日榜（`daily`）放 `DBMS1`，17 期周榜（`weekly`）和 5 期月榜（`monthly`）放 `DBMS2`。"
            ),
            (
                "**什么是「派生水平分片」？（`Read` 阅读表 & `Be-Read` 统计表）**  \n"
                "`User` 存的是「人」（1 万行），`Read`（库里表名 `user_read`）存的是「每次阅读动作」（100 万行）——它们是两张完全不同的表！"
                "关键在于：`user_read` 表里**自己没有 `region`（地区）这一列**，只有用户编号 `uid`。"
                "系统在导入和写入每一条阅读记录时，会先查一下这个 `uid` 对应的用户在 `User` 表里是北京还是香港：北京用户的 565,705 条阅读就放 `DBMS1`，香港用户的 434,295 条阅读就放 `DBMS2`。"
                "这种**「自己不带分类列，但严格跟着另一张主表的位置去切分」**的做法，就叫**派生水平分片**。"
                "同理，`Be-Read` 自己没有 `category` 列，就严格跟着 `Article` 表切分。它的巨大好处是：**每个人的档案和他的阅读记录永远住在同一台机器上**，以后把两张表按共同编号拼起来查（数据库里用符号 **`⋈`** 表示 **JOIN 连接**，如 `User ⋈ Read`）完全不用跨网传数据！"
            ),
            (
                "**什么是「双副本（×2）」？（`Article` 科学类 & `Be-Read` 科学类）**  \n"
                "`Article` 按类别 `category` 切成 2 片：5,500 篇科技文章（`technology`）只在 `DBMS2` 存一份；而 **4,500 篇科学文章（`science`）同时在 `DBMS1` 和 `DBMS2` 各存一模一样的一份**（`Be-Read` 的科学类统计也同步双副本存放）。"
                "这样两台主机本地都有「当地用户 + 当地阅读 + 全部科学文章」，查科学类三表连接时各自在本地算完就行，性能直接飙升上千倍！"
            ),
        ],
    },
    {
        "type": "callout",
        "title": "算一下账：为什么总说我们管理着「11 个逻辑分片」？",
        "text": (
            "把 5 张表切出来的片数加起来正好是 **11 个逻辑分片**："
            "`User` 2 片（`user_beijing`, `user_hongkong`）+ "
            "`user_read` 2 片（`read_beijing`, `read_hongkong`）+ "
            "`Article` 2 片（`article_science` 双副本, `article_technology`）+ "
            "`Be-Read` 2 片（`beread_science` 双副本, `beread_technology`）+ "
            "`Popular-Rank` 3 片（`popular_daily`, `popular_weekly`, `popular_monthly`）= **11 个分片**！"
            "协调器的 SQLite 持久化目录里实时维护着这 11 个分片的最新归属节点。"
        ),
    },
    {
        "type": "p",
        "text": (
            "我们使用课程数据生成脚本并固定随机种子 **Seed 42**（固定随机数起点，保证每次生成完全一致的 102 万条数据，方便复现核验）。"
            "批量导入这 102 万行数据时，我们没有用慢吞吞的逐条 `INSERT` 语句，而是采用了 MySQL 原生并行 **`LOAD DATA LOCAL INFILE`**（把客户端切分好的数据文件直接高速灌入数据库，绕过反复解析 SQL 文本的开销），总计仅用 **18.22 秒**（比批量 `INSERT` 的 23.02 秒快 **1.26 倍**，省时 21%）。"
            "导入后立刻校验：`User ⋈ Read` 跨站连接精确返回 **1,000,000 行**（零丢失、零重复）；`Article` 虽然在两台机器硬盘上物理存了 `4,500 + 10,000 = 14,500` 行，但系统自动去重精确返回逻辑总数 **10,000 篇**。"
        ),
    },
    {
        "type": "figure",
        "img": "diag_s05.png",
        "dark": False,
        "width": "100%",
        "caption": "图 4：Seed 42 全量数据在 DBMS1 与 DBMS2 的实际比例分布与完整性校验结果",
    },

    {"type": "section", "title": "2.2 查询优化器与 Redis 7 缓存：Q4 到底是什么？为什么能快 1,030 倍？"},
    {
        "type": "p",
        "text": (
            "先把大家最常困惑的一个代号讲透：**答辩里反复提到的「Q4」到底是什么？**  \n"
            "为了科学评测我们的分布式查询优化器，我们在测试集里设计了 6 条由浅入深的标准 SQL 查询（编号 `Q1` 到 `Q6`）。其中 **Q4** 是最考验跨机三表连接能力的核心查询，它的真实 SQL 语句如下："
        ),
    },
    {
        "type": "code",
        "lang": "sql",
        "code": (
            "SELECT u.uid, u.name, a.aid, a.title, a.category, r.id AS read_id\n"
            "FROM user u\n"
            "JOIN user_read r ON u.uid = r.uid\n"
            "JOIN article a ON r.aid = a.aid\n"
            "WHERE a.category = 'science' AND r.agreeOrNot = 1\n"
            "ORDER BY read_id LIMIT 20"
        ),
    },
    {
        "type": "p",
        "text": (
            "**用大白话翻译 Q4**：把「用户表 `user` + 阅读记录表 `user_read` + 文章表 `article`」三张表按编号拼在一起，找出全站**所有「读了科学类文章（`category='science'`）并且点了赞（`agreeOrNot=1`）」的记录**，按阅读编号 `read_id` 从小到大排好序，只取最前面的 **20 条（`LIMIT 20`）**。"
        ),
    },
    {
        "type": "p",
        "text": (
            "用户只管像用单机数据库一样把 SQL 发给协调器。协调器先用 **`sqlglot`**（一个 SQL 解析工具库）把英文 SQL 拆成结构化的**抽象语法树（AST）**——就像给句子画主谓宾结构图一样看懂你要查哪张表、筛哪个地区、怎么排序——然后自动施加四层优化："
        ),
    },
    {
        "type": "bullets",
        "items": [
            "**① 分片裁剪（Partition Pruning）**：如果你查 `WHERE region = 'Beijing'`，协调器一看目录就知道北京用户全在 `DBMS1`，压根不去打扰 `DBMS2`。",
            "**② 副本去重（Replica Deduplication）**：查 `SELECT COUNT(*) FROM article` 时，规划器自动挑出刚好覆盖全部 1 万篇文章且不重叠的机器组合（例如 2 节点时只查 `DBMS2`；扩容 `DBMS3` 后查 1 个科学副本 + `DBMS3` 的科技分片），绝不把科学类双副本算两遍。",
            (
                "**③ 两阶段加权聚合下推（Two-Phase Aggregation Pushdown）**："
                "所谓**「下推（Pushdown）」**，就是把筛选、分组、计数、排序这些计算任务直接发给数据所在的 MySQL 本地算完，只把很少的汇总结果传回协调器，而不是傻傻地把几十万行原始数据拉回 Python 再算。"
                "对于跨分片分组统计（`GROUP BY`）和聚合函数，我们的 `_exec_distributed_aggregation` 会下推局部统计到各分片再全局合并；算平均值 `AVG` 时，每台库返回局部总和 `SUM` 和非空个数 `COUNT`，协调器用「总和 ÷ 总个数」算精确全局均值（避免把两地平均分直接相加除以二算错）。"
                "而对于带分页偏移（`OFFSET`）或全局去重（`DISTINCT`）的明细查询，`_scatter_sql` 会把分片 SQL 里的 `LIMIT/OFFSET` 先拿掉，汇总匹配行在协调器做完全局去重和排序后再精确切片，保证分页一页不偏。"
            ),
            (
                "**④ 副本感知的本地三表连接下推（Q4 从 7.40 秒降到 7.18 毫秒的秘密！）**："
                "为了做最公平的对照实验，我们**全程关闭 Redis 缓存**，先热身一轮，再把「混合方案」和「本地三表方案」交替跑 10 轮，并且每一轮都严格校验两者返回的 20 行结果一字不差："
                "在**混合方案（Hybrid）**下，协调器本来有一种加速手段叫**「`IN` 列表半连接」**（先把满足条件的文章 ID 拼成 `WHERE aid IN (1, 2, ...)` 发给数据库预筛），但为防止 SQL 语句太长反而拖慢数据库，代码里规定**最多 1,000 个文章 ID** 才启用 `IN` 列表。"
                "而 Q4 命中的全部科学文章有 **4,500 篇**（超过了 1,000 上限），因此混合方案只能先让两台 MySQL 本地拼好 `User ⋈ Read` 筛出约 **25.9 万条**点赞记录，全量通过网络拉回协调器，在 Python 内存里建查找表和 4,500 篇文章做**哈希连接（Hash Join）**并排序，中位数耗时 **7,404.08 毫秒（7.40 秒）**！"
                "反观**本地三表连接方案（Co-located）**，它聪明地利用两台主机本地都有全部科学文章副本的优势，把整条三表连接 + `ORDER BY read_id LIMIT 20` 直接下推给两台 MySQL 各自跑完，每台库最多只需传回 **20 行**，协调器把最多 40 行合并挑前 20 条，耗时骤降到 **7.18 毫秒**——实测加速 **1,030.7 倍**！（12 月 23 日合并最新 SQL 修复后复测 `7,259.62 ms` vs `7.05 ms` = **1,029.4 倍**。）"
            ),
        ],
    },
    {
        "type": "figure",
        "img": "diag_s07_mini.png",
        "dark": False,
        "width": "68%",
        "caption": "图 5：关闭 Redis 后的 Q4 公平对照实测——混合方案（~25.9 万行回传）7.40 s vs 本地三表下推（每站 ≤20 行）7.18 ms",
    },
    {
        "type": "p",
        "text": (
            "**Redis 7 的 `O(1)` 表版本号缓存（峰值吞吐 721.9 QPS）**："
            "这里的 **`QPS`**（Queries Per Second）指系统每秒能处理多少条查询请求。开启 Redis 7 缓存后，混合负载的峰值吞吐量直接提升 **50%**（从 `481.3` 涨到 **`721.9 QPS`**），缓存命中的 SQL 查询（Q1–Q6）只需 `0.50–1.15 ms`，缓存命中的 Top-5 榜单更是低至 `0.19–0.36 ms`。  \n"
            "怎么保证缓存里永远不读到改过之后的旧数据？传统做法要么给缓存设一个固定过期时间（过期前一直读旧数据），要么改数据时把缓存里成千上万条名字标签（**缓存键 Cache Key**）一条条扫出来删掉（如果有 N 条记录就要扫 N 步，计算机里记作 **`O(N)`**，数据越多越慢）。"
            "我们的做法非常巧妙：给每张表记一个整数版本号（比如 `user` 第 5 版、`article` 第 8 版），把版本号直接拼进缓存键名里；只要某张表提交了修改，协调器只需把它的版本号加 1——不管缓存里存了多少条，都只需要固定一步操作，耗时 **`O(1)`** 一瞬间完成，新查询拼出新键名就自动绕开所有旧缓存！"
        ),
    },

    {"type": "section", "title": "2.3 跨站点写原子性：MySQL XA 两阶段提交（2PC）与 Be-Read 实时同步"},
    {
        "type": "p",
        "text": (
            "因为科学类文章和科学类 `Be-Read` 统计在 `DBMS1` 和 `DBMS2` 各存一份，只要一次写入同时波及两台物理机（比如新增/修改科学文章，或者插入一条阅读记录并同步刷新两边的 `Be-Read`），就必须保证**原子性（Atomicity）**——意思是要么两台机器都改成功，要么两边都撤销不改，绝不能出现「主机 1 写进去了、主机 2 断电没写进去」导致双副本永久对不上的事故。"
        ),
    },
    {
        "type": "figure",
        "img": "diag_s08_mini.png",
        "dark": False,
        "width": "68%",
        "caption": "图 6：MySQL XA 两阶段提交核心协议流（OperationGate → XA PREPARE → SQLite 持久化决策点 → XA COMMIT + 缓存失效）",
    },
    {
        "type": "p",
        "text": "我们在 `coordinator/transactions.py` 中实现了标准的 **MySQL XA 两阶段提交（2PC）**，完整分 5 步执行：",
    },
    {
        "type": "numbered",
        "items": [
            "**第 0 步：`OperationGate` 全局操作门**——允许很多只读查询同时并发执行，但把写事务、全量统计重建、分片搬家和主备切换排成安全队列，彻底杜绝并发写互相打架或慢读把旧数据塞进 Redis 污染缓存。",
            "**第 1 步：事前先记「待处理」账本**——在通知 MySQL 开始 `XA START` 之前，协调器先向本地 **SQLite 持久化日志卷**写一条状态为 `'pending'`（`commit=false`）的记录。这样哪怕准备阶段中途突然断电，重启后也能准确认出并把所有半成品**回滚（Rollback，彻底撤销还原）**。",
            (
                "**第 2 步：第一阶段 `XA PREPARE`（落盘锁定）**——协调器在 `DBMS1` 和 `DBMS2` 上分别开启一个 **XA 分支**，除了执行业务 SQL，还会顺手往每台库的回执表 **`ddb_xa_receipt`** 里写一条带事务号的凭证记录（作为事后核对是否真的提交过的铁证），然后调用 `XA PREPARE`。"
                "我们把全部 5 台 MySQL 都配置成了最严格的**双 1 持久化**——事务引擎 **InnoDB** 参数 `innodb_flush_log_at_trx_commit=1`（每次提交/准备都把事务日志强制刷进硬盘）外加二进制变更日志 **binlog** 参数 `sync_binlog=1`（变更流水同步刷盘），确保断电绝不丢已准备的数据。"
            ),
            (
                "**第 3 步：持久化提交决策点（SQLite `PRAGMA synchronous=FULL`）**——只有两台 MySQL 都确认 `PREPARE` 成功，协调器才把 SQLite 账本里的那条记录强制刷盘更新为 `commit=true`。"
                "如果崩溃发生在这之前，重启后安全回滚全部分支；如果崩溃发生在这之后，重启恢复时会核对每台 MySQL 独一无二的全球身份证 **`@@server_uuid`**、调用 **`XA RECOVER`**（向 MySQL 查询还有哪些卡在半路的准备态事务）并核对回执表 `ddb_xa_receipt`，把还没提交的那边补交完成。"
                "万一某台参与库失联导致无法确证，系统宁可暂停全部读写服务（`/api/health` 返回 HTTP 503）也不乱猜。"
            ),
            "**第 4 步：第二阶段 `XA COMMIT` + 缓存失效**——通知两台 MySQL 正式对外提交生效，并 `O(1)` 递增对应表的 Redis 版本号。",
        ],
    },
    {
        "type": "p",
        "text": (
            "**`Be-Read` 统计表如何保持实时一致？** 每当新增、修改或删除一条 `user_read` 阅读记录时，协调器会在**同一个 XA 事务内部**自动调用 `refresh_articles()`：跨分片查出这篇文章当前的全部阅读记录，重新精确汇总它的阅读/点赞/评论/分享**次数**、对应**用户 ID 列表**以及最新时间戳，再用 `REPLACE INTO be_read` 原子写回这篇文章所属的所有节点（若是科学文章则双站同步更新）。  \n"
            "**开启严格双 1 落盘后的真实写入延迟**：单站点插入用户 **`17.3 ms`**；双站点插入阅读并同步刷新双端 `Be-Read` **`44.4 ms`**；双站点插入科学文章 **`47.6 ms`**；从 100 万条阅读记录里用单一 XA 事务全量重建整张 `Be-Read` 表耗时 **`2.34 秒`**（双站精确对齐 4,500 / 10,000 行）。"
        ),
    },

    {"type": "section", "title": "2.4 非结构化媒体：100% HDFS SHA-256 核验与 Top-5 流式播放"},
    {
        "type": "p",
        "text": (
            "所有 **30,496 个媒体文件**（10,000 篇 `.txt` 正文 + 19,987 张 `.jpg` 图片 + 509 段 `.flv` 视频）全部存储在跨主机的 **Hadoop HDFS 3.3.6** 分布式文件系统中。"
            "文件本身的单份大小（逻辑总量）是 **`15.57 GiB`**（约 `16.72 GB`）；因为在主机 1（DN1）和主机 2（DN2）开启了双副本（`RF=2`）外加少量块校验元数据，两台机器合计物理占用 **`31.53 GiB`**，全部块完好无损——**0 缺失块、0 欠副本**（所谓「欠副本」就是本该存 2 份却只存了 1 份的异常块）。"
        ),
    },
    {
        "type": "figure",
        "img": "diag_s09_mini.png",
        "dark": True,
        "width": "68%",
        "caption": "图 7：30,496 个媒体文件全量 SHA-256 核验零失败，双副本物理占用 31.53 GiB（0 缺失块）",
    },
    {
        "type": "bullets",
        "items": [
            (
                "**彻底堵死「偷偷读本地硬盘」的漏洞**："
                "我们在生产环境把配置 `DDB_ALLOW_LOCAL_MEDIA` 强制设为 `0`——只要 HDFS 里缺任何一个文件，接口就会直接报 `HTTP 404`（找不到），绝不悄悄回退读本地磁盘。"
                "同时我们写了独立审计脚本 `scripts/media_audit.py`，绕过我们自己的应用，直接连 HDFS 的 **WebHDFS**（通过标准 HTTP 协议读写 HDFS 文件的接口）把 30,496 个文件全读一遍，逐个计算 **`SHA-256` 数字指纹**（把整个文件内容算成一串独一无二的 64 位摘要，哪怕改了一个字节指纹都会完全不同），与原始数据集一一核对，**30,496 / 30,496（100%）零失败匹配**！"
            ),
            (
                "**Top-5 热门榜单路由与冷查延迟（`16.6–32.1 ms`）**："
                "查日榜时，`Popular-Rank` 榜单查找严格路由到 **`DBMS1`**（117 期），查周榜（17 期）和月榜（5 期）严格路由到 **`DBMS2`**；拿到前 5 篇 `aid` 后再去各自所属分片（日榜若包含科技文章则会同时查 `DBMS1` 和 `DBMS2`）关联 `Be-Read` 和 `Article` 表。"
                "接口 **`/api/analytics/popular/top5`** 在不走缓存的**冷查**状态下，完成数据库关联 + 通过 WebHDFS 跟随 **`HTTP 307` 重定向**（NameNode 告诉协调器文件实际存在哪台 DataNode，协调器直接连过去取）拉回 5 篇正文预览，总耗时仅 **`16.6–32.1 ms`**（开启 Redis 缓存后 **`0.19–0.36 ms`**）。"
            ),
            (
                "**高清图片与老式 `.flv` 视频的无损浏览器流式播放**："
                "前端拿到媒体路径后，再通过 **`/api/media/article/{aid}/{filename}`** 单独加载图片和视频（正文和图片响应头明确标示 `X-Storage-Source: hdfs`）。"
                "因为现代浏览器早已不支持老式 `.flv` Flash 视频，协调器从 HDFS 取出 `.flv` 后调用 **`ffmpeg -c copy -movflags +faststart`** 做**无损换壳**（`-c copy` 不重新压缩画质、飞快换上 MP4 外壳，`-movflags +faststart` 把视频索引挪到文件最开头让浏览器秒开），按 SHA-256 缓存在 `/tmp/ddb_mp4_cache`，再通过 **`HTTP 206` 字节范围分段传输**（按观众进度条位置每次只发一小段字节，支持随意快进拖动）流式播放，响应头明确标为 `X-Storage-Source: hdfs->mp4_copy`。"
            ),
        ],
    },

    {"type": "section", "title": "2.5 跨主机高可用（A1）：真把主库停掉，系统如何 2.21 秒自动恢复？"},
    {
        "type": "p",
        "text": (
            "MySQL 8.0 的 **GTID（Global Transaction Identifier，全局事务编号）** 会给主库上每一笔提交分配全球唯一的递增流水号。"
            "主机 1 的 `DBMS1` 和主机 2 的 `DBMS1-Standby` 之间持续运行**异步 GTID 复制**（主库提交后立即回复用户，后台把变更异步发给对端备库追平，正常延迟 `0 秒`）。"
            "协调器内部有一个后台**心跳（Heartbeat）线程**，每隔 1.5 秒轻轻敲门检查每台 MySQL「是否还活着」。"
        ),
    },
    {
        "type": "figure",
        "img": "diag_s10_mini.png",
        "dark": False,
        "width": "68%",
        "caption": "图 8：真实执行 docker stop ddb-dbms1 停掉主机 1 主库后的端到端自动故障切换与安全回切时间线",
    },
    {
        "type": "p",
        "text": "为了证明不是纸上谈兵，我们在外部直接执行 `docker stop ddb-dbms1` 强行杀掉主机 1 的主库容器，并由独立脚本 `scripts/observe_ha.py` 计时：",
    },
    {
        "type": "numbered",
        "items": [
            "**自动故障检测（`1.54 s`）**：从**第 1 次心跳失联**开始计时，经过一个 1.5 秒周期发生第 2 次失联，再额外做一次物理连通性复核确认真的连不上，耗时 `1,536.26 ms` 后自动触发切主。",
            "**防脑裂检查 + 极速升主（`24.83 ms`）**：切主前协调器先在主机 2 的备库上执行 `XA RECOVER`，确认没有卡在半路的准备态 XA 事务（如果有则中止自动切主，防止两头事务状态分裂造成**脑裂 Split-Brain**），确认安全后在 `24.83 ms` 内把 `DBMS1-Standby` 提升为新主库。",
            "**业务恢复读通（端到端总计 `2.21 s`）**：从客户端第一次读报错，到在主机 2 上成功读回全部 **5,957 位北京用户**，端到端只用了 **2.21 秒**！期间我们还在升主后的备库直接写入一条测试账号（叫**探针数据**），验证新主库可正常写入。",
            (
                "**严格两步 GTID 防分叉回切（`1.19 s`）**：等老主库 `DBMS1` 重启恢复后，协调器执行非常严谨的两步校验——"
                "**第一步**，先跑 `GTID_SUBSET(老主库已执行集合, 备库已执行集合)`，验证老主库里**没有**备库没见过的「分叉事务」（万一发现老主库多出了一笔未同步的孤立提交，立刻中止回切人工处理，绝不静默覆盖数据）；"
                "**第二步**，确认无分叉后，让老主库临时反向连向升主备库同步，并通过 **`WAIT_FOR_EXECUTED_GTID_SET`** 阻塞等待，直到老主库把故障期间备库新写的所有记录（含探针数据）100% 追平，才安全切回原架构，全程 **`1.19 秒`**。"
            ),
        ],
    },
    {
        "type": "callout",
        "title": "答辩必须说清的两件事：① 模拟升主 vs 真停容器；② 异步 GTID 的诚实权衡",
        "text": (
            "**① 区分两种演示时间**：视频里点击网页红色按钮看到的 `28.1 ms`（以及结尾卡片的 `Sim 39 ms`，即 12 月 22 日基准中位数 `38.7 ms`）是**界面模拟升主**（不关 MySQL 进程，跳过心跳检测，只测路由切换动作）；而真正的外部 `docker stop` 容器停机端到端恢复是 **`2.21 s`**。  \n"
            "**② 异步 GTID 的工程权衡**：基于 **Paxos 共识投票**的自动防脑裂集群（如 MySQL Group Replication）至少需要 **3 台**独立物理机才能投出多数派，我们实验室只有 2 台主机无法组建；而**半同步复制**会让每次提交和每轮 XA 都多等一次跨机网络往返，明显拖慢日常写入。因此我们选了异步 GTID，同时坦诚说明权衡：主库突然断电前的极短窗口里，尚未传给备库的最新提交存在丢失风险，且网络分区时需要外部隔离机制防脑裂。"
        ),
    },

    {"type": "section", "title": "2.6 弹性扩缩容（A2·A3）与真正的跨物理机迁移（A4）"},
    {
        "type": "p",
        "text": "我们实现了**两个不同层次**的在线迁移，全部受 `OperationGate` 保护并包在单一 MySQL XA 事务内，彻底消除「边搬家边写把新数据误删」的竞态隐患：",
    },
    {
        "type": "figure",
        "img": "diag_s11_mini.png",
        "dark": False,
        "width": "68%",
        "caption": "图 9：分片级弹性扩缩容（DBMS2 ↔ DBMS3，11,022 行）与跨物理机用户+阅读原子迁移（qjh000 → qjh002，49.0 ms）",
    },
    {
        "type": "bullets",
        "items": [
            (
                "**分片级在线扩缩容（`+DBMS3` 900.8 ms / `-DBMS3` 优雅排空 1,007.9 ms）**："
                "在主机 2（`qjh002`）上将 `DBMS2` 里的 4 个分片共 **11,022 行**搬到 `DBMS3`——包括**成对绑定**的科技文章 `article_technology`（5,500 行）和科技统计 `beread_technology`（5,500 行，必须成对搬迁才能让科技类 `Article ⋈ Be-Read` 继续在本地连接），以及周榜 `popular_weekly`（17 行）和月榜 `popular_monthly`（5 行）。"
                "搬迁采用「`OperationGate` 排空在途请求 → 分批复制 → 目标端回读核验主键 → 只按核验通过的主键精确删除源库行 → 原子写入持久化 SQLite 目录卷」五步闭环。"
                "我们专门实测过扩容后立刻重启协调器：它从 SQLite 卷恢复 3 节点拓扑，查 `article COUNT(*)` 依然精确返回 **10,000**！"
                "点击 `-DBMS3` 执行**优雅排空**（先停新流量、等在途请求做完、把全部 11,022 行安全搬回 `DBMS2` 再下线节点）仅需 **`1,007.9 ms`**。"
            ),
            (
                "**真正的跨物理机数据迁移（`DC1 qjh000 → DC2 qjh002`，`49.0 ms`）**："
                "当执行带 `WHERE` 条件的 `UPDATE user SET region = 'Hong Kong' WHERE uid = '...'` 把一位北京用户迁到香港时，协调器在单一 XA 事务内同时把这位用户本人以及他在 `user_read` 表里的全部派生阅读记录，从主机 1 原子搬迁到主机 2，彻底杜绝「人搬走了但阅读记录还留在老机器上」的**孤立阅读**问题，且零重复主键。"
            ),
        ],
    },

    {"type": "section", "title": "2.7 自动化测试与双物理机可复现记录"},
    {
        "type": "bullets",
        "items": [
            (
                "**本地 36 项自动化单元测试（`0.35 秒` 全部通过）**："
                "什么是**单元测试与协议模拟桩**？就是用轻量级的内存 SQLite 数据库和专门模拟 MySQL XA、GTID、WebHDFS 行为的测试替身（不用连实验室真机），把分片裁剪、关裁剪去重、`DISTINCT`、`OFFSET/LIMIT` 分页、XA 崩溃恢复和备库升主保护全部自动验一遍，每次改代码都能秒级防回归。"
            ),
            (
                "**两份完整双物理机真机实测原始快照**："
                "12 月 22 日全套加固基线快照（[verified_revision_results.json](report/verified_revision_results.json)）+ "
                "12 月 23 日合并最后一批 SQL 正确性修复后的复测原始记录（[post_pr2_verification_2026_12_23.json](report/post_pr2_verification_2026_12_23.json)，包含 `smoke_test.py` 全链路冒烟、`check_replicas.py` 双副本一致性核对，以及 10 轮交替 `compare_q4.py` 全部原始采样值 `1,029.4×`）。"
            ),
        ],
    },
]


# =============================================================================
# Chapter 3 Coaching: Complete Plain-Chinese Meaning, Stage Actions & Inline Tips
# =============================================================================

SLIDE_COACHING = {
    1: {
        "meaning": "大家好，我是 Liam，旁边是我的队友 Pablo。我们搭建了一套跑在两台服务器上的分布式数据库，用来支撑跨地区的文章阅读平台。前半段我来讲整体架构、数据怎么切分存放、怎么批量导入以及实时监控；后半段由 Pablo 来讲查询加速、跨机事务、媒体存储、故障切换和弹性扩容。",
        "action": "面带微笑、语速放慢（约 20 秒）。说到 Pablo 时自然抬手示意一下队友。封面非常干净，不用指屏幕上的文字。",
        "tips": [
            "**two-host distributed database**：双主机分布式数据库（一套数据库同时跑在两台独立的 Linux 物理服务器上，对外像一台统一数据库一样工作）。",
            "**sharding**：分片（把一张大表按规则切成几块，分别存到不同的数据库服务器上）。",
            "**XA transactions**：跨库原子事务（保证同时改两台数据库时，要么两边都成功，要么两边都撤销，不会只改成功一半）。",
        ],
    },
    2: {
        "meaning": "先看一个最具体的例子：一位北京读者打开了一篇科技文章，里面既有正文、也有多张图片和视频。我们的协调器会把这一次请求拆成三条路处理：第一，这位用户的信息和他的阅读记录一起放在北京节点 DBMS1，方便本地快速关联；第二，科技类文章只在 DBMS2 存一份；第三，大体积的文本、图片、视频根本不塞进 MySQL 数据库，而是直接从分布式文件系统 HDFS 流式读取。",
        "action": "手势顺着屏幕从左往右划过：左侧「北京读者」→ 中间黑色「协调器」→ 右侧三条彩色卡片（蓝 DBMS1、绿 DBMS2、黄 HDFS）。",
        "tips": [
            "**coordinator**：协调器（我们自己写的 Python 总调度服务，站在最前面接收 SQL 请求，决定找哪几台库、最后把结果拼好返回）。",
            "**local joins**：本地连接（需要把两张表按相同编号拼在一起时，两张表刚好在同一台数据库里，不用跨网线把海量数据搬来搬去）。",
            "**HDFS**：Hadoop 分布式文件系统（专门用来存照片、视频、大文本这类非结构化大文件的分布式网盘，避免把关系型数据库撑爆）。",
        ],
    },
    3: {
        "meaning": "这是我们在实验室两台真实 Linux 服务器 `qjh000` 和 `qjh002` 上的部署全景。主机一跑着核心协调器——用 `sqlglot` 解析 SQL 语句，用 SQLite 持久化保存 11 个分片的归属目录，并用 Redis 7 缓存高频查询结果。每台主机都各跑一个 MySQL 8 主数据库，同时替对方主机跑一个实时同步的 GTID 热备库；主机二还额外预留了 DBMS3 用来随时扩容。最下面两个 HDFS 数据节点把所有媒体文件跨机存成双副本。",
        "action": "按「左上角协调器 + Redis → 中间黄色虚线交叉热备箭头 → 右侧紫色 DBMS3 → 底部两台 HDFS 节点」顺序轻轻点一下即可。",
        "tips": [
            "**sqlglot**：一个 SQL 语法解析工具库，能把用户敲进来的一行英文 SQL 拆成结构化语法树，方便协调器看懂你要查哪张表、筛哪个地区。",
            "**SQLite 11-fragment catalog**：用轻量级本地数据库文件 SQLite 存下来的「11 块分片花名册」，记录每块数据目前归哪台 MySQL 管，协调器重启也不会忘。",
            "**GTID hot standby**：基于全局事务编号（GTID）的实时热备库。主库每写一笔账都有唯一流水号，备库一直在线同步跟跑，一旦主库挂了能立刻顶班。",
        ],
    },
    4: {
        "meaning": "这张图完整展示了课程要求的五张表放置规则。最上面，User 用户表按地区切分（北京去 DBMS1，香港去 DBMS2），Read 阅读记录表紧跟 User 走派生分片，确保每个人的阅读记录都在他自己所在的那台机器上。中间，科学类文章和它的被阅读统计表 Be-Read 在 DBMS1 和 DBMS2 各存一份双副本，而科技类只放在 DBMS2。最下面，热门排行榜 Popular-Rank 按时间窗口切分，日榜放 DBMS1，周榜和月榜放 DBMS2。给科学类留双副本，是为了让两台主机都能在本地直接完成三表连接。",
        "action": "按上（蓝/绿两块）→ 中（整行绿色大框 + `XA 2PC` 双箭头）→ 下（黄色日/周月榜）三层从上到下讲，非常直观。",
        "tips": [
            "**Read follows User（派生分片）**：阅读记录表本身没有「北京/香港」地区列，只写了用户 ID（`uid`）；导入和写入时，我们先查这个用户属于哪座城市，就把他的阅读记录放到哪台机器——这就叫「跟着主表走的派生分片」。",
            "**Be-Read**：文章被阅读汇总表，统计每篇文章累计的阅读**次数**（不是去重人数）以及点赞、评论、分享次数和用户列表。",
            "**three-way joins locally**：三表本地连接（把 User、Read、Article 三张表拼在一起查；因为三张表在两台机器本地都齐全，各自算完就行，不用跨网传几十万行数据）。",
        ],
    },
    5: {
        "meaning": "批量导入阶段，我们用并行的 `LOAD DATA LOCAL INFILE` 管道在 18.22 秒内把 102 万条结构化数据切分导入两台主机：北京节点分到 5,957 位用户和 565,705 条阅读记录，香港节点存其余部分。导完后我们立刻做数据核验：把用户表和阅读表跨节点连起来查，精确返回 100 万条（零丢失、零重复）；统计文章总数时，即使物理上两台库一共存了 14,500 行，哪怕把优化开关里的分片裁剪关掉，系统依然准确返回逻辑总数 10,000 篇。",
        "action": "手指点过上方三个大号数字（`18.22 s`、`1,000,000`、`10,000`），再顺手扫一下下方三条彩色比例柱即可。",
        "tips": [
            "**LOAD DATA**：MySQL 原生的高速批量导文件命令（完整语法 `LOAD DATA LOCAL INFILE`），直接把整理好的数据文件灌进表里，比一条条执行 `INSERT` 快 1.26 倍。",
            "**logical rows vs physical rows**：逻辑行数 vs 物理行数。1 万篇文章里，4,500 篇科学文章在两边各存了一份，所以两台机器硬盘上加起来有 `4,500 + 10,000 = 14,500` 物理行，但对外回答「系统里一共有多少篇文章」时必须去重回答 10,000。",
            "**with pruning off**：即使关闭「分片裁剪」优化，系统也会按分片或主键去重计数，绝不把科学类双副本算两遍。",
        ],
    },
    6: {
        "meaning": "我们自研的实时 Web 控制台把整个集群的状态浓缩在一块屏幕上。上方表格实时展示全部 5 个 MySQL 节点，可以看到两个热备库的行数和主库完全一致、GTID 同步延迟为 0 秒，同时扩展节点 DBMS3 处于空闲待命状态。下方还能实时查看 11 个分片的归属目录，以及两台 HDFS 数据节点各自存满 30,496 个数据块。接下来由 Pablo 为大家介绍我们如何加速查询、保证双副本写原子性、分发媒体，以及应对故障和动态扩容。",
        "action": "左边正在自动循环播放真实集群监控动图！顺着动图点出上方 5 节点表和下方分片目录，最后一句微笑转向 Pablo，切到第 7 页完成交棒。",
        "tips": [
            "**zero-second GTID lag**：备库追赶主库的延迟为 0 秒，说明主库写完的数据备库已经立刻同步好了。",
            "**30,496 blocks**：我们全套媒体一共有 30,496 个文件（10,000 文本 + 19,987 图片 + 509 视频），在 HDFS 里每个文件对应一个数据块，两台物理机各存满 30,496 块，一份都不缺。",
        ],
    },
    7: {
        "meaning": "【Pablo 部分，帮你听懂上下文】Pablo 会先承接你的交棒，讲 `sqlglot` 查询优化器怎么做分片裁剪、副本去重、两阶段加权聚合和本地连接下推。然后重点讲 Q4（查全站「读了科学文章且点赞」按阅读号排前 20 条的三表连接查询）公平对照实验——关掉 Redis、交替跑 10 组、校验前 20 行完全一致：混合方案把 25.9 万条候选阅读拉回 Python 内存做哈希连接排序花了 7.4 秒，而利用科学双副本把三表连接直接下推到两台 MySQL 本地排序只各回传最多 20 行，延迟暴降到 7.2 毫秒（快 1,030.7 倍）；最后点出开启 Redis 7 `O(1)` 缓存后峰值吞吐提升到 721.9 QPS。",
        "action": "你站在一旁放松倾听，熟悉 Pablo 讲到的数字，同时准备第 12 页视频开头。",
        "tips": [
            "**semijoin cap（1,000-ID 阈值）**：当要查的文章不超过 1,000 篇时，协调器会把文章 ID 拼成 `IN (...)` 条件发给数据库先筛；但 Q4 命中的科学文章有 4,500 篇超过上限，所以混合方案退回到拉回 Python 做哈希连接。",
            "**hash-joins（哈希连接）**：在内存中把小表（4,500 篇文章）建成按编号快速查字典的哈希表，再把 25.9 万条阅读逐条拿去配对。",
            "**O(1) & QPS**：`O(1)` 表示改表时只需把版本号加 1 这固定一步就能让旧缓存瞬间失效，不用全量扫描；`QPS` 是每秒处理的查询次数（Queries Per Second）。",
        ],
    },
    8: {
        "meaning": "【Pablo 部分】本地三表连接快的前提是两边的科学类副本不能出现一高一低的数据不一致。Pablo 会解释每当写入波及两台机器时（比如新增科学文章，或新增一条阅读同时同步刷新两边的 Be-Read 统计），协调器如何通过全局操作门 `OperationGate` + MySQL XA 两阶段提交 + SQLite 持久化决策日志来保证两边同生共死，并报出开启严格双 1 落盘后的真实写入耗时（单站 17 ms、双站阅读+统计 44 ms、百万行全量 Be-Read 重建 2.34 秒）。",
        "action": "左侧动图会实时播放科学文章在 DBMS1 和 DBMS2 双站同时增删改的过程。",
        "tips": [
            "**OperationGate（全局操作门）**：允许大量读请求并发通过，但让写事务、统计重建、分片迁移和切主排队串行，避免互相打架或污染缓存。",
            "**in-branch receipt（分支内回执）**：每个 XA 事务在两台数据库里顺带插入的一条「回执记录」（`ddb_xa_receipt`），万一协调器中途断电重启，靠查回执就能确切知道哪边已经提交成功。",
            "**flush-on-commit durability（双 1 落盘）**：MySQL 严格开启 `innodb_flush_log_at_trx_commit=1` 和 `sync_binlog=1`，每次提交都强制刷进硬盘，断电不丢。",
        ],
    },
    9: {
        "meaning": "【Pablo 部分】这一页讲非结构化媒体与 Top-5 榜单。MySQL 只存文件路径指针，HDFS 真正存所有字节。关掉本地磁盘兜底后，我们对全部 30,496 个文件逐一做了 SHA-256 指纹核验，100% 一致（逻辑 15.6 GiB，双副本物理 31.5 GiB，0 丢失块）。Top-5 榜单日榜查榜走 DBMS1、周/月榜走 DBMS2，冷查返回接口结果和正文预览只要 17–32 ms（Redis 缓存下 <0.4 ms），图片和 HTTP 206 视频再单独流式播放。",
        "action": "左侧动图里真正的 HDFS 视频会直接在 PPT 页面中流畅播放！",
        "tips": [
            "**SHA-256**：给每个文件算出来的 64 位唯一「数字 DNA 指纹」，哪怕改动一个字节指纹就会全变，用来 100% 验真文件完好无损。",
            "**gibibytes（GiB）**：按 1024 进制计算的容量单位（`15.57 GiB ≈ 16.72 GB`），和 HDFS 监控界面的单位完全对齐。",
            "**HTTP 206**：字节范围分段传输协议，浏览器只按当前播放进度请求一小段视频数据，支持秒开和随意拖动进度条。",
        ],
    },
    10: {
        "meaning": "【Pablo 部分】这一页讲高可用容错。为了做真实测试，我们直接用 `docker stop` 强行杀掉了主机一的 DBMS1 容器。从第一次心跳失联算起经过 1.54 秒确认失联，协调器先在备库跑 `XA RECOVER` 确认没有卡在半路的事务，再用 25 毫秒把主机二的热备库升为主库，从客户端首次读失败到成功读回全部 5,957 位北京用户一共只花了 2.21 秒；主库重启后先经 `GTID_SUBSET` 校验无历史分叉、再追平备库新事务，1.19 秒安全回切。同时坦诚交代异步 GTID 避免了每次提交的跨机网络往返，并区分真实停机实验与视频里的界面模拟升主。",
        "action": "左侧动图展示备库升主、监控翻紫并在备库直接写入新用户的真实画面。",
        "tips": [
            "**GTID_SUBSET & 回切追平**：回切分两步——先用 `GTID_SUBSET(旧主库, 备库)` 检查恢复的老主库有没有「分叉提交」，确认无分叉后再用 `WAIT_FOR_EXECUTED_GTID_SET` 等待老主库把备库顶班期间新写的数据全追平。",
            "**commit-path RTT**：每次提交路径上必须等待的跨机网络往返时间（Round-Trip Time）；异步 GTID 不在提交路径上等对端回信，所以日常写入更快，但极端断电时存在丢最新几毫秒提交的风险。",
        ],
    },
    11: {
        "meaning": "【Pablo 部分】最后一页技术页讲弹性扩缩容和跨机迁移。加入 DBMS3 会把科技文章、科技 Be-Read 以及周/月榜这 4 个分片共 11,022 行在 901 毫秒内原子搬过去，并做目标端回读核验；重启协调器后靠 SQLite 持久化目录依然精准返回 10,000 篇文章；优雅排空下线 DBMS3 回迁耗时约 1 秒。另外，把某位用户的地区从北京改成香港，系统用 49 毫秒通过 XA 2PC 把用户本人和他的全部阅读记录真正跨物理主机从 `qjh000` 搬到 `qjh002`。最后 Pablo 会点名交给你开启第 12 页的完整演示视频！",
        "action": "听到 Pablo 说 “Now let's watch the live demo—Liam will start us off.” 时，准备好切到第 12 页点击视频播放，开启你的 73 秒视频解说！",
        "tips": [
            "**read-back checks（回读核验）**：分片搬过去之后，不是盲目删老数据，而是先从新节点把主键回读核对一遍确认一行没少，再只按核验通过的主键精确删源库。",
            "**draining（优雅排空）**：下线 DBMS3 时不是粗暴断电，而是先停新请求、等手头在途请求做完、把全部 11,022 行安全搬回 DBMS2 才把节点标记下线。",
        ],
    },
}

DEMO_MEANING_ZH = {
    "00:00": "屏幕上是我们在实验室运行的两台真实服务器，我们先从集群监控页看起。",
    "00:07": "最上面两行是主库，接着两行是它们跨主机的热备库、延迟 0 秒；下面展示的是 11 个分片归属和两个存满 30,496 块的 HDFS 节点。",
    "00:21": "切到 SQL 工作台，这里先关再开优化开关来直观演示「执行计划」（数据库决定怎么查数据的路线图）的变化——注意这和刚才 Pablo 讲的公平 Q4 对比实验是分开的。",
    "00:32": "加上北京过滤条件会直接跳过 DBMS2；查科学类文章时，两端本地完成三表连接，再点一次直接命中 Redis 缓存。",
    "00:47": "把科技类文章也放进来时（科技类只在 DBMS2 有一份，主机 1 本地没有），系统自动切换成跨分片「混合连接」（各算一部分再回协调器拼接）。",
    "00:53": "接着两阶段聚合下推把北京（5,957 位）和香港（4,043 位）两个地区的用户数干净地汇总成两条精确分组结果。",
    "00:57": "这里从 100 万条阅读里用 2.1 秒全量重建了 Be-Read 统计表。",
    "01:01": "进入日榜 Top-5（日榜榜单走 DBMS1），里面的正文和图片全部严格从 HDFS 读取。",
    "01:05": "这段视频也是直接从 HDFS 流式播出来的。接下来交给 Pablo 讲解后半段演示。",
    "01:13": "【Pablo】切到周榜和月榜时自动路由到 DBMS2，重复查询命中 Redis，还能跨双站点搜索带视频的文章。",
    "01:23": "【Pablo】接下来通过 XA 2PC 在两台主库同步新增、修改、删除科学文章，再修改用户地区，把用户和他的阅读记录一起跨主机迁移。",
    "01:43": "【Pablo】点击模拟升主（跳过心跳检测，区别于单独的 2.21 秒真停容器实验），监控页立刻把北京流量切到主机二的热备库。",
    "01:51": "【Pablo】在升主后的备库写入一条用于验证的测试探针用户（`uid=99992`），等 DBMS1 恢复后执行 GTID 回切，最后在恢复的主库把这位用户原样读回验证。",
    "02:05": "【Pablo】接着把 DBMS3 加入集群，1 秒内原子搬走 11,022 行科技与榜单数据，此时三节点查文章总数依然精确等于 10,000。",
    "02:18": "【Pablo】优雅下线排空 DBMS3 把所有数据安全搬回。到这里全部核心与加分功能演示完毕，谢谢大家，欢迎老师提问。",
}


# =============================================================================
# Chapter 4 Coaching: 22 100%-Self-Contained Beginner-Friendly Q&As (Zero Callbacks!)
# =============================================================================

QA_COACHING = {
    1: {
        "novice": (
            "你可以这样想：北京用户的个人信息（`User`）和他的阅读记录（`Read`）住在主机 1 的 `DBMS1`，香港用户的住在主机 2 的 `DBMS2`。"
            "如果有一条查询要把「用户表 + 阅读表 + 科学文章表」三张表按编号拼在一起（即三表 `JOIN`），假如科学文章只在主机 2 存一份，那主机 1 就得把几十万条北京阅读记录通过网线全传给主机 2 才能拼起来，非常慢。"
            "所以在两台机器各存一份科学文章（双副本），两台机器就能各查各的、完全不用跨网搬数据；唯一的代价是以后改写科学文章时，两台机器必须一起改，靠 **XA 两阶段提交（2PC）** 保证要么两边都成功、要么两边都撤销。"
        ),
        "en_quick": "The schema requires science articles on both sites so DC1 and DC2 can each run the 3-way User-Read-Article join locally without shuffling reads across hosts. The trade-off is coordinating writes across both replicas via XA 2PC.",
    },
    2: {
        "novice": (
            "系统里总共有 **10,000 篇**逻辑文章（4,500 篇科学 + 5,500 篇科技）。因为科学文章在 `DBMS1` 和 `DBMS2` 各存了一份，两台机器硬盘上加起来其实有 `4,500 + 10,000 = 14,500` 行（叫「物理行」）。"
            "但用户问「一共有多少篇文章」时，显然不能把那 4,500 篇科学文章数两遍！所以协调器在查询前会看自己保存在 SQLite 里的「11 分片目录」，自动挑出刚好覆盖全部文章且不重叠的机器组合（2 节点时只查自带全量 1 万篇的 `DBMS2`；扩容 `DBMS3` 后查 1 个科学副本 + `DBMS3` 上的科技分片）。"
            "哪怕我们在网页上把优化开关里的「分片裁剪」关掉，协调器也会按分片范围或文章主键去重计数，确保永远返回准确的 10,000。"
        ),
        "en_quick": "Our planner picks a deduplicated shard cover from the catalog—DBMS2 alone in 2-node mode, or one science replica plus DBMS3 after scaling—and even with pruning off, we deduplicate by fragment/key so science rows are never double-counted.",
    },
    3: {
        "novice": (
            "先用一个小例子秒懂分布式平均值 **`AVG`** 的坑：假设北京有 90 个人平均 100 分，香港有 10 个人平均 0 分，全站总平均分应该是 `(90×100 + 10×0) ÷ 100 = 90` 分，绝不能把两地的平均分直接相加除以二算成 `(100+0)÷2 = 50` 分！"
            "所以算跨分片 `AVG` 时，每台 MySQL 只返回「局部总和 `SUM`」和「局部非空个数 `COUNT`」，协调器用全局总和除以全局总个数。"
            "对于分组统计（`GROUP BY`）和多片聚合，协调器通过 `_exec_distributed_aggregation` 把局部汇总直接**下推**到各台 MySQL 本地算完再合并，绝不把几十万原始明细行拉回 Python。"
            "而对于要看具体明细的查询，如果 SQL 里带有跳过前几条的分页偏移（`OFFSET`）或全局去重（`DISTINCT`），`_scatter_sql` 会先把下发给各分片的 `LIMIT/OFFSET` 拿掉，把各机器的匹配候选行汇到协调器做完全局去重和排序后再精确切片，避免分页切偏（只有既没 `OFFSET` 又没 `DISTINCT` 的纯 `LIMIT k` 才会直接下推到每台分片）。"
        ),
        "en_quick": "For AVG, each shard returns partial SUM and non-null COUNT, and the coordinator divides global SUM by global COUNT. Multi-shard GROUP BY runs via pushed-down partial aggregation (_exec_distributed_aggregation) without pulling raw rows. For OFFSET or DISTINCT detail queries, _scatter_sql strips shard-level LIMIT/OFFSET and deduplicates, sorts, and slices globally.",
    },
    4: {
        "novice": (
            "先说清楚什么是 **Q4**：在我们用来测试查询性能的 6 条标准 SQL（编号 `Q1` 到 `Q6`）里，**Q4** 是最考验跨机三表连接的那条核心查询——把「用户表 `user` + 阅读记录表 `user_read` + 文章表 `article`」拼在一起，筛选出全站「**读了科学类文章且点了赞（`agreeOrNot=1`）**」的记录，按阅读编号 `read_id` 排序取最前面的 **20 条（`LIMIT 20`）**。"
            "接着解释什么叫**「`IN` 列表半连接」**：就是先把满足条件的文章编号查出来，拼成 `WHERE aid IN (1, 2, 3...)` 发给数据库先筛掉无关阅读。但如果编号太多，SQL 会又臭又长反而拖慢 MySQL，所以我们在 `query_engine.py` 里设了上限：**最多 1,000 个 ID** 才用 `IN` 列表。"
            "因为 Q4 命中的全部科学文章有 **4,500 篇**超过了 1,000，**混合方案（Hybrid）** 只能退一步：先让两台 MySQL 各自拼好「用户 + 阅读」筛出约 **25.9 万条**赞同记录全部传回协调器，再在 Python 内存里建查找表和 4,500 篇文章做**哈希连接（Hash Join）**并排序，耗时 **7.40 秒（7,404.08 ms）**。"
            "而**本地三表连接方案（Co-located）**利用两台机器本地都有科学文章双副本的优势，把整条三表连接 + 排序 + `LIMIT 20` 直接下推给两台 MySQL 本地跑完，每台最多只需传回 **20 行**，耗时直降到 **7.18 毫秒**——这就是关闭 Redis 公平对照下 **1,030.7 倍**加速的由来（12 月 23 日 PR #2 复测为 **1,029.4 倍**）。"
            "当然**不是**所有查询都能快一千倍：只有用得上本地副本、过滤后的中间结果很大、且最终只需要很少几条有序结果（比如 `LIMIT 20`）时，才能拉开千倍差距。"
        ),
        "en_quick": "Q4 is our 3-way User-Read-Article join for agreed science reads ordered by read_id LIMIT 20. Our IN-list semijoin caps at 1,000 article IDs, and Q4 matches 4,500 science articles—so the hybrid plan transfers ~259K User-Read rows to Python (7.40 s), while local 3-way pushdown ships at most 20 rows per site (7.18 ms = 1,030.7×; 1,029.4× post-PR2). Not every query gets 1,000×; it depends on local replicas and a small ordered LIMIT.",
    },
    5: {
        "novice": (
            "**完全没有！** Q4 公平对照实验（1,030.7×）全程把 **Redis 7**（内存高速缓存）关掉了，纯靠两种 MySQL 执行计划的差距拉开千倍。"
            "平时开启 Redis 缓存后，混合查询峰值每秒处理能力（**`QPS`**，Queries Per Second）还能再涨 50%（`481.3 → 721.9 QPS`），Top-5 缓存延迟低至 `0.19–0.36 ms`。"
            "至于缓存怎么防止读到改过之后的旧数据：传统做法要么设一个固定过期时间（**`TTL`**，过期前会一直读到旧数据），要么修改表时把 Redis 里成千上万条缓存键全扫一遍删掉（**`SCAN+DEL`**，缓存有 N 条就要扫 N 步，记作 **`O(N)`**，越积越慢）。"
            "我们的做法是给每张表记一个整数版本号（比如 `user` 第 5 版、`article` 第 8 版），把版本号直接拼进缓存键名里；哪张表提交了修改，只要把它的版本号加 1（固定一步，耗时 **`O(1)`** 一瞬间完成），新查询拼出新键名就自动跳过所有旧缓存！"
            "为了防「并发缓存投毒」（一个慢查询刚从数据库读出旧数据、还没来得及塞进 Redis，刚好有新写入提交了，结果慢查询把旧数据塞进新版本缓存污染 Redis），写入期间我们的全局读写门 **`OperationGate`** 会挡住并发读回填；如果 Redis 自己短暂故障，协调器还会换一个新的进程内随机 **`UUID epoch`** 前缀令牌，彻底隔离可能残留的旧键。"
        ),
        "en_quick": "Redis was strictly OFF for Q4. When enabled, it lifts peak throughput 50% to 721.9 QPS. Each cache key embeds table version numbers; writes bump affected versions in O(1) without TTL staleness or O(N) SCAN+DEL, while OperationGate prevents cache-poisoning races and a UUID epoch token isolates transient Redis failures.",
    },
    6: {
        "novice": (
            "我们的 SQL 引擎用 **`sqlglot`** 把用户敲的 SQL 拆成结构化语法树，支持日常核心的增删改查语法：单表和多表 `SELECT`、`WHERE` 条件过滤、两表和三表 `JOIN`、`GROUP BY` 分组统计、`COUNT/SUM/MIN/MAX/加权 AVG`、`DISTINCT` 去重、`ORDER BY` 排序、`LIMIT/OFFSET` 分页，以及分布式 `INSERT/UPDATE/DELETE`，全套 **36 项**本地单元测试和双机实测全部通过。"
            "在网页里关掉优化开关做对比演示时，单表 `COUNT(*)` 依然会靠去重保证精确（不会把科学双副本数两遍）；但分组聚合需要开启下推，带聚合的连接需要两张表在同一站点。"
            "唯一已知的小差异是：在 Python 内存里做字符串去重/排序是严格区分大小写的，而 MySQL 默认排序规则不区分大小写。"
        ),
        "en_quick": "We support SELECT with WHERE, JOIN, GROUP BY, COUNT/SUM/MIN/MAX/weighted AVG, DISTINCT, ORDER BY, LIMIT/OFFSET, and distributed DML—verified by 36 unit tests and live smoke checks. Single-table COUNT(*) stays accurate even with pushdown off; grouped/join aggregates rely on pushdown and co-location.",
    },
    7: {
        "novice": (
            "什么是 **MySQL XA 两阶段提交（2PC）**？假设协调器要同时往 `DBMS1` 和 `DBMS2` 写同一篇科学文章，为了防止只写成功一边，拆成准备和提交两阶段："
            "① **事前登记**：在给两台库发 `XA START` 之前，协调器先在自己随身挂载的本地轻量数据库 **SQLite** 日志里（开了 `PRAGMA synchronous=FULL`，强制刷盘不留内存缓冲）登记一条 `'pending'`（`commit=false`）记录；"
            "② **第一阶段（Prepare）**：让两台 MySQL 把修改写进硬盘锁好并顺带写一条回执记录 `ddb_xa_receipt`，两边都回复「准备完毕」；"
            "③ **落盘决策**：协调器把 SQLite 里的记录刷盘更新为 `commit=true`；"
            "④ **第二阶段（Commit）**：通知两台 MySQL 正式提交。  \n"
            "万一协调器中途断电重启：如果断在 `commit=true` 落盘之前，重启后就把两台库里已准备的半成品全部安全回滚撤销；如果断在 `commit=true` 落盘之后，重启恢复时会核对每台 MySQL 的全球唯一身份证 **`@@server_uuid`**、执行 **`XA RECOVER`** 并检查回执表 **`ddb_xa_receipt`**，把漏交的那边补交完成。"
            "如果此时某台参与库失联导致无法确证状态，系统宁可**暂停全部对外读写服务**（`/api/health` 返回 HTTP 503）也不乱猜——这就是教科书讲的「2PC 阻塞特性」。"
            "老师问「单台协调器上的 SQLite 不也是单点故障（**SPOF**，Single Point of Failure）吗？」——是的，坦诚承认！双机实验受限于主机数，如果上生产，我们会把协调器日志和分片目录搬到 3 节点以上的 **Raft / etcd**（多机多数派共识存储集群）里。"
        ),
        "en_quick": "Before XA START, our SQLite journal (synchronous=FULL) logs pending (commit=false); crashes before commit=true is persisted roll back all prepared branches. After commit=true is durable, recovery checks @@server_uuid, XA RECOVER, and ddb_xa_receipt to finish commits—blocking all service (reads, writes, HTTP 503 health) if a participant is unreachable (classic 2PC blocking). In production, we'd replicate the journal via Raft/etcd to remove the coordinator SPOF.",
    },
    8: {
        "novice": (
            "这是分布式数据库老师最爱问的高阶难题！当 MySQL 8.0 里有一笔 XA 事务已经做完第一阶段准备（`XA PREPARE`）、还没来得及做第二阶段提交（`XA COMMIT`）时，这笔事务在主库上正锁着数据行、也写进了 **binlog**（记录所有变更的二进制流水日志），但还不算最终提交。"
            "如果主库恰巧在这一瞬间挂了，对端主机上的热备库如果稀里糊涂直接升为主库，两边事务状态就会打架分裂（造成**脑裂**）。"
            "所以我们在 `cluster_manager.py` 的升主逻辑里专门加了一道硬安全阀：备库升主前必须先在备库上执行 **`XA RECOVER`**，一旦发现备库上有未决的准备态 XA 分支，就立刻中止自动升主，绝不制造状态分裂。"
            "同时 `transactions.py` 做崩溃恢复时会死盯每台 MySQL 的唯一身份码 **`@@server_uuid`**，绝不会把原本发给老主库的 XA 事务误提交到另一台顶班的备库上。"
        ),
        "en_quick": "Before promoting a standby, cluster_manager.py runs XA RECOVER on the standby and aborts automatic promotion if any prepared XA branches are unresolved, preventing split-brain state. Transactions also pin each participant by @@server_uuid so recovery never commits onto a different server.",
    },
    9: {
        "novice": (
            "为什么我们写延迟从最初无事务版本时的 ~2 ms 涨到了 44–49 ms？有两个实实在在的物理原因："
            "第一，我们把全部 5 台 MySQL 调到了最安全的**双 1 持久化**（事务引擎 InnoDB 参数 `innodb_flush_log_at_trx_commit=1` 和二进制变更日志参数 `sync_binlog=1`，意思是每一步 `XA PREPARE` 和 `XA COMMIT` 都必须真正刷到硬盘才算完，断电绝不丢数据）；"
            "第二，跨站点 XA 要在两台物理机之间顺序跑 Prepare 和 Commit 两轮，外加本地 SQLite 强制刷盘（`synchronous=FULL`）。  \n"
            "至于为什么用全局读写门 **`OperationGate`**（允许很多读请求同时并发，但写事务、统计重建、分片搬家和主备切换排队串行）而不用更细的锁：因为这样实现最干净，天然不会发生**死锁**（两个事务互相拿着对方要的锁僵持卡死），也能彻底杜绝「分片搬家时写丢行」和「并发写污染 Redis 缓存」；未来面向高并发写业务时，可以自然升级成只锁对应分片的**分片级意向锁**。"
        ),
        "en_quick": "The 44–49 ms latency comes from strict MySQL durability (innodb_flush_log_at_trx_commit=1, sync_binlog=1 on every XA phase across hosts) plus durable SQLite journaling. OperationGate lets reads run concurrently while serializing writes, migrations, and failovers—trading write concurrency for simple deadlock-free isolation; per-shard intent locks are the natural next upgrade.",
    },
    10: {
        "novice": (
            "要把两张衍生统计表区分开来答："
            "① **`Be-Read`（文章被阅读汇总表）是实时强一致自动更新的**：每当新增、修改或删除一条 `user_read` 阅读记录时，协调器会在**同一个 XA 2PC 事务内部**调用 `refresh_articles()`——自动跨分片查出这篇文章当前的全部阅读记录，重新精确算出它的阅读/点赞/评论/分享**次数**、对应用户 ID 列表和最新时间戳，并用 `REPLACE INTO be_read` 原子写回它所属的所有分片（如果是科学类文章，同时更新 `DBMS1` 和 `DBMS2` 双副本，中位数耗时 **44.4 ms**）；从头扫 100 万条阅读全量用单一 XA 事务重建整张 `Be-Read` 表也只要 **2.34 秒**且双端精确对齐 4,500 / 10,000 行。"
            "② **`Popular-Rank`（日/周/月热门排行榜）**：不需要每读一次文章就重排全站排行榜，因此设计成显式的批处理重建任务，点击按钮或调接口按需重算即可。"
        ),
        "en_quick": "Every Read mutation recomputes and replaces affected Be-Read rows—on both sites for science articles—inside the same XA transaction (44.4 ms), and a full 1M-row XA Be-Read rebuild takes 2.34 s. Popular-Rank is intentionally materialized via an explicit rebuild job.",
    },
    11: {
        "novice": (
            "算 Top-5 热门文章的规则非常清晰：先把 100 万条阅读记录按「每天 / 每周 / 每月」的时间桶分组，在两台 MySQL 上各自做局部汇总（两阶段下推）再合并。"
            "排序规则是完全确定、绝不随机抖动的：先比谁的**阅读次数**（`COUNT(*)`，注意是阅读行为次数而非去重人数）最多（降序），阅读次数打平就比**点赞次数**（降序），还打平就按**文章数字编号从小到大**打破平局。"
            "查询时，`Popular-Rank` 榜单表查找严格按时间粒度路由——日榜（117 期）只查 `DBMS1`，周榜（17 期）和月榜（5 期）只查 `DBMS2`；拿到前 5 篇文章 ID 后，再去它们各自所属的 MySQL 分片关联 `Be-Read` 和 `Article` 表拿到统计数字和媒体路径。"
        ),
        "en_quick": "We aggregate reads per daily/weekly/monthly bucket via two-phase pushdown, ordering by read event count (COUNT(*)) descending, agrees descending, and numeric article ID ascending for deterministic tie-breaking. Popular-Rank routes Daily to DBMS1 and Weekly/Monthly to DBMS2, then joins Be-Read and Article on their owning shards.",
    },
    12: {
        "novice": (
            "很多同学做分布式存储作业容易踩一个坑：文件其实根本没传进 **HDFS**（Hadoop 分布式文件系统），代码偷偷读了本地硬盘还以为成功了。"
            "我们上了两把硬锁彻底堵死漏洞：① 在生产环境强制把配置 `DDB_ALLOW_LOCAL_MEDIA` 设为 `0`，彻底关掉本地硬盘回退——哪怕 HDFS 里少了一个文件，接口都会立刻报 **`HTTP 404`**（文件不存在）而不是悄悄读本地；"
            "② 写了独立审计脚本 `scripts/media_audit.py`，绕过我们自己的应用，直接连 HDFS 的 **WebHDFS**（HTTP 读写接口）把全部 30,496 个文件全拉一遍，逐个计算 **`SHA-256` 数字指纹**（相当于文件的唯一 DNA，改一个字节指纹就全变）和原始数据集一一比对，补齐早期缺失的 27,110 个文件后，全量 **30,496 / 30,496 零失败通过**！"
            "同时我们返回的每个媒体 HTTP 响应头里都明确标着来源：`X-Storage-Source: hdfs`（正文/图片）或 `X-Storage-Source: hdfs->mp4_copy`（无损转封装视频）。"
        ),
        "en_quick": "We disable local fallback (DDB_ALLOW_LOCAL_MEDIA=0) and ran scripts/media_audit.py directly against WebHDFS to compare SHA-256 digests of all 30,496 files against the originals—30,496/30,496 matched with zero failures, and every response sets X-Storage-Source: hdfs (or hdfs->mp4_copy for remuxed video).",
    },
    13: {
        "novice": (
            "两个细节一次答清：① 为什么 `15.57 GiB` 文件在 HDFS 里占了 `31.53 GiB`？先区分单位：**`GiB`** 是计算机按 1024 进制算的容量，`15.57 GiB` 换算成日常按 1000 进制算就是 **`16.72 GB`**，这是 30,496 个文件本身的单份大小（逻辑总量）。"
            "我们在主机 1（DN1）和主机 2（DN2）上开启了双副本（`RF=2`），每台数据节点都存了完整一份 30,496 个块外加少量块校验元数据，两台加起来就是 `31.53 GiB` 物理占用，零缺失块、零**欠副本**（该存 2 份却少存了的异常块）。"
            "② 细心的观众在视频周榜第 2 名 `title4844` 正文预览里可能看到一串奇怪符号，那不是我们的乱码 bug，而是课程原始压缩包在 macOS 上打包时夹带的 **AppleDouble 隐藏元文件**（以 `._` 开头），我们的 SHA-256 严格核验忠实保留了原始数据集字节。"
        ),
        "en_quick": "15.57 GiB (16.72 GB) is the logical sum of all 30,496 files; with replication factor 2 across DN1 and DN2 plus block checksum metadata, physical usage is 31.53 GiB with zero missing or under-replicated blocks. The odd header in title4844 comes from a macOS AppleDouble file inside the original course dataset archive, preserved verbatim by our SHA-256 audit.",
    },
    14: {
        "novice": (
            "把延迟口径和流媒体链路分三步讲透：① Top-5 报告的 **`16.6–32.1 ms` 冷查耗时**（开启 Redis 缓存后 **`0.19–0.36 ms`**）测的是后端接口 **`/api/analytics/popular/top5`** 本身的响应时间（包含数据库三表关联 + 从 HDFS 拉回 5 篇文章的正文预览 + 返回图片和视频的访问路径），而高清图片和视频文件是前端拿到路径后**单独请求和流式加载**的。"
            "② 在服务端，协调器通过 WebHDFS 先问 HDFS 总目录管家 **NameNode** 文件存在哪台机器，收到服务端 **`HTTP 307` 重定向**后直接连向对应的 DataNode 拉字节；图片通过后端 FastAPI 接口 **`/api/media/article/{aid}/{filename}`** 返回给浏览器（响应头带 `X-Storage-Source: hdfs`，并且只转发 `:28080` 一个端口就能顺畅看图）。"
            "③ 因为现代浏览器早已不支持老式 `.flv` Flash 视频，协调器从 HDFS 拿到 `.flv` 后调用 **`ffmpeg -c copy -movflags +faststart`** 做**无损换壳**（不重新压缩画质，飞快换上 MP4 外壳并把索引移到文件开头实现秒开），按 SHA-256 缓存在 `/tmp/ddb_mp4_cache`，再通过 **`HTTP 206` 字节范围分段传输**（按拖动位置只发对应片段）流式播放，响应头明确标为 `X-Storage-Source: hdfs->mp4_copy`。"
        ),
        "en_quick": "The 16.6–32.1 ms cold Top-5 latency (0.19–0.36 ms cached) covers /api/analytics/popular/top5 (DB join + WebHDFS text previews + media URLs); images and videos stream separately via /api/media/article/{aid}/{filename}. Server-side WebHDFS follows the NameNode HTTP 307 redirect to the DataNode, and .flv videos are losslessly remuxed via ffmpeg -c copy -movflags +faststart, cached by SHA-256, and streamed over HTTP 206 (X-Storage-Source: hdfs->mp4_copy).",
    },
    15: {
        "novice": (
            "答辩时看到三个不同的切换时间千万别慌，它们测的是三件完全不同的实验："
            "① 视频里点击网页红色按钮看到的 **`28.1 ms`**（以及结尾九宫格写的 `Sim 39 ms`，即 12 月 22 日模拟基准中位数 `38.7 ms`），是**「界面模拟升主」**——MySQL 进程其实没关，跳过了心跳故障检测，纯测切换路由的动作；"
            "② 第 10 页主推的 **`2.21 s`（2,206.2 ms）** 是独立执行的**「真实容器宕机实验」**——我们在外部真执行 `docker stop ddb-dbms1` 强行停掉主机 1 的主库容器，从**第 1 次心跳失联起算**经过一个 1.5 秒周期发生第 2 次失联并复核确认（共 `1.54 s` 触发切主）+ **`24.83 ms`** 备库升主，一直计时到客户端在主机 2 成功读回全部 5,957 名北京用户才算恢复；"
            "③ **`1.19 s`** 是老主库重启后经 GTID 校验追平并安全回切的耗时。（顺便一提，视频里 Be-Read 重建显示 2.12 秒而第 8 页基准快照是 2.34 秒，也是两次独立实测的正常波动。）"
        ),
        "en_quick": "28.1 ms (live video) and 38.7 ms (Dec 22 benchmark) measure UI-triggered simulated promotion only, skipping detection while MySQL stays up. 2.21 s is our separate real docker stop ddb-dbms1 outage test—1.54 s from the first missed probe (one 1.5 s sweep + second miss + confirmation) plus 24.83 ms promotion until 5,957 Beijing users read cleanly—followed by 1.19 s GTID failback.",
    },
    16: {
        "novice": (
            "这是非常诚实且能拿高分的系统架构权衡题：**是的，可能会丢！** 因为我们的主备同步采用**异步 GTID 复制**（主库提交完立刻回复客户端，后台异步传给对端备库），如果主库在最新几毫秒变更还没传到备库时突然断电，那笔最新提交确实可能丢失（行业称 **`RPO > 0`**，RPO 是恢复点目标，即允许丢失的数据时间窗口）；同时如果两台机器网络断开但都活着（网络分区），还需要外部强制隔离机制（**fencing**）关停旧主库防止两边同时写导致脑裂。"
            "为什么不选更重的同步方案？两点很现实的理由：① 基于 **Paxos 共识算法**的 MySQL Group Replication 至少需要 **3 台**独立物理机才能投票形成多数派，我们实验室只有 2 台主机，两台机做不了自动防脑裂；② **半同步复制（Semi-Sync）** 会让每一次提交和每一轮 XA 都多等一次跨机网络往返（RTT），拖慢日常写入。"
            "为了守住回切底线，我们在老主库恢复后严格执行两步校验：第一步先跑 **`GTID_SUBSET(旧主库, 备库)`** 检查回归主库有没有备库不知道的分叉提交（一旦分叉立刻中止回切，绝不静默覆盖）；第二步确认无分叉后，反向同步并用 **`WAIT_FOR_EXECUTED_GTID_SET`** 等到老主库 100% 追平故障期间备库新写的所有记录才切回！"
        ),
        "en_quick": "Yes—with async GTID, commits not yet shipped before an abrupt crash can be lost (RPO > 0), and network partitions need external fencing. We chose async GTID because 2 hosts cannot form a 3-node Paxos quorum and semi-sync adds cross-host RTT to every commit/XA phase. On failback, GTID_SUBSET catches any divergent history on the returning primary before WAIT_FOR_EXECUTED_GTID_SET confirms full catch-up.",
    },
    17: {
        "novice": (
            "要分清楚「**单个数据库容器挂了**」和「**主机 1 整台物理机拔电源**」："
            "① 如果只是主机 1 的 `DBMS1` 容器挂了，或者主机 2 的 `DBMS2` 容器挂了，因为它们的热备库都在**对端另一台物理机**上，系统能在约 2.2 秒自动切换继续服务。"
            "② 但如果把主机 1（`qjh000`）整台物理机直接拔电，因为我们的单实例协调器、Redis 和 HDFS NameNode（这套负责调度和记目录的服务叫**控制面 Control Plane**）目前都部署在主机 1 上，控制面会跟着中断。"
            "这是两机实验架构的客观边界——如果升级成生产集群，至少需要 3 台物理机，部署多副本协调器（Raft/etcd）、**Redis Sentinel**（Redis 自动主备哨兵）以及基于 **JournalNodes**（共享日志仲裁节点）的 **HDFS NameNode HA**（双主备目录管家）。"
        ),
        "en_quick": "A single MySQL container crash recovers automatically in ~2.2 s via the opposite-host standby. Losing all of qjh000 would still interrupt the single Coordinator, Redis, and HDFS NameNode (control plane), which in production require a 3+ host HA control plane with Redis Sentinel and HDFS NameNode HA.",
    },
    18: {
        "novice": (
            "我们实现了**两种不同层次**的迁移，正好分别对应加分项 A2/A3 和 A4："
            "① **分片级弹性扩缩容（`+DBMS3` 900.8 ms / `-DBMS3` 优雅排空 1,007.9 ms）**：把 4 个分片一共 **11,022 行**从 `DBMS2` 搬到 `DBMS3`（两台实例都在主机 2 `qjh002` 上），包括**成对绑定**的科技文章 `article_technology`（5,500 行）和科技统计 `beread_technology`（5,500 行，必须成对搬迁才能让科技类 `Article ⋈ Be-Read` 继续在本地连接），加上周榜 `popular_weekly`（17 行）和月榜 `popular_monthly`（5 行）。"
            "② **真正的跨物理主机迁移（`DC1 qjh000 → DC2 qjh002`，49.0 ms）**：执行带 `WHERE` 条件的 `UPDATE user SET region='Hong Kong' WHERE uid='...'` 时，系统通过 XA 2PC 把这位用户本人和他在 `user_read` 表里的全部派生阅读记录，真正跨物理主机从北京机器原子搬到香港机器！"
        ),
        "en_quick": "+DBMS3 / -DBMS3 moves 4 fragments (paired article_technology 5,500 + beread_technology 5,500, plus 22 weekly/monthly ranks = 11,022 rows) between DBMS2 and DBMS3 on qjh002 in 900.8 / 1,007.9 ms. True cross-host migration (qjh000 → qjh002) is demonstrated by UPDATE user SET region='Hong Kong' WHERE uid='...', moving User and derived user_read rows via XA in 49.0 ms.",
    },
    19: {
        "novice": (
            "分片搬家最怕踩两个大坑：一是「搬到一半有人往老地方写了新数据，结果搬完一清老地方，新数据被误删了」；二是「搬完家协调器一重启，把新地址忘了，又跑去老地方找」。"
            "我们的防线把两个坑彻底填平：① 搬家开始时，全局操作门 **`OperationGate`** 会先**排空**正在运行的请求并让新请求短暂排队（不到 1 秒），彻底消除边搬边写的竞态；"
            "② 整个搬迁包在单一 **MySQL XA 事务**里：分批复制到目标库 → 从目标库**回读核验**每一批主键（每行唯一身份证号）都完整到位 → 只按核验通过的主键精确删除源库行（绝不用宽泛的条件整段删）→ 原子更新保存在持久化磁盘卷（`ddb_coordinator_state`）里的 **SQLite 分片目录**。"
            "我们专门在真机实测过扩容后立刻重启协调器：重启后它重新加载 SQLite 目录，三节点下查文章总数照样精确等于 **10,000**！"
        ),
        "en_quick": "OperationGate drains in-flight work and pauses new traffic during the sub-second transfer so concurrent writes cannot be lost. Inside one XA transaction we copy in batches, read back and verify primary keys on the target, delete only verified source keys, and persist placement in the SQLite volume—surviving coordinator restart with COUNT=10,000.",
    },
    20: {
        "novice": (
            "批量导入是系统正式对外服务前，把 102 万条初始数据灌进空表的初始化动作。"
            "MySQL 原生命令 **`LOAD DATA LOCAL INFILE`** 能把客户端切分好的数据文件直接流式灌进数据表，绕过了反复把几十万条 `INSERT` 文本拆成 SQL 语法树的开销，实测 **18.22 秒**导完（读表写入速度高达 57,277 行/秒），比把多行拼成批量 `INSERT`（23.02 秒）快 **1.26 倍**（耗时缩减 21%）。"
            "批量导入在定位上属于上线前的离线运维初始化步骤——万一中途断电，清空空表重跑一次即可，随后再算 `Be-Read` 和排行榜；而系统上线后的所有日常在线增删改，全部严格走 **XA 2PC** 原子事务。"
        ),
        "en_quick": "Parallel LOAD DATA LOCAL INFILE ingests 1.02M rows in 18.22 s (1.26× faster than batched INSERT at 23.02 s, 21% shorter) by bypassing SQL parsing. It is an offline initialization step (truncate and rerun if interrupted), whereas online DML uses strict XA 2PC.",
    },
    21: {
        "novice": (
            "我们同时建设了「本地秒级自动单测」和「双物理机真机实测」两道质量防线："
            "① **本地 36 项单元测试（0.35 秒跑完）**：用轻量级内存 SQLite 和模拟 MySQL XA、GTID、WebHDFS 响应的**协议模拟桩（测试替身）**，全自动验证分片裁剪、关裁剪副本去重、`DISTINCT`、`OFFSET/LIMIT`、XA 崩溃恢复和备库升主保护；"
            "② **双物理机真机实测（`qjh000` + `qjh002`）**：在 12 月 22 日跑完完整加固快照（`verified_revision_results.json`），又在 12 月 23 日合并 PR #2 后重跑了全链路冒烟检查 **`smoke_test.py`**、双副本一致性核对 **`check_replicas.py`**、以及 10 组交替 **`compare_q4.py`**（`7,259.62 ms` vs `7.05 ms` = `1,029.4×`，全部原始数据提交保存在 `post_pr2_verification_2026_12_23.json`）。"
        ),
        "en_quick": "We verify with 36 automated unit tests using SQLite and protocol doubles (0.35 s) plus full two-host live runs on qjh000 & qjh002: smoke_test, check_replicas, 30,496-file SHA-256 media_audit, real docker stop observe_ha, and paired compare_q4 (1,030.7× Dec 22; 1,029.4× post-PR2 Dec 23 in post_pr2_verification_2026_12_23.json).",
    },
    22: {
        "novice": (
            "这种开放题最能展示我们对分布式数据库体系的成熟理解，按优先级答清三点最亮眼："
            "① **消除控制面单点**：把单机 SQLite（存分片目录和 XA 决策日志）升级到 3 节点以上的 **Raft / etcd** 共识集群，并开启 **HDFS NameNode HA**（双目录管家热备），做到哪怕整台物理机拔电也不中断服务；"
            "② **不停写在线迁移**：把全局 `OperationGate` 细化成分片级锁，并用基于数据库变更日志监听的 **CDC（Change Data Capture，变更数据捕获）** 做双写追平迁移，让大规模分片搬家期间新写入无需排队暂停；"
            "③ **自动防脑裂与零丢失选项**：接入外部硬件级断电隔离 **STONITH**（直译「一枪干掉失联节点」，确保旧主库绝不再乱写），并为高价值表提供可选半同步复制实现零数据丢失（**`RPO = 0`**）。"
        ),
        "en_quick": "Top three upgrades: (1) Raft/etcd-backed coordinator state and HDFS NameNode HA across 3+ hosts to remove control-plane SPOFs; (2) per-fragment locking and CDC-based online migration so writes never pause; (3) external STONITH fencing and optional semi-sync replication for zero-RPO critical tables.",
    },
}


# =============================================================================
# Unified Block Renderers (Markdown & HTML from the EXACT SAME data)
# =============================================================================

SCHEDULE_HEADERS = ["阶段", "主讲人", "时间窗口", "时长", "语速参考（WPM = 每分钟英文词数）"]
SCHEDULE_ROWS = [
    ["第 1–6 页（封面、三通路、双机架构、五表分片、批量导入、实时监控动图）", "**Ziwei Yuan (Liam)**", "`00:00–03:00`", "3 分 00 秒", "~119 WPM（从容自然）"],
    ["第 7–11 页（查询优化/Q4、XA 2PC、HDFS/Top-5、高可用、扩缩容——均含实机动图）", "**Pablo Biedma**", "`03:00–06:05`", "3 分 05 秒", "~123 WPM（紧凑清晰）"],
    ["第 12 页完整视频上半场（监控、SQL 裁剪/连接、Be-Read、日榜与视频）", "**Ziwei Yuan (Liam)**", "视频 `00:00–01:13`", "1 分 13 秒", "~93 WPM（留有余量）"],
    ["第 12 页完整视频下半场（周/月榜、XA 写与迁区、主备切换、DBMS3 扩缩容）", "**Pablo Biedma**", "视频 `01:13–02:27`", "1 分 14 秒", "~105 WPM（留有余量）"],
    ["**合计（含约 15 秒切页与启动视频缓冲）**", "**50/50 均分**", "**约 08:45**", "**留 1 分钟+ 现场缓冲**", "**稳稳控制在 10 分钟内**"],
]


def render_blocks_to_md(blocks) -> list[str]:
    lines: list[str] = []
    for b in blocks:
        t = b["type"]
        if t == "chapter":
            lines.extend([f"## {b['title']}", ""])
        elif t == "section":
            lines.extend([f"### {b['title']}", ""])
        elif t == "p":
            lines.extend([b["text"], ""])
        elif t == "bullets":
            for it in b["items"]:
                lines.append(f"- {it}")
            lines.append("")
        elif t == "numbered":
            for idx, it in enumerate(b["items"], 1):
                lines.append(f"{idx}. {it}")
            lines.append("")
        elif t == "table":
            lines.append("| " + " | ".join(b["headers"]) + " |")
            lines.append("|" + "|".join(["---"] * len(b["headers"])) + "|")
            for r in b["rows"]:
                lines.append("| " + " | ".join(r) + " |")
            lines.append("")
        elif t == "code":
            lines.append(f"```{b.get('lang', '')}")
            lines.append(b["code"])
            lines.append("```")
            lines.append("")
        elif t == "figure":
            lines.append(f"![{b['caption']}](slides_assets/v4/zh/{b['img']})")
            lines.append(f"*{b['caption']}*")
            lines.append("")
        elif t == "callout":
            lines.append(f"> **{b['title']}**  ")
            for seg in b["text"].split("\n"):
                lines.append(f"> {seg}")
            lines.append("")
        elif t == "two_col":
            lines.append(f"**{b['left_title']}**")
            lines.append("")
            for seg in b["left_text"].split("\n"):
                lines.append(seg)
            lines.append("")
            lines.append(f"**{b['right_title']}**")
            lines.append("")
            for seg in b["right_text"].split("\n"):
                lines.append(seg)
            lines.append("")
    return lines


def render_blocks_to_html(blocks) -> str:
    out: list[str] = []
    for b in blocks:
        t = b["type"]
        if t == "chapter":
            cls = "ch pb" if "第二章" in b["title"] else "ch"
            out.append(f'<h2 class="{cls}">{md_inline_to_html(b["title"])}</h2>')
        elif t == "section":
            out.append(f'<h3 class="sec">{md_inline_to_html(b["title"])}</h3>')
        elif t == "p":
            html_p = "<br/>".join(md_inline_to_html(seg.strip()) for seg in b["text"].split("\n"))
            out.append(f"<p>{html_p}</p>")
        elif t == "bullets":
            lis = []
            for it in b["items"]:
                body = "<br/>".join(md_inline_to_html(s.strip()) for s in it.split("\n"))
                lis.append(f"<li>{body}</li>")
            out.append(f'<ul class="plain">{"".join(lis)}</ul>')
        elif t == "numbered":
            lis = []
            for it in b["items"]:
                body = "<br/>".join(md_inline_to_html(s.strip()) for s in it.split("\n"))
                lis.append(f"<li>{body}</li>")
            out.append(f'<ol class="plain">{"".join(lis)}</ol>')
        elif t == "table":
            ths = "".join(f"<th>{md_inline_to_html(h)}</th>" for h in b["headers"])
            trs = []
            for r in b["rows"]:
                tds = "".join(f"<td>{md_inline_to_html(c)}</td>" for c in r)
                trs.append(f"<tr>{tds}</tr>")
            out.append(f'<table class="data"><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table>')
        elif t == "code":
            out.append(f'<pre class="sql-box"><code>{html_lib.escape(b["code"])}</code></pre>')
        elif t == "figure":
            uri = img_b64(DIAG_ZH / b["img"])
            cls = "fig dark" if b.get("dark") else "fig"
            w = b.get("width", "100%")
            out.append(
                f'<div class="{cls}">'
                f'<img src="{uri}" style="width:{w};margin:0 auto;" alt="{html_lib.escape(b["caption"])}"/>'
                f'<div class="cap">{md_inline_to_html(b["caption"])}</div></div>'
            )
        elif t == "callout":
            body = "<br/>".join(md_inline_to_html(seg.strip()) for seg in b["text"].split("\n"))
            out.append(
                f'<div class="callout">'
                f'<div class="ctitle">{md_inline_to_html(b["title"])}</div>'
                f"<div>{body}</div></div>"
            )
        elif t == "two_col":
            left_lines = "".join(f"<p>{md_inline_to_html(seg)}</p>" for seg in b["left_text"].split("\n"))
            right_lines = "".join(f"<p>{md_inline_to_html(seg)}</p>" for seg in b["right_text"].split("\n"))
            out.append(
                f'<div class="grid2">'
                f'<div class="box"><h4>{md_inline_to_html(b["left_title"])}</h4>{left_lines}</div>'
                f'<div class="box"><h4>{md_inline_to_html(b["right_title"])}</h4>{right_lines}</div>'
                f"</div>"
            )
    return "\n".join(out)


# =============================================================================
# Full Document Builders (MD + PDF)
# =============================================================================

FOOTER_LINKS = [
    ("完整学术报告与操作手册", "report/report_and_manual.pdf"),
    ("12/22 双机快照", "report/verified_revision_results.json"),
    ("12/23 复测快照", "report/post_pr2_verification_2026_12_23.json"),
    ("部署核对清单", "DEMO_CHECKS.md"),
    ("英文演示视频", "demo_walkthrough_en.mp4"),
]


def build_markdown() -> str:
    md: list[str] = []
    md.append(f"# {dc.META['title_zh']} — 零基础全景答辩手册（9 分钟版）")
    md.append("")
    md.append("> **团队成员**：Ziwei Yuan (Liam) `2026310771`（组长 · Slides 1–6 & 视频 00:00–01:13） / Pablo Biedma `2026380020`（Slides 7–11 & 视频 01:13–02:27）  ")
    md.append("> **答辩日期**：2026 年 12 月 29 日  ｜  **目标时长**：约 **8 分 45 秒**（为 10 分钟答辩留出 1 分钟以上现场缓冲）")
    md.append("")
    md.append(
        "**阅读说明**：这本手册专门为零数据库基础的同学设计——**开头不放死记硬背的术语表**，所有专业词都会在用到它的那一段用大白话直接讲透；"
        "每一章、每一道 Q&A 都 100% 独立自洽，假设你只看这一份文档就能完全听懂整套系统怎么工作、上台怎么讲、以及老师会怎么问。"
    )
    md.append("")
    md.append("---")
    md.append("")

    # Chapters 1 & 2 (exact same structured source as PDF!)
    md.extend(render_blocks_to_md(CHAPTER_1_BLOCKS))
    md.append("---")
    md.append("")
    md.extend(render_blocks_to_md(CHAPTER_2_BLOCKS))
    md.append("---")
    md.append("")

    # Chapter 3
    md.append("## 第三章：9 分钟双人答辩实操讲稿（含逐页中文意译、动作提示与术语小贴士）")
    md.append("")
    md.append(dc.META["budget_zh"])
    md.append("")
    md.append(
        "第 6–11 页已直接内嵌 **1.5× 速自动循环的实机演示 GIF 动图**；"
        "第 12 页保留完整 **02:27 无声英文演示视频**（在 PowerPoint 放映模式下点击离线播放，备用文件：[demo_walkthrough_en.mp4](demo_walkthrough_en.mp4)）。问答阶段停留在第 12 页即可。"
        "下表中的 **`WPM`** 指每分钟讲的英文词数（Words Per Minute），日常从容演讲一般在 110–130 WPM 之间。"
    )
    md.append("")
    md.append("| " + " | ".join(SCHEDULE_HEADERS) + " |")
    md.append("|" + "|".join(["---"] * len(SCHEDULE_HEADERS)) + "|")
    for r in SCHEDULE_ROWS:
        md.append("| " + " | ".join(r) + " |")
    md.append("")

    # Liam Main Talk
    md.append("## Liam   /   上半场主讲稿（Slides 1–6 · 00:00–03:00）")
    md.append("")
    md.append("从第 1 页封面开始，放轻松、照着自然语速讲；第 6 页最后一句微笑交棒给 Pablo 并翻到第 7 页。")
    md.append("")
    for s in dc.MAIN_SLIDES[:6]:
        c = SLIDE_COACHING[s["num"]]
        md.append(f"### {s['time']}   {s['num']}. {s['title_en']}（{s['title_zh']}）")
        md.append("")
        md.append(s["spoken"])
        md.append("")
        md.append(f"- **这句话你在讲什么（中文意译）**：{c['meaning']}")
        md.append(f"- **现场动作与视线**：{c['action']}")
        for tip in c["tips"]:
            md.append(f"- **本页术语秒懂**：{tip}")
        md.append("")

    # Liam Demo
    md.append("## Liam   /   演示视频上半场解说（Slide 12 · 视频 00:00–01:13）")
    md.append("")
    md.append("切到第 12 页点击视频后开始计时。不需要死盯秒表，**直接看屏幕上的画面变化开口就行**，01:11 前说完交棒给 Pablo。")
    md.append("")
    for cue in [x for x in dc.DEMO_CUES if x["speaker"] == "Liam"]:
        md.append(f"**{cue['ts']}** *[{cue['trigger_zh']}]*  {cue['spoken']}")
        md.append(f"> 中文意思：{DEMO_MEANING_ZH[cue['ts']]}")
        md.append("")

    # Pablo Main Talk
    md.append("## Pablo   /   下半场主讲稿（Slides 7–11 · 03:00–06:05）")
    md.append("")
    md.append("以下为 Pablo 主讲内容（保留完整英文原稿，并附上每页中文梗概与术语速解，方便你听懂衔接、在第 11 页结束时顺畅接回第 12 页视频）。")
    md.append("")
    for s in dc.MAIN_SLIDES[6:]:
        c = SLIDE_COACHING[s["num"]]
        md.append(f"### {s['time']}   {s['num']}. {s['title_en']}（{s['title_zh']}）")
        md.append("")
        md.append(s["spoken"])
        md.append("")
        md.append(f"- **本页大意与衔接**：{c['meaning']}")
        md.append(f"- **你的配合提示**：{c['action']}")
        for tip in c["tips"]:
            md.append(f"- **关键术语速解**：{tip}")
        md.append("")

    # Pablo Demo
    md.append("## Pablo   /   演示视频下半场解说（Slide 12 · 视频 01:13–02:27）")
    md.append("")
    md.append("01:13 画面切到周榜（绿色 `DBMS2` 框）时 Pablo 接手；01:43 红色模拟故障卡片弹出后讲解；02:22 九宫格总结收尾并邀请老师提问。")
    md.append("")
    for cue in [x for x in dc.DEMO_CUES if x["speaker"] == "Pablo"]:
        md.append(f"**{cue['ts']}** *[{cue['trigger_zh']}]*  {cue['spoken']}")
        md.append(f"> 中文意思：{DEMO_MEANING_ZH[cue['ts']]}")
        md.append("")

    md.append("---")
    md.append("")

    # Chapter 4
    md.append("## 第四章：老师高频追问 22 题深度预案（每题 100% 独立自洽、零回跳）")
    md.append("")
    md.append(
        "下面 22 道题覆盖了分布式数据库老师最爱问的全部核心与刁钻角度。**每一道题都 100% 独立自洽**——里面提到任何概念（包括 Q4、XA、GTID、HDFS、Redis 等）都会就地讲清，不需要前后翻找。"
        "标着 `[Liam]` 或 `[Liam / Pablo]` 的题目建议你优先看熟；标着 `[Pablo]` 的看懂白话原理即可，真被点名也能稳稳接住！"
    )
    md.append("")
    for grp in dc.QA_GROUPS:
        md.append(f"### {grp['group_zh']}")
        md.append("")
        for item in grp["items"]:
            coach = QA_COACHING[item["num"]]
            md.append(f"#### Q{item['num']}. {item['q_zh']}  `[推荐主答：{item['owner']}]`")
            md.append(f"*（英文问法：{item['q_en']}）*")
            md.append("")
            md.append(f"- **白话先懂原理**：{coach['novice']}")
            md.append(f"- **答辩严谨回答（中文）**：{item['a_zh']}")
            md.append(f"- **英文速答参考**：{coach['en_quick']}")
            md.append("")

    md.append("---")
    md.append("  /  ".join(f"[{label}]({href})" for label, href in FOOTER_LINKS))
    return "\n".join(md) + "\n"


def render_pdf(out_pdf: Path):
    """Render an illustrated, book-grade beginner's tutorial PDF via headless Chrome."""
    ch1_html = render_blocks_to_html(CHAPTER_1_BLOCKS)
    ch2_html = render_blocks_to_html(CHAPTER_2_BLOCKS)

    def render_schedule_html():
        ths = "".join(f"<th>{md_inline_to_html(h)}</th>" for h in SCHEDULE_HEADERS)
        trs = []
        for idx, r in enumerate(SCHEDULE_ROWS):
            cls = ' class="total-row"' if idx == len(SCHEDULE_ROWS) - 1 else ""
            tds = "".join(f"<td>{md_inline_to_html(c)}</td>" for c in r)
            trs.append(f"<tr{cls}>{tds}</tr>")
        return f'<table class="sched"><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table>'

    def render_slides_html(slides, is_liam):
        blocks = []
        accent = "#1D4ED8" if is_liam else "#006D68"
        bg_soft = "#EFF6FF" if is_liam else "#F0FDFA"
        for s in slides:
            c = SLIDE_COACHING[s["num"]]
            tips_html = "".join(f"<li>{md_inline_to_html(tip)}</li>" for tip in c["tips"])
            tips_box = f'<ul class="tips">{tips_html}</ul>' if tips_html else ""
            blocks.append(f"""
            <div class="slide-card" style="border-left-color:{accent};">
              <div class="slide-head">
                <span class="ts" style="background:{bg_soft};color:{accent};">{html_lib.escape(s['time'])}</span>
                <span class="stitle">Slide {s['num']}：{html_lib.escape(s['title_zh'])}</span>
                <span class="sen">{html_lib.escape(s['title_en'])}</span>
              </div>
              <div class="en-quote">{html_lib.escape(s['spoken'])}</div>
              <div class="meaning"><strong>中文大意：</strong>{md_inline_to_html(c['meaning'])}</div>
              <div class="action"><strong>现场动作：</strong>{md_inline_to_html(c['action'])}</div>
              {tips_box}
            </div>""")
        return "".join(blocks)

    def render_demo_html(speaker):
        accent = "#1D4ED8" if speaker == "Liam" else "#006D68"
        rows = []
        for cue in [x for x in dc.DEMO_CUES if x["speaker"] == speaker]:
            rows.append(f"""
            <div class="demo-row">
              <div class="dts" style="color:{accent};">{html_lib.escape(cue['ts'])}</div>
              <div class="dbody">
                <div class="dtrig">画面信号：{md_inline_to_html(cue['trigger_zh'])}</div>
                <div class="den">{html_lib.escape(cue['spoken'])}</div>
                <div class="dzh">中文：{md_inline_to_html(DEMO_MEANING_ZH[cue['ts']])}</div>
              </div>
            </div>""")
        return "".join(rows)

    qa_sections = []
    for grp in dc.QA_GROUPS:
        qa_sections.append(f'<h3 class="qa-grp">{html_lib.escape(grp["group_zh"])}</h3>')
        for it in grp["items"]:
            coach = QA_COACHING[it["num"]]
            badge_bg = "#DBEAFE" if "Liam" in it["owner"] else "#CCFBF1"
            badge_col = "#1E40AF" if "Liam" in it["owner"] else "#0F766E"
            novice_html = "<br/>".join(md_inline_to_html(seg.strip()) for seg in coach["novice"].split("\n"))
            qa_sections.append(f"""
            <div class="qa-card">
              <div class="qa-q">
                <span>Q{it['num']}. {md_inline_to_html(it['q_zh'])}</span>
                <span class="owner" style="background:{badge_bg};color:{badge_col};">主答：{html_lib.escape(it['owner'])}</span>
              </div>
              <div class="qa-qen">{html_lib.escape(it['q_en'])}</div>
              <div class="qa-novice"><strong>白话先懂原理：</strong>{novice_html}</div>
              <div class="qa-std"><strong>严谨答辩要点：</strong>{md_inline_to_html(it['a_zh'])}</div>
              <div class="qa-en"><strong>英文速答参考：</strong>{html_lib.escape(coach['en_quick'])}</div>
            </div>""")

    footer_html = " &nbsp;·&nbsp; ".join(
        f"<span><strong>{html_lib.escape(label)}</strong>：<code>{html_lib.escape(href)}</code></span>"
        for label, href in FOOTER_LINKS
    )

    doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 13mm 14mm 14mm 14mm; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  font-family: "PingFang SC", "Hiragino Sans GB", -apple-system, "Helvetica Neue", sans-serif;
  color: #0F172A; line-height: 1.62; font-size: 10.4px;
}}
a {{ color: #1D4ED8; text-decoration: none; }}
.cover {{
  background: linear-gradient(145deg, #061427 0%, #0F2744 100%);
  color: #F8FAFC; border-radius: 14px; padding: 18px 22px; margin-bottom: 12px;
}}
.cover .kicker {{ color: #5BE6D0; font-size: 9.8px; font-weight: 800; letter-spacing: 1px; }}
.cover h1 {{ font-size: 19px; font-weight: 800; margin-top: 5px; color: #FFFFFF; }}
.cover .meta {{ font-size: 10.2px; color: #CBD5E1; margin-top: 7px; }}
.cover .note {{
  margin-top: 9px; background: rgba(91,230,208,0.12); border-left: 3px solid #5BE6D0;
  padding: 7px 11px; border-radius: 6px; font-size: 10px; color: #E2E8F0;
}}
h2.ch {{
  font-size: 14px; font-weight: 800; color: #0B1C34;
  border-bottom: 2.5px solid #006D68; padding-bottom: 4px; margin: 14px 0 9px 0;
  page-break-after: avoid;
}}
h3.sec {{
  font-size: 11.6px; font-weight: 800; color: #1D4ED8; margin: 11px 0 5px 0;
  page-break-after: avoid;
}}
p {{ margin-bottom: 6px; color: #1E293B; }}
ul.plain, ol.plain {{ margin: 4px 0 8px 18px; color: #1E293B; }}
ul.plain li, ol.plain li {{ margin-bottom: 4.5px; }}
.fig {{
  margin: 7px 0 9px 0; text-align: center; page-break-inside: avoid;
  border: 1px solid #DDE5EE; border-radius: 10px; padding: 7px; background: #F8FAFC;
}}
.fig.dark {{ background: #061427; border-color: #1E3A5F; }}
.fig img {{ height: auto; border-radius: 6px; display: block; }}
.fig .cap {{ font-size: 9.2px; color: #64748B; margin-top: 5px; font-weight: 600; }}
.fig.dark .cap {{ color: #94A3B8; }}
.callout {{
  background: #FFFBEB; border: 1px solid #FCD34D; border-left: 4px solid #D97706;
  border-radius: 8px; padding: 8px 11px; margin: 7px 0 9px 0; font-size: 9.9px; color: #78350F;
  page-break-inside: avoid;
}}
.callout .ctitle {{ font-weight: 800; margin-bottom: 3px; color: #92400E; }}
.grid2 {{ display: flex; gap: 10px; margin: 7px 0 9px 0; page-break-inside: avoid; }}
.box {{
  flex: 1; background: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 9px;
  padding: 8px 11px; font-size: 9.7px;
}}
.box h4 {{ font-size: 10.6px; color: #0B1C34; margin-bottom: 5px; border-bottom: 1px solid #E2E8F0; padding-bottom: 3px; }}
.box p {{ margin-bottom: 3.5px; line-height: 1.5; }}
pre.sql-box {{
  background: #0F172A; color: #E2E8F0; border-radius: 8px; padding: 9px 12px;
  margin: 6px 0 8px 0; font-family: "SF Mono", Menlo, monospace; font-size: 9.6px;
  line-height: 1.55; white-space: pre-wrap; page-break-inside: avoid;
}}
pre.sql-box code {{ background: transparent; color: #E2E8F0; padding: 0; font-size: 9.6px; }}
table.data, table.sched {{
  width: 100%; border-collapse: collapse; margin: 7px 0 10px 0; font-size: 9.3px;
  page-break-inside: avoid;
}}
table.data th, table.sched th {{
  background: #0B1C34; color: #FFF; padding: 5.5px 7px; text-align: left; font-weight: 700;
}}
table.data td, table.sched td {{
  border-bottom: 1px solid #E2E8F0; padding: 5.5px 7px; vertical-align: top;
}}
table.data tr:nth-child(even) td, table.sched tr:nth-child(even) td {{ background: #F8FAFC; }}
table.sched tr.total-row td {{ background: #EFF6FF; font-weight: 700; border-top: 1.5px solid #1D4ED8; }}
.pb {{ page-break-before: always; }}
.slide-card {{
  border: 1px solid #CBD5E1; border-left: 4px solid #1D4ED8; border-radius: 8px;
  padding: 8px 11px; margin-bottom: 8px; page-break-inside: avoid; background: #FFFFFF;
}}
.slide-head {{ display: flex; align-items: baseline; gap: 7px; flex-wrap: wrap; margin-bottom: 4px; }}
.ts {{ font-family: "SF Mono", Menlo, monospace; font-size: 9.4px; font-weight: 800; padding: 2px 6px; border-radius: 5px; }}
.stitle {{ font-size: 11px; font-weight: 800; color: #0B1C34; }}
.sen {{ font-size: 9.2px; color: #64748B; }}
.en-quote {{
  background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; padding: 6.5px 9px;
  font-family: -apple-system, "Helvetica Neue", sans-serif; font-size: 10.2px; color: #0F172A;
  font-weight: 500; margin-bottom: 5px; line-height: 1.48;
}}
.meaning {{ font-size: 9.8px; color: #1E293B; margin-bottom: 3px; }}
.action {{ font-size: 9.5px; color: #B45309; margin-bottom: 3px; }}
ul.tips {{ margin: 3px 0 0 15px; font-size: 9.4px; color: #334155; }}
ul.tips li {{ margin-bottom: 2px; }}
.demo-row {{
  display: flex; gap: 10px; padding: 5.5px 0; border-bottom: 1px solid #E2E8F0;
  page-break-inside: avoid;
}}
.dts {{ width: 42px; font-family: "SF Mono", Menlo, monospace; font-size: 10.6px; font-weight: 800; flex-shrink: 0; }}
.dtrig {{ font-size: 9.3px; font-weight: 700; color: #B45309; margin-bottom: 2px; }}
.den {{ font-size: 10.1px; font-weight: 600; color: #0B1C34; }}
.dzh {{ font-size: 9.4px; color: #475569; margin-top: 2px; }}
h3.qa-grp {{
  font-size: 11.5px; font-weight: 800; color: #006D68; background: #E6F5F3;
  padding: 5px 10px; border-radius: 6px; margin: 11px 0 7px 0; page-break-after: avoid;
}}
.qa-card {{
  border: 1px solid #DDE5EE; border-radius: 8px; padding: 8px 11px; margin-bottom: 7.5px;
  background: #FFFFFF; page-break-inside: avoid;
}}
.qa-q {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8px; font-size: 10.6px; font-weight: 800; color: #0B1C34; }}
.owner {{ font-size: 8.8px; font-weight: 700; padding: 1.5px 7px; border-radius: 99px; white-space: nowrap; }}
.qa-qen {{ font-size: 9.1px; color: #64748B; font-style: italic; margin: 2px 0 4.5px 0; }}
.qa-novice {{ background: #F0FDFA; border-left: 3px solid #006D68; padding: 5.5px 9px; border-radius: 5px; font-size: 9.8px; color: #0F172A; margin-bottom: 4.5px; }}
.qa-std {{ font-size: 9.6px; color: #334155; margin-bottom: 4px; }}
.qa-en {{ font-size: 9.4px; color: #1E3A8A; background: #EFF6FF; padding: 5px 8px; border-radius: 5px; }}
code {{ font-family: "SF Mono", Menlo, monospace; font-size: 9.1px; background: #F1F5F9; padding: 1px 4px; border-radius: 3px; color: #0F172A; }}
.footer-ref {{
  margin-top: 12px; padding-top: 8px; border-top: 1.5px solid #CBD5E1;
  font-size: 9px; color: #475569; line-height: 1.6; page-break-inside: avoid;
}}
</style></head><body>

<div class="cover">
  <div class="kicker">DISTRIBUTED DATABASE SYSTEMS · 2026-12-29 FINAL DEFENSE HANDBOOK</div>
  <h1>面向跨地域文章阅读的分布式数据库系统 — 零基础全景答辩手册</h1>
  <div class="meta">Ziwei Yuan (Liam) 2026310771（组长 · Slides 1–6 &amp; 视频上半场）  ｜  Pablo Biedma 2026380020（Slides 7–11 &amp; 视频下半场）  ｜  目标时长约 08:45（留 1 分钟+ 现场缓冲）</div>
  <div class="note">
    <strong>阅读说明：</strong>这本手册专门为零数据库基础的同学编写——<strong>开头不放死记硬背的术语表</strong>，所有专业词都会在用到它的那一段用大白话直接讲清；每一章、每一道 Q&amp;A 都 100% 独立自洽，假设你只看这一份文档就能完全听懂整套系统怎么工作、上台怎么讲、以及老师会怎么问。
  </div>
</div>

{ch1_html}

{ch2_html}

<div class="pb"></div>
<h2 class="ch">第三章：9 分钟双人答辩实操讲稿（含逐页中文意译、动作提示与术语小贴士）</h2>
<p>{md_inline_to_html(dc.META['budget_zh'])} 第 6–11 页已内嵌 <strong>1.5× 速自动循环实机动图</strong>，第 12 页嵌入完整 <strong>02:27 无声英文视频</strong>（备用文件 <code>demo_walkthrough_en.mp4</code>）。下表中的 <code>WPM</code> 指每分钟讲的英文词数（Words Per Minute），日常从容演讲一般在 110–130 WPM。</p>
{render_schedule_html()}

<h3 class="sec" style="color:#1D4ED8;">Liam 上半场主讲稿（Slides 1–6 · 00:00–03:00）</h3>
<p>从第 1 页封面开始，放轻松按自然语速讲；第 6 页最后一句微笑交棒给 Pablo 并翻到第 7 页。</p>
{render_slides_html(dc.MAIN_SLIDES[:6], True)}

<h3 class="sec" style="color:#1D4ED8;">Liam 演示视频上半场解说（Slide 12 · 视频 00:00–01:13）</h3>
<p>切到第 12 页点击播放视频即可。不用死盯秒表，<strong>直接看屏幕画面变化开口就行</strong>，01:11 前讲完交棒给 Pablo。</p>
{render_demo_html("Liam")}

<div class="pb"></div>
<h3 class="sec" style="color:#006D68;">Pablo 下半场主讲稿（Slides 7–11 · 03:00–06:05 · 附完整中文大意与术语速解）</h3>
<p>保留完整英文原稿并附上每页中文梗概与术语速解，方便你听懂衔接、在第 11 页末尾自然接回第 12 页视频。</p>
{render_slides_html(dc.MAIN_SLIDES[6:], False)}

<h3 class="sec" style="color:#006D68;">Pablo 演示视频下半场解说（Slide 12 · 视频 01:13–02:27）</h3>
<p>01:13 切到周榜绿色框时 Pablo 接手；01:43 红色模拟故障卡片弹出后讲解；02:22 九宫格收尾邀请老师提问。</p>
{render_demo_html("Pablo")}

<div class="pb"></div>
<h2 class="ch">第四章：老师高频追问 22 题深度预案（每题 100% 独立自洽、零回跳）</h2>
<p>下面 22 道题覆盖了分布式数据库答辩的全部核心与刁钻追问。<strong>每一道题都 100% 独立自洽</strong>——里面提到的任何概念（如 Q4、XA、GTID、HDFS、Redis 等）都在本题里直接讲明白，无需前后翻找。标着「主答：Liam」或「Liam / Pablo」的题建议优先熟读，其余题看懂「白话先懂原理」即可从容接招。</p>
{"".join(qa_sections)}

<div class="footer-ref">
  <strong>配套参考文件（仓库内相对路径）：</strong><br/>
  {footer_html}
</div>

</body></html>"""

    # Hard assertion: ZERO raw ** or backticks anywhere in rendered HTML!
    assert_no_raw_markdown(doc)

    tmp_html = Path("/tmp/ddb_defense_docs/DEFENSE_PRESENTER_GUIDE_ZH.html")
    tmp_html.parent.mkdir(parents=True, exist_ok=True)
    tmp_html.write_text(doc, encoding="utf-8")

    last_err = None
    for attempt in range(3):
        proc = subprocess.run(
            [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--no-pdf-header-footer",
                f"--print-to-pdf={out_pdf}",
                tmp_html.as_uri(),
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if proc.returncode == 0 and out_pdf.exists() and out_pdf.stat().st_size > 10_000:
            return
        last_err = f"attempt {attempt + 1} rc={proc.returncode} stderr={proc.stderr[-300:]}"
    raise RuntimeError(f"Chrome PDF export failed for {out_pdf}: {last_err}")


def main():
    md_text = build_markdown()
    md_path = ROOT / "DEFENSE_PRESENTER_GUIDE_ZH.md"
    md_path.write_text(md_text, encoding="utf-8")

    pdf_path = ROOT / "DEFENSE_PRESENTER_GUIDE_ZH.pdf"
    render_pdf(pdf_path)
    print(f"Built {md_path.name} ({len(md_text):,} chars) & {pdf_path.name} ({pdf_path.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
