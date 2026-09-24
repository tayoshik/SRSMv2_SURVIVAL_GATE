import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

REPORTS = Path(__file__).parent.parent / "10_reports"

RUNS = [
    ("srsm_softmax_seed1", "bootstrap_step_b2_srsm_seed1.json"),
    ("srsm_softmax_seed2", "bootstrap_step_b2_srsm_seed2.json"),
    ("srsm_softmax_seed3", "bootstrap_step_b2_srsm_seed3.json"),
    ("srsm_softmaxfree_seed1", "bootstrap_step_b2_softmaxfree_srsm_seed1.json"),
    ("srsm_softmaxfree_seed2", "bootstrap_step_b2_softmaxfree_srsm_seed2.json"),
    ("srsm_softmaxfree_seed3", "bootstrap_step_b2_softmaxfree_srsm_seed3.json"),
    ("transformer_seed1", "bootstrap_step_b2_transformer_seed1.json"),
    ("transformer_seed2", "bootstrap_step_b2_transformer_seed2.json"),
    ("transformer_seed3", "bootstrap_step_b2_transformer_seed3.json"),
]

data = {name: json.load(open(REPORTS / fname, encoding="utf-8")) for name, fname in RUNS}

# --- per-pair CSV ---
per_pair_rows = []
fail_rows = []
for run_name, d in data.items():
    for r in d["test_results"]:
        row = {"run": run_name, "normalization": d.get("normalization", "n/a"), "id": r["id"],
               "family": r["family"], "layer": r.get("layer", "?"), "status": r["status"],
               "exact_match": r["exact_match"], "compile": r["compile_pass"], "execute": r["execute_pass"],
               "behavior_equivalent": r["behavior_equivalent"],
               "compile_error_category": r.get("compile_error_category"),
               "generation_failure_category": r.get("generation_failure_category")}
        per_pair_rows.append(row)
        if not r["behavior_equivalent"]:
            fail_rows.append(row)

with open(REPORTS / "bootstrap_step_b2_per_pair.csv", "w", newline="", encoding="utf-8") as f:
    fieldnames = list(per_pair_rows[0].keys())
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    for row in per_pair_rows:
        w.writerow(row)

with open(REPORTS / "bootstrap_step_b2_failures.csv", "w", newline="", encoding="utf-8") as f:
    fieldnames = list(fail_rows[0].keys())
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    for row in fail_rows:
        w.writerow(row)

# --- attention diagnostics + memory CSV ---
attn_rows = []
for run_name, d in data.items():
    diag = d.get("attention_diagnostics") or {}
    row = {"run": run_name, "normalization": d.get("normalization"), "model": d.get("generator"),
           "train_tf_acc": d["train_teacher_forced_accuracy_mean"], "target_tokens_seen": d.get("target_tokens_seen"),
           "training_wall_seconds": d.get("training_wall_seconds"), "peak_ram_kb": d.get("peak_ram_kb"),
           "peak_ram_mb": round(d.get("peak_ram_kb", 0) / 1024, 1) if d.get("peak_ram_kb") else None,
           "test_compile": d["test_compile_success"], "test_execute": d["test_execution_success"],
           "test_behavior_equivalent": d["test_behavior_equivalence"], "test_open": d["test_open"]}
    row.update(diag)
    attn_rows.append(row)

fieldnames = list(attn_rows[0].keys())
for r in attn_rows:
    for k in r:
        if k not in fieldnames:
            fieldnames.append(k)

with open(REPORTS / "bootstrap_step_b2_attention.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    for row in attn_rows:
        w.writerow(row)

with open(REPORTS / "bootstrap_step_b2_memory.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["run", "peak_ram_mb", "training_wall_seconds", "target_tokens_seen"])
    for row in attn_rows:
        w.writerow([row["run"], row["peak_ram_mb"], row["training_wall_seconds"], row["target_tokens_seen"]])

# --- failure category breakdown ---
compile_err_counter = Counter(r["compile_error_category"] for r in fail_rows if r["compile_error_category"])
gen_fail_counter = Counter(r["generation_failure_category"] for r in fail_rows if r["generation_failure_category"])
by_family_status = defaultdict(Counter)
for r in fail_rows:
    by_family_status[r["family"]][r["status"]] += 1

print("=== SUMMARY ===")
for run_name, d in data.items():
    print(f"{run_name}: compile={d['test_compile_success']}/10 execute={d['test_execution_success']}/10 "
          f"behavior={d['test_behavior_equivalence']}/10 open={d['test_open']}/10")

total_compile = sum(d["test_compile_success"] for d in data.values())
total_execute = sum(d["test_execution_success"] for d in data.values())
total_behavior = sum(d["test_behavior_equivalence"] for d in data.values())
total_attempts = sum(d["test_n"] for d in data.values())
print(f"\nTOTAL: compile={total_compile}/{total_attempts} execute={total_execute}/{total_attempts} "
      f"behavior={total_behavior}/{total_attempts}")

print("\ncompile_error_category counts:", dict(compile_err_counter))
print("generation_failure_category counts:", dict(gen_fail_counter))
print("\nby family -> status counts:")
for fam, counter in by_family_status.items():
    print(f"  {fam}: {dict(counter)}")

# Save summary JSON
summary = {
    "total_attempts": total_attempts,
    "total_compile_success": total_compile,
    "total_execute_success": total_execute,
    "total_behavior_equivalent": total_behavior,
    "compile_error_category_counts": dict(compile_err_counter),
    "generation_failure_category_counts": dict(gen_fail_counter),
    "failure_by_family_status": {k: dict(v) for k, v in by_family_status.items()},
    "per_run": {name: {"compile": d["test_compile_success"], "execute": d["test_execution_success"],
                          "behavior_equivalent": d["test_behavior_equivalence"], "open": d["test_open"],
                          "train_tf_acc": d["train_teacher_forced_accuracy_mean"],
                          "training_wall_seconds": d.get("training_wall_seconds"),
                          "peak_ram_mb": round(d.get("peak_ram_kb", 0) / 1024, 1) if d.get("peak_ram_kb") else None,
                          "attention_diagnostics": d.get("attention_diagnostics")}
                 for name, d in data.items()},
}
json.dump(summary, open(REPORTS / "bootstrap_step_b2_summary.json", "w"), indent=2, default=str)
print(f"\nWrote: {REPORTS / 'bootstrap_step_b2_per_pair.csv'}")
print(f"Wrote: {REPORTS / 'bootstrap_step_b2_failures.csv'}")
print(f"Wrote: {REPORTS / 'bootstrap_step_b2_attention.csv'}")
print(f"Wrote: {REPORTS / 'bootstrap_step_b2_memory.csv'}")
print(f"Wrote: {REPORTS / 'bootstrap_step_b2_summary.json'}")
