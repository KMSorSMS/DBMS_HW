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
MOVIE_PART1 = ROOT / "demo_walkthrough_en_part1_liam.mp4"
MOVIE_PART2 = ROOT / "demo_walkthrough_en_part2_pablo.mp4"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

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
        f"{meta['num']:02d} / 13",
        size=10.5, color=(C_SLATE_LT if dark else C_SLATE), bold=True, align=PP_ALIGN.RIGHT, font_name="Helvetica Neue",
    )


def add_cinema_video_slide(
    prs, blank, slide_num: int, lang: str, font: str,
    kicker: str, badge: str, title: str, footer_caption: str,
    poster_path: Path, media_name: str, notes_lines: list[str],
):
    """Add a dark cinema video slide with 0.615\" unobstructed bottom margin for PowerPoint's hover scrub bar."""
    s = prs.slides.add_slide(blank)
    set_bg(s, C_DARK_BG)
    add_rect(s, 0, 0, 13.333, 0.055, fill=C_CYAN)

    # Compact cinema header (y=0.14..0.82 — zero collision with y=0.90 video bezel!)
    add_text(s, 0.58, 0.15, 9.6, 0.22, kicker, size=9.8, color=C_CYAN, bold=True, font_name=font)
    add_text(s, 0.58, 0.38, 9.9, 0.44, title, size=21 if lang == "EN" else 20, color=C_WHITE, bold=True, font_name=font)

    sh = add_rect(
        s, 10.65, 0.28, 2.10, 0.30,
        fill=RGBColor(0x13, 0x2B, 0x4C), border=C_DARK_BDR, border_pt=1.0, rounded=True, radius=0.45,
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
    r.font.color.rgb = C_CYAN
    r.font.name = font

    # Subtle cinema bezel drawn BEFORE the video picture (never covers the video!)
    add_rect(s, 1.34, 0.90, 10.653, 6.045, fill=C_DARK_CARD, border=C_DARK_BDR, border_pt=1.25, rounded=True, radius=0.025)

    # Exact 16:9 video viewport centered at x=1.40, y=0.96, w=10.533, h=5.925 (leaves 0.615" clean bottom margin!)
    pic = s.shapes.add_picture(str(poster_path), Inches(1.40), Inches(0.96), width=Inches(10.533), height=Inches(5.925))
    pic.name = media_name

    # Clean bottom caption & slide counter (y=7.02)
    add_text(s, 1.40, 7.03, 9.8, 0.26, footer_caption, size=10.2, color=C_SLATE_DK, bold=False, font_name=font)
    add_text(
        s, 11.65, 7.02, 1.10, 0.28,
        f"{slide_num:02d} / 13",
        size=10.5, color=C_SLATE_LT, bold=True, align=PP_ALIGN.RIGHT, font_name="Helvetica Neue",
    )
    set_notes(s, notes_lines)
    return s


def set_notes(slide, lines):
    tf = slide.notes_slide.notes_text_frame
    tf.clear()
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.size = Pt(11)


def embed_native_videos_in_pptx(pptx_path: Path, video_specs: list[tuple[int, Path, str]]):
    """Upgrade multiple slides' poster pictures to interactive PowerPoint offline embedded videos
    (click-to-togglePause + showWhenStopped='1' + unobstructed hover scrub bar)."""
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
        new_files: dict[str, bytes] = {
            "[Content_Types].xml": ET.tostring(ct_xml, encoding="utf-8", xml_declaration=True),
        }

        for idx, (slide_num, mp4_path, descr) in enumerate(video_specs, 1):
            media_name = mp4_path.name
            rels_key = f"ppt/slides/_rels/slide{slide_num}.xml.rels"
            sld_key = f"ppt/slides/slide{slide_num}.xml"

            rels_xml = ET.fromstring(zin.read(rels_key))
            ET.register_namespace("", REL_NS)
            existing_ids = {r.get("Id") for r in rels_xml}
            rid_med = f"rIdMedia{idx}" if f"rIdMedia{idx}" not in existing_ids else f"rIdMedia9{idx}"
            rid_vid = f"rIdVideo{idx}" if f"rIdVideo{idx}" not in existing_ids else f"rIdVideo9{idx}"
            ET.SubElement(rels_xml, f"{{{REL_NS}}}Relationship", {
                "Id": rid_med, "Type": "http://schemas.microsoft.com/office/2007/relationships/media",
                "Target": f"../media/{media_name}",
            })
            ET.SubElement(rels_xml, f"{{{REL_NS}}}Relationship", {
                "Id": rid_vid, "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/video",
                "Target": f"../media/{media_name}",
            })
            new_files[rels_key] = ET.tostring(rels_xml, encoding="utf-8", xml_declaration=True)

            sld_xml = ET.fromstring(zin.read(sld_key))
            pic = None
            for cand in sld_xml.findall(f".//{{{P_NS}}}pic"):
                cnv = cand.find(f"{{{P_NS}}}nvPicPr/{{{P_NS}}}cNvPr")
                if cnv is not None and cnv.get("name") == media_name:
                    pic = cand
                    break
            if pic is None:
                raise RuntimeError(f"Could not find video poster picture named {media_name!r} on slide {slide_num}")

            nvPicPr = pic.find(f"{{{P_NS}}}nvPicPr")
            cNvPr = nvPicPr.find(f"{{{P_NS}}}cNvPr")
            spid = cNvPr.get("id")
            cNvPr.set("descr", descr)
            ET.SubElement(cNvPr, f"{{{A_NS}}}hlinkClick", {"action": "ppaction://media"})
            nvPr = nvPicPr.find(f"{{{P_NS}}}nvPr")
            ET.SubElement(nvPr, f"{{{A_NS}}}videoFile", {f"{{{R_NS}}}link": rid_vid})
            extLst = ET.SubElement(nvPr, f"{{{P_NS}}}extLst")
            ext = ET.SubElement(extLst, f"{{{P_NS}}}ext", {"uri": "{DAA4B4D4-6D71-4841-9C94-3DE7FCFB9230}"})
            ET.SubElement(ext, f"{{{P14_NS}}}media", {f"{{{R_NS}}}embed": rid_med})

            # Strict ECMA-376 interactive click togglePause + showWhenStopped='1'
            timing_str = (
                f'<p:timing xmlns:p="{P_NS}"><p:tnLst><p:par>'
                f'<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
                f'<p:seq concurrent="1" nextAc="seek">'
                f'<p:cTn id="2" restart="whenNotActive" fill="hold" evtFilter="cancelBubble" nodeType="interactiveSeq">'
                f'<p:stCondLst><p:cond evt="onClick" delay="0"><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cond></p:stCondLst>'
                f'<p:endSync evt="end" delay="0"><p:rtn val="all"/></p:endSync>'
                f'<p:childTnLst><p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
                f'<p:childTnLst><p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
                f'<p:childTnLst><p:par><p:cTn id="5" presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold" nodeType="clickEffect">'
                f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                f'<p:cmd type="call" cmd="togglePause"><p:cBhvr><p:cTn id="6" dur="1" fill="hold"/>'
                f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:cmd>'
                f'</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst>'
                f'</p:cTn>'
                f'<p:nextCondLst><p:cond evt="onClick" delay="0"><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cond></p:nextCondLst>'
                f'</p:seq>'
                f'<p:video><p:cMediaNode vol="80000" showWhenStopped="1">'
                f'<p:cTn id="7" fill="hold" display="0"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn>'
                f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
                f'</p:cMediaNode></p:video>'
                f'</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'
            )
            sld_xml.append(ET.fromstring(timing_str))
            new_files[sld_key] = ET.tostring(sld_xml, encoding="utf-8", xml_declaration=True)

        with ZipFile(tmp_out, "w", compression=ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename in new_files:
                    zout.writestr(item, new_files[item.filename])
                else:
                    zout.writestr(item, zin.read(item.filename))
            for _, mp4_path, _ in video_specs:
                zout.write(mp4_path, f"ppt/media/{mp4_path.name}", compress_type=ZIP_STORED)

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

    # ---------------- SLIDE 7: LIVE DEMO PART 1 (LIAM · 00:59 INTERACTIVE VIDEO) ----------------
    s7_notes = [
        "Notes — Liam (02:18–03:17 · Live Demo Part 1)",
        "Click the video to play/pause (00:59 silent, 1s keyframes); hover the bottom edge of the player to scrub freely. Single handoff to Pablo when Part 1 finishes.",
        "",
    ]
    for cue in dc.DEMO_PART1_CUES:
        s7_notes.append(f"{cue['ts']} (Liam)  {cue['spoken']}")
    s7_notes.extend([
        "",
        "Sources: demo_walkthrough_en_part1_liam.mp4 (59.2 s silent, 1s GOP for instant scrubbing); report/verified_revision_results.json.",
    ])
    add_cinema_video_slide(
        prs, blank, 7, lang, font,
        kicker=tr(lang, "LIVE DEMO · PART 1 / 2  (00:59 SILENT)", "实机演示视频 · 上半场 PART 1 / 2（00:59 无声）"),
        badge=tr(lang, "DEMO PART 1", "演示前半场"),
        title=tr(lang, "Monitor · Same-Query Q4 Showdown · Be-Read & HDFS Video", "实时监控 · 同查询 Q4 三步阶梯对比 · Be-Read 与 HDFS 视频"),
        footer_caption=tr(
            lang,
            "Click video to Play / Pause  ·  Hover bottom of player for real-time scrub bar  ·  Single handoff to Pablo after Part 1",
            "单击视频播放 / 暂停  ·  鼠标悬停播放器底部可实时拖动进度条  ·  播完一次性交棒给 Pablo",
        ),
        poster_path=ASSETS_V4 / "video_poster_part1.png",
        media_name=MOVIE_PART1.name,
        notes_lines=s7_notes,
    )

    # ---------------- SLIDE 8: LIVE SQL OPTIMIZER GIF + 1,030.7× HERO ----------------
    s8 = prs.slides.add_slide(blank)
    m8 = dc.MAIN_SLIDES[6]
    add_minimal_header(s8, m8, lang)
    add_live_gif_frame(s8, GIFS / "gif_s07_sql_opt.gif", tr(lang, "Same-Query Q4 · Hybrid 6.8s → Local 3-Way 6.2ms → Redis 2.65ms", "同查询 Q4 对比 · 混合 6.8s → 本地三表 6.2ms → Redis 2.65ms"), dark=False, font_name=font)
    # Hero 1,030.7× (contains exact 1,030.7×, 7,404.08, 7.18 for check_defense.py!)
    add_kpi(
        s8, 8.84, 1.44, 3.91, 1.46,
        "1,030.7×",
        tr(lang, "Paired Q4 Speedup", "Q4 本地三表加速比"),
        "7,404.08 → 7.18 ms  (Redis OFF)",
        C_EMERALD_BG, C_EMERALD_BDR, C_EMERALD, hero_sz=34, font_name=font,
    )
    # Mini visual log latency bar + optimizer tags
    s8.shapes.add_picture(str(diag_dir / "diag_s07_mini.png"), Inches(8.84), Inches(3.04), width=Inches(3.91), height=Inches(1.98))
    # Redis 721.9 QPS chip
    add_kpi(
        s8, 8.84, 5.16, 3.91, 1.20,
        "721.9 QPS",
        tr(lang, "Redis 7 O(1) Cache Peak", "Redis 7 O(1) 缓存峰值"),
        "+50% QPS · 0.19–0.36 ms Top-5",
        C_BLUE_BG, C_BLUE_BDR, C_BLUE, hero_sz=24, font_name=font,
    )
    set_notes(s8, [f"Notes — {m8['speaker']} ({m8['time']})", m8["spoken"], "", f"Sources: {m8['sources']}"])

    # ---------------- SLIDE 9: LIVE XA 2PC GIF + 3-STEP FLOW ----------------
    s9 = prs.slides.add_slide(blank)
    m9 = dc.MAIN_SLIDES[7]
    add_minimal_header(s9, m9, lang)
    add_live_gif_frame(s9, GIFS / "gif_s08_xa_dml.gif", tr(lang, "Live XA 2PC · Dual-Site Science CRUD (DBMS1 + DBMS2)", "实机 XA 2PC · 科学文章双站点原子增改删"), dark=False, font_name=font)
    s9.shapes.add_picture(str(diag_dir / "diag_s08_mini.png"), Inches(8.84), Inches(1.44), width=Inches(3.91), height=Inches(2.38))
    add_kpi(s9, 8.84, 3.96, 1.88, 1.12, "44.4 ms", tr(lang, "Read+Be-Read", "阅读+双统计"), "XA 2PC", C_EMERALD_BG, C_EMERALD_BDR, C_EMERALD, hero_sz=20, label_sz=11, sub_sz=9.5, font_name=font)
    add_kpi(s9, 10.87, 3.96, 1.88, 1.12, "47.6 ms", tr(lang, "Science DML", "科学双站写"), "17.3 ms 1-site", C_TEAL_BG, C_TEAL_BDR, C_TEAL, hero_sz=20, label_sz=11, sub_sz=9.5, font_name=font)
    add_kpi(s9, 8.84, 5.22, 3.91, 1.14, "2.34 s", tr(lang, "Full XA Be-Read Rebuild", "百万行 Be-Read 全量 XA 重建"), "Exact 4,500 / 10,000 parity", C_AMBER_BG, C_AMBER_BDR, C_AMBER, hero_sz=24, font_name=font)
    set_notes(s9, [f"Notes — {m9['speaker']} ({m9['time']})", m9["spoken"], "", f"Sources: {m9['sources']}"])

    # ---------------- SLIDE 10: LIVE HDFS TOP-5 VIDEO GIF + 30,496 AUDIT (DARK) ----------------
    s10 = prs.slides.add_slide(blank)
    m10 = dc.MAIN_SLIDES[8]
    add_minimal_header(s10, m10, lang)
    add_live_gif_frame(s10, GIFS / "gif_s09_hdfs_vid.gif", tr(lang, "Top-5 Popular · Strict HDFS Images & Live Video", "热门前五 · 严格 HDFS 图文与实时视频播放"), dark=True, font_name=font)
    add_kpi(
        s10, 8.84, 1.44, 3.91, 1.44,
        "30,496 / 30,496",
        tr(lang, "100% SHA-256 HDFS Audit", "全量 HDFS 媒体 SHA-256 通过"),
        "DDB_ALLOW_LOCAL_MEDIA=0",
        C_DARK_CARD, C_DARK_BDR, C_CYAN, label_col=C_WHITE, sub_col=C_AMBER_LT, hero_sz=26, font_name=font,
    )
    s10.shapes.add_picture(str(diag_dir / "diag_s09_mini.png"), Inches(8.84), Inches(3.02), width=Inches(3.91), height=Inches(2.04))
    add_kpi(
        s10, 8.84, 5.20, 3.91, 1.16,
        "16.6–32.1 ms",
        tr(lang, "Query + Previews (→ 0.2 ms Cached)", "查询与正文预览（→ 缓存 0.2 ms）"),
        tr(lang, "Daily→DBMS1 · Video streamed separately", "日→DBMS1 · 图片/视频单独流式传输"),
        C_DARK_CARD, C_DARK_BDR, C_SKY, label_col=C_WHITE, sub_col=C_SLATE_DK, hero_sz=23, font_name=font,
    )
    set_notes(s10, [f"Notes — {m10['speaker']} ({m10['time']})", m10["spoken"], "", f"Sources: {m10['sources']}"])

    # ---------------- SLIDE 11: LIVE FAILOVER GIF + 2.21 s TIMELINE ----------------
    s11 = prs.slides.add_slide(blank)
    m11 = dc.MAIN_SLIDES[9]
    add_minimal_header(s11, m11, lang)
    add_live_gif_frame(s11, GIFS / "gif_s10_failover.gif", tr(lang, "Standby Promotion → Monitor Cutover → Live Write", "热备升主 → 监控切换 → 备库实时写入验证"), dark=False, font_name=font)
    add_kpi(
        s11, 8.84, 1.44, 3.91, 1.44,
        "2.21 s",
        tr(lang, "Real Outage Recovery", "真实容器宕机端到端恢复"),
        "docker stop · 24.83 ms promotion",
        C_CORAL_BG, C_CORAL_BDR, C_CORAL, hero_sz=34, font_name=font,
    )
    s11.shapes.add_picture(str(diag_dir / "diag_s10_mini.png"), Inches(8.84), Inches(3.04), width=Inches(3.91), height=Inches(2.38))
    add_kpi(
        s11, 8.84, 5.56, 3.91, 0.80,
        "1.19 s",
        tr(lang, "GTID_SUBSET Fenced Failback", "GTID_SUBSET 安全回切"),
        "",
        C_BLUE_BG, C_BLUE_BDR, C_BLUE, hero_sz=21, label_sz=11.5, font_name=font,
    )
    set_notes(s11, [f"Notes — {m11['speaker']} ({m11['time']})", m11["spoken"], "", f"Sources: {m11['sources']}"])

    # ---------------- SLIDE 12: LIVE +DBMS3/-DBMS3 GIF + CROSS-DC VISUAL ----------------
    s12 = prs.slides.add_slide(blank)
    m12 = dc.MAIN_SLIDES[10]
    add_minimal_header(s12, m12, lang)
    add_live_gif_frame(s12, GIFS / "gif_s11_scaling.gif", tr(lang, "Elastic +DBMS3 → 3-Node COUNT=10,000 → -DBMS3 Drain", "弹性扩容 +DBMS3 → 三节点计数 10,000 → 优雅下线"), dark=False, font_name=font)
    add_kpi(s12, 8.84, 1.44, 1.88, 1.42, "900.8 ms", "+DBMS3", "11,022 rows", C_VIOLET_BG, C_VIOLET_BDR, C_VIOLET, hero_sz=21, label_sz=12.5, sub_sz=10.5, font_name=font)
    add_kpi(s12, 10.87, 1.44, 1.88, 1.42, "1,007.9 ms", "-DBMS3", tr(lang, "Zero-loss drain", "零丢失回迁"), C_TEAL_BG, C_TEAL_BDR, C_TEAL, hero_sz=20, label_sz=12.5, sub_sz=10.5, font_name=font)
    s12.shapes.add_picture(str(diag_dir / "diag_s11_mini.png"), Inches(8.84), Inches(3.04), width=Inches(3.91), height=Inches(2.12))
    add_kpi(
        s12, 8.84, 5.32, 3.91, 1.04,
        "10,000",
        tr(lang, "Post-Restart Article Count", "协调器重启后精确文章计数"),
        tr(lang, "Durable SQLite catalog + OperationGate", "SQLite 持久化目录 + OperationGate"),
        C_EMERALD_BG, C_EMERALD_BDR, C_EMERALD, hero_sz=24, font_name=font,
    )
    set_notes(s12, [f"Notes — {m12['speaker']} ({m12['time']})", m12["spoken"], "", f"Sources: {m12['sources']}"])

    # ---------------- SLIDE 13: LIVE DEMO PART 2 (PABLO · 01:17 INTERACTIVE VIDEO) ----------------
    s13_notes = [
        "Notes — Pablo (05:53–07:10 · Live Demo Part 2)",
        "Click the video to play/pause (01:17 silent, 1s keyframes); hover the bottom edge of the player to scrub freely. Keep the closing 9-card scorecard open for Q&A.",
        "",
    ]
    for cue in dc.DEMO_PART2_CUES:
        s13_notes.append(f"{cue['ts']} (Pablo)  {cue['spoken']}")
    s13_notes.extend([
        "",
        "Sources: demo_walkthrough_en_part2_pablo.mp4 (77.1 s silent, 1s GOP for instant scrubbing); report/verified_revision_results.json.",
    ])
    add_cinema_video_slide(
        prs, blank, 13, lang, font,
        kicker=tr(lang, "LIVE DEMO · PART 2 / 2  (01:17 SILENT)", "实机演示视频 · 下半场 PART 2 / 2（01:17 无声）"),
        badge=tr(lang, "DEMO PART 2", "演示后半场"),
        title=tr(lang, "Weekly/Monthly · XA CRUD & Cross-DC · Failover & +DBMS3", "周/月榜 · XA 双副本与跨机迁区 · 故障切换与 +DBMS3 扩缩容"),
        footer_caption=tr(
            lang,
            "Click video to Play / Pause  ·  Hover bottom of player for real-time scrub bar  ·  Ends on 9-card Scorecard for Q&A",
            "单击视频播放 / 暂停  ·  鼠标悬停播放器底部可实时拖动进度条  ·  播完停在九宫格总结页进入提问",
        ),
        poster_path=ASSETS_V4 / "video_poster_part2.png",
        media_name=MOVIE_PART2.name,
        notes_lines=s13_notes,
    )

    out_pptx = ROOT / f"DDB_Defense_{lang}.pptx"
    prs.save(str(out_pptx))
    embed_native_videos_in_pptx(
        out_pptx,
        [
            (7, MOVIE_PART1, "Click to play/pause Part 1 (00:59 live demo); hover bottom to scrub"),
            (13, MOVIE_PART2, "Click to play/pause Part 2 (01:17 live demo); hover bottom to scrub"),
        ],
    )
    print(f"Built {out_pptx.name} ({out_pptx.stat().st_size / 1e6:.2f} MB)")


def write_guides_and_pdfs():
    """Generate synchronized Markdown + print-ready PDF presenter guides and individual stage scripts."""
    tmp_dir = Path("/tmp/ddb_defense_docs")
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # Build EN guide here; delegate rich beginner-friendly ZH tutorial handbook to scripts/build_zh_handbook.py
    import build_zh_handbook  # noqa: E402
    build_zh_handbook.main()

    for lang in ("EN",):
        lines = []
        if lang == "EN":
            lines.append(f"# {dc.META['title_en']}")
            lines.append("")
            lines.append("Ziwei Yuan (Liam) 2026310771  /  Pablo Biedma 2026380020  /  29 December 2026")
            lines.append("")
            lines.append(dc.META["budget_en"])
            lines.append("")
            lines.append("Slides 6 and 8–12 embed auto-looping live demo GIFs directly beside each mechanism diagram. Slide 7 ([Part 1, 00:59](demo_walkthrough_en_part1_liam.mp4)) and Slide 13 ([Part 2, 01:17](demo_walkthrough_en_part2_pablo.mp4)) hold interactive offline videos (click to play/pause, hover bottom to scrub; full backup: [demo_walkthrough_en.mp4](demo_walkthrough_en.mp4)).")
            lines.append("")
            lines.append("| Segment | Speaker | Clock | Duration |")
            lines.append("|---|---|---|---|")
            lines.append("| Slides 1–6 (Overview, Architecture, Sharding, Bulk Load, Live Monitor GIF) | Ziwei Yuan (Liam) | 00:00–02:18 | 2m 18s |")
            lines.append("| Slide 7 · Live Demo Part 1 (Monitor, Q4 3-Step Showdown, Be-Read, HDFS Video) | Ziwei Yuan (Liam) | 02:18–03:17 | 0m 59s |")
            lines.append("| Slides 8–12 (Q4 Why, XA 2PC, HDFS/Top-5, HA, Scaling — each w/ Live GIF) | Pablo Biedma | 03:17–05:53 | 2m 36s |")
            lines.append("| Slide 13 · Live Demo Part 2 (Wk/Mo, XA CRUD, Outage, +DBMS3/-DBMS3, Scorecard) | Pablo Biedma | 05:53–07:10 | 1m 17s |")
            lines.append("| **Total (Single Handoff after Slide 7 + ~15 s transition buffer)** | **~50/50 Split** | **~07:25** | **≤ 8:00 (+2m Q&A)** |")
            lines.append("")

        lines.append(tr(lang, "## Liam   /   Main Talk (Slides 1–6 · 00:00–02:18)", "## Liam   /   上半场主讲稿（Slides 1–6 · 00:00–02:18）"))
        lines.append("")
        lines.append(tr(lang, "Begin on Slide 1. After Slide 6, advance directly to Slide 7 and play your Part 1 video (single handoff to Pablo happens at the end of Slide 7!).", "从第 1 页开始；第 6 页讲完直接翻到第 7 页播放你的 Part 1 视频（播完再一次性交棒给 Pablo！）。"))
        lines.append("")
        for s in dc.MAIN_SLIDES[:6]:
            lines.append(f"### {s['time']}   {s['num']}. {s['title_en']}")
            if lang == "ZH":
                lines.append(f"> *{s['cue_zh']}*")
            lines.append("")
            lines.append(s["spoken"])
            lines.append("")

        lines.append(tr(lang, "## Liam   /   Live Demo Part 1 (Slide 7 · Video 00:00–00:59)", "## Liam   /   演示视频上半场（Slide 7 · 视频 00:00–00:59）"))
        lines.append("")
        lines.append(tr(lang, "Click the video on Slide 7 to play/pause (hover bottom edge to scrub freely). Hand over to Pablo once the HDFS video finishes at 00:59.", "点击第 7 页视频开始播放（单击暂停/续播，悬停底部自由拖动进度条），00:59 结束时一次性交棒给 Pablo。"))
        lines.append("")
        for c in dc.DEMO_PART1_CUES:
            trig = c["trigger_en"] if lang == "EN" else c["trigger_zh"]
            lines.append(f"**{c['ts']}** *[{trig}]*  {c['spoken']}")
            lines.append("")

        lines.append(tr(lang, "## Pablo   /   Main Talk (Slides 8–12 · 03:17–05:53)", "## Pablo   /   下半场主讲稿（Slides 8–12 · 03:17–05:53）"))
        lines.append("")
        lines.append(tr(lang, "Take over on Slide 8 right after Liam's Part 1 demo. After Slide 12, advance directly to Slide 13 and play your Part 2 video.", "在 Liam 放完第 7 页视频后接手第 8 页；第 12 页讲完直接翻到第 13 页播放下半场视频。"))
        lines.append("")
        for s in dc.MAIN_SLIDES[6:]:
            lines.append(f"### {s['time']}   {s['num']}. {s['title_en']}")
            if lang == "ZH":
                lines.append(f"> *{s['cue_zh']}*")
            lines.append("")
            lines.append(s["spoken"])
            lines.append("")

        lines.append(tr(lang, "## Pablo   /   Live Demo Part 2 (Slide 13 · Video 00:00–01:17)", "## Pablo   /   演示视频下半场（Slide 13 · 视频 00:00–01:17）"))
        lines.append("")
        lines.append(tr(lang, "Click the video on Slide 13 to play/pause (starts cleanly at 00:00 on Part 2 card -> Weekly DBMS2; hover bottom edge to scrub). Leave the 9-card closing scorecard open for Q&A.", "点击第 13 页视频从 00:00 直接播放（单击暂停/续播，悬停底部自由拖进度条），播完停在九宫格总结页邀请老师提问。"))
        lines.append("")
        for c in dc.DEMO_PART2_CUES:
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

        lines.append("[Report & Manual](report/report_and_manual.pdf)  /  [Two-Host Results](report/verified_revision_results.json)  /  [Checks](DEMO_CHECKS.md)  /  [Demo Part 1](demo_walkthrough_en_part1_liam.mp4)  /  [Demo Part 2](demo_walkthrough_en_part2_pablo.mp4)  /  [Full Video](demo_walkthrough_en.mp4)")

        md_path = ROOT / f"DEFENSE_PRESENTER_GUIDE_{lang}.md"
        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Wrote {md_path.name}")
        render_guide_pdf(lang, ROOT / f"DEFENSE_PRESENTER_GUIDE_{lang}.pdf", tmp_dir)

    render_speaker_pdf("Liam", ROOT / "SCRIPT_LIAM.pdf", tmp_dir)
    render_speaker_pdf("Pablo", ROOT / "SCRIPT_PABLO.pdf", tmp_dir)


def html_to_pdf(html_content: str, out_pdf: Path, tmp_html: Path):
    tmp_html.write_text(html_content, encoding="utf-8")
    subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={out_pdf}", f"file://{tmp_html}"],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    print(f"Rendered {out_pdf.name} ({out_pdf.stat().st_size / 1024:.1f} KB)")


def render_speaker_pdf(speaker: str, out_pdf: Path, tmp_dir: Path):
    is_liam = speaker == "Liam"
    full_name = "Ziwei Yuan (Liam) · 2026310771" if is_liam else "Pablo Biedma · 2026380020"
    accent = "#1D4ED8" if is_liam else "#006D68"
    accent_bg = "#EFF6FF" if is_liam else "#E6F5F3"
    main_slides = dc.MAIN_SLIDES[:6] if is_liam else dc.MAIN_SLIDES[6:]
    demo_cues = dc.DEMO_PART1_CUES if is_liam else dc.DEMO_PART2_CUES
    main_span = "Slides 1–6 · 00:00–02:18 (2m 18s)" if is_liam else "Slides 8–12 · 03:17–05:53 (2m 36s)"
    demo_span = "Slide 7 · Demo Part 1 (00:00–00:59)" if is_liam else "Slide 13 · Demo Part 2 (00:00–01:17)"
    handoff_main = (
        "NEXT → Advance directly to Slide 7 and click the embedded Part 1 video (click to play/pause, hover bottom to scrub)."
        if is_liam
        else "NEXT → Advance directly to Slide 13 and click the embedded Part 2 video (click to play/pause, hover bottom to scrub)."
    )
    handoff_demo = (
        "SINGLE HANDOFF AT 00:59 → Once HDFS video finishes, hand over cleanly to Pablo for Slides 8–13!"
        if is_liam
        else "CLOSE AT 01:11–01:17 → Leave the closing 9-card scorecard open and invite professor questions."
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
    @page {{ size: A4; margin: 13mm 14mm; }}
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
      <div class="sub">{html_lib.escape(full_name)} · DDBS Final Defense (29 Dec 2026 · 8-Min Plan)</div></div>
      <div class="badge">{html_lib.escape(main_span)}</div></div>
      <div class="sec">Part 1 · Main Slides ({html_lib.escape(main_span)})</div>
      {"".join(slide_blocks)}
      <div class="handoff">{html_lib.escape(handoff_main)}</div>
      <div class="page-break"></div>
      <div class="hdr"><div><h1>Demo Narration — {html_lib.escape(speaker)}</h1>
      <div class="sub">{'Slide 7 Silent Video (demo_walkthrough_en_part1_liam.mp4 · 00:59)' if is_liam else 'Slide 13 Silent Video (demo_walkthrough_en_part2_pablo.mp4 · 01:17)'} · Click to Play/Pause · Hover Bottom to Scrub</div></div>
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
      <div class="hero"><h1>{html_lib.escape(title)}</h1>
      <div class="meta">Ziwei Yuan (Liam) 2026310771 · Pablo Biedma 2026380020 · 29 December 2026</div>
      <div class="intro">{html_lib.escape(intro)}</div></div>
      <h2>{tr(lang, 'Liam — Main Talk (Slides 1–6 · 00:00–02:18)', 'Liam — 上半场主讲稿（Slides 1–6 · 00:00–02:18）')}</h2>
      {slide_list(dc.MAIN_SLIDES[:6])}
      <h2>{tr(lang, 'Liam — Live Demo Part 1 (Slide 7 · Video 00:00–00:59)', 'Liam — 演示视频上半场（Slide 7 · 视频 00:00–00:59）')}</h2>
      {demo_list('Liam')}
      <div class="pb"></div>
      <h2>{tr(lang, 'Pablo — Main Talk (Slides 8–12 · 03:17–05:53)', 'Pablo — 下半场主讲稿（Slides 8–12 · 03:17–05:53）')}</h2>
      {slide_list(dc.MAIN_SLIDES[6:])}
      <h2>{tr(lang, 'Pablo — Live Demo Part 2 (Slide 13 · Video 00:00–01:17)', 'Pablo — 演示视频下半场（Slide 13 · 视频 00:00–01:17）')}</h2>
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
