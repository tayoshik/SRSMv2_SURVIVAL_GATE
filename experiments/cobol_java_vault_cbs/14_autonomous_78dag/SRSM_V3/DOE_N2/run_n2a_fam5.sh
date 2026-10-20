#!/usr/bin/env bash
# DOE-N2-A FAM5 phase (unsealing): only after PRIMARY_RESULTS.json is committed and PRIMARY_FREEZE.json written
# (doe_n2_run.py and doe_n2_analyze.py refuse otherwise). Sharded FAM5 evaluation of every arm x seed -> uncontended
# latency (C-P2) -> FAM5 analysis -> FINAL_STATE.json. Idempotent.
# Detached use (inside WSL, from DOE_N2/): setsid nohup bash run_n2a_fam5.sh > /dev/null 2>&1 < /dev/null &
if [ -n "${GIT_DIR}${GIT_WORK_TREE}" ]; then echo "REFUSE"; exit 9; fi
N2=/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/DOE_N2
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
cd "$N2" || exit 1
exec >> RESULTS/run_n2a.log 2>&1 < /dev/null
trap '' HUP
[ -f RESULTS/PRIMARY_FREEZE.json ] || { echo "N2A-FAM5 REFUSED: no PRIMARY_FREEZE.json"; exit 1; }
SEEDS="20262001 20262002 20262003"; NS=4
ts() { date -u +%FT%TZ; }
n_eval() { pgrep -fc "doe_n2_run.py eval"; }
eval_corpus() {
  local pids=() k
  for k in $(seq 0 $((NS - 1))); do
    ( exec 9>RESULTS/.evlock; flock 9
      while [ "$(n_eval)" -ge 6 ]; do sleep 30; done
      OMP_NUM_THREADS=1 $PY doe_n2_run.py eval "$1" "$2" fam5 "$k" "$NS" > "RESULTS/out/eval_$1_s$2_fam5_$k.out" 2>&1 &
      local p=$!; sleep 5; flock -u 9; wait $p ) &
    pids+=($!)
  done
  wait "${pids[@]}"
  $PY doe_n2_run.py merge "$1" "$2" fam5 "$NS" > "RESULTS/out/merge_$1_s$2_fam5.out" 2>&1
  local rc=$?; echo "N2A eval+merge $1 s$2 fam5 rc=$rc $(ts)"; return $rc
}
echo "N2A-FAM5-UNSEAL start $(ts)"
for a in SF2 T_GLOBAL T_GLOBAL_PM; do for s in $SEEDS; do eval_corpus $a $s & done; done
eval_corpus T_LOCAL 20262001 &
wait
OMP_NUM_THREADS=1 $PY doe_n2_run.py latency > RESULTS/out/latency.out 2>&1
echo "N2A latency rc=$? $(ts)"
$PY doe_n2_analyze.py fam5 RESULTS > RESULTS/out/fam5_analysis.out 2>&1
echo "N2A-FINAL rc=$? $(ts)"
