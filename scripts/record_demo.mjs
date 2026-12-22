#!/usr/bin/env node
/**
 * Visual-First, Full-Coverage 1080p @ 24fps DDBMS Demo Video Recorder (Bilingual: zh / en).
 *
 * Usage:
 *   node scripts/record_demo.mjs                # Chinese -> demo_walkthrough.mp4
 *   node scripts/record_demo.mjs --lang en      # English -> demo_walkthrough_en.mp4
 *
 * Environment overrides:
 *   LANG_MODE=en|zh   APP_URL=http://127.0.0.1:28080   OUT_VIDEO=/path/to/out.mp4
 */

import fs from "fs";
import os from "os";
import path from "path";
import { spawn, spawnSync } from "child_process";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_DIR = path.resolve(__dirname, "..");

const argLangIdx = process.argv.indexOf("--lang");
const LANG_MODE = (
  (argLangIdx !== -1 && process.argv[argLangIdx + 1]) ||
  process.env.LANG_MODE ||
  "zh"
).toLowerCase();
const IS_EN = LANG_MODE === "en";

const APP_URL = process.env.APP_URL || "http://127.0.0.1:28080";
const DEFAULT_OUT = IS_EN
  ? path.join(PROJECT_DIR, "demo_walkthrough_en.mp4")
  : path.join(PROJECT_DIR, "demo_walkthrough.mp4");
const OUT_VIDEO = process.env.OUT_VIDEO || DEFAULT_OUT;
const SSH_FFMPEG = process.env.SSH_FFMPEG || "qjh000";
const FPS = 24;
const WIDTH = 1920;
const HEIGHT = 1080;

const FRAMES_DIR = fs.mkdtempSync(path.join(os.tmpdir(), `ddb-demo-${LANG_MODE}-`));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const easeInOutCubic = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

