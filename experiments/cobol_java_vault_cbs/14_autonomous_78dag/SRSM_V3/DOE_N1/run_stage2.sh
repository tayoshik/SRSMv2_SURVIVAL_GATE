#!/usr/bin/env bash
# DOE-N1 stage 2 relaunch (detached): SF2 + T_LOCAL in parallel, then S* after T_LOCAL if S_STAR_TIMING says TRAIN.
# Same commands / threads / order as ab85cf8; S* uncontended timing is NOT rerun.
N1=/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/DOE_N1
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
cd "$N1" || exit 1
exec >> stage2.log 2>&1 < /dev/null
trap '' HUP
step() { OMP_NUM_THREADS=8 $PY doe_n1_run.py "$1" "$2" DATA RESULTS > "RESULTS/N1_$2_$1.out" 2>&1
  local rc=$?; grep -v USDT "RESULTS/N1_$2_$1.out" | tail -2 | cut -c1-200; echo "S2 $2 $1 rc=$rc $(date -u +%FT%TZ)"; return $rc; }
echo "S2-RELAUNCH SF2 + T_LOCAL (detached) $(date -u +%FT%TZ)"
( step train SF2 && step eval SF2 ) &
( step train T_LOCAL && step eval T_LOCAL
  if grep -q '"decision": "TRAIN"' S_STAR_TIMING.json; then echo "S2 S_STAR start $(date -u +%FT%TZ)"; step train S_STAR && step eval S_STAR
  else echo "S2 S_STAR BLOCKED_COST $(date -u +%FT%TZ)"; fi ) &
wait
echo "S2-DONE $(date -u +%FT%TZ)"
