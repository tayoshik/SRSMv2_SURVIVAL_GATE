import csv
import json
from pathlib import Path

REPORTS = Path(__file__).parent.parent / "10_reports"
RUNS = [
    ("srsm_softmax_seed1", "bootstrap_step_b3_srsm_seed1.json"),
    ("srsm_softmaxfree_seed1", "bootstrap_step_b3_softmaxfree_srsm_seed1.json"),
    ("transformer_seed1", "bootstrap_step_b3_transformer_seed1.json"),
]
data = {name: json.load(open(REPORTS / f, encoding="utf-8")) for name, f in RUNS}

rows = []
node_rows = []
for run_name, d in data.items():
    for r in d["test_results"]:
        rows.append({"run": run_name, "id": r["id"], "family": r["family"], "layer": r.get("layer", "?"),
                     "status": r["status"], "exact_match": r["exact_match"], "parse_ok": r["parse_ok"],
                     "compile": r["compile_pass"], "execute": r["execute_pass"],
                     "behavior_equivalent": r["behavior_equivalent"], "failure_category": r["failure_category"]})
        node_rows.append({"run": run_name, "id": r["id"], "node_f1": r["node_f1"], "opcode_f1": r["opcode_f1"],
                           "operand_f1": r["operand_f1"], "variable_binding_f1": r["variable_binding_f1"],
                           "control_structure_f1": r["control_structure_f1"]})

with open(REPORTS / "bootstrap_step_b3_per_pair.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    for row in rows:
        w.writerow(row)

fail_rows = [r for r in rows if not r["behavior_equivalent"]]
with open(REPORTS / "bootstrap_step_b3_failures.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(fail_rows[0].keys()))
    w.writeheader()
    for row in fail_rows:
        w.writerow(row)

with open(REPORTS / "bootstrap_step_b3_node_metrics.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(node_rows[0].keys()))
    w.writeheader()
    for row in node_rows:
        w.writerow(row)

print("per_pair:", len(rows), "failures:", len(fail_rows), "node_metrics:", len(node_rows))
