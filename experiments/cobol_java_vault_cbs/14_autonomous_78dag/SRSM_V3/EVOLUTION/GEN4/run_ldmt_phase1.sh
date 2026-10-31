#!/bin/bash
# LD-MT phase 1: the 8 TG seed-1 cells in card order (run spec in GEN4_HYPOTHESES.md, 37fdd1f). One lane.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=2
mkdir -p RESULTS_LDMT
for C in "A-B-C-D-" "A+B-C-D+" "A-B+C-D+" "A+B+C-D-" "A-B-C+D+" "A+B-C+D-" "A-B+C+D-" "A+B+C+D+"; do
  [ -f "RESULTS_LDMT/LDMT_TG_${C}_s1.json" ] && continue
  echo "START $C $(date -Is)" >> RESULTS_LDMT/phase1.log
  $PY ld_mt.py TG "$C" 1 > "RESULTS_LDMT/LDMT_TG_${C}_s1.log" 2>&1
  echo "END $C exit $? $(date -Is)" >> RESULTS_LDMT/phase1.log
done
echo PHASE1_DONE >> RESULTS_LDMT/phase1.log
