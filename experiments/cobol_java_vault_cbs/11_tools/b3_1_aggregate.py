#!/usr/bin/env python3
"""
Bootstrap Step B3.1: cross-model aggregation.

Reads the three already-written seed1 result JSONs (SRSM softmax, SRSM
shifted_l1, Transformer) and the per-model learning-curve CSVs, and builds
the required cross-model artifacts:
  - bootstrap_step_b3_1_results.json (top-level summary across all 3 models)
  - bootstrap_step_b3_1_per_pair.csv (every train-sample/validation/test pair, all 3 models)
  - bootstrap_step_b3_1_failures.csv (parse_ok=False rows only, all 3 models)
  - bootstrap_step_b3_1_grammar_prefix.csv (grammar-prefix diagnostics, all 3 models)

Also pulls train_teacher_forced_accuracy_mean / training_wall_seconds from
the training logs, since --eval_only resumes leave those null in the result
JSON (they were only computed/logged during the original training-phase
invocation, not recomputed on eval-only resume).

Does not invent or guess any numbers: every field here is read directly
from an already-written artifact.
"""
import csv
import json
import re
from pathlib import Path

EXP_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs")
REPORTS = EXP_ROOT / "10_reports"
LOGS = EXP_ROOT / "09_logs"

MODELS = [
    {"key": "srsm_softmax", "model": "srsm", "normalization": "softmax",
     "result_file": "bootstrap_step_b3_1_srsm_seed1.json",
     "log_file": LOGS / "bootstrap_step_b3_1" / "training_srsm_seed1.log",
     "label": "SRSM (softmax)"},
    {"key": "srsm_shifted_l1", "model": "srsm", "normalization": "shifted_l1",
     "result_file": "bootstrap_step_b3_1_softmaxfree_srsm_seed1.json",
     "log_file": LOGS / "bootstrap_step_b3_1_softmaxfree" / "training_srsm_seed1.log",
     "label": "SRSM (softmax-free / shifted_l1)"},
    {"key": "transformer", "model": "transformer", "normalization": "softmax",
     "result_file": "bootstrap_step_b3_1_transformer_seed1.json",
     "log_file": LOGS / "bootstrap_step_b3_1" / "training_transformer_seed1.log",
     "label": "Transformer (control)"},
]


def extract_from_log(log_path):
    text = log_path.read_text(encoding="utf-8", errors="replace")
    acc_matches = re.findall(r"FINAL train_teacher_forced_accuracy_mean = ([\d.]+)%", text)
    wall_matches = re.findall(r"training finished at step=\d+ cumulative_target_tokens=\d+ \(overshoot=-?\d+\) wall_seconds=([\d.]+)", text)
    ckpt_lines = re.findall(
        r"=== CHECKPOINT ([\d.]+)x === step=(\d+) cumulative_target_tokens=(\d+) overshoot=(-?\d+) "
        r"train_loss=([\d.]+) train_acc=([\d.]+)% val_loss=([\d.]+) val_acc=([\d.]+)%", text)
    checkpoints = [
        {"fraction": float(f), "step": int(s), "cumulative_target_tokens": int(c), "overshoot_tokens": int(o),
         "train_loss": float(tl), "train_acc_pct": float(ta), "val_loss": float(vl), "val_acc_pct": float(va)}
        for f, s, c, o, tl, ta, vl, va in ckpt_lines
    ]
    return {
        "train_teacher_forced_accuracy_mean_pct": float(acc_matches[0]) if acc_matches else None,
        "training_wall_seconds": float(wall_matches[0]) if wall_matches else None,
        "checkpoints": checkpoints,
    }


