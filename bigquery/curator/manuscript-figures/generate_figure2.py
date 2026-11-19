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

# Each step: lane, column, heading, body, style. Columns run left to right in time.
STEPS = {
    "review": (0, 0, "1. Review", "Review variants with conflicting or likely incorrect SCVs. Mark each SCV as a flagging candidate, with a reason, or no change.", "cvc"),
    "submit": (0, 1, "2. Submit", "Send that month's flagging candidates to ClinVar.", "cvc"),
    "notify": (1, 2, "3. Notify", "Tell each submitter which of its SCVs will be flagged, and why.", "plain"),
    "respond": (2, 3, "4. Respond", "Within 60 days, update the SCV or object with evidence ClinVar accepts?", "plain"),
    "kept": (2, 4, "Not flagged", "The SCV keeps contributing to the aggregate classification.", "outcome"),
    "flagged": (1, 4, "Flagged", "Review status becomes Flagged submission. The SCV stays on the variant page but leaves the aggregate classification.", "flagged"),
    "retract": (0, 4, "Retract", "CvC can withdraw a flagging candidate at any time.", "cvc"),
}

BOX_WIDTH = 152
LANE_LABEL_WIDTH = 104
BOX_PAD = 10
BODY_LINE = 17


def box_lines(body):
    chars = int((BOX_WIDTH - 2 * BOX_PAD) / (TYPE["note"] * 0.5))
    return textwrap.wrap(body, chars)


def box_height(body):
    return BOX_PAD + TYPE["label"] + 8 + len(box_lines(body)) * BODY_LINE + BOX_PAD - 4


def arrow(points, dashed=False, label=None, label_at=None, label_anchor="start"):
    path = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(points))
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    body = [f'<path d="{path}" fill="none" stroke="{COLORS["ink_muted"]}" stroke-width="1.6"{dash} marker-end="url(#arrowhead)"/>']
    if label:
        body.append(text(label_at[0], label_at[1], label, TYPE["tick"], "bold", COLORS["ink_muted"], label_anchor))
    return body


def panel_a(title):
    columns = 5
    gap = (LAYOUT["width"] - LANE_LABEL_WIDTH - columns * BOX_WIDTH) / (columns - 1)
    col_x = [LANE_LABEL_WIDTH + c * (BOX_WIDTH + gap) for c in range(columns)]

    lane_heights = []
    for lane in range(len(LANES)):
        tallest = max(box_height(s[3]) for s in STEPS.values() if s[0] == lane)
        lane_heights.append(tallest + 2 * 16)
    lane_top = [sum(lane_heights[:i]) for i in range(len(LANES))]

    body = [
        '<defs><marker id="arrowhead" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{COLORS["ink_muted"]}"/></marker></defs>'
    ]
    for i, (name, accent) in enumerate(LANES):
        y = lane_top[i]
        if i % 2 == 0:
            body.append(rect(0, y, LAYOUT["width"], lane_heights[i], COLORS["rule_light"]))
        body.append(rect(0, y, 4, lane_heights[i], accent))
        parts = name.split("\n")
        first = y + lane_heights[i] / 2 + 5 - (len(parts) - 1) * 10
        for k, part in enumerate(parts):
            body.append(text(14, first + k * 20, part, TYPE["heading"], "bold"))

    boxes = {}
    for key, (lane, col, heading, text_body, style) in STEPS.items():
        x = col_x[col]
        h = box_height(text_body)
        y = lane_top[lane] + 16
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

    def right(key, dy=None):
        x, y, w, h = boxes[key]
        return x + w, y + (h / 2 if dy is None else dy)

    def left(key, dy=None):
        x, y, w, h = boxes[key]
        return x, y + (h / 2 if dy is None else dy)

    def top(key):
        x, y, w, h = boxes[key]
        return x + w / 2, y

    def bottom(key):
        x, y, w, h = boxes[key]
        return x + w / 2, y + h

    # Same-lane steps join at the target's middle; lane changes turn in the gap.
    def elbow(src, dst, label=None):
        (x0, y0), (x1, y1) = right(src), left(dst)
        mid = x0 + (x1 - x0) / 2
        at = (mid + 6, (y0 + y1) / 2 + 4) if label else None
        return arrow([(x0, y0), (mid, y0), (mid, y1), (x1 - 2, y1)], label=label, label_at=at)

    body += arrow([right("review"), (left("submit")[0] - 2, right("review")[1])])
    body += elbow("submit", "notify")
    body += elbow("notify", "respond")
    yes_y = right("respond")[1]
    gap_mid = (right("respond")[0] + left("kept")[0]) / 2
    body += arrow([right("respond"), (left("kept")[0] - 2, yes_y)],
                  label="Yes", label_at=(gap_mid, yes_y - 7), label_anchor="middle")
    # "No" leaves the top of the decision and rises into the ClinVar lane.
    x0, y0 = top("respond")
    fx, fy = left("flagged")
    body += arrow([(x0, y0), (x0, fy), (fx - 2, fy)],
                  label="No", label_at=(x0 + 7, y0 - 12))
    body += arrow([bottom("retract"), (top("flagged")[0], top("flagged")[1] - 2)], dashed=True)

    height = lane_top[-1] + lane_heights[-1]
    note_body, note_h = notes(height + LAYOUT["note_gap"] + 4, [
        "CvC repeats this cycle every month. A submitter can update a flagged SCV at any time, which "
        "removes the flag. The dashed arrow is an optional step.",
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
