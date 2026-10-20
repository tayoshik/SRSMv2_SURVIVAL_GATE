#!/usr/bin/env bash
# DOE-N2-A PRIMARY phase: training (3 paired seeds x SF2 / T_GLOBAL / T_GLOBAL_PM + T_LOCAL 1 seed) -> sharded TEST
# evaluation -> mechanical primary analysis (PRIMARY_RESULTS.json). FAM5 is NOT evaluated here (run_n2a_fam5.sh,
# only after PRIMARY_RESULTS.json is committed and PRIMARY_FREEZE.json written).
# Idempotent: completed trainings / shards are skipped, so rerunning after a crash or WSL restart resumes.
# v2 (operational change O1, RUN_OPERATIONS_LOG.md): memory-aware evaluation concurrency. A further evaluation worker starts
# only if MemAvailable >= 2000 MB (and at most 2 while any training runs, 6 after). No model, data, metric or threshold change.
# Detached use (inside WSL, from DOE_N2/): setsid nohup bash run_n2a_v2.sh > /dev/null 2>&1 < /dev/null &
if [ -n "${GIT_DIR}${GIT_WORK_TREE}" ]; then echo "REFUSE"; exit 9; fi
N2=/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/DOE_N2
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
cd "$N2" || exit 1
mkdir -p RESULTS/out
exec >> RESULTS/run_n2a.log 2>&1 < /dev/null
trap '' HUP
SEEDS="20262001 20262002 20262003"; NS=4
ts() { date -u +%FT%TZ; }
n_train() { pgrep -fc "doe_n2_run.py train"; }
n_eval() { pgrep -fc "doe_n2_run.py eval"; }
eval_limit() { if [ "$(n_train)" -gt 0 ]; then echo 2; else echo 6; fi; }   # memory: WSL ~7 GB
mem_avail() { awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
slot_free() { local n; n=$(n_eval); [ "$n" -lt "$(eval_limit)" ] && { [ "$n" -eq 0 ] || [ "$(mem_avail)" -ge 2000 ]; }; }
train() {  # ARM SEED
  OMP_NUM_THREADS=8 $PY doe_n2_run.py train "$1" "$2" > "RESULTS/out/train_$1_s$2.out" 2>&1
  local rc=$?; echo "N2A train $1 s$2 rc=$rc $(ts)"; return $rc
}
eval_corpus() {  # ARM SEED CORPUS  (NS shards under a global concurrency limit, then merge)
  local pids=() k
  for k in $(seq 0 $((NS - 1))); do
    ( exec 9>RESULTS/.evlock; flock 9
      until slot_free; do sleep 30; done
      OMP_NUM_THREADS=1 $PY doe_n2_run.py eval "$1" "$2" "$3" "$k" "$NS" > "RESULTS/out/eval_$1_s$2_$3_$k.out" 2>&1 &
      local p=$!; sleep 5; flock -u 9; wait $p ) &
    pids+=($!)
  done
  wait "${pids[@]}"
  $PY doe_n2_run.py merge "$1" "$2" "$3" "$NS" > "RESULTS/out/merge_$1_s$2_$3.out" 2>&1
  local rc=$?; echo "N2A eval+merge $1 s$2 $3 rc=$rc $(ts)"; return $rc
}
echo "N2A-START primary phase (run_n2a_v2.sh) $(ts)"
( for s in $SEEDS; do train SF2 $s || { echo "N2A-FAIL lane1 SF2 s$s $(ts)"; exit 1; }; eval_corpus SF2 $s test & done; wait ) &
L1=$!
( for s in $SEEDS; do
    for a in T_GLOBAL T_GLOBAL_PM; do train $a $s || { echo "N2A-FAIL lane2 $a s$s $(ts)"; exit 1; }; eval_corpus $a $s test & done
  done
  train T_LOCAL 20262001 || { echo "N2A-FAIL lane2 T_LOCAL $(ts)"; exit 1; }; eval_corpus T_LOCAL 20262001 test &
  wait ) &
L2=$!
wait $L1; R1=$?; wait $L2; R2=$?
if [ $R1 -ne 0 ] || [ $R2 -ne 0 ]; then echo "N2A-STOP lane failure ($R1/$R2) - primary analysis not run $(ts)"; exit 1; fi
missing=0
for a in SF2 T_GLOBAL T_GLOBAL_PM; do for s in $SEEDS; do [ -f "RESULTS/N2_${a}_s${s}_test_scores.jsonl" ] || missing=1; done; done
[ -f RESULTS/N2_T_LOCAL_s20262001_test_scores.jsonl ] || missing=1
if [ $missing -ne 0 ]; then echo "N2A-STOP missing TEST score files - primary analysis not run $(ts)"; exit 1; fi
$PY doe_n2_analyze.py primary RESULTS > RESULTS/out/primary_analysis.out 2>&1
echo "N2A-PRIMARY-ANALYSIS rc=$? $(ts)  (next: commit PRIMARY_RESULTS.json, write PRIMARY_FREEZE.json, then run_n2a_fam5.sh)"
