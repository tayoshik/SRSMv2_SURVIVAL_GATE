#!/bin/bash
# H61 x H63 ladder phase 1: 8 cells, T_GLOBAL seed 1 (amendment 425a117). Only gate-PASS cells train (ld_ladder.py asserts).
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=2
mkdir -p RESULTS_LADDER
for C in L04C L04A L08C L08A L16C L16A L30C L30A; do
  [ -f "RESULTS_LADDER/LADDER_TG_${C}_s1.json" ] && continue
  echo "START $C $(date -Is)" >> RESULTS_LADDER/phase1.log
  $PY ld_ladder.py "$C" 1 > "RESULTS_LADDER/LADDER_TG_${C}_s1.log" 2>&1
  echo "END $C exit $? $(date -Is)" >> RESULTS_LADDER/phase1.log
done
echo PHASE1_DONE >> RESULTS_LADDER/phase1.log
