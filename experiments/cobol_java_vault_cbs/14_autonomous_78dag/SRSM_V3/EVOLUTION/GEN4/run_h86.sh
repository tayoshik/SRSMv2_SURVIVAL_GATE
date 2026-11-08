#!/bin/bash
# H86 2L budget extension: D3, D5 x seeds 6-10 at 48,000 updates on MT-SUBJ-v3-DIST-2L, H60 ON, 2 lanes, then the frozen analysis.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 PY
mkdir -p RESULTS_H86
ulimit -v 3000000   # fail inside a lane rather than exhaust the shared WSL VM
one() {
  echo "START $1 s$2 $(date -Is)" >> RESULTS_H86/run.log
  $PY ld_h86.py "$1" "$2" > "RESULTS_H86/H68_$1_s$2.log" 2>&1
  echo "END $1 s$2 exit $? $(date -Is)" >> RESULTS_H86/run.log
}
export -f one
for S in 6 7 8 9 10; do for C in D3 D5; do echo "$C $S"; done; done | xargs -P 2 -L 1 bash -c 'one $0 $1'
OMP_NUM_THREADS=6 OPENBLAS_NUM_THREADS=6 $PY h86_analysis.py >> RESULTS_H86/analysis.log 2>&1
echo "ANALYSIS exit $?" >> RESULTS_H86/run.log
echo H86_DONE >> RESULTS_H86/run.log
