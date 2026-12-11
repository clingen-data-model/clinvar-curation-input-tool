#!/usr/bin/env python3
"""List which manuscript figure code was written with AI help, from git history.

Every figure's custom code, and the upstream ClinVar pipeline scripts it reads,
is listed in MANIFEST below. For each file this reads `git log` at a pinned commit
and reports the commits that touched it and whether each commit message carries a
"Co-Authored-By: Claude ..." trailer, with the model names. Claude Code adds that
trailer to the commits it writes, so a trailer means the commit was AI assisted.
A commit without one was not necessarily written without AI: squash merges and
older commits may have dropped the trailer.

Rerun this when the pinned commits move (for example at the release tag for
submission), and paste the output into METHODS-AND-CODE.md.

    python3 ai_provenance.py --ingest-repo ../../../../clinvar-ingest-bq-tools
    python3 ai_provenance.py --csv output/ai_provenance.csv

Uses only the Python standard library and git.
"""

import argparse
import csv
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CURATOR_REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CURATOR_URL = "https://github.com/clingen-data-model/clinvar-curation-input-tool"
INGEST_URL = "https://github.com/clingen-data-model/clinvar-ingest-bq-tools"

# Pinned commits. Move them together, then rerun.
PINS = {
    "curator": "bfe55db8fcb303abefad66b7b9999da41d9e5f69",          # main, 2026-11-19
    "curator-fig2": "c592d2eb65b897e2ae989d1e73cdccc703795dd0",     # feat/manuscript-figure2, PR #193
    "ingest": "2b73741dc0724663669000ed22c3cf8548cae267",           # main, 2026-12-11
}

MF = "bigquery/curator/manuscript-figures/"
SHARED_CURATOR = [
    ("curator", "bigquery/curator/00-initialize-cvc-tables.sql"),
    ("curator", "Review&Submit/Generate.js"),
    ("curator", MF + "00-excluded-scvs.sql"),
]
SCVS = [
    ("ingest", "scripts/temporal-data-collection/00-setup-temporal-tables.sql"),
    ("ingest", "scripts/temporal-data-collection/09-clinvar-scvs-proc.sql"),
    ("ingest", "scripts/dataset-preparation/03-scv-summary-proc.sql"),
    ("ingest", "scripts/dataset-preparation/00-setup-translation-tables.sql"),
    ("ingest", "scripts/general/schema-table-functions-proc.sql"),
]
GENES = [
    ("ingest", "scripts/temporal-data-collection/01-clinvar-genes-proc.sql"),
    ("ingest", "scripts/temporal-data-collection/02-clinvar-single-gene-variations-proc.sql"),
    ("ingest", "scripts/dataset-preparation/04-single-gene-variation-proc.sql"),
]
RANK_GROUPS = [
    ("ingest", "scripts/temporal-data-summation/01-clinvar-sum-variation-scv-change-proc.sql"),
    ("ingest", "scripts/temporal-data-summation/02-clinvar-sum-vsp-rank-group-proc.sql"),
    ("ingest", "scripts/temporal-data-summation/03-clinvar-sum-scvs-proc.sql"),
    ("ingest", "scripts/temporal-data-summation/05-clinvar-sum-vsp-top-rank-group-change-proc.sql"),
    ("ingest", "src/bq-utils.ts"),
]

