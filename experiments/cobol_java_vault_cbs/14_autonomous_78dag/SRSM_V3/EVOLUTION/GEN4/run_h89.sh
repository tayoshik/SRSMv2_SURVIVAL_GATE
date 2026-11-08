#!/bin/bash
# H89: 4 SF2 runs D3 seeds 6-9 at 48,000, serial in 1 lane (RSS guard 1,800 MB), then analysis; hard cap 900 min from the first run.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
ulimit -v 6000000   # 1 lane; fail inside the lane rather than exhaust the shared WSL VM
mkdir -p RESULTS_H89
DEADLINE=$(( $(date +%s) + 900 * 60 ))
left() { echo $(( DEADLINE - $(date +%s) )); }
echo "H89_START $(date -Is)" >> RESULTS_H89/run.log
for s in 6 7 8 9; do
  echo "START D3 s$s $(date -Is)" >> RESULTS_H89/run.log
  timeout "$(left)" $PY ld_h89.py D3 $s > RESULTS_H89/H68_D3_s$s.log 2>&1
  rc=$?
  echo "END D3 s$s exit $rc $(date -Is)" >> RESULTS_H89/run.log
  [ $rc -eq 124 ] && { echo "INCOMPLETE (900 min cap)" >> RESULTS_H89/run.log; echo H89_DONE >> RESULTS_H89/run.log; exit 0; }
done
timeout "$(left)" $PY h89_analysis.py > RESULTS_H89/analysis.log 2>&1
echo "ANALYSIS exit $? $(date -Is)" >> RESULTS_H89/run.log
echo H89_DONE >> RESULTS_H89/run.log
