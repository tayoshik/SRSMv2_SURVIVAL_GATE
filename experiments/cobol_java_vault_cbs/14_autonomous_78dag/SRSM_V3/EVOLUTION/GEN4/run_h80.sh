#!/bin/bash
# H80 updates vs repetition: D3, D5 x seeds 6-10 at 24,000 updates on 262,144 items (H81 stream extended), 2 lanes, then the frozen analysis.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 PY
mkdir -p RESULTS_H80
ulimit -v 3000000   # fail inside a lane rather than exhaust the shared WSL VM
one() {
  echo "START $1 s$2 $(date -Is)" >> RESULTS_H80/run.log
  $PY ld_h80.py "$1" "$2" > "RESULTS_H80/H68_$1_s$2.log" 2>&1
  echo "END $1 s$2 exit $? $(date -Is)" >> RESULTS_H80/run.log
}
export -f one
for S in 6 7 8 9 10; do for C in D3 D5; do echo "$C $S"; done; done | xargs -P 2 -L 1 bash -c 'one $0 $1'
OMP_NUM_THREADS=6 OPENBLAS_NUM_THREADS=6 $PY h80_analysis.py >> RESULTS_H80/analysis.log 2>&1
echo "ANALYSIS exit $?" >> RESULTS_H80/run.log
echo H80_DONE >> RESULTS_H80/run.log
