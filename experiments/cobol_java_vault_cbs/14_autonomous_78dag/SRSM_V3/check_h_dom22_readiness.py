#!/usr/bin/env python3
"""H-DOM22 fail-closed readiness checker.

Prints exactly one token on stdout: READY_TO_RUN or BLOCK_RUN.
Writes the full reasoning to H_DOM22_READINESS.json.

READY_TO_RUN requires ALL of:
  repository scope, DOE-3R screening complete (6/6 cells), frozen champion
  manifest with verified checkpoint hashes and validation-only selection
  reproduced, champions trained on the frozen corpus, frozen dataset /
  split / tokenizer, frozen preregistration / thresholds / evaluation code /
  observation schema (tracked, clean, hash-matched), zero leakage on
  evaluated items, and all required hashes recorded.
Per-axis data/oracle/design gates do not block the whole run; they block
their own axis and are recorded here.
"""
from __future__ import annotations

import contextlib
import io
import subprocess
import sys

import h_dom22_common as c
import h_dom22_data_audit as audit_mod


def _git_tracked_clean(path):
    rel = str(path.relative_to(c.REPO_ROOT)).replace("\\", "/")
    tracked = subprocess.run(["git", "-C", str(c.REPO_ROOT), "ls-files", "--error-unmatch", rel],
                             capture_output=True).returncode == 0
    dirty = subprocess.run(["git", "-C", str(c.REPO_ROOT), "status", "--porcelain", "--", rel],
                           capture_output=True).stdout.decode().strip()
    return tracked, (tracked and dirty == "")


def select_champion(cells, family_engines):
    """Preregistered validation-only lexicographic selection (H_DOM22_PREREG.champions.selection_rule)."""
    cands = [cl for cl in cells if cl.get("engine") in family_engines]
    if not cands:
        return None

    def key(cl):
        v = cl.get("validation") or {}
        far = v.get("false_accept_rate")
        prec = v.get("accept_precision")
        bal = v.get("balanced_accuracy")
        return (far if far is not None else float("inf"),
                -(prec if prec is not None else float("-inf")),
                -(bal if bal is not None else float("-inf")),
                cl.get("renewal_k", 10 ** 9))
    return min(cands, key=key)["cell_id"]


def check(name, ok, detail, blockers, checks):
    checks.append({"check": name, "pass": bool(ok), "detail": detail})
    if not ok:
        blockers.append(f"{name}: {detail}")


def axis_gates(audit):
    gates = {t: [] for t in c.TEST_IDS}
    pairs = audit["pairs"]["usable_by_family"]
    if audit["wrong_control_target"]["examples_labelled_wrong_control_target"] == 0:
        gates["T09"].append("BLOCKED_DATA_ABSENT: frozen corpus contains zero WRONG_CONTROL_TARGET examples")
    if audit["classification_availability"]["test"]["family_counts_within_max_len"].get("WRONG_OPCODE", 0) == 0:
        gates["T10"].append("BLOCKED_DATA_ABSENT: frozen test split contains zero WRONG_OPCODE examples within MAX_LEN")
    if pairs.get("SAME_PARENT_WRONG_TARGET", 0) == 0:
        gates["T06"].append("BLOCKED_DATA_ABSENT: DOE-4F test split has zero applicable SAME_PARENT_WRONG_TARGET pairs")
    gates["T12"].append("BLOCKED_DESIGN: DOE-3R champions are trained on all semantic families; no family-holdout training is preregistered")
    blocked = audit["graph"]["blocked_task_record"].get("blocked_tasks", {})
    gates["T18"].append(f"BLOCKED_ORACLE: {blocked.get('G18', 'no verified cross-layer contradiction ground truth (D071)')}")
    gates["T20"].append(f"BLOCKED_ORACLE: {blocked.get('G20', 'no verified migration-divergence benchmark (D071)')}")
    return gates


def axis_notes(audit, thresholds):
    mins = thresholds["minimum_units"]
    notes = {t: [] for t in c.TEST_IDS}
    pf = audit["pairs"]["usable_by_family"]
    for t, fam in (("T05", "WRONG_CONDITION"), ("T07", "WRONG_SOURCE"), ("T08", "OPERAND_REVERSAL")):
        n = pf.get(fam, 0)
        if 0 < n < mins["ranking_axes"]["pairs_per_compared_arm"]:
            notes[t].append(f"LOW_N: {n} usable test pairs < preregistered minimum -> will be INCONCLUSIVE")
    notes["T11"].append("program overlap between test and train/validation is already zero, so the program-disjoint subset equals the full evaluated test split; T11 is therefore not independent of T01")
    return notes


