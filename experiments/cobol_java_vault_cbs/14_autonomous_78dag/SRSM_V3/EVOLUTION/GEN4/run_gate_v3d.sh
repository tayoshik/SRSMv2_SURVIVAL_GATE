#!/bin/bash
# H68 gate: one lane at a time (card addendum: 7 lanes ran out of memory), then collect. Per card section 3.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
ulimit -v 5500000   # fail inside the gate rather than exhaust the shared WSL VM
for C in v1 D1 D2 D3 D4 D5 null; do
  [ -f "GATE_V3D/$C.json" ] && continue
  $PY mt_gate_v3d.py $C >> mt_gate_v3d_run.log 2>&1 || { echo "FAILED $C exit $?" >> mt_gate_v3d_run.log; exit 1; }
done
$PY mt_gate_v3d.py --collect >> mt_gate_v3d_run.log 2>&1
echo "EXIT $?" >> mt_gate_v3d_run.log
