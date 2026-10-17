#!/usr/bin/env bash
# DOE-N1 hostile review B2 relaunch (B2 only; B1 and fresh-corpus evaluations are complete and unchanged).
# Fail-closed gate: B2 starts only if b_analysis.py --gate-b1 exits 0 (C1 and C2 not failed, no crash).
# Then SF2_S2 + T_GLOBAL_S2 train in parallel (8 threads each) -> eval original test + FRESH1 -> final analysis.
# Detached use (inside WSL, from SRSM_V3/): setsid nohup bash DOE_N1/HOSTILE/run_b2.sh > /dev/null 2>&1 < /dev/null &
if [ -n "${GIT_DIR}${GIT_WORK_TREE}" ]; then echo "REFUSE"; exit 9; fi
N1=/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/DOE_N1
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
cd "$N1" || exit 1
exec >> HOSTILE_B/run_b.log 2>&1 < /dev/null
trap '' HUP
ts() { date -u +%FT%TZ; }
step() {  # step THREADS MODE ARM DATA OUT
  OMP_NUM_THREADS=$1 $PY HOSTILE/b_run.py "$2" "$3" "$4" "$5" > "$5/N1_$3_$2.out" 2>&1
  local rc=$?; grep -v USDT "$5/N1_$3_$2.out" | tail -2 | cut -c1-200; echo "B $3 $2 $4 rc=$rc $(ts)"; return $rc
}
copyck() {
  cp "$2/N1_$1.pt" FRESH1/RESULTS/ || return 1
  want=$($PY -c "import json;print(json.load(open('$2/N1_$1_train_meta.json'))['checkpoint_sha256'])")
  got=$(sha256sum "FRESH1/RESULTS/N1_$1.pt" | cut -d' ' -f1)
  [ "$want" = "$got" ] && echo "B copy $1 sha ok" || { echo "B copy $1 SHA MISMATCH"; return 1; }
}
echo "B2-RELAUNCH $(ts)"
$PY HOSTILE/b_analysis.py --gate-b1; G=$?
if [ $G -ne 0 ]; then echo "B2-STOP gate exit $G (fail-closed) $(ts)"; exit 0; fi
( step 8 train SF2_S2 DATA HOSTILE_B/RESULTS && step 8 eval SF2_S2 DATA HOSTILE_B/RESULTS \
  && copyck SF2_S2 HOSTILE_B/RESULTS && step 1 eval SF2_S2 FRESH1/DATA FRESH1/RESULTS ) &
( step 8 train T_GLOBAL_S2 DATA HOSTILE_B/RESULTS && step 8 eval T_GLOBAL_S2 DATA HOSTILE_B/RESULTS \
  && copyck T_GLOBAL_S2 HOSTILE_B/RESULTS && step 1 eval T_GLOBAL_S2 FRESH1/DATA FRESH1/RESULTS ) &
wait
$PY HOSTILE/b_analysis.py
echo "B-DONE $(ts)"
