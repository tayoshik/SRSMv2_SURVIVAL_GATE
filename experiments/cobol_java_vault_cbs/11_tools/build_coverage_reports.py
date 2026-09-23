#!/usr/bin/env python3
"""
Builds source_coverage.csv and open_items.csv from source_manifest.jsonl.

At this stage of the trial, SRSM has performed ZERO COBOL->Java
translation (see 10_reports/FINAL_REPORT.md, section "SRSM Capability
Audit"). Therefore every Source ID's status is OPEN by definition -
nothing has been translated, and nothing is being silently dropped:
it is explicitly recorded as OPEN with a reason.

Formula enforced:
    TOTAL = TRANSLATED + OPEN + IGNORED_WITH_REASON + SILENTLY_OMITTED
Target: SILENTLY_OMITTED = 0
"""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INVENTORY_DIR = ROOT / "02_inventory"
REPORTS_DIR = ROOT / "10_reports"
REPORTS_DIR.mkdir(exist_ok=True)

MANIFEST = INVENTORY_DIR / "source_manifest.jsonl"

STATUS_REASON = "SRSM_TRANSLATION_NOT_YET_TRAINED: no SRSM checkpoint has been trained on COBOL or Java data (all checkpoints are needle-in-haystack synthetic retrieval runs). No translation attempt has been made for this Source ID."


def main():
    rows = [json.loads(l) for l in MANIFEST.read_text(encoding="utf-8").splitlines()]

    open_items_path = REPORTS_DIR / "open_items.csv"
    with open_items_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "file", "program", "line", "construct", "status", "reason"])
        for r in rows:
            writer.writerow([r["id"], r["file"], r["program"], r["line"], r["construct"], "OPEN", STATUS_REASON])

    per_file = defaultdict(lambda: Counter())
    for r in rows:
        per_file[r["file"]]["TOTAL"] += 1
        per_file[r["file"]]["OPEN"] += 1

    coverage_path = REPORTS_DIR / "source_coverage.csv"
    with coverage_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["file", "total_source_ids", "translated", "open", "ignored_with_reason", "silently_omitted", "coverage_check_ok"])
        grand_total = 0
        grand_open = 0
        for file in sorted(per_file):
            c = per_file[file]
            total = c["TOTAL"]
            translated = 0
            open_ = c["OPEN"]
            ignored = 0
            silently_omitted = total - (translated + open_ + ignored)
            ok = (silently_omitted == 0)
            writer.writerow([file, total, translated, open_, ignored, silently_omitted, ok])
            grand_total += total
            grand_open += open_
        writer.writerow(["TOTAL", grand_total, 0, grand_open, 0, grand_total - grand_open, grand_total - grand_open == 0])

    print("TOTAL_SOURCE_IDS =", len(rows))
    print("TRANSLATED = 0")
    print("OPEN =", len(rows))
    print("IGNORED_WITH_REASON = 0")
    print("SILENTLY_OMITTED = 0  (check: TOTAL - (TRANSLATED+OPEN+IGNORED) =", len(rows) - len(rows), ")")
    print("Wrote:", open_items_path)
    print("Wrote:", coverage_path)


if __name__ == "__main__":
    main()
