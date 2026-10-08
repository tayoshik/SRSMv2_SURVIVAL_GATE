#!/usr/bin/env python3
"""SG07 — T07X (WRONG_SOURCE, expanded) deterministic dataset generation + audit.

Task definition is the N26 WRONG_SOURCE corruption (make_wrong_source_negative) rendered by the
N28 renderer (render_example), i.e. exactly the H-DOM22 T07 task at the baseline DOE-4F
rendering NEAR/SHORT/CLEAN. Inputs are ONLY: the frozen N26 blob (9a96d46a...), the frozen
N28 blob (2141d671...), and FACT_GRAPH/N09_symbol_copybook_resolution.json (tracked).

Modes:
  fidelity  re-render every existing held-out WRONG_SOURCE pair and check byte equality with
            the frozen N28 rendered_input and the DOE-4F NEAR/SHORT/CLEAN texts (no new data)
  generate  build SG07_T07X_DATASET.jsonl + SG07_T07X_AUDIT.json (preregistered rule, see
            SG07_T07X_PREREG.md); exits 3 (BLOCK_RUN) on any material leakage finding
"""
from __future__ import annotations

import hashlib
import json
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DAG = HERE.parents[1]
CBS = HERE.parents[2]
sys.path.insert(0, str(CBS / "11_tools"))
import n28_render_corpus_inputs as R  # noqa: E402
from n28_render_corpus_inputs import build_paragraph_cache, render_example  # noqa: E402

# the renderer hard-codes the PRIMARY tree's source path; bind it to the isolated worktree copy
SRC_BASE = CBS / "01_cobol_original" / "cobol-banking-system-main"
R.BASE = SRC_BASE


def source_sha256():
    h = hashlib.sha256()
    for f in sorted((SRC_BASE / "src").iterdir()):
        h.update(f.name.encode() + b"|" + f.read_bytes())
    return h.hexdigest()

N26_BLOB = "9a96d46a4fd3c0fe3ec8e109950eab36659008cd"
N28_BLOB = "2141d671da27ecfa4823a069e093c292dcca05c0"
N09 = DAG / "FACT_GRAPH" / "N09_symbol_copybook_resolution.json"
DOE4F = DAG / "DOE_DOM22_FACTORIAL" / "01_DATASET" / "DOE4F_stage1_dataset.jsonl"
MAX_LEN = 1500
GEN_SEED = "SG07-T07X-20261008"
SPLITS = ("test", "validation")
OUT = HERE / "SG07_T07X_DATASET.jsonl"
AUDIT = HERE / "SG07_T07X_AUDIT.json"


def blob(h):
    out = subprocess.run(["git", "-C", str(HERE), "cat-file", "blob", h], capture_output=True, check=True).stdout
    return [json.loads(l) for l in out.decode("utf-8").splitlines() if l.strip()], hashlib.sha256(out).hexdigest()


def fields_by_program(n09):
    """Identical to N26 fields_by_program_lookup()."""
    return {p["program"]: [f["name"] for f in p["working_storage_fields"] + p.get("linkage_section_fields", [])]
            for p in n09["per_program"]}


def make_negative(pos, fields, rng):
    """N26 make_wrong_source_negative / _make_negative_base, with a per-unit deterministic rng."""
    pool = [f for f in fields.get(pos["source_path"], []) if f != pos["source_operand"]]
    if not pool:
        return None
    neg = dict(pos)
    neg.update(example_id=f"SG07X-{pos['example_id']}", reference_origin="CLAUDE_CODE_AUTHORED",
               reference_status="MECHANICAL_CORRUPTION_OF_VERIFIED", decision="CORRECT", candidate_validity="INVALID",
               error_type="WRONG_SOURCE", corrupted_from_example_id=pos["example_id"],
               candidate_source_operand=rng.choice(pool), source_operand=pos["source_operand"])
    return neg


def load():
    n26, n26_sha = blob(N26_BLOB)
    n28, n28_sha = blob(N28_BLOB)
    n09 = json.load(open(N09, encoding="utf-8"))
    para_text, field_by_name = build_paragraph_cache(n09)
    return n26, n26_sha, n28, n28_sha, n09, para_text, field_by_name


def fidelity():
    n26, _, n28, _, _, para_text, field_by_name = load()
    by26 = {r["example_id"]: r for r in n26}
    r28 = {r["example_id"]: r["rendered_input"] for r in n28}
    doe = {(r["positive_id"], r["negative_id"]): r for r in map(json.loads, open(DOE4F, encoding="utf-8"))
           if r["family"] == "WRONG_SOURCE" and (r["position"], r["length"], r["interference"]) == ("NEAR", "SHORT", "CLEAN")}
    res = []
    for neg in (r for r in n26 if r.get("error_type") == "WRONG_SOURCE" and r["split"] in SPLITS):
        pos = by26[neg["corrupted_from_example_id"]]
        tp, tn = render_example(pos, para_text, field_by_name), render_example(neg, para_text, field_by_name)
        d = doe.get((pos["example_id"], neg["example_id"]))
        res.append({"split": neg["split"], "pos": pos["example_id"], "neg": neg["example_id"],
                    "pos_eq_N28": tp == r28.get(pos["example_id"]), "neg_eq_N28": tn == r28.get(neg["example_id"]),
                    "eq_DOE4F_NEAR_SHORT_CLEAN": None if d is None else (tp == d["positive_rendered_input"]
                                                                          and tn == d["negative_rendered_input"])})
    ok = all(r["pos_eq_N28"] and r["neg_eq_N28"] and r["eq_DOE4F_NEAR_SHORT_CLEAN"] in (True, None) for r in res)
    return ok, res


