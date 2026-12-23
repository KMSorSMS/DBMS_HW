#!/usr/bin/env python3
"""
Generate a 100% native editable, GRAPHIC-FIRST, judge-ready 12-slide (~5 min) ENGLISH PowerPoint
defense deck (DDB_Defense_EN.pptx) for the Distributed Database Systems Course Project (DDBMS).

Identical visual architecture & narrative arc to DDB_Defense_ZH.pptx, with:
- Crisp English labels sized cleanly to every shape
- Zero 2-person workload split
- Native embedded all-English 1080p demo video (demo_walkthrough_en.mp4) on Slide 12
- Full 5-minute English Speaker Notes tailored for Pablo Biedma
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
OUT_PPTX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Historical_EN.pptx")

FIG_BULK = os.path.join(BASE_DIR, "report/figures/fig1_bulkload_hdfs.png")
FIG_ABLATION = os.path.join(BASE_DIR, "report/figures/fig2_ablation_queries.png")
FIG_HA_SCALE = os.path.join(BASE_DIR, "report/figures/fig5_ha_scaling.png")
CROP_UI_TOP5 = os.path.join(BASE_DIR, "slides_assets/crop_ui_top5_video.png")
CROP_UI_HA = os.path.join(BASE_DIR, "slides_assets/crop_ui_failover.png")
POSTER_MONITOR = os.path.join(BASE_DIR, "report/figures/ui/ui_01_monitor.png")
VIDEO_EN = os.path.join(BASE_DIR, "demo_walkthrough_en.mp4")

# Semantic Color System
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
FONT_EN = "Helvetica Neue"
TOTAL_PAGES = 12


# ---------------------------------------------------------------------------
# Native Vector Primitives & Semantic Visual Icons
# ---------------------------------------------------------------------------

def set_font(run, size_pt: float, color: RGBColor = C_INK, bold: bool = False, name: str = FONT_EN):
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
    title_sz: float = 10.4, sub_sz: float = 8.2, dashed: bool = False,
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
    text_color: RGBColor = C_BLUE, size: float = 9.8, bold: bool = True,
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
    tag_w: float = 2.65, tag_fill: RGBColor = C_BLUE_BG,
    tag_bd: RGBColor = C_BLUE_BD, tag_col: RGBColor = C_BLUE,
    title_sz: float = 21.5, title_w: float = 8.8,
):
    add_rect(slide, 0, 0, 13.333, 0.065, fill=C_BLUE_DARK)
    add_pill(slide, 0.55, 0.26, tag_w, 0.30, tag, fill=tag_fill, border=tag_bd, text_color=tag_col, size=9.6)
    add_textbox(slide, 0.52, 0.60, title_w, 0.54, title, size=title_sz, color=C_INK, bold=True)
    add_textbox(
        slide, 11.75, 7.16, 1.05, 0.26, f"{page_num:02d} / {TOTAL_PAGES:02d}",
        size=9, color=RGBColor(0x94, 0xA3, 0xB8), bold=True, align=PP_ALIGN.RIGHT,
    )


def add_kpi_badge(slide, x: float, y: float, w: float, h: float, value: str, label: str, accent: RGBColor = C_BLUE, val_sz: float = 18.5):
    add_accent_card(slide, x, y, w, h, accent=accent, bar_side="left", radius=0.12)
    add_rich_lines(
        slide, x + 0.14, y + 0.04, w - 0.18, h - 0.08,
        [(value, val_sz, accent, True), (label, 8.8, C_MUTED, False)],
        space_after_pt=1.5, margin_lr=0.04, margin_tb=0.02,
    )


def add_node_box(
    slide, x: float, y: float, w: float, h: float, title: str, subtitle: str = "",
    fill: RGBColor = C_WHITE, border: RGBColor = C_BORDER, title_col: RGBColor = C_INK,
    sub_col: RGBColor = C_MUTED, title_sz: float = 10.6, sub_sz: float = 8.2, radius: float = 0.14,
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

    add_pill(s, 0.65, 0.88, 3.65, 0.36, "Distributed Database Systems · Defense", fill=C_BLUE_BG, border=C_BLUE_BD, text_color=C_BLUE, size=10.4)
    add_rich_lines(
        s, 0.62, 1.44, 6.45, 1.85,
        [("Containerized Multi-Host", 32, C_INK, True), ("Distributed Database System", 32, C_BLUE_DARK, True)],
        valign=MSO_ANCHOR.TOP, space_after_pt=6,
    )
    add_textbox(s, 0.65, 3.16, 6.35, 0.42, "Two Physical Hosts · SQL Optimizer · GTID Failover · HDFS Media", size=13.5, color=C_MUTED)

    add_accent_card(s, 0.65, 3.88, 5.95, 0.64, accent=C_EMERALD, bar_side="left", radius=0.14)
    add_pill(s, 0.88, 4.02, 0.85, 0.34, "9 / 9", fill=C_EMERALD, border=None, text_color=C_WHITE, size=11.5)
    add_textbox(s, 1.84, 3.98, 4.65, 0.42, "All Core (F1–F5) + All Bonus (A1–A4) Verified", size=12.2, color=C_INK, bold=True, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(s, 0.65, 4.84, 6.3, 0.40, "Ziwei Yuan (2026310771)   &   Pablo Biedma (2026380020)", size=14, color=C_MUTED, bold=True)

    rx, ry, rw, rh = 7.18, 0.88, 5.56, 4.46
    add_round_rect(s, rx, ry, rw, rh, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.1, radius=0.05, shadow=True)

    d1x, dy, dw, dh = rx + 0.24, ry + 0.26, 2.22, 3.94
    add_round_rect(s, d1x, dy, dw, dh, fill=C_BLUE_BG, border=C_BLUE, border_pt=1.4, radius=0.06, dashed=True)
    add_pill(s, d1x + 0.16, dy + 0.12, dw - 0.32, 0.30, "DC1 · qjh000", fill=C_BLUE, border=None, text_color=C_WHITE, size=10.0)
    add_node_box(s, d1x + 0.16, dy + 0.54, 1.18, 0.62, "Coordinator", "sqlglot", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.4, sub_sz=8.0)
    add_round_rect(s, d1x + 1.42, dy + 0.54, 0.64, 0.62, fill=C_EMERALD_BG, border=C_EMERALD, border_pt=1.2, radius=0.14)
    add_lightning(s, d1x + 1.60, dy + 0.60, 0.28, 0.32, C_EMERALD)
    add_textbox(s, d1x + 1.42, dy + 0.90, 0.64, 0.24, "Redis", size=8, color=C_EMERALD, bold=True, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)
    add_db_cylinder(s, d1x + 0.16, dy + 1.32, 0.92, 1.18, "DBMS1", "Beijing", C_WHITE, C_BLUE, C_BLUE_DARK, title_sz=9.4, sub_sz=8.0)
    add_db_cylinder(s, d1x + 1.16, dy + 1.32, 0.90, 1.18, "Stby 2", "GTID", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=9.2, sub_sz=8.0)
    add_round_rect(s, d1x + 0.16, dy + 2.68, dw - 0.32, 1.06, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.3, radius=0.12)
    add_hdfs_blocks_icon(s, d1x + 0.30, dy + 2.86, cols=3, rows=2, bw=0.22, bh=0.18, gap=0.05)
    add_rich_lines(s, d1x + 1.08, dy + 2.76, 0.94, 0.88, [("HDFS", 10.8, C_TEAL, True), ("NN+DN1", 8.2, C_MUTED, False)], align=PP_ALIGN.CENTER)

    d2x = rx + rw - 0.24 - dw
    add_round_rect(s, d2x, dy, dw, dh, fill=C_PURPLE_BG, border=C_PURPLE, border_pt=1.4, radius=0.06, dashed=True)
    add_pill(s, d2x + 0.16, dy + 0.12, dw - 0.32, 0.30, "DC2 · qjh002", fill=C_PURPLE, border=None, text_color=C_WHITE, size=10.0)
    add_db_cylinder(s, d2x + 0.16, dy + 0.54, 0.92, 1.18, "DBMS2", "HK+All", C_WHITE, C_BLUE, C_BLUE_DARK, title_sz=9.4, sub_sz=8.0)
    add_db_cylinder(s, d2x + 1.16, dy + 0.54, 0.90, 1.18, "Stby 1", "GTID", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=9.2, sub_sz=8.0)
    add_db_cylinder(s, d2x + 0.44, dy + 1.84, 1.34, 0.76, "DBMS3", "Elastic", C_ROSE_BG, C_ROSE, C_ROSE, title_sz=9.4, sub_sz=8.0, dashed=True)
    add_round_rect(s, d2x + 0.16, dy + 2.68, dw - 0.32, 1.06, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.3, radius=0.12)
    add_hdfs_blocks_icon(s, d2x + 0.30, dy + 2.86, cols=3, rows=2, bw=0.22, bh=0.18, gap=0.05)
    add_rich_lines(s, d2x + 1.08, dy + 2.76, 0.94, 0.88, [("HDFS", 10.8, C_TEAL, True), ("DN2 · 2×", 8.2, C_MUTED, False)], align=PP_ALIGN.CENTER)

    mx, mw = d1x + dw + 0.06, d2x - (d1x + dw) - 0.12
    add_arrow(s, mx, dy + 0.80, mw, 0.22, "lr", C_BLUE)
    add_arrow(s, mx, dy + 1.82, mw, 0.22, "lr", C_AMBER)
    add_arrow(s, mx, dy + 3.08, mw, 0.22, "lr", C_TEAL)

    chips = [
        ("5×", "MySQL 8.0", "Primary + Stby + Elastic", C_BLUE),
        ("O(1)", "Redis 7", "Versioned Invalidation", C_EMERALD),
        ("2×", "Hadoop HDFS", "16 GB Media Streaming", C_TEAL),
        ("20K×", "sqlglot", "AST Query Optimizer", C_PURPLE),
    ]
    cw, gap = 2.82, 0.25
    for idx, (num, title, sub, col) in enumerate(chips):
        cx = 0.65 + idx * (cw + gap)
        add_accent_card(s, cx, 5.74, cw, 1.12, accent=col, bar_side="top", radius=0.10)
        add_circle(s, cx + 0.16, 6.00, 0.64, fill=col, text=num, text_color=C_WHITE, size=11.0)
        add_rich_lines(s, cx + 0.88, 5.90, cw - 0.96, 0.82, [(title, 13.5, C_INK, True), (sub, 9.2, C_MUTED, False)], space_after_pt=3)


def slide_02_blueprint(prs: Presentation):
    """Slide 2: Assignment Inputs -> 9/9 Icon Implementation Blueprint."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "Scope · 9/9 Delivery", "Assignment Inputs & Full 9/9 Feature Blueprint", 2, tag_w=2.35)

    lx, lw = 0.55, 3.85
    add_accent_card(s, lx, 1.32, lw, 5.66, accent=C_BLUE_DARK, bar_side="top", radius=0.05)
    add_textbox(s, lx + 0.18, 1.44, lw - 0.36, 0.32, "Assignment Inputs (Given)", size=12.5, color=C_BLUE_DARK, bold=True)
    add_textbox(s, lx + 0.18, 1.84, lw - 0.36, 0.26, "Structured: 5 Relational Tables", size=10.0, color=C_MUTED, bold=True)
    add_db_cylinder(s, lx + 0.18, 2.14, 1.08, 0.92, "User", "10K", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.6, sub_sz=8.2)
    add_db_cylinder(s, lx + 1.38, 2.14, 1.08, 0.92, "Article", "10K", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=9.6, sub_sz=8.2)
    add_db_cylinder(s, lx + 2.58, 2.14, 1.08, 0.92, "Read", "1M", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.6, sub_sz=8.2)

    add_arrow(s, lx + 1.78, 3.12, 0.26, 0.28, "down", C_PURPLE)
    add_textbox(s, lx + 2.08, 3.13, 1.55, 0.26, "Must Compute", size=9.0, color=C_PURPLE, bold=True)
    add_db_cylinder(s, lx + 0.38, 3.44, 1.42, 0.88, "Be-Read", "10K Agg", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.6, sub_sz=8.2, dashed=True)
    add_db_cylinder(s, lx + 2.04, 3.44, 1.42, 0.88, "Popular", "139 Ranks", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.6, sub_sz=8.2, dashed=True)

    add_rect(s, lx + 0.20, 4.48, lw - 0.40, 0.015, fill=C_BORDER_SOFT)
    add_textbox(s, lx + 0.18, 4.60, lw - 0.36, 0.26, "Unstructured: 16 GB Media", size=10.0, color=C_TEAL, bold=True)
    for idx, (ft, fs, fbg, fcol) in enumerate([("TXT", "Text", C_TEAL_BG, C_TEAL), ("JPG", "1–5 Imgs", C_BLUE_BG, C_BLUE), ("▶ FLV", "5% Video", C_AMBER_BG, C_AMBER)]):
        add_node_box(s, lx + 0.18 + idx * 1.20, 4.92, 1.08, 0.72, ft, fs, fbg, fcol, fcol, title_sz=10.2, sub_sz=8.2, radius=0.14)

    add_pill(s, lx + 0.18, 5.84, lw - 0.36, 0.38, "APP ➔ Cache ➔ DBMS/Standby ➔ HDFS", fill=C_GRAY_BG, border=C_BORDER, text_color=C_INK, size=8.4)
    add_pill(s, lx + 0.18, 6.32, lw - 0.36, 0.42, "Deployed: qjh000 ⇄ qjh002 (2 Hosts)", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=9.2)

    add_arrow(s, 4.50, 3.85, 0.46, 0.56, "right", C_EMERALD)

    rx, rw = 5.08, 7.70
    add_accent_card(s, rx, 1.32, rw, 2.74, accent=C_BLUE, bar_side="top", radius=0.05)
    add_textbox(s, rx + 0.18, 1.44, 4.8, 0.32, "Core Requirements (5 / 5 Done)", size=12.5, color=C_BLUE_DARK, bold=True)
    add_pill(s, rx + rw - 1.65, 1.44, 1.45, 0.28, "Mandatory", fill=C_BLUE_BG, border=C_BLUE_BD, text_color=C_BLUE_DARK, size=9.0)

    core = [
        ("F1", "⬇", "Bulk Load", "INFILE+HDFS", "18.22 s", C_BLUE, C_BLUE_BG),
        ("F2", "★", "SQL Optim", "SetCover+Push", "20,538×", C_PURPLE, C_PURPLE_BG),
        ("F3", "Σ", "Be-Read", "2-Phase Agg", "1.66 s", C_BLUE, C_BLUE_BG),
        ("F4", "▶", "Top-5 Media", "Zero-Transcode", "20 ms", C_TEAL, C_TEAL_BG),
        ("F5", "◎", "Monitor", "4-Tab Web UI", "5 Nodes", C_EMERALD, C_EMERALD_BG),
    ]
    cw = 1.38
    for idx, (code, ico, name, how, val, col, bg) in enumerate(core):
        cx = rx + 0.18 + idx * (cw + 0.11)
        cy = 1.86
        add_round_rect(s, cx, cy, cw, 2.06, fill=C_BG, border=C_BORDER_SOFT, border_pt=1.0, radius=0.10)
        add_pill(s, cx + 0.08, cy + 0.08, 0.42, 0.22, code, fill=col, border=None, text_color=C_WHITE, size=8.2)
        add_circle(s, cx + 0.43, cy + 0.34, 0.52, fill=bg, border=col, border_pt=1.3, text=ico, text_color=col, size=15)
        add_rich_lines(s, cx + 0.04, cy + 0.90, cw - 0.08, 1.08, [(name, 10.6, C_INK, True), (how, 8.2, C_MUTED, False), (val, 11.8, col, True)], align=PP_ALIGN.CENTER, space_after_pt=2.5)

    add_accent_card(s, rx, 4.24, rw, 2.74, accent=C_AMBER, bar_side="top", radius=0.05)
    add_textbox(s, rx + 0.18, 4.36, 4.8, 0.32, "Bonus Challenges (4 / 4 Done)", size=12.5, color=C_AMBER, bold=True)
    add_pill(s, rx + rw - 1.65, 4.36, 1.45, 0.28, "All Bonus", fill=C_AMBER_BG, border=C_AMBER_BD, text_color=C_AMBER, size=9.0)

    bonus = [
        ("A1", "◈", "Hot Standby", "Reverse GTID", "20.4 ms · RPO=0", C_ROSE, C_ROSE_BG),
        ("A2", "＋", "Scale-Out", "BeRead→Art", "683 ms · 11K", C_BLUE, C_BLUE_BG),
        ("A3", "－", "Node Drop", "Zero-Loss Drain", "742 ms Safe", C_TEAL, C_TEAL_BG),
        ("A4", "⇄", "Cross-DC", "User+Read Pack", "6.8 ms Co-Loc", C_PURPLE, C_PURPLE_BG),
    ]
    bw = 1.74
    for idx, (code, ico, name, how, val, col, bg) in enumerate(bonus):
        bx = rx + 0.18 + idx * (bw + 0.125)
        by = 4.78
        add_round_rect(s, bx, by, bw, 2.06, fill=C_BG, border=C_BORDER_SOFT, border_pt=1.0, radius=0.10)
        add_pill(s, bx + 0.08, by + 0.08, 0.44, 0.22, code, fill=col, border=None, text_color=C_WHITE, size=8.2)
        add_circle(s, bx + 0.61, by + 0.34, 0.52, fill=bg, border=col, border_pt=1.3, text=ico, text_color=col, size=15)
        add_rich_lines(s, bx + 0.04, by + 0.90, bw - 0.08, 1.08, [(name, 10.6, C_INK, True), (how, 8.2, C_MUTED, False), (val, 10.2, col, True)], align=PP_ALIGN.CENTER, space_after_pt=2.5)