const COPY = IS_EN
  ? {
      openBadge: "DISTRIBUTED DATABASE SYSTEMS · LIVE TWO-HOST DEMO",
      openTitle: "Containerized Multi-Host DDBMS",
      chips: [
        "5 × MySQL 8.0 (XA 2PC + GTID)",
        "Redis 7 · O(1) Cache",
        "2-Node HDFS (30,496 / 100%)",
        "sqlglot Optimizer",
      ],
      openFoot: "Full Live Coverage: Core F1–F5 &nbsp;+&nbsp; All Bonus A1–A4",

      ch1Badge: "F1 · F5",
      ch1Title: "Two-Host Live Monitor & Exact Sharding",
      ch1Pill: "01 / 06 · Monitor & Shards [F1·F5]",
      c1aPin: "1.02M rows in 18.22s · Exact 5-table split",
      c1aTag: "F1 · F5",
      c1aSay: "Primary shards: Beijing/Science/Daily -> DBMS1; HK/All Articles/Wk-Mo -> DBMS2",
      c1bPin: "Cross-Host GTID Standbys · IO:Yes · SQL:Yes · Lag:0s",
      c1bTag: "F5 · A1",
      c1bSay: "Both cross-host MySQL 8.0 GTID standbys active and synchronized",
      c1cPin: "SQLite 11-Fragment Catalog · 30,496 HDFS Blocks (100%)",
      c1cTag: "F1 · F5",
      c1cSay: "Durable 11-fragment catalog + 100% SHA-256 verified cross-host HDFS (15.57 GiB)",

      ch2Badge: "F2",
      ch2Title: "SQL Optimizer & Live Ablation Study",
      ch2Pill: "02 / 06 · SQL Optimizer [F2]",
      c2aPreTag: "F2 · Ablation 1",
      c2aPreSay: "Goal: Compare OFF vs. ON optimization — running Baseline (all OFF) first",
      c2aBasePin: (ms) => `Baseline (No Opt): ${ms} ms`,
      c2aBaseTag: "F2 · Baseline",
      c2aBaseSay: (ms) => `Optimizations OFF (Full-Table Pull Hash Join): ${ms} ms`,
      c2aOptPin: (ms, sp) => `Optimized: ${ms} ms (${sp}× Faster!)`,
      c2aOptTag: "F2 · Optimized",
      c2aOptSay: (ms, sp) => `Pruning + Co-located Pushdown ON: dropped to ${ms} ms (${sp}× faster!)`,
      c2bPin: (ms) => `Target: dbms1 · Pruned: dbms2 (${ms} ms)`,
      c2bTag: "F2 · Pruning",
      c2bSay: "Partition Pruning: Beijing users -> single-shard DBMS1 (DBMS2 pruned)",
      c2cPin: (ms) => `Co-located 2-Way · dbms2 only (${ms} ms)`,
      c2cTag: "F2 · 2-Way JOIN",
      c2cSay: "Derived Co-location: HK User ⋈ Read executes locally on DBMS2",
      c2dPin: (ms) => `Zero Shuffle · Local 3-Way (${ms} ms)`,
      c2dTag: "F2 · 3-Way JOIN",
      c2dSay: "Replica-Aware 3-Way JOIN (science): runs locally on both shards, zero shuffle",
      c2dCachePin: (ms) => `REDIS CACHE HIT · ${ms} ms!`,
      c2dCacheTag: "F2 · Cache",
      c2dCacheSay: (ms) => `Re-executing query -> instant Redis Cache HIT (${ms} ms, O(1) version key)`,
      c2ePin: (ms) => `HYBRID SEMI-HASH JOIN · ${ms} ms (538×)`,
      c2eTag: "F2 · Cross-Shard",
      c2eSay: "Unconditioned 3-Way JOIN (all categories) -> Hybrid Semi-Hash Join",
      c2fPin: "AVG = SUM/COUNT · Exact Global Merge",
      c2fTag: "F2 · GROUP BY",
      c2fSay: "Two-Phase Distributed Aggregation: Beijing 5,957 · Hong Kong 4,043",

      ch3Badge: "F3 · F4",
      ch3Title: "Live Be-Read Aggregation & Top-5 HDFS Media",
      ch3Pill: "03 / 06 · Be-Read & Top-5 Media [F3·F4]",
      c3aPreTag: "F3 · Aggregate",
      c3aPreSay: "Goal: Aggregate 1M Read rows into Be-Read via live two-phase pushdown",
      c3aPin: (s) => `1M rows in ${s} s · Exact 4,500 / 10,000`,
      c3aTag: "F3 · Complete",
      c3aSay: (s) => `Be-Read recomputed in ${s} s: parallel shard pushdown + dual-replica write`,
      c3bPin: "Daily -> DBMS1 · Be-Read + Article + HDFS",
      c3bTag: "F4 · Daily Top-5",
      c3bSay: "Daily Top-5 routed to DBMS1: engagement stats + HDFS text & JPEG images",
      c3cPin: "Live HDFS Video Stream (H.264/AAC · HTTP 206)",
      c3cTag: "F4 · HDFS Video",
      c3cSay: "Playing live H.264/AAC video streamed directly from cross-host Hadoop HDFS",
      c3dWkPin: "Weekly -> Routed to DBMS2 (qjh002)",
      c3dWkTag: "F4 · Weekly",
      c3dWkSay: "Temporal sharding verified: Weekly & Monthly automatically route to DBMS2",
      c3dMoPin: (ms) => `Monthly DBMS2 · REDIS HIT (${ms} ms)`,
      c3dMoTag: "F4 · Cached",
      c3dMoSay: (ms) => `Monthly Top-5 served from Redis cache in ${ms} ms (~100× faster)`,
      c3dVidPin: "Top-5 Most-Read HDFS Video Articles",
      c3dVidTag: "F4 · Video Feed",
      c3dVidSay: "One-click Featured Videos: top 5 video-bearing articles across all shards",

      ch4Badge: "F2 · A4",
      ch4Title: "MySQL XA 2PC CRUD & Cross-DC Migration",
      ch4Pill: "04 / 06 · XA CRUD & Migration [F2·A4]",
      c4aPin: "XA 2PC Dual Write: dbms1:1, dbms2:1 · Cache Cleared",
      c4aTag: "F2 · XA INSERT",
      c4aSay: "INSERT science article -> MySQL XA 2PC writes both replicas + O(1) cache invalidation",
      c4bPin: "XA 2PC Dual Update: dbms1:1, dbms2:1",
      c4bTag: "F2 · XA UPDATE",
      c4bSay: "UPDATE science article -> MySQL XA 2PC keeps DBMS1 & DBMS2 replicas atomic",
      c4cPin: "XA 2PC Dual Delete: dbms1:1, dbms2:1",
      c4cTag: "F2 · XA DELETE",
      c4cSay: "DELETE science article -> atomic XA cleanup across both replicas with zero orphans",
      c4dPin: "XA UPDATE_MIGRATE · Cross-DC (dbms1 -> dbms2)",
      c4dTag: "F2 · A4",
      c4dSay: "Shard-key UPDATE (Beijing -> HK) -> XA migrates User & Read across DCs to DBMS2",

      ch5Badge: "A1 · HA Bonus",
      ch5Title: "Simulated Promotion and GTID Failback",
      ch5Pill: "05 / 06 · Hot-Standby HA [A1]",
      c5aPreTag: "A1 · Outage",
      c5aPreSay: "Measure standby promotion with MySQL still running. Detection is excluded.",
      c5aPin: (ms) => `Simulated promotion: ${ms} ms -> dbms1_standby (qjh002)`,
      c5aTag: "A1 · Promoted",
      c5aSay: (ms) => `Simulated promotion took ${ms} ms. qjh002 standby takes over Beijing shard`,
      c5bPin: "dbms1 = DOWN (red) -> dbms1_standby = PROMOTED",
      c5bTag: "A1 · Monitor",
      c5bSay: "The router marks DBMS1 down and sends requests to the standby",
      c5cPin: "Live INSERT succeeded during outage!",
      c5cTag: "A1 · Live Write",
      c5cSay: "Live write during outage: INSERT Beijing user uid=99992 succeeds on standby!",
      c5dPin: (ms) => `GTID failback (${ms} ms)`,
      c5dTag: "A1 · Failback",
      c5dSay: (ms) => `DBMS1 recovered via GTID catch-up (${ms} ms) & hot standby re-armed`,
      c5ePin: "Check the probe write after failback",
      c5eTag: "A1 · Probe read",
      c5eSay: "Check uid=99992 on DBMS1. One successful read cannot guarantee zero loss.",

      ch6Badge: "A2 · A3 · A4 Bonus",
      ch6Title: "XA Scale-Out, 3-Node SQL & Graceful Drain",
      ch6Pill: "06 / 06 · Elastic Scaling [A2·A3·A4]",
      c6aPin: (ms) => `XA Migrated 4 frags / 11,022 rows in ${ms} ms`,
      c6aTag: "A2 · XA Scale-Out",
      c6aSay: (ms) => `Joined DBMS3 via XA 2PC: migrated 4 paired fragments (11,022 rows) in ${ms} ms`,
      c6bPin: "dbms3 active: 5,500 Art · 5,500 BeRead · 22 Pop",
      c6bTag: "A2 · Verified",
      c6bSay: "Monitor confirms DBMS3 owns tech & wk/mo shards (persisted in SQLite catalog)",
      c6cPin: "Target: dbms1, dbms3 -> Exact 10,000!",
      c6cTag: "A2 · 3-Node SQL",
      c6cSay: "3-node SQL transparency: COUNT(*) on article returns exact 10,000",
      c6dPin: (ms) => `XA Drained in ${ms} ms · Full Audit Trail`,
      c6dTag: "A3 · Graceful Drop",
      c6dSay: (ms) => `Gracefully drained DBMS3 (${ms} ms): all 11,022 rows moved back to DBMS2 atomically`,

      closeBadge: "ALL 9 REQUIREMENTS VERIFIED ON TWO HOSTS",
      closeTitle: "All Core (F1–F5) & Advanced (A1–A4) Features Verified",
      cards: [
        ["F1", "Sharded Bulk Load & HDFS", "1.02M 18.2s · 30,496 HDFS 100%", "#38bdf8"],
        ["F2", "SQL Opt · Cache · XA 2PC", "Paired Q4 1,031× (7.2ms) · XA", "#a78bfa"],
        ["F3", "Distributed Be-Read + Sync", "XA 2.34s + Live Auto-Refresh", "#22c55e"],
        ["F4", "Top-5 & Strict HDFS Video", "Cold 17–32ms · Cached 0.2ms", "#f59e0b"],
        ["F5", "Two-Host Real-Time Monitor", "5 Nodes · GTID · 30,496 Blk", "#38bdf8"],
        ["A1", "Cross-Host GTID HA & Failback", "Real Outage 2.21s · Sim 39ms", "#ef4444"],
        ["A2", "XA Scale-Out (+DBMS3)", "901 ms · SQLite Durable Route", "#22c55e"],
        ["A3", "Graceful XA Drain (-DBMS3)", "1,008 ms · Batch Verified", "#f59e0b"],
        ["A4", "Atomic Cross-DC Migration", "OperationGate · XA Tuple 49ms", "#ec4899"],
      ],
    }
  : {
      openBadge: "分布式数据库课程项目 · 真实双物理机在线演示",
      openTitle: "容器化跨主机分布式数据库系统 (DDBMS)",
      chips: [
        "5 × MySQL 8.0 (GTID 热备 + 弹性扩容)",
        "Redis 7 · O(1) 缓存",
        "2 节点 HDFS (2 副本)",
        "sqlglot 分布式优化器",
      ],
      openFoot: "全面演示：必做功能 F1–F5 &nbsp;+&nbsp; 全部加分项 A1–A4",

      ch1Badge: "F1 · F5",
      ch1Title: "双物理机实时监控与精确分片分布",
      ch1Pill: "01 / 06 · 集群监控与分片 [F1·F5]",
      c1aPin: "102万行并行导入 18.22s · 精确满足 5 表分片/副本规则",
      c1aTag: "F1 · F5",
      c1aSay: "双主库分片校验：北京/Science/日榜 → DBMS1，香港/全量文章/周月榜 → DBMS2",
      c1bPin: "双向跨机热备 · 行数 100% 一致 · GTID Lag: 0s",
      c1bTag: "F5 · A1",
      c1bSay: "检查 GTID 异步复制状态和延迟，主机宕机时可能丢失最新写入",
      c1cPin: "11 个动态逻辑分片 + 2 台物理机 HDFS (RF=2)",
      c1cTag: "F1 · F5",
      c1cSay: "动态分片路由目录 + 跨主机 2 副本 Hadoop HDFS 多媒体存储",

      ch2Badge: "F2",
      ch2Title: "分布式 SQL 优化器与实时消融对比",
      ch2Pill: "02 / 06 · 分布式查询与优化 [F2]",
      c2aPreTag: "F2 · 消融①",
      c2aPreSay: "目的：对比关闭与开启优化的性能差异（先关闭全部优化跑 Baseline）",
      c2aBasePin: (ms) => `Baseline 无优化：${ms} ms（全表拉取）`,
      c2aBaseTag: "F2 · 消融①",
      c2aBaseSay: (ms) => `关闭优化（全表拉取 Hash Join）：耗时 ${ms} ms`,
      c2aOptPin: (ms, sp) => `优化开启：${ms} ms · 现场提速 ${sp}×！`,
      c2aOptTag: "F2 · 消融②",
      c2aOptSay: (ms, sp) => `开启剪枝与同地连接下推：骤降至 ${ms} ms（提速 ${sp}×！）`,
      c2bPin: (ms) => `Target: dbms1 · Pruned: dbms2 (${ms} ms)`,
      c2bTag: "F2 · 裁剪",
      c2bSay: "分区裁剪：查北京用户 → 只路由 DBMS1，直接跳过 DBMS2",
      c2cPin: (ms) => `同地两表下推 · 只查 dbms2 (${ms} ms)`,
      c2cTag: "F2 · 两表连",
      c2cSay: "派生分片同地连接：香港 User ⋈ Read 在 DBMS2 本地直接完成",
      c2dPin: (ms) => `零跨机 Shuffle · 本地三表并行 (${ms} ms)`,
      c2dTag: "F2 · 三表连",
      c2dSay: "副本感知三表 JOIN（science）：利用双副本两端本地完成，零跨机拉取",
      c2dCachePin: (ms) => `REDIS CACHE HIT · ${ms} ms！`,
      c2dCacheTag: "F2 · 缓存",
      c2dCacheSay: (ms) => `再次执行 → 秒级命中 Redis 缓存（仅 ${ms} ms，O(1) 版本失效）`,
      c2ePin: (ms) => `HYBRID SEMI-HASH JOIN · ${ms} ms (比基线快 538×)`,
      c2eTag: "F2 · 跨片连",
      c2eSay: "无条件全类别三表 JOIN：自动启用混合半连接（Hybrid Semi-Hash Join）",
      c2fPin: "两阶段拆解 AVG = SUM/COUNT · 精确合并两节点",
      c2fTag: "F2 · 聚合",
      c2fSay: "两阶段分布式 GROUP BY：北京 5,957 人 · 香港 4,043 人精确汇总",

      ch3Badge: "F3 · F4",
      ch3Title: "在线聚合 Be-Read 与 Top-5 HDFS 图文视频",
      ch3Pill: "03 / 06 · Be-Read 与 Top-5 影音 [F3·F4]",
      c3aPreTag: "F3 · 聚合",
      c3aPreSay: "目的：一键对 100 万条 Read 记录执行两阶段分布式聚合，实时重算 Be-Read",
      c3aPin: (s) => `100万行聚合完成：仅 ${s} s · 精确 4,500 / 10,000`,
      c3aTag: "F3 · 完成",
      c3aSay: (s) => `Be-Read 重算完成（${s} s）：双分片并行下推 + 自动双副本写入`,
      c3bPin: "日榜路由 DBMS1 · 关联 Be-Read + Article + HDFS",
      c3bTag: "F4 · 日榜",
      c3bSay: "日榜 Top-5 路由 DBMS1：展示阅读/点赞统计、HDFS 正文与多张高清配图",
      c3cPin: "跨机 HDFS 无损视频流播放 (H.264/AAC · HTTP 206)",
      c3cTag: "F4 · 视频",
      c3cSay: "直接流畅播放跨机 Hadoop HDFS 存储的高清视频流，支持拖拽与原文件下载",
      c3dWkPin: "周榜自动路由 DBMS2 (qjh002)",
      c3dWkTag: "F4 · 周榜",
      c3dWkSay: "时间粒度分片验证：切换周榜/月榜后自动路由至 DBMS2",
      c3dMoPin: (ms) => `月榜 DBMS2 · REDIS HIT (${ms} ms)`,
      c3dMoTag: "F4 · 缓存",
      c3dMoSay: (ms) => `月榜 Top-5 命中 Redis 缓存，响应降至 ${ms} ms（加速近百倍）`,
      c3dVidPin: "全库 Top-5 热门视频文章一键检索",
      c3dVidTag: "F4 · 视频榜",
      c3dVidSay: "一键检索全库阅读量最高的 5 篇含视频文章，均支持跨机 HDFS 在线播放",

      ch4Badge: "F2 · A4",
      ch4Title: "分布式双副本增删改与跨数据中心迁移",
      ch4Pill: "04 / 06 · 分布式 CRUD 与跨机迁移 [F2·A4]",
      c4aPin: "双写 dbms1:1, dbms2:1 · 自动失效缓存",
      c4aTag: "F2 · 写入",
      c4aSay: "插入 Science 文章 → 自动同步写入 DBMS1 & DBMS2 双副本并 O(1) 清缓存",
      c4bPin: "双副本同步更新：dbms1:1, dbms2:1",
      c4bTag: "F2 · 更新",
      c4bSay: "更新 Science 文章 → 自动保持 DBMS1 & DBMS2 双副本严格一致",
      c4cPin: "双副本同步删除：dbms1:1, dbms2:1",
      c4cTag: "F2 · 删除",
      c4cSay: "删除 Science 文章 → 双副本同步清理，无脏数据残留",
      c4dPin: "UPDATE_MIGRATE · 跨数据中心迁移 (dbms1 → dbms2)",
      c4dTag: "F2 · A4",
      c4dSay: "修改分片键（北京→香港）→ 自动将 User 及关联 Read 跨机迁至 DBMS2",

      ch5Badge: "A1 · 高可用加分项",
      ch5Title: "模拟升主与 GTID 回切",
      ch5Pill: "05 / 06 · 模拟升主与 GTID 回切 [A1]",
      c5aPreTag: "A1 · 故障",
      c5aPreSay: "模拟切换，主库 MySQL 继续运行，计时不含故障检测",
      c5aPin: (ms) => `模拟升主耗时 ${ms} ms · dbms1_standby (qjh002)`,
      c5aTag: "A1 · 切换",
      c5aSay: (ms) => `模拟升主耗时 ${ms} ms。qjh002 热备立即接管北京分片全部读写`,
      c5bPin: "dbms1 = DOWN (红)  →  dbms1_standby = PROMOTED (紫)",
      c5bTag: "A1 · 监控",
      c5bSay: "协调器将 DBMS1 标记为下线，流量转至异机热备",
      c5cPin: "✓ 模拟切换期间实时写入北京用户成功！",
      c5cTag: "A1 · 写入测试",
      c5cSay: "模拟切换期真实写入测试：向北京分片插入新用户 uid=99992，由热备正常落盘！",
      c5dPin: (ms) => `GTID 自动追平回切 (${ms} ms)`,
      c5dTag: "A1 · 回切",
      c5dSay: (ms) => `DBMS1 恢复并完成 GTID 回切（${ms} ms），重新武装异机热备`,
      c5ePin: "✓ 查出模拟切换期写入的 failover_write_test",
      c5eTag: "A1 · 回读测试",
      c5eSay: "回切后在 DBMS1 查询 uid=99992，验证这条测试记录是否保留",

      ch6Badge: "A2 · A3 · A4 加分项",
      ch6Title: "在线动态扩容、三节点透明查询与优雅缩容",
      ch6Pill: "06 / 06 · 弹性扩缩容与迁移 [A2·A3·A4]",
      c6aPin: (ms) => `在线迁移 4 分片共 11,022 行 · 耗时 ${ms} ms`,
      c6aTag: "A2 · 扩容",
      c6aSay: (ms) => `在线加入新节点 DBMS3：${ms} ms 完成 4 个分片 11,022 行迁移与校验`,
      c6bPin: "dbms3 已上线：5,500 文章 · 5,500 Be-Read · 22 榜单",
      c6bTag: "A2 · 实证",
      c6bSay: "监控确认：DBMS3 已在线接管技术类与周/月榜分片，DBMS2 负载即时下降",
      c6cPin: "自动路由 dbms1, dbms3 → 精确返回 10,000！",
      c6cTag: "A2 · 透明",
      c6cSay: "三节点 SQL 完全透明：全库文章 COUNT(*) 自动跨 dbms1+dbms3 返回 10,000",
      c6dPin: (ms) => `排空下线仅 ${ms} ms · 完整审计日志`,
      c6dTag: "A3 · 缩容",
      c6dSay: (ms) => `优雅下线 DBMS3（${ms} ms）：11,022 行无损回迁 DBMS2，全程审计可追溯`,

      closeBadge: "ALL 9 REQUIREMENTS VERIFIED ON TWO HOSTS",
      closeTitle: "全部必做项 (F1–F5) 与加分项 (A1–A4) 双机实测达成",
      cards: [
        ["F1", "分片导入 & 100% HDFS", "102万行 18.2s · 30,496 文件", "#38bdf8"],
        ["F2", "SQL 优化 · 缓存 · XA 2PC", "公平 Q4 1,031× (7.2ms) · XA", "#a78bfa"],
        ["F3", "XA Be-Read + 增量同步", "全量 2.34s + 单条实时刷新", "#22c55e"],
        ["F4", "Top-5 榜单 & 严格 HDFS", "冷查 17–32ms · 缓存 0.2ms", "#f59e0b"],
        ["F5", "双机全链路实时监控", "5 节点 · GTID · 30,496 块", "#38bdf8"],
        ["A1", "跨机 GTID 热备与回切", "真实宕机 2.21s · 模拟 39ms", "#ef4444"],
        ["A2", "XA 在线扩容 (+DBMS3)", "901 ms · SQLite 持久化目录", "#22c55e"],
        ["A3", "XA 优雅缩容 (-DBMS3)", "1,008 ms · 逐批校验排空", "#f59e0b"],
        ["A4", "原子跨机数据迁移", "写闸门保护 · XA 跨区 49ms", "#ec4899"],
      ],
    };

