#!/bin/bash
# H87 IPER collision diagnostic: inference only on H85 and H86 checkpoints, 1 lane (run after H86 analysis).
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
mkdir -p RESULTS_H87
ulimit -v 3000000   # fail inside the lane rather than exhaust the shared WSL VM
grep -q H86_DONE RESULTS_H86/run.log || { echo "STOP: H86 not done" >> RESULTS_H87/run.log; exit 1; }
echo "START $(date -Is)" >> RESULTS_H87/run.log
$PY h87_analysis.py >> RESULTS_H87/analysis.log 2>&1
echo "ANALYSIS exit $? $(date -Is)" >> RESULTS_H87/run.log
echo H87_DONE >> RESULTS_H87/run.log
