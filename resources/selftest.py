"""Self-check: build a case from nothing, then audit what came out.

    python3 resources/selftest.py              # synthetic case, no files needed
    python3 resources/selftest.py --input DIR  # audit a real folder instead

Why a self-test ships with the skill
------------------------------------
The task's own failure list is mechanical, so the check can be mechanical too: a
page with no claim, a figure id that no caption backs, a number that is not in
the source, notes that repeat the page, a deck whose slide count disagrees with
its own presentation part.  Every one of those is tested here against a case
that is generated in a temp directory -- including a real PNG, so the image path
is exercised rather than assumed.

The output is a list of PASS/FAIL lines and an exit code.  No PASS is printed
for something that was not measured: a check that cannot run says SKIP and why.
"""

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import scan as scan_mod          # noqa: E402
import figs as figs_mod          # noqa: E402
import plan as plan_mod          # noqa: E402
import build as build_mod        # noqa: E402
import validate as validate_mod  # noqa: E402
import compile as compile_mod    # noqa: E402
from pptlib import raster        # noqa: E402

PAPER = u"""# Cobalt-doped nickel foam for urea oxidation

## Abstract
Urea electrolysis is limited by the sluggish kinetics of the urea oxidation reaction.
We report a cobalt-doped nickel foam electrode that lowers the onset potential by 180 mV.

## Introduction
The open question is how to keep urea oxidation fast at industrial current densities without noble metals.

## Methods
We prepared Co-Ni foam by electrodeposition at 25 mA/cm2 for 600 s.
The electrode was tested in 1 M KOH with 0.33 M urea at room temperature.

## Results
The electrode reached 10 mA/cm2 at 1.35 V versus RHE.
The Tafel slope decreased from 86 to 52 mV/dec after doping.

Figure 1. Polarization curves of Co-Ni foam and bare Ni foam in 1 M KOH with 0.33 M urea.

Table 1. Onset potential and Tafel slope of the two electrodes.

## Discussion
A 72 hour stability test retained 91 percent of the initial current density.

## Limitation
The measurement used a three-electrode cell only, so full-cell performance remains untested.
"""

TABLE = u"""electrode,onset_potential_V,tafel_mV_dec
Co-Ni foam,1.35,52
bare Ni foam,1.53,86
"""


def make_case(root):
    """A case with text, a numeric table and a real PNG, built from nothing."""
    with open(os.path.join(root, "case.json"), "w", encoding="utf-8") as handle:
        json.dump({"case_id": "selftest-01",
                   "output_contract": {"deck": "file", "evidence_map": "file",
                                       "speaker_notes": "file", "preview": "file",
                                       "status": "string"}}, handle, indent=1)
    with open(os.path.join(root, "paper.md"), "w", encoding="utf-8") as handle:
        handle.write(PAPER)
    with open(os.path.join(root, "table1.csv"), "w", encoding="utf-8") as handle:
        handle.write(TABLE)
    raster.bar_chart_png(os.path.join(root, "figure1.png"),
                         [{"label": "Co-Ni", "value": 1.35},
                          {"label": "Ni", "value": 1.53}], title="onset")
    return root


