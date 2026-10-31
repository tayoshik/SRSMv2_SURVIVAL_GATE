#!/bin/bash
# LD-MT frozen escalation (card a8c1572): 0/8 phase-1 cells LEARNABLE -> one cell (A-, B 524,288, C 48,000, D-), TG seed 1.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=2
echo "START ESC $(date -Is)" >> RESULTS_LDMT/phase1.log
$PY ld_mt.py TG ESC 1 > RESULTS_LDMT/LDMT_TG_ESC_s1.log 2>&1
echo "END ESC exit $? $(date -Is)" >> RESULTS_LDMT/phase1.log
