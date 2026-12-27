#!/usr/bin/env python3
"""Offline consistency check for the 13-slide single-handoff decks (embedded Part 1 & Part 2 videos)."""
import argparse
import json
from pathlib import Path
from posixpath import join, normpath
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_STORED

ROOT = Path(__file__).resolve().parents[1]
MOVIE_PART1 = ROOT / "demo_walkthrough_en_part1_liam.mp4"
MOVIE_PART2 = ROOT / "demo_walkthrough_en_part2_pablo.mp4"
VIDEO_SLIDES = {7: MOVIE_PART1, 13: MOVIE_PART2}
IDS = ("2026310771", "2026380020")
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def embedded_path(z, slide_num: int):
    rels = ET.fromstring(z.read(f"ppt/slides/_rels/slide{slide_num}.xml.rels"))
    paths = {}
    for rel in rels:
        if rel.get("Type").endswith(("/video", "/media")):
            require(rel.get("TargetMode") != "External", f"Slide {slide_num}: linked video requires network/file access")
            paths[rel.get("Id")] = normpath(join("/ppt/slides", rel.get("Target"))).lstrip("/")
    slide = ET.fromstring(z.read(f"ppt/slides/slide{slide_num}.xml"))
    media = slide.find(".//{*}media")
    video = slide.find(".//{*}videoFile")
    require(media is not None and video is not None, f"Slide {slide_num}: expected a native embedded movie")
    target = paths[media.get(REL + "embed")]
    require(target == paths[video.get(REL + "link")], f"Slide {slide_num}: movie relationships disagree")
    require(slide.find(".//{*}hlinkClick[@action='ppaction://media']") is not None, f"Slide {slide_num}: missing click action")
    cmedia = slide.find(".//{*}video/{*}cMediaNode")
    require(cmedia is not None, f"Slide {slide_num}: missing video timing cMediaNode")
    require(cmedia.get("showWhenStopped") == "1", f"Slide {slide_num}: expected showWhenStopped='1' for pause/scrub")
    cmd = slide.find(".//{*}cmd[@cmd='togglePause']")
    require(cmd is not None, f"Slide {slide_num}: missing interactive click togglePause trigger")
    iseq = slide.find(".//{*}cTn[@nodeType='interactiveSeq']")
    require(iseq is not None and iseq.get("evtFilter") == "cancelBubble", f"Slide {slide_num}: missing cancelBubble interactiveSeq")
    return target


def words(z, path):
    return " ".join(node.text or "" for node in ET.fromstring(z.read(path)).iterfind(".//{*}t"))


def check(path, guide, expected):
    with ZipFile(path) as z:
        require(z.testzip() is None, "Invalid ZIP member")
        slides = ET.fromstring(z.read("ppt/presentation.xml")).find("{*}sldIdLst")
        require(len(slides) == 13, f"Expected 13 slides, got {len(slides)}")
        for snum, movie_file in VIDEO_SLIDES.items():
            require(z.read(embedded_path(z, snum)) == movie_file.read_bytes(), f"Slide {snum} movie differs from {movie_file.name}")
        for i in range(1, 14):
            slide = words(z, f"ppt/slides/slide{i}.xml")
            for label in expected.get(i, ()):
                require(label in slide, f"{path.name} slide {i} lacks {label}")
            notes = words(z, f"ppt/notesSlides/notesSlide{i}.xml")
            require("Sources" in notes and "Notes" in notes, f"Missing notes on slide {i}")
            speaker = "Liam" if i <= 7 else "Pablo"
            require(speaker in notes, f"Missing {speaker} on slide {i}")
            # Slide cues use the same English narration in both language editions.
            body = notes.split("Sources", 1)[0]
            for node in ET.fromstring(z.read(f"ppt/notesSlides/notesSlide{i}.xml")).iterfind(".//{*}t"):
                cue = node.text or ""
                if len(cue) > 40 and cue in body and not cue.startswith(("Click the video", "Notes —")):
                    require(cue.split("  ")[-1] in guide, f"Script differs from slide {i}: {cue}")
    print(f"OK  {path.name}  13 slides, notes, IDs, key figures and 2 interactive scrub-ready videos")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-dir", type=Path, help="Create new copies with the current MP4s, without overwriting any files")
    args = parser.parse_args()
    result = json.loads((ROOT / "report/verified_revision_results.json").read_text(encoding="utf-8"))
    times = result["paired_q4_benchmark"]["median_http_ms"]
    outage = result["high_availability"]["real_outage_docker_stop_dbms1"]
    xa = result["xa_timings"]
    expected = {
        1: IDS,
        8: [f"{times['hybrid'] / times['colocated']:,.1f}×", f"{times['hybrid']:,.2f}", f"{times['colocated']:.2f}"],
        10: [f"{result['hdfs_manifest_audit']['expected_files']:,}"],
        11: [f"{outage['first_failed_request_to_verified_read_ms']/1000:.2f}", f"{outage['promotion_ms']:.2f}"],
        12: [f"{xa['rows_migrated']:,}", f"{xa['scale_out_dbms3_ms']:,.1f}", f"{xa['scale_in_dbms3_ms']:,.1f}"],
    }
    report = (ROOT / "report/report_and_manual.tex").read_text(encoding="utf-8")
    require(all(report.count(n) >= 2 for n in IDS), "Check report title and team table")
    for lang in ("EN", "ZH"):
        deck = ROOT / f"DDB_Defense_{lang}.pptx"
        guide = (ROOT / f"DEFENSE_PRESENTER_GUIDE_{lang}.md").read_text(encoding="utf-8")
        require(all(n in guide for n in IDS), "Check presenter IDs")
        if args.refresh_dir:
            args.refresh_dir.mkdir(parents=True, exist_ok=True)
            target = args.refresh_dir / deck.name
            with ZipFile(deck) as src, ZipFile(target, "x") as dst:
                movies = {embedded_path(src, snum): f for snum, f in VIDEO_SLIDES.items()}
                for info in src.infolist():
                    if info.filename in movies:
                        dst.write(movies[info.filename], info.filename, compress_type=ZIP_STORED)
                    else:
                        dst.writestr(info, src.read(info))
            deck = target
        check(deck, guide, expected)


if __name__ == "__main__":
    main()