def slide_03_architecture(prs: Presentation):
    """Slide 3: Two-Host Physical Container Architecture."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "Architecture · Spec Fig.1", "Two-Host Containerized Deployment Architecture", 3, tag_w=2.50)

    add_node_box(s, 1.45, 1.28, 4.75, 0.62, "▣  Web Monitor & Demo Console (:28080)", "4-Tab Live Ops + SQL Workbench", C_WHITE, C_BLUE, C_BLUE_DARK, title_sz=11.4, sub_sz=8.8)
    add_node_box(s, 7.10, 1.28, 4.75, 0.62, ">_  SQL CLI & Automated Test Suite", "ddb_cli.py · smoke_test.py", C_WHITE, C_BLUE, C_BLUE_DARK, title_sz=11.4, sub_sz=8.8)
    add_arrow(s, 3.65, 1.94, 0.26, 0.28, "down", C_BLUE)

    d1x, dy, dw, dh = 0.55, 2.26, 5.45, 4.44
    add_round_rect(s, d1x, dy, dw, dh, fill=C_WHITE, border=C_BLUE, border_pt=1.8, radius=0.04, shadow=True, dashed=True)
    add_pill(s, d1x + 0.22, dy + 0.14, 3.35, 0.34, "DC1 · qjh000 (172.31.32.2)", fill=C_BLUE, border=None, text_color=C_WHITE, size=10.6)

    add_node_box(s, d1x + 0.22, dy + 0.62, 2.96, 0.92, "⚙ Coordinator (:28080)", "sqlglot · 11-Frag Catalog · Heartbeat", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=11.0, sub_sz=8.4)
    add_arrow(s, d1x + 3.23, dy + 0.97, 0.28, 0.22, "lr", C_EMERALD)
    add_round_rect(s, d1x + 3.56, dy + 0.62, 1.66, 0.92, fill=C_EMERALD_BG, border=C_EMERALD, border_pt=1.4, radius=0.14)
    add_lightning(s, d1x + 3.68, dy + 0.80, 0.30, 0.48, C_EMERALD)
    add_rich_lines(s, d1x + 4.00, dy + 0.68, 1.18, 0.78, [("Redis 7", 10.6, C_EMERALD, True), ("O(1) Cache", 8.2, C_MUTED, False)], align=PP_ALIGN.LEFT)

    add_arrow(s, d1x + 1.38, dy + 1.58, 0.22, 0.24, "down", C_PURPLE)
    add_db_cylinder(s, d1x + 0.22, dy + 1.86, 2.40, 1.36, "DBMS1 Primary :23301", "Beijing · sci 2× · Daily", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=10.4, sub_sz=8.4)
    add_db_cylinder(s, d1x + 2.82, dy + 1.86, 2.40, 1.36, "DBMS2 Standby :23304", "Cross-Host GTID · Lag 0s", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=10.2, sub_sz=8.2)

    add_round_rect(s, d1x + 0.22, dy + 3.40, 5.00, 0.84, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.4, radius=0.14)
    add_hdfs_blocks_icon(s, d1x + 0.40, dy + 3.58, cols=4, rows=2, bw=0.22, bh=0.18, gap=0.05)
    add_rich_lines(s, d1x + 1.54, dy + 3.46, 3.55, 0.72, [("Hadoop HDFS — NN (:29870) + DN1", 10.6, C_TEAL, True), ("host net direct · 3,376 blocks · Copy 1", 8.5, C_MUTED, False)])

    d2x = 7.33
    add_round_rect(s, d2x, dy, dw, dh, fill=C_WHITE, border=C_PURPLE, border_pt=1.8, radius=0.04, shadow=True, dashed=True)
    add_pill(s, d2x + 0.22, dy + 0.14, 3.45, 0.34, "DC2 · qjh002 (172.31.35.36)", fill=C_PURPLE, border=None, text_color=C_WHITE, size=10.6)

    add_db_cylinder(s, d2x + 0.22, dy + 0.62, 2.40, 1.36, "DBMS2 Primary :23302", "HK · All Art · Wk/Mo", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=10.4, sub_sz=8.4)
    add_db_cylinder(s, d2x + 2.82, dy + 0.62, 2.40, 1.36, "DBMS1 Standby :23303", "Cross-Host GTID · Lag 0s", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=10.2, sub_sz=8.2)
    add_db_cylinder(s, d2x + 0.85, dy + 2.14, 3.74, 1.08, "DBMS3 Elastic Node :23305", "+Scale 683 ms  ·  -Drain 742 ms", C_ROSE_BG, C_ROSE, C_ROSE, title_sz=10.6, sub_sz=8.5, dashed=True)

    add_round_rect(s, d2x + 0.22, dy + 3.40, 5.00, 0.84, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.4, radius=0.14)
    add_hdfs_blocks_icon(s, d2x + 0.40, dy + 3.58, cols=4, rows=2, bw=0.22, bh=0.18, gap=0.05)
    add_rich_lines(s, d2x + 1.54, dy + 3.46, 3.55, 0.72, [("Hadoop HDFS — DataNode 2 (:29865)", 10.6, C_TEAL, True), ("Cross-host Copy 2 (RF=2) · 307 Direct", 8.5, C_MUTED, False)])

    cx, cw = d1x + dw + 0.12, d2x - (d1x + dw) - 0.24
    add_arrow(s, cx, dy + 0.96, cw, 0.28, "lr", C_BLUE)
    add_pill(s, cx - 0.06, dy + 1.26, cw + 0.12, 0.26, "SQL Route", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=8.4)
    add_arrow(s, cx, dy + 1.88, cw, 0.28, "lr", C_AMBER)
    add_pill(s, cx - 0.06, dy + 2.18, cw + 0.12, 0.26, "GTID 0s", fill=C_AMBER_BG, border=C_AMBER, text_color=C_AMBER, size=8.4)
    add_arrow(s, cx, dy + 2.66, cw, 0.26, "lr", C_ROSE)
    add_pill(s, cx - 0.08, dy + 2.94, cw + 0.16, 0.26, "Cross-DC", fill=C_ROSE_BG, border=C_ROSE, text_color=C_ROSE, size=8.4)
    add_arrow(s, cx, dy + 3.60, cw, 0.28, "lr", C_TEAL)
    add_pill(s, cx - 0.06, dy + 3.90, cw + 0.12, 0.26, "HDFS 2×", fill=C_TEAL_BG, border=C_TEAL, text_color=C_TEAL, size=8.4)

    for idx, (txt, col) in enumerate([("Docker Compose · 2 Physical Hosts", C_BLUE), ("5× MySQL 8.0 · Mutual Standby + Elastic", C_AMBER), ("host-net WebHDFS Datapath Separation", C_TEAL)]):
        add_pill(s, 0.55 + idx * 4.18, 6.82, 3.88, 0.34, txt, fill=C_WHITE, border=col, text_color=col, size=9.4)


# ---------------------------------------------------------------------------
# SLIDES 4–10: PURPOSEFUL SYSTEMS ENGINEERING ARC
# ---------------------------------------------------------------------------

def slide_04_placement_indirection(prs: Presentation):
    """Slide 4: Co-located Placement & 2-Level Dynamic Catalog."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "Design Foundation · Placement", "Co-Located Sharding & 2-Level Catalog", 4, tag_w=2.75, title_sz=20.0, title_w=6.9)

    add_pill(s, 7.62, 0.62, 1.55, 0.36, "■ DBMS1", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=9.8)
    add_pill(s, 9.29, 0.62, 1.55, 0.36, "■ DBMS2", fill=C_PURPLE_BG, border=C_PURPLE, text_color=C_PURPLE, size=9.8)
    add_pill(s, 10.96, 0.62, 1.84, 0.36, "■ 2× Replica", fill=C_AMBER_BG, border=C_AMBER, text_color=C_AMBER, size=9.8)

    add_round_rect(s, 0.55, 1.26, 12.23, 4.46, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.1, radius=0.04, shadow=True)

    rows = [
        ("User", "10K", "region",
         [(0.596, "Beijing 5,957 (60%) · DBMS1", C_BLUE_BG, C_BLUE, C_BLUE_DARK),
          (0.404, "Hong Kong 4,043 (40%) · DBMS2", C_PURPLE_BG, C_PURPLE, C_PURPLE)]),
        ("↳ Read", "1M", "Invariant ①",
         [(0.566, "565,705 · DBMS1", C_BLUE_BG, C_BLUE, C_BLUE_DARK),
          (0.434, "434,295 · DBMS2", C_PURPLE_BG, C_PURPLE, C_PURPLE)]),
        ("Article", "10K", "category",
         [(0.450, "science 4,500 · 2× Replica", C_AMBER_BG, C_AMBER, C_AMBER),
          (0.550, "tech 5,500 · DBMS2 (10K total)", C_PURPLE_BG, C_PURPLE, C_PURPLE)]),
        ("↳ Be-Read", "10K", "Invariant ②",
         [(0.450, "science 4,500 · 2× Replica", C_AMBER_BG, C_AMBER, C_AMBER),
          (0.550, "tech 5,500 · DBMS2 (10K total)", C_PURPLE_BG, C_PURPLE, C_PURPLE)]),
        ("Popular", "139", "Granularity",
         [(0.620, "daily 117 buckets · DBMS1", C_BLUE_BG, C_BLUE, C_BLUE_DARK),
          (0.380, "wk 17 + mo 5 · DBMS2", C_PURPLE_BG, C_PURPLE, C_PURPLE)]),
    ]
    bar_x, bar_w = 4.35, 8.18
    for idx, (tname, tvol, rule, segs) in enumerate(rows):
        ry = 1.44 + idx * 0.84
        if idx > 0:
            add_rect(s, 0.78, ry - 0.08, 11.78, 0.01, fill=C_BORDER_SOFT)
        is_inv = "Invariant" in rule
        add_textbox(s, 0.78, ry + 0.06, 1.48, 0.38, tname, size=13.5, color=C_PURPLE if is_inv else C_INK, bold=True, valign=MSO_ANCHOR.MIDDLE)
        add_pill(s, 2.28, ry + 0.11, 0.62, 0.28, tvol, fill=C_GRAY_BG, border=C_BORDER, text_color=C_BLUE_DARK, size=8.8)
        add_pill(s, 2.98, ry + 0.11, 1.24, 0.28, rule, fill=C_EMERALD_BG if is_inv else C_WHITE, border=C_EMERALD_BD if is_inv else C_BORDER_SOFT, text_color=C_EMERALD if is_inv else C_MUTED, size=8.4)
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
            set_font(r, 9.8, fg, True)
            cur_x += bar_w * frac

    by = 5.90
    add_accent_card(s, 0.55, by, 12.23, 1.12, accent=C_PURPLE, bar_side="left", radius=0.08)
    add_textbox(s, 0.76, by + 0.12, 2.40, 0.88, "2-Level Dynamic Routing\n(Zero Hardcoded IPs)", size=11.0, color=C_PURPLE, bold=True, valign=MSO_ANCHOR.MIDDLE)

    add_node_box(s, 3.24, by + 0.18, 2.15, 0.76, "11 Logical Frags", "e.g. article_tech", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=10.2, sub_sz=8.4)
    add_arrow(s, 5.48, by + 0.44, 0.78, 0.24, "right", C_PURPLE)
    add_textbox(s, 5.36, by + 0.16, 1.02, 0.24, "Scaling Flips", size=8.0, color=C_PURPLE, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)

    add_node_box(s, 6.34, by + 0.18, 2.15, 0.76, "Logical Shard ID", "dbms2 ➔ dbms3", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=10.2, sub_sz=8.4)
    add_arrow(s, 8.58, by + 0.44, 0.78, 0.24, "right", C_ROSE)
    add_textbox(s, 8.46, by + 0.16, 1.02, 0.24, "Failover Flips", size=8.0, color=C_ROSE, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)

    add_node_box(s, 9.44, by + 0.18, 3.12, 0.76, "Active Endpoint (IP:Port)", "Primary ⇄ Cross-Host Standby", C_EMERALD_BG, C_EMERALD, C_EMERALD, title_sz=10.2, sub_sz=8.2)


