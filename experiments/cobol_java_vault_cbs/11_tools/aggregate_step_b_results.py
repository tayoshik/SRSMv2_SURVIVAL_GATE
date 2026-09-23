import json
import csv
from pathlib import Path

REPORTS = Path(__file__).parent.parent / "10_reports"

files = {
    "srsm_seed1": "bootstrap_step_b_srsm_seed1.json",
    "srsm_seed2": "bootstrap_step_b_srsm_seed2.json",
    "srsm_seed3": "bootstrap_step_b_srsm_seed3.json",
    "transformer_seed1": "bootstrap_step_b_transformer_seed1.json",
}
data = {k: json.load(open(REPORTS / v, encoding="utf-8")) for k, v in files.items()}

rows = []
fail_rows = []
for run_name, d in data.items():
    for r in d["test_results"]:
        rows.append({"run": run_name, "id": r["id"], "family": r["family"], "status": r["status"],
                     "exact_match": r["exact_match"], "compile": r["compile_pass"],
                     "execute": r["execute_pass"], "behavior_equivalent": r["behavior_equivalent"]})
        if not r["behavior_equivalent"]:
            fail_rows.append({"run": run_name, "id": r["id"], "family": r["family"], "status": r["status"]})

with open(REPORTS / "bootstrap_step_b_per_pair.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["run", "id", "family", "status", "exact_match", "compile", "execute", "behavior_equivalent"])
    w.writeheader()
    for row in rows:
        w.writerow(row)

with open(REPORTS / "bootstrap_step_b_failures.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["run", "id", "family", "status"])
    w.writeheader()
    for row in fail_rows:
        w.writerow(row)

print("per_pair rows:", len(rows))
print("failure rows:", len(fail_rows))
for run_name, d in data.items():
    print(run_name, "-> train_tf_acc=", round(d["train_teacher_forced_accuracy_mean"] * 100, 2),
          "test: exact=", d["test_exact_source_match"], "compile=", d["test_compile_success"],
          "execute=", d["test_execution_success"], "behavior=", d["test_behavior_equivalence"],
          "open=", d["test_open"], "steps=", d["training_steps"])

# failure family breakdown
from collections import Counter
fam_counter = Counter((r["family"], r["status"]) for r in fail_rows)
print("\nFailure breakdown (family, status) -> count:")
for k, v in sorted(fam_counter.items()):
    print(" ", k, "->", v)
