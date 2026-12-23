#!/usr/bin/env python3
"""Build the complete synchronized 9-minute DDBS defense package from scripts/defense_content.py.

Outputs:
  - DDB_Defense_EN.pptx & DDB_Defense_ZH.pptx (editable native vector slides + 2x diagrams + native embedded MP4)
  - DEFENSE_PRESENTER_GUIDE_EN.md / .pdf
  - DEFENSE_PRESENTER_GUIDE_ZH.md / .pdf
  - SCRIPT_LIAM.pdf & SCRIPT_PABLO.pdf
"""
import html as html_lib
import os
import subprocess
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

ASSETS = ROOT / "slides_assets" / "v3"
MOVIE = ROOT / "demo_walkthrough_en.mp4"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# Signature palette (explicit RGB on every element — never implicit theme defaults)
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
    bg = slide.background
    fill = bg.fill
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


def add_text(
    slide,
    x,
    y,
    w,
    h,
    text,
    size=14,
    color=C_NAVY,
    bold=False,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    font_name="Helvetica Neue",
    margin=(0.04, 0.04, 0.02, 0.02),
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin[0])
    tf.margin_right = Inches(margin[1])
    tf.margin_top = Inches(margin[2])
    tf.margin_bottom = Inches(margin[3])
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font_name
    return tb


def add_card(
    slide,
    x,
    y,
    w,
    h,
    hero,
    title,
    sub,
    fill,
    border,
    accent,
    title_col=C_NAVY,
    sub_col=C_SLATE,
    hero_size=26,
    title_size=12.5,
    sub_size=10.5,
    accent_bar_left=True,
    font_name="Helvetica Neue",
):
    add_rect(slide, x, y, w, h, fill=fill, border=border, border_pt=1.25, rounded=True, radius=0.10)
    if accent_bar_left:
        add_rect(slide, x + 0.02, y + 0.08, 0.065, h - 0.16, fill=accent, border=None, rounded=True, radius=0.4)
        tx = x + 0.18
        tw = w - 0.26
    else:
        add_rect(slide, x + 0.12, y + 0.02, w - 0.24, 0.055, fill=accent, border=None, rounded=True, radius=0.4)
        tx = x + 0.14
        tw = w - 0.28

    tb = slide.shapes.add_textbox(Inches(tx), Inches(y + 0.08), Inches(tw), Inches(h - 0.14))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.02)

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(2)
    r0 = p0.add_run()
    r0.text = hero
    r0.font.size = Pt(hero_size)
    r0.font.bold = True
    r0.font.color.rgb = accent
    r0.font.name = font_name

    p1 = tf.add_paragraph()
    p1.space_after = Pt(2)
    r1 = p1.add_run()
    r1.text = title
    r1.font.size = Pt(title_size)
    r1.font.bold = True
    r1.font.color.rgb = title_col
    r1.font.name = font_name

    if sub:
        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = sub
        r2.font.size = Pt(sub_size)
        r2.font.bold = False
        r2.font.color.rgb = sub_col
        r2.font.name = font_name


def add_pill_card(slide, x, y, w, h, heading, body, fill, border, head_col, body_col, font_name="Helvetica Neue"):
    add_rect(slide, x, y, w, h, fill=fill, border=border, border_pt=1.2, rounded=True, radius=0.14)
    tb = slide.shapes.add_textbox(Inches(x + 0.14), Inches(y + 0.07), Inches(w - 0.28), Inches(h - 0.14))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.02)

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(2)
    r0 = p0.add_run()
    r0.text = heading
    r0.font.size = Pt(12.5)
    r0.font.bold = True
    r0.font.color.rgb = head_col
    r0.font.name = font_name

    p1 = tf.add_paragraph()
    r1 = p1.add_run()
    r1.text = body
    r1.font.size = Pt(10.5)
    r1.font.color.rgb = body_col
    r1.font.name = font_name


def add_header_footer(slide, meta, lang, footer_text):
    dark = meta["theme"] == "dark"
    set_bg(slide, C_DARK_BG if dark else C_LIGHT_BG)
    font = "Helvetica Neue" if lang == "EN" else "PingFang SC"

    # Top accent hairline
    add_rect(slide, 0, 0, 13.333, 0.055, fill=(C_CYAN if dark else C_TEAL))

    # Kicker
    kicker = meta["kicker_en"] if lang == "EN" else meta["kicker_zh"]
    add_text(slide, 0.58, 0.26, 9.2, 0.28, kicker, size=10.5, color=(C_CYAN if dark else C_TEAL), bold=True, font_name=font)

    # Top-right badge pill
    badge = meta["badge_en"] if lang == "EN" else meta["badge_zh"]
    badge_bg = RGBColor(0x13, 0x2B, 0x4C) if dark else C_TEAL_BG
    badge_bdr = C_DARK_BDR if dark else C_TEAL_BDR
    badge_col = C_CYAN if dark else C_TEAL
    sh = add_rect(slide, 10.62, 0.22, 2.13, 0.30, fill=badge_bg, border=badge_bdr, border_pt=1.0, rounded=True, radius=0.45)
    tf = sh.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = badge
    r.font.size = Pt(10)
    r.font.bold = True
    r.font.color.rgb = badge_col
    r.font.name = font

    # Main Title
    title = meta["title_en"] if lang == "EN" else meta["title_zh"]
    add_text(slide, 0.58, 0.54, 12.17, 0.54, title, size=26, color=(C_WHITE if dark else C_NAVY), bold=True, font_name=font)

    # Subtitle
    sub = meta["subtitle_en"] if lang == "EN" else meta["subtitle_zh"]
    add_text(slide, 0.58, 1.09, 12.17, 0.34, sub, size=13, color=(C_SLATE_DK if dark else C_SLATE), bold=False, font_name=font)

    # Subtle divider line under header
    add_rect(slide, 0.58, 1.48, 12.17, 0.015, fill=(RGBColor(0x1E, 0x3A, 0x5F) if dark else C_BDR_LT))

    # Footer
    add_rect(slide, 0.58, 6.96, 12.17, 0.012, fill=(RGBColor(0x1E, 0x3A, 0x5F) if dark else C_BDR_LT))
    add_text(slide, 0.58, 7.03, 10.6, 0.30, footer_text, size=9.8, color=(C_SLATE_LT if dark else C_SLATE), font_name=font)
    add_text(
        slide,
        11.60,
        7.03,
        1.15,
        0.30,
        f"{meta['num']:02d} / 12",
        size=10.5,
        color=(C_CYAN if dark else C_TEAL),
        bold=True,
        align=PP_ALIGN.RIGHT,
        font_name="Helvetica Neue",
    )


def set_notes(slide, lines):
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.clear()
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.size = Pt(11)


