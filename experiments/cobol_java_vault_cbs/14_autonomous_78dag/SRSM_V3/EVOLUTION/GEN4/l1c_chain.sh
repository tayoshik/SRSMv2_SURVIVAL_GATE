#!/bin/bash
# L1 confirmation chain (GEN4/L1_CONFIRM_CARD.md). Idempotent, as s1_chain.sh: resume test, then runs in card order, then evaluation.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
ulimit -v 6000000
O=RESULTS_L1C; T=RESULTS_L1C_RESUMETEST
mkdir -p $O $T
L=$O/chain.log
echo "CHAIN_START $(date -Is)" >> $L
# 1. resume test (seed 99, shiftqkv, 1,000 updates): continuous vs stop at 500 + resume
if [ ! -f $O/RESUME_OK ] && [ ! -f $O/RESUME_FAIL ]; then
  rm -rf $T/a $T/b
  $PY l1_train.py shiftqkv 99 $T/a --steps 1000 > $T/a.log 2>&1
  $PY l1_train.py shiftqkv 99 $T/b --steps 1000 --stop-at 500 > $T/b1.log 2>&1
  $PY l1_train.py shiftqkv 99 $T/b --steps 1000 --resume > $T/b2.log 2>&1
  ha=$(grep '"done"' $T/a/run.log | sed 's/.*state_hash": "\([0-9a-f]*\)".*/\1/')
  hb=$(grep '"done"' $T/b/run.log | sed 's/.*state_hash": "\([0-9a-f]*\)".*/\1/')
  if [ -n "$ha" ] && [ "$ha" = "$hb" ]; then echo "$ha" > $O/RESUME_OK; echo "RESUME_TEST PASS $ha $(date -Is)" >> $L
  else echo "a=$ha b=$hb" > $O/RESUME_FAIL; echo "RESUME_TEST FAIL a=$ha b=$hb $(date -Is)" >> $L; fi
fi
# 2. confirmation runs in card order
for run in "shiftqkv 30" "tg 30" "shiftqkv 31" "shiftqkv 32" "tg 31" "shiftqkv 33"; do
  set -- $run
  tag="L1_$1_s$2"
  [ -f $O/$tag.pt ] && continue
  if [ -f $O/${tag}_ckpt.pt ]; then
    if [ -f $O/RESUME_OK ]; then
      echo "RESUME $tag $(date -Is)" >> $L
      $PY l1_train.py $1 $2 $O --resume > $O/$tag.log 2>&1
    else
      n=$(grep -c "RESTART_FROM_SCRATCH $tag" $L)
      if [ "$n" -ge 1 ]; then echo "STOP restart exhausted for $tag $(date -Is)" >> $L; echo CHAIN_STOP >> $L; exit 3; fi
      echo "RESTART_FROM_SCRATCH $tag $(date -Is)" >> $L
      mv $O/${tag}_ckpt.pt $O/${tag}_ckpt_invalid_$(date +%s).pt
      $PY l1_train.py $1 $2 $O > $O/$tag.log 2>&1
    fi
  else
    echo "RUN $tag $(date -Is)" >> $L
    $PY l1_train.py $1 $2 $O > $O/$tag.log 2>&1
  fi
  rc=$?
  echo "END $tag rc=$rc $(date -Is)" >> $L
  [ $rc -ne 0 ] && { echo CHAIN_STOP >> $L; exit $rc; }
done
# 3. evaluation (opened only now: all runs valid)
if [ ! -f $O/L1_CONFIRM_EVAL.json ]; then
  $PY l1_confirm_eval.py $O > $O/eval.log 2>&1
  echo "EVAL rc=$? $(date -Is)" >> $L
fi
echo CHAIN_DONE >> $L
