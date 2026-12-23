#!/usr/bin/env python3
"""Build v4 visual-first, minimal-text, live-GIF-powered 9-minute DDBS defense decks & guides.

Outputs:
  - DDB_Defense_EN.pptx & DDB_Defense_ZH.pptx (minimal Keynote visuals + 6 live looping GIFs + native embedded MP4)
  - DEFENSE_PRESENTER_GUIDE_EN.md / .pdf
  - DEFENSE_PRESENTER_GUIDE_ZH.md / .pdf
  - SCRIPT_LIAM.pdf & SCRIPT_PABLO.pdf
"""
import html as html_lib
import subprocess
import os
import tempfile
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import defense_content as dc  # noqa: E402

ASSETS_V3 = ROOT / "slides_assets" / "v3"
ASSETS_V4 = ROOT / "slides_assets" / "v4"
GIFS = ASSETS_V4 / "gifs"
MOVIE = ROOT / "demo_walkthrough_en.mp4"
CHROME = os.environ.get("CHROME") or (
    str(Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Google/Chrome/Application/chrome.exe")
    if sys.platform == "win32" else "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)

# Signature palette (explicit RGB on every run — zero implicit theme defaults)
C_DARK_BG = RGBColor(0x06, 0x14, 0x27)
C_DARK_CARD = RGBColor(0x0D, 0x20, 0x3B)
C_DARK_BDR = RGBColor(0x26, 0x48, 0x73)
C_LIGHT_BG = RGBColor(0xF7, 0xF9, 0xFC)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_NAVY = RGBColor(0x0B, 0x1C, 0x34)
C_SLATE = RGBColor(0x47, 0x55, 0x69)
C_SLATE_LT = RGBColor(0x94, 0xA3, 0xB8)
C_SLATE_DK = RGBColor(0xCB, 0xD5, 0xE1)
C_BDR_LT = RGBColor(0xDD, 0xE5, 0xEE)

C_TEAL = RGBColor(0x00, 0x6D, 0x68)
C_TEAL_BG = RGBColor(0xE6, 0xF5, 0xF3)
C_TEAL_BDR = RGBColor(0x5E, 0xEA, 0xD4)
C_CYAN = RGBColor(0x5B, 0xE6, 0xD0)
C_SKY = RGBColor(0x38, 0xBD, 0xF8)
C_BLUE = RGBColor(0x1D, 0x4E, 0xD8)
C_BLUE_BG = RGBColor(0xEF, 0xF6, 0xFF)
C_BLUE_BDR = RGBColor(0x93, 0xC5, 0xFD)
C_EMERALD = RGBColor(0x05, 0x96, 0x69)
C_EMERALD_BG = RGBColor(0xEC, 0xFD, 0xF5)
C_EMERALD_BDR = RGBColor(0x6E, 0xE7, 0xB7)
C_AMBER = RGBColor(0xB4, 0x53, 0x09)
C_AMBER_LT = RGBColor(0xFB, 0xBF, 0x24)
C_AMBER_BG = RGBColor(0xFF, 0xFB, 0xEB)
C_AMBER_BDR = RGBColor(0xFC, 0xD3, 0x4D)
C_CORAL = RGBColor(0xDC, 0x26, 0x26)
C_CORAL_BG = RGBColor(0xFE, 0xF2, 0xF2)
C_CORAL_BDR = RGBColor(0xFC, 0xA5, 0xA5)
C_VIOLET = RGBColor(0x7C, 0x3A, 0xED)
C_VIOLET_LT = RGBColor(0xC4, 0xB5, 0xFD)
C_VIOLET_BG = RGBColor(0xF5, 0xF3, 0xFF)
C_VIOLET_BDR = RGBColor(0xC4, 0xB5, 0xFD)


def tr(lang, en, zh):
    return en if lang == "EN" else zh


def set_bg(slide, color: RGBColor):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill=None, border=None, border_pt=1.0, rounded=False, radius=0.08):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        try:
            sh.adjustments[0] = radius
        except Exception:
            pass
    if fill is not None:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    else:
        sh.fill.background()
    if border is not None:
        sh.line.color.rgb = border
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def add_oval(slide, x, y, d, fill):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def add_text(
    slide, x, y, w, h, text, size=14, color=C_NAVY, bold=False,
    align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, font_name="Helvetica Neue",
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = tf.margin_right = Inches(0.03)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    r.font.name = font_name
    return tb


def add_kpi(
    slide, x, y, w, h, hero, label, sub="",
    fill=C_WHITE, border=C_BDR_LT, accent=C_TEAL,
    label_col=C_NAVY, sub_col=C_SLATE,
    hero_sz=30, label_sz=12.5, sub_sz=10.5, font_name="Helvetica Neue",
):
    add_rect(slide, x, y, w, h, fill=fill, border=border, border_pt=1.25, rounded=True, radius=0.11)
    add_rect(slide, x + 0.025, y + 0.10, 0.065, h - 0.20, fill=accent, rounded=True, radius=0.4)
    tb = slide.shapes.add_textbox(Inches(x + 0.19), Inches(y + 0.06), Inches(w - 0.28), Inches(h - 0.12))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.02)

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(1.5)
    r0 = p0.add_run()
    r0.text = hero
    r0.font.size = Pt(hero_sz)
    r0.font.bold = True
    r0.font.color.rgb = accent
    r0.font.name = font_name

    p1 = tf.add_paragraph()
    p1.space_after = Pt(1)
    r1 = p1.add_run()
    r1.text = label
    r1.font.size = Pt(label_sz)
    r1.font.bold = True
    r1.font.color.rgb = label_col
    r1.font.name = font_name

    if sub:
        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = sub
        r2.font.size = Pt(sub_sz)
        r2.font.color.rgb = sub_col
        r2.font.name = font_name


def add_live_gif_frame(slide, gif_path: Path, caption: str, dark: bool, font_name="Helvetica Neue"):
    """Place a large sleek macOS-style dark showcase frame holding a looping 16:9 live system GIF."""
    # Outer bezel: x=0.58, y=1.42, w=7.96, h=4.96
    # Header bar: h=0.38 -> GIF image: x=0.66, y=1.84, w=7.80, h=4.39 (exact 16:9!)
    frame_bg = RGBColor(0x0B, 0x16, 0x2B)
    frame_bdr = C_CYAN if dark else RGBColor(0x1E, 0x3A, 0x5F)
    add_rect(slide, 0.58, 1.44, 7.96, 4.92, fill=frame_bg, border=frame_bdr, border_pt=1.5, rounded=True, radius=0.03)
    # macOS traffic dots
    add_oval(slide, 0.78, 1.59, 0.11, RGBColor(0xEF, 0x44, 0x44))
    add_oval(slide, 0.96, 1.59, 0.11, RGBColor(0xF5, 0x9E, 0x0B))
    add_oval(slide, 1.14, 1.59, 0.11, RGBColor(0x10, 0xB9, 0x81))
    # Caption in top bar
    add_text(slide, 1.40, 1.53, 5.10, 0.24, caption, size=10.5, color=C_SLATE_DK, bold=True, valign=MSO_ANCHOR.MIDDLE, font_name=font_name)
    # LIVE badge pill on right of window header
    live = add_rect(slide, 7.22, 1.52, 1.16, 0.24, fill=RGBColor(0x06, 0x4E, 0x3B), border=RGBColor(0x10, 0xB9, 0x81), border_pt=0.8, rounded=True, radius=0.45)
    tf = live.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "● LIVE DEMO"
    r.font.size = Pt(8.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x6E, 0xE7, 0xB7)
    r.font.name = "Helvetica Neue"

    # Embedded animated GIF (plays automatically on loop in PowerPoint Slide Show!)
    slide.shapes.add_picture(str(gif_path), Inches(0.66), Inches(1.86), width=Inches(7.80), height=Inches(4.39))


def add_minimal_header(slide, meta, lang):
    """Minimal Keynote-style header: Kicker + Clean Bold Title + Slide Number (NO subtitle clutter!)."""
    dark = meta["theme"] == "dark"
    set_bg(slide, C_DARK_BG if dark else C_LIGHT_BG)
    font = "Helvetica Neue" if lang == "EN" else "PingFang SC"

    # Top accent bar
    add_rect(slide, 0, 0, 13.333, 0.055, fill=(C_CYAN if dark else C_TEAL))

    # Minimal kicker
    kicker = meta["kicker_en"] if lang == "EN" else meta["kicker_zh"]
    add_text(slide, 0.58, 0.28, 9.6, 0.26, kicker, size=10.5, color=(C_CYAN if dark else C_TEAL), bold=True, font_name=font)

    # Subtle speaker badge
    badge = meta["badge_en"] if lang == "EN" else meta["badge_zh"]
    sh = add_rect(
        slide, 10.75, 0.24, 2.00, 0.28,
        fill=(RGBColor(0x13, 0x2B, 0x4C) if dark else C_TEAL_BG),
        border=(C_DARK_BDR if dark else C_TEAL_BDR),
        border_pt=1.0, rounded=True, radius=0.45,
    )
    tf = sh.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = badge
    r.font.size = Pt(9.8)
    r.font.bold = True
    r.font.color.rgb = (C_CYAN if dark else C_TEAL)
    r.font.name = font

    # Bold Headline ONLY (no heavy subtitle wall!)
    title = meta["title_en"] if lang == "EN" else meta["title_zh"]
    add_text(slide, 0.58, 0.58, 12.17, 0.58, title, size=28 if lang == "EN" else 26, color=(C_WHITE if dark else C_NAVY), bold=True, font_name=font)

    # Subtle slide number bottom-right only
    add_text(
        slide, 11.65, 7.02, 1.10, 0.28,
        f"{meta['num']:02d} / 12",
        size=10.5, color=(C_SLATE_LT if dark else C_SLATE), bold=True, align=PP_ALIGN.RIGHT, font_name="Helvetica Neue",
    )


def set_notes(slide, lines):
    tf = slide.notes_slide.notes_text_frame
    tf.clear()
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.size = Pt(11)


def embed_native_video_in_pptx(pptx_path: Path, mp4_path: Path):
    """Upgrade Slide 12's poster image to a native PowerPoint offline embedded video (ppaction://media + cMediaNode)."""
    tmp_out = pptx_path.with_suffix(".tmp.pptx")
    P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
    A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
    R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    P14_NS = "http://schemas.microsoft.com/office/powerpoint/2010/main"
    REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
    CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

    ET.register_namespace("p", P_NS)
    ET.register_namespace("a", A_NS)
    ET.register_namespace("r", R_NS)
    ET.register_namespace("p14", P14_NS)

    with ZipFile(pptx_path, "r") as zin:
        ct_xml = ET.fromstring(zin.read("[Content_Types].xml"))
        ET.register_namespace("", CT_NS)
        if not any(el.get("Extension") == "mp4" for el in ct_xml.findall(f"{{{CT_NS}}}Default")):
            ct_xml.insert(0, ET.Element(f"{{{CT_NS}}}Default", {"Extension": "mp4", "ContentType": "video/mp4"}))
        new_ct = ET.tostring(ct_xml, encoding="utf-8", xml_declaration=True)

        rels_xml = ET.fromstring(zin.read("ppt/slides/_rels/slide12.xml.rels"))
        ET.register_namespace("", REL_NS)
        existing_ids = {r.get("Id") for r in rels_xml}
        rid_med = "rIdMedia1" if "rIdMedia1" not in existing_ids else "rIdMedia99"
        rid_vid = "rIdVideo1" if "rIdVideo1" not in existing_ids else "rIdVideo99"
        ET.SubElement(rels_xml, f"{{{REL_NS}}}Relationship", {
            "Id": rid_med, "Type": "http://schemas.microsoft.com/office/2007/relationships/media",
            "Target": "../media/demo_walkthrough_en.mp4",
        })
        ET.SubElement(rels_xml, f"{{{REL_NS}}}Relationship", {
            "Id": rid_vid, "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/video",
            "Target": "../media/demo_walkthrough_en.mp4",
        })
        new_rels = ET.tostring(rels_xml, encoding="utf-8", xml_declaration=True)

        sld_xml = ET.fromstring(zin.read("ppt/slides/slide12.xml"))
        pic = sld_xml.find(f".//{{{P_NS}}}pic")
        nvPicPr = pic.find(f"{{{P_NS}}}nvPicPr")
        cNvPr = nvPicPr.find(f"{{{P_NS}}}cNvPr")
        spid = cNvPr.get("id")
        cNvPr.set("name", "demo_walkthrough_en.mp4")
        cNvPr.set("descr", "Click to play the 146.75-second live two-host demonstration")
        ET.SubElement(cNvPr, f"{{{A_NS}}}hlinkClick", {"action": "ppaction://media"})
        nvPr = nvPicPr.find(f"{{{P_NS}}}nvPr")
        ET.SubElement(nvPr, f"{{{A_NS}}}videoFile", {f"{{{R_NS}}}link": rid_vid})
        extLst = ET.SubElement(nvPr, f"{{{P_NS}}}extLst")
        ext = ET.SubElement(extLst, f"{{{P_NS}}}ext", {"uri": "{DAA4B4D4-6D71-4841-9C94-3DE7FCFB9230}"})
        ET.SubElement(ext, f"{{{P14_NS}}}media", {f"{{{R_NS}}}embed": rid_med})

        timing_str = (
            f'<p:timing xmlns:p="{P_NS}"><p:tnLst><p:par>'
            f'<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">'
            f'<p:childTnLst><p:video><p:cMediaNode vol="80000">'
            f'<p:cTn id="2" fill="hold" display="0"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
            f'</p:cMediaNode></p:video></p:childTnLst></p:cTn>'
            f'</p:par></p:tnLst></p:timing>'
        )
        sld_xml.append(ET.fromstring(timing_str))
        new_sld = ET.tostring(sld_xml, encoding="utf-8", xml_declaration=True)

        with ZipFile(tmp_out, "w", compression=ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "[Content_Types].xml":
                    zout.writestr(item, new_ct)
                elif item.filename == "ppt/slides/_rels/slide12.xml.rels":
                    zout.writestr(item, new_rels)
                elif item.filename == "ppt/slides/slide12.xml":
                    zout.writestr(item, new_sld)
                else:
                    zout.writestr(item, zin.read(item.filename))
            zout.write(mp4_path, "ppt/media/demo_walkthrough_en.mp4", compress_type=ZIP_STORED)

    tmp_out.replace(pptx_path)


def build_deck(lang: str):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    diag_dir = ASSETS_V4 / lang.lower()
    font = "Helvetica Neue" if lang == "EN" else "PingFang SC"

    # ---------------- SLIDE 1: ULTRA-MINIMAL APPLE KEYNOTE COVER ----------------
    s1 = prs.slides.add_slide(blank)
    m1 = dc.MAIN_SLIDES[0]
    set_bg(s1, C_DARK_BG)
    add_rect(s1, 0, 0, 13.333, 0.06, fill=C_CYAN)
    # Dominant 3D dual-server visual (seamless on #061427)
    s1.shapes.add_picture(str(ASSETS_V3 / "cover_servers.png"), Inches(6.48), Inches(0.42), width=Inches(6.60), height=Inches(6.60))

    # ONLY Title + Accent Bar + 2 Authors/IDs + Date — ZERO clutter!
    add_text(
        s1, 0.72, 1.55, 5.75, 2.25,
        m1["title_en"] if lang == "EN" else m1["title_zh"],
        size=40 if lang == "EN" else 36, color=C_WHITE, bold=True, font_name=font,
    )
    add_rect(s1, 0.72, 4.02, 1.35, 0.06, fill=C_CYAN)
    add_text(s1, 0.72, 4.38, 5.60, 0.40, "Ziwei Yuan (Liam)  ·  2026310771", size=16.5, color=C_WHITE, bold=True, font_name="Helvetica Neue")
    add_text(s1, 0.72, 4.82, 5.60, 0.40, "Pablo Biedma  ·  2026380020", size=16.5, color=C_WHITE, bold=True, font_name="Helvetica Neue")
    add_text(
        s1, 0.72, 5.42, 5.60, 0.36,
        tr(lang, "Distributed Database Systems  ·  29 December 2026", "分布式数据库系统  ·  2026 年 12 月 29 日"),
        size=13, color=C_SLATE_LT, font_name=font,
    )
    set_notes(s1, [f"Notes — {m1['speaker']} ({m1['time']})", m1["spoken"], "", f"Sources: {m1['sources']}"])

    # ---------------- SLIDE 2: ICONIC 3-PATH ROUTING (ZERO PROSE) ----------------
    s2 = prs.slides.add_slide(blank)
    m2 = dc.MAIN_SLIDES[1]
    add_minimal_header(s2, m2, lang)
    s2.shapes.add_picture(str(diag_dir / "diag_s02.png"), Inches(0.60), Inches(1.56), width=Inches(12.13), height=Inches(4.90))
    set_notes(s2, [f"Notes — {m2['speaker']} ({m2['time']})", m2["spoken"], "", f"Sources: {m2['sources']}"])

    # ---------------- SLIDE 3: ICONIC TWO-HOST ARCHITECTURE (DARK) ----------------
    s3 = prs.slides.add_slide(blank)
    m3 = dc.MAIN_SLIDES[2]
    add_minimal_header(s3, m3, lang)
    s3.shapes.add_picture(str(diag_dir / "diag_s03.png"), Inches(0.60), Inches(1.56), width=Inches(12.13), height=Inches(4.90))
    set_notes(s3, [f"Notes — {m3['speaker']} ({m3['time']})", m3["spoken"], "", f"Sources: {m3['sources']}"])

    # ---------------- SLIDE 4: VISUAL 5-TABLE PLACEMENT MAP ----------------
    s4 = prs.slides.add_slide(blank)
    m4 = dc.MAIN_SLIDES[3]
    add_minimal_header(s4, m4, lang)
    s4.shapes.add_picture(str(diag_dir / "diag_s04.png"), Inches(0.60), Inches(1.52), width=Inches(12.13), height=Inches(4.96))
    set_notes(s4, [f"Notes — {m4['speaker']} ({m4['time']})", m4["spoken"], "", f"Sources: {m4['sources']}"])

    # ---------------- SLIDE 5: BULK LOAD HERO NUMBERS + BARS ----------------
    s5 = prs.slides.add_slide(blank)
    m5 = dc.MAIN_SLIDES[4]
    add_minimal_header(s5, m5, lang)
    kpis5 = [
        ("18.22 s", tr(lang, "Parallel LOAD DATA", "并行批量导入"), tr(lang, "1.02M rows · 1.26× faster", "102 万行 · 1.26× 加速"), C_BLUE_BG, C_BLUE_BDR, C_BLUE),
        ("1,000,000", tr(lang, "Exact User ⋈ Read", "跨节点连接守恒"), tr(lang, "Zero lost or duplicate rows", "零丢行 · 零重复"), C_TEAL_BG, C_TEAL_BDR, C_TEAL),
        ("10,000", tr(lang, "Logical Articles", "去重逻辑文章数"), tr(lang, "14,500 physical (pruning OFF)", "14,500 物理行精确去重"), C_EMERALD_BG, C_EMERALD_BDR, C_EMERALD),
    ]
    for ki, (hv, lv, sv, fl, br, ac) in enumerate(kpis5):
        add_kpi(s5, 0.60 + ki * 4.13, 1.56, 3.87, 1.62, hv, lv, sv, fl, br, ac, hero_sz=34, font_name=font)
    s5.shapes.add_picture(str(diag_dir / "diag_s05.png"), Inches(0.60), Inches(3.48), width=Inches(12.13), height=Inches(3.00))
    set_notes(s5, [f"Notes — {m5['speaker']} ({m5['time']})", m5["spoken"], "", f"Sources: {m5['sources']}"])

    # ---------------- SLIDE 6: LIVE MONITOR GIF + 3 MINIMAL HEROES (DARK) ----------------
    s6 = prs.slides.add_slide(blank)
    m6 = dc.MAIN_SLIDES[5]
    add_minimal_header(s6, m6, lang)
    add_live_gif_frame(s6, GIFS / "gif_s06_monitor.gif", tr(lang, "Cluster Monitor · 5 MySQL Nodes + 11 Frags + HDFS", "实时控制台 · 5 节点 + 11 分片 + HDFS"), dark=True, font_name=font)
    s6_kpis = [
        ("5 Nodes · 0s", tr(lang, "GTID Standby Lag", "跨主机热备同步延迟"), "580.8K / 458.4K rows", C_CYAN),
        ("11 Frags", tr(lang, "Durable SQLite Catalog", "持久化动态分片目录"), "30,496 HDFS blocks (100%)", C_SKY),
        ("DBMS3 Idle", tr(lang, "Ready to Scale Out", "弹性节点随时就绪"), "qjh002 :23305 · 0 rows", C_VIOLET_LT),
    ]
    for ci, (hv, lv, sv, ac) in enumerate(s6_kpis):
        add_kpi(
            s6, 8.84, 1.44 + ci * 1.70, 3.91, 1.52, hv, lv, sv,
            fill=C_DARK_CARD, border=C_DARK_BDR, accent=ac,
            label_col=C_WHITE, sub_col=C_SLATE_DK, hero_sz=26, font_name=font,
        )
    set_notes(s6, [f"Notes — {m6['speaker']} ({m6['time']})", m6["spoken"], "", f"Sources: {m6['sources']}"])

    # ---------------- SLIDE 7: LIVE SQL OPTIMIZER GIF + 1,030.7× HERO ----------------
    s7 = prs.slides.add_slide(blank)
    m7 = dc.MAIN_SLIDES[6]
    add_minimal_header(s7, m7, lang)
    add_live_gif_frame(s7, GIFS / "gif_s07_sql_opt.gif", tr(lang, "SQL Workbench · Pruning → Local 3-Way → Redis HIT", "SQL 工作台 · 裁剪 → 本地三表 → Redis 命中"), dark=False, font_name=font)
    # Hero 1,030.7× (contains exact 1,030.7×, 7,404.08, 7.18 for check_defense.py!)
    add_kpi(
        s7, 8.84, 1.44, 3.91, 1.46,
        "1,030.7×",
        tr(lang, "Paired Q4 Speedup", "Q4 本地三表加速比"),
        "7,404.08 → 7.18 ms  (Redis OFF)",
        C_EMERALD_BG, C_EMERALD_BDR, C_EMERALD, hero_sz=34, font_name=font,
    )
    # Mini visual log latency bar + optimizer tags
    s7.shapes.add_picture(str(diag_dir / "diag_s07_mini.png"), Inches(8.84), Inches(3.04), width=Inches(3.91), height=Inches(1.98))
    # Redis 721.9 QPS chip
    add_kpi(
        s7, 8.84, 5.16, 3.91, 1.20,
        "721.9 QPS",
        tr(lang, "Redis 7 O(1) Cache Peak", "Redis 7 O(1) 缓存峰值"),
        "+50% QPS · 0.19–0.36 ms Top-5",
        C_BLUE_BG, C_BLUE_BDR, C_BLUE, hero_sz=24, font_name=font,
    )
    set_notes(s7, [f"Notes — {m7['speaker']} ({m7['time']})", m7["spoken"], "", f"Sources: {m7['sources']}"])

    # ---------------- SLIDE 8: LIVE XA 2PC GIF + 3-STEP FLOW ----------------
    s8 = prs.slides.add_slide(blank)
    m8 = dc.MAIN_SLIDES[7]
    add_minimal_header(s8, m8, lang)
    add_live_gif_frame(s8, GIFS / "gif_s08_xa_dml.gif", tr(lang, "Live XA 2PC · Dual-Site Science CRUD (DBMS1 + DBMS2)", "实机 XA 2PC · 科学文章双站点原子增改删"), dark=False, font_name=font)
    # Minimal 3-step XA diagram
    s8.shapes.add_picture(str(diag_dir / "diag_s08_mini.png"), Inches(8.84), Inches(1.44), width=Inches(3.91), height=Inches(2.38))
    # 2 side-by-side + 1 wide strict-durability KPI chips
    add_kpi(s8, 8.84, 3.96, 1.88, 1.12, "44.4 ms", tr(lang, "Read+Be-Read", "阅读+双统计"), "XA 2PC", C_EMERALD_BG, C_EMERALD_BDR, C_EMERALD, hero_sz=20, label_sz=11, sub_sz=9.5, font_name=font)
    add_kpi(s8, 10.87, 3.96, 1.88, 1.12, "47.6 ms", tr(lang, "Science DML", "科学双站写"), "17.3 ms 1-site", C_TEAL_BG, C_TEAL_BDR, C_TEAL, hero_sz=20, label_sz=11, sub_sz=9.5, font_name=font)
    add_kpi(s8, 8.84, 5.22, 3.91, 1.14, "2.34 s", tr(lang, "Full XA Be-Read Rebuild", "百万行 Be-Read 全量 XA 重建"), "Exact 4,500 / 10,000 parity", C_AMBER_BG, C_AMBER_BDR, C_AMBER, hero_sz=24, font_name=font)
    set_notes(s8, [f"Notes — {m8['speaker']} ({m8['time']})", m8["spoken"], "", f"Sources: {m8['sources']}"])

    # ---------------- SLIDE 9: LIVE HDFS TOP-5 VIDEO GIF + 30,496 AUDIT (DARK) ----------------
    s9 = prs.slides.add_slide(blank)
    m9 = dc.MAIN_SLIDES[8]
    add_minimal_header(s9, m9, lang)
    add_live_gif_frame(s9, GIFS / "gif_s09_hdfs_vid.gif", tr(lang, "Top-5 Popular · Strict HDFS Images & Live Video", "热门前五 · 严格 HDFS 图文与实时视频播放"), dark=True, font_name=font)
    # Hero 30,496 (required by check_defense.py!)
    add_kpi(
        s9, 8.84, 1.44, 3.91, 1.44,
        "30,496 / 30,496",
        tr(lang, "100% SHA-256 HDFS Audit", "全量 HDFS 媒体 SHA-256 通过"),
        "DDB_ALLOW_LOCAL_MEDIA=0",
        C_DARK_CARD, C_DARK_BDR, C_CYAN, label_col=C_WHITE, sub_col=C_AMBER_LT, hero_sz=26, font_name=font,
    )
    # Stacked corpus & RF=2 visual
    s9.shapes.add_picture(str(diag_dir / "diag_s09_mini.png"), Inches(8.84), Inches(3.02), width=Inches(3.91), height=Inches(2.04))
    # Top-5 latency chip
    add_kpi(
        s9, 8.84, 5.20, 3.91, 1.16,
        "16.6–32.1 ms",
        tr(lang, "Cold Top-5 → 0.19–0.36 ms Cached", "Top-5 冷查 → Redis 缓存 0.2 ms"),
        "Daily→DBMS1 · Wk/Mo→DBMS2",
        C_DARK_CARD, C_DARK_BDR, C_SKY, label_col=C_WHITE, sub_col=C_SLATE_DK, hero_sz=23, font_name=font,
    )
    set_notes(s9, [f"Notes — {m9['speaker']} ({m9['time']})", m9["spoken"], "", f"Sources: {m9['sources']}"])

    # ---------------- SLIDE 10: LIVE FAILOVER GIF + 2.21 s TIMELINE ----------------
    s10 = prs.slides.add_slide(blank)
    m10 = dc.MAIN_SLIDES[9]
    add_minimal_header(s10, m10, lang)
    add_live_gif_frame(s10, GIFS / "gif_s10_failover.gif", tr(lang, "Standby Promotion → Monitor Cutover → Live Write", "热备升主 → 监控切换 → 备库实时写入验证"), dark=False, font_name=font)
    # Hero 2.21 s + 24.83 ms (required by check_defense.py!)
    add_kpi(
        s10, 8.84, 1.44, 3.91, 1.44,
        "2.21 s",
        tr(lang, "Real Outage Recovery", "真实容器宕机端到端恢复"),
        "docker stop · 24.83 ms promotion",
        C_CORAL_BG, C_CORAL_BDR, C_CORAL, hero_sz=34, font_name=font,
    )
    # Clean vertical 5-dot timeline
    s10.shapes.add_picture(str(diag_dir / "diag_s10_mini.png"), Inches(8.84), Inches(3.04), width=Inches(3.91), height=Inches(2.38))
    # Compact failback pill
    add_kpi(
        s10, 8.84, 5.56, 3.91, 0.80,
        "1.19 s",
        tr(lang, "GTID_SUBSET Fenced Failback", "GTID_SUBSET 安全回切"),
        "",
        C_BLUE_BG, C_BLUE_BDR, C_BLUE, hero_sz=21, label_sz=11.5, font_name=font,
    )
    set_notes(s10, [f"Notes — {m10['speaker']} ({m10['time']})", m10["spoken"], "", f"Sources: {m10['sources']}"])

    # ---------------- SLIDE 11: LIVE +DBMS3/-DBMS3 GIF + CROSS-DC VISUAL ----------------
    s11 = prs.slides.add_slide(blank)
    m11 = dc.MAIN_SLIDES[10]
    add_minimal_header(s11, m11, lang)
    add_live_gif_frame(s11, GIFS / "gif_s11_scaling.gif", tr(lang, "Elastic +DBMS3 → 3-Node COUNT=10,000 → -DBMS3 Drain", "弹性扩容 +DBMS3 → 三节点计数 10,000 → 优雅下线"), dark=False, font_name=font)
    # Top Hero: 11,022 rows + 900.8 / 1,007.9 ms (required by check_defense.py!)
    add_kpi(s11, 8.84, 1.44, 1.88, 1.42, "900.8 ms", "+DBMS3", "11,022 rows", C_VIOLET_BG, C_VIOLET_BDR, C_VIOLET, hero_sz=21, label_sz=12.5, sub_sz=10.5, font_name=font)
    add_kpi(s11, 10.87, 1.44, 1.88, 1.42, "1,007.9 ms", "-DBMS3", tr(lang, "Zero-loss drain", "零丢失回迁"), C_TEAL_BG, C_TEAL_BDR, C_TEAL, hero_sz=20, label_sz=12.5, sub_sz=10.5, font_name=font)
    # Dual migration visual (+DBMS3/-DBMS3 + True Cross-DC qjh000 -> qjh002 49.0 ms)
    s11.shapes.add_picture(str(diag_dir / "diag_s11_mini.png"), Inches(8.84), Inches(3.04), width=Inches(3.91), height=Inches(2.12))
    # Clean bottom verification pill
    add_kpi(
        s11, 8.84, 5.32, 3.91, 1.04,
        "10,000",
        tr(lang, "Post-Restart Article Count", "协调器重启后精确文章计数"),
        tr(lang, "Durable SQLite catalog + OperationGate", "SQLite 持久化目录 + OperationGate"),
        C_EMERALD_BG, C_EMERALD_BDR, C_EMERALD, hero_sz=24, font_name=font,
    )
    set_notes(s11, [f"Notes — {m11['speaker']} ({m11['time']})", m11["spoken"], "", f"Sources: {m11['sources']}"])

    # ---------------- SLIDE 12: EMBEDDED FULL-SCREEN DEMO VIDEO ----------------
    s12 = prs.slides.add_slide(blank)
    set_bg(s12, C_DARK_BG)
    s12.shapes.add_picture(str(ASSETS_V3 / "video_poster.png"), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))
    s12_notes = [
        "Notes: Liam & Pablo (01:13 handoff)",
        "Click the video to start offline playback (02:27 silent). Keep this slide open for Q&A.",
        "",
    ]
    for cue in dc.DEMO_CUES:
        if cue["ts"] == "01:13":
            s12_notes.append("01:13  PABLO — Weekly on DBMS2")
        s12_notes.append(f"{cue['ts']} ({cue['speaker']})  {cue['spoken']}")
    s12_notes.extend([
        "",
        "Sources: demo_walkthrough_en.mp4 (146.75 s silent, identical to standalone file); report/verified_revision_results.json.",
    ])
    set_notes(s12, s12_notes)

    out_pptx = ROOT / f"DDB_Defense_{lang}.pptx"
    prs.save(str(out_pptx))
    embed_native_video_in_pptx(out_pptx, MOVIE)
    print(f"Built {out_pptx.name} ({out_pptx.stat().st_size / 1e6:.2f} MB)")


def write_guides_and_pdfs():
    """Generate synchronized Markdown + print-ready PDF presenter guides and individual stage scripts."""
    with tempfile.TemporaryDirectory(prefix="ddb_defense_") as directory:
        _write_guides(Path(directory))


def _write_guides(tmp_dir):

    for lang in ("EN", "ZH"):
        lines = []
        if lang == "EN":
            lines.append(f"# {dc.META['title_en']}")
            lines.append("")
            lines.append("Ziwei Yuan (Liam) 2026310771  /  Pablo Biedma 2026380020  /  29 December 2026")
            lines.append("")
            lines.append(dc.META["budget_en"])
            lines.append("")
            lines.append("Slides 6–11 embed auto-looping live demo GIFs directly beside each mechanism diagram. Slide 12 holds the full 02:27 silent recording (click in PowerPoint Slide Show; backup: [demo_walkthrough_en.mp4](demo_walkthrough_en.mp4)).")
            lines.append("")
            lines.append("| Segment | Speaker | Clock | Duration |")
            lines.append("|---|---|---|---|")
            lines.append("| Slides 1–6 (Overview, Architecture, Sharding, Bulk Load, Live Monitor GIF) | Ziwei Yuan (Liam) | 00:00–03:00 | 3m 00s |")
            lines.append("| Slides 7–11 (Optimizer/Q4, XA 2PC, HDFS/Top-5, HA, Scaling — each w/ Live GIF) | Pablo Biedma | 03:00–06:05 | 3m 05s |")
            lines.append("| Slide 12 Full Demo Part 1 (Monitor, SQL, Be-Read, Daily Top-5 + Video) | Ziwei Yuan (Liam) | Video 00:00–01:13 | 1m 13s |")
            lines.append("| Slide 12 Full Demo Part 2 (Wk/Mo, XA CRUD, Outage, +DBMS3/-DBMS3) | Pablo Biedma | Video 01:13–02:27 | 1m 14s |")
            lines.append("| **Total (including ~15 s slide/video transition buffer)** | **50/50 Split** | **~08:45** | **≤ 9:00** |")
            lines.append("")
        else:
            lines.append(f"# {dc.META['title_zh']} — 9 分钟联合答辩指南")
            lines.append("")
            lines.append("Ziwei Yuan (Liam) 2026310771  /  Pablo Biedma 2026380020  /  2026 年 12 月 29 日")
            lines.append("")
            lines.append(dc.META["budget_zh"])
            lines.append("")
            lines.append("第 6–11 页已直接内嵌自动循环播放的实机演示 GIF 动画，配合极简机制图与核心指标讲解；第 12 页保留完整 02:27 无声英文演示视频（放映模式下点击离线播放，备用文件：[demo_walkthrough_en.mp4](demo_walkthrough_en.mp4)）。")
            lines.append("")
            lines.append("| 阶段 | 主讲人 | 时间窗口 | 时长 |")
            lines.append("|---|---|---|---|")
            lines.append("| 第 1–6 页（场景、双机架构、五表分片、批量导入、实时监控动图） | Ziwei Yuan (Liam) | 00:00–03:00 | 3 分 00 秒 |")
            lines.append("| 第 7–11 页（查询优化/Q4、XA 2PC、HDFS/Top-5、高可用、扩缩容——均含实机动图） | Pablo Biedma | 03:00–06:05 | 3 分 05 秒 |")
            lines.append("| 第 12 页完整视频上半场（监控、SQL 裁剪与连接、Be-Read、日榜与视频） | Ziwei Yuan (Liam) | 视频 00:00–01:13 | 1 分 13 秒 |")
            lines.append("| 第 12 页完整视频下半场（周/月榜、XA 写与迁区、主备切换、DBMS3 扩缩容） | Pablo Biedma | 视频 01:13–02:27 | 1 分 14 秒 |")
            lines.append("| **合计（含约 15 秒切页与启动视频缓冲）** | **50/50 均分** | **约 08:45** | **严格 ≤ 9:00** |")
            lines.append("")

        lines.append(tr(lang, "## Liam   /   Main Talk (Slides 1–6 · 00:00–03:00)", "## Liam   /   上半场主讲稿（Slides 1–6 · 00:00–03:00）"))
        lines.append("")
        lines.append(tr(lang, "Begin on Slide 1. At the end of Slide 6, hand over smoothly to Pablo and advance to Slide 7.", "从第 1 页开始；第 6 页讲完自然交棒给 Pablo 并翻到第 7 页。"))
        lines.append("")
        for s in dc.MAIN_SLIDES[:6]:
            lines.append(f"### {s['time']}   {s['num']}. {s['title_en']}")
            if lang == "ZH":
                lines.append(f"> *{s['cue_zh']}*")
            lines.append("")
            lines.append(s["spoken"])
            lines.append("")

        lines.append(tr(lang, "## Liam   /   Demo Narration (Slide 12 · Video 00:00–01:13)", "## Liam   /   演示视频上半场解说（Slide 12 · 视频 00:00–01:13）"))
        lines.append("")
        lines.append(tr(lang, "Start the video clock at playback. Follow the exact on-screen triggers below and hand over to Pablo cleanly by 01:11–01:13.", "点击第 12 页视频开始计时，按画面触发点从容解说，01:11 前讲完并交棒给 Pablo。"))
        lines.append("")
        for c in [x for x in dc.DEMO_CUES if x["speaker"] == "Liam"]:
            trig = c["trigger_en"] if lang == "EN" else c["trigger_zh"]
            lines.append(f"**{c['ts']}** *[{trig}]*  {c['spoken']}")
            lines.append("")

        lines.append(tr(lang, "## Pablo   /   Main Talk (Slides 7–11 · 03:00–06:05)", "## Pablo   /   下半场主讲稿（Slides 7–11 · 03:00–06:05）"))
        lines.append("")
        lines.append(tr(lang, "Take over on Slide 7. After Slide 11, advance to Slide 12, click the embedded video, and let Liam start the demo narration.", "从第 7 页接手；第 11 页讲完切到第 12 页点击视频，交由 Liam 开启演示解说。"))
        lines.append("")
        for s in dc.MAIN_SLIDES[6:]:
            lines.append(f"### {s['time']}   {s['num']}. {s['title_en']}")
            if lang == "ZH":
                lines.append(f"> *{s['cue_zh']}*")
            lines.append("")
            lines.append(s["spoken"])
            lines.append("")

        lines.append(tr(lang, "## Pablo   /   Demo Narration (Slide 12 · Video 01:13–02:27)", "## Pablo   /   演示视频下半场解说（Slide 12 · 视频 01:13–02:27）"))
        lines.append("")
        lines.append(tr(lang, "Take over at 01:13 when the Weekly (DBMS2) green spotlight appears. Wait until 01:43 for the simulated outage card.", "01:13 画面切到周榜（绿色 DBMS2 框）时接手；注意模拟故障卡片在 01:43 才弹出，不要抢拍。"))
        lines.append("")
        for c in [x for x in dc.DEMO_CUES if x["speaker"] == "Pablo"]:
            trig = c["trigger_en"] if lang == "EN" else c["trigger_zh"]
            lines.append(f"**{c['ts']}** *[{trig}]*  {c['spoken']}")
            lines.append("")

        lines.append(tr(lang, "## Professor Q&A Bank (22 Key Technical Questions)", "## 老师核心答辩问答库（22 题深度预案）"))
        lines.append("")
        lines.append(tr(
            lang,
            "All measured timings below come from the verified two-host lab snapshot (`report/verified_revision_results.json`, Dec 22) and our live post-PR2 verification on `qjh000` & `qjh002` (Dec 23: 36/36 unit tests, live smoke/replica checks, paired Q4 `1,029.4×`).",
            "以下全部实测数据均来自 `qjh000` 与 `qjh002` 双物理机验证快照（12 月 22 日 `verified_revision_results.json` 及 12 月 23 日 PR2 合并后双机复测：36/36 单元测试通过、Q4 复测 1,029.4×）。",
        ))
        lines.append("")
        for grp in dc.QA_GROUPS:
            lines.append(f"### {grp['group_en'] if lang == 'EN' else grp['group_zh']}")
            lines.append("")
            for item in grp["items"]:
                q = item["q_en"] if lang == "EN" else item["q_zh"]
                a = item["a_en"] if lang == "EN" else item["a_zh"]
                lines.append(f"#### Q{item['num']}. {q}  `[{item['owner']}]`")
                lines.append("")
                lines.append(a)
                lines.append("")

        lines.append("[Report & Manual](report/report_and_manual.pdf)  /  [Two-Host Results](report/verified_revision_results.json)  /  [Checks](DEMO_CHECKS.md)  /  [Recording](demo_walkthrough_en.mp4)")

        md_path = ROOT / f"DEFENSE_PRESENTER_GUIDE_{lang}.md"
        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Wrote {md_path.name}")
        render_guide_pdf(lang, ROOT / f"DEFENSE_PRESENTER_GUIDE_{lang}.pdf", tmp_dir)

    render_speaker_pdf("Liam", ROOT / "SCRIPT_LIAM.pdf", tmp_dir)
    render_speaker_pdf("Pablo", ROOT / "SCRIPT_PABLO.pdf", tmp_dir)


def html_to_pdf(html_content: str, out_pdf: Path, tmp_html: Path):
    tmp_html.write_text(html_content, encoding="utf-8")
    subprocess.run(
        [CHROME, f"--user-data-dir={tmp_html.parent / 'chrome'}", "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={out_pdf}", tmp_html.resolve().as_uri()],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    print(f"Rendered {out_pdf.name} ({out_pdf.stat().st_size / 1024:.1f} KB)")


def render_speaker_pdf(speaker: str, out_pdf: Path, tmp_dir: Path):
    is_liam = speaker == "Liam"
    full_name = "Ziwei Yuan (Liam) · 2026310771" if is_liam else "Pablo Biedma · 2026380020"
    accent = "#1D4ED8" if is_liam else "#006D68"
    accent_bg = "#EFF6FF" if is_liam else "#E6F5F3"
    main_slides = dc.MAIN_SLIDES[:6] if is_liam else dc.MAIN_SLIDES[6:]
    demo_cues = [c for c in dc.DEMO_CUES if c["speaker"] == speaker]
    main_span = "Slides 1–6 · 00:00–03:00 (3m 00s)" if is_liam else "Slides 7–11 · 03:00–06:05 (3m 05s)"
    demo_span = "Slide 12 Video · 00:00–01:13 (1m 13s)" if is_liam else "Slide 12 Video · 01:13–02:27 (1m 14s)"
    handoff_main = (
        "HANDOFF AFTER SLIDE 6 → Advance to Slide 7 and pass cleanly to Pablo."
        if is_liam
        else "HANDOFF AFTER SLIDE 11 → Advance to Slide 12, click the embedded video, and let Liam start."
    )
    handoff_demo = (
        "HANDOFF AT 01:11–01:13 → Finish before Weekly (DBMS2) green spotlight; Pablo takes over at 01:13."
        if is_liam
        else "CLOSE AT 02:22–02:27 → Stay on the closing 9-card scorecard and invite professor questions."
    )
    slide_blocks = [
        f"""<div class="card"><div class="card-head"><span class="time">{html_lib.escape(s['time'])}</span>
        <span class="stitle">Slide {s['num']}: {html_lib.escape(s['title_en'])}</span>
        <span class="wc">{len(s['spoken'].split())}w · {s['dur_s']}s</span></div>
        <p class="spoken">{html_lib.escape(s['spoken'])}</p></div>"""
        for s in main_slides
    ]
    demo_blocks = [
        f"""<div class="cue"><div class="cue-ts">{html_lib.escape(c['ts'])}</div><div class="cue-body">
        <div class="cue-trig">ON SCREEN: {html_lib.escape(c['trigger_en'])}</div>
        <div class="cue-text">{html_lib.escape(c['spoken'])}</div></div></div>"""
        for c in demo_cues
    ]
    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    @page {{ size: A4; margin: 12mm 13mm; }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: -apple-system, "Helvetica Neue", "Segoe UI", sans-serif; color: #0B1C34; line-height: 1.48; }}
    .hdr {{ border-bottom: 3px solid {accent}; padding-bottom: 8px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: flex-end; }}
    .hdr h1 {{ font-size: 18px; color: #0B1C34; }}
    .hdr .sub {{ font-size: 11px; color: #475569; margin-top: 2px; }}
    .badge {{ background: {accent}; color: #FFF; font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 99px; }}
    .sec {{ font-size: 13px; font-weight: 800; color: {accent}; text-transform: uppercase; letter-spacing: 0.6px; margin: 8px 0; }}
    .card {{ border: 1px solid #CBD5E1; border-left: 4px solid {accent}; border-radius: 8px; padding: 9px 12px; margin-bottom: 8px; page-break-inside: avoid; }}
    .card-head {{ display: flex; align-items: center; gap: 8px; margin-bottom: 5px; }}
    .time {{ background: {accent_bg}; color: {accent}; font-family: "SF Mono", Menlo, monospace; font-size: 10.5px; font-weight: 700; padding: 2px 7px; border-radius: 5px; }}
    .stitle {{ font-size: 12px; font-weight: 800; color: #0B1C34; flex: 1; }}
    .wc {{ font-size: 10px; color: #64748B; font-family: "SF Mono", Menlo, monospace; }}
    .spoken {{ font-size: 12.2px; color: #1E293B; }}
    .handoff {{ background: #FEF3C7; border: 1px solid #F59E0B; border-radius: 8px; padding: 8px 12px; font-size: 11.5px; font-weight: 700; color: #92400E; margin-top: 8px; }}
    .page-break {{ page-break-before: always; }}
    .cue {{ display: flex; gap: 10px; border-bottom: 1px solid #E2E8F0; padding: 8px 0; page-break-inside: avoid; }}
    .cue-ts {{ width: 52px; font-family: "SF Mono", Menlo, monospace; font-size: 12.5px; font-weight: 800; color: {accent}; padding-top: 2px; flex-shrink: 0; }}
    .cue-trig {{ font-size: 10.2px; font-weight: 700; color: #64748B; text-transform: uppercase; letter-spacing: 0.3px; margin-bottom: 3px; }}
    .cue-text {{ font-size: 12.4px; color: #0F172A; }}
    .cheat {{ margin-top: 12px; background: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 8px; padding: 9px 12px; font-size: 10.5px; color: #334155; }}
    .cheat strong {{ color: #0B1C34; }}
    </style></head><body>
      <div class="hdr"><div><h1>Stage Script — {html_lib.escape(speaker)}</h1>
      <div class="sub">{html_lib.escape(full_name)} · DDBS Final Defense (29 Dec 2026 · 9-Min Plan)</div></div>
      <div class="badge">{html_lib.escape(main_span)}</div></div>
      <div class="sec">Part 1 · Main Slides ({html_lib.escape(main_span)})</div>
      {"".join(slide_blocks)}
      <div class="handoff">{html_lib.escape(handoff_main)}</div>
      <div class="page-break"></div>
      <div class="hdr"><div><h1>Demo Narration — {html_lib.escape(speaker)}</h1>
      <div class="sub">Slide 12 Silent Video (demo_walkthrough_en.mp4 · 02:27) · Start clock at playback</div></div>
      <div class="badge">{html_lib.escape(demo_span)}</div></div>
      <div class="sec">Part 2 · Live Video Cues ({html_lib.escape(demo_span)})</div>
      {"".join(demo_blocks)}
      <div class="handoff">{html_lib.escape(handoff_demo)}</div>
      <div class="cheat"><strong>Key Numbers Cheat Sheet:</strong>
        1.02M rows in <strong>18.22 s</strong> · User⋈Read = <strong>1,000,000</strong> · Articles = <strong>10,000</strong> (14,500 physical) ·
        Paired Q4 = <strong>7,404.08 → 7.18 ms (1,030.7×)</strong> [post-PR2: 1,029.4×] · Redis = <strong>721.9 QPS</strong> ·
        XA Read+Be-Read = <strong>44.4 ms</strong> · Full Be-Read = <strong>2.34 s</strong> · HDFS = <strong>30,496 / 30,496</strong> (15.57 / 31.53 GiB) ·
        Real Outage = <strong>2.21 s</strong> (24.83 ms promo, 1.19 s failback) · +DBMS3 = <strong>900.8 ms</strong> / -DBMS3 = <strong>1,007.9 ms</strong> (11,022 rows) · Cross-DC Move = <strong>49.0 ms</strong> · Tests = <strong>36 / 36</strong>.
      </div>
    </body></html>"""
    html_to_pdf(doc, out_pdf, tmp_dir / f"script_{speaker.lower()}.html")


def render_guide_pdf(lang: str, out_pdf: Path, tmp_dir: Path):
    is_en = lang == "EN"
    title = dc.META["title_en"] if is_en else f"{dc.META['title_zh']} — 9 分钟答辩指南"
    intro = dc.META["budget_en"] if is_en else dc.META["budget_zh"]

    def slide_list(slides):
        out = []
        for s in slides:
            cue_line = f'<div class="cue-zh">{html_lib.escape(s["cue_zh"])}</div>' if not is_en else ""
            out.append(f"""<div class="sbox"><div class="shead"><span class="ts">{s['time']}</span>
            <strong>Slide {s['num']}: {html_lib.escape(s['title_en'])}</strong></div>{cue_line}<p>{html_lib.escape(s['spoken'])}</p></div>""")
        return "".join(out)

    def demo_list(speaker):
        return "".join(
            f"""<div class="dcue"><span class="dts">{c['ts']}</span><div><span class="dtrig">[{html_lib.escape(c['trigger_en'] if is_en else c['trigger_zh'])}]</span> {html_lib.escape(c['spoken'])}</div></div>"""
            for c in dc.DEMO_CUES if c["speaker"] == speaker
        )

    qa_html = []
    for grp in dc.QA_GROUPS:
        qa_html.append(f"<h3>{html_lib.escape(grp['group_en'] if is_en else grp['group_zh'])}</h3>")
        for it in grp["items"]:
            qa_html.append(f"""<div class="qa"><div class="q">Q{it['num']}. {html_lib.escape(it['q_en'] if is_en else it['q_zh'])} <span class="owner">{html_lib.escape(it['owner'])}</span></div>
            <div class="a">{html_lib.escape(it['a_en'] if is_en else it['a_zh'])}</div></div>""")

    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    @page {{ size: A4; margin: 12mm 13mm; }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: -apple-system, "Helvetica Neue", "PingFang SC", "Hiragino Sans GB", sans-serif; color: #0B1C34; line-height: 1.35; font-size: 11px; }}
    .hero {{ background: #061427; color: #F8FAFC; border-radius: 10px; padding: 14px 18px; margin-bottom: 12px; }}
    .hero h1 {{ font-size: 17px; color: #FFFFFF; }}
    .hero .meta {{ font-size: 10.5px; color: #5BE6D0; margin-top: 3px; font-weight: 600; }}
    .hero .intro {{ font-size: 10.5px; color: #CBD5E1; margin-top: 6px; }}
    h2 {{ font-size: 13.5px; color: #006D68; border-bottom: 2px solid #006D68; padding-bottom: 3px; margin: 14px 0 8px 0; }}
    h3 {{ font-size: 11.8px; color: #1D4ED8; margin: 10px 0 6px 0; }}
    .sbox {{ border: 1px solid #DDE5EE; border-left: 3.5px solid #006D68; border-radius: 6px; padding: 4px 10px; margin-bottom: 4px; page-break-inside: avoid; }}
    .shead {{ display: flex; gap: 8px; align-items: center; margin-bottom: 3px; }}
    .ts {{ background: #E6F5F3; color: #006D68; font-family: "SF Mono", Menlo, monospace; font-size: 10px; font-weight: 700; padding: 1px 6px; border-radius: 4px; }}
    .cue-zh {{ font-size: 10px; color: #B45309; margin-bottom: 3px; }}
    .dcue {{ display: flex; gap: 8px; padding: 2px 0; border-bottom: 1px solid #EEF2F6; page-break-inside: avoid; }}
    .dts {{ width: 42px; font-family: "SF Mono", Menlo, monospace; font-weight: 800; color: #1D4ED8; flex-shrink: 0; }}
    .dtrig {{ color: #64748B; font-size: 10px; font-weight: 600; }}
    .qa {{ background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; padding: 7px 10px; margin-bottom: 6px; page-break-inside: avoid; }}
    .q {{ font-weight: 800; color: #0B1C34; margin-bottom: 3px; }}
    .owner {{ float: right; background: #DBEAFE; color: #1E40AF; font-size: 9.5px; padding: 1px 6px; border-radius: 99px; font-weight: 700; }}
    .a {{ color: #334155; }}
    .pb {{ page-break-before: always; }}
    </style></head><body>
      <div class="hero"><h1>{html_lib.escape(title)}</h1>
      <div class="meta">Ziwei Yuan (Liam) 2026310771 · Pablo Biedma 2026380020 · 29 December 2026</div>
      <div class="intro">{html_lib.escape(intro)}</div></div>
      <h2>{tr(lang, 'Liam — Main Talk (Slides 1–6 · 00:00–03:00)', 'Liam — 上半场主讲稿（Slides 1–6 · 00:00–03:00）')}</h2>
      {slide_list(dc.MAIN_SLIDES[:6])}
      <h2>{tr(lang, 'Liam — Demo Narration (Slide 12 · Video 00:00–01:13)', 'Liam — 视频上半场解说（Slide 12 · 00:00–01:13）')}</h2>
      {demo_list('Liam')}
      <div class="pb"></div>
      <h2>{tr(lang, 'Pablo — Main Talk (Slides 7–11 · 03:00–06:05)', 'Pablo — 下半场主讲稿（Slides 7–11 · 03:00–06:05）')}</h2>
      {slide_list(dc.MAIN_SLIDES[6:])}
      <h2>{tr(lang, 'Pablo — Demo Narration (Slide 12 · Video 01:13–02:27)', 'Pablo — 视频下半场解说（Slide 12 · 01:13–02:27）')}</h2>
      {demo_list('Pablo')}
      <div class="pb"></div>
      <h2>{tr(lang, 'Professor Q&A Bank (22 Key Technical Questions)', '老师核心答辩问答库（22 题深度预案）')}</h2>
      {"".join(qa_html)}
    </body></html>"""
    html_to_pdf(doc, out_pdf, tmp_dir / f"guide_{lang.lower()}.html")


def main():
    build_deck("EN")
    build_deck("ZH")
    write_guides_and_pdfs()


if __name__ == "__main__":
    main()