def slide_05_ingestion_bottleneck(prs: Presentation):
    """Slide 5: F1 Streaming Bulk Load + Amdahl & NameNode Contention Insights."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "F1 Parallel Load · Profiling", "Streaming Bulk Load & HDFS Sweet Spot", 5, tag_w=2.55, title_sz=19.5, title_w=6.1)

    add_kpi_badge(s, 6.72, 0.26, 1.84, 0.82, "18.22 s", "1.02M rows (-20.8%)", C_BLUE, val_sz=18.5)
    add_kpi_badge(s, 8.68, 0.26, 1.92, 0.82, "-34.5%", "Pure DB Write Gain", C_PURPLE, val_sz=18.5)
    add_kpi_badge(s, 10.72, 0.26, 2.06, 0.82, "255.7 MB/s", "8-Worker Sweet Spot", C_TEAL, val_sz=17.5)

    fy = 1.24
    add_round_rect(s, 0.55, fy, 7.65, 1.12, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.0, radius=0.10, shadow=True)
    add_node_box(s, 0.70, fy + 0.18, 1.72, 0.76, "JSON ➔ TSV", "0 OOM · 6.0 s Bound", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=9.8, sub_sz=8.0)
    add_arrow(s, 2.50, fy + 0.44, 0.26, 0.24, "right", C_BLUE)
    add_db_cylinder(s, 2.84, fy + 0.14, 1.46, 0.84, "DBMS1", "11.5 s INFILE", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.4, sub_sz=7.8)
    add_db_cylinder(s, 4.44, fy + 0.14, 1.46, 0.84, "DBMS2", "8.2 s INFILE", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.4, sub_sz=7.8)
    add_pill(s, 6.06, fy + 0.20, 1.98, 0.32, "4 Indexes + GTID", fill=C_GRAY_BG, border=C_BORDER, text_color=C_MUTED, size=8.2)
    add_pill(s, 6.06, fy + 0.60, 1.98, 0.32, "Amdahl Cap: 20.8%", fill=C_AMBER_BG, border=C_AMBER, text_color=C_AMBER, size=8.2)

    add_round_rect(s, 8.40, fy, 4.38, 1.12, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.0, radius=0.10, shadow=True)
    add_node_box(s, 8.54, fy + 0.18, 1.12, 0.76, "16 GB", "Avg File\n608 KB", C_TEAL_BG, C_TEAL_BD, C_TEAL, title_sz=10.0, sub_sz=7.8)
    add_arrow(s, 9.74, fy + 0.44, 0.54, 0.24, "right", C_TEAL)
    add_textbox(s, 9.66, fy + 0.16, 0.70, 0.24, "8w Peak", size=8.0, color=C_TEAL, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)
    add_round_rect(s, 10.36, fy + 0.16, 2.26, 0.80, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.3, radius=0.14)
    add_hdfs_blocks_icon(s, 10.48, fy + 0.34, cols=2, rows=2, bw=0.18, bh=0.16, gap=0.04)
    add_rich_lines(s, 10.96, fy + 0.18, 1.58, 0.74, [("HDFS RF=2", 9.8, C_TEAL, True), ("16w Hits NameNode\nWrite-Lock Drop", 7.6, C_MUTED, False)], align=PP_ALIGN.CENTER, space_after_pt=1.5)

    add_round_rect(s, 0.55, 2.52, 12.23, 4.52, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.1, radius=0.04, shadow=True)
    add_fitted_picture(s, FIG_BULK, 0.72, 2.60, 11.89, 4.36)


def slide_06_optimizer_core(prs: Presentation):
    """Slide 6: Killer DDBS Correctness & Optimization Graphics."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "F2 Correctness & Optimizer · sqlglot", "Zero-Double-Count Set-Cover, 0-Shuffle JOIN & Exact AVG", 6, tag_w=3.15, title_sz=20.8, title_w=11.5)

    sy, th = 1.28, 3.06

    # Panel 1: Greedy Minimum Set-Cover
    p1w = 5.96
    add_accent_card(s, 0.55, sy, p1w, th, accent=C_BLUE, bar_side="top", radius=0.05)
    add_pill(s, 0.74, sy + 0.16, 2.95, 0.30, "① Min Set-Cover · Zero Double-Count", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=9.4)
    add_pill(s, 0.55 + p1w - 1.54, sy + 0.16, 1.36, 0.30, "Exact 10,000 ✓", fill=C_EMERALD_BG, border=C_EMERALD_BD, text_color=C_EMERALD, size=9.2)

    add_pill(s, 0.74, sy + 0.72, 0.96, 0.32, "2-Node", fill=C_GRAY_BG, border=C_BORDER, text_color=C_INK, size=9.0)
    add_db_cylinder(s, 1.86, sy + 0.54, 1.24, 0.84, "DBMS1", "sci", C_GRAY_BG, C_BORDER, C_MUTED, title_sz=9.2, sub_sz=8.0, dashed=True)
    add_cross_badge(s, 3.02, sy + 0.62, d=0.30)
    add_db_cylinder(s, 3.30, sy + 0.54, 1.38, 0.84, "DBMS2", "sci + tech", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.2, sub_sz=8.0)
    add_check_badge(s, 4.60, sy + 0.62, d=0.30)
    add_pill(s, 4.86, sy + 0.72, 1.46, 0.36, "Query D2 = 10K", fill=C_BLUE_BG, border=C_BLUE_BD, text_color=C_BLUE_DARK, size=8.6)

    add_rect(s, 0.78, sy + 1.52, p1w - 0.46, 0.012, fill=C_BORDER_SOFT)

    add_pill(s, 0.74, sy + 1.88, 0.96, 0.32, "3-Node", fill=C_ROSE_BG, border=C_ROSE_BD, text_color=C_ROSE, size=9.0)
    add_db_cylinder(s, 1.86, sy + 1.66, 1.12, 0.86, "DBMS1", "4.5K sci", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.0, sub_sz=7.8)
    add_check_badge(s, 2.90, sy + 1.74, d=0.28)
    add_db_cylinder(s, 3.14, sy + 1.66, 1.10, 0.86, "DBMS2", "4.5K Pruned", C_GRAY_BG, C_BORDER, C_MUTED, title_sz=9.0, sub_sz=7.4, dashed=True)
    add_cross_badge(s, 4.16, sy + 1.74, d=0.28)
    add_db_cylinder(s, 4.40, sy + 1.66, 1.12, 0.86, "DBMS3", "5.5K tech", C_ROSE_BG, C_ROSE, C_ROSE, title_sz=9.0, sub_sz=7.8)
    add_check_badge(s, 5.44, sy + 1.74, d=0.28)

    add_textbox(s, 0.74, sy + 2.64, p1w - 0.36, 0.32, "D1(4.5K) + D3(5.5K) Disjoint Cover = 10,000 (Prevents 14.5K Bug)", size=9.0, color=C_MUTED, bold=True, align=PP_ALIGN.CENTER)

    # Panel 2: Q4 Zero-Shuffle vs Q5 Hybrid Semi-Hash
    c2x = 0.55 + p1w + 0.31
    add_accent_card(s, c2x, sy, p1w, th, accent=C_TEAL, bar_side="top", radius=0.05)
    add_pill(s, c2x + 0.20, sy + 0.16, 2.95, 0.30, "② 3-Way JOIN: Co-Loc vs Semi-Join", fill=C_TEAL_BG, border=C_TEAL, text_color=C_TEAL, size=9.4)
    add_pill(s, c2x + p1w - 1.56, sy + 0.16, 1.38, 0.30, "3.38 ms / 85 ms", fill=C_EMERALD_BG, border=C_EMERALD_BD, text_color=C_EMERALD, size=9.0)

    add_pill(s, c2x + 0.20, sy + 0.72, 0.72, 0.32, "Q4", fill=C_BLUE, border=None, text_color=C_WHITE, size=9.4)
    add_round_rect(s, c2x + 1.04, sy + 0.58, 1.88, 0.78, fill=C_BLUE_BG, border=C_BLUE, border_pt=1.3, radius=0.14)
    add_rich_lines(s, c2x + 1.08, sy + 0.62, 1.80, 0.70, [("D1 Local 3-Way", 9.4, C_BLUE_DARK, True), ("U ⋈ R ⋈ A(sci)", 8.6, C_MUTED, False)], align=PP_ALIGN.CENTER)
    add_cross_badge(s, c2x + 3.24, sy + 0.88, d=0.34)
    add_textbox(s, c2x + 2.92, sy + 1.08, 0.64, 0.24, "0 Shuffle", size=7.4, color=C_ROSE, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)
    add_round_rect(s, c2x + 3.56, sy + 0.58, 1.88, 0.78, fill=C_PURPLE_BG, border=C_PURPLE, border_pt=1.3, radius=0.14)
    add_rich_lines(s, c2x + 3.60, sy + 0.62, 1.80, 0.70, [("D2 Local 3-Way", 9.4, C_PURPLE, True), ("U ⋈ R ⋈ A(sci)", 8.6, C_MUTED, False)], align=PP_ALIGN.CENTER)

    add_rect(s, c2x + 0.22, sy + 1.52, p1w - 0.44, 0.012, fill=C_BORDER_SOFT)

    # Exact Q5 flow matching query_engine.py:931-964
    add_pill(s, c2x + 0.20, sy + 1.88, 0.72, 0.32, "Q5", fill=C_PURPLE, border=None, text_color=C_WHITE, size=9.4)
    add_node_box(s, c2x + 1.04, sy + 1.68, 1.38, 0.78, "≤10K Art", "Set-Cover First", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE, title_sz=9.2, sub_sz=7.8)
    add_arrow(s, c2x + 2.48, sy + 1.98, 0.68, 0.20, "right", C_PURPLE)
    add_textbox(s, c2x + 2.38, sy + 1.72, 0.88, 0.24, "aid Semi-Join", size=7.6, color=C_PURPLE, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)
    add_node_box(s, c2x + 3.22, sy + 1.68, 1.46, 0.78, "Local U ⋈ R", "Filtered Push", C_BLUE_BG, C_BLUE_BD, C_BLUE_DARK, title_sz=9.2, sub_sz=7.8)
    add_arrow(s, c2x + 4.74, sy + 1.98, 0.24, 0.20, "right", C_TEAL)
    add_circle(s, c2x + 5.04, sy + 1.76, 0.68, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.3, text="Hash\n⋈", text_color=C_TEAL, size=9.2)

    add_textbox(s, c2x + 0.20, sy + 2.64, p1w - 0.40, 0.32, "Never Pulls 1M Read · science Co-Loc (3.38ms) · All-Cat Semi-Join (85ms)", size=8.8, color=C_MUTED, bold=True, align=PP_ALIGN.CENTER)

    # Bottom Wide Panel: Algebraic Two-Phase Aggregation
    by, bh = 4.54, 2.48
    add_accent_card(s, 0.55, by, 12.23, bh, accent=C_PURPLE, bar_side="top", radius=0.05)
    add_pill(s, 0.74, by + 0.16, 3.65, 0.30, "③ Algebraic 2-Phase Agg · Fixes 60/40 Skew", fill=C_PURPLE_BG, border=C_PURPLE, text_color=C_PURPLE, size=9.4)
    add_pill(s, 9.48, by + 0.16, 3.10, 0.30, "AST Rewrite: AVG ➔ (SUM, COUNT)", fill=C_GRAY_BG, border=C_BORDER, text_color=C_INK, size=9.0)

    add_node_box(s, 0.76, by + 0.78, 2.28, 1.06, "SELECT AVG(credits)", "60/40 Shard Skew\nAvg-of-Avgs is Wrong!", C_ROSE_BG, C_ROSE_BD, C_ROSE, title_sz=9.8, sub_sz=8.2)
    add_arrow(s, 3.16, by + 1.18, 0.42, 0.26, "right", C_PURPLE)

    add_db_cylinder(s, 3.70, by + 0.52, 2.36, 0.78, "DBMS1 (5,957 rows)", "SUM₁ + CNT₁", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.0, sub_sz=8.2)
    add_db_cylinder(s, 3.70, by + 1.46, 2.36, 0.78, "DBMS2 (4,043 rows)", "SUM₂ + CNT₂", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.0, sub_sz=8.2)

    add_arrow(s, 6.20, by + 1.18, 0.44, 0.26, "right", C_TEAL)

    add_round_rect(s, 6.76, by + 0.72, 2.84, 1.18, fill=C_TEAL_BG, border=C_TEAL, border_pt=1.5, radius=0.14)
    add_rich_lines(
        s, 6.84, by + 0.78, 2.68, 1.06,
        [("Exact Weighted Merge", 10.2, C_TEAL, True), ("(SUM₁ + SUM₂) / (CNT₁ + CNT₂)", 9.8, C_INK, True), ("Strips Shard LIMIT vs Truncation", 8.0, C_MUTED, False)],
        align=PP_ALIGN.CENTER, space_after_pt=3,
    )

    add_arrow(s, 9.72, by + 1.18, 0.36, 0.26, "right", C_EMERALD)
    add_node_box(s, 10.18, by + 0.78, 2.40, 1.06, "Exact Global Result ✓", "COUNT/SUM/MIN/MAX\nAll 2-Phase Pushdown", C_EMERALD_BG, C_EMERALD, C_EMERALD, title_sz=10.2, sub_sz=8.2)


