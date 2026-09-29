#!/usr/bin/env python3
"""DOE-6A (D072) - program-disjoint adaptation-budget split. Pure data
engineering, no trained models needed (the actual few-shot adaptation
training/eval is blocked on DOE-3R's frozen champions, same dependency
as DOE-4F/DOE-5G).

Partitions the 18 Near/Far-qualifying programs (from D071/G0-G1) into
a FIXED held-out evaluation pool (never touched at any budget level)
and a training pool from which B1=4/B2=8/B3=16 query-group budgets are
drawn, NESTED (B1 subset of B2 subset of B3) and program-disjoint from
the eval pool - stricter than query-group-disjoint alone (see D072's
rationale: a program's other query groups would leak its field-name-
to-domain identity if split only at the query-group level).
"""
import json
import random
from collections import defaultdict
from pathlib import Path

DOE_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/DOE_DOM22_GRAPH")
DATASET_PATH = DOE_ROOT / "01_DATASET" / "DOE5G_g17_g19_dataset.jsonl"
OUT = DOE_ROOT / "03_DESIGN" / "DOE6A_budget_split.json"

SEED = 20260930
EVAL_NEAR_PROGRAMS = 3
EVAL_FAR_PROGRAMS = 2
BUDGETS = [4, 8, 16]


def main():
    records = [json.loads(l) for l in open(DATASET_PATH, encoding="utf-8")]
    groups_by_program = defaultdict(set)
    distance_by_program = {}
    for r in records:
        groups_by_program[r["program"]].add(r["query_group_id"])
        distance_by_program[r["program"]] = r["distance"]

    near_programs = sorted(p for p, d in distance_by_program.items() if d == "NEAR")
    far_programs = sorted(p for p, d in distance_by_program.items() if d == "FAR")
    print(f"NEAR programs ({len(near_programs)}): {near_programs}")
    print(f"FAR programs ({len(far_programs)}): {far_programs}")

    eval_near = near_programs[:EVAL_NEAR_PROGRAMS]
    eval_far = far_programs[:EVAL_FAR_PROGRAMS]
    eval_programs = set(eval_near + eval_far)
    train_programs = set(near_programs + far_programs) - eval_programs

    eval_groups = sorted(g for p in eval_programs for g in groups_by_program[p])
    train_groups_by_program = {p: sorted(groups_by_program[p]) for p in train_programs}
    all_train_groups = sorted(g for groups in train_groups_by_program.values() for g in groups)

    print(f"eval programs: {sorted(eval_programs)} -> {len(eval_groups)} query groups")
    print(f"train programs: {sorted(train_programs)} -> {len(all_train_groups)} query groups available")

    # Nested draw: shuffle programs (not raw groups) so each budget
    # level pulls in whole-program increments where possible, keeping
    # a Near/Far mix similar to the overall training-pool proportion.
    rng = random.Random(SEED)
    train_near = sorted(p for p in train_programs if distance_by_program[p] == "NEAR")
    train_far = sorted(p for p in train_programs if distance_by_program[p] == "FAR")
    rng.shuffle(train_near)
    rng.shuffle(train_far)

    ordered_groups = []
    ni, fi = 0, 0
    # interleave near/far programs' groups so early budgets get both distances
    while ni < len(train_near) or fi < len(train_far):
        if ni < len(train_near):
            ordered_groups.extend(train_groups_by_program[train_near[ni]])
            ni += 1
        if fi < len(train_far):
            ordered_groups.extend(train_groups_by_program[train_far[fi]])
            fi += 1

    budgets = {}
    for b in BUDGETS:
        if b > len(ordered_groups):
            budgets[f"B{BUDGETS.index(b)+1}_n{b}"] = {"requested": b, "available": len(ordered_groups),
                                                          "applicable": False, "query_groups": ordered_groups[:]}
        else:
            budgets[f"B{BUDGETS.index(b)+1}_n{b}"] = {"requested": b, "available": len(ordered_groups),
                                                          "applicable": True, "query_groups": ordered_groups[:b]}

    out = {
        "node": "DOE-6A", "task": "PROGRAM_DISJOINT_BUDGET_SPLIT", "seed": SEED,
        "eval_pool": {"programs": sorted(eval_programs), "near_programs": eval_near, "far_programs": eval_far,
                       "query_groups": eval_groups, "n_query_groups": len(eval_groups)},
        "train_pool": {"programs": sorted(train_programs), "n_query_groups_available": len(all_train_groups),
                        "ordered_groups_for_nested_draw": ordered_groups},
        "budgets": {"B0_n0": {"requested": 0, "available": 0, "applicable": True, "query_groups": [],
                                "note": "= DOE-5G's zero-shot result, reused not re-run"},
                    **budgets},
        "nesting_verified": all(
            set(budgets[f"B{i}_n{BUDGETS[i-1]}"]["query_groups"]) <= set(budgets[f"B{i+1}_n{BUDGETS[i]}"]["query_groups"])
            for i in range(1, len(BUDGETS))
        ) if len(BUDGETS) > 1 else True,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in out.items() if k not in ("train_pool",)}, indent=2)[:3000])
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
