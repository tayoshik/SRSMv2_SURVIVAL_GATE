#!/usr/bin/env python3
"""SG08 T06X (SAME_PARENT_WRONG_TARGET) / SG09 T10X (WRONG_OPCODE) deterministic dataset
generation + audit. Same inputs, renderer binding, exclusions and leakage audit as SG07
(sg07_t07x_dataset); only the corruption rule differs:

T06X: N26 make_wrong_target_negative restricted to the D043/DOE-4F SAME_PARENT admission
      (candidate target has the same N09 parent and the same pic_category as the true target),
      i.e. uniform over that admissible pool. An existing N26 WRONG_TARGET corruption of the
      positive is reused only if it satisfies the same-parent admission.
T10X: N26 make_wrong_opcode_negative (a different opcode of ARITHMETIC_OPCODE_FAMILY).
      An existing N26 WRONG_OPCODE corruption of the positive is reused.

Usage: python sg08_sg09_dataset.py fidelity|generate T06X|T10X
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

import sg07_t07x_dataset as g

HERE = Path(__file__).resolve().parent
ARITH = ["DECIMAL_ADD", "DECIMAL_SUBTRACT", "DECIMAL_MULTIPLY", "DECIMAL_DIVIDE"]   # N26 ARITHMETIC_OPCODE_FAMILY
SPEC = {"T06X": {"error_type": "WRONG_TARGET", "seed": "SG08-T06X-20261008", "field": "candidate_target_operand"},
        "T10X": {"error_type": "WRONG_OPCODE", "seed": "SG09-T10X-20261008", "field": "candidate_operation"}}


def pic_category(field):
    """Verbatim copy of n29_d043_hard_pair_corpus.pic_category (that module imports torch)."""
    if field is None:
        return None
    if field.get("pic") is None:
        return "GROUP"
    kind = field["pic"]["kind"]
    if kind == "DECIMAL":
        return f"DECIMAL_{'SIGNED' if field['pic'].get('signed') else 'UNSIGNED'}"
    return "STRING"


def same_parent_pool(pos, field_by_name):
    fields = field_by_name.get(pos.get("source_path"), {})
    tf = fields.get(pos.get("target_operand"))
    if tf is None:
        return []
    return sorted(n for n, f in fields.items() if n != pos["target_operand"] and f.get("parent") == tf.get("parent")
                  and pic_category(f) == pic_category(tf))


def eligible(axis, pos, field_by_name):
    if pos["decision"] != "ACCEPT" or not pos.get("source_path"):
        return False
    if axis == "T06X":
        return bool(pos.get("target_operand")) and bool(same_parent_pool(pos, field_by_name))
    return pos.get("operation") in ARITH


def make_negative(axis, pos, field_by_name, rng):
    neg = dict(pos)
    neg.update(example_id=f"{axis}-{pos['example_id']}", reference_origin="CLAUDE_CODE_AUTHORED",
               reference_status="MECHANICAL_CORRUPTION_OF_VERIFIED", decision="CORRECT", candidate_validity="INVALID",
               corrupted_from_example_id=pos["example_id"], error_type=SPEC[axis]["error_type"])
    if axis == "T06X":
        neg["candidate_target_operand"] = rng.choice(same_parent_pool(pos, field_by_name))
        neg["target_operand"] = pos["target_operand"]
    else:
        neg["candidate_operation"] = rng.choice([o for o in ARITH if o != pos["operation"]])
        neg["operation"] = pos["operation"]
    return neg


def reusable(axis, neg, pos, field_by_name):
    if axis == "T06X":
        return neg.get("candidate_target_operand") in same_parent_pool(pos, field_by_name)
    return neg.get("candidate_operation") in ARITH and neg.get("candidate_operation") != pos.get("operation")


def fidelity(axis):
    n26, _, n28, _, _, para, fbn = g.load()
    by26 = {r["example_id"]: r for r in n26}
    r28 = {r["example_id"]: r["rendered_input"] for r in n28}
    res = []
    for neg in (r for r in n26 if r.get("error_type") == SPEC[axis]["error_type"] and r["split"] in g.SPLITS):
        pos = by26[neg["corrupted_from_example_id"]]
        res.append({"pos": pos["example_id"], "neg": neg["example_id"],
                    "pos_eq_N28": g.render_example(pos, para, fbn) == r28.get(pos["example_id"]),
                    "neg_eq_N28": g.render_example(neg, para, fbn) == r28.get(neg["example_id"])})
    return all(r["pos_eq_N28"] and r["neg_eq_N28"] for r in res), res


def generate(axis):
    n26, n26_sha, n28, n28_sha, n09, para, fbn = g.load()
    existing = {}
    for r in n26:
        if r.get("error_type") == SPEC[axis]["error_type"]:
            existing.setdefault(r["corrupted_from_example_id"], r)
    train28 = [r for r in n28 if r["split"] == "train"]
    train_programs = {r["source_path"] for r in train28}
    train_texts = {r["rendered_input"] for r in train28}
    all_pos_texts = {r["rendered_input"] for r in n28 if r["decision"] == "ACCEPT"}
    units, excluded, seen = [], [], set()
    cands = sorted((r for r in n26 if r["split"] in g.SPLITS and eligible(axis, r, fbn)),
                   key=lambda r: (r["split"], r["example_id"]))
    for pos in cands:
        tp = g.render_example(pos, para, fbn)
        if len(tp) > g.MAX_LEN:
            excluded.append({"pos": pos["example_id"], "reason": "positive exceeds MAX_LEN"})
            continue
        ex = existing.get(pos["example_id"])
        if ex is not None and reusable(axis, ex, pos, fbn):
            neg, origin = ex, "N26_EXISTING"
        else:
            neg, origin = make_negative(axis, pos, fbn, random.Random(f"{SPEC[axis]['seed']}|{pos['example_id']}")), \
                f"{axis}_GENERATED"
        tn = g.render_example(neg, para, fbn)
        reason = None
        if len(tn) > g.MAX_LEN:
            reason = "negative exceeds MAX_LEN"
        elif tn == tp:
            reason = "rendering does not differ"
        elif tp in seen:
            reason = "duplicate positive text (earlier unit kept)"
        elif tn in all_pos_texts:
            reason = "negative text equals a positive text in the corpus (label conflict)"
        if reason:
            excluded.append({"pos": pos["example_id"], "reason": reason})
            continue
        seen.add(tp)
        units.append({"unit_id": f"{axis}-{pos['example_id']}", "split": pos["split"], "program": pos["source_path"],
                      "paragraph": pos["paragraph"], "construct_family": pos["construct_family"],
                      "positive_id": pos["example_id"], "negative_id": neg["example_id"], "negative_origin": origin,
                      "mutated_field": SPEC[axis]["field"], "original": pos.get("target_operand") if axis == "T06X"
                      else pos.get("operation"), "candidate": neg[SPEC[axis]["field"]],
                      "positive_rendered_input": tp, "negative_rendered_input": tn})
    texts = [u["positive_rendered_input"] for u in units] + [u["negative_rendered_input"] for u in units]
    checks = {
        "program_disjoint_from_train": not ({u["program"] for u in units} & train_programs),
        "no_text_in_train_split": not (set(texts) & train_texts),
        "single_mutation": all(u["candidate"] != u["original"] for u in units),
        "negative_never_equals_any_corpus_positive": all(u["negative_rendered_input"] not in all_pos_texts for u in units),
        "no_duplicate_positive_text": len({u["positive_rendered_input"] for u in units}) == len(units),
        "no_duplicate_negative_text": len({u["negative_rendered_input"] for u in units}) == len(units),
        "all_within_max_len": all(len(t) <= g.MAX_LEN for t in texts),
        "splits_program_disjoint": not ({u["program"] for u in units if u["split"] == "test"}
                                        & {u["program"] for u in units if u["split"] == "validation"}),
    }
    out = HERE / f"SG_{axis}_DATASET.jsonl"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for u in units:
            f.write(json.dumps(u) + "\n")
    audit = {"artifact": f"SG_{axis}_AUDIT", "axis": axis, "inputs": {"n26_sha256": n26_sha, "n28_sha256": n28_sha,
             "n09_sha256": hashlib.sha256(g.N09.read_bytes()).hexdigest(), "cobol_src_sha256": g.source_sha256(),
             "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
             "generation_seed": SPEC[axis]["seed"], "eligible_positives": len(cands),
             "units": {s: len([u for u in units if u["split"] == s]) for s in g.SPLITS},
             "units_by_program": dict(Counter(f'{u["split"]}/{u["program"]}' for u in units).most_common()),
             "negative_origin": dict(Counter(u["negative_origin"] for u in units)),
             "excluded": excluded, "excluded_reasons": dict(Counter(e["reason"] for e in excluded)),
             "leakage_checks": checks, "verdict": "READY" if all(checks.values()) else "BLOCK_RUN",
             "dataset_sha256": hashlib.sha256(out.read_bytes()).hexdigest()}
    (HERE / f"SG_{axis}_AUDIT.json").write_text(json.dumps(audit, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: audit[k] for k in ("units", "units_by_program", "negative_origin", "excluded_reasons",
                                            "leakage_checks", "verdict")}, indent=1))
    return 0 if audit["verdict"] == "READY" else 3


if __name__ == "__main__":
    mode, axis = sys.argv[1], sys.argv[2]
    if mode == "fidelity":
        ok, res = fidelity(axis)
        print(json.dumps({"axis": axis, "fidelity_ok": ok, "n": len(res), "pairs": res}, indent=1))
        sys.exit(0 if ok else 2)
    sys.exit(generate(axis))