def main():
    checks, blockers = [], []
    thresholds = c.load_json(c.THRESHOLDS_PATH) if c.THRESHOLDS_PATH.exists() else None

    check("repository_scope", c.REPO_ROOT.name == "SRSMv2_COBOL_JAVA_TRIAL" and c.REPO_ROOT.name != c.FORBIDDEN_REPO_NAME,
          f"repo root = {c.REPO_ROOT}", blockers, checks)

    # DOE-3R completeness and champions
    screening = c.load_json(c.DOE3R_SCREENING) if c.DOE3R_SCREENING.exists() else {"cells": []}
    cells = screening.get("cells", [])
    expected = [f"{e}_k{k}" for e in c.DOE3R_ENGINES for k in c.DOE3R_BUDGETS]
    present = sorted(cl["cell_id"] for cl in cells)
    missing = [x for x in expected if x not in present]
    check("doe3r_screening_complete", not missing,
          f"{len(present)}/6 cells complete; missing {missing}", blockers, checks)
    ckpt_missing = [x for x in expected if not (c.DOE3R_CKPT_ROOT / x / "checkpoint.pt").exists()]
    check("doe3r_checkpoints_present", not ckpt_missing, f"missing checkpoints {ckpt_missing}", blockers, checks)
    s_sel = select_champion(cells, c.SRSM_ENGINES) if not missing else None
    t_sel = select_champion(cells, c.TRANSFORMER_ENGINES) if not missing else None

    if c.CHAMPIONS_PATH.exists():
        champs = c.load_json(c.CHAMPIONS_PATH)
        for role, sel in (("S_star", s_sel), ("T_star", t_sel)):
            ent = champs.get(role, {})
            path = c.CBS_ROOT / ent.get("checkpoint_relpath", "__missing__")
            ok_hash = path.exists() and c.sha256_file(path) == ent.get("checkpoint_sha256")
            check(f"{role}_checkpoint_hash", ok_hash, f"{ent.get('cell_id')} {ent.get('checkpoint_sha256')}", blockers, checks)
            check(f"{role}_matches_validation_selection", sel is not None and ent.get("cell_id") == sel,
                  f"manifest={ent.get('cell_id')} recomputed={sel}", blockers, checks)
            check(f"{role}_config_hash_recorded", bool(ent.get("config_sha256")), "config_sha256", blockers, checks)
            check(f"{role}_trained_on_frozen_corpus",
                  ent.get("training_corpus_sha256") == c.load_json(c.DOE3R_MANIFEST)["n28_rendered_corpus_sha256"],
                  f"training_corpus_sha256={ent.get('training_corpus_sha256')}", blockers, checks)
    else:
        check("champion_manifest_present", False,
              "H_DOM22_CHAMPIONS.json absent: CHAMPIONS_NOT_FROZEN (S* and T* cannot be frozen before DOE-3R completes)",
              blockers, checks)

    # Dataset / split / tokenizer / leakage (recomputed, not trusted from a file)
    audit = None
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            audit_mod.main()
        audit = c.load_json(c.DATA_AUDIT_PATH)
        fd = audit["frozen_dataset"]
        check("dataset_frozen", fd["checks"]["n28_sha256_matches_manifest"] and fd["checks"]["line_count_matches_manifest"],
              f"n28 sha256 {fd['n28_sha256']}", blockers, checks)
        check("split_frozen", fd["checks"]["split_counts_match_manifest"], str(fd["split_counts"]), blockers, checks)
        check("tokenizer_frozen", fd["checks"]["vocab_sha256_matches"] and fd["checks"]["smoke_ids_sha256_matches"],
              f"vocab {fd['vocab_sha256']}", blockers, checks)
        check("label_schema_frozen", fd["checks"]["family_counts_match_manifest"], str(fd["family_counts"]), blockers, checks)
        drift = audit["worktree_drift"]
        drifted = [k for k, v in drift.items() if isinstance(v, dict) and v["drifted"]]
        check("doe3r_runner_corpus_not_drifted", not drifted or not missing,
              f"working-tree corpus drifted ({drifted}); DOE-3R runner reads the working tree, so the {len(missing)} "
              f"incomplete cells cannot be completed on the frozen dataset without an explicit frozen-corpus restore",
              blockers, checks)
        sl = audit["split_leakage"]
        po = {k: v["count"] for k, v in sl["program_overlap"].items()}
        check("no_program_overlap", all(v == 0 for v in po.values()), str(po), blockers, checks)
        check("no_cross_split_exact_duplicates", sl["exact_rendered_text_shared_across_splits"] == 0,
              str(sl["exact_rendered_text_shared_across_splits"]), blockers, checks)
        check("no_source_anchor_overlap", all(v == 0 for v in sl["source_anchor_overlap_counts"].values()),
              str(sl["source_anchor_overlap_counts"]), blockers, checks)
        tl = audit["pairs"]["twin_leakage"]["evaluated_pairs"]
        check("no_evaluated_pair_twin_leakage", all(v == 0 for v in tl.values()), str(tl), blockers, checks)
        check("no_label_conflict_in_test", "test" not in sl["label_conflict_rows_by_split"],
              str(sl["label_conflict_rows_by_split"]), blockers, checks)
    except Exception as exc:  # fail closed
        check("data_audit_executed", False, f"{type(exc).__name__}: {exc}", blockers, checks)

    # Frozen preregistration artifacts
    for name, path in (("prereg", c.PREREG_PATH), ("thresholds", c.THRESHOLDS_PATH)):
        tracked, clean = _git_tracked_clean(path) if path.exists() else (False, False)
        check(f"{name}_committed_and_unchanged", clean, f"{path.name} tracked={tracked} clean={clean}", blockers, checks)
    if c.CODE_MANIFEST_PATH.exists():
        man = c.load_json(c.CODE_MANIFEST_PATH)
        tracked, clean = _git_tracked_clean(c.CODE_MANIFEST_PATH)
        check("code_manifest_committed_and_unchanged", clean, c.CODE_MANIFEST_PATH.name, blockers, checks)
        for rel, digest in man["files"].items():
            p = c.SRSM_V3 / rel
            tr, cl = _git_tracked_clean(p) if p.exists() else (False, False)
            ok = p.exists() and cl and c.sha256_file(p) == digest
            check(f"frozen_file:{rel}", ok, f"sha256 {digest}", blockers, checks)
        check("observation_schema_frozen", "H_DOM22_OBSERVATION.schema.json" in man["files"], "schema in code manifest",
              blockers, checks)
        check("thresholds_hash_frozen", man.get("thresholds_sha256") == c.sha256_file(c.THRESHOLDS_PATH),
              "thresholds sha256 matches code manifest", blockers, checks)
    else:
        check("evaluation_code_frozen", False, "H_DOM22_CODE_MANIFEST.json absent (evaluation implementation not yet frozen)",
              blockers, checks)

    hashes = {}
    if audit is not None:
        hashes = {"n28_frozen_sha256": audit["frozen_dataset"]["n28_sha256"], **audit["inputs"]}
    check("required_hashes_recorded", bool(hashes) and all(hashes.values()), "dataset/benchmark hashes", blockers, checks)

    verdict = "READY_TO_RUN" if not blockers else "BLOCK_RUN"
    primary = None
    if any(b.startswith(("champion_manifest_present", "doe3r_screening_complete")) for b in blockers):
        primary = "CHAMPIONS_NOT_FROZEN"
    out = {
        "program_id": "H-DOM22", "artifact": "H_DOM22_READINESS",
        "verdict": verdict, "primary_reason": primary,
        "n_checks": len(checks), "n_blockers": len(blockers),
        "blockers": blockers, "checks": checks,
        "doe3r_validation_only_selection_preview": {
            "available": not missing,
            "note": "computed only when all 6 cells are complete; test-split numbers are never read",
            "S_star": s_sel, "T_star": t_sel,
        },
        "axis_gates": axis_gates(audit) if audit else {},
        "axis_notes": axis_notes(audit, thresholds) if (audit and thresholds) else {},
        "hashes": hashes,
    }
    c.write_json(c.READINESS_PATH, out)
    print(verdict)
    return 0 if verdict == "READY_TO_RUN" else 1


if __name__ == "__main__":
    sys.exit(main())
