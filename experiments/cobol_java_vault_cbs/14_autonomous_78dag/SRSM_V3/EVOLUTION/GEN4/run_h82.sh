#!/bin/bash
# H82 transition check: D3 s6 and D5 s8 rerun to 36,000 updates on the H81 training items, 2 lanes, then the frozen analysis.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 PY
mkdir -p RESULTS_H82
ulimit -v 3000000   # fail inside a lane rather than exhaust the shared WSL VM
one() {
  echo "START $1 s$2 $(date -Is)" >> RESULTS_H82/run.log
  $PY ld_h82.py "$1" "$2" > "RESULTS_H82/H68_$1_s$2.log" 2>&1
  echo "END $1 s$2 exit $? $(date -Is)" >> RESULTS_H82/run.log
}
export -f one
printf "D3 6\nD5 8\n" | xargs -P 2 -L 1 bash -c 'one $0 $1'
OMP_NUM_THREADS=6 OPENBLAS_NUM_THREADS=6 $PY h82_analysis.py >> RESULTS_H82/analysis.log 2>&1
echo "ANALYSIS exit $?" >> RESULTS_H82/run.log
echo H82_DONE >> RESULTS_H82/run.log
