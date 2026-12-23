#!/usr/bin/env python3
"""Offline consistency check and optional video refresh for the editable decks."""
import argparse
import json
from pathlib import Path
from posixpath import join, normpath
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_STORED

from defense_content import DEMO_CUES, MAIN_SLIDES

ROOT = Path(__file__).resolve().parents[1]
MOVIE = ROOT / "demo_walkthrough_en.mp4"
IDS = ("2026310771", "2026380020")
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def embedded_path(z):
    rels = ET.fromstring(z.read("ppt/slides/_rels/slide12.xml.rels"))
    paths = {}
    for rel in rels:
        if rel.get("Type").endswith(("/video", "/media")):
            require(rel.get("TargetMode") != "External", "Linked video requires network or file access")
            paths[rel.get("Id")] = normpath(join("/ppt/slides", rel.get("Target"))).lstrip("/")
    slide = ET.fromstring(z.read("ppt/slides/slide12.xml"))
    media = slide.find(".//{*}media")
    video = slide.find(".//{*}videoFile")
    require(media is not None and video is not None, "Expected a native movie on slide 12")
    target = paths[media.get(REL + "embed")]
    require(target == paths[video.get(REL + "link")], "Movie relationships disagree")
    require(slide.find(".//{*}hlinkClick[@action='ppaction://media']") is not None, "Missing click action")
    require(slide.find(".//{*}video/{*}cMediaNode") is not None, "Missing video timing")
    return target


def words(z, path):
    return " ".join(node.text or "" for node in ET.fromstring(z.read(path)).iterfind(".//{*}t"))


def check(path, guide, expected):
    with ZipFile(path) as z:
        require(z.testzip() is None, "Invalid ZIP member")
        slides = ET.fromstring(z.read("ppt/presentation.xml")).find("{*}sldIdLst")
        require(len(slides) == 12, "Expected 12 slides")
        require(z.read(embedded_path(z)) == MOVIE.read_bytes(), "Movie differs from the standalone MP4")
        for i in range(1, 13):
            slide = words(z, f"ppt/slides/slide{i}.xml")
            for label in expected.get(i, ()):
                require(label in slide, f"{path.name} slide {i} lacks {label}")
            notes = words(z, f"ppt/notesSlides/notesSlide{i}.xml")
            require("Sources" in notes and "Notes" in notes, f"Missing notes on slide {i}")
            speaker = "Liam" if i <= 6 else "Pablo"
            require(speaker in notes, f"Missing {speaker} on slide {i}")
            if i == 12:
                require("01:13" in notes and "Liam" in notes, "Missing demo handoff")
                for cue in DEMO_CUES:
                    line = f"{cue['ts']} ({cue['speaker']})  {cue['spoken']}"
                    require(line in notes, f"Missing demo narration at {cue['ts']}")
            else:
                segment = MAIN_SLIDES[i - 1]
                require(segment["spoken"] in notes and segment["time"] in notes,
                        f"Missing or outdated speaker script on slide {i}")
            # Slide cues use the same English narration in both language editions.
            body = notes.split("Sources", 1)[0]
            for node in ET.fromstring(z.read(f"ppt/notesSlides/notesSlide{i}.xml")).iterfind(".//{*}t"):
                cue = node.text or ""
                if len(cue) > 40 and cue in body and not cue.startswith("Click the video"):
                    require(cue.split("  ")[-1] in guide, f"Script differs from slide {i}: {cue}")
    print(f"OK  {path.name}  12 slides, notes, IDs, key figures and embedded video")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-dir", type=Path, help="Create new copies with the current MP4, without overwriting any files")
    args = parser.parse_args()
    result = json.loads((ROOT / "report/verified_revision_results.json").read_text(encoding="utf-8"))
    times = result["paired_q4_benchmark"]["median_http_ms"]
    outage = result["high_availability"]["real_outage_docker_stop_dbms1"]
    xa = result["xa_timings"]
    expected = {
        1: IDS,
        7: [f"{times['hybrid'] / times['colocated']:,.1f}×", f"{times['hybrid']:,.2f}", f"{times['colocated']:.2f}"],
        9: [f"{result['hdfs_manifest_audit']['expected_files']:,}"],
        10: [f"{outage['first_failed_request_to_verified_read_ms']/1000:.2f}", f"{outage['promotion_ms']:.2f}"],
        11: [f"{xa['rows_migrated']:,}", f"{xa['scale_out_dbms3_ms']:,.1f}", f"{xa['scale_in_dbms3_ms']:,.1f}"],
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
                movie = embedded_path(src)
                for info in src.infolist():
                    if info.filename == movie:
                        dst.write(MOVIE, movie, compress_type=ZIP_STORED)
                    else:
                        dst.writestr(info, src.read(info))
            deck = target
        check(deck, guide, expected)


if __name__ == "__main__":
    main()
