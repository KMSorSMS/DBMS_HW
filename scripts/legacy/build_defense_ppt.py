#!/usr/bin/env python3
"""
Generate a 100% native editable, GRAPHIC-FIRST, judge-ready 12-slide (~5 min) PowerPoint
defense deck for the Distributed Database Systems Course Project (DDBMS).

Narrative Design:
- Slides 1–3: Cover, Assignment Inputs & 9/9 Blueprint, Two-Host Physical Architecture.
- Slides 4–10: Purposeful Systems Engineering Arc — every slide tackles a deep distributed
  systems design challenge & preemptively answers the toughest professor questions through
  clean native PowerPoint graphics (zero prose walls, zero robotic Q&A formatting):
    4. Co-located Placement & 2-Level Dynamic Catalog (Why these invariants?)
    5. Streaming Parallel Bulk Load & Amdahl/NameNode Sweet-Spot Analysis
    6. Zero-Double-Count Set-Cover, 0-Shuffle/Semi-Join & Skew-Safe Algebraic AVG
    7. Parallel ROWA Dual-Write, O(1) Version Cache & 25,000x Traffic Reduction Proof
    8. 99%-Cut Two-Phase Be-Read (GROUP_CONCAT 1MB) & Zero-Transcode HDFS Video Proxy
    9. Cross-Host GTID Failover (20 ms) & Reverse-GTID WAIT_FOR_EXECUTED_GTID_SET (RPO=0)
   10. Dependency-Ordered Scaling (be_read BEFORE article) & Co-Migrated Cross-DC Updates
- Slide 11: 9/9 Verified Scorecard + 4 Honest Empirical Bottlenecks -> Production Upgrades
- Slide 12: Embedded 1080p MP4 Demo Video + 6-Chapter Timecode Index & Q&A
"""

from __future__ import annotations

# Historical layout only. Edit the root PPTX files for the current defense.

import os
from typing import List, Optional, Tuple

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_PPTX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Historical_ZH.pptx")

FIG_BULK = os.path.join(BASE_DIR, "report/figures/fig1_bulkload_hdfs.png")
FIG_ABLATION = os.path.join(BASE_DIR, "report/figures/fig2_ablation_queries.png")
FIG_HA_SCALE = os.path.join(BASE_DIR, "report/figures/fig5_ha_scaling.png")
CROP_UI_TOP5 = os.path.join(BASE_DIR, "slides_assets/crop_ui_top5_video.png")
CROP_UI_HA = os.path.join(BASE_DIR, "slides_assets/crop_ui_failover.png")
POSTER_MONITOR = os.path.join(BASE_DIR, "report/figures/ui/ui_01_monitor.png")
VIDEO_ZH = os.path.join(BASE_DIR, "demo_walkthrough.mp4")

# Semantic Color System ("清爽专业风")
C_BG = RGBColor(0xF8, 0xFA, 0xFC)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_INK = RGBColor(0x0F, 0x17, 0x2A)
C_MUTED = RGBColor(0x47, 0x55, 0x69)
C_GRAY_BG = RGBColor(0xF1, 0xF5, 0xF9)
C_BORDER = RGBColor(0xCB, 0xD5, 0xE1)
C_BORDER_SOFT = RGBColor(0xE2, 0xE8, 0xF0)

C_BLUE = RGBColor(0x25, 0x63, 0xEB)
C_BLUE_DARK = RGBColor(0x1E, 0x3A, 0x8A)
C_BLUE_BG = RGBColor(0xEF, 0xF6, 0xFF)
C_BLUE_BD = RGBColor(0x93, 0xC5, 0xFD)

C_TEAL = RGBColor(0x0F, 0x76, 0x6E)
C_TEAL_BG = RGBColor(0xF0, 0xFD, 0xFA)
C_TEAL_BD = RGBColor(0x5E, 0xEA, 0xD4)

C_AMBER = RGBColor(0xD9, 0x77, 0x06)
C_AMBER_BG = RGBColor(0xFF, 0xFB, 0xEB)
C_AMBER_BD = RGBColor(0xFC, 0xD3, 0x4D)

C_PURPLE = RGBColor(0x6D, 0x28, 0xD9)
C_PURPLE_BG = RGBColor(0xF5, 0xF3, 0xFF)
C_PURPLE_BD = RGBColor(0xC4, 0xB5, 0xFD)

C_EMERALD = RGBColor(0x05, 0x96, 0x69)
C_EMERALD_BG = RGBColor(0xEC, 0xFD, 0xF5)
C_EMERALD_BD = RGBColor(0x6E, 0xE7, 0xB7)

C_ROSE = RGBColor(0xE1, 0x1D, 0x48)
C_ROSE_BG = RGBColor(0xFF, 0xF1, 0xF2)
C_ROSE_BD = RGBColor(0xFD, 0xA4, 0xAF)

C_DARK_FRAME = RGBColor(0x0F, 0x17, 0x2A)
FONT_ZH = "PingFang SC"
TOTAL_PAGES = 12


# ---------------------------------------------------------------------------
# Native Vector Primitives & Semantic Visual Icons
# ---------------------------------------------------------------------------

def set_font(run, size_pt: float, color: RGBColor = C_INK, bold: bool = False, name: str = FONT_ZH):
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rPr.append(el)
        el.set("typeface", name)


def set_dash(shape, dash_val: str = "dash"):
    ln = shape.line._get_or_add_ln()
    prstDash = ln.find(qn("a:prstDash"))
    if prstDash is None:
        prstDash = OxmlElement("a:prstDash")
        ln.append(prstDash)
    prstDash.set("val", dash_val)


def add_shadow(shape, blur_pt: float = 6.0, dist_pt: float = 2.0, alpha: int = 14000):
    spPr = shape._element.spPr
    effectLst = spPr.find(qn("a:effectLst"))
    if effectLst is None:
        effectLst = OxmlElement("a:effectLst")
        spPr.append(effectLst)
    outerShdw = OxmlElement("a:outerShdw")
    outerShdw.set("blurRad", str(int(blur_pt * 12700)))
    outerShdw.set("dist", str(int(dist_pt * 12700)))
    outerShdw.set("dir", "5400000")
    outerShdw.set("algn", "ctr")
    outerShdw.set("rotWithShape", "0")
    srgbClr = OxmlElement("a:srgbClr")
    srgbClr.set("val", "0F172A")
    a_alpha = OxmlElement("a:alpha")
    a_alpha.set("val", str(alpha))
    srgbClr.append(a_alpha)
    outerShdw.append(srgbClr)
    effectLst.append(outerShdw)


def set_slide_bg(slide, color: RGBColor = C_BG):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_round_rect(
    slide, x: float, y: float, w: float, h: float,
    fill: RGBColor = C_WHITE, border: Optional[RGBColor] = C_BORDER_SOFT,
    border_pt: float = 1.0, radius: float = 0.08, shadow: bool = False, dashed: bool = False,
):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = radius
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if border is not None:
        sh.line.color.rgb = border
        sh.line.width = Pt(border_pt)
        if dashed:
            set_dash(sh, "dash")
    else:
        sh.line.fill.background()
    if shadow:
        add_shadow(sh)
    return sh


def add_rect(slide, x: float, y: float, w: float, h: float, fill: RGBColor, border: Optional[RGBColor] = None, border_pt: float = 0.75):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if border is not None:
        sh.line.color.rgb = border
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    return sh


def add_circle(
    slide, x: float, y: float, d: float,
    fill: RGBColor, border: Optional[RGBColor] = None, border_pt: float = 1.2,
    text: str = "", text_color: RGBColor = C_WHITE, size: float = 12, bold: bool = True,
):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if border is not None:
        sh.line.color.rgb = border
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    if text:
        tf = sh.text_frame
        tf.word_wrap = False
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = text
        set_font(r, size, text_color, bold)
    return sh


