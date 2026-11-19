#!/usr/bin/env python3
"""Generate manuscript Figures 2A and 2C.

Panel A is the flagging process as a swim-lane flowchart: who acts (CvC, ClinVar,
the submitter) and in what order, with the two ways a flagging candidate ends.
It has no data. Panel C is the number of SCVs CvC reviewed, by the source that
brought each variant into the workflow, from 02c-review-sources.sql. Panel B, a
screenshot of the Chrome extension, is not generated. Each panel is its own titled
image, drawn with the shared palette, type and sizes in figure_style.py (see
STYLE.md).

Uses only the Python standard library and the bq CLI. Writes SVG, plus PNG when
Chrome is available, and the CSV tables behind Panel C.

    python3 generate_figure2.py --out output/figure2
    python3 generate_figure2.py --input output/figure2/scv_sources_detail.csv --out output/figure2
"""

import argparse
import collections
import csv
import json
import os
import subprocess
import sys
import textwrap

from figure_style import COLORS, LAYOUT, TYPE, line, notes, rect, text, wrap_svg, write_csv, write_png

# The detail view is the most granular table; the bars are its sums.
DETAIL_QUERY = """
SELECT *
FROM `clinvar_ingest.manuscript_figure2c_detail_view`
ORDER BY source_order, sources_matched, variant_first_review_year
"""

# Bars in priority order. Every source is CvC's own review work, so the bars are
# the CvC color; Other is neutral. See STYLE.md.
SOURCES = [
    "Community requests",
    "Intralaboratory conflicts",
    "Variants on VCEP lists",
    "ClinSig outliers",
    "Discordance project genes",
    "Other",
]
SOURCE_FILL = {name: COLORS["cvc"] for name in SOURCES}
SOURCE_FILL["Other"] = COLORS["neutral"]

# What each source means, under its name in Panel C.
SOURCE_DESCRIPTIONS = {
    "Community requests": "An SCV on the variant was named in the CvC Request for Review form",
    "Intralaboratory conflicts": "One submitter's SCVs on the variant disagree: P/LP, VUS or B/LB",
    "Variants on VCEP lists": "A ClinSig outlier in a gene with an approved VCEP specification",
    "ClinSig outliers": "An SCV makes up a third or less of a medically significant conflict",
    "Discordance project genes": "A P/LP SCV in a gene whose ClinGen GDRs are all Limited or below",
    "Other": "None of the above when the variant was first reviewed",
}


# ---------------------------------------------------------------------------
# Panel A: the flagging process
# ---------------------------------------------------------------------------

LANES = [
    ("CvC\ncurators", COLORS["cvc"]),
    ("ClinVar", COLORS["neutral_dark"]),
    ("Submitter", COLORS["neutral_dark"]),
]

# Each step: lane, column, heading, body, style. Columns run roughly left to right
# in time, but steps that happen together share a column, and arrows reach any
# box through the white gutters between lanes.
STEPS = {
    "review": (0, 0, "1. Review", "Review variants with conflicting or likely incorrect SCVs. Mark each SCV as a flagging candidate, with a reason, or no change.", "cvc"),
    "submit": (0, 1, "2. Submit", "Send flagging candidates to ClinVar, typically in one batch a month.", "cvc"),
    "retract": (0, 3, "Retract", "CvC withdraws a flag it no longer supports.", "cvc"),
    "notify": (1, 1, "3. Notify", "Tell each submitter which of its SCVs will be flagged, and why.", "plain"),
    "flagged": (1, 2, "Flagged", "Review status becomes Flagged submission. The SCV stays on the variant page but leaves the aggregate classification.", "flagged"),
    "removed": (1, 3, "Flag removed", "The SCV contributes to the aggregate classification again.", "outcome"),
    "respond": (2, 1, "4. Respond", "Within 60 days, update the SCV or object with evidence ClinVar accepts?", "plain"),
    "kept": (2, 2, "Not flagged", "The SCV keeps contributing to the aggregate classification.", "outcome"),
    "update": (2, 3, "Update later", "The submitter updates the SCV at any time after it is flagged.", "plain"),
}

COLUMNS = 4
BOX_WIDTH = 190
LANE_LABEL_WIDTH = 104
LANE_PAD = 16
GUTTER = 14
BOX_PAD = 10
BODY_LINE = 17


def box_lines(body):
    chars = int((BOX_WIDTH - 2 * BOX_PAD) / (TYPE["note"] * 0.5))
    return textwrap.wrap(body, chars)


def box_height(body):
    return BOX_PAD + TYPE["label"] + 8 + len(box_lines(body)) * BODY_LINE + BOX_PAD - 4


def arrow(points, dashed=False):
    path = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(points))
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    return [f'<path d="{path}" fill="none" stroke="{COLORS["ink_muted"]}" stroke-width="1.6"{dash} marker-end="url(#arrowhead)"/>']