def embed_native_video_in_pptx(pptx_path: Path, mp4_path: Path):
    """Upgrade Slide 12's poster picture to a native PowerPoint offline embedded video (ppaction://media + cMediaNode)."""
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
        # 1) Update [Content_Types].xml to include Default mp4
        ct_xml = ET.fromstring(zin.read("[Content_Types].xml"))
        ET.register_namespace("", CT_NS)
        has_mp4 = any(el.get("Extension") == "mp4" for el in ct_xml.findall(f"{{{CT_NS}}}Default"))
        if not has_mp4:
            el = ET.Element(f"{{{CT_NS}}}Default", {"Extension": "mp4", "ContentType": "video/mp4"})
            ct_xml.insert(0, el)
        new_ct = ET.tostring(ct_xml, encoding="utf-8", xml_declaration=True)

        # 2) Update ppt/slides/_rels/slide12.xml.rels
        rels_xml = ET.fromstring(zin.read("ppt/slides/_rels/slide12.xml.rels"))
        ET.register_namespace("", REL_NS)
        existing_ids = {r.get("Id") for r in rels_xml}
        rid_med = "rIdMedia1" if "rIdMedia1" not in existing_ids else "rIdMedia99"
        rid_vid = "rIdVideo1" if "rIdVideo1" not in existing_ids else "rIdVideo99"
        ET.SubElement(
            rels_xml,
            f"{{{REL_NS}}}Relationship",
            {
                "Id": rid_med,
                "Type": "http://schemas.microsoft.com/office/2007/relationships/media",
                "Target": "../media/demo_walkthrough_en.mp4",
            },
        )
        ET.SubElement(
            rels_xml,
            f"{{{REL_NS}}}Relationship",
            {
                "Id": rid_vid,
                "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/video",
                "Target": "../media/demo_walkthrough_en.mp4",
            },
        )
        new_rels = ET.tostring(rels_xml, encoding="utf-8", xml_declaration=True)

        # 3) Update ppt/slides/slide12.xml
        sld_xml = ET.fromstring(zin.read("ppt/slides/slide12.xml"))
        pic = sld_xml.find(f".//{{{P_NS}}}pic")
        assert pic is not None, "Slide 12 missing poster picture"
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

        # Add native cMediaNode timing block for click-to-play in PowerPoint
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

        # Write rebuilt archive with ZIP_STORED MP4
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
    diag_dir = ASSETS / lang.lower()
    font = "Helvetica Neue" if lang == "EN" else "PingFang SC"

    # ---------------- SLIDE 1: DARK COVER ----------------
    s1 = prs.slides.add_slide(blank)
    m1 = dc.MAIN_SLIDES[0]
    set_bg(s1, C_DARK_BG)
    add_rect(s1, 0, 0, 13.333, 0.06, fill=C_CYAN)
    # Right-side 3D dual-server cover artwork (1254x1254 square seamlessly on #061427)
    s1.shapes.add_picture(str(ASSETS / "cover_servers.png"), Inches(6.55), Inches(0.45), width=Inches(6.45), height=Inches(6.45))

    # Left-side native editable typography
    pill = add_rect(s1, 0.65, 0.78, 4.45, 0.34, fill=RGBColor(0x0F, 0x29, 0x42), border=C_DARK_BDR, border_pt=1.0, rounded=True, radius=0.45)
    tf = pill.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = m1["kicker_en"] if lang == "EN" else m1["kicker_zh"]
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.color.rgb = C_CYAN
    r.font.name = font

    add_text(
        s1, 0.65, 1.35, 6.0, 1.85,
        m1["title_en"] if lang == "EN" else m1["title_zh"],
        size=36 if lang == "EN" else 34, color=C_WHITE, bold=True, font_name=font,
    )
    add_text(
        s1, 0.65, 3.25, 5.95, 0.85,
        m1["subtitle_en"] if lang == "EN" else m1["subtitle_zh"],
        size=14.5, color=C_SLATE_DK, font_name=font,
    )
    add_rect(s1, 0.65, 4.24, 1.35, 0.055, fill=C_CYAN)

    # Authors & exact student IDs (required by check_defense.py)
    add_text(
        s1, 0.65, 4.48, 5.95, 0.36,
        "Ziwei Yuan (Liam)  ·  2026310771",
        size=15, color=C_WHITE, bold=True, font_name="Helvetica Neue",
    )
    add_text(
        s1, 0.65, 4.84, 5.95, 0.36,
        "Pablo Biedma  ·  2026380020",
        size=15, color=C_WHITE, bold=True, font_name="Helvetica Neue",
    )
    add_text(
        s1, 0.65, 5.30, 5.95, 0.34,
        tr(lang, "29 December 2026  ·  Two-Host Live Lab Deployment (qjh000 & qjh002)", "2026 年 12 月 29 日  ·  双物理机真实集群部署（qjh000 & qjh002）"),
        size=11.5, color=C_SLATE_LT, font_name=font,
    )

    # Bottom 4 feature badges
    badges = [
        ("5 × MySQL 8.0", "XA 2PC + GTID", C_SKY),
        ("Redis 7 Cache", "O(1) Versioned", C_CYAN),
        ("HDFS RF = 2", "30,496 / 100%", C_AMBER_LT),
        ("36 / 36 Unit", "+ Live Verified", C_VIOLET_LT),
    ]
    for bi, (b_top, b_sub, b_col) in enumerate(badges):
        bx = 0.65 + bi * 1.50
        add_rect(s1, bx, 5.92, 1.38, 0.72, fill=C_DARK_CARD, border=C_DARK_BDR, border_pt=1.0, rounded=True, radius=0.14)
        add_text(s1, bx + 0.06, 5.98, 1.26, 0.30, b_top, size=10.5, color=b_col, bold=True, align=PP_ALIGN.CENTER, font_name="Helvetica Neue")
        add_text(s1, bx + 0.06, 6.28, 1.26, 0.28, b_sub, size=9.2, color=C_SLATE_DK, align=PP_ALIGN.CENTER, font_name="Helvetica Neue")

    set_notes(s1, [f"Notes — {m1['speaker']} ({m1['time']})", m1["spoken"], "", f"Sources: {m1['sources']}"])

    # ---------------- SLIDE 2: PROBLEM & 3-PATH ROUTING ----------------
    s2 = prs.slides.add_slide(blank)
    m2 = dc.MAIN_SLIDES[1]
    add_header_footer(
        s2, m2, lang,
        tr(lang, "Goal: Fast local joins for structured data + zero MySQL BLOB bloat for 15.57 GiB media.", "核心目标：结构化数据本地快速连接 + 15.57 GiB 非结构化媒体零侵入 MySQL。"),
    )
    s2.shapes.add_picture(str(diag_dir / "diag_s02.png"), Inches(0.60), Inches(1.62), width=Inches(12.13), height=Inches(3.96))
    p2_cards = [
        (tr(lang, "Co-Locate Hot Joins", "高频连接同地共置"), tr(lang, "Keep each user's reads on the same host to avoid shuffling 1M rows.", "用户与阅读按地区共置，避免跨机搬运百万行记录。"), C_BLUE_BG, C_BLUE_BDR, C_BLUE),
        (tr(lang, "Offload Heavy Media", "大容量媒体彻底分离"), tr(lang, "MySQL stores only pointers; HDFS serves all .txt, .jpg & .flv files.", "MySQL 仅存元数据指针，正文图片视频全走 HDFS。"), C_AMBER_BG, C_AMBER_BDR, C_AMBER),
        (tr(lang, "Transparent SQL Entry", "单一透明 SQL 入口"), tr(lang, "Clients run standard SQL; the coordinator handles routing & merges.", "上层只需发送标准 SQL，分片路由与归并全由协调器透明完成。"), C_TEAL_BG, C_TEAL_BDR, C_TEAL),
    ]
    for ci, (hd, bd, fl, br, hc) in enumerate(p2_cards):
        add_pill_card(s2, 0.60 + ci * 4.13, 5.76, 3.87, 1.04, hd, bd, fl, br, hc, C_NAVY, font_name=font)
    set_notes(s2, [f"Notes — {m2['speaker']} ({m2['time']})", m2["spoken"], "", f"Sources: {m2['sources']}"])

    # ---------------- SLIDE 3: TWO-HOST ARCHITECTURE ----------------
    s3 = prs.slides.add_slide(blank)
    m3 = dc.MAIN_SLIDES[2]
    add_header_footer(
        s3, m3, lang,
        tr(lang, "Hardware: qjh000 (172.31.32.2) & qjh002 (172.31.35.36), Docker (27.0 / 29.5), MySQL 8.0, Redis 7, Hadoop HDFS 3.3.6.", "双机部署：qjh000（172.31.32.2）与 qjh002（172.31.35.36），Docker（27.0 / 29.5）· MySQL 8.0 · Redis 7 · HDFS 3.3.6。"),
    )
    s3.shapes.add_picture(str(diag_dir / "diag_s03.png"), Inches(0.60), Inches(1.68), width=Inches(12.13), height=Inches(4.88))
    set_notes(s3, [f"Notes — {m3['speaker']} ({m3['time']})", m3["spoken"], "", f"Sources: {m3['sources']}"])

    # ---------------- SLIDE 4: FIVE-TABLE SHARDING & REPLICATION ----------------
    s4 = prs.slides.add_slide(blank)
    m4 = dc.MAIN_SLIDES[3]
    add_header_footer(
        s4, m4, lang,
        tr(lang, "11 dynamic fragments tracked in durable SQLite (ddb_coordinator_state); all 5 course schema rules enforced.", "SQLite 持久卷动态追踪 11 个逻辑分片，严格落实课程要求的全部 5 张表分片与双副本规范。"),
    )
    s4.shapes.add_picture(str(diag_dir / "diag_s04.png"), Inches(0.60), Inches(1.60), width=Inches(12.13), height=Inches(4.29))
    add_pill_card(
        s4, 0.60, 6.02, 12.13, 0.80,
        tr(lang, "Why Dual Science Replicas Matter", "为何科学类双副本是性能关键？"),
        tr(lang, "Because both DBMS1 and DBMS2 hold local Science copies alongside their regional User + Read shards, both hosts run 3-way Science joins 100% locally—trading XA write coordination for 1,000× faster reads.", "DBMS1 与 DBMS2 均同时拥有本地 User、Read 与 Science 副本，使两台主机都能 100% 本地完成三表连接——以跨站 XA 写协调换取千倍读加速。"),
        C_EMERALD_BG, C_EMERALD_BDR, C_EMERALD, C_NAVY, font_name=font,
    )
    set_notes(s4, [f"Notes — {m4['speaker']} ({m4['time']})", m4["spoken"], "", f"Sources: {m4['sources']}"])

    # ---------------- SLIDE 5: BULK LOAD & INTEGRITY CHECK ----------------
    s5 = prs.slides.add_slide(blank)
    m5 = dc.MAIN_SLIDES[4]
    add_header_footer(
        s5, m5, lang,
        tr(lang, "Seed 42 corpus: 10,000 Users · 10,000 Articles · 1,000,000 Reads · 10,000 Be-Read · 139 Popular-Rank buckets.", "Seed 42 全集：10,000 用户 · 10,000 文章 · 1,000,000 阅读 · 10,000 统计 · 139 期榜单。"),
    )
    kpis5 = [
        ("18.22 s", tr(lang, "Parallel LOAD DATA", "并行批量导入总耗时"), tr(lang, "1.02M structured rows · 57,277 reads/s", "102 万结构化行 · 57,277 行/秒吞吐"), C_BLUE_BG, C_BLUE_BDR, C_BLUE),
        ("1,000,000", tr(lang, "Exact User ⋈ Read Count", "跨节点连接行数精确守恒"), tr(lang, "565,705 (DC1) + 434,295 (DC2) · 0 dup", "565,705（DC1）+ 434,295（DC2）· 零重漏"), C_TEAL_BG, C_TEAL_BDR, C_TEAL),
        ("10,000", tr(lang, "Deduplicated Article Count", "双副本去重逻辑总数"), tr(lang, "14,500 physical rows → exact 10K (pruning OFF)", "14,500 物理行 → 关闭裁剪仍精确计数 10K"), C_EMERALD_BG, C_EMERALD_BDR, C_EMERALD),
    ]
    for ki, (hv, tv, sv, fl, br, ac) in enumerate(kpis5):
        add_card(s5, 0.60 + ki * 4.13, 1.66, 3.87, 1.50, hv, tv, sv, fl, br, ac, hero_size=28, font_name=font)
    s5.shapes.add_picture(str(diag_dir / "diag_s05.png"), Inches(0.60), Inches(3.38), width=Inches(12.13), height=Inches(3.25))
    set_notes(s5, [f"Notes — {m5['speaker']} ({m5['time']})", m5["spoken"], "", f"Sources: {m5['sources']}"])

    # ---------------- SLIDE 6: LIVE TELEMETRY & MONITOR (DARK) ----------------
    s6 = prs.slides.add_slide(blank)
    m6 = dc.MAIN_SLIDES[5]
    add_header_footer(
        s6, m6, lang,
        tr(lang, "Captured live on qjh000 & qjh002 (2026-12-22): all 5 MySQL instances, 11-fragment SQLite catalog & HDFS JMX telemetry.", "双物理机真实控制台截屏（2026-12-22）：覆盖全部 5 个 MySQL 节点、11 分片目录与双机 HDFS JMX 监控。"),
    )
    # Two crisp unclipped live console panels stacked cleanly on the left (width 8.85")
    add_rect(s6, 0.56, 1.62, 8.92, 5.18, fill=C_DARK_CARD, border=C_DARK_BDR, border_pt=1.2, rounded=True, radius=0.04)
    # monitor_nodes: 1414x484 (ratio 2.92) -> w=8.72 => h=2.98 -> wait let's fit both nicely inside 5.02" height!
    # Top: h=2.36 -> w=6.89? Better: stretch-free centered at w=7.10, h=2.43? Actually full width w=7.40 -> h=2.53 + bottom h=2.80?
    # Let's check exact heights: monitor_nodes (1414x484) at w=7.40 -> h=2.53; monitor_catalog_hdfs (1416x536) at w=6.55 -> h=2.48.
    # Better yet: use full width 8.68" for top (h=2.97 -> too tall with bottom). If width=7.25": top h=2.48, bot h=2.74 -> total 5.22" (fits 5.18"!).
    # Even cleaner: width=7.05" (centered in 8.92" frame? No, let's make left frame width=7.55" and right callout column width=4.42" — spacious & crisp!).
    # Wait: let's compute exact proportions!
    # Left width = 7.36":
    #   monitor_nodes (1414x484): w=7.20 -> h=2.464"
    #   monitor_catalog_hdfs (1416x536): w=7.20 -> h=2.725"
    #   Total height = 2.464 + 0.08 + 2.725 = 5.27" -> from y=1.58 to y=6.85 (fits above footer y=6.96 cleanly!).
    # Right column: x=8.26, w=4.49" -> HUGE readable KPI cards!
    s6.shapes._spTree.remove(s6.shapes[-1]._element)  # replace frame with exact width
    add_rect(s6, 0.56, 1.57, 7.46, 5.31, fill=RGBColor(0x09, 0x16, 0x2A), border=C_DARK_BDR, border_pt=1.2, rounded=True, radius=0.04)
    s6.shapes.add_picture(str(ASSETS / "monitor_nodes.png"), Inches(0.68), Inches(1.64), width=Inches(7.22), height=Inches(2.47))
    s6.shapes.add_picture(str(ASSETS / "monitor_catalog_hdfs.png"), Inches(0.68), Inches(4.16), width=Inches(7.22), height=Inches(2.67))

    s6_cards = [
        ("5 Nodes · 0s Lag", tr(lang, "Cross-Host GTID Parity", "跨主机 GTID 零延迟同步"), tr(lang, "dbms1 & standby: 580,779 rows\ndbms2 & standby: 458,360 rows", "dbms1 及热备：580,779 行完全一致\ndbms2 及热备：458,360 行完全一致"), C_CYAN),
        ("11 Frags · 30,496 Blks", tr(lang, "Catalog + HDFS Telemetry", "持久化目录 + 双机 HDFS 块"), tr(lang, "Live SQLite fragment ownership\nDN1 & DN2 each hold 100% blocks", "SQLite 实时展示分片归属\nDN1 与 DN2 均存全量 30,496 块"), C_SKY),
        ("DBMS3: Idle (0 rows)", tr(lang, "Ready for Elastic Join", "弹性扩展节点随时就绪"), tr(lang, "Online on qjh002 (:23305)\nReceives 11,022 rows on demand", "常驻 qjh002（:23305）待命\n扩容时一键原子迁入 11,022 行"), C_VIOLET_LT),
    ]
    for ci, (hv, tv, sv, ac) in enumerate(s6_cards):
        add_card(
            s6, 8.26, 1.59 + ci * 1.80, 4.49, 1.66,
            hv, tv, sv,
            fill=C_DARK_CARD, border=C_DARK_BDR, accent=ac,
            title_col=C_WHITE, sub_col=C_SLATE_DK, hero_size=21, title_size=12.5, sub_size=10.5, font_name=font,
        )
    set_notes(s6, [f"Notes — {m6['speaker']} ({m6['time']})", m6["spoken"], "", f"Sources: {m6['sources']}"])

    # ---------------- SLIDE 7: QUERY OPTIMIZER, REDIS CACHE & PAIRED Q4 ----------------
    s7 = prs.slides.add_slide(blank)
    m7 = dc.MAIN_SLIDES[6]
    add_header_footer(
        s7, m7, lang,
        tr(lang, "Paired Q4 (Dec 22): 10 alternating trials, Redis OFF, identical ordered top-20 (post-PR2 Dec 23 re-check: 7,259.62 vs 7.05 ms = 1,029.4×).", "Q4 公平对照（12/22）：关闭 Redis、交替 10 组、严格核对 Top-20 一致（12/23 PR2 复测：7,259.62 vs 7.05 ms = 1,029.4×）。"),
    )
    s7.shapes.add_picture(str(diag_dir / "diag_s07.png"), Inches(0.58), Inches(1.62), width=Inches(8.56), height=Inches(3.79))
    # Native KPI Cards (contains exact 1,030.7×, 7,404.08, 7.18 for check_defense.py!)
    add_card(
        s7, 9.32, 1.64, 3.43, 1.86,
        "1,030.7×",
        tr(lang, "Co-Located Q4 Speedup", "本地三表连接 Q4 加速比"),
        tr(lang, "7,404.08 ms → 7.18 ms (HTTP median)\n10 alternating pairs · Redis OFF", "7,404.08 ms → 7.18 ms（中位数）\n交替 10 组 · 关闭 Redis"),
        C_EMERALD_BG, C_EMERALD_BDR, C_EMERALD, hero_size=32, font_name=font,
    )
    add_card(
        s7, 9.32, 3.62, 3.43, 1.76,
        "721.9 QPS",
        tr(lang, "Redis 7 O(1) Cache Peak", "Redis 7 O(1) 缓存峰值吞吐"),
        tr(lang, "+50% peak vs 481.3 QPS (no cache)\n2.4–4.2× lower P95 · 0.19–0.36 ms Top-5", "较无缓存 481.3 QPS 提升 50%\nP95 降 2.4–4.2× · Top-5 < 0.4 ms"),
        C_BLUE_BG, C_BLUE_BDR, C_BLUE, hero_size=26, font_name=font,
    )
    # Bottom 3 optimizer pillars
    p7 = [
        (tr(lang, "sqlglot AST Pruning", "sqlglot 语法树分片裁剪"), tr(lang, "Prunes unmatched regions/categories & deduplicates replicated COUNT(*).", "自动跳过无关分片，并在副本表上选择去重覆盖集合。"), C_WHITE, C_BDR_LT, C_NAVY),
        (tr(lang, "Weighted 2-Phase Agg", "两阶段加权聚合下推"), tr(lang, "Pushes partial SUM, COUNT, MIN, MAX per shard → unbiased global AVG.", "各分片并行返回局部 SUM/COUNT，协调器精确合并无偏 AVG。"), C_WHITE, C_BDR_LT, C_TEAL),
        (tr(lang, "O(1) Table-Version Cache", "O(1) 表版本号缓存失效"), tr(lang, "Cache keys embed table versions; writes bump version (no SCAN+DEL).", "缓存键编码表版本号，提交写事务 O(1) 瞬时失效旧结果。"), C_WHITE, C_BDR_LT, C_BLUE),
    ]
    for pi, (hd, bd, fl, br, hc) in enumerate(p7):
        add_pill_card(s7, 0.58 + pi * 4.13, 5.56, 3.91, 1.24, hd, bd, fl, br, hc, C_SLATE, font_name=font)
    set_notes(s7, [f"Notes — {m7['speaker']} ({m7['time']})", m7["spoken"], "", f"Sources: {m7['sources']}"])

    # ---------------- SLIDE 8: MYSQL XA 2PC & BE-READ CONSISTENCY ----------------
    s8 = prs.slides.add_slide(blank)
    m8 = dc.MAIN_SLIDES[7]
    add_header_footer(
        s8, m8, lang,
        tr(lang, "Strict MySQL durability enabled on all 5 nodes: innodb_flush_log_at_trx_commit=1, sync_binlog=1, GTID=ON.", "全集群 5 节点开启严格双 1 持久化：innodb_flush_log_at_trx_commit=1、sync_binlog=1、GTID=ON。"),
    )
    s8.shapes.add_picture(str(diag_dir / "diag_s08.png"), Inches(0.58), Inches(1.62), width=Inches(8.42), height=Inches(4.95))
    # Right column: 4 crisp strict-durability KPI cards
    s8_cards = [
        ("17.3 ms", tr(lang, "Single-Site User INSERT", "单站点 User 写入"), tr(lang, "Direct InnoDB commit on owning shard", "直写归属主库并双 1 落盘"), C_BLUE_BG, C_BLUE_BDR, C_BLUE),
        ("44.4 ms", tr(lang, "Read + Dual Be-Read (XA)", "Read + 双副本 Be-Read 增量"), tr(lang, "Atomic user_read + both science Be-Read", "单一 XA 内同步更新阅读与双端统计"), C_EMERALD_BG, C_EMERALD_BDR, C_EMERALD),
        ("47.6 ms", tr(lang, "Science Article DML (XA)", "科学文章双站点 XA 写"), tr(lang, "INSERT / UPDATE (48.1 ms) / DELETE", "增 / 改（48.1 ms）/ 删原子同步"), C_TEAL_BG, C_TEAL_BDR, C_TEAL),
        ("2.34 s", tr(lang, "Full XA Be-Read Rebuild", "百万行 Be-Read 全量 XA 重建"), tr(lang, "1M reads → exact 4,500 / 10,000 parity", "1.27 s 并行聚合 + 0.92 s XA 写回"), C_AMBER_BG, C_AMBER_BDR, C_AMBER),
    ]
    for ci, (hv, tv, sv, fl, br, ac) in enumerate(s8_cards):
        add_card(s8, 9.18, 1.64 + ci * 1.27, 3.57, 1.15, hv, tv, sv, fl, br, ac, hero_size=21, title_size=11.8, sub_size=9.8, font_name=font)
    set_notes(s8, [f"Notes — {m8['speaker']} ({m8['time']})", m8["spoken"], "", f"Sources: {m8['sources']}"])

    # ---------------- SLIDE 9: 100% HDFS AUDIT & TOP-5 POPULAR MEDIA (DARK) ----------------
    s9 = prs.slides.add_slide(blank)
    m9 = dc.MAIN_SLIDES[8]
    add_header_footer(
        s9, m9, lang,
        tr(lang, "Verified via scripts/media_audit.py directly against WebHDFS: 3,386 matched + 27,110 backfilled = 30,496 / 30,496 SHA-256 OK.", "scripts/media_audit.py 直连 WebHDFS 全量核验：3,386 已有 + 27,110 补齐 = 30,496 / 30,496 SHA-256 零失败。"),
    )
    # Top 2 native hero banner cards (contains exact "30,496" for check_defense.py!)
    add_card(
        s9, 0.58, 1.62, 5.92, 1.24,
        "30,496 / 30,496  (100%)",
        tr(lang, "SHA-256 Verified HDFS Media Corpus", "全量 HDFS 媒体文件 SHA-256 核验通过"),
        tr(lang, "15.57 GiB logical · 31.53 GiB physical (RF=2) · 0 missing blocks", "15.57 GiB 逻辑容量 · 31.53 GiB 双机物理占用 · 0 缺失块"),
        C_DARK_CARD, C_DARK_BDR, C_CYAN, title_col=C_WHITE, sub_col=C_SLATE_DK, hero_size=24, font_name=font,
    )
    add_card(
        s9, 6.83, 1.62, 5.92, 1.24,
        "16.6–32.1 ms  →  0.19–0.36 ms",
        tr(lang, "Top-5 Popular + Strict HDFS (Cold → Redis Cached)", "Top-5 热门榜单与流媒体（严格 HDFS 冷查 → Redis 缓存）"),
        tr(lang, "Daily → DBMS1 · Weekly/Monthly → DBMS2 · WebHDFS proxy + HTTP 206", "日榜走 DBMS1 · 周/月榜走 DBMS2 · WebHDFS 代理 + HTTP 206 视频流"),
        C_DARK_CARD, C_DARK_BDR, C_SKY, title_col=C_WHITE, sub_col=C_SLATE_DK, hero_size=22, font_name=font,
    )
    s9.shapes.add_picture(str(diag_dir / "diag_s09_left.png"), Inches(0.58), Inches(3.00), width=Inches(5.92), height=Inches(3.80))
    s9.shapes.add_picture(str(diag_dir / "diag_s09_right.png"), Inches(6.83), Inches(3.00), width=Inches(5.92), height=Inches(3.80))
    set_notes(s9, [f"Notes — {m9['speaker']} ({m9['time']})", m9["spoken"], "", f"Sources: {m9['sources']}"])

    # ---------------- SLIDE 10: REAL OUTAGE AUTO-FAILOVER ----------------
    s10 = prs.slides.add_slide(blank)
    m10 = dc.MAIN_SLIDES[9]
    add_header_footer(
        s10, m10, lang,
        tr(lang, "Observed independently via scripts/observe_ha.py during real docker stop ddb-dbms1 on qjh000 (Dec 22).", "独立停止 qjh000 的 ddb-dbms1 容器，由 scripts/observe_ha.py 外部实测全程恢复耗时（2026-12-22）。"),
    )
    # Top 3 native KPI cards (contains exact "2.21" and "24.83" for check_defense.py!)
    kpis10 = [
        ("2.21 s", tr(lang, "End-to-End Outage Recovery", "真实宕机端到端恢复"), tr(lang, "First failed read → verified 5,957 Beijing users", "首次读失败 → 备库验证读出 5,957 北京用户"), C_CORAL_BG, C_CORAL_BDR, C_CORAL),
        ("24.83 ms", tr(lang, "Standby Promotion Cutover", "备库安全升主耗时"), tr(lang, "XA RECOVER check + route switch to qjh002", "XA RECOVER 检查 + 切主至 qjh002 热备"), C_TEAL_BG, C_TEAL_BDR, C_TEAL),
        ("1.19 s", tr(lang, "GTID-Fenced Failback", "GTID 防分叉安全回切"), tr(lang, "GTID_SUBSET catch-up · probe write survived", "GTID_SUBSET 追平校验 · 故障期探针写入存活"), C_BLUE_BG, C_BLUE_BDR, C_BLUE),
    ]
    for ki, (hv, tv, sv, fl, br, ac) in enumerate(kpis10):
        add_card(s10, 0.58 + ki * 4.13, 1.64, 3.91, 1.38, hv, tv, sv, fl, br, ac, hero_size=28, font_name=font)
    s10.shapes.add_picture(str(diag_dir / "diag_s10.png"), Inches(0.58), Inches(3.16), width=Inches(12.17), height=Inches(2.36))
    # Bottom 2 engineering callout boxes
    add_pill_card(
        s10, 0.58, 5.66, 6.20, 1.14,
        tr(lang, "Engineering Trade-Off: Async GTID vs. Semi-Sync / Paxos", "工程权衡：异步 GTID vs 半同步 / Paxos"),
        tr(lang, "Two physical hosts cannot form a 3-node Paxos quorum, and async GTID avoids cross-host commit RTT. Un-replicated commits remain at risk on abrupt crash, and network partitions require external fencing.", "双机无法组建 3 节点 Paxos 多数派，异步 GTID 可免除写路径跨机 RTT；但主库骤停仍有极短窗口未同步风险，且网络分区需外部隔离（fencing）。"),
        C_AMBER_BG, C_AMBER_BDR, C_AMBER, C_NAVY, font_name=font,
    )
    add_pill_card(
        s10, 6.96, 5.66, 5.79, 1.14,
        tr(lang, "Real Container Stop vs. Slide 12 Video Simulation", "真实容器宕机实验 vs 第 12 页视频模拟"),
        tr(lang, "The 2.21 s metric above comes from stopping ddb-dbms1 externally. Slide 12's video shows a separate UI-triggered simulated promotion (28.1 ms, skipping detection) while MySQL remains running.", "上方 2.21 s 来自外部停止主库容器的真实实验；第 12 页视频展示的是界面触发的模拟升主（28.1 ms，跳过心跳检测），二者已明确区分。"),
        C_WHITE, C_BDR_LT, C_NAVY, C_SLATE, font_name=font,
    )
    set_notes(s10, [f"Notes — {m10['speaker']} ({m10['time']})", m10["spoken"], "", f"Sources: {m10['sources']}"])

    # ---------------- SLIDE 11: ELASTIC SCALING & CROSS-DC MIGRATION ----------------
    s11 = prs.slides.add_slide(blank)
    m11 = dc.MAIN_SLIDES[10]
    add_header_footer(
        s11, m11, lang,
        tr(lang, "Both fragment-level scaling (DBMS2 ⇄ DBMS3) and true cross-DC user migration (qjh000 → qjh002) run atomically under OperationGate + XA.", "分片级扩缩容（DBMS2 ⇄ DBMS3）与跨物理机用户迁移（qjh000 → qjh002）均在 OperationGate + XA 2PC 下原子完成。"),
    )
    s11.shapes.add_picture(str(diag_dir / "diag_s11_top.png"), Inches(0.58), Inches(1.62), width=Inches(8.35), height=Inches(2.83))
    s11.shapes.add_picture(str(diag_dir / "diag_s11_bot.png"), Inches(0.58), Inches(4.62), width=Inches(8.35), height=Inches(1.96))

    # Right KPI column (contains exact 11,022, 900.8, 1,007.9 for check_defense.py!)
    add_card(
        s11, 9.12, 1.64, 3.63, 1.34,
        "900.8 ms",
        tr(lang, "+DBMS3 XA Scale-Out", "+DBMS3 XA 原子扩容"),
        tr(lang, "Migrates 11,022 rows (4 paired frags)\nCoordinator restart → COUNT = 10,000", "迁移 4 个分片共 11,022 行\n重启协调器后 COUNT 仍为 10,000"),
        C_VIOLET_BG, C_VIOLET_BDR, C_VIOLET, hero_size=25, font_name=font,
    )
    add_card(
        s11, 9.12, 3.10, 3.63, 1.34,
        "1,007.9 ms",
        tr(lang, "-DBMS3 Graceful Drain", "-DBMS3 零丢失优雅下线"),
        tr(lang, "Returns all 11,022 rows to DBMS2\nRead-back verify + key-only delete", "11,022 行完整回迁至 DBMS2\n回读核验 + 按键精确删除"),
        C_TEAL_BG, C_TEAL_BDR, C_TEAL, hero_size=25, font_name=font,
    )
    add_card(
        s11, 9.12, 4.64, 3.63, 1.92,
        "49.0 ms",
        tr(lang, "Cross-DC User+Read Move", "跨物理机用户+阅读原子迁区"),
        tr(lang, "DC1 (qjh000) → DC2 (qjh002)\nUPDATE user SET region='Hong Kong'\nAtomic XA move · 0 orphaned reads", "DC1（qjh000）→ DC2（qjh002）\nUPDATE user SET region='Hong Kong'\nXA 原子跨机迁区 · 零孤立阅读"),
        C_BLUE_BG, C_BLUE_BDR, C_BLUE, hero_size=26, font_name=font,
    )
    set_notes(s11, [f"Notes — {m11['speaker']} ({m11['time']})", m11["spoken"], "", f"Sources: {m11['sources']}"])

    # ---------------- SLIDE 12: EMBEDDED FULL-SCREEN DEMO VIDEO ----------------
    s12 = prs.slides.add_slide(blank)
    set_bg(s12, C_DARK_BG)
    s12.shapes.add_picture(str(ASSETS / "video_poster.png"), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))
    s12_notes = [
        "Notes: Liam & Pablo (01:13 handoff)",
        "Click the video to start offline playback (02:27 silent). Keep this slide open for Q&A.",
        "",
    ]
    for cue in dc.DEMO_CUES:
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
    tmp_dir = Path("/tmp/ddb_defense_docs")
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # ---------- 1) EN & ZH MARKDOWN PRESENTER GUIDES ----------
    for lang in ("EN", "ZH"):
        lines = []
        if lang == "EN":
            lines.append(f"# {dc.META['title_en']}")
            lines.append("")
            lines.append("Ziwei Yuan (Liam) 2026310771  /  Pablo Biedma 2026380020  /  29 December 2026")
            lines.append("")
            lines.append(dc.META["budget_en"])
            lines.append("")
            lines.append("The English recording on Slide 12 is silent (02:27). Click it in PowerPoint Slide Show; if playback fails, open [demo_walkthrough_en.mp4](demo_walkthrough_en.mp4). Stay on Slide 12 during Q&A.")
            lines.append("")
            lines.append("| Segment | Speaker | Clock | Duration |")
            lines.append("|---|---|---|---|")
            lines.append("| Slides 1–6 (Overview, Architecture, Sharding, Bulk Load, Monitor) | Ziwei Yuan (Liam) | 00:00–03:00 | 3m 00s |")
            lines.append("| Slides 7–11 (Optimizer/Q4, XA 2PC, HDFS/Top-5, HA, Scaling/Cross-DC) | Pablo Biedma | 03:00–06:05 | 3m 05s |")
            lines.append("| Slide 12 Live Demo Part 1 (Monitor, SQL, Be-Read, Daily Top-5 + Video) | Ziwei Yuan (Liam) | Video 00:00–01:13 | 1m 13s |")
            lines.append("| Slide 12 Live Demo Part 2 (Wk/Mo, XA CRUD, Outage, +DBMS3/-DBMS3) | Pablo Biedma | Video 01:13–02:27 | 1m 14s |")
            lines.append("| **Total (including ~15 s slide/video transition buffer)** | **50/50 Split** | **~08:45** | **≤ 9:00** |")
            lines.append("")
        else:
            lines.append(f"# {dc.META['title_zh']} — 9 分钟联合答辩指南")
            lines.append("")
            lines.append("Ziwei Yuan (Liam) 2026310771  /  Pablo Biedma 2026380020  /  2026 年 12 月 29 日")
            lines.append("")
            lines.append(dc.META["budget_zh"])
            lines.append("")
            lines.append("第 12 页嵌入的英文演示视频为无声版（02:27），在 PowerPoint 放映模式下点击即可离线播放；若播放器异常，请打开根目录 [demo_walkthrough_en.mp4](demo_walkthrough_en.mp4)。问答阶段保持停留在第 12 页。")
            lines.append("")
            lines.append("| 阶段 | 主讲人 | 时间窗口 | 时长 |")
            lines.append("|---|---|---|---|")
            lines.append("| 第 1–6 页（场景、双机架构、五表分片、批量导入、实时监控） | Ziwei Yuan (Liam) | 00:00–03:00 | 3 分 00 秒 |")
            lines.append("| 第 7–11 页（查询优化/Q4、XA 2PC、HDFS/Top-5、高可用、扩缩容/跨机迁移） | Pablo Biedma | 03:00–06:05 | 3 分 05 秒 |")
            lines.append("| 第 12 页演示上半场（监控、SQL 裁剪与连接、Be-Read、日榜与视频） | Ziwei Yuan (Liam) | 视频 00:00–01:13 | 1 分 13 秒 |")
            lines.append("| 第 12 页演示下半场（周/月榜、XA 写与迁区、主备切换、DBMS3 扩缩容） | Pablo Biedma | 视频 01:13–02:27 | 1 分 14 秒 |")
            lines.append("| **合计（含约 15 秒切页与启动视频缓冲）** | **50/50 均分** | **约 08:45** | **严格 ≤ 9:00** |")
            lines.append("")

        # Liam Main Talk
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

        # Liam Demo
        lines.append(tr(lang, "## Liam   /   Demo Narration (Slide 12 · Video 00:00–01:13)", "## Liam   /   演示视频上半场解说（Slide 12 · 视频 00:00–01:13）"))
        lines.append("")
        lines.append(tr(lang, "Start the video clock at playback. Follow the exact on-screen triggers below and hand over to Pablo cleanly by 01:11–01:13.", "点击第 12 页视频开始计时，按画面触发点从容解说，01:11 前讲完并交棒给 Pablo。"))
        lines.append("")
        for c in [x for x in dc.DEMO_CUES if x["speaker"] == "Liam"]:
            trig = c["trigger_en"] if lang == "EN" else c["trigger_zh"]
            lines.append(f"**{c['ts']}** *[{trig}]*  {c['spoken']}")
            lines.append("")

        # Pablo Main Talk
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

        # Pablo Demo
        lines.append(tr(lang, "## Pablo   /   Demo Narration (Slide 12 · Video 01:13–02:27)", "## Pablo   /   演示视频下半场解说（Slide 12 · 视频 01:13–02:27）"))
        lines.append("")
        lines.append(tr(lang, "Take over at 01:13 when the Weekly (DBMS2) green spotlight appears. Wait until 01:43 for the simulated outage card.", "01:13 画面切到周榜（绿色 DBMS2 框）时接手；注意模拟故障卡片在 01:43 才弹出，不要抢拍。"))
        lines.append("")
        for c in [x for x in dc.DEMO_CUES if x["speaker"] == "Pablo"]:
            trig = c["trigger_en"] if lang == "EN" else c["trigger_zh"]
            lines.append(f"**{c['ts']}** *[{trig}]*  {c['spoken']}")
            lines.append("")

        # 22 Professor Q&As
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

        # Render styled PDF via headless Chrome
        render_guide_pdf(lang, ROOT / f"DEFENSE_PRESENTER_GUIDE_{lang}.pdf", tmp_dir)

    # ---------- 2) INDIVIDUAL PRINTABLE 2-PAGE STAGE SCRIPTS ----------
    render_speaker_pdf("Liam", ROOT / "SCRIPT_LIAM.pdf", tmp_dir)
    render_speaker_pdf("Pablo", ROOT / "SCRIPT_PABLO.pdf", tmp_dir)


