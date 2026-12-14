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
from pptlib import ooxml, raster  # noqa: E402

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


def make_template_case(root, starting_deck):
    """A template-adaptation case: a real template package + a starting deck.

    The template is generated with a deliberately different theme (Georgia /
    Source Han Serif) and then handed over as the target.  If the delivered deck
    still says Georgia and its slides resolve to these layout parts, the theme
    was inherited rather than approximated.
    """
    os.makedirs(root, exist_ok=True)
    template = os.path.join(root, "venue-template.pptx")
    ooxml.Deck(title="Venue template").write(template)
    tmp = template + ".tmp"
    with zipfile.ZipFile(template) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
        for name in src.namelist():
            data = src.read(name)
            if name == "ppt/theme/theme1.xml":
                text = data.decode("utf-8")
                text = text.replace('typeface="Arial"', 'typeface="Georgia"')
                text = text.replace('typeface="Microsoft YaHei"', 'typeface="Source Han Serif SC"')
                data = text.encode("utf-8")
            dst.writestr(name, data)
    os.replace(tmp, template)
    shutil.copy(starting_deck, os.path.join(root, "starting-deck.pptx"))
    with open(os.path.join(root, "case.json"), "w", encoding="utf-8") as handle:
        json.dump({"case_id": "selftest-tpl", "max_slides": 12,
                   "output_contract": {"deck": "file", "template_map": "file",
                                       "page_audit": "file", "evidence_map": "file",
                                       "speaker_notes": "file", "preview": "file",
                                       "status": "string"}}, handle, indent=1)
    return template


def audit_template(root, starting_deck, out_dir, work_dir):
    """Re-open a deck that was filled into someone else's template."""
    template = make_template_case(root, starting_deck)
    result = compile_mod.run(root, out_dir, work_dir)
    verdicts = []

    def say(name, ok, detail=""):
        verdicts.append({"check": name, "ok": bool(ok), "detail": detail})

    say("tpl_result_written", os.path.isfile(os.path.join(out_dir, "result.json")))
    say("tpl_status_success", result.get("status") == "success", str(result.get("status")))
    deck = os.path.join(out_dir, "deck.pptx")
    if not os.path.isfile(deck):
        say("tpl_deck_exists", False, "没有 deck.pptx")
        return verdicts

    with zipfile.ZipFile(deck) as zf, zipfile.ZipFile(template) as src:
        parts = zf.namelist()
        same = [n for n in src.namelist()
                if n.startswith(("ppt/slideMasters/", "ppt/slideLayouts/", "ppt/theme/"))
                and (n not in parts or zf.read(n) != src.read(n))]
        say("tpl_parts_byte_identical", not same,
            "%d 个模板部件中有 %d 个被改写" % (len(src.namelist()), len(same)))
        slides = sorted(n for n in parts if re.match(r"ppt/slides/slide\d+\.xml$", n))
        layouts = set()
        for index in range(1, len(slides) + 1):
            rels = zf.read("ppt/slides/_rels/slide%d.xml.rels" % index).decode("utf-8")
            hit = re.search(r"Target=\"\.\./slideLayouts/(slideLayout\d+\.xml)\"", rels)
            if hit:
                layouts.add(hit.group(1))
        template_layouts = {n.split("/")[-1] for n in src.namelist()
                            if n.startswith("ppt/slideLayouts/slideLayout")}
        say("tpl_layouts_resolve", layouts and layouts <= template_layouts,
            "%d 个版式，全部属于模板" % len(layouts))
        theme = zf.read("ppt/theme/theme1.xml").decode("utf-8")
        say("tpl_theme_inherited", "Georgia" in theme and "Source Han Serif SC" in theme)
        pinned = 0
        runs = 0
        for index in range(1, len(slides) + 1):
            xml = zf.read("ppt/slides/slide%d.xml" % index).decode("utf-8")
            runs += xml.count("<a:rPr")
            pinned += len(re.findall(r"<a:rPr[^>]*>\s*<a:solidFill>.*?<a:latin", xml, re.S))
        say("tpl_runs_do_not_pin_fonts", pinned == 0, "%d 个 run，%d 个写死字体" % (runs, pinned))

    checks = json.load(open(os.path.join(out_dir, "CHECKS.json"), encoding="utf-8"))
    failed = [c for c in checks.get("checks") or [] if not c["ok"] and c["level"] == "error"]
    say("tpl_no_blocking_checks", checks.get("total") and not failed,
        "%d/%d 项通过%s" % (checks.get("passed"), checks.get("total"),
                           "" if not failed else " 失败：%s" % [c["id"] for c in failed][:4]))
    audit = json.load(open(os.path.join(out_dir, "PAGE_AUDIT.json"), encoding="utf-8"))
    pages = audit.get("pages") or []
    say("tpl_page_audit_covers_all", len(pages) >= 1 and all(p.get("layout") for p in pages),
        "%d 页，逐页有版式" % len(pages))
    result = json.load(open(os.path.join(out_dir, "result.json"), encoding="utf-8"))
    say("tpl_result_names_template",
        (result.get("template_application") or {}).get("mode") == "supplied",
        (result.get("template_application") or {}).get("copied_parts"))
    return verdicts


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

    # second case: the same material, but delivered into somebody else's template
    tpl_root = tempfile.mkdtemp(prefix="ppt-selftest-tpl-")
    tpl_out = tempfile.mkdtemp(prefix="ppt-selftest-tpl-out-")
    tpl_work = tempfile.mkdtemp(prefix="ppt-selftest-tpl-work-")
    try:
        verdicts.extend(audit_template(tpl_root, os.path.join(out_dir, "deck.pptx"),
                                       tpl_out, tpl_work))
    except Exception as error:
        verdicts.append({"check": "tpl_pipeline_ran", "ok": False,
                         "detail": "%s: %s" % (type(error).__name__, str(error)[:120])})

    width = max(len(v["check"]) for v in verdicts) + 1
    failures = [v for v in verdicts if not v["ok"]]
    for item in verdicts:
        print("%-*s %s  %s" % (width, item["check"], "PASS" if item["ok"] else "FAIL",
                               item["detail"]))
    print("\n%d/%d PASS  output=%s" % (len(verdicts) - len(failures), len(verdicts), out_dir))
    if not args.keep:
        for path in (temp, out_dir, work_dir, tpl_root, tpl_out, tpl_work):
            if path:
                shutil.rmtree(path, ignore_errors=True)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