def panel_a(title):
    gap = (LAYOUT["width"] - LANE_LABEL_WIDTH - COLUMNS * BOX_WIDTH) / (COLUMNS - 1)
    col_x = [LANE_LABEL_WIDTH + c * (BOX_WIDTH + gap) for c in range(COLUMNS)]

    # Boxes fit their text and share a top edge, so headings line up across a lane.
    box_h = [max(box_height(s[3]) for s in STEPS.values() if s[0] == lane) for lane in range(len(LANES))]
    lane_h = [h + 2 * LANE_PAD for h in box_h]
    lane_top = [sum(lane_h[:i]) + i * GUTTER for i in range(len(LANES))]
    # The middle of the gutter below each lane, where arrows between lanes run.
    gutter_y = [lane_top[i] + lane_h[i] + GUTTER / 2 for i in range(len(LANES) - 1)]

    body = [
        '<defs><marker id="arrowhead" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{COLORS["ink_muted"]}"/></marker></defs>'
    ]
    for i, (name, accent) in enumerate(LANES):
        y = lane_top[i]
        body.append(rect(0, y, LAYOUT["width"], lane_h[i], COLORS["rule_light"]))
        body.append(rect(0, y, 4, lane_h[i], accent))
        parts = name.split("\n")
        first = y + lane_h[i] / 2 + 5 - (len(parts) - 1) * 10
        for k, part in enumerate(parts):
            body.append(text(14, first + k * 20, part, TYPE["heading"], "bold"))

    boxes = {}
    for key, (lane, col, heading, text_body, style) in STEPS.items():
        x, y, h = col_x[col], lane_top[lane] + LANE_PAD, box_height(text_body)
        boxes[key] = (x, y, BOX_WIDTH, h)
        if style == "flagged":
            fill, stroke, ink, muted = COLORS["cvc"], COLORS["cvc"], COLORS["surface"], COLORS["surface"]
        elif style == "outcome":
            fill, stroke, ink, muted = COLORS["neutral_light"], COLORS["neutral"], COLORS["ink"], COLORS["ink"]
        elif style == "cvc":
            fill, stroke, ink, muted = COLORS["surface"], COLORS["cvc"], COLORS["ink"], COLORS["ink_muted"]
        else:
            fill, stroke, ink, muted = COLORS["surface"], COLORS["neutral"], COLORS["ink"], COLORS["ink_muted"]
        body.append(rect(x, y, BOX_WIDTH, h, fill, f' rx="6" stroke="{stroke}" stroke-width="1.6"'))
        body.append(text(x + BOX_PAD, y + BOX_PAD + TYPE["label"] - 1, heading, TYPE["label"], "bold", ink))
        for j, value in enumerate(box_lines(text_body)):
            body.append(text(x + BOX_PAD, y + BOX_PAD + TYPE["label"] + 8 + (j + 1) * BODY_LINE - 4, value, TYPE["note"], fill=muted))

    def port(key, side, at=0.5):
        x, y, w, h = boxes[key]
        return {
            "left": (x, y + h * at), "right": (x + w, y + h * at),
            "top": (x + w * at, y), "bottom": (x + w * at, y + h),
        }[side]

    def label(x, y, value, anchor="middle"):
        return [text(x, y, value, TYPE["tick"], "bold", COLORS["ink_muted"], anchor)]

    # Within a lane: side to side.
    (x0, y0), (x1, _) = port("review", "right"), port("submit", "left")
    body += arrow([(x0, y0), (x1 - 2, y0)])
    (x0, y0), (x1, _) = port("respond", "right"), port("kept", "left")
    body += arrow([(x0, y0), (x1 - 2, y0)]) + label((x0 + x1) / 2, y0 - 7, "Yes")
    (x0, y0), (x1, _) = port("flagged", "right"), port("removed", "left")
    body += arrow([(x0, y0), (x1 - 2, y0)], dashed=True)

    # Between lanes in one column: straight down or up.
    for src, dst in (("submit", "notify"), ("notify", "respond"), ("retract", "removed")):
        (x0, y0), (_, y1) = port(src, "bottom"), port(dst, "top")
        body += arrow([(x0, y0), (x0, y1 - 2)])
    (x0, y0), (_, y1) = port("update", "top"), port("removed", "bottom")
    body += arrow([(x0, y0), (x0, y1 + 2)])

    # Between lanes and columns: out of the box, along the gutter, into the target.
    (x0, y0), (x1, y1) = port("respond", "top", 0.82), port("flagged", "bottom")
    g = gutter_y[1]
    body += arrow([(x0, y0), (x0, g), (x1, g), (x1, y1 + 2)])
    body += label(x0 + 8, g - 6, "No", "start")

    height = lane_top[-1] + lane_h[-1]
    note_body, note_h = notes(height + LAYOUT["note_gap"] + 4, [
        "A batch counts toward the month whose end is nearest its submission date. The dashed arrow happens "
        "only when CvC retracts the flag or the submitter updates the SCV.",
    ])
    body += note_body
    return wrap_svg(height + LAYOUT["note_gap"] + note_h, title, body)


# ---------------------------------------------------------------------------
# Panel C: sources of the SCVs CvC reviewed
# ---------------------------------------------------------------------------