def slide_07_consistency_ablation(prs: Presentation):
    """Slide 7: Dual-Replica ROWA + O(1) Cache + 25,000x Traffic Cut."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "F2 Consistency · Ablation", "ROWA Writes, O(1) Cache & 25K× Cut", 7, tag_w=2.55, title_sz=19.5, title_w=6.1)

    add_kpi_badge(s, 6.72, 0.26, 1.92, 0.82, "20,538×", "Q4 Opt (25K× Less Data)", C_BLUE, val_sz=18.0)
    add_kpi_badge(s, 8.76, 0.26, 1.92, 0.82, "90,707×", "Redis O(1) Hit", C_EMERALD, val_sz=18.0)
    add_kpi_badge(s, 10.80, 0.26, 1.98, 0.82, "721.9 QPS", "32t · 4.2× Lower P95", C_AMBER, val_sz=17.5)

    fy = 1.24
    add_round_rect(s, 0.55, fy, 7.20, 1.14, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.0, radius=0.10, shadow=True)
    add_node_box(s, 0.70, fy + 0.18, 1.26, 0.78, "sci Write", "2.4 ms", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=10.0, sub_sz=8.4)
    add_arrow(s, 2.04, fy + 0.45, 0.24, 0.22, "right", C_AMBER)
    add_db_cylinder(s, 2.34, fy + 0.14, 1.04, 0.86, "D1", "Parallel", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.2, sub_sz=7.6)
    add_db_cylinder(s, 3.46, fy + 0.14, 1.04, 0.86, "D2", "Parallel", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.2, sub_sz=7.6)
    add_arrow(s, 4.58, fy + 0.45, 0.24, 0.22, "right", C_EMERALD)
    add_round_rect(s, 4.88, fy + 0.16, 2.72, 0.82, fill=C_EMERALD_BG, border=C_EMERALD, border_pt=1.3, radius=0.14)
    add_lightning(s, 5.00, fy + 0.24, 0.22, 0.30, C_EMERALD)
    add_textbox(s, 5.24, fy + 0.22, 2.30, 0.28, "INCR ver:T · O(1) Bust", size=9.2, color=C_EMERALD, bold=True)
    add_pill(s, 5.02, fy + 0.56, 0.78, 0.30, "v4 ✕", fill=C_WHITE, border=C_BORDER, text_color=C_MUTED, size=8.6)
    add_arrow(s, 5.86, fy + 0.62, 0.24, 0.18, "right", C_EMERALD)
    add_pill(s, 6.16, fy + 0.56, 1.32, 0.30, "v5 ✓ No KEYS*", fill=C_EMERALD, border=None, text_color=C_WHITE, size=8.2)

    add_round_rect(s, 7.95, fy, 4.83, 1.14, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.0, radius=0.10, shadow=True)
    add_textbox(s, 8.10, fy + 0.08, 4.52, 0.26, "Why 20,538×? Cross-Host Rows Cut 25,000×", size=9.4, color=C_BLUE_DARK, bold=True, align=PP_ALIGN.CENTER)
    add_pill(s, 8.12, fy + 0.44, 1.88, 0.52, "Baseline: 1.02M", fill=C_ROSE_BG, border=C_ROSE, text_color=C_ROSE, size=9.6)
    add_arrow(s, 10.08, fy + 0.58, 0.44, 0.24, "right", C_BLUE)
    add_pill(s, 10.60, fy + 0.44, 2.02, 0.52, "Pushdown: ≤40 ✓", fill=C_EMERALD_BG, border=C_EMERALD, text_color=C_EMERALD, size=9.6)

    add_round_rect(s, 0.55, 2.54, 12.23, 4.50, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.1, radius=0.04, shadow=True)
    add_fitted_picture(s, FIG_ABLATION, 0.70, 2.62, 11.93, 4.34)


def slide_08_analytics_media(prs: Presentation):
    """Slide 8: F3 99%-Cut Aggregation & F4 Zero-Transcode HDFS Video Proxy."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "F3 Agg · F4 Zero-Transcode Media", "99% Traffic-Cut Aggregation & Lossless HDFS Video", 8, tag_w=3.05)

    lx, lw = 0.55, 4.52

    add_accent_card(s, lx, 1.30, lw, 2.52, accent=C_BLUE, bar_side="top", radius=0.05)
    add_textbox(s, lx + 0.16, 1.42, 3.00, 0.30, "F3 2-Phase Agg (99% Cut)", size=11.2, color=C_BLUE_DARK, bold=True)
    add_pill(s, lx + 3.22, 1.42, 1.12, 0.28, "1.66 s", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=9.8)

    add_db_cylinder(s, lx + 0.22, 1.82, 1.38, 0.90, "DBMS1", "566K Local", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.2, sub_sz=7.6)
    add_db_cylinder(s, lx + 2.92, 1.82, 1.38, 0.90, "DBMS2", "434K Local", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.2, sub_sz=7.6)
    add_arrow(s, lx + 1.66, 2.16, 0.30, 0.22, "right", C_BLUE)
    add_arrow(s, lx + 2.56, 2.16, 0.30, 0.22, "left", C_PURPLE)
    add_circle(s, lx + 1.98, 1.98, 0.56, fill=C_EMERALD, text="Σ", text_color=C_WHITE, size=16)

    add_arrow(s, lx + 2.16, 2.58, 0.20, 0.22, "down", C_EMERALD)
    add_pill(s, lx + 0.22, 2.86, 4.08, 0.40, "10K Partials · GROUP_CONCAT=1MB Safe", fill=C_EMERALD_BG, border=C_EMERALD, text_color=C_EMERALD, size=8.6)
    add_textbox(s, lx + 0.16, 3.34, 4.20, 0.34, "Merge 35 ms + 2× INFILE 0.40 s = 1.66 s total", size=8.6, color=C_MUTED, bold=True, align=PP_ALIGN.CENTER)

    add_accent_card(s, lx, 3.98, lw, 1.80, accent=C_TEAL, bar_side="top", radius=0.05)
    add_textbox(s, lx + 0.16, 4.10, 4.2, 0.30, "F4 Datapath Split + Lossless Proxy", size=11.2, color=C_TEAL, bold=True)

    add_pill(s, lx + 0.18, 4.50, 1.56, 0.38, "Day→D1 · Wk/Mo→D2", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=8.0)
    add_arrow(s, lx + 1.80, 4.59, 0.24, 0.20, "right", C_BLUE)
    add_pill(s, lx + 2.10, 4.50, 2.24, 0.38, "3-Way JOIN: 2.4 ms", fill=C_WHITE, border=C_BLUE_BD, text_color=C_BLUE_DARK, size=8.6)

    add_pill(s, lx + 0.18, 5.08, 1.56, 0.44, "WebHDFS 307", fill=C_TEAL_BG, border=C_TEAL, text_color=C_TEAL, size=8.6)
    add_arrow(s, lx + 1.80, 5.20, 0.24, 0.20, "right", C_TEAL)
    add_pill(s, lx + 2.10, 5.08, 2.24, 0.44, "-c copy +faststart (206)", fill=C_AMBER_BG, border=C_AMBER, text_color=C_AMBER, size=8.4)

    add_kpi_badge(s, lx, 5.94, 2.18, 1.10, "~20 ms", "DB 2.4 + HDFS 18 ms", C_BLUE, val_sz=18.0)
    add_kpi_badge(s, lx + 2.34, 5.94, 2.18, 1.10, "0.19 ms", "Redis Hit (>100×)", C_EMERALD, val_sz=18.0)

    rx, ry, rw, rh = 5.30, 1.30, 7.48, 5.74
    add_round_rect(s, rx, ry, rw, rh, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.1, radius=0.04, shadow=True)
    add_round_rect(s, rx + 0.14, ry + 0.14, rw - 0.28, rh - 0.56, fill=C_DARK_FRAME, border=None, radius=0.03)
    add_fitted_picture(s, CROP_UI_TOP5, rx + 0.20, ry + 0.20, rw - 0.40, rh - 0.68)
    add_textbox(s, rx + 0.18, ry + rh - 0.38, rw - 0.36, 0.30, "Live Console: Lossless .flv ➔ MP4 Remux · Native Browser HTTP 206 Seeking", size=9.6, color=C_MUTED, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)


