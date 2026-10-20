#!/usr/bin/env python3
"""Writes DOE_N2/RUN_MANIFEST.json (PRE-RUN FREEZE): seeds, arms, rules, configuration / init / data / file hashes,
environment (from RUN_ENV_AND_CONFIG.json), parent source commit. Run from SRSM_V3/ on the host (needs git)."""
import hashlib, json, subprocess
from pathlib import Path
V3 = Path(__file__).resolve().parent.parent; N2 = V3 / "DOE_N2"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=V3).stdout.strip()
files = ["DOE_N2/doe_n2_run.py", "DOE_N2/doe_n2_analyze.py", "DOE_N2/doe_n2_generator.py", "DOE_N2/doe_n2_audit.py", "DOE_N2/alias_audit_n2.py",
         "DOE_N2/doe_n2_freeze.py", "DOE_N2/run_n2a.sh", "DOE_N2/run_n2a_fam5.sh", "DOE_N2/n2a_status.sh", "DOE_N2/test_doe_n2_analyze.py",
         "DOE_N2/n2_arms.py", "DOE_N2/n2_mech_attention.py", "ARH/V2/arh_run_v2.py", "ARH/arh_run.py", "NICHE/niche_run.py",
         "SF2/srsm_sf2_attention.py", "DOE_N1/doe_n1_generator.py", "DOE_N1/doe_n1_audit.py",
         "DOE_N2/GENERATOR_CONFIG.json", "DOE_N2/GENERATOR_AUDIT.json", "DOE_N2/RUN_ENV_AND_CONFIG.json", "DOE_N2/DESIGN_MATRIX_DRAFT.csv",
         "DOE_N2/PREREGISTRATION_DRAFT.md", "DOE_N2/STATISTICAL_ANALYSIS_PLAN.md", "DOE_N2/COMPUTE_BUDGET.md", "DOE_N2/GENERATOR_AUDIT_PLAN.md", "DOE_N2/ALIAS_AUDIT.md"]
extra = {"11_tools/n29_safe01_train.py (MAX_LEN 1500)": sha(V3.parents[1] / "11_tools" / "n29_safe01_train.py"),
         "config_presets.py (tiny: d_model 256, 4 layers)": sha(V3.parents[3] / "config_presets.py")}
gen = json.load(open(N2 / "GENERATOR_CONFIG.json")); env = json.load(open(N2 / "RUN_ENV_AND_CONFIG.json"))
m = {"artifact": "DOE_N2A_RUN_MANIFEST (PRE-RUN FREEZE)", "scientific_reference_commit": "bb0b82e (finalized preregistration)",
     "source_commit_at_freeze_parent": head,
     "arms": {"SF2": "3 paired seeds", "T_GLOBAL": "3 paired seeds", "T_GLOBAL_PM": "3 paired seeds", "T_LOCAL": "1 seed (diagnostic)"},
     "training_seeds": [20262001, 20262002, 20262003], "t_local_seed": 20262001,
     "evaluation": {"bootstrap_seed": 20262020, "bootstrap_B": 10000, "deterministic": "batch 1, no sampling; 4 shards per checkpoint, sharded == unsharded verified",
                    "primary_corpus": "TEST (FAM3/FAM4, 38,400 items)", "sealed_corpus": "FAM5 (19,200 items), evaluated only after PRIMARY_FREEZE"},
     "configuration_hash_by_arm": env["configuration_hash_by_arm"],
     "init_state_sha256_by_arm_seed": {k: v["init_state_sha256"] for k, v in env["arm_seed"].items()},
     "parameters_by_arm": {k.rsplit("_s", 1)[0]: v["parameters"] for k, v in env["arm_seed"].items()},
     "generator_sha256": gen["generator_sha256"], "data_sha256": gen["data_sha256"], "environment": env["environment"],
     "rules": {"checkpoint_naming": "DOE_N2/RESULTS/N2_<ARM>_s<SEED>.pt (+ .log, _train_meta.json)",
               "checkpoint_selection": "best validation-accuracy epoch weights (10% hash validation split of N2_train), as DOE-N1",
               "early_stopping": "patience 3 epochs without validation improvement; cap 12; CONVERGENCE_NOT_ESTABLISHED if best = last epoch at cap",
               "threads": "training OMP_NUM_THREADS=8 (two lanes); evaluation 1 thread per shard; <=2 eval workers during training, <=6 after",
               "states": ["CONFIRMED_STRONG_NICHE", "CONFIRMED_DIRECTIONAL_NICHE", "CONFIRMED_DIRECTIONAL_BUT_SMALL", "NOT_CONFIRMED", "BLOCKED_INVALID"],
               "n2b_allowed_only_for": ["CONFIRMED_STRONG_NICHE", "CONFIRMED_DIRECTIONAL_NICHE"],
               "order": ["A train 3x3 + T_LOCAL", "B TEST eval", "C primary analysis", "D hash+commit PRIMARY_RESULTS, write+commit PRIMARY_FREEZE",
                         "E unseal FAM5", "F FAM5 eval", "G states by preregistered rules", "H hostile review", "I N2-A final freeze"],
               "after_results_forbidden": ["adding seeds", "changing thresholds", "reselecting cells", "changing metrics", "tuning hyperparameters"],
               "bug_policy": "scientific-impacting bug -> ABORT_N2_A (record cause and scope, re-preregister); logging/monitoring/crash-recovery fixes allowed and recorded"},
     "file_sha256": {f: sha(V3 / f) for f in files} | extra}
(N2 / "RUN_MANIFEST.json").write_text(json.dumps(m, indent=1) + "\n")
print("RUN_MANIFEST.json written; parent", head[:10], "; files", len(m["file_sha256"]))