def run_query():
    result = subprocess.run(
        [
            "bq", "--quiet", "--project_id=clingen-dev", "query", "--use_legacy_sql=false",
            "--format=json", "--max_rows=100000", DETAIL_QUERY,
        ],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        sys.exit(f"bq query failed:\n{result.stdout}\n{result.stderr}")
    return json.loads(result.stdout or "[]")


def fmt(n):
    return f"{n:,}"


def panel_c(totals, total_scvs, total_variants, as_of, extra_notes, title):
    value_width = 250
    bar_max = LAYOUT["width"] - value_width
    peak = max(v["scvs"] for v in totals.values()) or 1
    bar_h, heading_h, row_gap = 26, 40, 18
    body, y = [], 0
    for name in SOURCES:
        counts = totals.get(name, {"scvs": 0, "variants": 0})
        body.append(text(0, y + TYPE["heading"], name, TYPE["heading"], "bold"))
        body.append(text(0, y + TYPE["heading"] + 18, SOURCE_DESCRIPTIONS[name], TYPE["tick"], fill=COLORS["ink_muted"]))
        top = y + heading_h
        width = bar_max * counts["scvs"] / peak
        if counts["scvs"]:
            body.append(rect(0, top, max(width, 2), bar_h, SOURCE_FILL[name], ' rx="2"'))
        share = 100 * counts["scvs"] / total_scvs if total_scvs else 0
        label = f'{fmt(counts["scvs"])} SCVs ({share:.1f}%) · {fmt(counts["variants"])} variants'
        if name == "Community requests" and not counts["scvs"]:
            label = "Pending: request form not loaded yet"
        body.append(text(width + 10, top + bar_h / 2 + 5, label, TYPE["label"]))
        y = top + bar_h + row_gap
    body.append(line(0, -6, 0, y - row_gap + 4, COLORS["rule"]))

    note_lines = [
        f"Germline pathogenicity SCVs CvC reviewed in batches through {as_of}: {fmt(total_scvs)} SCVs on "
        f"{fmt(total_variants)} variants. Each variant counts once, in the first source it matched, top to "
        "bottom, at the ClinVar release of its first CvC review; all its reviewed SCVs count there.",
        "Variants on VCEP lists are ClinSig outliers too, so they come first. VCEP status and ClinGen GDRs are "
        "today's. The discordance project's retracted flags and removals (batch 129) are left out.",
    ] + extra_notes
    note_body, note_h = notes(y - row_gap + LAYOUT["note_gap"] + 14, note_lines)
    body += note_body
    return wrap_svg(y - row_gap + LAYOUT["note_gap"] + note_h, title, body)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", help="Use a saved scv_sources_detail.csv instead of querying BigQuery.")
    parser.add_argument("--out", default="output/figure2", help="Output directory.")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)

    path_a = os.path.join(args.out, "figure2A.svg")
    with open(path_a, "w", encoding="utf-8") as handle:
        handle.write(panel_a("Figure 2A. Process of submitting flagging candidates to ClinVar"))

    if args.input:
        with open(args.input, newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
    else:
        rows = run_query()
    fields = ["as_of_date", "source_order", "source", "sources_matched", "variant_first_review_year", "scvs", "variants"]
    write_csv(os.path.join(args.out, "scv_sources_detail.csv"), fields, [[r[f] for f in fields] for r in rows])

    # Variants are counted per source and year in the detail rows, and a variant
    # sits in one source and one first-review year, so the sums are exact.
    totals = collections.defaultdict(lambda: {"scvs": 0, "variants": 0})
    mixed = {"scvs": 0, "variants": 0}
    for r in rows:
        totals[r["source"]]["scvs"] += int(r["scvs"])
        totals[r["source"]]["variants"] += int(r["variants"])
        if r["source"] == "Other" and "Mixed-GDR gene" in r["sources_matched"]:
            mixed["scvs"] += int(r["scvs"])
            mixed["variants"] += int(r["variants"])
    total_scvs = sum(v["scvs"] for v in totals.values())
    total_variants = sum(v["variants"] for v in totals.values())
    as_of = rows[0]["as_of_date"] if rows else "unknown"

    write_csv(
        os.path.join(args.out, "figure2C_sources.csv"),
        ["source", "scvs", "variants", "pct_of_scvs"],
        [[s, totals[s]["scvs"], totals[s]["variants"],
          round(100 * totals[s]["scvs"] / total_scvs, 1) if total_scvs else 0] for s in SOURCES],
    )

    extra = [
        f"Other includes {fmt(mixed['scvs'])} SCVs on {fmt(mixed['variants'])} variants in genes with both an "
        "insufficient GDR and a Moderate, Strong or Definitive one, which the discordance project reviewed but "
        "which are left out of its source.",
    ]
    path_c = os.path.join(args.out, "figure2C.svg")
    with open(path_c, "w", encoding="utf-8") as handle:
        handle.write(panel_c(totals, total_scvs, total_variants, as_of, extra,
                             "Figure 2C. Sources of workflow for the CvC Project"))

    for path in (path_a, path_c):
        print(path, "and PNG" if write_png(path) else "(no Chrome, SVG only)")


if __name__ == "__main__":
    main()