# Each figure: its own custom code, then the upstream code it depends on.
MANIFEST = {
    "Figure 1": [("curator", MF + "01-clinvar-landscape.sql"), ("curator", MF + "generate_figure1.py")] + SCVS + GENES,
    "Figure 2C": [
        ("curator-fig2", MF + "02c-review-sources.sql"), ("curator-fig2", MF + "generate_figure2.py"),
        ("curator", MF + "03ab-review-outcomes-and-reasons.sql"), ("curator", MF + "05-gdr-flags-by-domain.sql"),
    ] + SHARED_CURATOR + SCVS + RANK_GROUPS + [
        ("ingest", "scripts/temporal-data-collection/04-clinvar-variations-proc.sql"),
        ("ingest", "scripts/external-table-setup/report_gene_ext.def"),
        ("ingest", "scripts/external-table-setup/refresh-external-table-copies-proc"),
    ],
    "Figures 3A and 3B": [
        ("curator", MF + "03ab-review-outcomes-and-reasons.sql"), ("curator", MF + "generate_figure3ab.py"),
    ] + SHARED_CURATOR + SCVS,
    "Figure 3C": [
        ("curator", MF + "03-flagged-scv-by-consequence.sql"), ("curator", MF + "generate_figure3.py"),
    ] + SHARED_CURATOR,
    "Figure 4": [
        ("curator", MF + "04-conflict-resolution-outcomes.sql"), ("curator", MF + "generate_figure4.py"),
    ] + SHARED_CURATOR + SCVS,
    "Figure 5": [
        ("curator", MF + "05-gdr-flags-by-domain.sql"), ("curator", MF + "generate_figure5.py"),
    ] + SHARED_CURATOR + SCVS + GENES,
    "Figure 6": [
        ("curator", MF + "06-conflict-resolution-reasons.sql"), ("curator", MF + "generate_figure6.py"),
    ] + SHARED_CURATOR + SCVS + RANK_GROUPS + [
        ("ingest", "scripts/temporal-data-collection/06-clinvar-vcv-classifications-proc.sql"),
        ("ingest", "scripts/conflict-resolution-analysis/00-run-all-analytics.sh"),
        ("ingest", "scripts/conflict-resolution-analysis/01-get-monthly-conflicts.sql"),
        ("ingest", "scripts/conflict-resolution-analysis/02-monthly-conflict-changes.sql"),
        ("ingest", "scripts/conflict-resolution-analysis/04-monthly-conflict-scv-snapshots.sql"),
        ("ingest", "scripts/conflict-resolution-analysis/05-monthly-conflict-scv-changes.sql"),
        ("ingest", "scripts/conflict-resolution-analysis/06-resolution-modification-analytics.sql"),
    ],
}

TRAILER = re.compile(r"^Co-Authored-By:\s*(Claude[^<\n]*?)\s*(<|$)", re.IGNORECASE | re.MULTILINE)


def git(repo, *args):
    result = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed in {repo}:\n{result.stderr}")
    return result.stdout


def file_history(repo, pin, path):
    """One dict per commit that touched path at or before pin, newest first."""
    log = git(repo, "log", pin, "--format=%H%x1f%ad%x1f%s%x1f%B%x1e", "--date=short", "--", path)
    commits = []
    for record in filter(None, (r.strip() for r in log.split("\x1e"))):
        sha, date, subject, body = record.split("\x1f", 3)
        models = sorted({m.strip() for m, _ in TRAILER.findall(body)})
        commits.append({"sha": sha, "date": date, "subject": subject, "models": models})
    return commits


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ingest-repo", default=os.path.join(CURATOR_REPO, "..", "clinvar-ingest-bq-tools"),
                        help="Local clone of clinvar-ingest-bq-tools.")
    parser.add_argument("--csv", help="Also write one row per file and commit to this CSV.")
    args = parser.parse_args()

    repos = {"curator": CURATOR_REPO, "curator-fig2": CURATOR_REPO, "ingest": os.path.abspath(args.ingest_repo)}
    urls = {"curator": CURATOR_URL, "curator-fig2": CURATOR_URL, "ingest": INGEST_URL}
    rows = []
    seen = {}
    for figure, files in MANIFEST.items():
        print(f"\n### {figure}\n")
        print("| File | Commits | With a Claude trailer | Models named | Last change |")
        print("| --- | ---: | ---: | --- | --- |")
        for key, path in files:
            pin = PINS[key]
            if (key, path) not in seen:
                seen[(key, path)] = file_history(repos[key], pin, path)
            history = seen[(key, path)]
            ai = [c for c in history if c["models"]]
            models = sorted({m for c in ai for m in c["models"]})
            link = f"[{path.split('/')[-1]}]({urls[key]}/blob/{pin}/{path.replace('&', '%26')})"
            repo_name = "ingest" if key == "ingest" else "curator"
            print(f"| {link} ({repo_name}) | {len(history)} | {len(ai)} | {', '.join(models) or 'none'} | "
                  f"{history[0]['date'] if history else ''} |")
            for c in history:
                rows.append([figure, repo_name, path, pin, c["sha"], c["date"], c["subject"], "; ".join(c["models"])])
    if args.csv:
        os.makedirs(os.path.dirname(os.path.abspath(args.csv)), exist_ok=True)
        with open(args.csv, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["figure", "repo", "path", "pinned_commit", "commit", "date", "subject", "claude_models"])
            writer.writerows(rows)


if __name__ == "__main__":
    main()
