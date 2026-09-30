"""Derive DOE-X22-COMP Stage 1 rescue regions from the immutable raw result."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "X22_06_STATIC_DOE_RESULT.json"
OUTPUT = HERE / "DOE_X22_COMP_STAGE1_DERIVED.json"
CANDIDATES = [f"X{i:02d}" for i in range(6, 13)]


def derive(source: dict) -> dict:
    cells = source["per_cell"]
    conditions = sorted(cells["X05"])
    f05 = [condition for condition in conditions if not cells["X05"][condition]["passed"]]

    rescue_regions = {}
    unique_rescues = {}
    failure_rescue_rates = {}
    grouped = defaultdict(list)

    for candidate in CANDIDATES:
        region = [condition for condition in f05 if cells[candidate][condition]["passed"]]
        unique = [
            condition
            for condition in region
            if all(
                not cells[other][condition]["passed"]
                for other in CANDIDATES
                if other != candidate
            )
        ]
        rescue_regions[candidate] = region
        unique_rescues[candidate] = {"conditions": unique, "count": len(unique)}
        failure_rescue_rates[candidate] = {
            "numerator": len(region),
            "denominator": len(f05),
            "value": len(region) / len(f05) if f05 else None,
        }
        grouped[tuple(region)].append(candidate)

    equality_classes = [
        {"candidates": candidates, "rescue_region": list(region)}
        for region, candidates in sorted(grouped.items())
        if len(candidates) > 1
    ]

    killed = {
        candidate
        for candidate, decision in source["kill_rule"].items()
        if decision["exclude"]
    }
    survivors = [candidate for candidate in CANDIDATES if candidate not in killed]
    strict_unique_candidates = [
        candidate for candidate in CANDIDATES if unique_rescues[candidate]["count"] > 0
    ]

    return {
        "doe_id": "DOE-X22-COMP",
        "stage": 1,
        "source_artifact": SOURCE.name,
        "source_experiment_id": source["experiment_id"],
        "evidence_class": "DERIVED_STATIC_MECHANISM_DIAGNOSTIC",
        "F05": f05,
        "F05_count": len(f05),
        "rescue_regions_Ri": rescue_regions,
        "failure_rescue_rate_FRR": failure_rescue_rates,
        "unique_rescue_UR": unique_rescues,
        "strict_unique_rescue_candidates": strict_unique_candidates,
        "identical_rescue_region_classes": equality_classes,
        "pairwise_complementarity_7x7": source["pairwise_softmaxfree_7x7"],
        "static_survivors": survivors,
        "pattern_classification": "PARTIAL_PATTERN_D_WITH_REDUNDANCY_CLUSTER",
        "pattern_basis": {
            "pattern_D_support": "X07 and X09 have different strict unique rescue regions.",
            "pattern_A_signal": "X06, X10, X11, and X12 have identical X05 rescue regions in Stage 1.",
            "stage2_rule": "Carry every static survivor into the matched dynamic benchmark; do not select a top-four subset from static rank alone."
        },
        "interpretation": "Static formula-level rescue only; dynamic reproducibility and ensemble incremental value remain open."
    }


def main() -> None:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    OUTPUT.write_text(json.dumps(derive(source), indent=2) + "\n", encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    main()