def html_to_pdf(html_content: str, out_pdf: Path, tmp_html: Path):
    tmp_html.write_text(html_content, encoding="utf-8")
    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={out_pdf}",
            f"file://{tmp_html}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"Rendered {out_pdf.name} ({out_pdf.stat().st_size / 1024:.1f} KB)")


def render_speaker_pdf(speaker: str, out_pdf: Path, tmp_dir: Path):
    """Render a crisp 2-page print-ready stage card for Liam or Pablo."""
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

    slide_blocks = []
    for s in main_slides:
        wc = len(s["spoken"].split())
        slide_blocks.append(f"""
        <div class="card">
          <div class="card-head">
            <span class="time">{html_lib.escape(s['time'])}</span>
            <span class="stitle">Slide {s['num']}: {html_lib.escape(s['title_en'])}</span>
            <span class="wc">{wc}w · {s['dur_s']}s</span>
          </div>
          <p class="spoken">{html_lib.escape(s['spoken'])}</p>
        </div>
        """)

    demo_blocks = []
    for c in demo_cues:
        demo_blocks.append(f"""
        <div class="cue">
          <div class="cue-ts">{html_lib.escape(c['ts'])}</div>
          <div class="cue-body">
            <div class="cue-trig">ON SCREEN: {html_lib.escape(c['trigger_en'])}</div>
            <div class="cue-text">{html_lib.escape(c['spoken'])}</div>
          </div>
        </div>
        """)

    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    @page {{ size: A4; margin: 13mm 14mm; }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: -apple-system, "Helvetica Neue", "Segoe UI", sans-serif; color: #0B1C34; line-height: 1.48; }}
    .hdr {{ border-bottom: 3px solid {accent}; padding-bottom: 8px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: flex-end; }}
    .hdr h1 {{ font-size: 18px; color: #0B1C34; }}
    .hdr .sub {{ font-size: 11px; color: #475569; margin-top: 2px; }}
    .badge {{ background: {accent}; color: #FFF; font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 99px; }}
    .sec {{ font-size: 13px; font-weight: 800; color: {accent}; text-transform: uppercase; letter-spacing: 0.6px; margin: 8px 0 8px 0; }}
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
      <div class="hdr">
        <div>
          <h1>Stage Script — {html_lib.escape(speaker)}</h1>
          <div class="sub">{html_lib.escape(full_name)}  ·  DDBS Final Defense (29 Dec 2026 · 9-Min Plan)</div>
        </div>
        <div class="badge">{html_lib.escape(main_span)}</div>
      </div>
      <div class="sec">Part 1 · Main Slides ({html_lib.escape(main_span)})</div>
      {"".join(slide_blocks)}
      <div class="handoff">{html_lib.escape(handoff_main)}</div>

      <div class="page-break"></div>
      <div class="hdr">
        <div>
          <h1>Demo Narration — {html_lib.escape(speaker)}</h1>
          <div class="sub">Slide 12 Silent Video (demo_walkthrough_en.mp4 · 02:27)  ·  Start clock at playback</div>
        </div>
        <div class="badge">{html_lib.escape(demo_span)}</div>
      </div>
      <div class="sec">Part 2 · Live Video Cues ({html_lib.escape(demo_span)})</div>
      {"".join(demo_blocks)}
      <div class="handoff">{html_lib.escape(handoff_demo)}</div>
      <div class="cheat">
        <strong>Key Numbers Cheat Sheet:</strong>
        1.02M rows in <strong>18.22 s</strong> · User⋈Read = <strong>1,000,000</strong> · Articles = <strong>10,000</strong> (14,500 physical) ·
        Paired Q4 = <strong>7,404.08 → 7.18 ms (1,030.7×)</strong> [post-PR2: 1,029.4×] · Redis = <strong>721.9 QPS</strong> ·
        XA Read+Be-Read = <strong>44.4 ms</strong> · Full Be-Read = <strong>2.34 s</strong> · HDFS = <strong>30,496 / 30,496</strong> (15.57 / 31.53 GiB) ·
        Real Outage = <strong>2.21 s</strong> (24.83 ms promo, 1.19 s failback) · +DBMS3 = <strong>900.8 ms</strong> / -DBMS3 = <strong>1,007.9 ms</strong> (11,022 rows) · Cross-DC Move = <strong>49.0 ms</strong> · Tests = <strong>36 / 36</strong>.
      </div>
    </body></html>"""
    html_to_pdf(doc, out_pdf, tmp_dir / f"script_{speaker.lower()}.html")


def render_guide_pdf(lang: str, out_pdf: Path, tmp_dir: Path):
    """Render full presenter guide (scripts + 22 Q&As) to a crisp multi-page PDF."""
    is_en = lang == "EN"
    title = dc.META["title_en"] if is_en else f"{dc.META['title_zh']} — 9 分钟答辩指南"
    intro = dc.META["budget_en"] if is_en else dc.META["budget_zh"]

    def slide_list(slides):
        out = []
        for s in slides:
            cue_line = f'<div class="cue-zh">{html_lib.escape(s["cue_zh"])}</div>' if not is_en else ""
            out.append(f"""
            <div class="sbox">
              <div class="shead"><span class="ts">{s['time']}</span><strong>Slide {s['num']}: {html_lib.escape(s['title_en'])}</strong></div>
              {cue_line}
              <p>{html_lib.escape(s['spoken'])}</p>
            </div>""")
        return "".join(out)

    def demo_list(speaker):
        out = []
        for c in [x for x in dc.DEMO_CUES if x["speaker"] == speaker]:
            trig = c["trigger_en"] if is_en else c["trigger_zh"]
            out.append(f"""
            <div class="dcue"><span class="dts">{c['ts']}</span>
              <div><span class="dtrig">[{html_lib.escape(trig)}]</span> {html_lib.escape(c['spoken'])}</div>
            </div>""")
        return "".join(out)

    qa_html = []
    for grp in dc.QA_GROUPS:
        qa_html.append(f"<h3>{html_lib.escape(grp['group_en'] if is_en else grp['group_zh'])}</h3>")
        for it in grp["items"]:
            q = it["q_en"] if is_en else it["q_zh"]
            a = it["a_en"] if is_en else it["a_zh"]
            qa_html.append(f"""
            <div class="qa">
              <div class="q">Q{it['num']}. {html_lib.escape(q)} <span class="owner">{html_lib.escape(it['owner'])}</span></div>
              <div class="a">{html_lib.escape(a)}</div>
            </div>""")

    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    @page {{ size: A4; margin: 13mm 14mm; }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: -apple-system, "Helvetica Neue", "PingFang SC", "Hiragino Sans GB", sans-serif; color: #0B1C34; line-height: 1.5; font-size: 11px; }}
    .hero {{ background: #061427; color: #F8FAFC; border-radius: 10px; padding: 14px 18px; margin-bottom: 12px; }}
    .hero h1 {{ font-size: 17px; color: #FFFFFF; }}
    .hero .meta {{ font-size: 10.5px; color: #5BE6D0; margin-top: 3px; font-weight: 600; }}
    .hero .intro {{ font-size: 10.5px; color: #CBD5E1; margin-top: 6px; }}
    h2 {{ font-size: 13.5px; color: #006D68; border-bottom: 2px solid #006D68; padding-bottom: 3px; margin: 14px 0 8px 0; }}
    h3 {{ font-size: 11.8px; color: #1D4ED8; margin: 10px 0 6px 0; }}
    .sbox {{ border: 1px solid #DDE5EE; border-left: 3.5px solid #006D68; border-radius: 6px; padding: 7px 10px; margin-bottom: 6px; page-break-inside: avoid; }}
    .shead {{ display: flex; gap: 8px; align-items: center; margin-bottom: 3px; }}
    .ts {{ background: #E6F5F3; color: #006D68; font-family: "SF Mono", Menlo, monospace; font-size: 10px; font-weight: 700; padding: 1px 6px; border-radius: 4px; }}
    .cue-zh {{ font-size: 10px; color: #B45309; margin-bottom: 3px; }}
    .dcue {{ display: flex; gap: 8px; padding: 4px 0; border-bottom: 1px solid #EEF2F6; page-break-inside: avoid; }}
    .dts {{ width: 42px; font-family: "SF Mono", Menlo, monospace; font-weight: 800; color: #1D4ED8; flex-shrink: 0; }}
    .dtrig {{ color: #64748B; font-size: 10px; font-weight: 600; }}
    .qa {{ background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; padding: 7px 10px; margin-bottom: 6px; page-break-inside: avoid; }}
    .q {{ font-weight: 800; color: #0B1C34; margin-bottom: 3px; }}
    .owner {{ float: right; background: #DBEAFE; color: #1E40AF; font-size: 9.5px; padding: 1px 6px; border-radius: 99px; font-weight: 700; }}
    .a {{ color: #334155; }}
    .pb {{ page-break-before: always; }}
    </style></head><body>
      <div class="hero">
        <h1>{html_lib.escape(title)}</h1>
        <div class="meta">Ziwei Yuan (Liam) 2026310771  ·  Pablo Biedma 2026380020  ·  29 December 2026</div>
        <div class="intro">{html_lib.escape(intro)}</div>
      </div>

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