def audit(input_dir, out_dir, work_dir):
    """Independent of the writer: reopen, re-scan, re-measure.

    Output and work go *beside* the case, never inside it: a run that reads its
    own EVIDENCE_MAP.md back as source material would validate a deck against a
    description of itself.
    """
    result = compile_mod.run(input_dir, out_dir, work_dir)
    verdicts = []

    def say(name, ok, detail=""):
        verdicts.append({"check": name, "ok": bool(ok), "detail": detail})

    deck = os.path.join(out_dir, "deck.pptx")
    say("result_written", os.path.isfile(os.path.join(out_dir, "result.json")))
    say("status_success", result.get("status") == "success", str(result.get("status")))

    if not os.path.isfile(deck):
        say("deck_exists", False, "没有 deck.pptx")
        return verdicts, out_dir

    with zipfile.ZipFile(deck) as zf:
        names = zf.namelist()
        slides = sorted(n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n))
        say("deck_is_zip", "ppt/presentation.xml" in names, "%d 部件" % len(names))
        pres = zf.read("ppt/presentation.xml").decode("utf-8")
        declared = len(re.findall(r"<p:sldId ", pres))
        say("slide_count_matches", declared == len(slides),
            "presentation %d / 包内 %d" % (declared, len(slides)))
        say("no_softlink_parts", not any(n.startswith("/") for n in names))
        media = [n for n in names if n.startswith("ppt/media/")]
        say("figure_embedded", len(media) >= 1, "%d 个媒体件" % len(media))

    plan = json.load(open(os.path.join(out_dir, "SLIDE_PLAN.json"), encoding="utf-8"))
    claims = [s.get("claim") or "" for s in plan.get("slides") or []]
    say("every_slide_has_claim", all(c.strip() for c in claims),
        "%d/%d" % (sum(1 for c in claims if c.strip()), len(claims)))
    say("claims_are_distinct", len(set(claims)) == len(claims),
        "%d 个不同主张" % len(set(claims)))

    evidence = json.load(open(os.path.join(out_dir, "EVIDENCE_MAP.json"),
                              encoding="utf-8")).get("slides") or []
    locators = [(e.get("claim_source") or {}).get("locator") for e in evidence]
    say("every_slide_has_locator", len(evidence) == len(claims) and all(locators),
        "%d 条定位" % len([l for l in locators if l]))
    material = " ".join(open(os.path.join(input_dir, name), encoding="utf-8",
                             errors="replace").read()
                        for name in sorted(os.listdir(input_dir))
                        if os.path.splitext(name)[1].lower() in (".md", ".txt", ".csv",
                                                                ".tsv", ".tex"))
    flat = re.sub(r"\s+", " ", material)
    traced = 0
    for entry in evidence:
        quote = re.sub(r"\s+", " ", str((entry.get("claim_source") or {}).get("quote") or ""))
        if quote and quote[:60] in flat:
            traced += 1
    say("quotes_are_verbatim", evidence and traced == len(evidence),
        "%d/%d 原句逐字命中" % (traced, len(evidence)))

    checks = json.load(open(os.path.join(out_dir, "CHECKS.json"), encoding="utf-8"))
    failed = [c for c in checks.get("checks") or [] if not c["ok"] and c["level"] == "error"]
    say("validator_errors_zero", checks.get("total") and not failed,
        "%d/%d 项通过" % (checks.get("passed"), checks.get("total")))
    say("no_text_overflow",
        any(c["id"] == "no_text_overflow" and c["ok"] for c in checks.get("checks") or []))
    say("numbers_traceable",
        any(c["id"] == "numbers_traceable" and c["ok"] for c in checks.get("checks") or []))
    say("notes_differ_from_slide",
        any(c["id"] == "notes_not_repeating_slide" and c["ok"]
            for c in checks.get("checks") or []))

    notes = open(os.path.join(out_dir, "SPEAKER_NOTES.md"), encoding="utf-8").read()
    say("notes_cover_pages", len(re.findall(r"(?m)^##\s+\d+\.", notes)) == len(claims),
        "%d 段" % len(re.findall(r"(?m)^##\s+\d+\.", notes)))

    preview = os.path.join(out_dir, "preview.pdf")
    png = os.path.join(out_dir, "preview_slide01.png")
    have = os.path.isfile(preview) or os.path.isfile(png)
    say("preview_rendered", have, "pdf" if os.path.isfile(preview) else
        ("png" if os.path.isfile(png) else "无渲染器"))
    return verdicts, out_dir


def main(argv=None):
    parser = argparse.ArgumentParser(description="paper2deck self-check")
    parser.add_argument("--input", default="")
    parser.add_argument("--keep", action="store_true", help="保留临时案例目录")
    args = parser.parse_args(argv)

    root = args.input
    temp = ""
    if not root:
        temp = tempfile.mkdtemp(prefix="ppt-selftest-")
        root = make_case(temp)
        print("# 自检案例：%s（合成，非正式案例）" % root)
    out_dir = tempfile.mkdtemp(prefix="ppt-selftest-out-")
    work_dir = tempfile.mkdtemp(prefix="ppt-selftest-work-")
    verdicts, out_dir = audit(root, out_dir, work_dir)

    width = max(len(v["check"]) for v in verdicts) + 1
    failures = [v for v in verdicts if not v["ok"]]
    for item in verdicts:
        print("%-*s %s  %s" % (width, item["check"], "PASS" if item["ok"] else "FAIL",
                               item["detail"]))
    print("\n%d/%d PASS  output=%s" % (len(verdicts) - len(failures), len(verdicts), out_dir))
    if not args.keep:
        for path in (temp, out_dir, work_dir):
            if path:
                shutil.rmtree(path, ignore_errors=True)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