def add_db_cylinder(
    slide, x: float, y: float, w: float, h: float,
    title: str, sub: str = "",
    fill: RGBColor = C_BLUE_BG, border: RGBColor = C_BLUE,
    title_col: RGBColor = C_BLUE_DARK, sub_col: RGBColor = C_MUTED,
    title_sz: float = 10.6, sub_sz: float = 8.4, dashed: bool = False,
):
    sh = slide.shapes.add_shape(MSO_SHAPE.CAN, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = 0.22
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.color.rgb = border
    sh.line.width = Pt(1.5)
    if dashed:
        set_dash(sh, "dash")
    add_shadow(sh, blur_pt=4, dist_pt=1.5, alpha=11000)

    cap_h = h * 0.24
    lines = [(title, title_sz, title_col, True)]
    if sub:
        lines.append((sub, sub_sz, sub_col, False))
    add_rich_lines(
        slide, x + 0.04, y + cap_h, w - 0.08, h - cap_h - 0.04,
        lines, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, space_after_pt=1.5,
        margin_lr=0.02, margin_tb=0.01,
    )
    return sh


def add_lightning(slide, x: float, y: float, w: float, h: float, fill: RGBColor = C_AMBER):
    sh = slide.shapes.add_shape(MSO_SHAPE.LIGHTNING_BOLT, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    return sh


def add_cross_badge(slide, cx: float, cy: float, d: float = 0.34, fill: RGBColor = C_ROSE):
    return add_circle(slide, cx - d / 2, cy - d / 2, d, fill=fill, border=C_WHITE, border_pt=1.5, text="✕", text_color=C_WHITE, size=10.5)


def add_check_badge(slide, cx: float, cy: float, d: float = 0.34, fill: RGBColor = C_EMERALD):
    return add_circle(slide, cx - d / 2, cy - d / 2, d, fill=fill, border=C_WHITE, border_pt=1.5, text="✓", text_color=C_WHITE, size=11.5)


def add_hdfs_blocks_icon(slide, x: float, y: float, cols: int = 3, rows: int = 2, bw: float = 0.20, bh: float = 0.16, gap: float = 0.04, fill: RGBColor = C_TEAL):
    for r in range(rows):
        for c in range(cols):
            col_use = fill if (r + c) % 2 == 0 else C_TEAL_BD
            add_round_rect(slide, x + c * (bw + gap), y + r * (bh + gap), bw, bh, fill=col_use, border=C_TEAL, border_pt=0.7, radius=0.18)


def add_textbox(
    slide, x: float, y: float, w: float, h: float, text: str,
    size: float = 12, color: RGBColor = C_INK, bold: bool = False,
    align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, margin_lr: float = 0.04, margin_tb: float = 0.02,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin_lr)
    tf.margin_right = Inches(margin_lr)
    tf.margin_top = Inches(margin_tb)
    tf.margin_bottom = Inches(margin_tb)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    set_font(run, size, color, bold)
    return tb


def add_rich_lines(
    slide, x: float, y: float, w: float, h: float,
    lines: List[Tuple[str, float, RGBColor, bool]],
    align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE, space_after_pt: float = 2.0,
    margin_lr: float = 0.05, margin_tb: float = 0.02,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin_lr)
    tf.margin_right = Inches(margin_lr)
    tf.margin_top = Inches(margin_tb)
    tf.margin_bottom = Inches(margin_tb)
    for idx, (text, sz, col, bld) in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after_pt if idx < len(lines) - 1 else 0)
        run = p.add_run()
        run.text = text
        set_font(run, sz, col, bld)
    return tb


def add_pill(
    slide, x: float, y: float, w: float, h: float, text: str,
    fill: RGBColor = C_BLUE_BG, border: Optional[RGBColor] = C_BLUE_BD,
    text_color: RGBColor = C_BLUE, size: float = 10.2, bold: bool = True,
):
    sh = add_round_rect(slide, x, y, w, h, fill=fill, border=border, border_pt=0.95, radius=0.5)
    tf = sh.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    set_font(run, size, text_color, bold)
    return sh


def add_accent_card(
    slide, x: float, y: float, w: float, h: float,
    accent: RGBColor = C_BLUE, bar_side: str = "top",
    fill: RGBColor = C_WHITE, border: RGBColor = C_BORDER_SOFT, radius: float = 0.08,
):
    card = add_round_rect(slide, x, y, w, h, fill=fill, border=border, border_pt=1.0, radius=radius, shadow=True)
    if bar_side == "top":
        add_rect(slide, x + 0.08, y, w - 0.16, 0.055, fill=accent)
    elif bar_side == "left":
        add_rect(slide, x, y + 0.08, 0.065, h - 0.16, fill=accent)
    return card


def add_arrow(slide, x: float, y: float, w: float, h: float, direction: str = "right", fill: RGBColor = C_BLUE):
    mapping = {
        "right": MSO_SHAPE.RIGHT_ARROW,
        "left": MSO_SHAPE.LEFT_ARROW,
        "down": MSO_SHAPE.DOWN_ARROW,
        "up": MSO_SHAPE.UP_ARROW,
        "lr": MSO_SHAPE.LEFT_RIGHT_ARROW,
    }
    sh = slide.shapes.add_shape(mapping[direction], Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    return sh


def add_header(
    slide, tag: str, title: str, page_num: int,
    tag_w: float = 2.45, tag_fill: RGBColor = C_BLUE_BG,
    tag_bd: RGBColor = C_BLUE_BD, tag_col: RGBColor = C_BLUE,
):
    add_rect(slide, 0, 0, 13.333, 0.065, fill=C_BLUE_DARK)
    add_pill(slide, 0.55, 0.26, tag_w, 0.30, tag, fill=tag_fill, border=tag_bd, text_color=tag_col, size=10.2)
    add_textbox(slide, 0.52, 0.60, 8.8, 0.54, title, size=23.2, color=C_INK, bold=True)
    add_textbox(
        slide, 11.75, 7.16, 1.05, 0.26, f"{page_num:02d} / {TOTAL_PAGES:02d}",
        size=9, color=RGBColor(0x94, 0xA3, 0xB8), bold=True, align=PP_ALIGN.RIGHT,
    )


def add_kpi_badge(slide, x: float, y: float, w: float, h: float, value: str, label: str, accent: RGBColor = C_BLUE, val_sz: float = 19.0):
    add_accent_card(slide, x, y, w, h, accent=accent, bar_side="left", radius=0.12)
    add_rich_lines(
        slide, x + 0.14, y + 0.04, w - 0.18, h - 0.08,
        [(value, val_sz, accent, True), (label, 9.5, C_MUTED, False)],
        space_after_pt=1.5, margin_lr=0.04, margin_tb=0.02,
    )


def add_node_box(
    slide, x: float, y: float, w: float, h: float, title: str, subtitle: str = "",
    fill: RGBColor = C_WHITE, border: RGBColor = C_BORDER, title_col: RGBColor = C_INK,
    sub_col: RGBColor = C_MUTED, title_sz: float = 11.0, sub_sz: float = 8.6, radius: float = 0.14,
):
    add_round_rect(slide, x, y, w, h, fill=fill, border=border, border_pt=1.35, radius=radius)
    lines = [(title, title_sz, title_col, True)]
    if subtitle:
        lines.append((subtitle, sub_sz, sub_col, False))
    add_rich_lines(
        slide, x + 0.05, y + 0.03, w - 0.10, h - 0.06,
        lines, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, space_after_pt=1.8,
        margin_lr=0.03, margin_tb=0.02,
    )


def add_fitted_picture(slide, img_path: str, box_x: float, box_y: float, box_w: float, box_h: float):
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    box_ratio = box_w / box_h
    if ratio >= box_ratio:
        w, h = box_w, box_w / ratio
        x, y = box_x, box_y + (box_h - h) / 2.0
    else:
        h, w = box_h, box_h * ratio
        x, y = box_x + (box_w - w) / 2.0, box_y
    return slide.shapes.add_picture(img_path, Inches(x), Inches(y), Inches(w), Inches(h))


# ---------------------------------------------------------------------------
# SLIDES 1–3: Cover, Blueprint, Two-Host Architecture
# ---------------------------------------------------------------------------

def slide_01_cover(prs: Presentation):
    """Slide 1: Cover — Visual Hero + Cylinder DC1<->DC2 Topology."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_rect(s, 0, 0, 13.333, 0.09, fill=C_BLUE_DARK)

    add_pill(s, 0.65, 0.92, 2.95, 0.36, "分布式数据库系统 · 课程答辩", fill=C_BLUE_BG, border=C_BLUE_BD, text_color=C_BLUE, size=11)
    add_rich_lines(
        s, 0.62, 1.52, 6.45, 1.85,
        [("容器化跨机分布式", 34, C_INK, True), ("数据库系统设计与实现", 34, C_BLUE_DARK, True)],
        valign=MSO_ANCHOR.TOP, space_after_pt=6,
    )
    add_textbox(s, 0.65, 3.30, 6.2, 0.42, "双物理机部署 · SQL 优化 · GTID 热备 · HDFS 流媒体", size=14.5, color=C_MUTED)

    add_accent_card(s, 0.65, 3.96, 5.85, 0.64, accent=C_EMERALD, bar_side="left", radius=0.14)
    add_pill(s, 0.88, 4.10, 0.85, 0.34, "9 / 9", fill=C_EMERALD, border=None, text_color=C_WHITE, size=11.5)
    add_textbox(s, 1.84, 4.06, 4.5, 0.42, "必做 F1–F5 + 选做加分 A1–A4 全覆盖", size=12.5, color=C_INK, bold=True, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(s, 0.65, 4.90, 6.2, 0.40, "袁子为（2026310771）   &   Pablo Biedma (2026380020)", size=14, color=C_MUTED, bold=True)

    rx, ry, rw, rh = 7.18, 0.88, 5.56, 4.46
    add_round_rect(s, rx, ry, rw, rh, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.1, radius=0.05, shadow=True)

    d1x, dy, dw, dh = rx + 0.24, ry + 0.26, 2.22, 3.94
    add_round_rect(s, d1x, dy, dw, dh, fill=C_BLUE_BG, border=C_BLUE, border_pt=1.4, radius=0.06, dashed=True)
    add_pill(s, d1x + 0.16, dy + 0.12, dw - 0.32, 0.30, "DC1 · qjh000", fill=C_BLUE, border=None, text_color=C_WHITE, size=10.2)
    add_node_box(s, d1x + 0.16, dy + 0.54, 1.18, 0.62, "Coordinator", "sqlglot", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.6, sub_sz=8)
    add_round_rect(s, d1x + 1.42, dy + 0.54, 0.64, 0.62, fill=C_EMERALD_BG, border=C_EMERALD, border_pt=1.2, radius=0.14)
    add_lightning(s, d1x + 1.60, dy + 0.60, 0.28, 0.32, C_EMERALD)
    add_textbox(s, d1x + 1.42, dy + 0.90, 0.64, 0.24, "Redis", size=8, color=C_EMERALD, bold=True, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)
    add_db_cylinder(s, d1x + 0.16, dy + 1.32, 0.92, 1.18, "DBMS1", "北京", C_WHITE, C_BLUE, C_BLUE_DARK, title_sz=9.6, sub_sz=8.2)
    add_db_cylinder(s, d1x + 1.16, dy + 1.32, 0.90, 1.18, "热备 2", "GTID", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=9.4, sub_sz=8.2)
    add_round_rect(s, d1x + 0.16, dy + 2.68, dw - 0.32, 1.06, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.3, radius=0.12)
    add_hdfs_blocks_icon(s, d1x + 0.30, dy + 2.86, cols=3, rows=2, bw=0.22, bh=0.18, gap=0.05)
    add_rich_lines(s, d1x + 1.08, dy + 2.76, 0.94, 0.88, [("HDFS", 11, C_TEAL, True), ("NN+DN1", 8.5, C_MUTED, False)], align=PP_ALIGN.CENTER)

    d2x = rx + rw - 0.24 - dw
    add_round_rect(s, d2x, dy, dw, dh, fill=C_PURPLE_BG, border=C_PURPLE, border_pt=1.4, radius=0.06, dashed=True)
    add_pill(s, d2x + 0.16, dy + 0.12, dw - 0.32, 0.30, "DC2 · qjh002", fill=C_PURPLE, border=None, text_color=C_WHITE, size=10.2)
    add_db_cylinder(s, d2x + 0.16, dy + 0.54, 0.92, 1.18, "DBMS2", "香港+全", C_WHITE, C_BLUE, C_BLUE_DARK, title_sz=9.6, sub_sz=8.0)
    add_db_cylinder(s, d2x + 1.16, dy + 0.54, 0.90, 1.18, "热备 1", "GTID", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=9.4, sub_sz=8.0)
    add_db_cylinder(s, d2x + 0.44, dy + 1.84, 1.34, 0.76, "DBMS3", "弹性扩展", C_ROSE_BG, C_ROSE, C_ROSE, title_sz=9.6, sub_sz=8.0, dashed=True)
    add_round_rect(s, d2x + 0.16, dy + 2.68, dw - 0.32, 1.06, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.3, radius=0.12)
    add_hdfs_blocks_icon(s, d2x + 0.30, dy + 2.86, cols=3, rows=2, bw=0.22, bh=0.18, gap=0.05)
    add_rich_lines(s, d2x + 1.08, dy + 2.76, 0.94, 0.88, [("HDFS", 11, C_TEAL, True), ("DN2 · 2×", 8.5, C_MUTED, False)], align=PP_ALIGN.CENTER)

    mx, mw = d1x + dw + 0.06, d2x - (d1x + dw) - 0.12
    add_arrow(s, mx, dy + 0.80, mw, 0.22, "lr", C_BLUE)
    add_arrow(s, mx, dy + 1.82, mw, 0.22, "lr", C_AMBER)
    add_arrow(s, mx, dy + 3.08, mw, 0.22, "lr", C_TEAL)

    chips = [
        ("5×", "MySQL 8.0", "主 + 备 + 扩容", C_BLUE),
        ("O(1)", "Redis 7", "版本缓存失效", C_EMERALD),
        ("2×", "Hadoop HDFS", "16 GB 流媒体", C_TEAL),
        ("20K×", "sqlglot", "AST 规则优化", C_PURPLE),
    ]
    cw, gap = 2.82, 0.25
    for idx, (num, title, sub, col) in enumerate(chips):
        cx = 0.65 + idx * (cw + gap)
        add_accent_card(s, cx, 5.74, cw, 1.12, accent=col, bar_side="top", radius=0.10)
        add_circle(s, cx + 0.16, 6.00, 0.64, fill=col, text=num, text_color=C_WHITE, size=11.5)
        add_rich_lines(s, cx + 0.90, 5.90, cw - 1.00, 0.82, [(title, 14, C_INK, True), (sub, 10, C_MUTED, False)], space_after_pt=3)


def slide_02_blueprint(prs: Presentation):
    """Slide 2: Assignment Inputs -> 9/9 Icon Implementation Blueprint."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "作业拆解 · 实现全景", "题目输入与 9/9 功能实现蓝图", 2, tag_w=2.30)

    lx, lw = 0.55, 3.85
    add_accent_card(s, lx, 1.32, lw, 5.66, accent=C_BLUE_DARK, bar_side="top", radius=0.05)
    add_textbox(s, lx + 0.18, 1.44, lw - 0.36, 0.32, "作业输入（题目给定）", size=13, color=C_BLUE_DARK, bold=True)
    add_textbox(s, lx + 0.18, 1.84, lw - 0.36, 0.26, "结构化：5 张关系表", size=10.5, color=C_MUTED, bold=True)
    add_db_cylinder(s, lx + 0.18, 2.14, 1.08, 0.92, "User", "10K", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.8, sub_sz=8.4)
    add_db_cylinder(s, lx + 1.38, 2.14, 1.08, 0.92, "Article", "10K", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=9.8, sub_sz=8.4)
    add_db_cylinder(s, lx + 2.58, 2.14, 1.08, 0.92, "Read", "1M", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.8, sub_sz=8.4)

    add_arrow(s, lx + 1.78, 3.12, 0.26, 0.28, "down", C_PURPLE)
    add_textbox(s, lx + 2.10, 3.13, 1.4, 0.26, "必须自算", size=9.2, color=C_PURPLE, bold=True)
    add_db_cylinder(s, lx + 0.38, 3.44, 1.42, 0.88, "Be-Read", "10K 聚合", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.8, sub_sz=8.4, dashed=True)
    add_db_cylinder(s, lx + 2.04, 3.44, 1.42, 0.88, "Popular", "139 榜单", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.8, sub_sz=8.4, dashed=True)

    add_rect(s, lx + 0.20, 4.48, lw - 0.40, 0.015, fill=C_BORDER_SOFT)
    add_textbox(s, lx + 0.18, 4.60, lw - 0.36, 0.26, "非结构化：16 GB 媒体", size=10.5, color=C_TEAL, bold=True)
    for idx, (ft, fs, fbg, fcol) in enumerate([("TXT", "正文", C_TEAL_BG, C_TEAL), ("JPG", "1–5图", C_BLUE_BG, C_BLUE), ("▶ FLV", "5%视频", C_AMBER_BG, C_AMBER)]):
        add_node_box(s, lx + 0.18 + idx * 1.20, 4.92, 1.08, 0.72, ft, fs, fbg, fcol, fcol, title_sz=10.5, sub_sz=8.5, radius=0.14)

    add_pill(s, lx + 0.18, 5.84, lw - 0.36, 0.38, "APP ➔ Cache ➔ DBMS/Standby ➔ HDFS", fill=C_GRAY_BG, border=C_BORDER, text_color=C_INK, size=8.8)
    add_pill(s, lx + 0.18, 6.32, lw - 0.36, 0.42, "部署环境：qjh000 ⇄ qjh002 真双机", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=9.8)

    add_arrow(s, 4.50, 3.85, 0.46, 0.56, "right", C_EMERALD)

    rx, rw = 5.08, 7.70
    add_accent_card(s, rx, 1.32, rw, 2.74, accent=C_BLUE, bar_side="top", radius=0.05)
    add_textbox(s, rx + 0.18, 1.44, 4.5, 0.32, "必做功能（5 / 5 全部实现）", size=13, color=C_BLUE_DARK, bold=True)
    add_pill(s, rx + rw - 1.65, 1.44, 1.45, 0.28, "核心基础项", fill=C_BLUE_BG, border=C_BLUE_BD, text_color=C_BLUE_DARK, size=9.2)

    core = [
        ("F1", "⬇", "并行导入", "INFILE+HDFS", "18.22 s", C_BLUE, C_BLUE_BG),
        ("F2", "★", "SQL 优化", "集合覆盖+下推", "20,538×", C_PURPLE, C_PURPLE_BG),
        ("F3", "Σ", "Be-Read", "两阶段下推", "1.66 s", C_BLUE, C_BLUE_BG),
        ("F4", "▶", "Top-5 媒体", "零转码视频流", "20 ms", C_TEAL, C_TEAL_BG),
        ("F5", "◎", "实时监控", "4页 Web台", "5 节点", C_EMERALD, C_EMERALD_BG),
    ]
    cw = 1.38
    for idx, (code, ico, name, how, val, col, bg) in enumerate(core):
        cx = rx + 0.18 + idx * (cw + 0.11)
        cy = 1.86
        add_round_rect(s, cx, cy, cw, 2.06, fill=C_BG, border=C_BORDER_SOFT, border_pt=1.0, radius=0.10)
        add_pill(s, cx + 0.08, cy + 0.08, 0.42, 0.22, code, fill=col, border=None, text_color=C_WHITE, size=8.2)
        add_circle(s, cx + 0.43, cy + 0.34, 0.52, fill=bg, border=col, border_pt=1.3, text=ico, text_color=col, size=15)
        add_rich_lines(s, cx + 0.04, cy + 0.90, cw - 0.08, 1.08, [(name, 11.2, C_INK, True), (how, 8.6, C_MUTED, False), (val, 12.2, col, True)], align=PP_ALIGN.CENTER, space_after_pt=2.5)

    add_accent_card(s, rx, 4.24, rw, 2.74, accent=C_AMBER, bar_side="top", radius=0.05)
    add_textbox(s, rx + 0.18, 4.36, 4.5, 0.32, "选做加分功能（4 / 4 全部攻克）", size=13, color=C_AMBER, bold=True)
    add_pill(s, rx + rw - 1.65, 4.36, 1.45, 0.28, "全部加分项", fill=C_AMBER_BG, border=C_AMBER_BD, text_color=C_AMBER, size=9.2)

    bonus = [
        ("A1", "◈", "跨机热备容错", "反向 GTID 追平", "20.4 ms · RPO=0", C_ROSE, C_ROSE_BG),
        ("A2", "＋", "在线动态扩容", "先 BeRead 后 Art", "683 ms · 11K行", C_BLUE, C_BLUE_BG),
        ("A3", "－", "任意优雅下线", "零停机排空+审计", "742 ms 无损", C_TEAL, C_TEAL_BG),
        ("A4", "⇄", "跨 DC 迁移", "User+Read 打包迁", "6.8 ms 同地", C_PURPLE, C_PURPLE_BG),
    ]
    bw = 1.74
    for idx, (code, ico, name, how, val, col, bg) in enumerate(bonus):
        bx = rx + 0.18 + idx * (bw + 0.125)
        by = 4.78
        add_round_rect(s, bx, by, bw, 2.06, fill=C_BG, border=C_BORDER_SOFT, border_pt=1.0, radius=0.10)
        add_pill(s, bx + 0.08, by + 0.08, 0.44, 0.22, code, fill=col, border=None, text_color=C_WHITE, size=8.2)
        add_circle(s, bx + 0.61, by + 0.34, 0.52, fill=bg, border=col, border_pt=1.3, text=ico, text_color=col, size=15)
        add_rich_lines(s, bx + 0.04, by + 0.90, bw - 0.08, 1.08, [(name, 11.2, C_INK, True), (how, 8.6, C_MUTED, False), (val, 10.8, col, True)], align=PP_ALIGN.CENTER, space_after_pt=2.5)


def slide_03_architecture(prs: Presentation):
    """Slide 3: Two-Host Physical Container Architecture."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "架构落地 · 对照题目 Fig.1", "双物理机容器化架构图", 3, tag_w=2.40)

    add_node_box(s, 1.45, 1.28, 4.75, 0.62, "▣  Web 监控与演示台 (:28080)", "4 标签实时运维 + SQL 工作台", C_WHITE, C_BLUE, C_BLUE_DARK, title_sz=12, sub_sz=9.0)
    add_node_box(s, 7.10, 1.28, 4.75, 0.62, ">_  SQL CLI & 自动化测试套件", "ddb_cli.py · smoke_test.py", C_WHITE, C_BLUE, C_BLUE_DARK, title_sz=12, sub_sz=9.0)
    add_arrow(s, 3.65, 1.94, 0.26, 0.28, "down", C_BLUE)

    d1x, dy, dw, dh = 0.55, 2.26, 5.45, 4.44
    add_round_rect(s, d1x, dy, dw, dh, fill=C_WHITE, border=C_BLUE, border_pt=1.8, radius=0.04, shadow=True, dashed=True)
    add_pill(s, d1x + 0.22, dy + 0.14, 3.25, 0.34, "DC1 · qjh000 (172.31.32.2)", fill=C_BLUE, border=None, text_color=C_WHITE, size=11)

    add_node_box(s, d1x + 0.22, dy + 0.62, 2.96, 0.92, "⚙ Coordinator (:28080)", "sqlglot · 11分片目录 · 心跳", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=11.5, sub_sz=9.0)
    add_arrow(s, d1x + 3.23, dy + 0.97, 0.28, 0.22, "lr", C_EMERALD)
    add_round_rect(s, d1x + 3.56, dy + 0.62, 1.66, 0.92, fill=C_EMERALD_BG, border=C_EMERALD, border_pt=1.4, radius=0.14)
    add_lightning(s, d1x + 3.70, dy + 0.80, 0.32, 0.50, C_EMERALD)
    add_rich_lines(s, d1x + 4.04, dy + 0.68, 1.12, 0.78, [("Redis 7", 11, C_EMERALD, True), ("O(1) 缓存", 8.6, C_MUTED, False)], align=PP_ALIGN.LEFT)

    add_arrow(s, d1x + 1.38, dy + 1.58, 0.22, 0.24, "down", C_PURPLE)
    add_db_cylinder(s, d1x + 0.22, dy + 1.86, 2.40, 1.36, "DBMS1 主库 :23301", "北京 · sci双副本 · 日榜", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=11.0, sub_sz=8.6)
    add_db_cylinder(s, d1x + 2.82, dy + 1.86, 2.40, 1.36, "DBMS2 热备 :23304", "跨机 GTID · Lag 0s", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=11.0, sub_sz=8.6)

    add_round_rect(s, d1x + 0.22, dy + 3.40, 5.00, 0.84, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.4, radius=0.14)
    add_hdfs_blocks_icon(s, d1x + 0.40, dy + 3.58, cols=4, rows=2, bw=0.22, bh=0.18, gap=0.05)
    add_rich_lines(s, d1x + 1.54, dy + 3.46, 3.55, 0.72, [("Hadoop HDFS — NN (:29870) + DN1", 11.2, C_TEAL, True), ("host 网络直连 · 3,376 块 · 副本 1", 9.0, C_MUTED, False)])

    d2x = 7.33
    add_round_rect(s, d2x, dy, dw, dh, fill=C_WHITE, border=C_PURPLE, border_pt=1.8, radius=0.04, shadow=True, dashed=True)
    add_pill(s, d2x + 0.22, dy + 0.14, 3.25, 0.34, "DC2 · qjh002 (172.31.35.36)", fill=C_PURPLE, border=None, text_color=C_WHITE, size=11)

    add_db_cylinder(s, d2x + 0.22, dy + 0.62, 2.40, 1.36, "DBMS2 主库 :23302", "香港 · 全文章 · 周/月榜", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=11.0, sub_sz=8.6)
    add_db_cylinder(s, d2x + 2.82, dy + 0.62, 2.40, 1.36, "DBMS1 热备 :23303", "跨机 GTID · Lag 0s", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=11.0, sub_sz=8.6)
    add_db_cylinder(s, d2x + 0.85, dy + 2.14, 3.74, 1.08, "DBMS3 弹性节点 :23305", "+扩容 683 ms  ·  -下线 742 ms", C_ROSE_BG, C_ROSE, C_ROSE, title_sz=11.2, sub_sz=8.8, dashed=True)

    add_round_rect(s, d2x + 0.22, dy + 3.40, 5.00, 0.84, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.4, radius=0.14)
    add_hdfs_blocks_icon(s, d2x + 0.40, dy + 3.58, cols=4, rows=2, bw=0.22, bh=0.18, gap=0.05)
    add_rich_lines(s, d2x + 1.54, dy + 3.46, 3.55, 0.72, [("Hadoop HDFS — DataNode 2 (:29865)", 11.2, C_TEAL, True), ("跨机副本 2 (RF = 2) · WebHDFS 307 直连", 9.0, C_MUTED, False)])

    cx, cw = d1x + dw + 0.12, d2x - (d1x + dw) - 0.24
    add_arrow(s, cx, dy + 0.96, cw, 0.28, "lr", C_BLUE)
    add_pill(s, cx - 0.04, dy + 1.26, cw + 0.08, 0.26, "SQL 路由", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=8.8)
    add_arrow(s, cx, dy + 1.88, cw, 0.28, "lr", C_AMBER)
    add_pill(s, cx - 0.06, dy + 2.18, cw + 0.12, 0.26, "GTID 0s", fill=C_AMBER_BG, border=C_AMBER, text_color=C_AMBER, size=8.8)
    add_arrow(s, cx, dy + 2.66, cw, 0.26, "lr", C_ROSE)
    add_pill(s, cx - 0.08, dy + 2.94, cw + 0.16, 0.26, "跨 DC 迁移", fill=C_ROSE_BG, border=C_ROSE, text_color=C_ROSE, size=8.6)
    add_arrow(s, cx, dy + 3.60, cw, 0.28, "lr", C_TEAL)
    add_pill(s, cx - 0.06, dy + 3.90, cw + 0.12, 0.26, "HDFS 2×", fill=C_TEAL_BG, border=C_TEAL, text_color=C_TEAL, size=8.8)

    for idx, (txt, col) in enumerate([("Docker Compose 双真机", C_BLUE), ("5× MySQL 8.0 容错+弹性", C_AMBER), ("host 网络 WebHDFS 数据面分离", C_TEAL)]):
        add_pill(s, 0.55 + idx * 4.18, 6.82, 3.88, 0.34, txt, fill=C_WHITE, border=col, text_color=col, size=10.0)


# ---------------------------------------------------------------------------
# SLIDES 4–10: PURPOSEFUL SYSTEMS ENGINEERING ARC (Preempting Hard Questions!)
# ---------------------------------------------------------------------------

def slide_04_placement_indirection(prs: Presentation):
    """Slide 4: Co-located Placement & 2-Level Dynamic Catalog — Foundation for 0-Shuffle & Elastic Scaling."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "设计基石 · 同地放置与动态目录", "五表同地分片与两级动态路由目录", 4, tag_w=2.75)

    add_pill(s, 7.62, 0.62, 1.55, 0.36, "■ DBMS1", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=10)
    add_pill(s, 9.29, 0.62, 1.55, 0.36, "■ DBMS2", fill=C_PURPLE_BG, border=C_PURPLE, text_color=C_PURPLE, size=10)
    add_pill(s, 10.96, 0.62, 1.84, 0.36, "■ 双副本 2×", fill=C_AMBER_BG, border=C_AMBER, text_color=C_AMBER, size=10)

    # Top Card: 5-Table Proportional Map highlighting the 2 Co-location Invariants
    add_round_rect(s, 0.55, 1.26, 12.23, 4.46, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.1, radius=0.04, shadow=True)

    rows = [
        ("User", "10K", "region",
         [(0.596, "北京 5,957 (60%) · DBMS1", C_BLUE_BG, C_BLUE, C_BLUE_DARK),
          (0.404, "香港 4,043 (40%) · DBMS2", C_PURPLE_BG, C_PURPLE, C_PURPLE)]),
        ("↳ Read", "1M", "同地不变量 ①",
         [(0.566, "565,705 · DBMS1", C_BLUE_BG, C_BLUE, C_BLUE_DARK),
          (0.434, "434,295 · DBMS2", C_PURPLE_BG, C_PURPLE, C_PURPLE)]),
        ("Article", "10K", "category",
         [(0.450, "science 4,500 · 2×双副本", C_AMBER_BG, C_AMBER, C_AMBER),
          (0.550, "tech 5,500 · DBMS2 (共10K)", C_PURPLE_BG, C_PURPLE, C_PURPLE)]),
        ("↳ Be-Read", "10K", "同地不变量 ②",
         [(0.450, "science 4,500 · 2×双副本", C_AMBER_BG, C_AMBER, C_AMBER),
          (0.550, "tech 5,500 · DBMS2 (共10K)", C_PURPLE_BG, C_PURPLE, C_PURPLE)]),
        ("Popular", "139", "日 / 周 / 月",
         [(0.620, "daily 117 桶 · DBMS1", C_BLUE_BG, C_BLUE, C_BLUE_DARK),
          (0.380, "wk 17 + mo 5 · DBMS2", C_PURPLE_BG, C_PURPLE, C_PURPLE)]),
    ]
    bar_x, bar_w = 4.35, 8.18
    for idx, (tname, tvol, rule, segs) in enumerate(rows):
        ry = 1.44 + idx * 0.84
        if idx > 0:
            add_rect(s, 0.78, ry - 0.08, 11.78, 0.01, fill=C_BORDER_SOFT)
        is_inv = "不变量" in rule
        add_textbox(s, 0.78, ry + 0.06, 1.48, 0.38, tname, size=14, color=C_PURPLE if is_inv else C_INK, bold=True, valign=MSO_ANCHOR.MIDDLE)
        add_pill(s, 2.28, ry + 0.11, 0.62, 0.28, tvol, fill=C_GRAY_BG, border=C_BORDER, text_color=C_BLUE_DARK, size=9.0)
        add_pill(s, 2.98, ry + 0.11, 1.24, 0.28, rule, fill=C_EMERALD_BG if is_inv else C_WHITE, border=C_EMERALD_BD if is_inv else C_BORDER_SOFT, text_color=C_EMERALD if is_inv else C_MUTED, size=8.6)
        cur_x = bar_x
        for frac, lbl, bg, bd, fg in segs:
            sw = bar_w * frac - 0.08
            sh = add_round_rect(s, cur_x, ry + 0.04, sw, 0.50, fill=bg, border=bd, border_pt=1.35, radius=0.22)
            tf = sh.text_frame
            tf.word_wrap = False
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = lbl
            set_font(r, 10.4, fg, True)
            cur_x += bar_w * frac

    # Bottom Visual Key Insight: 2-Level Indirection Diagram (Answers: how scaling & failover stay transparent!)
    by = 5.90
    add_accent_card(s, 0.55, by, 12.23, 1.12, accent=C_PURPLE, bar_side="left", radius=0.08)
    add_textbox(s, 0.76, by + 0.12, 2.35, 0.88, "两级动态解耦路由\n(拒绝硬编码节点)", size=11.5, color=C_PURPLE, bold=True, valign=MSO_ANCHOR.MIDDLE)

    add_node_box(s, 3.24, by + 0.18, 2.15, 0.76, "11 逻辑分片", "例: article_tech", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=10.5, sub_sz=8.6)
    add_arrow(s, 5.48, by + 0.44, 0.78, 0.24, "right", C_PURPLE)
    add_textbox(s, 5.38, by + 0.16, 0.98, 0.24, "扩缩容切这里", size=8.2, color=C_PURPLE, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)

    add_node_box(s, 6.34, by + 0.18, 2.15, 0.76, "逻辑分片 ID", "dbms2 ➔ dbms3", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=10.5, sub_sz=8.6)
    add_arrow(s, 8.58, by + 0.44, 0.78, 0.24, "right", C_ROSE)
    add_textbox(s, 8.48, by + 0.16, 0.98, 0.24, "容错切这里", size=8.2, color=C_ROSE, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)

    add_node_box(s, 9.44, by + 0.18, 3.12, 0.76, "活跃物理端点 (IP:Port)", "主库 ⇄ 跨机热备无缝切换", C_EMERALD_BG, C_EMERALD, C_EMERALD, title_sz=10.5, sub_sz=8.6)


def slide_05_ingestion_bottleneck(prs: Presentation):
    """Slide 5: F1 Streaming Bulk Load + Real Amdahl & NameNode Contention Insights."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "F1 并行加载 · 性能剖析", "流式分片灌库与并发甜点剖析", 5, tag_w=2.40)

    add_kpi_badge(s, 6.72, 0.26, 1.84, 0.82, "18.22 s", "102 万行 (-20.8%)", C_BLUE, val_sz=19.0)
    add_kpi_badge(s, 8.68, 0.26, 1.92, 0.82, "-34.5%", "纯 DB 写入加速", C_PURPLE, val_sz=19.0)
    add_kpi_badge(s, 10.72, 0.26, 2.06, 0.82, "255.7 MB/s", "8 线程最优甜点", C_TEAL, val_sz=18.0)

    # Top Graphic: Two-Track Pipeline + Explicit Amdahl & NameNode Insight Badges!
    fy = 1.24
    # Left Track: Streaming TSV + Amdahl Callout
    add_round_rect(s, 0.55, fy, 7.65, 1.12, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.0, radius=0.10, shadow=True)
    add_node_box(s, 0.70, fy + 0.18, 1.72, 0.76, "JSON 拆流 TSV", "零 OOM · 6.0 s 瓶颈", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=10.0, sub_sz=8.2)
    add_arrow(s, 2.50, fy + 0.44, 0.26, 0.24, "right", C_BLUE)
    add_db_cylinder(s, 2.84, fy + 0.14, 1.46, 0.84, "DBMS1", "11.5 s INFILE", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.6, sub_sz=8.0)
    add_db_cylinder(s, 4.44, fy + 0.14, 1.46, 0.84, "DBMS2", "8.2 s INFILE", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.6, sub_sz=8.0)
    add_pill(s, 6.06, fy + 0.20, 1.98, 0.32, "4 二级索引 + GTID", fill=C_GRAY_BG, border=C_BORDER, text_color=C_MUTED, size=8.4)
    add_pill(s, 6.06, fy + 0.60, 1.98, 0.32, "Amdahl 限制 20.8%", fill=C_AMBER_BG, border=C_AMBER, text_color=C_AMBER, size=8.4)

    # Right Track: WebHDFS 8w Sweet Spot
    add_round_rect(s, 8.40, fy, 4.38, 1.12, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.0, radius=0.10, shadow=True)
    add_node_box(s, 8.54, fy + 0.18, 1.12, 0.76, "16 GB", "小文件均值\n608 KB", C_TEAL_BG, C_TEAL_BD, C_TEAL, title_sz=10.2, sub_sz=7.8)
    add_arrow(s, 9.74, fy + 0.44, 0.54, 0.24, "right", C_TEAL)
    add_textbox(s, 9.68, fy + 0.16, 0.66, 0.24, "8w 峰", size=8.4, color=C_TEAL, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)
    add_round_rect(s, 10.36, fy + 0.16, 2.26, 0.80, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.3, radius=0.14)
    add_hdfs_blocks_icon(s, 10.48, fy + 0.34, cols=2, rows=2, bw=0.18, bh=0.16, gap=0.04)
    add_rich_lines(s, 10.96, fy + 0.18, 1.58, 0.74, [("HDFS RF=2", 10.2, C_TEAL, True), ("16w 遇 NameNode\n写锁竞争回落", 7.8, C_MUTED, False)], align=PP_ALIGN.CENTER, space_after_pt=1.5)

    # Giant Lossless Chart
    add_round_rect(s, 0.55, 2.52, 12.23, 4.52, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.1, radius=0.04, shadow=True)
    add_fitted_picture(s, FIG_BULK, 0.72, 2.60, 11.89, 4.36)


def slide_06_optimizer_core(prs: Presentation):
    """Slide 6: Killer DDBS Correctness & Optimization Graphics — Set-Cover (2/3-node!), 0-Shuffle vs Semi-Join, Skew-Safe AVG."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "F2 核心正确性与优化 · sqlglot", "防重算集合覆盖、零 Shuffle 连接与精确聚合", 6, tag_w=2.85)

    # 3 Big Vertical/Horizontal Graphical Zones (Answers Professor Q1, Q2, Q4 visually!)
    # TOP ROW (2 Equal Panels, height 2.86 in): Set-Cover (2-Node & 3-Node!) + Co-located vs Semi-Join
    sy, th = 1.28, 3.06

    # Panel 1 (Left 49%): Greedy Minimum Set-Cover (Prevents Double-Counting in BOTH 2-node & 3-node!)
    p1w = 5.96
    add_accent_card(s, 0.55, sy, p1w, th, accent=C_BLUE, bar_side="top", radius=0.05)
    add_pill(s, 0.74, sy + 0.16, 2.58, 0.30, "① 最小集合覆盖 · 防双副本重算", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=10.2)
    add_pill(s, 0.55 + p1w - 1.50, sy + 0.16, 1.32, 0.30, "精确 10,000 ✓", fill=C_EMERALD_BG, border=C_EMERALD_BD, text_color=C_EMERALD, size=9.6)

    # Sub-row A: 2-Node State
    add_pill(s, 0.74, sy + 0.72, 0.96, 0.32, "2 节点", fill=C_GRAY_BG, border=C_BORDER, text_color=C_INK, size=9.2)
    add_db_cylinder(s, 1.86, sy + 0.54, 1.24, 0.84, "DBMS1", "sci", C_GRAY_BG, C_BORDER, C_MUTED, title_sz=9.4, sub_sz=8.0, dashed=True)
    add_cross_badge(s, 3.02, sy + 0.62, d=0.30)
    add_db_cylinder(s, 3.30, sy + 0.54, 1.38, 0.84, "DBMS2", "sci + tech", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.4, sub_sz=8.0)
    add_check_badge(s, 4.60, sy + 0.62, d=0.30)
    add_pill(s, 4.86, sy + 0.72, 1.46, 0.36, "仅查 D2 = 10K", fill=C_BLUE_BG, border=C_BLUE_BD, text_color=C_BLUE_DARK, size=9.0)

    add_rect(s, 0.78, sy + 1.52, p1w - 0.46, 0.012, fill=C_BORDER_SOFT)

    # Sub-row B: 3-Node State (+DBMS3) — THE PROFESSOR KILLER DETAIL!
    add_pill(s, 0.74, sy + 1.88, 0.96, 0.32, "3 节点", fill=C_ROSE_BG, border=C_ROSE_BD, text_color=C_ROSE, size=9.2)
    add_db_cylinder(s, 1.86, sy + 1.66, 1.12, 0.86, "DBMS1", "4.5K sci", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.2, sub_sz=7.8)
    add_check_badge(s, 2.90, sy + 1.74, d=0.28)
    add_db_cylinder(s, 3.14, sy + 1.66, 1.10, 0.86, "DBMS2", "4.5K 裁剪", C_GRAY_BG, C_BORDER, C_MUTED, title_sz=9.2, sub_sz=7.8, dashed=True)
    add_cross_badge(s, 4.16, sy + 1.74, d=0.28)
    add_db_cylinder(s, 4.40, sy + 1.66, 1.12, 0.86, "DBMS3", "5.5K tech", C_ROSE_BG, C_ROSE, C_ROSE, title_sz=9.2, sub_sz=7.8)
    add_check_badge(s, 5.44, sy + 1.74, d=0.28)

    add_textbox(s, 0.74, sy + 2.64, p1w - 0.36, 0.32, "D1(4.5K) + D3(5.5K) 严格互斥覆盖 = 10,000（杜绝 14.5K 重算）", size=9.6, color=C_MUTED, bold=True, align=PP_ALIGN.CENTER)

    # Panel 2 (Right 49%): Q4 Zero-Shuffle vs Q5 Hybrid Semi-Hash 3-Way JOIN
    c2x = 0.55 + p1w + 0.31
    add_accent_card(s, c2x, sy, p1w, th, accent=C_TEAL, bar_side="top", radius=0.05)
    add_pill(s, c2x + 0.20, sy + 0.16, 2.65, 0.30, "② 3 表 JOIN：同地下推 vs 半连接", fill=C_TEAL_BG, border=C_TEAL, text_color=C_TEAL, size=10.2)
    add_pill(s, c2x + p1w - 1.56, sy + 0.16, 1.38, 0.30, "3.38 ms / 85 ms", fill=C_EMERALD_BG, border=C_EMERALD_BD, text_color=C_EMERALD, size=9.4)

    # Q4 Lane (Zero Shuffle)
    add_pill(s, c2x + 0.20, sy + 0.72, 0.72, 0.32, "Q4", fill=C_BLUE, border=None, text_color=C_WHITE, size=9.5)
    add_round_rect(s, c2x + 1.04, sy + 0.58, 1.88, 0.78, fill=C_BLUE_BG, border=C_BLUE, border_pt=1.3, radius=0.14)
    add_rich_lines(s, c2x + 1.08, sy + 0.62, 1.80, 0.70, [("D1 本地 3 表", 9.6, C_BLUE_DARK, True), ("U ⋈ R ⋈ A(sci)", 8.8, C_MUTED, False)], align=PP_ALIGN.CENTER)
    add_cross_badge(s, c2x + 3.24, sy + 0.88, d=0.34)
    add_textbox(s, c2x + 2.94, sy + 1.08, 0.60, 0.24, "0 Shuffle", size=7.6, color=C_ROSE, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)
    add_round_rect(s, c2x + 3.56, sy + 0.58, 1.88, 0.78, fill=C_PURPLE_BG, border=C_PURPLE, border_pt=1.3, radius=0.14)
    add_rich_lines(s, c2x + 3.60, sy + 0.62, 1.80, 0.70, [("D2 本地 3 表", 9.6, C_PURPLE, True), ("U ⋈ R ⋈ A(sci)", 8.8, C_MUTED, False)], align=PP_ALIGN.CENTER)

    add_rect(s, c2x + 0.22, sy + 1.52, p1w - 0.44, 0.012, fill=C_BORDER_SOFT)

    # Q5 Lane (All Categories -> Hybrid Semi-Hash: exact code order in query_engine.py:931-964)
    add_pill(s, c2x + 0.20, sy + 1.88, 0.72, 0.32, "Q5", fill=C_PURPLE, border=None, text_color=C_WHITE, size=9.5)
    add_node_box(s, c2x + 1.04, sy + 1.68, 1.38, 0.78, "≤10K Art", "集合覆盖先取", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE, title_sz=9.4, sub_sz=8.0)
    add_arrow(s, c2x + 2.48, sy + 1.98, 0.68, 0.20, "right", C_PURPLE)
    add_textbox(s, c2x + 2.40, sy + 1.72, 0.84, 0.24, "aid 半连接", size=8.0, color=C_PURPLE, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)
    add_node_box(s, c2x + 3.22, sy + 1.68, 1.46, 0.78, "本地 U ⋈ R", "双片下推过滤", C_BLUE_BG, C_BLUE_BD, C_BLUE_DARK, title_sz=9.4, sub_sz=8.0)
    add_arrow(s, c2x + 4.74, sy + 1.98, 0.24, 0.20, "right", C_TEAL)
    add_circle(s, c2x + 5.04, sy + 1.76, 0.68, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.3, text="Hash\n⋈", text_color=C_TEAL, size=9.5)

    add_textbox(s, c2x + 0.20, sy + 2.64, p1w - 0.40, 0.32, "免拉取 100 万 Read · science 走同地 (3.38ms)，全类别走半连接 (85ms)", size=9.4, color=C_MUTED, bold=True, align=PP_ALIGN.CENTER)

    # BOTTOM WIDE PANEL: Algebraic Two-Phase Aggregation (Skew-Safe AVG!)
    by, bh = 4.54, 2.48
    add_accent_card(s, 0.55, by, 12.23, bh, accent=C_PURPLE, bar_side="top", radius=0.05)
    add_pill(s, 0.74, by + 0.16, 3.05, 0.30, "③ 代数两阶段聚合 · 消除 60/40 倾斜误差", fill=C_PURPLE_BG, border=C_PURPLE, text_color=C_PURPLE, size=10.2)
    add_pill(s, 9.72, by + 0.16, 2.86, 0.30, "AST 重写 AVG ➔ (SUM, COUNT)", fill=C_GRAY_BG, border=C_BORDER, text_color=C_INK, size=9.4)

    add_node_box(s, 0.76, by + 0.78, 2.28, 1.06, "SELECT AVG(credits)", "60/40 分片倾斜\n直接求均值会出错!", C_ROSE_BG, C_ROSE_BD, C_ROSE, title_sz=10.2, sub_sz=8.4)
    add_arrow(s, 3.16, by + 1.18, 0.42, 0.26, "right", C_PURPLE)

    # Two parallel partial cylinders (crisp vertical separation)
    add_db_cylinder(s, 3.70, by + 0.52, 2.36, 0.78, "DBMS1 (5,957 行)", "SUM₁ + CNT₁", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.4, sub_sz=8.2)
    add_db_cylinder(s, 3.70, by + 1.46, 2.36, 0.78, "DBMS2 (4,043 行)", "SUM₂ + CNT₂", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.4, sub_sz=8.2)

    add_arrow(s, 6.20, by + 1.18, 0.44, 0.26, "right", C_TEAL)

    add_round_rect(s, 6.76, by + 0.72, 2.84, 1.18, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.5, radius=0.14)
    add_rich_lines(
        s, 6.84, by + 0.78, 2.68, 1.06,
        [("协调器精确加权合并", 10.6, C_TEAL, True), ("(SUM₁ + SUM₂) / (CNT₁ + CNT₂)", 10.2, C_INK, True), ("剥离分片 LIMIT 防提前截断", 8.4, C_MUTED, False)],
        align=PP_ALIGN.CENTER, space_after_pt=3,
    )

    add_arrow(s, 9.72, by + 1.18, 0.36, 0.26, "right", C_EMERALD)
    add_node_box(s, 10.18, by + 0.78, 2.40, 1.06, "全局精确结果 ✓", "COUNT/SUM/MIN/MAX\n全部两阶段下推", C_EMERALD_BG, C_EMERALD, C_EMERALD, title_sz=10.6, sub_sz=8.4)


def slide_07_consistency_ablation(prs: Presentation):
    """Slide 7: Dual-Replica ROWA + O(1) Cache + Root Cause of 20,538x Speedup (25,000x Traffic Cut!)."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "F2 写一致、缓存与消融验证", "双副本写、O(1) 缓存与 25,000× 流量削减", 7, tag_w=2.65)

    add_kpi_badge(s, 6.72, 0.26, 1.92, 0.82, "20,538×", "Q4 加速 (25K× 减流量)", C_BLUE, val_sz=18.5)
    add_kpi_badge(s, 8.76, 0.26, 1.92, 0.82, "90,707×", "Redis O(1) 命中", C_EMERALD, val_sz=18.5)
    add_kpi_badge(s, 10.80, 0.26, 1.98, 0.82, "721.9 QPS", "32 并发 · P95 降 4.2×", C_AMBER, val_sz=18.0)

    # Top Compact Visual Bar: Left = ROWA + O(1) Version Flip | Right = Traffic Funnel (1.02M -> <=40 rows!)
    fy = 1.24
    # Left (58%): Dual-Replica ROWA + Redis INCR O(1)
    add_round_rect(s, 0.55, fy, 7.20, 1.14, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.0, radius=0.10, shadow=True)
    add_node_box(s, 0.70, fy + 0.18, 1.26, 0.78, "sci 写", "2.4 ms", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=10.4, sub_sz=8.6)
    add_arrow(s, 2.04, fy + 0.45, 0.24, 0.22, "right", C_AMBER)
    add_db_cylinder(s, 2.34, fy + 0.14, 1.04, 0.86, "D1", "并行写", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.4, sub_sz=7.8)
    add_db_cylinder(s, 3.46, fy + 0.14, 1.04, 0.86, "D2", "并行写", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.4, sub_sz=7.8)
    add_arrow(s, 4.58, fy + 0.45, 0.24, 0.22, "right", C_EMERALD)
    add_round_rect(s, 4.88, fy + 0.16, 2.72, 0.82, fill=C_EMERALD_BG, border=C_EMERALD, border_pt=1.3, radius=0.14)
    add_lightning(s, 5.00, fy + 0.24, 0.22, 0.30, C_EMERALD)
    add_textbox(s, 5.24, fy + 0.22, 2.28, 0.28, "INCR ver:T · O(1) 失效", size=9.6, color=C_EMERALD, bold=True)
    add_pill(s, 5.02, fy + 0.56, 0.80, 0.30, "v4 ✕", fill=C_WHITE, border=C_BORDER, text_color=C_MUTED, size=8.8)
    add_arrow(s, 5.88, fy + 0.62, 0.24, 0.18, "right", C_EMERALD)
    add_pill(s, 6.18, fy + 0.56, 1.28, 0.30, "v5 ✓ 免 KEYS*", fill=C_EMERALD, border=None, text_color=C_WHITE, size=8.6)

    # Right (40%): Why 20,538x? 25,000x Cross-Host Row Reduction Funnel!
    add_round_rect(s, 7.95, fy, 4.83, 1.14, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.0, radius=0.10, shadow=True)
    add_textbox(s, 8.10, fy + 0.08, 4.52, 0.26, "20,538× 加速本质：跨机网络传输骤降 25,000×", size=9.6, color=C_BLUE_DARK, bold=True, align=PP_ALIGN.CENTER)
    add_pill(s, 8.12, fy + 0.44, 1.88, 0.52, "Baseline: 102万行", fill=C_ROSE_BG, border=C_ROSE, text_color=C_ROSE, size=9.8)
    add_arrow(s, 10.08, fy + 0.58, 0.44, 0.24, "right", C_BLUE)
    add_pill(s, 10.60, fy + 0.44, 2.02, 0.52, "下推后: ≤40 行 ✓", fill=C_EMERALD_BG, border=C_EMERALD, text_color=C_EMERALD, size=10.0)

    # Big Lossless Ablation Chart
    add_round_rect(s, 0.55, 2.54, 12.23, 4.50, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.1, radius=0.04, shadow=True)
    add_fitted_picture(s, FIG_ABLATION, 0.70, 2.62, 11.93, 4.34)


def slide_08_analytics_media(prs: Presentation):
    """Slide 8: F3 99%-Cut Aggregation (GROUP_CONCAT 1MB) & F4 Zero-Transcode HDFS Video Proxy."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "F3 聚合 · F4 零转码流媒体", "99% 流量压缩聚合与 HDFS 无损视频流", 8, tag_w=2.55)

    lx, lw = 0.55, 4.52

    # Module 1: F3 1M -> 10K (99% Traffic Cut) + GROUP_CONCAT 1MB Safety
    add_accent_card(s, lx, 1.30, lw, 2.52, accent=C_BLUE, bar_side="top", radius=0.05)
    add_textbox(s, lx + 0.16, 1.42, 2.95, 0.30, "F3 两阶段下推 (99% 减流量)", size=11.8, color=C_BLUE_DARK, bold=True)
    add_pill(s, lx + 3.22, 1.42, 1.12, 0.28, "1.66 s", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=10)

    add_db_cylinder(s, lx + 0.22, 1.82, 1.38, 0.90, "DBMS1", "566K 本地聚", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.4, sub_sz=7.8)
    add_db_cylinder(s, lx + 2.92, 1.82, 1.38, 0.90, "DBMS2", "434K 本地聚", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.4, sub_sz=7.8)
    add_arrow(s, lx + 1.66, 2.16, 0.30, 0.22, "right", C_BLUE)
    add_arrow(s, lx + 2.56, 2.16, 0.30, 0.22, "left", C_PURPLE)
    add_circle(s, lx + 1.98, 1.98, 0.56, fill=C_EMERALD, text="Σ", text_color=C_WHITE, size=16)

    add_arrow(s, lx + 2.16, 2.58, 0.20, 0.22, "down", C_EMERALD)
    add_pill(s, lx + 0.24, 2.86, 4.04, 0.40, "仅传 10K 局部行 · GROUP_CONCAT=1MB 防截断", fill=C_EMERALD_BG, border=C_EMERALD, text_color=C_EMERALD, size=9.0)
    add_textbox(s, lx + 0.18, 3.34, 4.16, 0.34, "归并 35 ms + 双副本 INFILE 0.40 s = 1.66 s", size=9.0, color=C_MUTED, bold=True, align=PP_ALIGN.CENTER)

    # Module 2: F4 Dual-Track Datapath Separation + Zero-Transcode ffmpeg -c copy
    add_accent_card(s, lx, 3.98, lw, 1.80, accent=C_TEAL, bar_side="top", radius=0.05)
    add_textbox(s, lx + 0.16, 4.10, 4.2, 0.30, "F4 数据面分离 + 零转码视频代理", size=11.8, color=C_TEAL, bold=True)

    add_pill(s, lx + 0.18, 4.50, 1.48, 0.38, "日→D1 · 周月→D2", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=8.6)
    add_arrow(s, lx + 1.72, 4.59, 0.26, 0.20, "right", C_BLUE)
    add_pill(s, lx + 2.04, 4.50, 2.30, 0.38, "3表 JOIN 仅 2.4 ms", fill=C_WHITE, border=C_BLUE_BD, text_color=C_BLUE_DARK, size=9.0)

    add_pill(s, lx + 0.18, 5.08, 1.48, 0.44, "WebHDFS 307", fill=C_TEAL_BG, border=C_TEAL, text_color=C_TEAL, size=8.8)
    add_arrow(s, lx + 1.72, 5.20, 0.26, 0.20, "right", C_TEAL)
    add_pill(s, lx + 2.04, 5.08, 2.30, 0.44, "-c copy +faststart (206)", fill=C_AMBER_BG, border=C_AMBER, text_color=C_AMBER, size=8.8)

    add_kpi_badge(s, lx, 5.94, 2.18, 1.10, "~20 ms", "DB 2.4 + HDFS 18 ms", C_BLUE, val_sz=18.5)
    add_kpi_badge(s, lx + 2.34, 5.94, 2.18, 1.10, "0.19 ms", "Redis 命中 >100×", C_EMERALD, val_sz=18.5)

    rx, ry, rw, rh = 5.30, 1.30, 7.48, 5.74
    add_round_rect(s, rx, ry, rw, rh, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.1, radius=0.04, shadow=True)
    add_round_rect(s, rx + 0.14, ry + 0.14, rw - 0.28, rh - 0.56, fill=C_DARK_FRAME, border=None, radius=0.03)
    add_fitted_picture(s, CROP_UI_TOP5, rx + 0.20, ry + 0.20, rw - 0.40, rh - 0.68)
    add_textbox(s, rx + 0.18, ry + rh - 0.38, rw - 0.36, 0.30, "线上实景：.flv 零转码重封装 MP4 · 浏览器原生 HTTP 206 拖拽播放", size=10.2, color=C_MUTED, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)


def slide_09_ha_failover(prs: Presentation):
    """Slide 9: A1 Cross-Host GTID Failover & Reverse-GTID WAIT_FOR_EXECUTED_GTID_SET (RPO = 0)."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "A1 零丢失容错 · F5 实时监控", "跨机热备切换与反向 GTID 追平 (RPO=0)", 9, tag_w=2.75, tag_fill=C_ROSE_BG, tag_bd=C_ROSE_BD, tag_col=C_ROSE)

    add_kpi_badge(s, 7.25, 0.26, 1.76, 0.82, "20.4 ms", "提升热备切主", C_ROSE, val_sz=19.0)
    add_kpi_badge(s, 9.13, 0.26, 1.76, 0.82, "0 s", "常态 GTID 延迟", C_TEAL, val_sz=19.0)
    add_kpi_badge(s, 11.01, 0.26, 1.77, 0.82, "RPO = 0", "反向 GTID 追平", C_EMERALD, val_sz=19.0)

    # TOP 3-SCENE CYLINDER STORYBOARD (Explicitly answers: how outage writes survive failback!)
    sy, sh = 1.24, 1.54
    cw, gap = 3.84, 0.355

    # Scene 1
    x1 = 0.55
    add_accent_card(s, x1, sy, cw, sh, accent=C_BLUE, bar_side="top", radius=0.06)
    add_textbox(s, x1 + 0.14, sy + 0.10, cw - 0.28, 0.26, "① 常态双向 ROW-GTID (Lag 0s)", size=10.2, color=C_BLUE_DARK, bold=True, align=PP_ALIGN.CENTER)
    add_db_cylinder(s, x1 + 0.26, sy + 0.44, 1.18, 0.94, "DBMS1", "qjh000", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.5, sub_sz=8)
    add_arrow(s, x1 + 1.52, sy + 0.80, 0.80, 0.22, "right", C_AMBER)
    add_textbox(s, x1 + 1.50, sy + 0.54, 0.84, 0.24, "GTID", size=8.5, color=C_AMBER, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)
    add_db_cylinder(s, x1 + 2.40, sy + 0.44, 1.18, 0.94, "Standby", "qjh002", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=9.5, sub_sz=8)

    add_arrow(s, x1 + cw + 0.05, sy + 0.64, 0.26, 0.24, "right", C_MUTED)

    # Scene 2
    x2 = x1 + cw + gap
    add_accent_card(s, x2, sy, cw, sh, accent=C_ROSE, bar_side="top", radius=0.06)
    add_textbox(s, x2 + 0.14, sy + 0.10, cw - 0.28, 0.26, "② 宕机 ➔ 20.4 ms 解除只读接管", size=10.2, color=C_ROSE, bold=True, align=PP_ALIGN.CENTER)
    add_db_cylinder(s, x2 + 0.26, sy + 0.44, 1.18, 0.94, "DBMS1", "down", C_GRAY_BG, C_ROSE, C_ROSE, title_sz=9.5, sub_sz=8, dashed=True)
    add_cross_badge(s, x2 + 1.36, sy + 0.54, d=0.30)
    add_arrow(s, x2 + 1.52, sy + 0.80, 0.80, 0.22, "right", C_ROSE)
    add_textbox(s, x2 + 1.46, sy + 0.54, 0.92, 0.24, "新写落备库", size=8.0, color=C_ROSE, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)
    add_db_cylinder(s, x2 + 2.40, sy + 0.44, 1.18, 0.94, "Standby", "promoted", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.2, sub_sz=7.8)

    add_arrow(s, x2 + cw + 0.05, sy + 0.64, 0.26, 0.24, "right", C_MUTED)

    # Scene 3: Key Engineering Proof -> WAIT_FOR_EXECUTED_GTID_SET!
    x3 = x2 + cw + gap
    add_accent_card(s, x3, sy, cw, sh, accent=C_EMERALD, bar_side="top", radius=0.06)
    add_textbox(s, x3 + 0.14, sy + 0.10, cw - 0.28, 0.26, "③ 反向 GTID 追平 ➔ 读回验证 RPO=0", size=10.0, color=C_EMERALD, bold=True, align=PP_ALIGN.CENTER)
    add_db_cylinder(s, x3 + 0.26, sy + 0.44, 1.18, 0.94, "DBMS1", "追平新写 ✓", C_EMERALD_BG, C_EMERALD, C_EMERALD, title_sz=9.2, sub_sz=7.8)
    add_check_badge(s, x3 + 1.36, sy + 0.54, d=0.30)
    add_arrow(s, x3 + 1.52, sy + 0.80, 0.80, 0.22, "left", C_EMERALD)
    add_textbox(s, x3 + 1.40, sy + 0.52, 1.04, 0.24, "WAIT_GTID", size=7.8, color=C_EMERALD, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)
    add_db_cylinder(s, x3 + 2.40, sy + 0.44, 1.18, 0.94, "Standby", "重挂热备", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=9.2, sub_sz=7.8)

    # Wide Lossless Live Failover Console Crop
    mx, my, mw, mh = 0.55, 2.92, 12.23, 3.66
    add_round_rect(s, mx, my, mw, mh, fill=C_DARK_FRAME, border=C_BORDER, border_pt=1.2, radius=0.03, shadow=True)
    add_fitted_picture(s, CROP_UI_HA, mx + 0.14, my + 0.10, mw - 0.28, mh - 0.20)

    by = 6.68
    add_textbox(s, 0.55, by + 0.04, 1.85, 0.34, "F5 实时监控：", size=10.8, color=C_BLUE_DARK, bold=True, valign=MSO_ANCHOR.MIDDLE)
    for idx, (ptxt, bg, bd, fg) in enumerate([
        ("5 节点状态", C_BLUE_BG, C_BLUE_BD, C_BLUE_DARK),
        ("5 表精确行数", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
        ("GTID 0s", C_AMBER_BG, C_AMBER_BD, C_AMBER),
        ("11 分片目录", C_TEAL_BG, C_TEAL_BD, C_TEAL),
        ("HDFS 2 DN", C_EMERALD_BG, C_EMERALD_BD, C_EMERALD),
    ]):
        add_pill(s, 2.38 + idx * 2.10, by + 0.03, 1.96, 0.36, ptxt, fill=bg, border=bd, text_color=fg, size=9.8)


def slide_10_scaling_migration(prs: Presentation):
    """Slide 10: A2–A4 Dependency-Ordered Migration (be_read BEFORE article!) & Co-Migrated User+Read."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "A2–A4 弹性拓扑与跨 DC 迁移", "保依赖有序扩缩容与跨 DC 联动迁移", 10, tag_w=2.85, tag_fill=C_AMBER_BG, tag_bd=C_AMBER_BD, tag_col=C_AMBER)

    ty, th = 1.24, 1.92

    # Left Track: Highlight the CRITICAL ordering invariant ("① 先迁 be_read 再迁 article"!)
    add_accent_card(s, 0.55, ty, 7.12, th, accent=C_BLUE, bar_side="top", radius=0.05)
    add_textbox(s, 0.72, ty + 0.12, 3.9, 0.28, "A2/A3 有序分片迁移 (保子查询依赖)", size=11.5, color=C_BLUE_DARK, bold=True)
    add_pill(s, 4.92, ty + 0.12, 2.58, 0.28, "校验 ➔ 原子切目录 ➔ 删源", fill=C_EMERALD_BG, border=C_EMERALD_BD, text_color=C_EMERALD, size=8.6)

    add_db_cylinder(s, 0.76, ty + 0.54, 1.44, 1.18, "DBMS2", "源节点", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=10.4, sub_sz=8.4)
    add_arrow(s, 2.32, ty + 0.80, 1.46, 0.24, "right", C_BLUE)
    add_pill(s, 2.38, ty + 0.50, 1.34, 0.26, "+扩容 683 ms", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=8.6)
    add_arrow(s, 2.32, ty + 1.30, 1.46, 0.24, "left", C_TEAL)
    add_pill(s, 2.38, ty + 1.56, 1.34, 0.24, "-排空 742 ms", fill=C_TEAL_BG, border=C_TEAL, text_color=C_TEAL, size=8.6)

    add_db_cylinder(s, 3.90, ty + 0.54, 1.54, 1.18, "DBMS3", "4分片·11,022行", C_ROSE_BG, C_ROSE, C_ROSE, title_sz=10.2, sub_sz=8.0)

    # Numbered dependency order stack (THE PROFESSOR KILLER DETAIL!)
    order_chips = [
        ("① 先迁 beread_tech", C_ROSE_BG, C_ROSE),
        ("② 再迁 article_tech", C_BLUE_BG, C_BLUE_DARK),
        ("③ 迁 weekly / monthly", C_AMBER_BG, C_AMBER),
        ("④ 3 节点 10K 透明 ✓", C_EMERALD_BG, C_EMERALD),
    ]
    for idx, (ct, cbg, cfg) in enumerate(order_chips):
        add_pill(s, 5.60, ty + 0.50 + idx * 0.32, 1.88, 0.26, ct, fill=cbg, border=None, text_color=cfg, size=8.3)

    # Right Track: A4 Bundled User + Read Co-Migration
    rx, rw = 7.88, 4.90
    add_accent_card(s, rx, ty, rw, th, accent=C_AMBER, bar_side="top", radius=0.05)
    add_textbox(s, rx + 0.16, ty + 0.12, rw - 0.32, 0.28, "A4 跨 DC 联动迁 (守住同地 JOIN)", size=11.5, color=C_AMBER, bold=True)

    add_db_cylinder(s, rx + 0.20, ty + 0.52, 1.52, 1.18, "DC1 · D1", "User(BJ)+Read", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=10.0, sub_sz=8.0)
    add_arrow(s, rx + 1.84, ty + 0.98, 1.22, 0.28, "right", C_AMBER)
    add_pill(s, rx + 1.76, ty + 0.62, 1.38, 0.28, "region➔HK 6.8ms", fill=C_AMBER_BG, border=C_AMBER, text_color=C_AMBER, size=8.2)
    add_db_cylinder(s, rx + 3.18, ty + 0.52, 1.52, 1.18, "DC2 · D2", "User(HK)+Read", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=10.0, sub_sz=8.0)
    add_textbox(s, rx + 0.18, ty + 1.66, rw - 0.36, 0.22, "仅迁 User 会破坏同地连接 ➔ 打包同迁关联 Read", size=8.2, color=C_MUTED, bold=True, align=PP_ALIGN.CENTER, margin_tb=0)

    add_round_rect(s, 0.55, 3.30, 12.23, 3.76, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.1, radius=0.04, shadow=True)
    add_fitted_picture(s, FIG_HA_SCALE, 0.70, 3.38, 11.93, 3.60)


def slide_11_scorecard_tradeoffs(prs: Presentation):
    """Slide 11: 9/9 Verified Scorecard + 4 Honest Empirical Tradeoffs -> Production Upgrades (NO team split!)."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "9/9 全功能验收 · 工程权衡与演进", "全功能验收总结与生产级演进洞察", 11, tag_w=2.95, tag_fill=C_EMERALD_BG, tag_bd=C_EMERALD_BD, tag_col=C_EMERALD)

    # LEFT HALF (52%): Compact 3x3 Verified Scorecard Grid
    lx, lw = 0.55, 6.46
    add_accent_card(s, lx, 1.28, lw, 4.74, accent=C_EMERALD, bar_side="top", radius=0.05)
    add_textbox(s, lx + 0.18, 1.40, 4.2, 0.30, "9 / 9 双机实测全部通过", size=12.5, color=C_EMERALD, bold=True)
    add_pill(s, lx + lw - 1.98, 1.40, 1.80, 0.28, "F1–F5 + A1–A4 ✓", fill=C_EMERALD_BG, border=C_EMERALD_BD, text_color=C_EMERALD, size=9.2)

    items = [
        ("F1", "并行导入", "18.2s · 256MB/s", C_BLUE, C_BLUE_BG),
        ("F2", "SQL 优化", "20,538× · 722 QPS", C_BLUE, C_BLUE_BG),
        ("F3", "Be-Read", "1.66 s · 99% 减流", C_BLUE, C_BLUE_BG),
        ("F4", "Top-5 视频", "20 ms / 0.19 ms", C_TEAL, C_TEAL_BG),
        ("F5", "实时监控", "5 节点 · GTID 0s", C_TEAL, C_TEAL_BG),
        ("A1", "热备容错", "20.4 ms · RPO=0", C_ROSE, C_ROSE_BG),
        ("A2", "动态扩容", "683 ms · +DBMS3", C_AMBER, C_AMBER_BG),
        ("A3", "优雅下线", "742 ms · 零丢失", C_PURPLE, C_PURPLE_BG),
        ("A4", "跨DC迁移", "6.8 ms 同地迁", C_PURPLE, C_PURPLE_BG),
    ]
    cw, ch, gx, gy = 1.96, 1.24, 0.12, 0.14
    for idx, (code, name, val, col, bg) in enumerate(items):
        r, c = divmod(idx, 3)
        cx = lx + 0.18 + c * (cw + gx)
        cy = 1.84 + r * (ch + gy)
        add_round_rect(s, cx, cy, cw, ch, fill=C_BG, border=C_BORDER_SOFT, border_pt=0.95, radius=0.10)
        add_pill(s, cx + 0.10, cy + 0.10, 0.46, 0.24, code, fill=bg, border=col, text_color=col, size=8.6)
        add_check_badge(s, cx + cw - 0.22, cy + 0.22, d=0.26)
        add_rich_lines(s, cx + 0.08, cy + 0.42, cw - 0.16, 0.74, [(name, 11.2, C_INK, True), (val, 9.8, col, True)], align=PP_ALIGN.CENTER, space_after_pt=3)

    # RIGHT HALF (45%): 4 Honest Empirical Bottlenecks -> Production Upgrades (Professor-Killer Insight!)
    rx, rw = 7.22, 5.56
    add_accent_card(s, rx, 1.28, rw, 4.74, accent=C_BLUE_DARK, bar_side="top", radius=0.05)
    add_textbox(s, rx + 0.18, 1.40, 4.8, 0.30, "实测瓶颈洞察 ➔ 生产演进方向", size=12.5, color=C_BLUE_DARK, bold=True)

    upgrades = [
        ("32t 吞吐瓶颈", "单进程 GIL · 前置 AST", "AST 缓存 + etcd + 多 Worker", "破单核瓶颈 · 线性扩 QPS", C_BLUE, C_BLUE_BG),
        ("写原子边界", "异步 GTID · 无 XA 2PC", "Semi-Sync + XA 2PC", "消异步窗口 · 强一致兜底", C_ROSE, C_ROSE_BG),
        ("分析与冷读", "6 扫描 12s · 串行读 HDFS", "日➔周月 Roll-up + 5并发读", "12s 降秒级 · 冷读降 3×", C_TEAL, C_TEAL_BG),
        ("亿级扩展性", "内存路由表 · HDFS 小文件", "分片前缀 ID + HAR 打包", "去大路由表 · 降 NN 内存", C_AMBER, C_AMBER_BG),
    ]
    for idx, (tag, btl, upg, payoff, col, bg) in enumerate(upgrades):
        uy = 1.84 + idx * 1.02
        add_round_rect(s, rx + 0.18, uy, rw - 0.36, 0.88, fill=C_BG, border=C_BORDER_SOFT, border_pt=0.95, radius=0.12)
        add_node_box(s, rx + 0.26, uy + 0.10, 2.18, 0.68, tag, btl, C_WHITE, col, col, title_sz=9.8, sub_sz=8.0, radius=0.14)
        add_arrow(s, rx + 2.52, uy + 0.34, 0.28, 0.20, "right", col)
        add_node_box(s, rx + 2.88, uy + 0.10, 2.42, 0.68, upg, payoff, bg, col, C_INK, title_sz=9.4, sub_sz=7.8, radius=0.14)

    # Bottom Clean Highlights + Play Demo Banner
    by = 6.18
    add_round_rect(s, 0.55, by, 12.23, 0.84, fill=C_BLUE_DARK, border=None, radius=0.14, shadow=True)
    add_textbox(
        s, 0.82, by + 0.14, 8.6, 0.56,
        "核心亮点：真双机容器化  ·  零重算 & 25K× 减流量  ·  零转码视频  ·  反向 GTID RPO=0",
        size=12.8, color=C_WHITE, bold=True, valign=MSO_ANCHOR.MIDDLE,
    )
    add_pill(s, 9.58, by + 0.18, 2.96, 0.48, "▶ 下一页：实机 Demo ➔", fill=C_BLUE, border=None, text_color=C_WHITE, size=12.0)


def slide_12_demo_video(prs: Presentation):
    """Slide 12: Embedded 1080p MP4 Demo Video + 6-Chapter Timecode Index & Q&A."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "实机演示 · Q&A", "端到端全功能实机演示（1080p 内嵌）", 12, tag_w=2.05)

    add_pill(s, 9.55, 0.60, 3.23, 0.40, "▶ 2 分 27 秒 · H.264 内嵌播放", fill=C_WHITE, border=C_BORDER, text_color=C_BLUE_DARK, size=10.8)

    vx, vy, vw, vh = 0.55, 1.30, 9.08, 5.44
    add_round_rect(s, vx, vy, vw, vh, fill=C_DARK_FRAME, border=C_BORDER, border_pt=1.2, radius=0.03, shadow=True)
    s.shapes.add_movie(
        VIDEO_ZH,
        Inches(vx + 0.14), Inches(vy + 0.12), Inches(8.80), Inches(4.95),
        poster_frame_image=POSTER_MONITOR,
        mime_type="video/mp4",
    )
    add_textbox(s, vx + 0.14, vy + vh - 0.34, vw - 0.28, 0.30, "▶  点击画面即可播放 · 支持随时拖拽至右侧任意章节", size=9.8, color=RGBColor(0xCB, 0xD5, 0xE1), bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    rx, ry, rw, rh = 9.82, 1.30, 2.96, 5.44
    add_accent_card(s, rx, ry, rw, rh, accent=C_BLUE, bar_side="top", radius=0.04)
    add_textbox(s, rx + 0.16, ry + 0.14, rw - 0.32, 0.30, "章节索引", size=12.5, color=C_BLUE_DARK, bold=True)

    chapters = [
        ("00:04", "01 监控与分片", "F1·F5", C_BLUE, C_BLUE_BG),
        ("00:17", "02 SQL 消融", "F2", C_PURPLE, C_PURPLE_BG),
        ("00:54", "03 Top-5 视频", "F3·F4", C_TEAL, C_TEAL_BG),
        ("01:21", "04 CRUD / 迁移", "F2·A4", C_AMBER, C_AMBER_BG),
        ("01:40", "05 20ms 容错", "A1", C_ROSE, C_ROSE_BG),
        ("02:02", "06 扩缩容审计", "A2·A3", C_EMERALD, C_EMERALD_BG),
    ]
    for idx, (ts, title, req, col, bg) in enumerate(chapters):
        cy = ry + 0.56 + idx * 0.78
        add_round_rect(s, rx + 0.14, cy, rw - 0.28, 0.68, fill=C_BG, border=C_BORDER_SOFT, border_pt=0.9, radius=0.14)
        add_pill(s, rx + 0.22, cy + 0.08, 0.72, 0.24, ts, fill=bg, border=None, text_color=col, size=8.8)
        add_pill(s, rx + rw - 0.94, cy + 0.08, 0.72, 0.24, req, fill=C_WHITE, border=C_BORDER_SOFT, text_color=C_MUTED, size=8.2)
        add_textbox(s, rx + 0.22, cy + 0.35, rw - 0.44, 0.28, title, size=10.8, color=C_INK, bold=True)

    add_textbox(s, 0.55, 6.84, 7.8, 0.32, "感谢各位老师聆听 · 欢迎提问（Q&A）", size=12, color=C_BLUE_DARK, bold=True, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(s, 8.35, 6.84, 3.45, 0.32, "袁子为（2026310771） & Pablo Biedma (2026380020)", size=10.5, color=C_MUTED, bold=True, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)


# ---------------------------------------------------------------------------
# Speaker Notes: Natural 5-Min Engineering Narrative Preempting All 14 Judge Qs
# ---------------------------------------------------------------------------

SPEAKER_NOTES_ZH = {
    1: "各位老师、助教大家好，我是袁子为，今天由我和 Pablo Biedma 共同汇报我们的分布式数据库系统课程项目。整套系统容器化部署在两台真实物理机 qjh000 和 qjh002 上，完整达成全部 5 项必做和 4 项选做加分功能。接下来约 5 分钟，我将沿着真实分布式系统的几个核心设计难题与权衡展开汇报，最后播放内嵌实机演示。",
    2: "先看作业输入与整体实现全景。题目要求管理 5 张关系表（含 100 万条 Read，且 Be-Read 和 Popular-Rank 必须自己聚合算出）以及 16 GB 正文图片视频，并对照题目 Figure 1 搭出缓存、多 DBMS、热备和 HDFS。右边是我们全部 9/9 功能的实现矩阵。",
    3: "对照题目 Figure 1，我们用 Docker Compose 在两台物理机上部署了 10 个容器。DC1 运行协调器、Redis 7、DBMS1 主库、DBMS2 热备和 HDFS NameNode+DN1；DC2 运行 DBMS2 主库、DBMS1 热备、弹性节点 DBMS3 和 HDFS DN2。HDFS 显式配置了 host 网络，确保 WebHDFS 307 重定向直指真实局域网 IP，实现控制面与数据面彻底分离。",
    4: "一切优化的起点是数据放置与两级解耦目录。上方五表比例条确立了两条同地不变量：百万级 Read 严格跟随 User 同地、Be-Read 跟随 Article 双副本。更重要的是下方这条两级动态路由：SQL 从不写死物理主机，而是先查 11 逻辑分片归属（扩缩容只切这一层），再映射到活跃主/备物理端点（容错只切这一层），彻底解耦查询与拓扑变化。",
    5: "批量导入阶段我们做了流式 TSV 拆流加并行 LOAD DATA INFILE，102 万行 18.22 秒完成。这里有两个值得关注的实测细节：第一，纯数据库写入快了 34.5%，但端到端只快 20.8%，因为单线程 Python 解析 100 万行 JSON 占了 6 秒（典型 Amdahl 瓶颈），且灌库时同时维护 4 个二级索引与 GTID binlog；第二，WebHDFS 在 8 线程达峰 255.7 MB/s，16 线程反而回落，是因为 608 KB 小文件高频争抢 NameNode 元数据写锁。",
    6: "查询优化层面，我们重点攻克了三个分布式数据库经典陷阱：第一，science 双副本极易在 COUNT(*) 时重算成 14,500，我们用贪心最小集合覆盖让 2 节点只查 DBMS2、扩容后 3 节点只查互斥的 DBMS1 与 DBMS3（自动裁剪 DBMS2），精确返回 10,000；第二，Q4 利用同地加双副本实现零跨机 Shuffle（3.38 ms），而 Q5 全类别则先按集合覆盖拉取 Article（≤10K 行），命中高选择性时注入 aid IN 半连接，再下推本地 User⋈Read 过滤并 Hash 归并（85 ms）；第三，面对 60/40 地区倾斜，AST 把 AVG 拆为 SUM 与 COUNT 两阶段归并，避免“均值的均值”误差。",
    7: "再看写一致、缓存与消融实测。写 science 文章时，协调器并行双写两节点（ROWA，2.4 ms），并通过 Redis 表版本号 INCR 实现 O(1) 瞬时失效，彻底避免 KEYS * 阻塞单线程 Redis。下方 6 类消融对比中，Q4 加速 20,538 倍并非只是避开了 Python 循环，核心本质是跨机网络传输从 102 万行骤降到最多 40 行（25,000 倍流量削减）；叠加缓存后峰值吞吐达 721.9 QPS，P95 尾延迟压缩 4.2 倍。",
    8: "针对 F3 和 F4：重算 Be-Read 时，分片本地 GROUP BY 配合 1 MB 的 GROUP_CONCAT 阈值防止 MySQL 默认 1 KB 静默截断，把 100 万行压缩成 1 万条局部结果（99% 网络流量削减），合并仅 35 ms，全流程 1.66 秒。Top-5 查询方面，3 表数据库 JOIN 仅 2.4 ms，冷查 20 ms 里 88% 在顺序读 HDFS；浏览器原生播 .flv 我们采用 ffmpeg -c copy +faststart 零转码重封装并配合 HTTP 206 拖拽，彻底省去转码开销。",
    9: "针对 A1 高可用，大家最关心的问题是：主库宕机期间写到热备的新数据，恢复回切时会不会丢？我们的三步协议给出严格保证：常态双向 ROW-GTID 零延迟同步；主库故障后 20.4 ms 解除异地热备只读接管读写；主库恢复时先临时挂为热备的反向从库，并阻塞等待 WAIT_FOR_EXECUTED_GTID_SET 追平全部故障期新写入，读回校验 100% 留存后再回切，严格做到 RPO = 0。下方是演练中的 F5 实时监控台实景。",
    10: "针对 A2–A4 动态拓扑变更，我们特别注意了派生依赖一致性：扩容 DBMS3 时，因为 be_read 表没有 category 列（依赖子查询过滤），无论扩容还是排空下线，都必须严格先迁 beread_technology 再迁 article_technology，行数校验通过后才原子切换目录并失效缓存（扩容 683 ms，排空 742 ms）。而用户修改 region 跨 DC 迁移时，必须打包同迁 User 和全部关联 Read（6.8 ms），才能守住同地 JOIN 不变量。",
    11: "最后既看成果，也诚实复盘压测暴露的真实瓶颈与演进方向：左侧 9/9 项功能双机实测全部通过；右侧直接给出 4 个生产级演进抓手——32 并发吞吐封顶源于单进程 GIL 与前置 AST 解析（加 AST LRU + etcd + 多 Worker 可线性扩展）；强一致可升级 Semi-Sync + XA 2PC；Popular-Rank 6 次扫描可改为日到周月内存 Roll-up；亿级规模下路由表可演进为分片前缀 ID。接下来直接播放实机演示。",
    12: "现在播放内嵌的 2 分 27 秒 1080p 端到端实机演示，依次验证全部 6 大章节。右侧提供精确时间戳，问答环节可随时定位重播。感谢各位老师聆听，欢迎提问！",
}


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide_01_cover(prs)
    slide_02_blueprint(prs)
    slide_03_architecture(prs)
    slide_04_placement_indirection(prs)
    slide_05_ingestion_bottleneck(prs)
    slide_06_optimizer_core(prs)
    slide_07_consistency_ablation(prs)
    slide_08_analytics_media(prs)
    slide_09_ha_failover(prs)
    slide_10_scaling_migration(prs)
    slide_11_scorecard_tradeoffs(prs)
    slide_12_demo_video(prs)

    for idx, slide in enumerate(prs.slides, 1):
        note = SPEAKER_NOTES_ZH.get(idx)
        if note:
            tf = slide.notes_slide.notes_text_frame
            tf.clear()
            tf.text = note

    prs.save(OUT_PPTX)
    print(f"Saved judge-ready graphic-first PPTX: {OUT_PPTX} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
