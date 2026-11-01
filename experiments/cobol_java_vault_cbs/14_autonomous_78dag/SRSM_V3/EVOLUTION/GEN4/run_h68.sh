#!/bin/bash
# H68 ladder: 5 cells, seed 1, 2 lanes at a time (card addendum), then the secondary analysis.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 PY
mkdir -p RESULTS_H68
ulimit -v 3000000   # fail inside a lane rather than exhaust the shared WSL VM
one() {
  echo "START $1 $(date -Is)" >> RESULTS_H68/run.log
  $PY ld_h68.py "$1" 1 > "RESULTS_H68/H68_$1_s1.log" 2>&1
  echo "END $1 exit $? $(date -Is)" >> RESULTS_H68/run.log
}
export -f one
printf '%s\n' D1 D2 D3 D4 D5 | xargs -P 2 -I{} bash -c 'one {}'
OMP_NUM_THREADS=6 OPENBLAS_NUM_THREADS=6 $PY h68_analysis.py >> RESULTS_H68/analysis.log 2>&1
echo "ANALYSIS exit $?" >> RESULTS_H68/run.log
echo H68_DONE >> RESULTS_H68/run.log