def slide_09_ha_failover(prs: Presentation):
    """Slide 9: A1 Cross-Host GTID Failover & Reverse-GTID Catch-Up (RPO = 0)."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "A1 Zero-Loss HA · F5 Monitor", "Cross-Host Failover & Reverse GTID", 9, tag_w=2.85, tag_fill=C_ROSE_BG, tag_bd=C_ROSE_BD, tag_col=C_ROSE, title_sz=19.5, title_w=6.6)

    add_kpi_badge(s, 7.25, 0.26, 1.76, 0.82, "20.4 ms", "Standby Promote", C_ROSE, val_sz=18.5)
    add_kpi_badge(s, 9.13, 0.26, 1.76, 0.82, "0 s", "Steady GTID Lag", C_TEAL, val_sz=18.5)
    add_kpi_badge(s, 11.01, 0.26, 1.77, 0.82, "RPO = 0", "Reverse Catch-Up", C_EMERALD, val_sz=18.5)

    sy, sh = 1.24, 1.54
    cw, gap = 3.84, 0.355

    # Scene 1
    x1 = 0.55
    add_accent_card(s, x1, sy, cw, sh, accent=C_BLUE, bar_side="top", radius=0.06)
    add_textbox(s, x1 + 0.12, sy + 0.10, cw - 0.24, 0.26, "① Steady Mutual ROW-GTID (Lag 0s)", size=9.6, color=C_BLUE_DARK, bold=True, align=PP_ALIGN.CENTER)
    add_db_cylinder(s, x1 + 0.26, sy + 0.44, 1.18, 0.94, "DBMS1", "qjh000", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.4, sub_sz=8.0)
    add_arrow(s, x1 + 1.52, sy + 0.80, 0.80, 0.22, "right", C_AMBER)
    add_textbox(s, x1 + 1.50, sy + 0.54, 0.84, 0.24, "GTID", size=8.4, color=C_AMBER, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)
    add_db_cylinder(s, x1 + 2.40, sy + 0.44, 1.18, 0.94, "Standby", "qjh002", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=9.4, sub_sz=8.0)

    add_arrow(s, x1 + cw + 0.05, sy + 0.64, 0.26, 0.24, "right", C_MUTED)

    # Scene 2
    x2 = x1 + cw + gap
    add_accent_card(s, x2, sy, cw, sh, accent=C_ROSE, bar_side="top", radius=0.06)
    add_textbox(s, x2 + 0.12, sy + 0.10, cw - 0.24, 0.26, "② Outage ➔ 20.4 ms Writable Promote", size=9.6, color=C_ROSE, bold=True, align=PP_ALIGN.CENTER)
    add_db_cylinder(s, x2 + 0.26, sy + 0.44, 1.18, 0.94, "DBMS1", "down", C_GRAY_BG, C_ROSE, C_ROSE, title_sz=9.4, sub_sz=8.0, dashed=True)
    add_cross_badge(s, x2 + 1.36, sy + 0.54, d=0.30)
    add_arrow(s, x2 + 1.52, sy + 0.80, 0.80, 0.22, "right", C_ROSE)
    add_textbox(s, x2 + 1.44, sy + 0.54, 0.96, 0.24, "Delta Writes", size=7.8, color=C_ROSE, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)
    add_db_cylinder(s, x2 + 2.40, sy + 0.44, 1.18, 0.94, "Standby", "promoted", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.2, sub_sz=7.8)

    add_arrow(s, x2 + cw + 0.05, sy + 0.64, 0.26, 0.24, "right", C_MUTED)

    # Scene 3
    x3 = x2 + cw + gap
    add_accent_card(s, x3, sy, cw, sh, accent=C_EMERALD, bar_side="top", radius=0.06)
    add_textbox(s, x3 + 0.12, sy + 0.10, cw - 0.24, 0.26, "③ Reverse GTID ➔ Verify RPO = 0", size=9.6, color=C_EMERALD, bold=True, align=PP_ALIGN.CENTER)
    add_db_cylinder(s, x3 + 0.26, sy + 0.44, 1.18, 0.94, "DBMS1", "Synced ✓", C_EMERALD_BG, C_EMERALD, C_EMERALD, title_sz=9.2, sub_sz=7.8)
    add_check_badge(s, x3 + 1.36, sy + 0.54, d=0.30)
    add_arrow(s, x3 + 1.52, sy + 0.80, 0.80, 0.22, "left", C_EMERALD)
    add_textbox(s, x3 + 1.40, sy + 0.52, 1.04, 0.24, "WAIT_GTID", size=7.6, color=C_EMERALD, bold=True, align=PP_ALIGN.CENTER, margin_lr=0)
    add_db_cylinder(s, x3 + 2.40, sy + 0.44, 1.18, 0.94, "Standby", "Re-Armed", C_AMBER_BG, C_AMBER, C_AMBER, title_sz=9.2, sub_sz=7.8)

    mx, my, mw, mh = 0.55, 2.92, 12.23, 3.66
    add_round_rect(s, mx, my, mw, mh, fill=C_DARK_FRAME, border=C_BORDER, border_pt=1.2, radius=0.03, shadow=True)
    add_fitted_picture(s, CROP_UI_HA, mx + 0.14, my + 0.10, mw - 0.28, mh - 0.20)

    by = 6.68
    add_textbox(s, 0.55, by + 0.04, 1.85, 0.34, "F5 Live Monitor:", size=10.4, color=C_BLUE_DARK, bold=True, valign=MSO_ANCHOR.MIDDLE)
    for idx, (ptxt, bg, bd, fg) in enumerate([
        ("5-Node Health", C_BLUE_BG, C_BLUE_BD, C_BLUE_DARK),
        ("Exact 5-Table Rows", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
        ("GTID Lag 0s", C_AMBER_BG, C_AMBER_BD, C_AMBER),
        ("11-Frag Catalog", C_TEAL_BG, C_TEAL_BD, C_TEAL),
        ("HDFS 2 Live DNs", C_EMERALD_BG, C_EMERALD_BD, C_EMERALD),
    ]):
        add_pill(s, 2.38 + idx * 2.10, by + 0.03, 1.96, 0.36, ptxt, fill=bg, border=bd, text_color=fg, size=9.2)


def slide_10_scaling_migration(prs: Presentation):
    """Slide 10: A2–A4 Dependency-Ordered Migration & Co-Migrated User+Read."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "A2–A4 Elastic Topology · Migration", "Dependency-Ordered Scaling & Co-Migrated Cross-DC", 10, tag_w=3.20, tag_fill=C_AMBER_BG, tag_bd=C_AMBER_BD, tag_col=C_AMBER)

    ty, th = 1.24, 1.92

    add_accent_card(s, 0.55, ty, 7.12, th, accent=C_BLUE, bar_side="top", radius=0.05)
    add_textbox(s, 0.72, ty + 0.12, 3.85, 0.28, "A2/A3 Ordered Scaling (Subquery Safe)", size=10.8, color=C_BLUE_DARK, bold=True)
    add_pill(s, 4.72, ty + 0.12, 2.78, 0.28, "Verify ➔ Atomic Flip ➔ Cleanup", fill=C_EMERALD_BG, border=C_EMERALD_BD, text_color=C_EMERALD, size=8.2)

    add_db_cylinder(s, 0.76, ty + 0.54, 1.44, 1.18, "DBMS2", "Source", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=10.2, sub_sz=8.2)
    add_arrow(s, 2.32, ty + 0.80, 1.46, 0.24, "right", C_BLUE)
    add_pill(s, 2.36, ty + 0.50, 1.38, 0.26, "+Scale 683 ms", fill=C_BLUE_BG, border=C_BLUE, text_color=C_BLUE_DARK, size=8.4)
    add_arrow(s, 2.32, ty + 1.30, 1.46, 0.24, "left", C_TEAL)
    add_pill(s, 2.36, ty + 1.56, 1.38, 0.24, "-Drain 742 ms", fill=C_TEAL_BG, border=C_TEAL, text_color=C_TEAL, size=8.4)

    add_db_cylinder(s, 3.90, ty + 0.54, 1.54, 1.18, "DBMS3", "4 Frags · 11,022", C_ROSE_BG, C_ROSE, C_ROSE, title_sz=10.0, sub_sz=7.8)

    order_chips = [
        ("① Move beread_tech 1st", C_ROSE_BG, C_ROSE),
        ("② Move article_tech 2nd", C_BLUE_BG, C_BLUE_DARK),
        ("③ Move weekly / monthly", C_AMBER_BG, C_AMBER),
        ("④ 3-Node 10K Exact ✓", C_EMERALD_BG, C_EMERALD),
    ]
    for idx, (ct, cbg, cfg) in enumerate(order_chips):
        add_pill(s, 5.58, ty + 0.50 + idx * 0.32, 1.92, 0.26, ct, fill=cbg, border=None, text_color=cfg, size=8.0)

    rx, rw = 7.88, 4.90
    add_accent_card(s, rx, ty, rw, th, accent=C_AMBER, bar_side="top", radius=0.05)
    add_textbox(s, rx + 0.16, ty + 0.12, rw - 0.32, 0.28, "A4 Cross-DC Co-Migration (Keeps JOIN)", size=10.8, color=C_AMBER, bold=True)

    add_db_cylinder(s, rx + 0.20, ty + 0.52, 1.52, 1.18, "DC1 · D1", "User(BJ)+Read", C_BLUE_BG, C_BLUE, C_BLUE_DARK, title_sz=9.8, sub_sz=7.8)
    add_arrow(s, rx + 1.84, ty + 0.98, 1.22, 0.28, "right", C_AMBER)
    add_pill(s, rx + 1.74, ty + 0.62, 1.42, 0.28, "region➔HK 6.8ms", fill=C_AMBER_BG, border=C_AMBER, text_color=C_AMBER, size=8.0)
    add_db_cylinder(s, rx + 3.18, ty + 0.52, 1.52, 1.18, "DC2 · D2", "User(HK)+Read", C_PURPLE_BG, C_PURPLE, C_PURPLE, title_sz=9.8, sub_sz=7.8)
    add_textbox(s, rx + 0.14, ty + 1.66, rw - 0.28, 0.22, "Moving User alone breaks local JOIN ➔ Co-migrate Read", size=8.0, color=C_MUTED, bold=True, align=PP_ALIGN.CENTER, margin_tb=0)

    add_round_rect(s, 0.55, 3.30, 12.23, 3.76, fill=C_WHITE, border=C_BORDER_SOFT, border_pt=1.1, radius=0.04, shadow=True)
    add_fitted_picture(s, FIG_HA_SCALE, 0.70, 3.38, 11.93, 3.60)