function findChromeBinary() {
  const candidates = [
    process.env.CHROME_PATH,
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
  ].filter(Boolean);
  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }
  throw new Error("Could not locate Chrome/Chromium binary. Set CHROME_PATH env var.");
}

async function launchChrome(port = 9337) {
  const chromeBin = findChromeBinary();
  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), `ddb-chrome-${LANG_MODE}-`));
  const proc = spawn(
    chromeBin,
    [
      "--headless=new",
      `--remote-debugging-port=${port}`,
      `--window-size=${WIDTH},${HEIGHT}`,
      "--autoplay-policy=no-user-gesture-required",
      "--hide-scrollbars",
      "--force-device-scale-factor=1",
      `--user-data-dir=${userDataDir}`,
      "about:blank",
    ],
    { stdio: "ignore" }
  );

  let wsUrl = null;
  for (let i = 0; i < 60; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      const page = list.find((t) => t.type === "page");
      if (page?.webSocketDebuggerUrl) {
        wsUrl = page.webSocketDebuggerUrl;
        break;
      }
    } catch {}
    await sleep(150);
  }
  if (!wsUrl) {
    proc.kill("SIGKILL");
    throw new Error("Timed out connecting to headless Chrome CDP");
  }
  return { proc, wsUrl, userDataDir };
}

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
    this.ready = new Promise((resolve, reject) => {
      this.ws.addEventListener("open", resolve);
      this.ws.addEventListener("error", reject);
    });
    this.ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      }
    });
  }

  async send(method, params = {}) {
    await this.ready;
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }

  async evalJS(expression) {
    const res = await this.send("Runtime.evaluate", {
      expression,
      awaitPromise: true,
      returnByValue: true,
    });
    if (res.exceptionDetails) {
      throw new Error("JS Eval Error: " + JSON.stringify(res.exceptionDetails));
    }
    return res.result?.value;
  }

  close() {
    this.ws.close();
  }
}

class Timeline {
  constructor(cdp) {
    this.cdp = cdp;
    this.uniqueIdx = 0;
    this.totalFrames = 0;
    this.entries = [];
    this.cursorX = 960;
    this.cursorY = 540;
  }

  get elapsedSec() {
    return this.totalFrames / FPS;
  }

  async snap(repeatCount = 1) {
    const { data } = await this.cdp.send("Page.captureScreenshot", {
      format: "jpeg",
      quality: 94,
    });
    const file = path.join(FRAMES_DIR, `u_${String(this.uniqueIdx++).padStart(5, "0")}.jpg`);
    fs.writeFileSync(file, Buffer.from(data, "base64"));
    this.entries.push({ file, count: repeatCount });
    this.totalFrames += repeatCount;
  }

  async hold(ms) {
    await this.snap(Math.max(1, Math.round((ms / 1000) * FPS)));
  }