def generate():
    n26, n26_sha, n28, n28_sha, n09, para_text, field_by_name = load()
    fields = fields_by_program(n09)
    by26 = {r["example_id"]: r for r in n26}
    existing = {r["corrupted_from_example_id"]: r for r in n26 if r.get("error_type") == "WRONG_SOURCE"}
    train28 = [r for r in n28 if r["split"] == "train"]
    train_programs = {r["source_path"] for r in train28}
    train_texts = {r["rendered_input"] for r in train28}
    all_pos_texts = {r["rendered_input"] for r in n28 if r["decision"] == "ACCEPT"}
    units, excluded, seen_pos_text = [], [], set()
    eligible = sorted((r for r in n26 if r["split"] in SPLITS and r["decision"] == "ACCEPT" and r.get("source_operand")
                       and r.get("source_path")), key=lambda r: (r["split"], r["example_id"]))
    for pos in eligible:
        tp = render_example(pos, para_text, field_by_name)
        if len(tp) > MAX_LEN:
            excluded.append({"pos": pos["example_id"], "reason": "positive exceeds MAX_LEN"})
            continue
        if pos["example_id"] in existing:
            neg, origin = existing[pos["example_id"]], "N26_EXISTING"
        else:
            neg, origin = make_negative(pos, fields, random.Random(f"{GEN_SEED}|{pos['example_id']}")), "SG07_GENERATED"
        if neg is None:
            excluded.append({"pos": pos["example_id"], "reason": "empty substitute pool"})
            continue
        tn = render_example(neg, para_text, field_by_name)
        reason = None
        if len(tn) > MAX_LEN:
            reason = "negative exceeds MAX_LEN"
        elif tn == tp:
            reason = "rendering does not differ"
        elif tp in seen_pos_text:
            reason = "duplicate positive text (earlier unit kept)"
        elif tn in all_pos_texts:
            reason = "negative text equals a positive text in the corpus (label conflict)"
        if reason:
            excluded.append({"pos": pos["example_id"], "reason": reason})
            continue
        seen_pos_text.add(tp)
        units.append({"unit_id": f"T07X-{pos['example_id']}", "split": pos["split"], "program": pos["source_path"],
                      "paragraph": pos["paragraph"], "construct_family": pos["construct_family"],
                      "positive_id": pos["example_id"], "negative_id": neg["example_id"], "negative_origin": origin,
                      "source_operand": pos["source_operand"], "candidate_source_operand": neg["candidate_source_operand"],
                      "target_operand": pos["target_operand"],
                      "positive_rendered_input": tp, "negative_rendered_input": tn})
    # leakage audit (material findings -> BLOCK_RUN)
    texts = [u["positive_rendered_input"] for u in units] + [u["negative_rendered_input"] for u in units]
    checks = {
        "program_disjoint_from_train": not ({u["program"] for u in units} & train_programs),
        "no_text_in_train_split": not (set(texts) & train_texts),
        "single_mutation_wrong_source": all(u["candidate_source_operand"] != u["source_operand"] for u in units),
        "negative_never_equals_any_corpus_positive": all(u["negative_rendered_input"] not in all_pos_texts for u in units),
        "no_duplicate_positive_text": len({u["positive_rendered_input"] for u in units}) == len(units),
        "no_duplicate_negative_text": len({u["negative_rendered_input"] for u in units}) == len(units),
        "all_within_max_len": all(len(t) <= MAX_LEN for t in texts),
        "splits_program_disjoint": not ({u["program"] for u in units if u["split"] == "test"}
                                        & {u["program"] for u in units if u["split"] == "validation"}),
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        for u in units:
            f.write(json.dumps(u) + "\n")
    audit = {"artifact": "SG07_T07X_AUDIT", "inputs": {"n26_sha256": n26_sha, "n28_sha256": n28_sha,
             "n09_sha256": hashlib.sha256(N09.read_bytes()).hexdigest(), "cobol_src_sha256": source_sha256(),
             "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
             "generation_seed": GEN_SEED, "eligible_positives": len(eligible),
             "units": {s: len([u for u in units if u["split"] == s]) for s in SPLITS},
             "units_by_program": dict(Counter(f'{u["split"]}/{u["program"]}' for u in units).most_common()),
             "negative_origin": dict(Counter(u["negative_origin"] for u in units)),
             "excluded": excluded, "excluded_reasons": dict(Counter(e["reason"] for e in excluded)),
             "leakage_checks": checks, "verdict": "READY" if all(checks.values()) else "BLOCK_RUN",
             "dataset_sha256": hashlib.sha256(OUT.read_bytes()).hexdigest()}
    AUDIT.write_text(json.dumps(audit, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: audit[k] for k in ("units", "units_by_program", "negative_origin", "excluded_reasons",
                                            "leakage_checks", "verdict")}, indent=1))
    return 0 if audit["verdict"] == "READY" else 3


if __name__ == "__main__":
    if sys.argv[1] == "fidelity":
        ok, res = fidelity()
        print(json.dumps({"fidelity_ok": ok, "pairs": res}, indent=1))
        sys.exit(0 if ok else 2)
    sys.exit(generate())
