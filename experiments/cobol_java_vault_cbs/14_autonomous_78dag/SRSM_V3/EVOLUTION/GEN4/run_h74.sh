#!/bin/bash
# H74 seed replication: seeds 2-5 x D1-D5 with the unchanged H68 trainer, 2 lanes, then the frozen analysis.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 PY
mkdir -p RESULTS_H74
ulimit -v 3000000   # fail inside a lane rather than exhaust the shared WSL VM
one() {
  echo "START $1 s$2 $(date -Is)" >> RESULTS_H74/run.log
  $PY ld_h68.py "$1" "$2" > "RESULTS_H68/H68_$1_s$2.log" 2>&1
  echo "END $1 s$2 exit $? $(date -Is)" >> RESULTS_H74/run.log
}
export -f one
for S in 2 3 4 5; do for C in D1 D2 D3 D4 D5; do echo "$C $S"; done; done | xargs -P 2 -L 1 bash -c 'one $0 $1'
OMP_NUM_THREADS=6 OPENBLAS_NUM_THREADS=6 $PY h74_analysis.py >> RESULTS_H74/analysis.log 2>&1
echo "ANALYSIS exit $?" >> RESULTS_H74/run.log
echo H74_DONE >> RESULTS_H74/run.log