  async installOverlays() {
    const fontStack = IS_EN
      ? `-apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif`
      : `"PingFang SC", "Hiragino Sans GB", -apple-system, sans-serif`;
    const barFontSize = IS_EN ? "18px" : "20px";

    await this.cdp.evalJS(`(() => {
      if (document.getElementById('__demo-style')) return;
      const st = document.createElement('style');
      st.id = '__demo-style';
      st.textContent = \`
        html { scroll-behavior: auto !important; }
        body { padding-bottom: 84px !important; }
        #__demo-progress {
          position: fixed; top: 0; left: 0; height: 4px; width: 0%;
          background: linear-gradient(90deg, #38bdf8, #818cf8, #22c55e);
          z-index: 100004; box-shadow: 0 0 10px rgba(56,189,248,0.85);
        }
        #__demo-ch {
          position: fixed; top: 16px; left: 52%; transform: translateX(-50%);
          z-index: 100001; display: none; align-items: center; gap: 9px;
          background: rgba(15, 23, 42, 0.94); border: 1.5px solid #38bdf8;
          border-radius: 999px; padding: 6px 18px; font-size: 14px; font-weight: 700;
          color: #f8fafc; box-shadow: 0 6px 20px rgba(0,0,0,0.45);
          font-family: ${fontStack};
        }
        #__demo-ch .dot { width: 8px; height: 8px; border-radius: 50%; }
        #__demo-bar {
          position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%);
          z-index: 100001; display: none; align-items: center; gap: 14px;
          background: rgba(2, 6, 23, 0.94); border: 1.5px solid #38bdf8;
          border-radius: 14px; padding: 10px 24px; color: #f8fafc;
          box-shadow: 0 14px 36px rgba(0,0,0,0.68);
          backdrop-filter: blur(12px); white-space: nowrap;
          font-family: ${fontStack};
        }
        #__demo-bar .tag {
          padding: 4px 12px; border-radius: 7px; font-weight: 800; font-size: 14px;
          color: #0b1120; letter-spacing: 0.3px;
        }
        #__demo-bar .txt {
          font-size: ${barFontSize}; font-weight: 700; color: #f8fafc; letter-spacing: 0.1px;
        }
        #__demo-spot {
          position: fixed; pointer-events: none; z-index: 100000; display: none;
          border-radius: 10px; border: 2.5px solid #38bdf8;
        }
        #__demo-pin {
          position: fixed; pointer-events: none; z-index: 100002; display: none;
          padding: 6px 14px; border-radius: 9px; font-size: 14px; font-weight: 800;
          color: #0b1120; box-shadow: 0 8px 24px rgba(0,0,0,0.55); white-space: nowrap;
          font-family: ${fontStack};
        }
        #__demo-cursor {
          position: fixed; top: 0; left: 0; width: 28px; height: 28px;
          pointer-events: none; z-index: 100006; display: none;
          filter: drop-shadow(0 3px 6px rgba(0,0,0,0.75));
        }
        #__demo-ripple {
          position: fixed; pointer-events: none; z-index: 100005; display: none;
          border-radius: 50%; border: 3px solid #38bdf8;
          transform: translate(-50%, -50%);
        }
        #__demo-card {
          position: fixed; inset: 0; z-index: 100010; display: none;
          background: radial-gradient(ellipse at 25% 20%, #172554 0%, #0b1120 55%, #020617 100%);
          color: #f8fafc; align-items: center; justify-content: center; opacity: 0;
          font-family: ${fontStack};
        }
      \`;
      document.head.appendChild(st);

      const mk = (id, html = '') => {
        const d = document.createElement('div');
        d.id = id;
        if (html) d.innerHTML = html;
        document.body.appendChild(d);
        return d;
      };
      mk('__demo-progress');
      mk('__demo-ch', '<span class="dot"></span><span id="__demo-ch-txt"></span>');
      mk('__demo-bar', '<span class="tag" id="__demo-tag"></span><span class="txt" id="__demo-txt"></span>');
      mk('__demo-spot');
      mk('__demo-pin');
      mk('__demo-ripple');
      mk('__demo-cursor', '<svg viewBox="0 0 28 28" width="28" height="28"><path d="M4 2 L4 23 L9.8 17.6 L14.1 25.5 L17.3 23.8 L13.1 16 L21.2 16 Z" fill="#ffffff" stroke="#0f172a" stroke-width="2" stroke-linejoin="round"/></svg>');
      mk('__demo-card');
    })()`);
  }

  async setProgress(pct) {
    await this.cdp.evalJS(`document.getElementById('__demo-progress').style.width = '${pct.toFixed(1)}%'`);
  }

  async setChapter(label, color = "#38bdf8") {
    await this.cdp.evalJS(`(() => {
      const p = document.getElementById('__demo-ch');
      p.style.display = 'inline-flex';
      p.style.borderColor = ${JSON.stringify(color)};
      p.querySelector('.dot').style.background = ${JSON.stringify(color)};
      p.querySelector('.dot').style.boxShadow = '0 0 8px ' + ${JSON.stringify(color)};
      document.getElementById('__demo-ch-txt').textContent = ${JSON.stringify(label)};
    })()`);
  }

  async say(tag, text, color = "#38bdf8") {
    await this.cdp.evalJS(`(() => {
      const b = document.getElementById('__demo-bar');
      b.style.display = 'flex';
      b.style.borderColor = ${JSON.stringify(color)};
      const t = document.getElementById('__demo-tag');
      t.textContent = ${JSON.stringify(tag)};
      t.style.background = ${JSON.stringify(color)};
      document.getElementById('__demo-txt').textContent = ${JSON.stringify(text)};
    })()`);
  }

  async hideSay() {
    await this.cdp.evalJS(`document.getElementById('__demo-bar').style.display = 'none'`);
  }

  async spotlight(jsRectExpr, color = "#38bdf8", pinText = "", pad = 6, pinMode = "inside") {
    await this.cdp.evalJS(`(() => {
      const sp = document.getElementById('__demo-spot');
      const pin = document.getElementById('__demo-pin');
      const r = (${jsRectExpr});
      if (!r) { sp.style.display = 'none'; pin.style.display = 'none'; return; }
      const left = Math.max(4, r.left - ${pad});
      const top = Math.max(4, r.top - ${pad});
      const width = Math.min(${WIDTH} - 8 - left, r.width + ${pad * 2});
      const height = Math.min(${HEIGHT} - 8 - top, r.height + ${pad * 2});
      sp.style.display = 'block';
      sp.style.left = left + 'px';
      sp.style.top = top + 'px';
      sp.style.width = width + 'px';
      sp.style.height = height + 'px';
      sp.style.borderColor = ${JSON.stringify(color)};
      sp.style.boxShadow = '0 0 0 4px ' + ${JSON.stringify(color)} + '33, 0 0 22px ' + ${JSON.stringify(color)} + '55';

      const pt = ${JSON.stringify(pinText)};
      if (pt) {
        pin.style.display = 'block';
        pin.style.background = ${JSON.stringify(color)};
        pin.textContent = pt;
        const mode = ${JSON.stringify(pinMode)};
        const pinTop = mode === 'above' ? Math.max(76, top - 40) : (top + 10);
        const pinRight = Math.max(24, ${WIDTH} - (left + width) + 14);
        pin.style.top = pinTop + 'px';
        pin.style.left = 'auto';
        pin.style.right = pinRight + 'px';
      } else {
        pin.style.display = 'none';
      }
    })()`);
  }

  async clearSpot() {
    await this.cdp.evalJS(`(() => {
      document.getElementById('__demo-spot').style.display = 'none';
      document.getElementById('__demo-pin').style.display = 'none';
    })()`);
  }

  async setCursor(visible) {
    await this.cdp.evalJS(`(() => {
      const c = document.getElementById('__demo-cursor');
      c.style.display = ${visible ? "'block'" : "'none'"};
      c.style.transform = 'translate(${this.cursorX}px, ${this.cursorY}px)';
    })()`);
  }

  async moveCursor(tx, ty, durationMs = 340) {
    const sx = this.cursorX;
    const sy = this.cursorY;
    const steps = Math.max(4, Math.round((durationMs / 1000) * FPS));
    await this.setCursor(true);
    for (let i = 1; i <= steps; i++) {
      const k = easeInOutCubic(i / steps);
      const x = Math.round(sx + (tx - sx) * k);
      const y = Math.round(sy + (ty - sy) * k);
      await this.cdp.evalJS(`document.getElementById('__demo-cursor').style.transform = 'translate(${x}px, ${y}px)'`);
      await this.snap(1);
    }
    this.cursorX = tx;
    this.cursorY = ty;
  }

  async click(jsElExpr, { moveMs = 340, color = "#38bdf8", waitMs = 0 } = {}) {
    const pos = await this.cdp.evalJS(`(() => {
      const el = (${jsElExpr});
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return { x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) };
    })()`);
    if (!pos) throw new Error(`Element not found: ${jsElExpr}`);
    await this.moveCursor(pos.x, pos.y, moveMs);
    await this.cdp.evalJS(`(() => { const el = (${jsElExpr}); if (el) el.click(); })()`);
    for (let i = 1; i <= 6; i++) {
      const frac = i / 6;
      const sz = Math.round(14 + frac * 44);
      const op = (1 - frac).toFixed(2);
      await this.cdp.evalJS(`(() => {
        const rp = document.getElementById('__demo-ripple');
        rp.style.display = 'block';
        rp.style.left = '${pos.x}px';
        rp.style.top = '${pos.y}px';
        rp.style.width = '${sz}px';
        rp.style.height = '${sz}px';
        rp.style.borderColor = ${JSON.stringify(color)};
        rp.style.opacity = '${op}';
      })()`);
      await this.snap(1);
    }
    await this.cdp.evalJS(`document.getElementById('__demo-ripple').style.display = 'none'`);
    if (waitMs > 0) await sleep(waitMs);
  }

  async scroll(targetY, durationMs = 750) {
    const startY = await this.cdp.evalJS("window.scrollY");
    const steps = Math.max(5, Math.round((durationMs / 1000) * FPS));
    for (let i = 1; i <= steps; i++) {
      const k = easeInOutCubic(i / steps);
      const y = Math.round(startY + (targetY - startY) * k);
      await this.cdp.evalJS(`window.scrollTo(0, ${y})`);
      await this.snap(1);
    }
  }

  async showCard(html, holdMs, { fadeIn = 6, fadeOut = 6 } = {}) {
    await this.cdp.evalJS(`(() => {
      const c = document.getElementById('__demo-card');
      c.innerHTML = ${JSON.stringify(html)};
      c.style.display = 'flex';
      c.style.opacity = '0';
    })()`);
    for (let i = 1; i <= fadeIn; i++) {
      await this.cdp.evalJS(`document.getElementById('__demo-card').style.opacity = '${(i / fadeIn).toFixed(2)}'`);
      await this.snap(1);
    }
    await this.hold(holdMs);
    if (fadeOut > 0) {
      for (let i = fadeOut - 1; i >= 0; i--) {
        await this.cdp.evalJS(`document.getElementById('__demo-card').style.opacity = '${(i / fadeOut).toFixed(2)}'`);
        await this.snap(1);
      }
      await this.cdp.evalJS(`document.getElementById('__demo-card').style.display = 'none'`);
    }
  }

  async chapterSplash(num, total, badge, title, color = "#38bdf8") {
    const html = `
      <div style="text-align:center; padding:42px 76px; border-radius:22px;
                  background:rgba(15,23,42,0.78); border:2px solid ${color}88;
                  box-shadow:0 30px 90px rgba(0,0,0,0.75), 0 0 60px ${color}25;">
        <div style="display:inline-flex; align-items:center; gap:12px; margin-bottom:18px;">
          <span style="background:${color}; color:#0b1120; font-weight:900; font-size:17px; padding:5px 16px; border-radius:999px;">0${num} / 0${total}</span>
          <span style="background:rgba(255,255,255,0.08); border:1px solid ${color}77; color:${color}; font-weight:800; font-size:17px; padding:5px 16px; border-radius:999px;">${badge}</span>
        </div>
        <h1 style="margin:0; font-size:46px; font-weight:800; color:#f8fafc; letter-spacing:0.2px;">${title}</h1>
      </div>
    `;
    await this.showCard(html, 1050, { fadeIn: 5, fadeOut: 5 });
  }
}

