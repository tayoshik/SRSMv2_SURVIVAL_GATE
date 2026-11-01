#!/bin/bash
# H68 gate: 7 parallel lanes (D1-D5, v1 control, NULL), then collect. Per card section 3.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=3
for C in D1 D2 D3 D4 D5 v1 null; do
  $PY mt_gate_v3d.py $C >> mt_gate_v3d_run.log 2>&1 &
done
wait
$PY mt_gate_v3d.py --collect >> mt_gate_v3d_run.log 2>&1
echo "EXIT $?" >> mt_gate_v3d_run.log
