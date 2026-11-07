#!/bin/bash
# H85 card section 2: invariant tests, then the MT-SUBJ-v3-DIST-2L generator shortcut gate (D3, D5, v1, null) in 2 lanes, then collect.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=3 MKL_NUM_THREADS=3 PY
LOG=mt_gate_v3d2l_run.log
ulimit -v 3000000   # fail inside a lane rather than exhaust the shared WSL VM
$PY test_mt_subj_v3d2l_invariants.py >> $LOG 2>&1 || { echo "STOP: invariant tests failed" >> $LOG; exit 1; }
one() {
  t0=$(date +%s)
  $PY mt_gate_v3d2l.py "$1" > "mt_gate_v3d2l_$1.out" 2>&1
  e=$?
  echo "$1 exit $e $(( $(date +%s) - t0 ))s $(date -Is)" >> mt_gate_v3d2l_run.log
}
export -f one
printf '%s\n' D3 D5 v1 null | xargs -P 2 -L 1 bash -c 'one $0'
$PY mt_gate_v3d2l.py --collect >> $LOG 2>&1
echo "EXIT $?" >> $LOG