def slide_11_scorecard_tradeoffs(prs: Presentation):
    """Slide 11: 9/9 Verified Scorecard + 4 Honest Empirical Tradeoffs -> Production Upgrades (NO team split!)."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "9/9 Verified · Tradeoffs & Roadmap", "Full Verification Scorecard & Production Upgrades", 11, tag_w=3.15, tag_fill=C_EMERALD_BG, tag_bd=C_EMERALD_BD, tag_col=C_EMERALD)

    lx, lw = 0.55, 6.46
    add_accent_card(s, lx, 1.28, lw, 4.74, accent=C_EMERALD, bar_side="top", radius=0.05)
    add_textbox(s, lx + 0.18, 1.40, 4.2, 0.30, "9 / 9 Verified on Two Physical Hosts", size=12.0, color=C_EMERALD, bold=True)
    add_pill(s, lx + lw - 1.98, 1.40, 1.80, 0.28, "F1–F5 + A1–A4 ✓", fill=C_EMERALD_BG, border=C_EMERALD_BD, text_color=C_EMERALD, size=9.0)

    items = [
        ("F1", "Bulk Load", "18.2s · 256MB/s", C_BLUE, C_BLUE_BG),
        ("F2", "SQL Optim", "20,538× · 722 QPS", C_BLUE, C_BLUE_BG),
        ("F3", "Be-Read", "1.66 s · 99% Cut", C_BLUE, C_BLUE_BG),
        ("F4", "Top-5 Video", "20 ms / 0.19 ms", C_TEAL, C_TEAL_BG),
        ("F5", "Monitor", "5 Nodes · GTID 0s", C_TEAL, C_TEAL_BG),
        ("A1", "Failover", "20.4 ms · RPO=0", C_ROSE, C_ROSE_BG),
        ("A2", "Scale-Out", "683 ms · +DBMS3", C_AMBER, C_AMBER_BG),
        ("A3", "Node Drop", "742 ms · 0 Loss", C_PURPLE, C_PURPLE_BG),
        ("A4", "Cross-DC", "6.8 ms Co-Loc", C_PURPLE, C_PURPLE_BG),
    ]
    cw, ch, gx, gy = 1.96, 1.24, 0.12, 0.14
    for idx, (code, name, val, col, bg) in enumerate(items):
        r, c = divmod(idx, 3)
        cx = lx + 0.18 + c * (cw + gx)
        cy = 1.84 + r * (ch + gy)
        add_round_rect(s, cx, cy, cw, ch, fill=C_BG, border=C_BORDER_SOFT, border_pt=0.95, radius=0.10)
        add_pill(s, cx + 0.10, cy + 0.10, 0.46, 0.24, code, fill=bg, border=col, text_color=col, size=8.4)
        add_check_badge(s, cx + cw - 0.22, cy + 0.22, d=0.26)
        add_rich_lines(s, cx + 0.08, cy + 0.42, cw - 0.16, 0.74, [(name, 10.8, C_INK, True), (val, 9.4, col, True)], align=PP_ALIGN.CENTER, space_after_pt=3)

    rx, rw = 7.22, 5.56
    add_accent_card(s, rx, 1.28, rw, 4.74, accent=C_BLUE_DARK, bar_side="top", radius=0.05)
    add_textbox(s, rx + 0.18, 1.40, 5.1, 0.30, "Empirical Bottlenecks ➔ Production Path", size=12.0, color=C_BLUE_DARK, bold=True)

    upgrades = [
        ("32t QPS Ceiling", "1-Worker GIL · Pre-AST", "AST LRU + etcd + Multi-Worker", "Linear Multi-Core QPS", C_BLUE, C_BLUE_BG),
        ("Write Atomicity", "Async GTID · No XA 2PC", "Semi-Sync + XA 2PC", "Zero Async/Split Window", C_ROSE, C_ROSE_BG),
        ("Agg & Cold Read", "6 Scans 12s · Serial HDFS", "Day→Wk/Mo Roll-up + 5w HDFS", "12s→3s · 3× Faster Cold", C_TEAL, C_TEAL_BG),
        ("100M+ Scale", "In-Mem Map · Small Files", "Shard-Prefix ID + HAR / S3", "Stateless Route · Low NN", C_AMBER, C_AMBER_BG),
    ]
    for idx, (tag, btl, upg, payoff, col, bg) in enumerate(upgrades):
        uy = 1.84 + idx * 1.02
        add_round_rect(s, rx + 0.18, uy, rw - 0.36, 0.88, fill=C_BG, border=C_BORDER_SOFT, border_pt=0.95, radius=0.12)
        add_node_box(s, rx + 0.26, uy + 0.10, 2.18, 0.68, tag, btl, C_WHITE, col, col, title_sz=9.4, sub_sz=7.8, radius=0.14)
        add_arrow(s, rx + 2.52, uy + 0.34, 0.28, 0.20, "right", col)
        add_node_box(s, rx + 2.88, uy + 0.10, 2.42, 0.68, upg, payoff, bg, col, C_INK, title_sz=8.8, sub_sz=7.6, radius=0.14)

    by = 6.18
    add_round_rect(s, 0.55, by, 12.23, 0.84, fill=C_BLUE_DARK, border=None, radius=0.14, shadow=True)
    add_textbox(
        s, 0.82, by + 0.14, 8.6, 0.56,
        "Highlights: 2-Host Docker · Zero Double-Count & 25K× Cut · Lossless Video · Reverse-GTID RPO=0",
        size=11.8, color=C_WHITE, bold=True, valign=MSO_ANCHOR.MIDDLE,
    )
    add_pill(s, 9.58, by + 0.18, 2.96, 0.48, "▶ Next: Live Demo ➔", fill=C_BLUE, border=None, text_color=C_WHITE, size=11.6)


def slide_12_demo_video(prs: Presentation):
    """Slide 12: Embedded 1080p English MP4 Demo Video + 6-Chapter Timecode Index & Q&A."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s, C_BG)
    add_header(s, "Live Demo · Q&A", "End-to-End Live Cluster Walkthrough (1080p Embedded)", 12, tag_w=2.15, title_sz=21.0)

    add_pill(s, 9.55, 0.60, 3.23, 0.40, "▶ 2m 27s · H.264 Embedded", fill=C_WHITE, border=C_BORDER, text_color=C_BLUE_DARK, size=10.4)

    vx, vy, vw, vh = 0.55, 1.30, 9.08, 5.44
    add_round_rect(s, vx, vy, vw, vh, fill=C_DARK_FRAME, border=C_BORDER, border_pt=1.2, radius=0.03, shadow=True)
    s.shapes.add_movie(
        VIDEO_EN,
        Inches(vx + 0.14), Inches(vy + 0.12), Inches(8.80), Inches(4.95),
        poster_frame_image=POSTER_MONITOR,
        mime_type="video/mp4",
    )
    add_textbox(s, vx + 0.14, vy + vh - 0.34, vw - 0.28, 0.30, "▶  Click video to play · Scrub directly to any chapter on the right", size=9.6, color=RGBColor(0xCB, 0xD5, 0xE1), bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    rx, ry, rw, rh = 9.82, 1.30, 2.96, 5.44
    add_accent_card(s, rx, ry, rw, rh, accent=C_BLUE, bar_side="top", radius=0.04)
    add_textbox(s, rx + 0.16, ry + 0.14, rw - 0.32, 0.30, "Chapter Index", size=12.0, color=C_BLUE_DARK, bold=True)

    chapters = [
        ("00:04", "01 Monitor & Shards", "F1·F5", C_BLUE, C_BLUE_BG),
        ("00:17", "02 SQL Ablation", "F2", C_PURPLE, C_PURPLE_BG),
        ("00:54", "03 Top-5 Video", "F3·F4", C_TEAL, C_TEAL_BG),
        ("01:21", "04 CRUD / Migrate", "F2·A4", C_AMBER, C_AMBER_BG),
        ("01:40", "05 20ms Failover", "A1", C_ROSE, C_ROSE_BG),
        ("02:02", "06 Scale & Audit", "A2·A3", C_EMERALD, C_EMERALD_BG),
    ]
    for idx, (ts, title, req, col, bg) in enumerate(chapters):
        cy = ry + 0.56 + idx * 0.78
        add_round_rect(s, rx + 0.14, cy, rw - 0.28, 0.68, fill=C_BG, border=C_BORDER_SOFT, border_pt=0.9, radius=0.14)
        add_pill(s, rx + 0.22, cy + 0.08, 0.72, 0.24, ts, fill=bg, border=None, text_color=col, size=8.6)
        add_pill(s, rx + rw - 0.94, cy + 0.08, 0.72, 0.24, req, fill=C_WHITE, border=C_BORDER_SOFT, text_color=C_MUTED, size=8.0)
        add_textbox(s, rx + 0.22, cy + 0.35, rw - 0.44, 0.28, title, size=10.2, color=C_INK, bold=True)

    add_textbox(s, 0.55, 6.84, 7.2, 0.32, "Thank you for listening · Questions & Discussion (Q&A)", size=11.5, color=C_BLUE_DARK, bold=True, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(s, 8.10, 6.84, 3.70, 0.32, "Ziwei Yuan (2026310771)  &  Pablo Biedma (2026380020)", size=10.2, color=C_MUTED, bold=True, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)


# ---------------------------------------------------------------------------
# English Speaker Notes (~5 min natural engineering narrative for Pablo Biedma)
# ---------------------------------------------------------------------------

SPEAKER_NOTES_EN = {
    1: "Hello everyone! I'm Pablo Biedma, presenting our Distributed Database Systems course project together with Ziwei Yuan. We deployed the entire system as a real multi-host Docker cluster across two physical Linux servers, qjh000 and qjh002, completing all 5 mandatory requirements and all 4 bonus challenges. Over the next five minutes, I'll walk through our key distributed systems design decisions and tradeoffs, followed by an embedded end-to-end live demo.",
    2: "Here is the assignment scope at a glance. On the left are the inputs: three generated base tables with 1 million Read records, two empty derived tables (Be-Read and Popular-Rank) that we compute via distributed aggregation, plus 16 GB of article text, images, and .flv videos. On the right is our 9-for-9 implementation blueprint covering every core requirement and every bonus challenge.",
    3: "Matching Figure 1 of the specification, we run 10 Docker containers across two physical hosts. Two deployment choices stand out: first, cross-host mutual hot standby—DBMS1 in DC1 replicates to its standby in DC2, and DBMS2 in DC2 replicates to DC1, preventing single-host failure from taking down both primary and backup. Second, Hadoop HDFS runs in host networking mode so WebHDFS 307 redirects point directly to real LAN IPs, cleanly separating relational SQL from 16 GB media transfers.",
    4: "All query speedups rest on two co-location invariants and a two-level dynamic catalog. Top: the 5 tables split into 11 logical fragments so User and 1M Read records always live on the same MySQL node, and Be-Read mirrors Article with science replicated 2x. Bottom: SQL queries never hardcode host IPs—level 1 maps logical fragments to logical shards (flipped during scaling), while level 2 maps logical shards to active physical endpoints (flipped during failover), decoupling routing from topology changes.",
    5: "For F1 bulk loading, we stream JSON into sharded TSV files for zero OOM and run parallel LOAD DATA LOCAL INFILE, loading 1.02 million rows in 18.22 seconds. Two empirical insights stand out: first, pure MySQL write time dropped 34.5%, yet end-to-end improved 20.8% due to a 6-second single-threaded Python JSON parsing bottleneck—classic Amdahl's Law. Second, WebHDFS peaks at 8 workers (255.7 MB/s) and drops at 16 workers because 608 KB small files contend heavily on NameNode's single metadata write lock.",
    6: "Slide 6 covers three classic distributed SQL correctness and optimization pitfalls we solved. Top-left: greedy minimum set-cover prevents double-counting science replicas—querying only DBMS2 in 2-node mode, and automatically selecting disjoint DBMS1 + DBMS3 (pruning DBMS2) after scaling to 3 nodes, always returning an exact 10,000. Top-right: Q4 executes a zero-shuffle local 3-way JOIN in 3.38 ms, while all-category Q5 fetches at most 10K articles first, injects an aid IN semi-join when selective, and pushes local User-Read joins (85 ms). Bottom: under 60/40 regional skew, sqlglot rewrites AVG into two-phase (SUM, COUNT) partials and strips shard LIMITs to prevent truncation.",
    7: "For writes and caching, science updates use parallel ROWA dual-writes (2.4 ms) followed by an O(1) Redis table-version INCR, avoiding blocking KEYS * scans. In the 6-query ablation chart below, Q4's 20,538x speedup isn't magic—the root cause is cutting cross-host network rows by 25,000x, from pulling 1.02 million rows down to at most 40 pushed-down rows. Adding Redis reaches 90,707x and 721.9 QPS at 32 threads with 4.2x lower P95 tail latency.",
    8: "For F3 and F4: recomputing Be-Read pushes GROUP BY locally onto both shards, cutting cross-host traffic by 99% (1M rows to 10K partials), while raising group_concat_max_len to 1 MB prevents MySQL's silent 1 KB truncation—finishing in 1.66 seconds. For Top-5 articles, the 3-way DB JOIN takes just 2.4 ms, cold fetches take ~20 ms (mostly sequential HDFS reads), and Redis hits return in 0.19 ms. To play legacy .flv videos natively in browsers, our proxy remuxes H.264/AAC into MP4 via ffmpeg -c copy +faststart with HTTP 206 byte-range seeking and zero transcoding.",
    9: "For A1 high availability, the critical question is: when a primary fails and new writes go to the promoted standby, how do we avoid losing those writes on failback? Under normal operation, cross-host ROW-GTID runs at 0s lag; on outage, we promote the remote standby in 20.4 ms; when the original primary recovers, we temporarily attach it as a reverse replica and block on WAIT_FOR_EXECUTED_GTID_SET until every outage-period transaction catches up, verifying strict RPO = 0 before switching back. Below is our live F5 monitoring console during failover.",
    10: "For A2–A4 elastic scaling and migration, dependency order matters: because be_read has no category column and filters via a subquery on article, both 683 ms scale-out and 742 ms graceful drain strictly migrate beread_technology before article_technology, verifying row counts before atomically flipping the catalog. On the right, when a user updates region from Beijing to Hong Kong, we co-migrate both the User row and all associated Read rows in 6.8 ms to preserve our co-located JOIN invariant.",
    11: "To wrap up, all 9 requirements passed on our live two-host cluster. Equally important, stress testing exposed four real boundaries with clear production upgrades: the 32-thread QPS plateau comes from single-worker Python GIL plus pre-cache AST parsing (solved by AST LRU + etcd + multi-worker); async GTID and ROWA upgrade to Semi-Sync and XA 2PC; Popular-Rank's 6 scans shrink via daily-to-weekly/monthly roll-up plus 5-way HDFS reads; and billion-row scale replaces in-memory maps with shard-prefix IDs and HAR archiving. Let's watch the live demo.",
    12: "Here is our embedded 2-minute 27-second 1080p walkthrough verifying all 6 chapters on the live cluster, with clickable timestamps on the right for Q&A. Thank you for listening, and I'm happy to take any questions!",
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
        note = SPEAKER_NOTES_EN.get(idx)
        if note:
            tf = slide.notes_slide.notes_text_frame
            tf.clear()
            tf.text = note

    prs.save(OUT_PPTX)
    print(f"Saved English judge-ready graphic-first PPTX: {OUT_PPTX} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
