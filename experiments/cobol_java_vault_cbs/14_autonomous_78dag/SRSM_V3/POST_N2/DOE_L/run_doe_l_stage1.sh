#!/usr/bin/env bash
# DOE-L Stage 1: T_GLOBAL sentinel, 8 Resolution-IV protocol cells (P1-P8), seed 20263001, development data only.
# 3 workers (8 threads each) pull cells from a queue ordered by expected cost; each cell: train -> DEV_VAL eval
# (2 shards, 1 thread each) -> merge. Then the mechanical Stage-1 analysis (doe_l_stage1_analyze.py), once.
# Start only after the DOE-N2-A final freeze. Idempotent (completed trainings / shards are skipped).
# Detached use (inside WSL, from DOE_L/): setsid nohup bash run_doe_l_stage1.sh > /dev/null 2>&1 < /dev/null &
if [ -n "${GIT_DIR}${GIT_WORK_TREE}" ]; then echo "REFUSE"; exit 9; fi
L=/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/POST_N2/DOE_L
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
cd "$L" || exit 1
mkdir -p RESULTS/out
exec >> RESULTS/run_doe_l.log 2>&1 < /dev/null
trap '' HUP
SEED=20263001; ARM=T_GLOBAL
ts() { date -u +%FT%TZ; }
QUEUE=RESULTS/.stage1_queue
[ -f "$QUEUE" ] || printf 'P5\nP8\nP2\nP3\nP6\nP7\nP1\nP4\n' > "$QUEUE"
next() { ( flock 9; p=$(head -1 "$QUEUE"); [ -n "$p" ] && sed -i '1d' "$QUEUE"; echo "$p" ) 9>RESULTS/.qlock; }
cell() {  # PID
  OMP_NUM_THREADS=8 $PY doe_l_run.py train $ARM $SEED "$1" > "RESULTS/out/train_$1.out" 2>&1; local rc=$?
  echo "DOEL train $ARM s$SEED $1 rc=$rc $(ts)"; [ $rc -eq 0 ] || return $rc
  for k in 0 1; do OMP_NUM_THREADS=1 $PY doe_l_run.py eval $ARM $SEED "$1" $k 2 > "RESULTS/out/eval_$1_$k.out" 2>&1 & done; wait
  $PY doe_l_run.py merge $ARM $SEED "$1" 2 > "RESULTS/out/merge_$1.out" 2>&1; rc=$?
  echo "DOEL eval+merge $ARM s$SEED $1 rc=$rc $(ts)"; return $rc
}
worker() { local p; while p=$(next) && [ -n "$p" ]; do cell "$p" || echo "DOEL-FAIL $p $(ts)"; done; }
echo "DOEL-STAGE1-START $(ts)"
worker & worker & worker &
wait
missing=0
for p in P1 P2 P3 P4 P5 P6 P7 P8; do [ -f "RESULTS/L_${ARM}_s${SEED}_${p}_devval_scores.jsonl" ] || missing=1; done
if [ $missing -ne 0 ]; then echo "DOEL-STAGE1-STOP missing cells - analysis not run $(ts)"; exit 1; fi
$PY doe_l_stage1_analyze.py > RESULTS/out/stage1_analysis.out 2>&1
echo "DOEL-STAGE1-ANALYSIS rc=$? $(ts)"
