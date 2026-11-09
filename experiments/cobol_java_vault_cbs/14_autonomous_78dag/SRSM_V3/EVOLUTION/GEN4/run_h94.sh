#!/bin/bash
# H94: smoke test (gate -4, 500 updates, must reproduce H88 s6 step 500), then 4 SF2 runs D3 seeds 6-9 with far_gate init 0, serial,
# 1 lane (RSS guard 1,800 MB), then analysis; hard cap 420 min from the smoke start.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
ulimit -v 6000000
mkdir -p RESULTS_H94 RESULTS_H94_SMOKE
DEADLINE=$(( $(date +%s) + 420 * 60 ))
left() { echo $(( DEADLINE - $(date +%s) )); }
L=RESULTS_H94/run.log
echo "H94_START $(date -Is)" >> $L
H94_GATE_INIT=-4 H94_STEPS=500 H94_RES=RESULTS_H94_SMOKE timeout "$(left)" $PY ld_h94.py D3 6 > RESULTS_H94_SMOKE/smoke.log 2>&1
echo "SMOKE exit $? $(date -Is)" >> $L
$PY - >> $L 2>&1 <<'EOF'
import json, sys
a = json.load(open("RESULTS_H94_SMOKE/H68_D3_s6.json"))["curve"][0]
b = json.load(open("RESULTS_H88/H68_D3_s6.json"))["curve"][0]
diff = {k: (a[k], b[k]) for k in b if k != "s" and a.get(k) != b[k]}
print("SMOKE_MATCH" if not diff and a["step"] == 500 else f"SMOKE_MISMATCH {diff}")
sys.exit(0 if not diff else 3)
EOF
[ $? -eq 0 ] || { echo "STOP smoke mismatch" >> $L; echo H94_DONE >> $L; exit 0; }
for s in 6 7 8 9; do
  echo "START D3 s$s $(date -Is)" >> $L
  timeout "$(left)" $PY ld_h94.py D3 $s > RESULTS_H94/H68_D3_s$s.log 2>&1
  rc=$?
  echo "END D3 s$s exit $rc $(date -Is)" >> $L
  [ $rc -eq 124 ] && { echo "INCOMPLETE (420 min cap)" >> $L; break; }
done
timeout "$(left)" $PY h94_analysis.py > RESULTS_H94/analysis.log 2>&1
echo "ANALYSIS exit $? $(date -Is)" >> $L
echo H94_DONE >> $L
