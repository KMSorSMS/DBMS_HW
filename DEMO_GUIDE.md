# Demonstration and release guide

Ziwei Yuan (Liam) 2026310771 and Pablo Biedma 2026380020

## December 29 playback

Allow about five minutes. Liam covers slides 1–6, Pablo takes slides 7–11, then both narrate the [English recording](demo_walkthrough_en.mp4) on slide 12. Time the handoff from the start of the movie, not from the start of the slides. The [guide](DEFENSE_PRESENTER_GUIDE_EN.md) contains every line and rehearsal questions.

| Video time | Speaker | What to point out |
|---|---|---|
| 00:00–00:20 | Liam | Two primary nodes, opposite-host standbys, fragment owners and HDFS |
| 00:20–00:54 | Liam | Plan switches, local science join, Redis hit, mixed categories and regional aggregation |
| 00:54–01:13 | Liam | Rebuild, daily top five, article media and change of ranking period |
| 01:13–01:22 | Pablo | Weekly and monthly results, video search |
| 01:22–01:40 | Pablo | Science insert, update, delete and a user region change |
| 01:40–02:04 | Pablo | Simulated promotion, probe write, GTID failback and read verification |
| 02:04–02:27 | Pablo | Add DBMS3, check article count, drain, close and take questions |

Open the PPTX in desktop PowerPoint. Click the movie in Slide Show. There is no soundtrack. Keep the MP4 on the presentation laptop and test the projector before class. The Chinese slides use the same current English recording. The original Chinese MP4 predates this deployment.

The lab [summary](report/verified_revision_results.json) records paired Q4 latency and a real container stop. The video illustrates a different optimizer toggle and a simulated promotion. The closing figures summarize separate lab runs. The presentation copy removes two fixed multipliers from the labels around 00:49 and 01:16. It retains the measured 93.369 ms and 2.1 ms, the original 3,522 frames and the 146.75 s timeline. The original capture is in commit `77909cd`.

## Updating the presentation

The editable PowerPoint files are the sources. Update the notes, both guide formats and both speaker scripts when changing the narrative. Review the demonstrated actions against the recorded timings before replacing the MP4. To copy a new English recording into the current decks without changing their layout, put it at `demo_walkthrough_en.mp4`, then run the following from the repository root with a fresh output directory.

```bash
python3 scripts/check_defense.py --refresh-dir /tmp/ddbs-review
```

Open both review copies in PowerPoint. Check playback, poster, slide notes and transitions before replacing the tracked decks. The script keeps the existing poster and timings. After updating the tracked copies, run `python3 scripts/check_defense.py` to compare the embedded files, both IDs, the main numerical results and the spoken notes with the guides. The native PowerPoint playback check is separate.

For a new capture use a **disposable deployment**. The recorder submits writes, simulates promotion and moves fragments. It requires Node.js, Chrome or Chromium, and FFmpeg. Run with the console reachable from the recording machine and FFmpeg on its PATH. Review the dated captions against a new manifest audit and lab run. The recorder does not run the paired benchmark or measure real outage recovery.

```bash
APP_URL=http://localhost:28080 OUT_VIDEO=demo_review_en.mp4 node scripts/record_demo.mjs --lang en
```

## 现场演示操作

[中文讲稿和答辩准备](DEFENSE_PRESENTER_GUIDE_ZH.md)包含分工、逐页英文讲稿、视频解说和二十个常见问题。请用第 12 页嵌入的英文视频，画面切换到周榜和月榜后在 01:13 交接。根目录旧版中文视频只作历史参考。

### 数据分布与检查

| 数据表 | DBMS1 | DBMS2 | 检查方式 |
|---|---|---|---|
| User | 北京 5,957 人 | 香港 4,043 人 | 按地区分组统计 |
| Read | 565,705 行 | 434,295 行 | 和 User 连接应返回 1,000,000 行 |
| Article | 4,500 篇科学文章 | 10,000 篇全部文章 | 逻辑总数为 10,000 |
| Be-Read | 4,500 行 | 10,000 行 | 核对每篇文章的统计记录 |
| Popular-Rank | 日榜 117 期 | 周榜 17 期、月榜 5 期 | 各取一期显示前五名 |

使用 SSH 转发后访问控制台。具体环境、初始化和数据生成步骤见[系统手册](report/report_and_manual.pdf)。先在独立的演示环境确认主库、热备、HDFS 和分片目录状态。仅在测试环境操作故障切换或增删数据。

```bash
ssh -N -L 28080:172.31.32.2:28080 qjh000
# 另开终端
curl -s http://localhost:28080/api/health
python3 cli/ddb_cli.py --url http://localhost:28080
```

1. **监控**。查看主库与备库、GTID 延迟、11 个分片的归属和两个 HDFS 数据节点。SHA-256 核验通过 30,496 个文件，逻辑总量 15.57 GiB，物理占用 31.53 GiB。
2. **查询**。分别执行带地区筛选和不带筛选的查询。科学类可在两端本地连接。关闭 Redis 后用 `compare_q4.py` 交替执行十组对照。结果都按阅读 ID 排序，取前 20 行。混合方案中位数 7,404.08 毫秒，本地连接 7.18 毫秒。
3. **榜单与媒体**。全量重建 Be-Read 用时 2.34 秒。新增阅读在同一事务里更新受影响的统计记录。若要展示更新后的榜单，需要另行重建 Popular-Rank。查看日、周、月榜和图文视频，确认响应头 `X-Storage-Source: hdfs`。
4. **跨站点写入**。检查科学文章写入涉及两个主库。变更用户地区会将其阅读记录一起迁移。XA 使用持久化决定协调提交。
5. **故障切换**。视频中模拟升主用时 28.1 毫秒，不含故障检测。另一次实验停止 DBMS1 容器，首次失败至验证读取成功为 2.21 秒，其中升主 24.83 毫秒。随后回切用时 1.19 秒。异步复制仍可能丢失最新提交。
6. **扩缩容**。启用 DBMS3 迁移四个分片共 11,022 行，实验耗时 900.8 毫秒。协调器重启后核对文章总数。回迁耗时 1,007.9 毫秒。迁移期间新请求会等待。结束后核对 DBMS3 已排空、两主库恢复、备库复制正常、测试记录已清理。

完整命令和故障实验条件见[部署核对清单](DEMO_CHECKS.md)。提交版本地 36 项测试通过。12 月 22 日的双机数据保留当时的 27 项测试记录。
