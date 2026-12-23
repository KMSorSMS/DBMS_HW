#!/usr/bin/env python3
"""Render crisp 2x Retina HTML/SVG visual module diagrams for DDB_Defense_EN/ZH.pptx."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_BASE = ROOT / "slides_assets" / "v3"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CSS_COMMON = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: -apple-system, "SF Pro Display", "Helvetica Neue", "PingFang SC", "Hiragino Sans GB", "Segoe UI", sans-serif;
  -webkit-font-smoothing: antialiased;
  overflow: hidden;
}
.mono { font-family: "SF Mono", "Menlo", "JetBrains Mono", monospace; }
"""


def render_html(html_body: str, width: int, height: int, bg: str, out_png: Path, tmp_dir: Path):
    out_png.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    html_file = tmp_dir / f"{out_png.stem}.html"
    doc = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
{CSS_COMMON}
html, body {{ width: {width}px; height: {height}px; background: {bg}; }}
.canvas {{ position: relative; width: {width}px; height: {height}px; background: {bg}; overflow: hidden; }}
</style></head><body><div class="canvas">{html_body}</div></body></html>"""
    html_file.write_text(doc, encoding="utf-8")
    for attempt in range(3):
        res = subprocess.run(
            [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--force-device-scale-factor=2",
                f"--window-size={width},{height}",
                f"--screenshot={out_png}",
                f"file://{html_file}",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if res.returncode == 0 and out_png.exists():
            return
    raise RuntimeError(f"Chrome failed to render {out_png}")


def t(lang, en, zh):
    return en if lang == "EN" else zh


def build_s02(lang):
    """Slide 2: 3-Path Read Request Routing Diagram (1164 x 380, light #F7F9FC)."""
    return f"""
    <svg width="1164" height="380" viewBox="0 0 1164 380" style="position:absolute;inset:0;pointer-events:none;">
      <defs>
        <marker id="arrB" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto">
          <path d="M0,0 L9,3.5 L0,7 Z" fill="#1D4ED8"/>
        </marker>
        <marker id="arrT" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto">
          <path d="M0,0 L9,3.5 L0,7 Z" fill="#006D68"/>
        </marker>
        <marker id="arrA" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto">
          <path d="M0,0 L9,3.5 L0,7 Z" fill="#B45309"/>
        </marker>
        <marker id="arrN" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto">
          <path d="M0,0 L9,3.5 L0,7 Z" fill="#0B1C34"/>
        </marker>
      </defs>
      <!-- Reader -> Coordinator -->
      <path d="M262,190 L330,190" stroke="#0B1C34" stroke-width="3" fill="none" marker-end="url(#arrN)"/>
      <!-- Coordinator -> 3 paths -->
      <path d="M598,145 C648,145 648,68 702,68" stroke="#1D4ED8" stroke-width="3" fill="none" marker-end="url(#arrB)"/>
      <path d="M598,190 L702,190" stroke="#006D68" stroke-width="3" fill="none" marker-end="url(#arrT)"/>
      <path d="M598,235 C648,235 648,312 702,312" stroke="#B45309" stroke-width="3" fill="none" marker-end="url(#arrA)"/>
      <!-- Edge pills -->
      <rect x="615" y="74" width="72" height="22" rx="11" fill="#DBEAFE"/>
      <text x="651" y="89" text-anchor="middle" font-size="11" font-weight="700" fill="#1E40AF">{t(lang,'PATH 1','通路 1')}</text>
      <rect x="615" y="164" width="72" height="22" rx="11" fill="#CCFBF1"/>
      <text x="651" y="179" text-anchor="middle" font-size="11" font-weight="700" fill="#0F766E">{t(lang,'PATH 2','通路 2')}</text>
      <rect x="615" y="286" width="72" height="22" rx="11" fill="#FEF3C7"/>
      <text x="651" y="301" text-anchor="middle" font-size="11" font-weight="700" fill="#92400E">{t(lang,'PATH 3','通路 3')}</text>
    </svg>

    <!-- Left: Reader Event Card -->
    <div style="position:absolute;left:8px;top:76px;width:252px;height:228px;background:#FFFFFF;border:2px solid #CBD5E1;border-radius:16px;padding:18px;box-shadow:0 8px 24px rgba(11,28,52,0.06);">
      <div style="display:inline-block;background:#EFF6FF;color:#1D4ED8;font-size:11px;font-weight:700;padding:4px 10px;border-radius:99px;letter-spacing:0.5px;">{t(lang,'READER INTERACTION','读者访问事件')}</div>
      <div style="font-size:19px;font-weight:800;color:#0B1C34;margin-top:10px;line-height:1.25;">{t(lang,'Beijing Reader','北京地区用户')}</div>
      <div style="font-size:13px;color:#475569;margin-top:6px;line-height:1.45;">{t(lang,'Opens a Technology article containing text, images, and video.','打开一篇附带正文、多图与视频的科技类文章。')}</div>
      <div style="margin-top:14px;display:flex;flex-wrap:wrap;gap:6px;">
        <span class="mono" style="background:#F1F5F9;color:#0F172A;font-size:11px;font-weight:600;padding:4px 8px;border-radius:6px;">region='Beijing'</span>
        <span class="mono" style="background:#F1F5F9;color:#0F172A;font-size:11px;font-weight:600;padding:4px 8px;border-radius:6px;">cat='technology'</span>
        <span class="mono" style="background:#FEF3C7;color:#92400E;font-size:11px;font-weight:600;padding:4px 8px;border-radius:6px;">.txt · .jpg · .flv</span>
      </div>
    </div>

    <!-- Center: Coordinator Hub -->
    <div style="position:absolute;left:336px;top:92px;width:262px;height:196px;background:linear-gradient(155deg,#0B1C34 0%,#122B4D 100%);border:2px solid #1E3A5F;border-radius:18px;padding:20px;box-shadow:0 12px 28px rgba(11,28,52,0.18);color:#F8FAFC;">
      <div style="display:flex;align-items:center;justify-content:space-between;">
        <span style="background:rgba(91,230,208,0.18);color:#5BE6D0;font-size:11px;font-weight:700;padding:4px 10px;border-radius:99px;">{t(lang,'SINGLE ENTRY POINT','统一分布式入口')}</span>
        <span class="mono" style="color:#94A3B8;font-size:11px;">:28080</span>
      </div>
      <div style="font-size:20px;font-weight:800;margin-top:12px;">{t(lang,'SQL Coordinator','分布式协调器')}</div>
      <div style="font-size:12.5px;color:#CBD5E1;margin-top:8px;line-height:1.5;">
        • {t(lang,'sqlglot AST router & optimizer','sqlglot 语法树解析与查询优化')}<br/>
        • {t(lang,'Durable SQLite 11-fragment catalog','SQLite 持久化 11 分片目录')}<br/>
        • {t(lang,'Redis 7 O(1) versioned cache','Redis 7 O(1) 表版本缓存')}
      </div>
    </div>

    <!-- Right Card 1: DBMS1 -->
    <div style="position:absolute;left:708px;top:16px;width:448px;height:106px;background:#FFFFFF;border:2px solid #93C5FD;border-left:7px solid #1D4ED8;border-radius:14px;padding:14px 18px;box-shadow:0 6px 18px rgba(29,78,216,0.08);">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <div style="font-size:17px;font-weight:800;color:#1E3A8A;">{t(lang,'DBMS1 · DC1 (qjh000 · Beijing)','DBMS1 · DC1（qjh000 · 北京）')}</div>
        <span style="background:#DBEAFE;color:#1D4ED8;font-size:11px;font-weight:700;padding:3px 9px;border-radius:99px;">{t(lang,'LOCAL CO-LOCATED','本地同地连接')}</span>
      </div>
      <div style="font-size:13px;color:#334155;margin-top:6px;line-height:1.4;">
        <strong>User (Beijing) + Read (Beijing)</strong> — {t(lang,'Derived sharding keeps every read with its user for zero-hop local joins.','派生分片将阅读记录紧跟用户存放，本地零跳连接。')}
      </div>
    </div>

    <!-- Right Card 2: DBMS2 -->
    <div style="position:absolute;left:708px;top:137px;width:448px;height:106px;background:#FFFFFF;border:2px solid #5EEAD4;border-left:7px solid #006D68;border-radius:14px;padding:14px 18px;box-shadow:0 6px 18px rgba(0,109,104,0.08);">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <div style="font-size:17px;font-weight:800;color:#0F514E;">{t(lang,'DBMS2 · DC2 (qjh002 · Hong Kong)','DBMS2 · DC2（qjh002 · 香港）')}</div>
        <span style="background:#CCFBF1;color:#006D68;font-size:11px;font-weight:700;padding:3px 9px;border-radius:99px;">{t(lang,'SINGLE COPY','单副本分片')}</span>
      </div>
      <div style="font-size:13px;color:#334155;margin-top:6px;line-height:1.4;">
        <strong>Article (technology)</strong> — {t(lang,'Stores only structured metadata & HDFS paths (never raw media BLOBs).','仅存结构化元数据与 HDFS 路径索引，绝不塞入二进制大对象。')}
      </div>
    </div>

    <!-- Right Card 3: HDFS -->
    <div style="position:absolute;left:708px;top:258px;width:448px;height:106px;background:#FFFFFF;border:2px solid #FCD34D;border-left:7px solid #B45309;border-radius:14px;padding:14px 18px;box-shadow:0 6px 18px rgba(180,83,9,0.08);">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
        <div style="font-size:15.5px;font-weight:800;color:#92400E;white-space:nowrap;">{t(lang,'Hadoop HDFS · DN1 + DN2 (RF=2)','Hadoop HDFS · 双机双副本（RF=2）')}</div>
        <span style="background:#FEF3C7;color:#92400E;font-size:10.5px;font-weight:700;padding:3px 9px;border-radius:99px;white-space:nowrap;">{t(lang,'DATAPATH SEPARATION','数据面彻底分离')}</span>
      </div>
      <div style="font-size:13px;color:#334155;margin-top:6px;line-height:1.4;">
        <strong>15.57 GiB Media Corpus (30,496 files)</strong> — {t(lang,'WebHDFS backend + FastAPI media proxy (.txt/.jpg) & faststart MP4 (HTTP 206).','正文、图片与视频经 WebHDFS 与 FastAPI 媒体代理（HTTP 206）流式分发，零侵入 MySQL。')}
      </div>
    </div>
    """


def build_s03(lang):
    """Slide 3: Two-Host Containerized Architecture (1164 x 468, dark #061427)."""
    return f"""
    <!-- Top Client Bar -->
    <div style="position:absolute;left:8px;top:4px;width:1148px;height:48px;background:#0D203B;border:1.5px solid #264873;border-radius:12px;display:flex;align-items:center;justify-content:space-between;padding:0 22px;">
      <div style="display:flex;align-items:center;gap:14px;">
        <span style="background:rgba(56,189,248,0.18);color:#38BDF8;font-size:11.5px;font-weight:700;padding:4px 10px;border-radius:99px;">{t(lang,'CLIENT & ACCESS LAYER','客户端与接入层')}</span>
        <span style="color:#F8FAFC;font-size:14px;font-weight:700;">{t(lang,'Live Web Console (:28080)  ·  Interactive SQL CLI  ·  Verification & Benchmark Suite','实时 Web 监控控制台（:28080） · 交互式 SQL CLI · 自动化验证与压测套件')}</span>
      </div>
      <span class="mono" style="color:#5BE6D0;font-size:12px;font-weight:600;">HTTP / REST / SQL</span>
    </div>

    <!-- DC1 Box -->
    <div style="position:absolute;left:8px;top:74px;width:518px;height:368px;background:rgba(13,32,59,0.55);border:2px dashed #38BDF8;border-radius:16px;padding:14px 16px;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <span style="color:#38BDF8;font-size:14px;font-weight:800;letter-spacing:0.4px;">{t(lang,'DC1 · HOST 1: qjh000','DC1 · 主机 1：qjh000')}</span>
        <span class="mono" style="color:#94A3B8;font-size:11.5px;">172.31.32.2 · Docker</span>
      </div>
      <!-- Coordinator + Redis row -->
      <div style="display:flex;gap:10px;margin-bottom:10px;">
        <div style="flex:1.45;background:#132B4C;border:1.5px solid #5BE6D0;border-radius:11px;padding:10px 12px;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span style="color:#5BE6D0;font-size:13.5px;font-weight:800;">{t(lang,'Coordinator','分布式协调器')}</span>
            <span class="mono" style="color:#94A3B8;font-size:10.5px;">:28080</span>
          </div>
          <div style="color:#CBD5E1;font-size:11.3px;margin-top:4px;line-height:1.4;">
            sqlglot AST · OperationGate<br/>
            SQLite Catalog (11 frags) + XA Journal
          </div>
        </div>
        <div style="flex:0.95;background:#112A36;border:1.5px solid #34D399;border-radius:11px;padding:10px 12px;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span style="color:#34D399;font-size:13.5px;font-weight:800;">Redis 7</span>
            <span class="mono" style="color:#94A3B8;font-size:10.5px;">:26379</span>
          </div>
          <div style="color:#CBD5E1;font-size:11.3px;margin-top:4px;line-height:1.4;">
            O(1) Table-Ver<br/>
            721.9 QPS Peak
          </div>
        </div>
      </div>
      <!-- DBMS1 + DBMS2-Standby row -->
      <div style="display:flex;gap:10px;margin-bottom:10px;">
        <div style="flex:1;background:#10294F;border:1.5px solid #60A5FA;border-radius:11px;padding:10px 12px;">
          <div style="display:flex;justify-content:space-between;">
            <span style="color:#60A5FA;font-size:13.5px;font-weight:800;">DBMS1 Primary</span>
            <span class="mono" style="color:#94A3B8;font-size:10.5px;">:23301</span>
          </div>
          <div style="color:#E2E8F0;font-size:11.3px;margin-top:5px;line-height:1.42;">
            User/Read (Beijing)<br/>
            Article & Be-Read (Sci ×2)<br/>
            Popular-Rank (Daily) · <strong>580.8K</strong>
          </div>
        </div>
        <div style="flex:1;background:#242419;border:1.5px solid #FBBF24;border-radius:11px;padding:10px 12px;">
          <div style="display:flex;justify-content:space-between;">
            <span style="color:#FBBF24;font-size:13.5px;font-weight:800;">DBMS2 Standby</span>
            <span class="mono" style="color:#94A3B8;font-size:10.5px;">:23304</span>
          </div>
          <div style="color:#E2E8F0;font-size:11.3px;margin-top:5px;line-height:1.42;">
            {t(lang,'Hot Standby of DBMS2','DBMS2 跨主机热备')}<br/>
            GTID IO:Yes · SQL:Yes<br/>
            <span style="color:#34D399;font-weight:700;">Lag: 0s</span> · <strong>458.4K</strong>
          </div>
        </div>
      </div>
      <!-- HDFS NN + DN1 -->
      <div style="background:#0F2933;border:1.5px solid #2DD4BF;border-radius:11px;padding:12px 13px;margin-top:14px;">
        <div style="display:flex;justify-content:space-between;">
          <span style="color:#2DD4BF;font-size:13.5px;font-weight:800;">HDFS 3.3.6 · NameNode + DataNode 1</span>
          <span class="mono" style="color:#94A3B8;font-size:10.5px;">:29870 / :29864</span>
        </div>
        <div style="color:#CBD5E1;font-size:11.5px;margin-top:4px;">
          {t(lang,'30,496 Verified Blocks (100%) · 15.57 GiB Logical · Strict WebHDFS (No Local Fallback)','30,496 全量校验数据块（100%） · 逻辑 15.57 GiB · 严格直读 WebHDFS')}
        </div>
      </div>
    </div>

    <!-- DC2 Box -->
    <div style="position:absolute;left:638px;top:74px;width:518px;height:368px;background:rgba(13,32,59,0.55);border:2px dashed #5BE6D0;border-radius:16px;padding:14px 16px;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <span style="color:#5BE6D0;font-size:14px;font-weight:800;letter-spacing:0.4px;">{t(lang,'DC2 · HOST 2: qjh002','DC2 · 主机 2：qjh002')}</span>
        <span class="mono" style="color:#94A3B8;font-size:11.5px;">172.31.35.36 · Docker</span>
      </div>
      <!-- DBMS2 + DBMS1-Standby row -->
      <div style="display:flex;gap:10px;margin-bottom:10px;">
        <div style="flex:1;background:#0F2C38;border:1.5px solid #5BE6D0;border-radius:11px;padding:10px 12px;">
          <div style="display:flex;justify-content:space-between;">
            <span style="color:#5BE6D0;font-size:13.5px;font-weight:800;">DBMS2 Primary</span>
            <span class="mono" style="color:#94A3B8;font-size:10.5px;">:23302</span>
          </div>
          <div style="color:#E2E8F0;font-size:11.3px;margin-top:5px;line-height:1.42;">
            User/Read (Hong Kong)<br/>
            Article & Be-Read (Sci + Tech)<br/>
            Pop-Rank (Wk/Mo) · <strong>458.4K</strong>
          </div>
        </div>
        <div style="flex:1;background:#242419;border:1.5px solid #FBBF24;border-radius:11px;padding:10px 12px;">
          <div style="display:flex;justify-content:space-between;">
            <span style="color:#FBBF24;font-size:13.5px;font-weight:800;">DBMS1 Standby</span>
            <span class="mono" style="color:#94A3B8;font-size:10.5px;">:23303</span>
          </div>
          <div style="color:#E2E8F0;font-size:11.3px;margin-top:5px;line-height:1.42;">
            {t(lang,'Hot Standby of DBMS1','DBMS1 跨主机热备')}<br/>
            GTID IO:Yes · SQL:Yes<br/>
            <span style="color:#34D399;font-weight:700;">Lag: 0s</span> · <strong>580.8K</strong>
          </div>
        </div>
      </div>
      <!-- DBMS3 Elastic Node -->
      <div style="background:#211938;border:1.5px solid #A78BFA;border-radius:11px;padding:10px 12px;margin-bottom:10px;height:96px;">
        <div style="display:flex;justify-content:space-between;">
          <span style="color:#C4B5FD;font-size:13.5px;font-weight:800;">{t(lang,'DBMS3 · Elastic Expansion Node','DBMS3 · 动态弹性扩展节点')}</span>
          <span class="mono" style="color:#94A3B8;font-size:10.5px;">:23305</span>
        </div>
        <div style="color:#E2E8F0;font-size:11.3px;margin-top:6px;line-height:1.5;">
          • <strong>+DBMS3 {t(lang,'Scale-Out','在线扩容')}</strong>: {t(lang,'XA moves 4 Tech & Wk/Mo frags (11,022 rows) in 900.8 ms','XA 原子迁入 4 个科技/榜单分片（11,022 行，900.8 ms）')}<br/>
          • <strong>-DBMS3 {t(lang,'Graceful Drain','优雅下线')}</strong>: {t(lang,'Zero-loss XA drain back to DBMS2 in 1,007.9 ms','零丢失 XA 排空回迁至 DBMS2（1,007.9 ms）')}
        </div>
      </div>
      <!-- HDFS DN2 -->
      <div style="background:#0F2933;border:1.5px solid #2DD4BF;border-radius:11px;padding:12px 13px;">
        <div style="display:flex;justify-content:space-between;">
          <span style="color:#2DD4BF;font-size:13.5px;font-weight:800;">HDFS 3.3.6 · DataNode 2 (RF = 2 Replica)</span>
          <span class="mono" style="color:#94A3B8;font-size:10.5px;">:29865</span>
        </div>
        <div style="color:#CBD5E1;font-size:11.5px;margin-top:4px;">
          {t(lang,'30,496 Replicated Blocks · 31.53 GiB Physical Total · 0 Missing / 0 Under-Replicated','30,496 跨机副本块 · 双机物理占用 31.53 GiB · 0 缺失 / 0 欠副本')}
        </div>
      </div>
    </div>

    <!-- Center Cross-Host Connector SVG -->
    <svg width="1164" height="468" viewBox="0 0 1164 468" style="position:absolute;inset:0;pointer-events:none;">
      <defs>
        <marker id="aCyan" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6 Z" fill="#38BDF8"/></marker>
        <marker id="aCyanL" markerWidth="8" markerHeight="8" refX="1" refY="3" orient="auto"><path d="M8,0 L0,3 L8,6 Z" fill="#38BDF8"/></marker>
        <marker id="aGold" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6 Z" fill="#FBBF24"/></marker>
        <marker id="aGoldL" markerWidth="8" markerHeight="8" refX="1" refY="3" orient="auto"><path d="M8,0 L0,3 L8,6 Z" fill="#FBBF24"/></marker>
        <marker id="aTeal" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6 Z" fill="#2DD4BF"/></marker>
        <marker id="aTealL" markerWidth="8" markerHeight="8" refX="1" refY="3" orient="auto"><path d="M8,0 L0,3 L8,6 Z" fill="#2DD4BF"/></marker>
      </defs>
      <!-- Top client bar -> Coordinator -->
      <line x1="252" y1="52" x2="252" y2="112" stroke="#5BE6D0" stroke-width="2.2" marker-end="url(#aTeal)"/>
      <!-- SQL & XA 2PC bridge -->
      <line x1="528" y1="158" x2="634" y2="158" stroke="#38BDF8" stroke-width="2.6" marker-start="url(#aCyanL)" marker-end="url(#aCyan)"/>
      <rect x="534" y="128" width="96" height="24" rx="6" fill="#0B2240" stroke="#38BDF8" stroke-width="1"/>
      <text x="582" y="144" text-anchor="middle" font-size="10.5" font-weight="700" fill="#7DD3FC">SQL / XA 2PC</text>
      <!-- Cross-Host GTID bridge -->
      <line x1="528" y1="268" x2="634" y2="268" stroke="#FBBF24" stroke-width="2.6" stroke-dasharray="6,4" marker-start="url(#aGoldL)" marker-end="url(#aGold)"/>
      <rect x="532" y="236" width="100" height="26" rx="6" fill="#292111" stroke="#FBBF24" stroke-width="1"/>
      <text x="582" y="253" text-anchor="middle" font-size="10.5" font-weight="700" fill="#FDE68A">{t(lang,'Cross GTID 0s','交叉 GTID 0s')}</text>
      <!-- HDFS RF=2 bridge -->
      <line x1="528" y1="392" x2="634" y2="392" stroke="#2DD4BF" stroke-width="2.6" marker-start="url(#aTealL)" marker-end="url(#aTeal)"/>
      <rect x="536" y="362" width="92" height="24" rx="6" fill="#0C2930" stroke="#2DD4BF" stroke-width="1"/>
      <text x="582" y="378" text-anchor="middle" font-size="10.5" font-weight="700" fill="#5EEAD4">HDFS RF = 2</text>
    </svg>
    """


def build_s04(lang):
    """Slide 4: 5-Table Fragmentation, Derived Co-Location & Dual-Replica Bridge (1164 x 412, light #F7F9FC)."""
    return f"""
    <!-- Column Headers -->
    <div style="position:absolute;left:8px;top:4px;width:546px;height:42px;background:#1E3A8A;border-radius:12px;display:flex;align-items:center;justify-content:space-between;padding:0 18px;color:#FFF;">
      <span style="font-size:15px;font-weight:800;">{t(lang,'DBMS1 · DC1 qjh000 (Beijing)','DBMS1 · DC1 qjh000（北京节点）')}</span>
      <span class="mono" style="font-size:12px;color:#BFDBFE;">580,779 {t(lang,'rows','行')}</span>
    </div>
    <div style="position:absolute;left:610px;top:4px;width:546px;height:42px;background:#006D68;border-radius:12px;display:flex;align-items:center;justify-content:space-between;padding:0 18px;color:#FFF;">
      <span style="font-size:15px;font-weight:800;">{t(lang,'DBMS2 · DC2 qjh002 (Hong Kong)','DBMS2 · DC2 qjh002（香港节点）')}</span>
      <span class="mono" style="font-size:12px;color:#99F6E4;">458,360 {t(lang,'rows','行')}</span>
    </div>

    <!-- Tier 1: Region Co-Location (User -> Derived Read) -->
    <div style="position:absolute;left:8px;top:58px;width:546px;height:100px;background:#FFFFFF;border:1.5px solid #BFDBFE;border-radius:14px;padding:12px 16px;">
      <div style="font-size:11px;font-weight:800;color:#1D4ED8;letter-spacing:0.6px;margin-bottom:8px;">{t(lang,'TIER 1 · HORIZONTAL + DERIVED CO-LOCATION (NO REPLICA)','第 1 层 · 按地区水平分片 + 派生同地（无副本）')}</div>
      <div style="display:flex;align-items:center;gap:12px;">
        <div style="flex:1;background:#EFF6FF;border:1.5px solid #93C5FD;border-radius:10px;padding:8px 12px;">
          <div style="font-size:14px;font-weight:800;color:#1E3A8A;">User (Beijing)</div>
          <div class="mono" style="font-size:12px;color:#334155;">5,957 {t(lang,'rows','行')}</div>
        </div>
        <div style="text-align:center;color:#1D4ED8;font-size:11px;font-weight:800;">{t(lang,'DERIVED','派生同地')}<br/>━━▶</div>
        <div style="flex:1.15;background:#EFF6FF;border:1.5px solid #93C5FD;border-radius:10px;padding:8px 12px;">
          <div style="font-size:14px;font-weight:800;color:#1E3A8A;">Read (Beijing)</div>
          <div class="mono" style="font-size:12px;color:#334155;">565,705 {t(lang,'rows','行')}</div>
        </div>
      </div>
    </div>

    <div style="position:absolute;left:610px;top:58px;width:546px;height:100px;background:#FFFFFF;border:1.5px solid #99F6E4;border-radius:14px;padding:12px 16px;">
      <div style="font-size:11px;font-weight:800;color:#006D68;letter-spacing:0.6px;margin-bottom:8px;">{t(lang,'TIER 1 · HORIZONTAL + DERIVED CO-LOCATION (NO REPLICA)','第 1 层 · 按地区水平分片 + 派生同地（无副本）')}</div>
      <div style="display:flex;align-items:center;gap:12px;">
        <div style="flex:1;background:#F0FDFA;border:1.5px solid #5EEAD4;border-radius:10px;padding:8px 12px;">
          <div style="font-size:14px;font-weight:800;color:#0F514E;">User (Hong Kong)</div>
          <div class="mono" style="font-size:12px;color:#334155;">4,043 {t(lang,'rows','行')}</div>
        </div>
        <div style="text-align:center;color:#006D68;font-size:11px;font-weight:800;">{t(lang,'DERIVED','派生同地')}<br/>━━▶</div>
        <div style="flex:1.15;background:#F0FDFA;border:1.5px solid #5EEAD4;border-radius:10px;padding:8px 12px;">
          <div style="font-size:14px;font-weight:800;color:#0F514E;">Read (Hong Kong)</div>
          <div class="mono" style="font-size:12px;color:#334155;">434,295 {t(lang,'rows','行')}</div>
        </div>
      </div>
    </div>

    <!-- Tier 2: Replicated Science Bridge + Tech on DBMS2 -->
    <div style="position:absolute;left:8px;top:170px;width:1148px;height:152px;background:#FFFFFF;border:2px solid #10B981;border-radius:14px;padding:12px 16px;box-shadow:0 6px 20px rgba(16,185,129,0.08);">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:9px;">
        <span style="font-size:11.5px;font-weight:800;color:#047857;letter-spacing:0.5px;">{t(lang,'TIER 2 · CATEGORY PARTITIONING + DUAL SCIENCE REPLICA (×2 VIA MYSQL XA 2PC)','第 2 层 · 按文章类别分片 + 科学类双站点副本（MySQL XA 2PC 同步）')}</span>
        <span style="background:#D1FAE5;color:#065F46;font-size:11px;font-weight:800;padding:3px 10px;border-radius:99px;">{t(lang,'ENABLES LOCAL 3-WAY JOIN ON BOTH SITES','两端均可本地完成三表连接')}</span>
      </div>
      <!-- Science dual-replica row -->
      <div style="display:flex;align-items:center;gap:14px;">
        <div style="width:454px;background:#ECFDF5;border:1.5px solid #34D399;border-radius:10px;padding:9px 14px;display:flex;justify-content:space-between;align-items:center;">
          <div>
            <div style="font-size:14px;font-weight:800;color:#065F46;">Article (science) + Be-Read (science)</div>
            <div style="font-size:11.5px;color:#047857;">{t(lang,'Replica A on DBMS1 (4,500 + 4,500 rows)','DBMS1 副本 A（4,500 篇 + 4,500 统计）')}</div>
          </div>
          <span style="background:#059669;color:#FFF;font-size:11px;font-weight:800;padding:3px 8px;border-radius:6px;">×2</span>
        </div>
        <div style="flex:1;text-align:center;">
          <div style="font-size:12px;font-weight:800;color:#047857;">◀━━ XA 2PC ━━▶</div>
          <div style="font-size:10.5px;color:#475569;margin-top:2px;">{t(lang,'Atomic Dual Copy','双副本强一致')}</div>
        </div>
        <div style="width:454px;background:#ECFDF5;border:1.5px solid #34D399;border-radius:10px;padding:9px 14px;display:flex;justify-content:space-between;align-items:center;">
          <div>
            <div style="font-size:14px;font-weight:800;color:#065F46;">Article (science) + Be-Read (science)</div>
            <div style="font-size:11.5px;color:#047857;">{t(lang,'Replica B on DBMS2 (4,500 + 4,500 rows)','DBMS2 副本 B（4,500 篇 + 4,500 统计）')}</div>
          </div>
          <span style="background:#059669;color:#FFF;font-size:11px;font-weight:800;padding:3px 8px;border-radius:6px;">×2</span>
        </div>
      </div>
      <!-- Tech row (DBMS2 only) -->
      <div style="display:flex;align-items:center;margin-top:9px;">
        <div style="width:454px;background:#F8FAFC;border:1.5px dashed #CBD5E1;border-radius:10px;padding:7px 14px;color:#94A3B8;font-size:12px;text-align:center;">
          {t(lang,'No technology rows stored on DBMS1','DBMS1 不存放科技类文章与统计')}
        </div>
        <div style="flex:1;"></div>
        <div style="width:454px;background:#F5F3FF;border:1.5px solid #C4B5FD;border-radius:10px;padding:7px 14px;display:flex;justify-content:space-between;align-items:center;">
          <div>
            <span style="font-size:13.5px;font-weight:800;color:#5B21B6;">Article (tech) + Be-Read (tech)</span>
            <span style="font-size:11.5px;color:#6D28D9;margin-left:8px;">5,500 + 5,500</span>
          </div>
          <span style="background:#EDE9FE;color:#5B21B6;font-size:10.5px;font-weight:700;padding:2px 8px;border-radius:99px;">{t(lang,'→ DBMS3 on scale-out','扩容迁至 DBMS3')}</span>
        </div>
      </div>
    </div>

    <!-- Tier 3: Popular-Rank Temporal Split -->
    <div style="position:absolute;left:8px;top:334px;width:546px;height:70px;background:#FFFBEB;border:1.5px solid #FCD34D;border-radius:12px;padding:10px 16px;display:flex;justify-content:space-between;align-items:center;">
      <div>
        <div style="font-size:11px;font-weight:800;color:#B45309;">{t(lang,'TIER 3 · TEMPORAL GRANULARITY (DAILY)','第 3 层 · 时间粒度分片（日榜）')}</div>
        <div style="font-size:14.5px;font-weight:800;color:#78350F;margin-top:2px;">Popular-Rank (daily) · 117 {t(lang,'buckets','期')}</div>
      </div>
      <span class="mono" style="background:#FEF3C7;color:#92400E;font-size:11.5px;font-weight:700;padding:4px 10px;border-radius:8px;">DBMS1</span>
    </div>

    <div style="position:absolute;left:610px;top:334px;width:546px;height:70px;background:#FFFBEB;border:1.5px solid #FCD34D;border-radius:12px;padding:10px 16px;display:flex;justify-content:space-between;align-items:center;">
      <div>
        <div style="font-size:11px;font-weight:800;color:#B45309;">{t(lang,'TIER 3 · TEMPORAL GRANULARITY (WEEKLY / MONTHLY)','第 3 层 · 时间粒度分片（周榜 / 月榜）')}</div>
        <div style="font-size:14.5px;font-weight:800;color:#78350F;margin-top:2px;">Popular-Rank (weekly: 17 · monthly: 5)</div>
      </div>
      <span class="mono" style="background:#FEF3C7;color:#92400E;font-size:11.5px;font-weight:700;padding:4px 10px;border-radius:8px;">DBMS2 → DBMS3</span>
    </div>
    """


def build_s05(lang):
    """Slide 5: Proportional Split Bars & Verification Audit (1164 x 312, light #F7F9FC)."""
    return f"""
    <div style="position:absolute;inset:6px;background:#FFFFFF;border:1.5px solid #DDE5EE;border-radius:16px;padding:20px 26px;display:flex;flex-direction:column;justify-content:space-between;box-shadow:0 6px 20px rgba(11,28,52,0.05);">
      <!-- Row 1: User -->
      <div>
        <div style="display:flex;justify-content:space-between;margin-bottom:6px;align-items:baseline;">
          <span style="font-size:15px;font-weight:800;color:#0B1C34;">User <span style="font-weight:500;color:#64748B;font-size:13px;">(10,000 {t(lang,'logical rows · 0.37 s','逻辑行 · 0.37 s')})</span></span>
          <span class="mono" style="font-size:12.5px;color:#0F766E;font-weight:700;">✓ 5,957 + 4,043 = 10,000</span>
        </div>
        <div style="height:28px;border-radius:8px;overflow:hidden;display:flex;font-size:12px;font-weight:700;color:#FFF;">
          <div style="width:59.57%;background:#1D4ED8;display:flex;align-items:center;padding-left:12px;">DBMS1 · Beijing: 5,957 (59.6%)</div>
          <div style="width:40.43%;background:#006D68;display:flex;align-items:center;padding-left:12px;">DBMS2 · Hong Kong: 4,043 (40.4%)</div>
        </div>
      </div>

      <!-- Row 2: Read -->
      <div>
        <div style="display:flex;justify-content:space-between;margin-bottom:6px;align-items:baseline;">
          <span style="font-size:15px;font-weight:800;color:#0B1C34;">Read (user_read) <span style="font-weight:500;color:#64748B;font-size:13px;">(1,000,000 {t(lang,'rows · 17.46 s · 57,277 rows/s','行 · 17.46 s · 57,277 行/秒')})</span></span>
          <span class="mono" style="font-size:12.5px;color:#0F766E;font-weight:700;">✓ User ⋈ Read = 1,000,000 (0 {t(lang,'lost/dup','丢行/重复')})</span>
        </div>
        <div style="height:28px;border-radius:8px;overflow:hidden;display:flex;font-size:12px;font-weight:700;color:#FFF;">
          <div style="width:56.57%;background:#2563EB;display:flex;align-items:center;padding-left:12px;">DBMS1 · Beijing Reads: 565,705 (56.6%)</div>
          <div style="width:43.43%;background:#0D9488;display:flex;align-items:center;padding-left:12px;">DBMS2 · Hong Kong Reads: 434,295 (43.4%)</div>
        </div>
      </div>

      <!-- Row 3: Article & Be-Read -->
      <div>
        <div style="display:flex;justify-content:space-between;margin-bottom:6px;align-items:baseline;">
          <span style="font-size:15px;font-weight:800;color:#0B1C34;">Article & Be-Read <span style="font-weight:500;color:#64748B;font-size:13px;">(10,000 {t(lang,'logical · 14,500 physical rows across 2 sites','逻辑行 · 双站点 14,500 物理行')})</span></span>
          <span class="mono" style="font-size:12.5px;color:#047857;font-weight:700;">✓ {t(lang,'Pruning OFF COUNT(*) = 10,000 · Exact 4,500/10,000 Parity','关闭裁剪 COUNT(*) = 10,000 · 键完全一致')}</span>
        </div>
        <div style="height:28px;border-radius:8px;overflow:hidden;display:flex;font-size:12px;font-weight:700;color:#FFF;">
          <div style="width:31.03%;background:#059669;display:flex;align-items:center;padding-left:12px;">DBMS1 Sci (×2): 4,500</div>
          <div style="width:31.03%;background:#10B981;border-left:2px solid #FFF;display:flex;align-items:center;padding-left:12px;">DBMS2 Sci (×2): 4,500</div>
          <div style="width:37.94%;background:#7C3AED;border-left:2px solid #FFF;display:flex;align-items:center;padding-left:12px;">DBMS2 Tech (1×): 5,500</div>
        </div>
      </div>

      <!-- Row 4: Popular-Rank + Load Speed Note -->
      <div style="display:flex;align-items:center;justify-content:space-between;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:10px 16px;">
        <div style="font-size:13px;color:#334155;">
          <strong style="color:#0B1C34;">Popular-Rank (139):</strong>
          <span style="color:#B45309;font-weight:700;margin-left:6px;">DBMS1 Daily: 117</span> ·
          <span style="color:#0F766E;font-weight:700;">DBMS2 Weekly: 17 + Monthly: 5</span>
        </div>
        <div style="font-size:12.5px;color:#475569;">
          <strong>LOAD DATA (18.22 s)</strong> {t(lang,'is 1.26× faster than batched INSERT (23.02 s, 21% shorter)','速度为批量 INSERT（23.02 s）的 1.26×（耗时缩减 21%）')}
        </div>
      </div>
    </div>
    """


def build_s07(lang):
    """Slide 7: Paired Q4 Execution Plan Diagram + Log Latency Bar (822 x 364, light #F7F9FC)."""
    return f"""
    <!-- Hybrid Plan Card -->
    <div style="position:absolute;left:4px;top:4px;width:814px;height:142px;background:#FFF5F5;border:1.5px solid #FCA5A5;border-left:6px solid #DC2626;border-radius:14px;padding:12px 16px;">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <span style="font-size:14.5px;font-weight:800;color:#991B1B;">{t(lang,'HYBRID PLAN · Pushed User ⋈ Read + Python Hash Join','混合方案 · 下推 User ⋈ Read + Python 侧哈希连接')}</span>
        <span class="mono" style="background:#FEE2E2;color:#991B1B;font-size:13.5px;font-weight:800;padding:3px 10px;border-radius:8px;">7,404.08 ms</span>
      </div>
      <div style="display:flex;align-items:center;gap:8px;margin-top:10px;">
        <div style="flex:1.1;background:#FFFFFF;border:1px solid #FECACA;border-radius:8px;padding:7px 10px;font-size:11.5px;color:#334155;">
          <strong style="color:#0B1C34;">DBMS1 + DBMS2</strong><br/>{t(lang,'Push User ⋈ Read (agree=1)','下推两表连接与过滤')}
        </div>
        <div style="text-align:center;color:#DC2626;font-size:11px;font-weight:800;">~259K {t(lang,'rows','行')}<br/>━━▶</div>
        <div style="flex:1.35;background:#FFFFFF;border:1px solid #FECACA;border-radius:8px;padding:7px 10px;font-size:11.5px;color:#334155;">
          <strong style="color:#991B1B;">{t(lang,'Coordinator (Python)','协调器（Python 内存）')}</strong><br/>{t(lang,'Hash-join 4,500 sci articles + global sort','与 4,500 篇科学文章哈希连接并全局排序')}
        </div>
        <div style="text-align:center;color:#DC2626;font-size:11px;font-weight:800;">LIMIT 20<br/>━━▶</div>
        <div style="width:82px;background:#FEE2E2;border-radius:8px;padding:7px 8px;text-align:center;font-size:11.5px;font-weight:800;color:#991B1B;">Top-20<br/>{t(lang,'exact','精确一致')}</div>
      </div>
      <div style="font-size:11px;color:#7F1D1D;margin-top:6px;">
        {t(lang,'Why no IN-list semijoin? 4,500 science articles exceed our 1,000-ID IN-list semijoin threshold in query_engine.py.','为何不走 IN 半连接？4,500 篇科学文章超过 query_engine.py 的 1,000-ID 谓词阈值，避免超长 SQL 退化。')}
      </div>
    </div>

    <!-- Local 3-Way Join Card -->
    <div style="position:absolute;left:4px;top:156px;width:814px;height:132px;background:#ECFDF5;border:1.5px solid #6EE7B7;border-left:6px solid #006D68;border-radius:14px;padding:12px 16px;">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <span style="font-size:14.5px;font-weight:800;color:#065F46;">{t(lang,'CO-LOCATED PLAN · Replica-Aware Local 3-Way Pushdown','本地共置方案 · 副本感知三表本地连接下推')}</span>
        <span class="mono" style="background:#D1FAE5;color:#065F46;font-size:13.5px;font-weight:800;padding:3px 10px;border-radius:8px;">7.18 ms</span>
      </div>
      <div style="display:flex;align-items:center;gap:8px;margin-top:10px;">
        <div style="flex:1.62;background:#FFFFFF;border:1px solid #A7F3D0;border-radius:8px;padding:7px 10px;font-size:11.3px;color:#334155;">
          <strong style="color:#065F46;">DBMS1 & DBMS2 ({t(lang,'Parallel Local','两端并行本地')})</strong><br/>
          {t(lang,'User ⋈ Read ⋈ Article(science) + ORDER BY read_id LIMIT 20','三表连接 + 过滤 + ORDER BY read_id LIMIT 20')}
        </div>
        <div style="text-align:center;color:#006D68;font-size:11px;font-weight:800;">≤20 {t(lang,'rows/site','行/站')}<br/>━━▶</div>
        <div style="flex:0.85;background:#FFFFFF;border:1px solid #A7F3D0;border-radius:8px;padding:7px 10px;font-size:11.5px;color:#334155;">
          <strong style="color:#065F46;">{t(lang,'Coordinator','协调器')}</strong><br/>{t(lang,'Merge ≤40 rows','归并 ≤40 行')}
        </div>
        <div style="text-align:center;color:#006D68;font-size:11px;font-weight:800;">━━▶</div>
        <div style="width:82px;background:#059669;border-radius:8px;padding:7px 8px;text-align:center;font-size:11.5px;font-weight:800;color:#FFF;">Top-20<br/>1,030.7×</div>
      </div>
    </div>

    <!-- Bottom Log-Scale Latency Comparison Strip -->
    <div style="position:absolute;left:4px;top:298px;width:814px;height:62px;background:#FFFFFF;border:1.5px solid #DDE5EE;border-radius:12px;padding:8px 16px;display:flex;flex-direction:column;justify-content:center;gap:5px;">
      <div style="display:flex;align-items:center;gap:10px;">
        <span style="width:128px;font-size:11.5px;font-weight:700;color:#991B1B;">{t(lang,'Hybrid (Log Scale)','混合方案（对数轴）')}</span>
        <div style="flex:1;height:14px;background:#F1F5F9;border-radius:7px;overflow:hidden;">
          <div style="width:97%;height:100%;background:linear-gradient(90deg,#EF4444,#DC2626);border-radius:7px;"></div>
        </div>
        <span class="mono" style="width:88px;text-align:right;font-size:11.5px;font-weight:800;color:#991B1B;">7,404.08 ms</span>
      </div>
      <div style="display:flex;align-items:center;gap:10px;">
        <span style="width:128px;font-size:11.5px;font-weight:700;color:#065F46;">{t(lang,'Local 3-Way (Log)','本地三表（对数轴）')}</span>
        <div style="flex:1;height:14px;background:#F1F5F9;border-radius:7px;overflow:hidden;">
          <div style="width:22%;height:100%;background:linear-gradient(90deg,#10B981,#006D68);border-radius:7px;"></div>
        </div>
        <span class="mono" style="width:88px;text-align:right;font-size:11.5px;font-weight:800;color:#065F46;">7.18 ms</span>
      </div>
    </div>
    """


def build_s08(lang):
    """Slide 8: MySQL XA 2PC & Crash-Recovery Protocol Diagram (806 x 474, light #F7F9FC)."""
    return f"""
    <div style="position:absolute;inset:4px;background:#FFFFFF;border:1.5px solid #DDE5EE;border-radius:16px;padding:16px 20px;display:flex;flex-direction:column;justify-content:space-between;box-shadow:0 6px 20px rgba(11,28,52,0.05);">
      <!-- Stage 0 -->
      <div style="display:flex;align-items:center;gap:14px;background:#EFF6FF;border:1.5px solid #93C5FD;border-radius:12px;padding:11px 15px;">
        <div style="width:34px;height:34px;border-radius:50%;background:#1D4ED8;color:#FFF;font-weight:800;font-size:15px;display:flex;align-items:center;justify-content:center;flex-shrink:0;">0</div>
        <div style="flex:1;">
          <div style="font-size:14.5px;font-weight:800;color:#1E3A8A;">{t(lang,'OperationGate + Durable SQLite Journal (synchronous=FULL)','OperationGate 写序列化 + SQLite 持久化日志（synchronous=FULL）')}</div>
          <div style="font-size:12px;color:#334155;margin-top:2px;">{t(lang,'Drains active readers/writes, prevents mid-write cache poisoning, opens XID journal entry.','排空在途写操作、杜绝缓存竞态投毒，并在 SQLite 持久化日志登记全局 XID。')}</div>
        </div>
      </div>

      <div style="text-align:center;color:#64748B;font-size:13px;font-weight:800;line-height:0.6;">▼</div>

      <!-- Stage 1 -->
      <div style="background:#F8FAFC;border:1.5px solid #CBD5E1;border-radius:12px;padding:12px 15px;">
        <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">
          <div style="width:28px;height:28px;border-radius:50%;background:#006D68;color:#FFF;font-weight:800;font-size:14px;display:flex;align-items:center;justify-content:center;">1</div>
          <span style="font-size:14.5px;font-weight:800;color:#0B1C34;">{t(lang,'PHASE 1 · XA Prepare Across Both Primaries (flush=1, sync_binlog=1)','阶段 1 · 双主库 XA Prepare（双 1 严格落盘）')}</span>
        </div>
        <div style="display:flex;gap:12px;">
          <div style="flex:1;background:#FFFFFF;border:1.5px solid #93C5FD;border-radius:10px;padding:9px 12px;">
            <div style="font-size:13px;font-weight:800;color:#1E3A8A;">DBMS1 (DC1 · qjh000)</div>
            <div class="mono" style="font-size:11px;color:#334155;margin-top:4px;line-height:1.45;">
              XA START 'ddb_xid', 'dbms1'<br/>
              INSERT ddb_xa_receipt(xid)<br/>
              DML: user_read + be_read(sci)<br/>
              XA END → <strong>XA PREPARE</strong> ✓
            </div>
          </div>
          <div style="flex:1;background:#FFFFFF;border:1.5px solid #5EEAD4;border-radius:10px;padding:9px 12px;">
            <div style="font-size:13px;font-weight:800;color:#0F514E;">DBMS2 (DC2 · qjh002)</div>
            <div class="mono" style="font-size:11px;color:#334155;margin-top:4px;line-height:1.45;">
              XA START 'ddb_xid', 'dbms2'<br/>
              INSERT ddb_xa_receipt(xid)<br/>
              DML: be_read(sci) / article(sci)<br/>
              XA END → <strong>XA PREPARE</strong> ✓
            </div>
          </div>
        </div>
      </div>

      <div style="text-align:center;color:#64748B;font-size:13px;font-weight:800;line-height:0.6;">▼</div>

      <!-- Stage 2: Decision Point -->
      <div style="display:flex;align-items:center;gap:14px;background:#FFFBEB;border:2px solid #F59E0B;border-radius:12px;padding:11px 15px;">
        <div style="width:34px;height:34px;border-radius:50%;background:#D97706;color:#FFF;font-weight:800;font-size:15px;display:flex;align-items:center;justify-content:center;flex-shrink:0;">2</div>
        <div style="flex:1;">
          <div style="font-size:14.5px;font-weight:800;color:#92400E;">{t(lang,'DURABLE DECISION POINT · SQLite Journal (commit=true)','持久化提交决策点 · SQLite 写入 commit=true 决策')}</div>
          <div style="font-size:11.8px;color:#78350F;margin-top:2px;line-height:1.4;">
            • {t(lang,'Crash BEFORE decision → safe XA ROLLBACK on both sites.','决策前崩溃 → 重启安全回滚所有已准备分支。')}<br/>
            • {t(lang,'Crash AFTER decision → verify @@server_uuid + XA RECOVER + ddb_xa_receipt → finish COMMIT.','决策后崩溃 → 核对 @@server_uuid、XA RECOVER 与凭证表，幂等补全 COMMIT。')}
          </div>
        </div>
      </div>

      <div style="text-align:center;color:#64748B;font-size:13px;font-weight:800;line-height:0.6;">▼</div>

      <!-- Stage 3 -->
      <div style="display:flex;align-items:center;gap:14px;background:#ECFDF5;border:1.5px solid #34D399;border-radius:12px;padding:11px 15px;">
        <div style="width:34px;height:34px;border-radius:50%;background:#059669;color:#FFF;font-weight:800;font-size:15px;display:flex;align-items:center;justify-content:center;flex-shrink:0;">3</div>
        <div style="flex:1;">
          <div style="font-size:14.5px;font-weight:800;color:#065F46;">{t(lang,'PHASE 2 · XA COMMIT + O(1) Redis Table-Version Bump','阶段 2 · 双站点 XA COMMIT + Redis O(1) 表版本号递增')}</div>
          <div style="font-size:12px;color:#047857;margin-top:2px;">{t(lang,'Both replicas commit atomically, cache versions advance in O(1), OperationGate releases.','两副本原子生效、缓存版本号瞬时失效旧键，并释放操作门。')}</div>
        </div>
      </div>
    </div>
    """


def build_s09_left(lang):
    """Slide 9 Left: 100% HDFS SHA-256 Audit & RF=2 Block Topology (564 x 362, dark #061427)."""
    return f"""
    <div style="position:absolute;inset:2px;background:#0D203B;border:1.5px solid #264873;border-radius:16px;padding:18px 20px;display:flex;flex-direction:column;justify-content:space-between;color:#F8FAFC;">
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span style="color:#5BE6D0;font-size:13px;font-weight:800;letter-spacing:0.5px;">{t(lang,'CORPUS BREAKDOWN (100% SHA-256 MATCH)','媒体全集构成（100% SHA-256 校验通过）')}</span>
          <span style="background:rgba(16,185,129,0.2);color:#34D399;font-size:11px;font-weight:800;padding:3px 9px;border-radius:99px;">0 {t(lang,'FAILURES','失败')}</span>
        </div>
        <!-- Stacked proportion bar -->
        <div style="height:30px;border-radius:8px;overflow:hidden;display:flex;margin-top:12px;font-size:11.5px;font-weight:800;">
          <div style="width:65.5%;background:#38BDF8;color:#061427;display:flex;align-items:center;justify-content:center;">19,987 .jpg (65.5%)</div>
          <div style="width:32.8%;background:#5BE6D0;color:#061427;border-left:2px solid #061427;display:flex;align-items:center;justify-content:center;">10,000 .txt</div>
          <div style="width:1.7%;min-width:22px;background:#FBBF24;color:#061427;border-left:2px solid #061427;"></div>
        </div>
        <div style="display:flex;justify-content:space-between;margin-top:7px;font-size:11.5px;color:#CBD5E1;">
          <span><span style="color:#38BDF8;">■</span> <strong style="color:#38BDF8;">19,987</strong> {t(lang,'Images','图片')}</span>
          <span><span style="color:#5BE6D0;">■</span> <strong style="color:#5BE6D0;">10,000</strong> {t(lang,'Texts','正文')}</span>
          <span><span style="color:#FBBF24;">■</span> <strong style="color:#FBBF24;">509</strong> {t(lang,'Videos (.flv)','视频 (.flv)')}</span>
        </div>
      </div>

      <!-- Storage Flow -->
      <div style="background:#081629;border:1.5px solid #1E3A5F;border-radius:12px;padding:12px 14px;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
          <span style="font-size:12px;color:#94A3B8;font-weight:700;">{t(lang,'LOGICAL CORPUS','逻辑容量')}</span>
          <span class="mono" style="font-size:13.5px;color:#F8FAFC;font-weight:800;">15.57 GiB (16.72 GB)</span>
        </div>
        <div style="display:flex;gap:10px;">
          <div style="flex:1;background:#0F2933;border:1.5px solid #2DD4BF;border-radius:9px;padding:8px 10px;">
            <div style="font-size:12px;font-weight:800;color:#2DD4BF;">DN1 · qjh000</div>
            <div class="mono" style="font-size:11px;color:#CBD5E1;margin-top:3px;">30,496 {t(lang,'blocks','块')} · 15.8 GiB</div>
          </div>
          <div style="flex:1;background:#0F2933;border:1.5px solid #2DD4BF;border-radius:9px;padding:8px 10px;">
            <div style="font-size:12px;font-weight:800;color:#2DD4BF;">DN2 · qjh002</div>
            <div class="mono" style="font-size:11px;color:#CBD5E1;margin-top:3px;">30,496 {t(lang,'blocks','块')} · 15.8 GiB</div>
          </div>
        </div>
        <div style="display:flex;justify-content:space-between;margin-top:8px;font-size:11.5px;">
          <span style="color:#94A3B8;">{t(lang,'Physical Total (RF=2):','双副本物理占用：')} <strong style="color:#FBBF24;">31.53 GiB</strong></span>
          <span style="color:#34D399;font-weight:700;">0 {t(lang,'missing / under-rep','缺失 / 欠副本')}</span>
        </div>
      </div>

      <!-- Strict Enforcement Pill -->
      <div style="background:rgba(251,191,36,0.12);border:1px solid #FBBF24;border-radius:10px;padding:9px 12px;font-size:11.8px;color:#FDE68A;display:flex;justify-content:space-between;align-items:center;">
        <span class="mono" style="font-weight:700;">DDB_ALLOW_LOCAL_MEDIA=0</span>
        <span>{t(lang,'100% X-Storage-Source: hdfs','严格禁用本地回退')}</span>
      </div>
    </div>
    """


def build_s09_right(lang):
    """Slide 9 Right: F4 Top-5 Popular-Rank & Strict WebHDFS Streaming Pipeline (564 x 362, dark #061427)."""
    return f"""
    <div style="position:absolute;inset:2px;background:#0D203B;border:1.5px solid #264873;border-radius:16px;padding:18px 20px;display:flex;flex-direction:column;justify-content:space-between;color:#F8FAFC;">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <span style="color:#38BDF8;font-size:13px;font-weight:800;letter-spacing:0.5px;">{t(lang,'F4 · TOP-5 POPULAR-RANK & MEDIA PIPELINE','F4 · Top-5 热门榜单与流媒体分发链路')}</span>
        <span class="mono" style="color:#94A3B8;font-size:11px;">WebHDFS + HTTP 206</span>
      </div>

      <!-- Step 1: Temporal routing -->
      <div style="display:flex;gap:10px;">
        <div style="flex:1;background:#10294F;border:1.5px solid #60A5FA;border-radius:10px;padding:9px 12px;">
          <div style="font-size:12.5px;font-weight:800;color:#60A5FA;">{t(lang,'Daily Top-5 (117)','日榜 Top-5（117 期）')}</div>
          <div style="font-size:11px;color:#CBD5E1;margin-top:2px;">→ {t(lang,'Routed to DBMS1','精准路由至 DBMS1')}</div>
        </div>
        <div style="flex:1;background:#0F2C38;border:1.5px solid #5BE6D0;border-radius:10px;padding:9px 12px;">
          <div style="font-size:12.5px;font-weight:800;color:#5BE6D0;">{t(lang,'Weekly / Monthly (22)','周榜 / 月榜（22 期）')}</div>
          <div style="font-size:11px;color:#CBD5E1;margin-top:2px;">→ {t(lang,'Routed to DBMS2','精准路由至 DBMS2')}</div>
        </div>
      </div>

      <div style="text-align:center;color:#5BE6D0;font-size:12px;font-weight:800;line-height:0.6;">▼</div>

      <!-- Step 2: Join -->
      <div style="background:#132B4C;border:1.5px solid #38BDF8;border-radius:10px;padding:10px 14px;">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span style="font-size:13px;font-weight:800;color:#F8FAFC;">Popular-Rank ⋈ Be-Read ⋈ Article</span>
          <span class="mono" style="font-size:11.5px;color:#5BE6D0;font-weight:700;">2.8–4.8 ms DB</span>
        </div>
        <div style="font-size:11px;color:#CBD5E1;margin-top:3px;">{t(lang,'Deterministic tie-break: readNum ↓, agreeNum ↓, numeric aid ↑','确定性排序：阅读数 ↓、点赞数 ↓、文章数字 ID ↑')}</div>
      </div>

      <div style="text-align:center;color:#FBBF24;font-size:12px;font-weight:800;line-height:0.6;">▼</div>

      <!-- Step 3: 3 Media Channels -->
      <div style="display:flex;gap:8px;">
        <div style="flex:1;background:#081629;border:1px solid #334155;border-radius:9px;padding:8px 9px;">
          <div style="font-size:12px;font-weight:800;color:#5BE6D0;">.txt {t(lang,'Text','正文')}</div>
          <div style="font-size:10.3px;color:#94A3B8;margin-top:3px;">{t(lang,'WebHDFS (NN→DN 307)','WebHDFS 直读（服务端 307）')}</div>
        </div>
        <div style="flex:1;background:#081629;border:1px solid #334155;border-radius:9px;padding:8px 9px;">
          <div style="font-size:12px;font-weight:800;color:#38BDF8;">.jpg {t(lang,'Images','高清图')}</div>
          <div style="font-size:10.3px;color:#94A3B8;margin-top:3px;">{t(lang,'FastAPI proxy (hdfs hdr)','FastAPI 代理（hdfs 响应头）')}</div>
        </div>
        <div style="flex:1;background:#081629;border:1px solid #334155;border-radius:9px;padding:8px 9px;">
          <div style="font-size:12px;font-weight:800;color:#FBBF24;">.flv {t(lang,'Video','视频流')}</div>
          <div style="font-size:10.3px;color:#94A3B8;margin-top:3px;">{t(lang,'Faststart MP4 · HTTP 206','无损封装缓存 · HTTP 206')}</div>
        </div>
      </div>
    </div>
    """


def build_s10(lang):
    """Slide 10: Horizontal Real-Outage Auto-Failover & Failback Timeline (1164 x 226, light #F7F9FC)."""
    steps = [
        ("docker stop", t(lang, "Primary Killed", "主库容器停止"), t(lang, "External stop of ddb-dbms1 on DC1 (qjh000)", "外部停止 DC1 的 ddb-dbms1 容器"), "#DC2626", "#FEF2F2", "#FCA5A5"),
        ("1.54 s detect", t(lang, "Heartbeat Detect", "心跳故障检测"), t(lang, "First missed probe → promotion start (2 sweeps)", "首次失联到触发升主（连续两次心跳）"), "#D97706", "#FFFBEB", "#FCD34D"),
        ("+24.83 ms", t(lang, "Standby Promoted", "备库安全升主"), t(lang, "XA RECOVER guard → promote on qjh002", "XA RECOVER 校验 → qjh002 接管"), "#006D68", "#F0FDFA", "#5EEAD4"),
        ("2.21 s recovery", t(lang, "Verified Recovery", "业务读验证恢复"), t(lang, "First failed read → 5,957 Beijing users read OK", "首次读失败 → 5,957 北京用户读通"), "#059669", "#ECFDF5", "#6EE7B7"),
        ("+1.19 s failback", t(lang, "GTID Failback", "GTID 安全回切"), t(lang, "GTID_SUBSET catch-up → re-arm Lag: 0s", "GTID_SUBSET 追平防分叉 → 恢复 0s 延迟"), "#1D4ED8", "#EFF6FF", "#93C5FD"),
    ]
    cards = []
    for idx, (ts, title, desc, col, bg, bdr) in enumerate(steps):
        left = 8 + idx * 234
        cards.append(f"""
        <div style="position:absolute;left:{left}px;top:42px;width:210px;height:166px;background:{bg};border:2px solid {bdr};border-top:6px solid {col};border-radius:14px;padding:12px 14px;box-shadow:0 6px 16px rgba(11,28,52,0.06);">
          <div class="mono" style="display:inline-block;background:{col};color:#FFF;font-size:12px;font-weight:800;padding:3px 9px;border-radius:99px;">{ts}</div>
          <div style="font-size:15px;font-weight:800;color:#0B1C34;margin-top:10px;">{title}</div>
          <div style="font-size:12px;color:#334155;margin-top:6px;line-height:1.42;">{desc}</div>
        </div>
        """)
    arrows = []
    for idx in range(4):
        x1 = 219 + idx * 234
        x2 = x1 + 22
        arrows.append(f'<line x1="{x1}" y1="125" x2="{x2}" y2="125" stroke="#475569" stroke-width="2.5" marker-end="url(#arrG)"/>')
    return f"""
    <svg width="1164" height="226" viewBox="0 0 1164 226" style="position:absolute;inset:0;pointer-events:none;">
      <defs>
        <marker id="arrG" markerWidth="9" markerHeight="9" refX="7" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6 Z" fill="#475569"/></marker>
      </defs>
      <!-- Top timeline track -->
      <line x1="60" y1="20" x2="1104" y2="20" stroke="#CBD5E1" stroke-width="4" stroke-linecap="round"/>
      <circle cx="113" cy="20" r="7" fill="#DC2626"/>
      <circle cx="347" cy="20" r="7" fill="#D97706"/>
      <circle cx="581" cy="20" r="7" fill="#006D68"/>
      <circle cx="815" cy="20" r="7" fill="#059669"/>
      <circle cx="1049" cy="20" r="7" fill="#1D4ED8"/>
      {"".join(arrows)}
    </svg>
    {"".join(cards)}
    """


def build_s11_top(lang):
    """Slide 11 Top: Elastic XA Fragment Scaling DBMS2 <-> DBMS3 (792 x 268, light #F7F9FC)."""
    return f"""
    <div style="position:absolute;inset:3px;background:#FFFFFF;border:1.5px solid #C4B5FD;border-radius:15px;padding:14px 18px;box-shadow:0 6px 18px rgba(91,33,182,0.06);">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <span style="font-size:12.5px;font-weight:800;color:#5B21B6;letter-spacing:0.4px;">{t(lang,'A2 · A3 · ELASTIC FRAGMENT SCALING (DBMS2 ⇄ DBMS3 ON qjh002)','A2 · A3 · 弹性分片扩缩容（qjh002 内 DBMS2 ⇄ DBMS3）')}</span>
        <span style="background:#EDE9FE;color:#5B21B6;font-size:11px;font-weight:800;padding:3px 10px;border-radius:99px;">{t(lang,'4 PAIRED FRAGMENTS · 11,022 ROWS','4 个成对分片 · 11,022 行')}</span>
      </div>
      <div style="display:flex;align-items:center;gap:12px;">
        <!-- Source DBMS2 -->
        <div style="width:175px;background:#F0FDFA;border:2px solid #006D68;border-radius:12px;padding:12px;text-align:center;">
          <div style="font-size:15px;font-weight:800;color:#0F514E;">DBMS2</div>
          <div class="mono" style="font-size:11px;color:#0F766E;margin-top:2px;">qjh002 :23302</div>
          <div style="font-size:11.5px;color:#334155;margin-top:8px;line-height:1.4;">{t(lang,'Keeps User(HK), Read(HK) & Science','保留香港用户/阅读与科学副本')}</div>
        </div>

        <!-- Center XA Pipeline -->
        <div style="flex:1;background:#FAF5FF;border:1.5px dashed #8B5CF6;border-radius:12px;padding:10px 14px;">
          <div style="text-align:center;font-size:12.5px;font-weight:800;color:#5B21B6;margin-bottom:7px;">
            ◀━━ {t(lang,'OperationGate + Single XA 2PC','OperationGate + 单一 XA 2PC 事务')} ━━▶
          </div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;font-size:11.5px;">
            <div style="background:#FFF;border:1px solid #DDD6FE;border-radius:7px;padding:5px 8px;"><strong>article_tech</strong>: 5,500</div>
            <div style="background:#FFF;border:1px solid #DDD6FE;border-radius:7px;padding:5px 8px;"><strong>beread_tech</strong>: 5,500</div>
            <div style="background:#FFF;border:1px solid #DDD6FE;border-radius:7px;padding:5px 8px;"><strong>popular_weekly</strong>: 17</div>
            <div style="background:#FFF;border:1px solid #DDD6FE;border-radius:7px;padding:5px 8px;"><strong>popular_monthly</strong>: 5</div>
          </div>
          <div style="font-size:11px;color:#4C1D95;margin-top:7px;text-align:center;font-weight:600;">
            {t(lang,'Batch Copy → Read-Back Verify → Key-Only Delete → Durable SQLite Catalog','分批复制 → 目标端回读核验 → 按键精确删除 → SQLite 目录持久化')}
          </div>
        </div>

        <!-- Target DBMS3 -->
        <div style="width:175px;background:#F5F3FF;border:2px solid #7C3AED;border-radius:12px;padding:12px;text-align:center;">
          <div style="font-size:15px;font-weight:800;color:#5B21B6;">DBMS3</div>
          <div class="mono" style="font-size:11px;color:#6D28D9;margin-top:2px;">qjh002 :23305</div>
          <div style="font-size:11.5px;color:#334155;margin-top:8px;line-height:1.4;">{t(lang,'Survives restart → 3-node COUNT=10,000','重启恢复路由 → 三节点精确 10,000')}</div>
        </div>
      </div>
    </div>
    """


def build_s11_bot(lang):
    """Slide 11 Bottom: True Cross-DC Tuple Migration DC1 qjh000 -> DC2 qjh002 (792 x 186, light #F7F9FC)."""
    return f"""
    <div style="position:absolute;inset:3px;background:#FFFFFF;border:1.5px solid #93C5FD;border-radius:15px;padding:13px 18px;box-shadow:0 6px 18px rgba(29,78,216,0.06);">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;">
        <span style="font-size:12px;font-weight:800;color:#1D4ED8;letter-spacing:0.3px;white-space:nowrap;">{t(lang,'A4 · CROSS-DC TUPLE MIGRATION (DC1 qjh000 → DC2 qjh002)','A4 · 跨物理主机在线数据迁移（DC1 qjh000 → DC2 qjh002）')}</span>
        <span class="mono" style="background:#DBEAFE;color:#1E40AF;font-size:10.5px;font-weight:700;padding:3px 9px;border-radius:99px;white-space:nowrap;">UPDATE user SET region='Hong Kong'</span>
      </div>
      <div style="display:flex;align-items:center;gap:12px;">
        <div style="width:195px;background:#EFF6FF;border:2px solid #1D4ED8;border-radius:11px;padding:10px 12px;">
          <div style="font-size:13.5px;font-weight:800;color:#1E3A8A;">DC1 · qjh000 (DBMS1)</div>
          <div style="font-size:11.5px;color:#334155;margin-top:4px;">{t(lang,'Delete User + all derived Read rows inside XA','XA 内原子移除原用户及全部派生阅读')}</div>
        </div>
        <div style="flex:1;text-align:center;">
          <div style="font-size:13px;font-weight:800;color:#1D4ED8;">━━ XA 2PC ({t(lang,'Cross-Host LAN','跨主机局域网')}) ━━▶</div>
          <div style="font-size:11.5px;color:#475569;margin-top:4px;">{t(lang,'Atomic cross-host move · 0 orphaned reads · 0 duplicate keys','原子跨机搬迁 · 0 孤立阅读 · 0 重复主键')}</div>
        </div>
        <div style="width:195px;background:#F0FDFA;border:2px solid #006D68;border-radius:11px;padding:10px 12px;">
          <div style="font-size:13.5px;font-weight:800;color:#0F514E;">DC2 · qjh002 (DBMS2)</div>
          <div style="font-size:11.5px;color:#334155;margin-top:4px;">{t(lang,'Insert User + derived Read co-located on DC2','在 DC2 共置写入新用户及全部派生阅读')}</div>
        </div>
      </div>
    </div>
    """


def main():
    langs = sys.argv[1:] or ["EN", "ZH"]
    tmp_dir = Path("/tmp/ddb_slide_diagrams_html")
    specs = [
        ("diag_s02.png", build_s02, 1164, 380, "#F7F9FC"),
        ("diag_s03.png", build_s03, 1164, 468, "#061427"),
        ("diag_s04.png", build_s04, 1164, 412, "#F7F9FC"),
        ("diag_s05.png", build_s05, 1164, 312, "#F7F9FC"),
        ("diag_s07.png", build_s07, 822, 364, "#F7F9FC"),
        ("diag_s08.png", build_s08, 806, 474, "#F7F9FC"),
        ("diag_s09_left.png", build_s09_left, 564, 362, "#061427"),
        ("diag_s09_right.png", build_s09_right, 564, 362, "#061427"),
        ("diag_s10.png", build_s10, 1164, 226, "#F7F9FC"),
        ("diag_s11_top.png", build_s11_top, 792, 268, "#F7F9FC"),
        ("diag_s11_bot.png", build_s11_bot, 792, 186, "#F7F9FC"),
    ]
    for lang in langs:
        out_dir = OUT_BASE / lang.lower()
        for fname, fn, w, h, bg in specs:
            out_png = out_dir / fname
            render_html(fn(lang), w, h, bg, out_png, tmp_dir / lang.lower())
        print(f"Rendered {len(specs)} high-DPI diagrams -> {out_dir}")


if __name__ == "__main__":
    main()
