import json
import csv
from pathlib import Path

REPORTS = Path(__file__).parent.parent / "10_reports"

files = {
    "softmax_seed1": "bootstrap_step_b_srsm_seed1.json",
    "softmax_seed2": "bootstrap_step_b_srsm_seed2.json",
    "softmax_seed3": "bootstrap_step_b_srsm_seed3.json",
    "softmaxfree_seed1": "bootstrap_step_b_softmaxfree_srsm_seed1.json",
    "softmaxfree_seed2": "bootstrap_step_b_softmaxfree_srsm_seed2.json",
    "softmaxfree_seed3": "bootstrap_step_b_softmaxfree_srsm_seed3.json",
    "transformer_control": "bootstrap_step_b_transformer_seed1.json",
}
data = {k: json.load(open(REPORTS / v, encoding="utf-8")) for k, v in files.items()}

per_pair_rows = []
for run_name, d in data.items():
    for r in d["test_results"]:
        per_pair_rows.append({
            "run": run_name, "normalization": d.get("normalization", "n/a (transformer)"),
            "id": r["id"], "family": r["family"], "status": r["status"],
            "exact_match": r["exact_match"], "compile": r["compile_pass"],
            "execute": r["execute_pass"], "behavior_equivalent": r["behavior_equivalent"],
        })

with open(REPORTS / "softmaxfree_ab_per_pair.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["run", "normalization", "id", "family", "status",
                                        "exact_match", "compile", "execute", "behavior_equivalent"])
    w.writeheader()
    for row in per_pair_rows:
        w.writerow(row)

diag_rows = []
for run_name, d in data.items():
    diag = d.get("attention_diagnostics")
    row = {"run": run_name, "normalization": d.get("normalization", "n/a"),
           "train_tf_acc": d["train_teacher_forced_accuracy_mean"],
           "training_wall_seconds": d.get("training_wall_seconds"),
           "peak_ram_kb": d.get("peak_ram_kb"),
           "test_compile": d["test_compile_success"], "test_execute": d["test_execution_success"],
           "test_behavior_equivalent": d["test_behavior_equivalence"], "test_open": d["test_open"]}
    if diag:
        row.update(diag)
    diag_rows.append(row)

fieldnames = list(diag_rows[0].keys())
for r in diag_rows:
    for k in r:
        if k not in fieldnames:
            fieldnames.append(k)

with open(REPORTS / "softmaxfree_attention_diagnostics.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    for row in diag_rows:
        w.writerow(row)

print("Wrote per_pair CSV:", len(per_pair_rows), "rows")
print("Wrote diagnostics CSV:", len(diag_rows), "rows")
for run_name, d in data.items():
    diag = d.get("attention_diagnostics") or {}
    print(f"{run_name}: train_tf={d['train_teacher_forced_accuracy_mean']*100:.2f}% "
          f"test_compile={d['test_compile_success']}/4 test_behavior={d['test_behavior_equivalence']}/4 "
          f"test_open={d['test_open']}/4 wall_s={d.get('training_wall_seconds')} "
          f"peak_ram_mb={round(d.get('peak_ram_kb',0)/1024,1) if d.get('peak_ram_kb') else None} "
          f"entropy={diag.get('attention_entropy_mean')} max_prob={diag.get('attention_max_probability_mean')} "
          f"fallback={diag.get('fallback_rate')}")
