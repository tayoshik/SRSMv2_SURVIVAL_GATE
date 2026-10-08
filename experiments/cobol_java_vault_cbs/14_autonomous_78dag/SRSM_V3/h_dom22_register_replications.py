#!/usr/bin/env python3
"""D098: register the confirmation-seed checkpoints of the frozen S*/T* cells in
H_DOM22_CHAMPIONS.json["replications"][role][seed] (the exporter's existing --seed path).

No selection happens here: for each (seed, role) the single checkpoint trained for the frozen
cell is registered, or the script refuses. Validation metrics are deliberately NOT copied
(D098 §7: training metrics are not confirmation results and may not influence anything).

Usage: python h_dom22_register_replications.py --seed 20260928
"""
from __future__ import annotations

import argparse
import json
import sys

import h_dom22_common as c

PRIMARY = 20260927
SEEDS = (20260928, 20260929)
ROLES = ("S_star", "T_star")
IDENTITY_KEYS = ("cell_id", "engine", "renewal_k", "config_sha256", "architecture_sha256", "parameter_count",
                 "training_corpus_sha256", "split_sha256")
# fresh D098 checkpoints embed their dataset provenance (the primary S* attestation describes the reused Phase-1 cell)
REPLICATION_ATTESTATION = "HASH_BOUND (provenance embedded in checkpoint)"
RUN_ROOT = c.CBS_ROOT / "14_autonomous_78dag" / "DOE_SRSM_RESIDUAL" / "03_RUNS" / "frozen_resume" / "confirmation"


def entry(prim: dict, result: dict, seed: int, ckpt_sha: str) -> dict:
    prov = result.get("provenance", {})
    problems = [k for k, ok in (
        ("status", result.get("status") == "COMPLETE"),
        ("cell_id", result.get("cell_id") == prim["cell_id"]),
        ("nonfinite_losses", result.get("nonfinite_losses") == 0),
        ("seed", prov.get("seed") == seed),
        ("data_seed", prov.get("data_seed") == PRIMARY),
        ("dataset", prov.get("dataset_sha256") == prim["training_corpus_sha256"]),
        ("split", prov.get("split_sha256") == prim["split_sha256"]),
        ("config", prov.get("config_sha256") == prim["config_sha256"]),
        ("architecture", prov.get("architecture_sha256") == prim["architecture_sha256"]),
        ("parameter_count", result.get("parameter_count") == prim["parameter_count"]),
        ("epochs", prov.get("training_budget", {}).get("epochs") == 5),
        ("checkpoint_sha", result.get("checkpoint", {}).get("sha256") == ckpt_sha),
        ("checkpoint_path", f"confirmation/seed_{seed}/" in result.get("checkpoint", {}).get("path", "")),
    ) if not ok]
    if problems:
        raise SystemExit(f"STOP: {prim['cell_id']} seed {seed} training result fails {problems}")
    ent = {k: prim[k] for k in IDENTITY_KEYS}
    ent.update(dataset_attestation=REPLICATION_ATTESTATION, seed=seed, checkpoint_relpath=result["checkpoint"]["path"], checkpoint_sha256=ckpt_sha,
               resumed_from_checkpoint=result.get("resumed_from_checkpoint"),
               training_result_sha256=None, decision="D098")
    return ent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True, choices=SEEDS)
    args = ap.parse_args()
    champs = c.load_json(c.CHAMPIONS_PATH)
    reps = champs.setdefault("replications", {r: {} for r in ROLES})
    for role in ROLES:
        prim = champs[role]
        if str(args.seed) in reps.get(role, {}):
            raise SystemExit(f"STOP: {role} seed {args.seed} already registered (no re-registration)")
        res_path = RUN_ROOT / f"seed_{args.seed}" / f"{prim['cell_id']}.result.json"
        result = c.load_json(res_path)
        ckpt_sha = c.sha256_file(c.CBS_ROOT / result["checkpoint"]["path"])
        ent = entry(prim, result, args.seed, ckpt_sha)
        ent["training_result_sha256"] = c.sha256_file(res_path)
        reps.setdefault(role, {})[str(args.seed)] = ent
    with open(c.CHAMPIONS_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(champs, f, indent=2)
        f.write("\n")
    print(json.dumps({r: {k: reps[r][str(args.seed)][k] for k in ("cell_id", "checkpoint_sha256")} for r in ROLES}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
