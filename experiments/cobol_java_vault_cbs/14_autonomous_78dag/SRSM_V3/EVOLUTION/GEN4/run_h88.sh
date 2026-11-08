#!/bin/bash
# H88: speed trial, then (if start_ok) 4 SF2 runs D3 seeds 6-9 serial in 1 lane, then analysis; hard cap 360 min from the trial start.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
SCRATCH="${H88_SCRATCH:?set H88_SCRATCH to a writable scratch directory (was a session-local path)}"
mkdir -p RESULTS_H88
ulimit -v 6000000   # 1 lane; fail inside the lane rather than exhaust the shared WSL VM
DEADLINE=$(( $(date +%s) + 360 * 60 ))
left() { echo $(( DEADLINE - $(date +%s) )); }
echo "TRIAL_START $(date -Is)" >> RESULTS_H88/run.log
timeout 1200 $PY h88_trial.py "$SCRATCH" > RESULTS_H88/trial.log 2>&1
echo "TRIAL_END exit $? $(date -Is)" >> RESULTS_H88/run.log
grep -q '"start_ok": true' RESULTS_H88/H88_TRIAL.json 2>/dev/null || { echo "NOT_STARTED (budget rule)" >> RESULTS_H88/run.log; echo H88_DONE >> RESULTS_H88/run.log; exit 0; }
for s in 6 7 8 9; do
  echo "START D3 s$s $(date -Is)" >> RESULTS_H88/run.log
  timeout "$(left)" $PY ld_h88.py D3 $s > RESULTS_H88/H68_D3_s$s.log 2>&1
  rc=$?
  echo "END D3 s$s exit $rc $(date -Is)" >> RESULTS_H88/run.log
  [ $rc -eq 124 ] && { echo "INCOMPLETE (360 min cap)" >> RESULTS_H88/run.log; echo H88_DONE >> RESULTS_H88/run.log; exit 0; }
done
H87=""
grep -q '"with_h87": true' RESULTS_H88/H88_TRIAL.json && H87="--with-h87"
timeout "$(left)" $PY h88_analysis.py $H87 > RESULTS_H88/analysis.log 2>&1
echo "ANALYSIS exit $? $(date -Is)" >> RESULTS_H88/run.log
echo H88_DONE >> RESULTS_H88/run.log