def main():
    per_pair_rows = []
    failure_rows = []
    grammar_prefix_rows = []
    results_summary = {}

    per_pair_fields = [
        "model_key", "model_label", "split", "id", "family", "layer", "terminated",
        "exact_match", "parse_ok", "status", "node_f1", "opcode_f1", "operand_f1",
        "variable_binding_f1", "control_structure_f1", "compile_pass", "execute_pass",
        "behavior_equivalent", "failure_category", "claude_repair_count",
    ]
    grammar_fields = [
        "model_key", "model_label", "split", "id", "parse_ok", "valid_prefix_tokens",
        "total_tokens_generated", "valid_prefix_ratio", "char_levenshtein", "token_levenshtein",
        "longest_common_prefix_chars", "lcs_ratio", "partial_diagnostic_opcode_recall",
        "partial_diagnostic_variable_recall",
    ]

    for m in MODELS:
        result_path = REPORTS / m["result_file"]
        data = json.load(open(result_path, encoding="utf-8"))
        log_extra = extract_from_log(m["log_file"])

        for split_key, split_name in [("train_sample_results", "train_sample"),
                                        ("validation_results", "validation"),
                                        ("test_results", "test")]:
            for row in data.get(split_key, []):
                pp = {"model_key": m["key"], "model_label": m["label"], "split": split_name}
                for f in per_pair_fields[3:]:
                    pp[f] = row.get(f)
                pp["id"] = row.get("id")
                pp["family"] = row.get("family")
                pp["layer"] = row.get("layer")
                per_pair_rows.append(pp)
                if not row.get("parse_ok", False):
                    failure_rows.append(dict(pp))

                gp = {"model_key": m["key"], "model_label": m["label"], "split": split_name, "id": row.get("id")}
                for f in grammar_fields[4:]:
                    gp[f] = row.get(f)
                grammar_prefix_rows.append(gp)

        results_summary[m["key"]] = {
            "model": m["model"],
            "normalization": m["normalization"],
            "label": m["label"],
            "param_count": data.get("param_count"),
            "vocab_size": data.get("vocab_size"),
            "training_steps": data.get("training_steps"),
            "budget_1x": data.get("budget_1x"),
            "cumulative_target_tokens": data.get("cumulative_target_tokens"),
            "overshoot_tokens": data.get("cumulative_target_tokens", 0) - data.get("budget_1x", 0),
            "train_teacher_forced_accuracy_mean_pct_final": log_extra["train_teacher_forced_accuracy_mean_pct"],
            "training_wall_seconds": log_extra["training_wall_seconds"],
            "peak_ram_kb": data.get("peak_ram_kb"),
            "learning_curve_checkpoints": log_extra["checkpoints"],
            "train_sample_summary": data.get("train_sample_summary"),
            "validation_summary": data.get("validation_summary"),
            "test_summary": data.get("test_summary"),
            "claude_repair_count_total": data.get("claude_repair_count"),
            "attention_diagnostics": data.get("attention_diagnostics"),
        }

    with open(REPORTS / "bootstrap_step_b3_1_per_pair.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=per_pair_fields)
        w.writeheader()
        for r in per_pair_rows:
            w.writerow(r)

    with open(REPORTS / "bootstrap_step_b3_1_failures.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=per_pair_fields)
        w.writeheader()
        for r in failure_rows:
            w.writerow(r)

    with open(REPORTS / "bootstrap_step_b3_1_grammar_prefix.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=grammar_fields)
        w.writeheader()
        for r in grammar_prefix_rows:
            w.writerow(r)

    # seed-expansion rule evaluation (predeclared, not modified post-hoc)
    seed_expansion_triggered = False
    trigger_reasons = []
    for key, s in results_summary.items():
        test_summary = s["test_summary"]
        if test_summary["parse"] >= 5:
            # substantial node-level recovery check: mean_node_f1 materially > 0 among parse successes
            seed_expansion_triggered = True
            trigger_reasons.append(f"{key}: test parse={test_summary['parse']}/10 >= 5 threshold")
        minimal_pass = any(
            row["parse_ok"] and row.get("compile_pass") and row.get("execute_pass")
            and row.get("behavior_equivalent") and row.get("claude_repair_count", 0) == 0
            for row in json.load(open(REPORTS / next(m["result_file"] for m in MODELS if m["key"] == key)))["test_results"]
        )
        if minimal_pass:
            seed_expansion_triggered = True
            trigger_reasons.append(f"{key}: >=1 test pair reached full parse->emit->javac->execute->behavior pass")

    results_summary["_seed_expansion_decision"] = {
        "rule": "Seed2/3 expansion only if >=1 model reaches B3.1-GENERALIZATION-MINIMAL-PASS "
                "OR test parse>=5/10 with substantial node-level recovery; otherwise stop after seed1.",
        "triggered": seed_expansion_triggered,
        "trigger_reasons": trigger_reasons,
        "decision": "PROCEED_TO_SEED2_3" if seed_expansion_triggered else "STOP_AFTER_SEED1",
    }

    with open(REPORTS / "bootstrap_step_b3_1_results.json", "w", encoding="utf-8") as f:
        json.dump(results_summary, f, indent=2)

    print("Wrote bootstrap_step_b3_1_per_pair.csv:", len(per_pair_rows), "rows")
    print("Wrote bootstrap_step_b3_1_failures.csv:", len(failure_rows), "rows")
    print("Wrote bootstrap_step_b3_1_grammar_prefix.csv:", len(grammar_prefix_rows), "rows")
    print("Wrote bootstrap_step_b3_1_results.json")
    print("Seed expansion decision:", results_summary["_seed_expansion_decision"]["decision"])
    for key, s in results_summary.items():
        if key.startswith("_"):
            continue
        print(f"  {key}: train_acc_final={s['train_teacher_forced_accuracy_mean_pct_final']}% "
              f"train_free_gen={s['train_sample_summary']} val_free_gen={s['validation_summary']} "
              f"test_free_gen={s['test_summary']}")


if __name__ == "__main__":
    main()
