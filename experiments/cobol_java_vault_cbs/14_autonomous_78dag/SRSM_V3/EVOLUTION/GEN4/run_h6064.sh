#!/bin/bash
# H60 x H64 DOE: 6 new runs, seed 1 (card a1c6a46; owner approval 2026-11-01). OFF x BASE reused from phase 1.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
export OMP_NUM_THREADS=2
mkdir -p RESULTS_H6064
for R in "L04A ON BASE" "L30C ON BASE" "L04A OFF IMP" "L30C OFF IMP" "L04A ON IMP" "L30C ON IMP"; do
  set -- $R
  T="H6064_$1_$2_$3_s1"
  [ -f "RESULTS_H6064/$T.json" ] && continue
  echo "START $T $(date -Is)" >> RESULTS_H6064/run.log
  $PY ld_h6064.py $1 $2 $3 1 > "RESULTS_H6064/$T.log" 2>&1
  echo "END $T exit $? $(date -Is)" >> RESULTS_H6064/run.log
done
echo H6064_DONE >> RESULTS_H6064/run.log
