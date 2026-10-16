#!/usr/bin/env bash
# DOE-N1 hostile review B chain (owner-authorised 2026-10-17; preregistration HOSTILE/B_PREREGISTRATION.md).
#   lane 1: B1 T_GLOBAL_PM train (12 threads) -> eval original test + fresh corpus
#   lane 2 (in parallel, 1 thread each): fresh-corpus eval of the original T_GLOBAL, T_LOCAL, SF2 checkpoints
#   gate:   b_analysis.py --gate-b1 -> if C1/C2 fail (PARAMETER_MATCH_CONFOUNDED) stop before B2
#   B2:     SF2_S2 + T_GLOBAL_S2 train in parallel (8 threads each) -> eval original test + fresh corpus
# Detached use (inside WSL, from SRSM_V3/): setsid nohup bash DOE_N1/HOSTILE/run_b.sh > /dev/null 2>&1 < /dev/null &
if [ -n "${GIT_DIR}${GIT_WORK_TREE}" ]; then echo "REFUSE"; exit 9; fi
N1=/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/DOE_N1
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
cd "$N1" || exit 1
mkdir -p HOSTILE_B/RESULTS FRESH1/RESULTS
exec >> HOSTILE_B/run_b.log 2>&1 < /dev/null
trap '' HUP
ts() { date -u +%FT%TZ; }
step() {  # step THREADS MODE ARM DATA OUT
  OMP_NUM_THREADS=$1 $PY HOSTILE/b_run.py "$2" "$3" "$4" "$5" > "$5/N1_$3_$2.out" 2>&1
  local rc=$?; grep -v USDT "$5/N1_$3_$2.out" | tail -2 | cut -c1-200; echo "B $3 $2 $4 rc=$rc $(ts)"; return $rc
}
copyck() {  # copyck ARM SRC_DIR -> FRESH1/RESULTS, verified against the train meta's checkpoint sha256
  cp "$2/N1_$1.pt" FRESH1/RESULTS/ || return 1
  want=$($PY -c "import json;print(json.load(open('$2/N1_$1_train_meta.json'))['checkpoint_sha256'])")
  got=$(sha256sum "FRESH1/RESULTS/N1_$1.pt" | cut -d' ' -f1)
  [ "$want" = "$got" ] && echo "B copy $1 sha ok" || { echo "B copy $1 SHA MISMATCH"; return 1; }
}
echo "B-START $(ts)"
( step 12 train T_GLOBAL_PM DATA HOSTILE_B/RESULTS && step 12 eval T_GLOBAL_PM DATA HOSTILE_B/RESULTS \
  && copyck T_GLOBAL_PM HOSTILE_B/RESULTS && step 1 eval T_GLOBAL_PM FRESH1/DATA FRESH1/RESULTS ) &
L1=$!
( for a in T_GLOBAL T_LOCAL SF2; do copyck $a RESULTS && step 1 eval $a FRESH1/DATA FRESH1/RESULTS; done ) &
L2=$!
wait $L1; R1=$?
wait $L2
if [ $R1 -ne 0 ]; then echo "B-STOP lane1 failed rc=$R1 $(ts)"; exit 1; fi
$PY HOSTILE/b_analysis.py --gate-b1; G=$?
if [ $G -eq 3 ]; then echo "B-STOP PARAMETER_MATCH_CONFOUNDED: B2 not started (owner decides) $(ts)"; exit 0; fi
echo "B2-START $(ts)"
( step 8 train SF2_S2 DATA HOSTILE_B/RESULTS && step 8 eval SF2_S2 DATA HOSTILE_B/RESULTS \
  && copyck SF2_S2 HOSTILE_B/RESULTS && step 1 eval SF2_S2 FRESH1/DATA FRESH1/RESULTS ) &
( step 8 train T_GLOBAL_S2 DATA HOSTILE_B/RESULTS && step 8 eval T_GLOBAL_S2 DATA HOSTILE_B/RESULTS \
  && copyck T_GLOBAL_S2 HOSTILE_B/RESULTS && step 1 eval T_GLOBAL_S2 FRESH1/DATA FRESH1/RESULTS ) &
wait
$PY HOSTILE/b_analysis.py
echo "B-DONE $(ts)"
