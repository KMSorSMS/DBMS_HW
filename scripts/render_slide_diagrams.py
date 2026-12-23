#!/usr/bin/env python3
"""Render ultra-clean, low-text 2x Retina visual diagrams for v4 Keynote-style DDB_Defense_EN/ZH.pptx."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_BASE = ROOT / "slides_assets" / "v4"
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
    for _ in range(3):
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
    """Slide 2: Ultra-clean Iconic 3-Path Request Routing (1164 x 470, light #F7F9FC)."""
    return f"""
    <svg width="1164" height="470" viewBox="0 0 1164 470" style="position:absolute;inset:0;pointer-events:none;">
      <defs>
        <marker id="mN" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto"><path d="M0,0 L9,3.5 L0,7 Z" fill="#0B1C34"/></marker>
        <marker id="mB" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto"><path d="M0,0 L9,3.5 L0,7 Z" fill="#1D4ED8"/></marker>
        <marker id="mT" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto"><path d="M0,0 L9,3.5 L0,7 Z" fill="#006D68"/></marker>
        <marker id="mA" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto"><path d="M0,0 L9,3.5 L0,7 Z" fill="#D97706"/></marker>
      </defs>
      <!-- Reader -> Coordinator -->
      <path d="M276,235 L356,235" stroke="#0B1C34" stroke-width="3.5" fill="none" marker-end="url(#mN)"/>
      <!-- Coordinator -> 3 destinations -->
      <path d="M620,175 C678,175 678,86 738,86" stroke="#1D4ED8" stroke-width="3.5" fill="none" marker-end="url(#mB)"/>
      <path d="M620,235 L738,235" stroke="#006D68" stroke-width="3.5" fill="none" marker-end="url(#mT)"/>
      <path d="M620,295 C678,295 678,384 738,384" stroke="#D97706" stroke-width="3.5" fill="none" marker-end="url(#mA)"/>
    </svg>

    <!-- Left: Reader Icon Card -->
    <div style="position:absolute;left:14px;top:105px;width:258px;height:260px;background:#FFFFFF;border:2px solid #CBD5E1;border-radius:20px;padding:26px 22px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;box-shadow:0 12px 30px rgba(11,28,52,0.06);">
      <div style="width:62px;height:62px;border-radius:18px;background:#EFF6FF;display:flex;align-items:center;justify-content:center;margin-bottom:16px;">
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#1D4ED8" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>
        </svg>
      </div>
      <div style="font-size:21px;font-weight:800;color:#0B1C34;">{t(lang,'Beijing Reader','北京读者')}</div>
      <div style="font-size:13.5px;color:#64748B;margin-top:6px;">{t(lang,'Opens a Tech Article','打开一篇科技文章')}</div>
      <div style="margin-top:16px;display:flex;gap:6px;flex-wrap:wrap;justify-content:center;">
        <span class="mono" style="background:#EFF6FF;color:#1D4ED8;font-size:11.5px;font-weight:700;padding:4px 9px;border-radius:8px;">Beijing</span>
        <span class="mono" style="background:#F0FDFA;color:#006D68;font-size:11.5px;font-weight:700;padding:4px 9px;border-radius:8px;">tech</span>
        <span class="mono" style="background:#FEF3C7;color:#B45309;font-size:11.5px;font-weight:700;padding:4px 9px;border-radius:8px;">media</span>
      </div>
    </div>

    <!-- Center: Coordinator Hub -->
    <div style="position:absolute;left:364px;top:125px;width:252px;height:220px;background:linear-gradient(155deg,#0B1C34 0%,#122B4D 100%);border:2px solid #1E3A5F;border-radius:22px;padding:24px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;box-shadow:0 16px 36px rgba(11,28,52,0.20);">
      <div style="width:54px;height:54px;border-radius:16px;background:rgba(91,230,208,0.16);display:flex;align-items:center;justify-content:center;margin-bottom:14px;">
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#5BE6D0" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="3"/><path d="M12 2v4m0 12v4M2 12h4m12 0h4M4.9 4.9l2.8 2.8m8.6 8.6l2.8 2.8M19.1 4.9l-2.8 2.8M7.7 16.3l-2.8 2.8"/>
        </svg>
      </div>
      <div style="font-size:21px;font-weight:800;color:#FFFFFF;">{t(lang,'Coordinator','分布式协调器')}</div>
      <div class="mono" style="font-size:12px;color:#5BE6D0;margin-top:6px;">sqlglot · SQLite · Redis 7</div>
    </div>

    <!-- Right 1: DBMS1 -->
    <div style="position:absolute;left:746px;top:24px;width:404px;height:124px;background:#FFFFFF;border:2px solid #93C5FD;border-left:8px solid #1D4ED8;border-radius:18px;padding:20px 22px;display:flex;align-items:center;gap:18px;box-shadow:0 8px 22px rgba(29,78,216,0.08);">
      <div style="width:48px;height:48px;border-radius:14px;background:#EFF6FF;display:flex;align-items:center;justify-content:center;flex-shrink:0;">
        <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#1D4ED8" stroke-width="2.2"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>
      </div>
      <div>
        <div style="font-size:19px;font-weight:800;color:#1E3A8A;">DBMS1 · {t(lang,'Beijing','北京节点')}</div>
        <div style="font-size:14.5px;font-weight:700;color:#0B1C34;margin-top:4px;">User + Read</div>
        <div style="font-size:12px;color:#1D4ED8;font-weight:700;margin-top:3px;">{t(lang,'Co-Located Local Join','派生同地 · 本地连接')}</div>
      </div>
    </div>

    <!-- Right 2: DBMS2 -->
    <div style="position:absolute;left:746px;top:173px;width:404px;height:124px;background:#FFFFFF;border:2px solid #5EEAD4;border-left:8px solid #006D68;border-radius:18px;padding:20px 22px;display:flex;align-items:center;gap:18px;box-shadow:0 8px 22px rgba(0,109,104,0.08);">
      <div style="width:48px;height:48px;border-radius:14px;background:#F0FDFA;display:flex;align-items:center;justify-content:center;flex-shrink:0;">
        <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#006D68" stroke-width="2.2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
      </div>
      <div>
        <div style="font-size:19px;font-weight:800;color:#0F514E;">DBMS2 · {t(lang,'Hong Kong','香港节点')}</div>
        <div style="font-size:14.5px;font-weight:700;color:#0B1C34;margin-top:4px;">Article (technology)</div>
        <div style="font-size:12px;color:#006D68;font-weight:700;margin-top:3px;">{t(lang,'Single Copy · Metadata Only','单副本 · 仅存元数据指针')}</div>
      </div>
    </div>

    <!-- Right 3: HDFS -->
    <div style="position:absolute;left:746px;top:322px;width:404px;height:124px;background:#FFFFFF;border:2px solid #FCD34D;border-left:8px solid #D97706;border-radius:18px;padding:20px 22px;display:flex;align-items:center;gap:18px;box-shadow:0 8px 22px rgba(217,119,6,0.08);">
      <div style="width:48px;height:48px;border-radius:14px;background:#FFFBEB;display:flex;align-items:center;justify-content:center;flex-shrink:0;">
        <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#B45309" stroke-width="2.2"><polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2" ry="2"/></svg>
      </div>
      <div>
        <div style="font-size:19px;font-weight:800;color:#92400E;">Hadoop HDFS · RF = 2</div>
        <div style="font-size:14.5px;font-weight:700;color:#0B1C34;margin-top:4px;">.txt · .jpg · .flv (15.57 GiB)</div>
        <div style="font-size:12px;color:#B45309;font-weight:700;margin-top:3px;">{t(lang,'Zero MySQL BLOB Bloat','非结构化数据面彻底分离')}</div>
      </div>
    </div>
    """


def build_s03(lang):
    """Slide 3: Ultra-clean Iconic Two-Host Architecture (1164 x 470, dark #061427)."""
    return f"""
    <!-- Top Client Pill -->
    <div style="position:absolute;left:322px;top:6px;width:520px;height:44px;background:#0D203B;border:1.5px solid #264873;border-radius:99px;display:flex;align-items:center;justify-content:center;gap:18px;">
      <span style="color:#5BE6D0;font-size:13px;font-weight:800;">Web Console (:28080)</span>
      <span style="color:#475569;">·</span>
      <span style="color:#F8FAFC;font-size:13px;font-weight:700;">SQL CLI</span>
      <span style="color:#475569;">·</span>
      <span style="color:#38BDF8;font-size:13px;font-weight:700;">REST API</span>
    </div>

    <!-- DC1 Host 1 -->
    <div style="position:absolute;left:10px;top:76px;width:506px;height:380px;background:rgba(13,32,59,0.52);border:2px dashed #38BDF8;border-radius:20px;padding:18px 20px;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
        <span style="color:#38BDF8;font-size:16px;font-weight:800;">DC1 · qjh000</span>
        <span class="mono" style="color:#94A3B8;font-size:12px;">172.31.32.2</span>
      </div>
      <div style="display:flex;gap:12px;margin-bottom:12px;">
        <div style="flex:1.4;background:#132B4C;border:1.5px solid #5BE6D0;border-radius:14px;padding:14px;">
          <div style="color:#5BE6D0;font-size:15.5px;font-weight:800;">{t(lang,'Coordinator','分布式协调器')}</div>
          <div class="mono" style="color:#CBD5E1;font-size:11.5px;margin-top:5px;">sqlglot · SQLite Catalog</div>
        </div>
        <div style="flex:0.9;background:#102B36;border:1.5px solid #34D399;border-radius:14px;padding:14px;">
          <div style="color:#34D399;font-size:15.5px;font-weight:800;">Redis 7</div>
          <div class="mono" style="color:#CBD5E1;font-size:11.5px;margin-top:5px;">O(1) Cache</div>
        </div>
      </div>
      <div style="display:flex;gap:12px;margin-bottom:12px;">
        <div style="flex:1;background:#10294F;border:1.5px solid #60A5FA;border-radius:14px;padding:14px;">
          <div style="color:#60A5FA;font-size:15.5px;font-weight:800;">DBMS1 Primary</div>
          <div style="color:#E2E8F0;font-size:12.5px;margin-top:6px;">{t(lang,'Beijing + Sci ×2 + Daily','北京 + 科学×2 + 日榜')}</div>
        </div>
        <div style="flex:1;background:#262317;border:1.5px solid #FBBF24;border-radius:14px;padding:14px;">
          <div style="color:#FBBF24;font-size:15.5px;font-weight:800;">DBMS2 Standby</div>
          <div style="color:#34D399;font-size:12.5px;font-weight:700;margin-top:6px;">GTID Lag: 0s</div>
        </div>
      </div>
      <div style="background:#0F2933;border:1.5px solid #2DD4BF;border-radius:14px;padding:14px 16px;display:flex;justify-content:space-between;align-items:center;margin-top:16px;">
        <div>
          <div style="color:#2DD4BF;font-size:15px;font-weight:800;">HDFS NameNode + DN1</div>
          <div style="color:#CBD5E1;font-size:12px;margin-top:3px;">30,496 {t(lang,'blocks · 15.57 GiB','块 · 15.57 GiB')}</div>
        </div>
        <span class="mono" style="background:rgba(45,212,191,0.16);color:#5EEAD4;font-size:11.5px;font-weight:800;padding:4px 10px;border-radius:8px;">RF = 2</span>
      </div>
    </div>

    <!-- DC2 Host 2 -->
    <div style="position:absolute;left:648px;top:76px;width:506px;height:380px;background:rgba(13,32,59,0.52);border:2px dashed #5BE6D0;border-radius:20px;padding:18px 20px;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
        <span style="color:#5BE6D0;font-size:16px;font-weight:800;">DC2 · qjh002</span>
        <span class="mono" style="color:#94A3B8;font-size:12px;">172.31.35.36</span>
      </div>
      <div style="display:flex;gap:12px;margin-bottom:12px;">
        <div style="flex:1;background:#0F2C38;border:1.5px solid #5BE6D0;border-radius:14px;padding:14px;">
          <div style="color:#5BE6D0;font-size:15.5px;font-weight:800;">DBMS2 Primary</div>
          <div style="color:#E2E8F0;font-size:12.5px;margin-top:6px;">{t(lang,'HK + Sci/Tech + Wk/Mo','香港 + 科/技 + 周月榜')}</div>
        </div>
        <div style="flex:1;background:#262317;border:1.5px solid #FBBF24;border-radius:14px;padding:14px;">
          <div style="color:#FBBF24;font-size:15.5px;font-weight:800;">DBMS1 Standby</div>
          <div style="color:#34D399;font-size:12.5px;font-weight:700;margin-top:6px;">GTID Lag: 0s</div>
        </div>
      </div>
      <div style="background:#211938;border:1.5px solid #A78BFA;border-radius:14px;padding:14px 16px;display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;height:88px;">
        <div>
          <div style="color:#C4B5FD;font-size:15.5px;font-weight:800;">DBMS3 · {t(lang,'Elastic Node','弹性扩展节点')}</div>
          <div style="color:#E2E8F0;font-size:12.5px;margin-top:4px;">{t(lang,'On-demand +DBMS3 / -DBMS3 (11,022 rows)','按需原子扩缩容（11,022 行）')}</div>
        </div>
        <span class="mono" style="background:rgba(167,139,250,0.18);color:#DDD6FE;font-size:11.5px;font-weight:800;padding:4px 10px;border-radius:8px;">XA</span>
      </div>
      <div style="background:#0F2933;border:1.5px solid #2DD4BF;border-radius:14px;padding:14px 16px;display:flex;justify-content:space-between;align-items:center;margin-top:16px;">
        <div>
          <div style="color:#2DD4BF;font-size:15px;font-weight:800;">HDFS DataNode 2</div>
          <div style="color:#CBD5E1;font-size:12px;margin-top:3px;">30,496 {t(lang,'blocks · 31.53 GiB total','块 · 双机共 31.53 GiB')}</div>
        </div>
        <span class="mono" style="background:rgba(45,212,191,0.16);color:#5EEAD4;font-size:11.5px;font-weight:800;padding:4px 10px;border-radius:8px;">100%</span>
      </div>
    </div>

    <!-- Clean Cross-Host Connectors -->
    <svg width="1164" height="470" viewBox="0 0 1164 470" style="position:absolute;inset:0;pointer-events:none;">
      <defs>
        <marker id="cR" markerWidth="9" markerHeight="9" refX="7" refY="3.5" orient="auto"><path d="M0,0 L8,3.5 L0,7 Z" fill="#38BDF8"/></marker>
        <marker id="cL" markerWidth="9" markerHeight="9" refX="1" refY="3.5" orient="auto"><path d="M8,0 L0,3.5 L8,7 Z" fill="#38BDF8"/></marker>
        <marker id="gR" markerWidth="9" markerHeight="9" refX="7" refY="3.5" orient="auto"><path d="M0,0 L8,3.5 L0,7 Z" fill="#FBBF24"/></marker>
        <marker id="gL" markerWidth="9" markerHeight="9" refX="1" refY="3.5" orient="auto"><path d="M8,0 L0,3.5 L8,7 Z" fill="#FBBF24"/></marker>
        <marker id="tR" markerWidth="9" markerHeight="9" refX="7" refY="3.5" orient="auto"><path d="M0,0 L8,3.5 L0,7 Z" fill="#2DD4BF"/></marker>
        <marker id="tL" markerWidth="9" markerHeight="9" refX="1" refY="3.5" orient="auto"><path d="M8,0 L0,3.5 L8,7 Z" fill="#2DD4BF"/></marker>
      </defs>
      <path d="M400,50 L400,72 L240,72 L240,122" stroke="#5BE6D0" stroke-width="2.4" fill="none" marker-end="url(#tR)"/>
      <line x1="518" y1="168" x2="644" y2="168" stroke="#38BDF8" stroke-width="3" marker-start="url(#cL)" marker-end="url(#cR)"/>
      <rect x="530" y="135" width="104" height="26" rx="8" fill="#0B2240" stroke="#38BDF8" stroke-width="1.2"/>
      <text x="582" y="152" text-anchor="middle" font-size="11.5" font-weight="800" fill="#7DD3FC">SQL / XA 2PC</text>

      <line x1="518" y1="274" x2="644" y2="274" stroke="#FBBF24" stroke-width="3" stroke-dasharray="7,5" marker-start="url(#gL)" marker-end="url(#gR)"/>
      <rect x="530" y="241" width="104" height="26" rx="8" fill="#292111" stroke="#FBBF24" stroke-width="1.2"/>
      <text x="582" y="258" text-anchor="middle" font-size="11.5" font-weight="800" fill="#FDE68A">{t(lang,'Cross GTID','交叉热备')}</text>

      <line x1="518" y1="406" x2="644" y2="406" stroke="#2DD4BF" stroke-width="3" marker-start="url(#tL)" marker-end="url(#tR)"/>
      <rect x="530" y="373" width="104" height="26" rx="8" fill="#0C2930" stroke="#2DD4BF" stroke-width="1.2"/>
      <text x="582" y="390" text-anchor="middle" font-size="11.5" font-weight="800" fill="#5EEAD4">HDFS RF=2</text>
    </svg>
    """


def build_s04(lang):
    """Slide 4: Pure Visual 5-Table Placement Map — zero prose paragraph (1164 x 476, light #F7F9FC)."""
    return f"""
    <!-- Column Headers -->
    <div style="position:absolute;left:10px;top:6px;width:544px;height:48px;background:#1E3A8A;border-radius:14px;display:flex;align-items:center;justify-content:space-between;padding:0 22px;color:#FFF;">
      <span style="font-size:17px;font-weight:800;">DBMS1 · {t(lang,'Beijing (DC1)','北京节点（DC1）')}</span>
      <span class="mono" style="font-size:13px;color:#BFDBFE;">580,779</span>
    </div>
    <div style="position:absolute;left:610px;top:6px;width:544px;height:48px;background:#006D68;border-radius:14px;display:flex;align-items:center;justify-content:space-between;padding:0 22px;color:#FFF;">
      <span style="font-size:17px;font-weight:800;">DBMS2 · {t(lang,'Hong Kong (DC2)','香港节点（DC2）')}</span>
      <span class="mono" style="font-size:13px;color:#99F6E4;">458,360</span>
    </div>

    <!-- Tier 1: Region Co-Location -->
    <div style="position:absolute;left:10px;top:70px;width:544px;height:112px;background:#FFFFFF;border:2px solid #BFDBFE;border-radius:16px;padding:14px 18px;">
      <div style="font-size:11.5px;font-weight:800;color:#1D4ED8;letter-spacing:0.6px;margin-bottom:10px;">{t(lang,'BY REGION · DERIVED CO-LOCATION','按地区 · 派生同地')}</div>
      <div style="display:flex;align-items:center;gap:14px;">
        <div style="flex:1;background:#EFF6FF;border:1.5px solid #93C5FD;border-radius:12px;padding:10px 14px;">
          <div style="font-size:16px;font-weight:800;color:#1E3A8A;">User</div>
          <div class="mono" style="font-size:13px;color:#334155;">5,957</div>
        </div>
        <div style="color:#1D4ED8;font-size:18px;font-weight:900;">━━▶</div>
        <div style="flex:1.15;background:#EFF6FF;border:1.5px solid #93C5FD;border-radius:12px;padding:10px 14px;">
          <div style="font-size:16px;font-weight:800;color:#1E3A8A;">Read</div>
          <div class="mono" style="font-size:13px;color:#334155;">565,705</div>
        </div>
      </div>
    </div>

    <div style="position:absolute;left:610px;top:70px;width:544px;height:112px;background:#FFFFFF;border:2px solid #99F6E4;border-radius:16px;padding:14px 18px;">
      <div style="font-size:11.5px;font-weight:800;color:#006D68;letter-spacing:0.6px;margin-bottom:10px;">{t(lang,'BY REGION · DERIVED CO-LOCATION','按地区 · 派生同地')}</div>
      <div style="display:flex;align-items:center;gap:14px;">
        <div style="flex:1;background:#F0FDFA;border:1.5px solid #5EEAD4;border-radius:12px;padding:10px 14px;">
          <div style="font-size:16px;font-weight:800;color:#0F514E;">User</div>
          <div class="mono" style="font-size:13px;color:#334155;">4,043</div>
        </div>
        <div style="color:#006D68;font-size:18px;font-weight:900;">━━▶</div>
        <div style="flex:1.15;background:#F0FDFA;border:1.5px solid #5EEAD4;border-radius:12px;padding:10px 14px;">
          <div style="font-size:16px;font-weight:800;color:#0F514E;">Read</div>
          <div class="mono" style="font-size:13px;color:#334155;">434,295</div>
        </div>
      </div>
    </div>

    <!-- Tier 2: Replicated Science Bridge + Tech -->
    <div style="position:absolute;left:10px;top:198px;width:1144px;height:178px;background:#FFFFFF;border:2.5px solid #10B981;border-radius:18px;padding:16px 20px;box-shadow:0 8px 24px rgba(16,185,129,0.09);">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
        <span style="font-size:12.5px;font-weight:800;color:#047857;letter-spacing:0.5px;">{t(lang,'BY CATEGORY · SCIENCE DUAL REPLICA (×2)','按类别 · 科学类双站点副本（×2）')}</span>
        <span style="background:#D1FAE5;color:#065F46;font-size:12px;font-weight:800;padding:4px 12px;border-radius:99px;">{t(lang,'UNLOCKS LOCAL 3-WAY JOIN ON BOTH SITES','两端本地直接三表连接')}</span>
      </div>
      <div style="display:flex;align-items:center;gap:14px;">
        <div style="width:454px;background:#ECFDF5;border:1.5px solid #34D399;border-radius:12px;padding:12px 16px;display:flex;justify-content:space-between;align-items:center;">
          <div>
            <div style="font-size:16px;font-weight:800;color:#065F46;">Article + Be-Read (Science)</div>
            <div class="mono" style="font-size:12.5px;color:#047857;margin-top:2px;">4,500 + 4,500</div>
          </div>
          <span style="background:#059669;color:#FFF;font-size:13px;font-weight:800;padding:4px 10px;border-radius:8px;">×2</span>
        </div>
        <div style="flex:1;text-align:center;">
          <div style="font-size:14px;font-weight:900;color:#047857;">◀━━ XA 2PC ━━▶</div>
        </div>
        <div style="width:454px;background:#ECFDF5;border:1.5px solid #34D399;border-radius:12px;padding:12px 16px;display:flex;justify-content:space-between;align-items:center;">
          <div>
            <div style="font-size:16px;font-weight:800;color:#065F46;">Article + Be-Read (Science)</div>
            <div class="mono" style="font-size:12.5px;color:#047857;margin-top:2px;">4,500 + 4,500</div>
          </div>
          <span style="background:#059669;color:#FFF;font-size:13px;font-weight:800;padding:4px 10px;border-radius:8px;">×2</span>
        </div>
      </div>
      <div style="display:flex;align-items:center;margin-top:12px;">
        <div style="width:454px;height:46px;border:1.5px dashed #CBD5E1;border-radius:10px;display:flex;align-items:center;justify-content:center;color:#94A3B8;font-size:13px;">—</div>
        <div style="flex:1;"></div>
        <div style="width:454px;height:46px;background:#F5F3FF;border:1.5px solid #C4B5FD;border-radius:10px;padding:0 16px;display:flex;justify-content:space-between;align-items:center;">
          <span style="font-size:15px;font-weight:800;color:#5B21B6;">Article + Be-Read (Tech) · 5,500</span>
          <span style="background:#EDE9FE;color:#5B21B6;font-size:11.5px;font-weight:800;padding:3px 10px;border-radius:99px;">→ DBMS3</span>
        </div>
      </div>
    </div>

    <!-- Tier 3: Temporal Granularity -->
    <div style="position:absolute;left:10px;top:392px;width:544px;height:74px;background:#FFFBEB;border:2px solid #FCD34D;border-radius:14px;padding:0 22px;display:flex;justify-content:space-between;align-items:center;">
      <div style="font-size:16.5px;font-weight:800;color:#78350F;">Popular-Rank · {t(lang,'Daily (117)','日榜（117 期）')}</div>
      <span class="mono" style="background:#FEF3C7;color:#92400E;font-size:13px;font-weight:800;padding:5px 12px;border-radius:8px;">DBMS1</span>
    </div>
    <div style="position:absolute;left:610px;top:392px;width:544px;height:74px;background:#FFFBEB;border:2px solid #FCD34D;border-radius:14px;padding:0 22px;display:flex;justify-content:space-between;align-items:center;">
      <div style="font-size:16.5px;font-weight:800;color:#78350F;">Popular-Rank · {t(lang,'Weekly (17) · Monthly (5)','周榜（17）· 月榜（5）')}</div>
      <span class="mono" style="background:#FEF3C7;color:#92400E;font-size:13px;font-weight:800;padding:5px 12px;border-radius:8px;">DBMS2</span>
    </div>
    """


def build_s05(lang):
    """Slide 5: Clean Proportional Split Bars (1164 x 288, light #F7F9FC)."""
    return f"""
    <div style="position:absolute;inset:6px;background:#FFFFFF;border:1.5px solid #DDE5EE;border-radius:18px;padding:22px 28px;display:flex;flex-direction:column;justify-content:space-between;box-shadow:0 8px 24px rgba(11,28,52,0.05);">
      <div>
        <div style="display:flex;justify-content:space-between;margin-bottom:7px;">
          <span style="font-size:16px;font-weight:800;color:#0B1C34;">User</span>
          <span class="mono" style="font-size:13px;color:#0F766E;font-weight:800;">5,957 + 4,043 = 10,000</span>
        </div>
        <div style="height:34px;border-radius:10px;overflow:hidden;display:flex;font-size:13px;font-weight:800;color:#FFF;">
          <div style="width:59.57%;background:#1D4ED8;display:flex;align-items:center;padding-left:14px;">DBMS1 · Beijing (59.6%)</div>
          <div style="width:40.43%;background:#006D68;display:flex;align-items:center;padding-left:14px;">DBMS2 · Hong Kong (40.4%)</div>
        </div>
      </div>

      <div>
        <div style="display:flex;justify-content:space-between;margin-bottom:7px;">
          <span style="font-size:16px;font-weight:800;color:#0B1C34;">Read</span>
          <span class="mono" style="font-size:13px;color:#0F766E;font-weight:800;">User ⋈ Read = 1,000,000</span>
        </div>
        <div style="height:34px;border-radius:10px;overflow:hidden;display:flex;font-size:13px;font-weight:800;color:#FFF;">
          <div style="width:56.57%;background:#2563EB;display:flex;align-items:center;padding-left:14px;">DBMS1 · 565,705 (56.6%)</div>
          <div style="width:43.43%;background:#0D9488;display:flex;align-items:center;padding-left:14px;">DBMS2 · 434,295 (43.4%)</div>
        </div>
      </div>

      <div>
        <div style="display:flex;justify-content:space-between;margin-bottom:7px;">
          <span style="font-size:16px;font-weight:800;color:#0B1C34;">Article & Be-Read</span>
          <span class="mono" style="font-size:13px;color:#047857;font-weight:800;">14,500 physical → 10,000 logical</span>
        </div>
        <div style="height:34px;border-radius:10px;overflow:hidden;display:flex;font-size:13px;font-weight:800;color:#FFF;">
          <div style="width:31.03%;background:#059669;display:flex;align-items:center;padding-left:14px;">DBMS1 Sci ×2 (4,500)</div>
          <div style="width:31.03%;background:#10B981;border-left:2px solid #FFF;display:flex;align-items:center;padding-left:14px;">DBMS2 Sci ×2 (4,500)</div>
          <div style="width:37.94%;background:#7C3AED;border-left:2px solid #FFF;display:flex;align-items:center;padding-left:14px;">DBMS2 Tech (5,500)</div>
        </div>
      </div>
    </div>
    """


def build_s07_mini(lang):
    """Slide 7 Mini Visual: Log Latency Bar + Row Transfer Comparison (414 x 210, light #F7F9FC)."""
    return f"""
    <div style="position:absolute;inset:2px;background:#FFFFFF;border:1.5px solid #DDE5EE;border-radius:16px;padding:16px 18px;display:flex;flex-direction:column;justify-content:space-between;">
      <div style="font-size:12px;font-weight:800;color:#475569;letter-spacing:0.5px;">{t(lang,'PAIRED Q4 · LOG LATENCY (REDIS OFF)','Q4 公平对照 · 对数延迟（关闭 Redis）')}</div>
      <!-- Hybrid bar -->
      <div>
        <div style="display:flex;justify-content:space-between;font-size:12px;font-weight:800;margin-bottom:5px;">
          <span style="color:#991B1B;">{t(lang,'Hybrid (~259K rows → Python)','混合方案（~259K 行回传）')}</span>
          <span class="mono" style="color:#DC2626;">7.40 s</span>
        </div>
        <div style="height:18px;background:#FEE2E2;border-radius:9px;overflow:hidden;">
          <div style="width:96%;height:100%;background:linear-gradient(90deg,#EF4444,#DC2626);border-radius:9px;"></div>
        </div>
      </div>
      <!-- Local bar -->
      <div>
        <div style="display:flex;justify-content:space-between;font-size:12px;font-weight:800;margin-bottom:5px;">
          <span style="color:#065F46;">{t(lang,'Local 3-Way (≤20 rows/site)','本地三表（≤20 行/站）')}</span>
          <span class="mono" style="color:#059669;">7.18 ms</span>
        </div>
        <div style="height:18px;background:#D1FAE5;border-radius:9px;overflow:hidden;">
          <div style="width:18%;height:100%;background:linear-gradient(90deg,#10B981,#006D68);border-radius:9px;"></div>
        </div>
      </div>
      <div style="display:flex;justify-content:space-between;padding-top:6px;border-top:1px solid #EEF2F6;font-size:11.5px;color:#475569;font-weight:700;">
        <span>sqlglot AST</span>
        <span>·</span>
        <span>2-Phase Agg</span>
        <span>·</span>
        <span style="color:#1D4ED8;">Redis O(1)</span>
      </div>
    </div>
    """


def build_s08_mini(lang):
    """Slide 8 Mini Visual: Clean 3-Step MySQL XA 2PC Flow Graphic (414 x 252, light #F7F9FC)."""
    return f"""
    <div style="position:absolute;inset:2px;background:#FFFFFF;border:1.5px solid #DDE5EE;border-radius:16px;padding:15px 16px;display:flex;flex-direction:column;justify-content:space-between;">
      <div style="display:flex;align-items:center;gap:12px;background:#EFF6FF;border:1.5px solid #93C5FD;border-radius:11px;padding:10px 12px;">
        <div style="width:28px;height:28px;border-radius:50%;background:#1D4ED8;color:#FFF;font-weight:800;font-size:13px;display:flex;align-items:center;justify-content:center;flex-shrink:0;">1</div>
        <div>
          <div style="font-size:13.5px;font-weight:800;color:#1E3A8A;">XA PREPARE (DBMS1 & DBMS2)</div>
          <div class="mono" style="font-size:10.5px;color:#475569;">OperationGate · ddb_xa_receipt</div>
        </div>
      </div>
      <div style="text-align:center;color:#64748B;font-size:11px;line-height:0.6;">▼</div>
      <div style="display:flex;align-items:center;gap:12px;background:#FFFBEB;border:2px solid #F59E0B;border-radius:11px;padding:10px 12px;">
        <div style="width:28px;height:28px;border-radius:50%;background:#D97706;color:#FFF;font-weight:800;font-size:13px;display:flex;align-items:center;justify-content:center;flex-shrink:0;">2</div>
        <div>
          <div style="font-size:13.5px;font-weight:800;color:#92400E;">{t(lang,'SQLite Commit Decision','SQLite 持久化提交决策')}</div>
          <div class="mono" style="font-size:10.5px;color:#78350F;">synchronous=FULL · @@server_uuid</div>
        </div>
      </div>
      <div style="text-align:center;color:#64748B;font-size:11px;line-height:0.6;">▼</div>
      <div style="display:flex;align-items:center;gap:12px;background:#ECFDF5;border:1.5px solid #34D399;border-radius:11px;padding:10px 12px;">
        <div style="width:28px;height:28px;border-radius:50%;background:#059669;color:#FFF;font-weight:800;font-size:13px;display:flex;align-items:center;justify-content:center;flex-shrink:0;">3</div>
        <div>
          <div style="font-size:13.5px;font-weight:800;color:#065F46;">XA COMMIT + {t(lang,'Cache Bump','缓存失效')}</div>
          <div class="mono" style="font-size:10.5px;color:#047857;">flush=1 · sync_binlog=1</div>
        </div>
      </div>
    </div>
    """


def build_s09_mini(lang):
    """Slide 9 Mini Visual: Stacked 30,496 Corpus Bar + RF=2 Flow (414 x 216, dark #061427)."""
    return f"""
    <div style="position:absolute;inset:2px;background:#0D203B;border:1.5px solid #264873;border-radius:16px;padding:16px 18px;display:flex;flex-direction:column;justify-content:space-between;color:#F8FAFC;">
      <div>
        <div style="display:flex;justify-content:space-between;font-size:11.5px;font-weight:800;color:#5BE6D0;margin-bottom:8px;">
          <span>{t(lang,'SHA-256 VERIFIED','SHA-256 全量核验')}</span>
          <span style="color:#34D399;">0 {t(lang,'FAILURES','失败')}</span>
        </div>
        <div style="height:26px;border-radius:8px;overflow:hidden;display:flex;font-size:11px;font-weight:800;">
          <div style="width:65.5%;background:#38BDF8;color:#061427;display:flex;align-items:center;justify-content:center;">19,987 .jpg</div>
          <div style="width:32.8%;background:#5BE6D0;color:#061427;border-left:2px solid #061427;display:flex;align-items:center;justify-content:center;">10K .txt</div>
          <div style="width:1.7%;min-width:14px;background:#FBBF24;border-left:2px solid #061427;"></div>
        </div>
        <div style="display:flex;justify-content:space-between;margin-top:6px;font-size:11px;color:#CBD5E1;">
          <span><span style="color:#38BDF8;">■</span> .jpg</span>
          <span><span style="color:#5BE6D0;">■</span> .txt</span>
          <span><span style="color:#FBBF24;">■</span> 509 .flv</span>
        </div>
      </div>
      <div style="display:flex;gap:8px;">
        <div style="flex:1;background:#081629;border:1.5px solid #2DD4BF;border-radius:10px;padding:8px 10px;text-align:center;">
          <div style="font-size:11px;color:#94A3B8;font-weight:700;">{t(lang,'LOGICAL','逻辑总量')}</div>
          <div class="mono" style="font-size:14px;color:#F8FAFC;font-weight:800;margin-top:2px;">15.57 GiB</div>
        </div>
        <div style="display:flex;align-items:center;color:#5BE6D0;font-weight:900;font-size:13px;">RF=2 ▶</div>
        <div style="flex:1;background:#081629;border:1.5px solid #FBBF24;border-radius:10px;padding:8px 10px;text-align:center;">
          <div style="font-size:11px;color:#94A3B8;font-weight:700;">{t(lang,'PHYSICAL','双机物理')}</div>
          <div class="mono" style="font-size:14px;color:#FBBF24;font-weight:800;margin-top:2px;">31.53 GiB</div>
        </div>
      </div>
      <div style="text-align:center;font-size:11px;color:#CBD5E1;font-weight:700;">
        WebHDFS Proxy · Faststart MP4 HTTP 206
      </div>
    </div>
    """


def build_s10_mini(lang):
    """Slide 10 Mini Visual: Clean Vertical Real-Outage Timeline (414 x 252, light #F7F9FC)."""
    items = [
        ("#DC2626", "docker stop", t(lang, "DBMS1 killed on qjh000", "外部停止 qjh000 主库")),
        ("#D97706", "1.54 s", t(lang, "2 missed heartbeats", "两次心跳失联触发")),
        ("#006D68", "+24.83 ms", t(lang, "XA RECOVER → Promote qjh002", "XA 检查 → qjh002 升主")),
        ("#059669", "2.21 s", t(lang, "5,957 Beijing users verified", "5,957 北京用户读通")),
        ("#1D4ED8", "1.19 s", t(lang, "GTID_SUBSET fenced failback", "GTID 安全回切恢复")),
    ]
    rows = []
    for col, ts, label in items:
        rows.append(f"""
        <div style="display:flex;align-items:center;gap:10px;">
          <div style="width:12px;height:12px;border-radius:50%;background:{col};flex-shrink:0;"></div>
          <span class="mono" style="width:82px;font-size:12px;font-weight:800;color:{col};flex-shrink:0;">{ts}</span>
          <span style="font-size:12.5px;font-weight:700;color:#0B1C34;">{label}</span>
        </div>""")
    return f"""
    <div style="position:absolute;inset:2px;background:#FFFFFF;border:1.5px solid #DDE5EE;border-radius:16px;padding:16px 18px;display:flex;flex-direction:column;justify-content:space-between;position:relative;">
      <div style="position:absolute;left:23px;top:28px;bottom:56px;width:2px;background:#E2E8F0;"></div>
      <div style="display:flex;flex-direction:column;justify-content:space-between;flex:1;position:relative;z-index:1;">
        {"".join(rows)}
      </div>
      <div style="margin-top:10px;padding-top:8px;border-top:1px solid #EEF2F6;font-size:11px;color:#B45309;font-weight:700;">
        {t(lang,'Async GTID trade-off · Video shows UI sim (28.1 ms)','异步 GTID 权衡 · 视频展示界面模拟（28.1 ms）')}
      </div>
    </div>
    """


def build_s11_mini(lang):
    """Slide 11 Mini Visual: Dual Migration Graphic (+DBMS3/-DBMS3 + Cross-DC) (414 x 192, light #F7F9FC)."""
    return f"""
    <div style="position:absolute;inset:2px;background:#FFFFFF;border:1.5px solid #DDE5EE;border-radius:16px;padding:14px 16px;display:flex;flex-direction:column;justify-content:space-between;">
      <!-- Elastic Scaling -->
      <div style="background:#FAF5FF;border:1.5px solid #C4B5FD;border-radius:11px;padding:10px 12px;">
        <div style="font-size:11px;font-weight:800;color:#6D28D9;margin-bottom:5px;">{t(lang,'A2 · A3 · ELASTIC NODE (qjh002)','A2 · A3 · 弹性节点（qjh002）')}</div>
        <div style="display:flex;align-items:center;justify-content:space-between;font-size:13px;font-weight:800;">
          <span style="color:#006D68;">DBMS2</span>
          <span style="color:#7C3AED;">◀━ 4 frags · 11,022 ━▶</span>
          <span style="color:#7C3AED;">DBMS3</span>
        </div>
        <div style="font-size:11px;color:#4C1D95;margin-top:4px;">{t(lang,'SQLite catalog survives restart (COUNT=10,000)','SQLite 目录重启恢复（COUNT=10,000）')}</div>
      </div>
      <!-- Cross-DC -->
      <div style="background:#EFF6FF;border:1.5px solid #93C5FD;border-radius:11px;padding:10px 12px;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:5px;">
          <span style="font-size:11px;font-weight:800;color:#1D4ED8;">{t(lang,'A4 · CROSS-DC MOVE','A4 · 跨主机迁移')}</span>
          <span class="mono" style="background:#1D4ED8;color:#FFF;font-size:11.5px;font-weight:800;padding:1px 8px;border-radius:99px;">49.0 ms</span>
        </div>
        <div style="display:flex;align-items:center;justify-content:space-between;font-size:13px;font-weight:800;">
          <span style="color:#1E3A8A;">DC1 qjh000</span>
          <span style="color:#1D4ED8;">━━ XA 2PC ━━▶</span>
          <span style="color:#006D68;">DC2 qjh002</span>
        </div>
        <div class="mono" style="font-size:10.5px;color:#334155;margin-top:4px;">UPDATE user.region → User + Read</div>
      </div>
    </div>
    """


def main():
    langs = sys.argv[1:] or ["EN", "ZH"]
    tmp_dir = Path("/tmp/ddb_v4_diagrams_html")
    specs = [
        ("diag_s02.png", build_s02, 1164, 470, "#F7F9FC"),
        ("diag_s03.png", build_s03, 1164, 470, "#061427"),
        ("diag_s04.png", build_s04, 1164, 476, "#F7F9FC"),
        ("diag_s05.png", build_s05, 1164, 288, "#F7F9FC"),
        ("diag_s07_mini.png", build_s07_mini, 414, 210, "#F7F9FC"),
        ("diag_s08_mini.png", build_s08_mini, 414, 252, "#F7F9FC"),
        ("diag_s09_mini.png", build_s09_mini, 414, 216, "#061427"),
        ("diag_s10_mini.png", build_s10_mini, 414, 252, "#F7F9FC"),
        ("diag_s11_mini.png", build_s11_mini, 414, 192, "#F7F9FC"),
    ]
    for lang in langs:
        out_dir = OUT_BASE / lang.lower()
        for fname, fn, w, h, bg in specs:
            render_html(fn(lang), w, h, bg, out_dir / fname, tmp_dir / lang.lower())
        print(f"Rendered {len(specs)} v4 minimal diagrams -> {out_dir}")


if __name__ == "__main__":
    main()
