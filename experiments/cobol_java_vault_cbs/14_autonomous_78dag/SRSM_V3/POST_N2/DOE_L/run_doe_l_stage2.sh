#!/usr/bin/env bash
# DOE-L Stage 2: cross-architecture validation. The two protocols selected mechanically in STAGE1_RESULTS.json
# ("selected_for_stage2") x {SF2, T_GLOBAL, T_GLOBAL_PM}, fresh paired seed 20263101, development data only.
# Two lanes (O-L1, memory: SF2 training peaks ~3.5 GB, so never two SF2 trainings at once): lane A = SF2 jobs in
# sequence, lane B = T_GLOBAL_PM / T_GLOBAL jobs in sequence; 8 threads each; each job: train -> DEV_VAL eval
# (2 shards) -> merge. Idempotent / crash-resumable.
# Start only after STAGE1_RESULTS.json is committed.
# Detached use (inside WSL, from DOE_L/): setsid nohup bash run_doe_l_stage2.sh > /dev/null 2>&1 < /dev/null &
if [ -n "${GIT_DIR}${GIT_WORK_TREE}" ]; then echo "REFUSE"; exit 9; fi
L=/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/POST_N2/DOE_L
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
cd "$L" || exit 1
[ -f STAGE1_RESULTS.json ] || { echo "STOP: STAGE1_RESULTS.json missing"; exit 1; }
mkdir -p RESULTS/out
exec >> RESULTS/run_doe_l.log 2>&1 < /dev/null
trap '' HUP
SEED=$($PY -c 'import json;print(json.load(open("TRAINING_PROTOCOLS.json"))["seeds"]["stage2_and_rescue"])') || exit 1
SEL=$($PY -c 'import json;print(" ".join(json.load(open("STAGE1_RESULTS.json"))["selected_for_stage2"]))') || exit 1
ts() { date -u +%FT%TZ; }
set -- $SEL  # $1, $2 = the two selected protocols
QA=RESULTS/.stage2_queue_A; QB=RESULTS/.stage2_queue_B
[ -f "$QA" ] || printf '%s\n' "SF2 $2" "SF2 $1" > "$QA"
[ -f "$QB" ] || printf '%s\n' "T_GLOBAL_PM $1" "T_GLOBAL_PM $2" "T_GLOBAL $1" "T_GLOBAL $2" > "$QB"
next() { ( flock 9; j=$(head -1 "$1"); [ -n "$j" ] && sed -i '1d' "$1"; echo "$j" ) 9>RESULTS/.qlock2; }
job() {  # ARM PID
  OMP_NUM_THREADS=8 $PY doe_l_run.py train "$1" $SEED "$2" > "RESULTS/out/train_$1_$2_s$SEED.out" 2>&1; local rc=$?
  echo "DOEL2 train $1 s$SEED $2 rc=$rc $(ts)"; [ $rc -eq 0 ] || return $rc
  for k in 0 1; do OMP_NUM_THREADS=1 $PY doe_l_run.py eval "$1" $SEED "$2" $k 2 > "RESULTS/out/eval_$1_$2_s${SEED}_$k.out" 2>&1 & done; wait
  $PY doe_l_run.py merge "$1" $SEED "$2" 2 > "RESULTS/out/merge_$1_$2_s$SEED.out" 2>&1; rc=$?
  echo "DOEL2 eval+merge $1 s$SEED $2 rc=$rc $(ts)"; return $rc
}
worker() { local j; while j=$(next "$1") && [ -n "$j" ]; do job $j || echo "DOEL2-FAIL $j $(ts)"; done; }
echo "DOEL-STAGE2-START protocols=[$SEL] seed=$SEED lanes=2 $(ts)"
worker "$QA" & worker "$QB" &
wait
echo "DOEL-STAGE2-DONE $(ts)"
