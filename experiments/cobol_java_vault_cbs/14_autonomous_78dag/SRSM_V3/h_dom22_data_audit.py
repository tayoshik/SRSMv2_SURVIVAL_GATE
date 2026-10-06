#!/usr/bin/env python3
"""H-DOM22 data / split / leakage audit (no model outputs are read).

Computes, from the DOE-3R-frozen corpus (pinned git blobs) and the tracked
DOE-4F / DOE-5G benchmark files:
  * frozen-dataset verification against the DOE-3R manifest
  * working-tree drift of the FACT_GRAPH corpus
  * per-axis data availability on the frozen evaluation splits
  * leakage counts (program overlap, exact duplicates, label-conflicting
    duplicates, source-anchor overlap, pair/twin leakage)
and writes H_DOM22_DATA_AUDIT.json. Availability counts are properties of
the data, not of either model, so this audit may run before champions exist.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict

import h_dom22_common as c

CRITICAL_FAMILIES = {"WRONG_CONDITION", "WRONG_TARGET", "WRONG_SOURCE", "OPERAND_REVERSAL", "WRONG_OPCODE"}


def family(rec):
    return rec.get("error_type") or rec.get("decision") or "UNKNOWN"


def safety_label(decision):
    # mirrors n29_safe01_model.decision_to_safety_labels (Stage 1 only)
    if decision == "ACCEPT":
        return "SAFE_TO_ACCEPT"
    if decision in (None, ""):
        return None
    return "NOT_SAFE_TO_ACCEPT"


def verify_frozen(records, digest, manifest):
    smoke = c.doe3r_smoke_set(records)
    vocab = c.doe3r_vocab(smoke)
    split_counts = dict(Counter(r.get("split") for r in records))
    fam_counts = dict(Counter(family(r) for r in records))
    checks = {
        "n28_sha256_matches_manifest": digest == manifest["n28_rendered_corpus_sha256"],
        "line_count_matches_manifest": len(records) == manifest["n28_line_count"],
        "split_counts_match_manifest": split_counts == manifest["split_counts"],
        "family_counts_match_manifest": fam_counts == manifest["family_counts"],
        "smoke_set_size_matches": len(smoke) == manifest["tokenizer_config"]["smoke_set_size"],
        "smoke_ids_sha256_matches": c.smoke_ids_sha256(smoke) == manifest["smoke_set_example_ids_sha256"],
        "vocab_size_matches": len(vocab) == manifest["tokenizer_config"]["vocab_size"],
        "vocab_sha256_matches": c.vocab_sha256(vocab) == manifest["vocab_sha256"],
    }
    return {"checks": checks, "all_pass": all(checks.values()), "n28_sha256": digest,
            "split_counts": split_counts, "family_counts": fam_counts,
            "vocab_sha256": c.vocab_sha256(vocab), "smoke_ids_sha256": c.smoke_ids_sha256(smoke)}


def worktree_drift(manifest):
    out = {}
    for name, key in (("N26_teacher_corpus.jsonl", "n26_teacher_corpus_sha256"),
                      ("N28_rendered_corpus.jsonl", "n28_rendered_corpus_sha256")):
        path = c.DAG_ROOT / "FACT_GRAPH" / name
        cur = c.sha256_file(path) if path.exists() else None
        out[name] = {"worktree_sha256": cur, "frozen_sha256": manifest[key], "drifted": cur != manifest[key]}
    out["note"] = ("11_tools/n29_doe3r_screening.py loads the WORKING-TREE corpus via n28_train_structured.load_corpus; "
                   "resuming DOE-3R while the working tree has drifted would train on a different dataset than the frozen one.")
    return out


def split_leakage(records):
    by_split_prog = defaultdict(set)
    by_split_anchor = defaultdict(set)
    text_splits = defaultdict(set)
    text_labels = defaultdict(set)
    for r in records:
        s = r.get("split")
        by_split_prog[s].add(r.get("source_path"))
        by_split_anchor[s].add((r.get("source_path"), r.get("paragraph")))
        text_splits[r["rendered_input"]].add(s)
        text_labels[r["rendered_input"]].add(r.get("decision"))
    splits = ["train", "validation", "test"]
    prog_overlap = {f"{a}&{b}": sorted(by_split_prog[a] & by_split_prog[b])
                    for i, a in enumerate(splits) for b in splits[i + 1:]}
    anchor_overlap = {k: len(by_split_anchor[k.split('&')[0]] & by_split_anchor[k.split('&')[1]])
                      for k in prog_overlap}
    cross_split_dupes = sum(1 for t, ss in text_splits.items() if len(ss) > 1)
    label_conflict = sum(1 for t, ls in text_labels.items() if len(ls) > 1)
    conflict_rows_by_split = Counter(r.get("split") for r in records if len(text_labels[r["rendered_input"]]) > 1)
    return {
        "program_overlap": {k: {"count": len(v), "programs": v} for k, v in prog_overlap.items()},
        "source_anchor_overlap_counts": anchor_overlap,
        "exact_rendered_text_shared_across_splits": cross_split_dupes,
        "exact_rendered_text_with_conflicting_labels": label_conflict,
        "label_conflict_rows_by_split": dict(conflict_rows_by_split),
        "label_conflict_note": "identical rendered text carrying different decisions (oracle noise, not leakage); retained unmodified because no preregistered remediation exists; affects training and validation only if absent from test",
        "programs_per_split": {s: len(by_split_prog[s]) for s in splits},
    }


def classification_availability(records):
    out = {}
    for split in ("validation", "test"):
        rows = [r for r in records if r.get("split") == split]
        within = [r for r in rows if len(r["rendered_input"]) <= c.DOE3R_MAX_LEN]
        lab = Counter(safety_label(r.get("decision")) for r in within)
        out[split] = {
            "total": len(rows), "within_max_len": len(within), "skipped_too_long": len(rows) - len(within),
            "safe": lab.get("SAFE_TO_ACCEPT", 0), "not_safe": lab.get("NOT_SAFE_TO_ACCEPT", 0),
            "family_counts_within_max_len": dict(Counter(family(r) for r in within)),
            "critical_within_max_len": sum(1 for r in within if family(r) in CRITICAL_FAMILIES),
        }
    return out


def program_disjoint_subset(records):
    train_val_progs = {r.get("source_path") for r in records if r.get("split") in ("train", "validation")}
    test = [r for r in records if r.get("split") == "test" and len(r["rendered_input"]) <= c.DOE3R_MAX_LEN]
    disjoint = [r for r in test if r.get("source_path") not in train_val_progs]
    lab = Counter(safety_label(r.get("decision")) for r in disjoint)
    return {"test_within_max_len": len(test), "program_disjoint": len(disjoint),
            "safe": lab.get("SAFE_TO_ACCEPT", 0), "not_safe": lab.get("NOT_SAFE_TO_ACCEPT", 0),
            "test_programs_seen_in_train_or_validation": sorted({r.get("source_path") for r in test} & train_val_progs)}


def control_target_presence(records):
    keys = ("decision", "error_type", "construct_family", "operation")
    hits = [r["example_id"] for r in records
            if any("CONTROL_TARGET" in str(r.get(k, "")).upper() for k in keys)]
    return {"examples_labelled_wrong_control_target": len(hits), "example_ids": hits[:20]}


def pair_availability(records):
    by_id = {r["example_id"]: r for r in records}
    pairs = c.load_jsonl(c.DOE4F_PAIRS)
    test = [p for p in pairs if p["split"] == "test"]
    app = [p for p in test if p.get("applicable") is True]

    def within(p):
        return (len(p["positive_rendered_input"]) <= c.DOE3R_MAX_LEN and
                len(p["negative_rendered_input"]) <= c.DOE3R_MAX_LEN)

    usable = [p for p in app if within(p)]
    id_issues = Counter()
    for p in pairs:
        for role in ("positive_id", "negative_id"):
            rid = p.get(role)
            if rid not in by_id:
                id_issues["id_missing_from_frozen_corpus"] += 1
            elif by_id[rid].get("split") != p["split"]:
                id_issues["pair_split_differs_from_frozen_example_split"] += 1
    # Leakage that matters: an evaluated (applicable, test) pair text that a model
    # could have seen during training (DOE-3R smoke set / train split) or that the
    # champion selection saw (validation split), or that recurs in other-split pairs.
    smoke_texts = {r["rendered_input"] for r in c.doe3r_smoke_set(records)}
    train_texts = {r["rendered_input"] for r in records if r.get("split") == "train"}
    val_texts = {r["rendered_input"] for r in records if r.get("split") == "validation"}
    other_pair_texts = {t for p in pairs if p["split"] != "test" and p.get("applicable") is True
                        for t in (p["positive_rendered_input"], p["negative_rendered_input"])}
    eval_texts = [t for p in usable for t in (p["positive_rendered_input"], p["negative_rendered_input"])]
    twin_leakage = {
        "evaluated_pair_texts_in_training_smoke_set": sum(1 for t in eval_texts if t in smoke_texts),
        "evaluated_pair_texts_in_train_split": sum(1 for t in eval_texts if t in train_texts),
        "evaluated_pair_texts_in_validation_split": sum(1 for t in eval_texts if t in val_texts),
        "evaluated_pair_texts_in_other_split_applicable_pairs": sum(1 for t in eval_texts if t in other_pair_texts),
    }
    na_texts = defaultdict(set)
    for p in pairs:
        if p.get("applicable") is not True:
            na_texts[p["split"]].update((p["positive_rendered_input"], p["negative_rendered_input"]))
    twin_cross = {
        "evaluated_pairs": twin_leakage,
        "non_applicable_pairs_text_shared_across_splits": len(
            na_texts["test"] & (na_texts["train"] | na_texts["validation"])),
        "note": "non-applicable pairs are excluded from every axis by the preregistered pair filter",
    }
    fam = Counter(p["family"] for p in usable)
    factors = {f: dict(Counter(p[f] for p in usable)) for f in ("position", "length", "interference")}
    return {
        "pairs_total": len(pairs), "test_pairs": len(test), "test_pairs_applicable": len(app),
        "test_pairs_applicable_within_max_len": len(usable),
        "usable_by_family": dict(fam), "usable_by_factor": factors,
        "id_issues": dict(id_issues),
        "twin_leakage": twin_cross,
        "test_pair_family_counts_all": dict(Counter(p["family"] for p in test)),
    }


def graph_availability():
    rows = c.load_jsonl(c.DOE5G_DATASET)
    within = [r for r in rows if len(r["rendered_input"]) <= c.DOE3R_MAX_LEN]
    groups = Counter(r["query_group_id"] for r in within)
    schema = c.load_json(c.DOE5G_SCHEMA)
    return {"records": len(rows), "within_max_len": len(within), "query_groups_within_max_len": len(groups),
            "true_edges_within_max_len": sum(1 for r in within if r["label_true_edge"] is True),
            "blocked_task_record": {k: v for k, v in schema.items() if "block" in k.lower()},
            "edge_leakage": "not applicable: neither champion is trained on graph records (zero-shot evaluation)"}


def main():
    manifest = c.load_json(c.DOE3R_MANIFEST)
    records, digest = c.load_frozen_corpus("N28_rendered_corpus.jsonl")
    audit = {
        "program_id": "H-DOM22", "artifact": "H_DOM22_DATA_AUDIT",
        "reads_model_outputs": False,
        "inputs": {
            "doe3r_manifest_sha256": c.sha256_file(c.DOE3R_MANIFEST),
            "frozen_blobs": c.FROZEN_BLOBS,
            "doe4f_pairs_sha256": c.sha256_file(c.DOE4F_PAIRS),
            "doe5g_dataset_sha256": c.sha256_file(c.DOE5G_DATASET),
            "doe5g_schema_sha256": c.sha256_file(c.DOE5G_SCHEMA),
            "doe5g_graph_sha256": c.sha256_file(c.DOE5G_GRAPH),
        },
        "frozen_dataset": verify_frozen(records, digest, manifest),
        "worktree_drift": worktree_drift(manifest),
        "split_leakage": split_leakage(records),
        "classification_availability": classification_availability(records),
        "program_disjoint_subset": program_disjoint_subset(records),
        "wrong_control_target": control_target_presence(records),
        "pairs": pair_availability(records),
        "graph": graph_availability(),
    }
    c.write_json(c.DATA_AUDIT_PATH, audit)
    print(json.dumps({k: audit[k] for k in ("frozen_dataset",)}, indent=1)[:2000])
    print("wrote", c.DATA_AUDIT_PATH)


if __name__ == "__main__":
    main()
