#!/bin/bash
# H85 gate, attempt 2. Attempt 1 (run_gate_v3d2l.sh) wrote no gate output: every config stopped with numpy _ArrayMemoryError under
# ulimit -v 3000000 (2 lanes). Same code and configs; 1 lane, ulimit -v 6000000 (the v3d gate ran in 1 lane without a ulimit).
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
LOG=mt_gate_v3d2l_run.log
echo "ATTEMPT 2 $(date -Is): 1 lane, ulimit -v 6000000" >> $LOG
ulimit -v 6000000
$PY test_mt_subj_v3d2l_invariants.py >> $LOG 2>&1 || { echo "STOP: invariant tests failed" >> $LOG; exit 1; }
for C in D3 D5 v1 null; do
  t0=$(date +%s)
  $PY mt_gate_v3d2l.py "$C" > "mt_gate_v3d2l_$C.out" 2>&1
  echo "$C exit $? $(( $(date +%s) - t0 ))s $(date -Is)" >> $LOG
done
$PY mt_gate_v3d2l.py --collect >> $LOG 2>&1
echo "EXIT $?" >> $LOG