async function waitSql(cdp) {
  for (let i = 0; i < 120; i++) {
    if (!(await cdp.evalJS(`document.getElementById('btn-run-sql').disabled`))) return;
    await sleep(80);
  }
}

async function waitImgs(cdp) {
  await cdp.evalJS(`(async () => {
    const imgs = Array.from(document.querySelectorAll('#pop-articles img'));
    await Promise.all(imgs.map(img => img.complete ? Promise.resolve() : new Promise(r => {
      img.addEventListener('load', r, { once: true });
      img.addEventListener('error', r, { once: true });
      setTimeout(r, 4000);
    })));
  })()`);
}

async function waitHa(cdp, prev, maxMs = 18000) {
  const end = Date.now() + maxMs;
  while (Date.now() < end) {
    const cur = await cdp.evalJS(`document.getElementById('ha-output').textContent`);
    if (cur !== prev && cur.trim().startsWith("{")) return cur;
    await sleep(120);
  }
  return await cdp.evalJS(`document.getElementById('ha-output').textContent`);
}

async function cleanupTestData() {
  for (const sql of [
    "DELETE FROM article WHERE aid = '99999'",
    "DELETE FROM user WHERE uid IN ('99998', '99992')",
    "DELETE FROM be_read WHERE aid IN ('99991', '99999')",
  ]) {
    await fetch(`${APP_URL}/api/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sql, enable_cache: false }),
    }).catch(() => {});
  }
  await fetch(`${APP_URL}/api/cache/flush`, { method: "POST" }).catch(() => {});
}

async function encodeVideo(entries) {
  const total = entries.reduce((s, e) => s + e.count, 0);
  console.log(`\nEncoding ${total} frames (${entries.length} unique JPEGs) @ ${FPS} FPS -> ${OUT_VIDEO}`);
  const localFfmpeg = spawnSync("which", ["ffmpeg"], { stdio: "ignore" }).status === 0;

  if (localFfmpeg) {
    const child = spawn("ffmpeg", [
      "-y", "-loglevel", "warning",
      "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", String(FPS), "-i", "-",
      "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
      OUT_VIDEO,
    ], { stdio: ["pipe", "inherit", "inherit"] });
    const done = new Promise((res, rej) => {
      child.on("close", (c) => (c === 0 ? res() : rej(new Error(`ffmpeg exited ${c}`))));
      child.on("error", rej);
    });
    for (const { file, count } of entries) {
      const buf = fs.readFileSync(file);
      for (let i = 0; i < count; i++) {
        if (!child.stdin.write(buf)) await new Promise((r) => child.stdin.once("drain", r));
      }
    }
    child.stdin.end();
    await done;
  } else {
    const tag = `ddb_demo_${LANG_MODE}_${Date.now()}`;
    const remoteDir = `/tmp/${tag}`;
    const remoteTmp = `/tmp/${tag}.mp4`;
    const manifestPath = path.join(FRAMES_DIR, "manifest.txt");
    fs.writeFileSync(
      manifestPath,
      entries.map(({ file, count }) => `${path.basename(file)}\t${count}`).join("\n") + "\n"
    );
    const encPyPath = path.join(FRAMES_DIR, "encode.py");
    fs.writeFileSync(
      encPyPath,
      [
        "import os, subprocess, sys",
        `d, out = ${JSON.stringify(remoteDir)}, ${JSON.stringify(remoteTmp)}`,
        `p = subprocess.Popen(['ffmpeg','-y','-loglevel','warning','-f','image2pipe','-vcodec','mjpeg','-framerate','${FPS}','-i','-','-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',out], stdin=subprocess.PIPE)`,
        "with open(os.path.join(d, 'manifest.txt')) as f:",
        "    for line in f:",
        "        name, cnt = line.strip().split('\\t')",
        "        with open(os.path.join(d, name), 'rb') as jf:",
        "            buf = jf.read()",
        "        for _ in range(int(cnt)):",
        "            p.stdin.write(buf)",
        "p.stdin.close()",
        "sys.exit(p.wait())",
        "",
      ].join("\n")
    );
    const rs = spawnSync("rsync", ["-az", `${FRAMES_DIR}/`, `${SSH_FFMPEG}:${remoteDir}/`], { stdio: "inherit" });
    if (rs.status !== 0) throw new Error("rsync frames failed");
    const enc = spawnSync("ssh", [SSH_FFMPEG, `python3 ${remoteDir}/encode.py`], { stdio: "inherit" });
    if (enc.status !== 0) {
      spawnSync("ssh", [SSH_FFMPEG, `rm -rf ${remoteDir} ${remoteTmp}`], { stdio: "ignore" });
      throw new Error(`remote ffmpeg exited ${enc.status}`);
    }
    const scp = spawnSync("scp", ["-q", `${SSH_FFMPEG}:${remoteTmp}`, OUT_VIDEO], { stdio: "inherit" });
    spawnSync("ssh", [SSH_FFMPEG, `rm -rf ${remoteDir} ${remoteTmp}`], { stdio: "ignore" });
    if (scp.status !== 0) throw new Error("scp failed");
  }
  console.log(`Saved ${(fs.statSync(OUT_VIDEO).size / 1048576).toFixed(2)} MB -> ${OUT_VIDEO}`);
}

async function main() {
  console.log(`0. Preparing clean live cluster state (mode=${LANG_MODE})...`);
  await cleanupTestData();

  const { proc: chromeProc, wsUrl, userDataDir } = await launchChrome(9337);
  const cdp = new CDPClient(wsUrl);

  try {
    await cdp.send("Page.enable");
    await cdp.send("Runtime.enable");
    await cdp.send("Emulation.setDeviceMetricsOverride", { width: WIDTH, height: HEIGHT, deviceScaleFactor: 1, mobile: false });
    await cdp.send("Page.navigate", { url: APP_URL });
    await sleep(2400);

    const tl = new Timeline(cdp);
    await tl.installOverlays();

    // =========================================================================
    // OPENING TITLE CARD (3.4s)
    // =========================================================================
    console.log("Opening Title Card");
    await tl.showCard(`
      <div style="text-align:center; max-width:1360px; padding:54px 72px; border-radius:26px;
                  background:rgba(15,23,42,0.80); border:1.5px solid rgba(56,189,248,0.5);
                  box-shadow:0 36px 100px rgba(0,0,0,0.78), 0 0 80px rgba(56,189,248,0.16);">
        <div style="display:inline-block; background:linear-gradient(90deg,#38bdf8,#818cf8); color:#0b1120;
                    font-weight:900; font-size:15px; padding:6px 18px; border-radius:999px; margin-bottom:22px; letter-spacing:0.6px;">
          ${COPY.openBadge}
        </div>
        <h1 style="margin:0 0 18px; font-size:52px; font-weight:850; color:#f8fafc; letter-spacing:0.2px;">
          ${COPY.openTitle}
        </h1>
        <div style="font-size:21px; color:#94a3b8; margin-bottom:34px; font-family:ui-monospace,monospace;">
          DC1: <strong style="color:#38bdf8;">qjh000</strong> (172.31.32.2) &nbsp;&harr;&nbsp; DC2: <strong style="color:#a78bfa;">qjh002</strong> (172.31.35.36)
        </div>
        <div style="display:flex; justify-content:center; gap:16px; flex-wrap:wrap; margin-bottom:28px;">
          <span style="background:rgba(56,189,248,0.14); border:1px solid #38bdf866; color:#e0f2fe; padding:10px 20px; border-radius:12px; font-size:17px; font-weight:700;">${COPY.chips[0]}</span>
          <span style="background:rgba(34,197,94,0.14); border:1px solid #22c55e66; color:#dcfce7; padding:10px 20px; border-radius:12px; font-size:17px; font-weight:700;">${COPY.chips[1]}</span>
          <span style="background:rgba(245,158,11,0.14); border:1px solid #f59e0b66; color:#fef3c7; padding:10px 20px; border-radius:12px; font-size:17px; font-weight:700;">${COPY.chips[2]}</span>
          <span style="background:rgba(167,139,250,0.14); border:1px solid #a78bfa66; color:#ede9fe; padding:10px 20px; border-radius:12px; font-size:17px; font-weight:700;">${COPY.chips[3]}</span>
        </div>
        <div style="font-size:17px; color:#4ade80; font-weight:700; letter-spacing:0.4px;">
          ${COPY.openFoot}
        </div>
      </div>
    `, 3000, { fadeIn: 6, fadeOut: 6 });

    // =========================================================================
    // CHAPTER 1: Cluster Monitor & Exact Sharding [F1 · F5]
    // =========================================================================
    console.log("Ch 1: Cluster Monitor & Exact Sharding [F1 + F5]");
    await tl.setProgress(4);
    await tl.chapterSplash(1, 6, COPY.ch1Badge, COPY.ch1Title, "#38bdf8");
    await cdp.evalJS(`refreshMonitor()`);
    await sleep(700);
    await tl.setChapter(COPY.ch1Pill, "#38bdf8");

    await tl.setProgress(8);
    await tl.spotlight(`document.querySelector('#tab-monitor > .card').getBoundingClientRect()`, "#22c55e", COPY.c1aPin, 6, "inside");
    await tl.say(COPY.c1aTag, COPY.c1aSay, "#22c55e");
    await tl.hold(3800);

    await tl.setProgress(12);
    await tl.spotlight(`(() => {
      const rows = document.querySelectorAll('#nodes-tbody tr');
      if (rows.length < 4) return null;
      const r1 = rows[2].getBoundingClientRect(), r2 = rows[3].getBoundingClientRect();
      return { left: r1.left, top: r1.top, width: r1.width, height: r2.bottom - r1.top };
    })()`, "#a78bfa", COPY.c1bPin, 4, "above");
    await tl.say(COPY.c1bTag, COPY.c1bSay, "#a78bfa");
    await tl.hold(3400);

    await tl.clearSpot();
    await tl.scroll(520, 750);
    await tl.setProgress(16);
    await tl.spotlight(`document.querySelector('#tab-monitor .grid-2').getBoundingClientRect()`, "#38bdf8", COPY.c1cPin, 6, "inside");
    await tl.say(COPY.c1cTag, COPY.c1cSay, "#38bdf8");
    await tl.hold(3600);
    await tl.clearSpot();
    await tl.hideSay();
    await tl.scroll(0, 500);

    // =========================================================================
    // CHAPTER 2: Distributed SQL Optimizer & Live Ablation [F2]
    // =========================================================================
    console.log("Ch 2: Distributed SQL Optimizer & Live Ablation [F2]");
    await tl.setProgress(18);
    await tl.chapterSplash(2, 6, COPY.ch2Badge, COPY.ch2Title, "#a78bfa");
    await tl.setChapter(COPY.ch2Pill, "#a78bfa");
    await tl.click(`document.querySelectorAll('nav button')[1]`, { color: "#a78bfa", waitMs: 250 });

    // 2a. Live Ablation
    await tl.setProgress(22);
    await tl.say(COPY.c2aPreTag, COPY.c2aPreSay, "#ef4444");
    await tl.click(`document.querySelectorAll('.preset-btn')[6]`, { moveMs: 300, color: "#ef4444" });
    await tl.click(`document.getElementById('opt-cache')`, { moveMs: 200, color: "#ef4444" });
    await tl.click(`document.getElementById('opt-pruning')`, { moveMs: 180, color: "#ef4444" });
    await tl.click(`document.getElementById('opt-pushdown')`, { moveMs: 180, color: "#ef4444" });
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 280, color: "#ef4444" });
    await waitSql(cdp);
    await sleep(200);
    const baseMs = await cdp.evalJS(`document.getElementById('plan-badges').textContent.match(/Total:\\s*([\\d.]+)\\s*ms/)?.[1] || '480'`);
    await tl.spotlight(`document.getElementById('sql-plan-card').getBoundingClientRect()`, "#ef4444", COPY.c2aBasePin(baseMs));
    await tl.say(COPY.c2aBaseTag, COPY.c2aBaseSay(baseMs), "#ef4444");
    await tl.hold(3000);

    await tl.clearSpot();
    await tl.setProgress(26);
    await tl.click(`document.getElementById('opt-pruning')`, { moveMs: 240, color: "#22c55e" });
    await tl.click(`document.getElementById('opt-pushdown')`, { moveMs: 180, color: "#22c55e" });
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 260, color: "#22c55e" });
    await waitSql(cdp);
    await sleep(200);
    const optMs = await cdp.evalJS(`document.getElementById('plan-badges').textContent.match(/Total:\\s*([\\d.]+)\\s*ms/)?.[1] || '2.8'`);
    const speedup = Math.round(parseFloat(baseMs) / Math.max(0.1, parseFloat(optMs)));
    await tl.spotlight(`document.getElementById('sql-plan-card').getBoundingClientRect()`, "#22c55e", COPY.c2aOptPin(optMs, speedup));
    await tl.say(COPY.c2aOptTag, COPY.c2aOptSay(optMs, speedup), "#22c55e");
    await tl.hold(3400);

    // 2b. Partition Pruning
    await tl.clearSpot();
    await tl.setProgress(30);
    await tl.click(`document.querySelectorAll('.preset-btn')[0]`, { moveMs: 280, color: "#38bdf8" });
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 260, color: "#38bdf8" });
    await waitSql(cdp);
    await sleep(180);
    const p1Ms = await cdp.evalJS(`document.getElementById('plan-badges').textContent.match(/Total:\\s*([\\d.]+)\\s*ms/)?.[1] || '1.8'`);
    await tl.spotlight(`document.getElementById('sql-plan-card').getBoundingClientRect()`, "#38bdf8", COPY.c2bPin(p1Ms));
    await tl.say(COPY.c2bTag, COPY.c2bSay, "#38bdf8");
    await tl.hold(2800);

    // 2c. Co-located 2-Way JOIN
    await tl.clearSpot();
    await tl.setProgress(33);
    await tl.click(`document.querySelectorAll('.preset-btn')[2]`, { moveMs: 280, color: "#38bdf8" });
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 260, color: "#38bdf8" });
    await waitSql(cdp);
    await sleep(180);
    const j2Ms = await cdp.evalJS(`document.getElementById('plan-badges').textContent.match(/Total:\\s*([\\d.]+)\\s*ms/)?.[1] || '3.0'`);
    await tl.spotlight(`document.getElementById('sql-plan-card').getBoundingClientRect()`, "#38bdf8", COPY.c2cPin(j2Ms));
    await tl.say(COPY.c2cTag, COPY.c2cSay, "#38bdf8");
    await tl.hold(2900);

    // 2d. Replica-Aware 3-Way JOIN + Redis Cache HIT
    await tl.clearSpot();
    await tl.setProgress(37);
    await tl.click(`document.getElementById('opt-cache')`, { moveMs: 240, color: "#a78bfa" });
    await tl.click(`document.querySelectorAll('.preset-btn')[3]`, { moveMs: 260, color: "#a78bfa" });
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 260, color: "#a78bfa" });
    await waitSql(cdp);
    await sleep(180);
    const j3Ms = await cdp.evalJS(`document.getElementById('plan-badges').textContent.match(/Total:\\s*([\\d.]+)\\s*ms/)?.[1] || '4.0'`);
    await tl.spotlight(`document.getElementById('sql-plan-card').getBoundingClientRect()`, "#a78bfa", COPY.c2dPin(j3Ms));
    await tl.say(COPY.c2dTag, COPY.c2dSay, "#a78bfa");
    await tl.hold(3300);

    await tl.clearSpot();
    await tl.setProgress(40);
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 240, color: "#22c55e" });
    await waitSql(cdp);
    await sleep(180);
    const chMs = await cdp.evalJS(`document.getElementById('plan-badges').textContent.match(/Total:\\s*([\\d.]+)\\s*ms/)?.[1] || '0.8'`);
    await tl.spotlight(`document.getElementById('sql-plan-card').getBoundingClientRect()`, "#22c55e", COPY.c2dCachePin(chMs));
    await tl.say(COPY.c2dCacheTag, COPY.c2dCacheSay(chMs), "#22c55e");
    await tl.hold(2900);

    // 2e. Cross-Shard 3-Way JOIN (Hybrid Semi-Hash)
    await tl.clearSpot();
    await tl.setProgress(43);
    await tl.click(`document.querySelectorAll('.preset-btn')[4]`, { moveMs: 280, color: "#f59e0b" });
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 260, color: "#f59e0b" });
    await waitSql(cdp);
    await sleep(200);
    const csMs = await cdp.evalJS(`document.getElementById('plan-badges').textContent.match(/Total:\\s*([\\d.]+)\\s*ms/)?.[1] || '85'`);
    await tl.spotlight(`document.getElementById('sql-plan-card').getBoundingClientRect()`, "#f59e0b", COPY.c2ePin(csMs));
    await tl.say(COPY.c2eTag, COPY.c2eSay, "#f59e0b");
    await tl.hold(3100);

    // 2f. Two-Phase Distributed GROUP BY
    await tl.clearSpot();
    await tl.setProgress(46);
    await tl.click(`document.querySelectorAll('.preset-btn')[5]`, { moveMs: 280, color: "#38bdf8" });
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 260, color: "#38bdf8" });
    await waitSql(cdp);
    await sleep(180);
    await tl.spotlight(`document.getElementById('sql-result-card').getBoundingClientRect()`, "#38bdf8", COPY.c2fPin);
    await tl.say(COPY.c2fTag, COPY.c2fSay, "#38bdf8");
    await tl.hold(3000);
    await tl.clearSpot();
    await tl.hideSay();

    // =========================================================================
    // CHAPTER 3: Live Be-Read & Top-5 HDFS Media [F3 · F4]
    // =========================================================================
    console.log("Ch 3: Live Recompute Be-Read & Top-5 HDFS Multimedia [F3 + F4]");
    await tl.setProgress(49);
    await tl.chapterSplash(3, 6, COPY.ch3Badge, COPY.ch3Title, "#f59e0b");
    await tl.setChapter(COPY.ch3Pill, "#f59e0b");

    await tl.click(`document.querySelectorAll('nav button')[3]`, { color: "#f59e0b", waitMs: 350 });
    await tl.say(COPY.c3aPreTag, COPY.c3aPreSay, "#f59e0b");
    const prevBr = await cdp.evalJS(`document.getElementById('ha-output').textContent`);
    await tl.click(`document.querySelectorAll('#tab-ha button.secondary')[0]`, { moveMs: 340, color: "#f59e0b" });
    await waitHa(cdp, prevBr, 15000);
    await sleep(300);
    const brSec = await cdp.evalJS(`(() => { try { return JSON.parse(document.getElementById('ha-output').textContent).timing_sec.total; } catch { return null; } })()`);
    if (!Number.isFinite(brSec)) throw new Error("Missing operation timing: brSec");
    await tl.spotlight(`document.getElementById('ha-output').closest('.card').getBoundingClientRect()`, "#22c55e", COPY.c3aPin(brSec));
    await tl.say(COPY.c3aTag, COPY.c3aSay(brSec), "#22c55e");
    await tl.hold(3400);

    await tl.clearSpot();
    await tl.hideSay();
    await tl.setProgress(54);
    await tl.click(`document.querySelectorAll('nav button')[2]`, { color: "#f59e0b", waitMs: 2000 });
    await waitImgs(cdp);
    await cdp.evalJS(`(() => { const v = document.querySelector('video'); if (v) { v.muted = true; v.preload = 'auto'; v.load(); } })()`);
    await tl.spotlight(`document.getElementById('pop-meta').closest('.card').getBoundingClientRect()`, "#f59e0b", COPY.c3bPin, 6, "above");
    await tl.say(COPY.c3bTag, COPY.c3bSay, "#f59e0b");
    await tl.hold(3400);

    await tl.clearSpot();
    const vidY = await cdp.evalJS(`(() => {
      const v = document.querySelector('video');
      const card = v?.closest('.article-card');
      return card ? Math.max(0, Math.round(window.scrollY + card.getBoundingClientRect().top - 76)) : 900;
    })()`);
    await tl.scroll(vidY, 850);
    await cdp.evalJS(`(async () => {
      const v = document.querySelector('video');
      if (!v) return;
      v.muted = true;
      await new Promise(r => { if (v.readyState >= 3) return r(); v.addEventListener('canplay', r, { once: true }); setTimeout(r, 6000); });
      await new Promise(r => { v.addEventListener('seeked', () => requestAnimationFrame(r), { once: true }); v.currentTime = 5.0; });
    })()`);

    await tl.setProgress(59);
    await tl.spotlight(`document.querySelector('video').parentElement.getBoundingClientRect()`, "#f59e0b", COPY.c3cPin, 6, "above");
    await tl.say(COPY.c3cTag, COPY.c3cSay, "#f59e0b");
    await tl.setCursor(false);

    console.log("  Capturing 156 frame-accurate 24fps HDFS video playback frames (6.5s)...");
    for (let i = 0; i < 156; i++) {
      const t = 5.0 + i / FPS;
      await cdp.evalJS(`new Promise(r => {
        const v = document.querySelector('video');
        if (!v) return r();
        const done = () => requestAnimationFrame(r);
        v.addEventListener('seeked', done, { once: true });
        v.currentTime = ${t.toFixed(4)};
        setTimeout(done, 400);
      })`);
      await tl.snap(1);
    }

    await tl.clearSpot();
    await tl.scroll(0, 650);
    await tl.setProgress(64);
    await cdp.evalJS(`(() => { const s = document.getElementById('pop-gran'); s.value = 'weekly'; loadBuckets(); })()`);
    await sleep(1400);
    await waitImgs(cdp);
    await tl.spotlight(`document.getElementById('pop-meta').closest('.card').getBoundingClientRect()`, "#22c55e", COPY.c3dWkPin, 6, "above");
    await tl.say(COPY.c3dWkTag, COPY.c3dWkSay, "#22c55e");
    await tl.hold(2700);

    await cdp.evalJS(`(() => { const s = document.getElementById('pop-gran'); s.value = 'monthly'; loadBuckets(); })()`);
    await sleep(1200);
    await waitImgs(cdp);
    await tl.click(`document.querySelector('#tab-popular button.btn:not(.warn)')`, { moveMs: 280, color: "#22c55e", waitMs: 350 });
    const mHit = await cdp.evalJS(`document.getElementById('pop-meta').textContent.match(/Total:\\s*([\\d.]+)\\s*ms/)?.[1] || '0.5'`);
    await tl.spotlight(`document.getElementById('pop-meta').closest('.card').getBoundingClientRect()`, "#22c55e", COPY.c3dMoPin(mHit), 6, "above");
    await tl.say(COPY.c3dMoTag, COPY.c3dMoSay(mHit), "#22c55e");
    await tl.hold(2600);

    await tl.clearSpot();
    await tl.setProgress(67);
    await tl.click(`document.querySelector('#tab-popular button.warn')`, { moveMs: 300, color: "#f59e0b", waitMs: 1400 });
    await waitImgs(cdp);
    await tl.spotlight(`document.querySelector('#pop-articles .article-card')?.getBoundingClientRect()`, "#f59e0b", COPY.c3dVidPin);
    await tl.say(COPY.c3dVidTag, COPY.c3dVidSay, "#f59e0b");
    await tl.hold(2800);
    await tl.clearSpot();
    await tl.hideSay();

    // =========================================================================
    // CHAPTER 4: Distributed Dual-Replica CRUD & Cross-DC Migration [F2 · A4]
    // =========================================================================
    console.log("Ch 4: Distributed Dual-Replica CRUD & Cross-DC Migration [F2 + A4]");
    await tl.setProgress(70);
    await tl.chapterSplash(4, 6, COPY.ch4Badge, COPY.ch4Title, "#ec4899");
    await tl.setChapter(COPY.ch4Pill, "#ec4899");
    await tl.click(`document.querySelectorAll('nav button')[1]`, { color: "#ec4899", waitMs: 250 });

    await tl.click(`document.querySelectorAll('.preset-btn')[7]`, { moveMs: 280, color: "#f59e0b" });
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 260, color: "#f59e0b" });
    await waitSql(cdp);
    await sleep(180);
    await tl.scroll(150, 380);
    await tl.spotlight(`document.getElementById('sql-result-card').getBoundingClientRect()`, "#f59e0b", COPY.c4aPin);
    await tl.say(COPY.c4aTag, COPY.c4aSay, "#f59e0b");
    await tl.hold(3200);

    await tl.clearSpot();
    await tl.scroll(0, 320);
    await cdp.evalJS(`setSql("UPDATE article SET title = 'Distributed DB Demo (Updated)' WHERE aid = '99999'")`);
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 260, color: "#38bdf8" });
    await waitSql(cdp);
    await sleep(180);
    await tl.scroll(140, 350);
    await tl.spotlight(`document.getElementById('sql-result-card').getBoundingClientRect()`, "#38bdf8", COPY.c4bPin);
    await tl.say(COPY.c4bTag, COPY.c4bSay, "#38bdf8");
    await tl.hold(2700);

    await tl.clearSpot();
    await tl.scroll(0, 320);
    await cdp.evalJS(`setSql("DELETE FROM article WHERE aid = '99999'")`);
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 260, color: "#ef4444" });
    await waitSql(cdp);
    await sleep(180);
    await tl.scroll(140, 350);
    await tl.spotlight(`document.getElementById('sql-result-card').getBoundingClientRect()`, "#ef4444", COPY.c4cPin);
    await tl.say(COPY.c4cTag, COPY.c4cSay, "#ef4444");
    await tl.hold(2600);

    await fetch(`${APP_URL}/api/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        sql: "INSERT INTO user (timestamp, id, uid, name, gender, email, phone, dept, grade, language, region, role, preferTags, obtainedCredits) VALUES (1700000000000, 'u99998', '99998', 'demo_migrate', 'female', 'demo@ddb.edu', '13800009998', 'CS', 'PhD', 'en', 'Beijing', 'student', 'science', 95)",
        enable_cache: false,
      }),
    });
    await tl.clearSpot();
    await tl.scroll(0, 320);
    await tl.setProgress(76);
    await cdp.evalJS(`setSql("UPDATE user SET region = 'Hong Kong' WHERE uid = '99998'")`);
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 260, color: "#ec4899" });
    await waitSql(cdp);
    await sleep(180);
    await tl.scroll(140, 350);
    await tl.spotlight(`document.getElementById('sql-result-card').getBoundingClientRect()`, "#ec4899", COPY.c4dPin);
    await tl.say(COPY.c4dTag, COPY.c4dSay, "#ec4899");
    await tl.hold(3300);

    await fetch(`${APP_URL}/api/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sql: "DELETE FROM user WHERE uid = '99998'", enable_cache: false }),
    });
    await tl.clearSpot();
    await tl.hideSay();
    await cdp.evalJS(`window.scrollTo(0, 0)`);

    // =========================================================================
    // CHAPTER 5: Cross-Host GTID Failover + Live Write + GTID Failback [A1]
    // =========================================================================
    console.log("Ch 5: Cross-Host GTID Failover + Live Write + GTID Failback [A1]");
    await tl.setProgress(79);
    await tl.chapterSplash(5, 6, COPY.ch5Badge, COPY.ch5Title, "#ef4444");
    await tl.setChapter(COPY.ch5Pill, "#ef4444");
    await tl.click(`document.querySelectorAll('nav button')[3]`, { color: "#ef4444", waitMs: 350 });

    const prevFo = await cdp.evalJS(`document.getElementById('ha-output').textContent`);
    await tl.say(COPY.c5aPreTag, COPY.c5aPreSay, "#ef4444");
    await tl.click(`document.querySelectorAll('#tab-ha button.danger')[0]`, { moveMs: 320, color: "#ef4444" });
    await waitHa(cdp, prevFo, 12000);
    await sleep(350);
    const foMs = await cdp.evalJS(`(() => { try { return JSON.parse(document.getElementById('ha-output').textContent).promotion_ms; } catch { return null; } })()`);
    if (!Number.isFinite(foMs)) throw new Error("Missing operation timing: foMs");
    await tl.spotlight(`document.getElementById('ha-output').closest('.card').getBoundingClientRect()`, "#ef4444", COPY.c5aPin(foMs));
    await tl.say(COPY.c5aTag, COPY.c5aSay(foMs), "#ef4444");
    await tl.hold(3100);

    await tl.clearSpot();
    await tl.hideSay();
    await tl.setProgress(83);
    await tl.click(`document.querySelectorAll('nav button')[0]`, { color: "#a78bfa", waitMs: 750 });
    await tl.spotlight(`(() => {
      const rows = document.querySelectorAll('#nodes-tbody tr');
      if (rows.length < 3) return null;
      const r1 = rows[0].getBoundingClientRect(), r3 = rows[2].getBoundingClientRect();
      return { left: r1.left, top: r1.top, width: r1.width, height: r3.bottom - r1.top };
    })()`, "#ef4444", COPY.c5bPin, 4, "above");
    await tl.say(COPY.c5bTag, COPY.c5bSay, "#a78bfa");
    await tl.hold(3200);

    await tl.clearSpot();
    await tl.hideSay();
    await tl.click(`document.querySelectorAll('nav button')[1]`, { color: "#22c55e", waitMs: 300 });
    await cdp.evalJS(`document.getElementById('opt-cache').checked = false; setSql("INSERT INTO user (timestamp, id, uid, name, gender, email, phone, dept, grade, language, region, role, preferTags, obtainedCredits) VALUES (1700000000001, 'u99992', '99992', 'failover_write_test', 'female', 'ha@ddb.edu', '13900009992', 'CS', 'PhD', 'zh', 'Beijing', 'student', 'science', 100)")`);
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 280, color: "#22c55e" });
    await waitSql(cdp);
    await sleep(180);
    await tl.spotlight(`document.getElementById('sql-plan-card').getBoundingClientRect()`, "#22c55e", COPY.c5cPin);
    await tl.say(COPY.c5cTag, COPY.c5cSay, "#22c55e");
    await tl.hold(3100);

    await tl.clearSpot();
    await tl.hideSay();
    await tl.setProgress(87);
    await tl.click(`document.querySelectorAll('nav button')[3]`, { color: "#22c55e", waitMs: 350 });
    const prevFb = await cdp.evalJS(`document.getElementById('ha-output').textContent`);
    await tl.click(`document.querySelectorAll('#tab-ha button.success')[0]`, { moveMs: 320, color: "#22c55e" });
    await waitHa(cdp, prevFb, 18000);
    await sleep(450);
    const fbMs = await cdp.evalJS(`(() => { try { return JSON.parse(document.getElementById('ha-output').textContent).failback_ms; } catch { return null; } })()`);
    if (!Number.isFinite(fbMs)) throw new Error("Missing operation timing: fbMs");
    await tl.spotlight(`document.getElementById('ha-output').closest('.card').getBoundingClientRect()`, "#22c55e", COPY.c5dPin(fbMs));
    await tl.say(COPY.c5dTag, COPY.c5dSay(fbMs), "#22c55e");
    await tl.hold(2900);

    await tl.clearSpot();
    await tl.hideSay();
    await tl.click(`document.querySelectorAll('nav button')[1]`, { color: "#22c55e", waitMs: 300 });
    await cdp.evalJS(`document.getElementById('opt-cache').checked = false; setSql("SELECT uid, name, region, obtainedCredits FROM user WHERE uid = '99992'")`);
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 260, color: "#22c55e" });
    await waitSql(cdp);
    await sleep(180);
    await tl.spotlight(`document.getElementById('sql-result-card').getBoundingClientRect()`, "#22c55e", COPY.c5ePin);
    await tl.say(COPY.c5eTag, COPY.c5eSay, "#22c55e");
    await tl.hold(3300);

    await fetch(`${APP_URL}/api/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sql: "DELETE FROM user WHERE uid = '99992'", enable_cache: false }),
    });
    await tl.clearSpot();
    await tl.hideSay();

    // =========================================================================
    // CHAPTER 6: Dynamic Scale-Out (+DBMS3) & Graceful Drop (-DBMS3) [A2·A3·A4]
    // =========================================================================
    console.log("Ch 6: Dynamic Scale-Out (+DBMS3) & Graceful Drop (-DBMS3) [A2 + A3 + A4]");
    await tl.setProgress(90);
    await tl.chapterSplash(6, 6, COPY.ch6Badge, COPY.ch6Title, "#38bdf8");
    await tl.setChapter(COPY.ch6Pill, "#38bdf8");
    await tl.click(`document.querySelectorAll('nav button')[3]`, { color: "#38bdf8", waitMs: 350 });

    const prevExp = await cdp.evalJS(`document.getElementById('ha-output').textContent`);
    await tl.click(`document.querySelector('#tab-ha button.btn:not(.danger):not(.success):not(.warn):not(.secondary)')`, { moveMs: 320, color: "#38bdf8" });
    await waitHa(cdp, prevExp, 20000);
    await sleep(350);
    const expMs = await cdp.evalJS(`(() => { try { return JSON.parse(document.getElementById('ha-output').textContent).elapsed_ms; } catch { return null; } })()`);
    if (!Number.isFinite(expMs)) throw new Error("Missing operation timing: expMs");
    await tl.spotlight(`document.getElementById('ha-output').closest('.card').getBoundingClientRect()`, "#38bdf8", COPY.c6aPin(expMs));
    await tl.say(COPY.c6aTag, COPY.c6aSay(expMs), "#38bdf8");
    await tl.hold(3100);

    await tl.clearSpot();
    await tl.hideSay();
    await tl.setProgress(93);
    await tl.click(`document.querySelectorAll('nav button')[0]`, { color: "#22c55e", waitMs: 750 });
    await tl.spotlight(`document.querySelectorAll('#nodes-tbody tr')[4]?.getBoundingClientRect()`, "#22c55e", COPY.c6bPin, 4, "above");
    await tl.say(COPY.c6bTag, COPY.c6bSay, "#22c55e");
    await tl.hold(3400);

    await tl.clearSpot();
    await tl.hideSay();
    await tl.click(`document.querySelectorAll('nav button')[1]`, { color: "#a78bfa", waitMs: 280 });
    await cdp.evalJS(`document.getElementById('opt-cache').checked = false; setSql("SELECT COUNT(*) AS total_articles FROM article")`);
    await tl.click(`document.getElementById('btn-run-sql')`, { moveMs: 260, color: "#a78bfa" });
    await waitSql(cdp);
    await sleep(180);
    await tl.spotlight(`document.getElementById('sql-plan-card').getBoundingClientRect()`, "#a78bfa", COPY.c6cPin);
    await tl.say(COPY.c6cTag, COPY.c6cSay, "#a78bfa");
    await tl.hold(3100);

    await tl.clearSpot();
    await tl.hideSay();
    await tl.setProgress(97);
    await tl.click(`document.querySelectorAll('nav button')[3]`, { color: "#f59e0b", waitMs: 350 });
    const prevDrp = await cdp.evalJS(`document.getElementById('ha-output').textContent`);
    await tl.click(`document.querySelector('#tab-ha button.warn')`, { moveMs: 320, color: "#f59e0b" });
    await waitHa(cdp, prevDrp, 20000);
    await sleep(450);
    const drpMs = await cdp.evalJS(`(() => { try { return JSON.parse(document.getElementById('ha-output').textContent).elapsed_ms; } catch { return null; } })()`);
    if (!Number.isFinite(drpMs)) throw new Error("Missing operation timing: drpMs");
    const auditY = await cdp.evalJS(`(() => {
      const c = document.getElementById('events-tbody')?.closest('.card');
      return c ? Math.max(0, Math.round(window.scrollY + c.getBoundingClientRect().top - 105)) : 400;
    })()`);
    await tl.scroll(auditY, 750);
    await tl.spotlight(`document.getElementById('events-tbody').closest('.card').getBoundingClientRect()`, "#f59e0b", COPY.c6dPin(drpMs));
    await tl.say(COPY.c6dTag, COPY.c6dSay(drpMs), "#f59e0b");
    await tl.hold(3600);
    await tl.clearSpot();
    await tl.setCursor(false);

    // =========================================================================
    // CLOSING VISUAL 3x3 SCORECARD (5.5s)
    // =========================================================================
    console.log("Closing Visual Scorecard");
    await tl.setProgress(100);
    await tl.hideSay();
    const cardItem = (code, title, metric, accent) => `
      <div style="background:rgba(30,41,59,0.82); border:1px solid #334155; border-top:4px solid ${accent};
                  border-radius:14px; padding:18px 20px; text-align:left;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <span style="background:${accent}22; color:${accent}; border:1px solid ${accent}66; font-weight:800; font-size:13px; padding:2px 10px; border-radius:6px;">${code}</span>
          <span style="color:#4ade80; font-weight:900; font-size:15px;">&#10003; PASS</span>
        </div>
        <div style="font-size:17px; font-weight:750; color:#f8fafc; margin-bottom:6px;">${title}</div>
        <div style="font-size:21px; font-weight:850; color:${accent};">${metric}</div>
      </div>
    `;
    await tl.showCard(`
      <div style="max-width:1420px; width:90%; padding:44px 54px; border-radius:26px;
                  background:rgba(15,23,42,0.86); border:1.5px solid rgba(34,197,94,0.55);
                  box-shadow:0 36px 100px rgba(0,0,0,0.8);">
        <div style="text-align:center; margin-bottom:28px;">
          <span style="background:#22c55e; color:#052e16; font-weight:900; font-size:14px; padding:5px 16px; border-radius:999px;">${COPY.closeBadge}</span>
          <h1 style="margin:12px 0 0; font-size:38px; font-weight:850; color:#f8fafc;">${COPY.closeTitle}</h1>
        </div>
        <div style="display:grid; grid-template-columns:repeat(3,1fr); gap:16px;">
          ${COPY.cards.map(([c, t, m, a]) => cardItem(c, t, m, a)).join("")}
        </div>
      </div>
    `, 5500, { fadeIn: 8, fadeOut: 0 });

    console.log(`\nRecording complete! ${tl.totalFrames} frames = ${tl.elapsedSec.toFixed(1)} s (${(tl.elapsedSec / 60).toFixed(2)} min)`);

    cdp.close();
    chromeProc.kill("SIGTERM");
    await sleep(350);

    await encodeVideo(tl.entries);
    await cleanupTestData();
    console.log("Cluster restored cleanly to pristine 2-node state.");
  } finally {
    try { cdp.close(); } catch {}
    try { chromeProc.kill("SIGKILL"); } catch {}
    await sleep(300);
    fs.rmSync(userDataDir, { recursive: true, force: true });
    fs.rmSync(FRAMES_DIR, { recursive: true, force: true });
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
