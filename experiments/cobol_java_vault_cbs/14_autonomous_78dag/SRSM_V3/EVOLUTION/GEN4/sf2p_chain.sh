#!/bin/bash
# SF2 port development chain (GEN4/SF2_PORT_CARD.md). Idempotent: resume test (corrected design), 6 runs in card order, evaluation
# only if the SF2 diagnosis card is frozen (marker DIAG_FROZEN); otherwise it ends with TRAINING_DONE_WAIT_DIAG.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
ulimit -v 6000000
O=RESULTS_SF2P; T=RESULTS_SF2P_RESUMETEST
mkdir -p $O $T
L=$O/chain.log
echo "CHAIN_START $(date -Is)" >> $L
h() { grep '"done"' $T/$1/run.log | sed 's/.*state_hash": "\([0-9a-f]*\)".*/\1/'; }
# 1. resume test (cond a, seed 99, 2,000 updates): c1, c2 uninterrupted; r stopped at 1,000 and resumed
if [ ! -f $O/RESUME_OK ] && [ ! -f $O/RESUME_FAIL ]; then
  rm -rf $T/c1 $T/c2 $T/r
  $PY sf2p_train.py a 99 $T/c1 --steps 2000 > $T/c1.log 2>&1
  $PY sf2p_train.py a 99 $T/c2 --steps 2000 > $T/c2.log 2>&1
  $PY sf2p_train.py a 99 $T/r --steps 2000 --stop-at 1000 > $T/r1.log 2>&1
  $PY sf2p_train.py a 99 $T/r --steps 2000 --resume > $T/r2.log 2>&1
  c1=$(h c1); c2=$(h c2); r=$(h r); res=$(grep -c '"event": "resume"' $T/r/run.log)
  echo "DETERMINISM c1=$c1 c2=$c2 $( [ "$c1" = "$c2" ] && echo SAME || echo DIFF ) $(date -Is)" >> $L
  if [ -n "$c1" ] && [ "$c1" = "$r" ] && [ "$res" = "1" ]; then echo "$r" > $O/RESUME_OK; echo "RESUME_TEST PASS $r $(date -Is)" >> $L
  else echo "c1=$c1 r=$r resumed=$res" > $O/RESUME_FAIL; echo "RESUME_TEST FAIL c1=$c1 r=$r resumed=$res $(date -Is)" >> $L; fi
fi
# 2. development runs in card order
for run in "B 40" "a 40" "b 40" "B 41" "a 41" "b 41"; do
  set -- $run
  n1=$1; [ "$1" = "b" ] && n1=shift; tag="SF2P_${n1}_s$2"   # addendum 1 (case-insensitive file names)
  [ -f $O/$tag.pt ] && continue
  if [ -f $O/${tag}_ckpt.pt ]; then
    if [ -f $O/RESUME_OK ]; then
      echo "RESUME $tag $(date -Is)" >> $L
      $PY sf2p_train.py $1 $2 $O --resume > $O/$tag.log 2>&1
    else
      n=$(grep -c "RESTART_FROM_SCRATCH $tag" $L)
      if [ "$n" -ge 1 ]; then echo "STOP restart exhausted for $tag $(date -Is)" >> $L; echo CHAIN_STOP >> $L; exit 3; fi
      echo "RESTART_FROM_SCRATCH $tag $(date -Is)" >> $L
      mv $O/${tag}_ckpt.pt $O/${tag}_ckpt_invalid_$(date +%s).pt
      $PY sf2p_train.py $1 $2 $O > $O/$tag.log 2>&1
    fi
  else
    echo "RUN $tag $(date -Is)" >> $L
    $PY sf2p_train.py $1 $2 $O > $O/$tag.log 2>&1
  fi
  rc=$?
  echo "END $tag rc=$rc $(date -Is)" >> $L
  [ $rc -ne 0 ] && { echo CHAIN_STOP >> $L; exit $rc; }
done
# 3. evaluation only after all runs are valid and the SF2 diagnosis card is frozen
if [ ! -f $O/DIAG_FROZEN ]; then echo "TRAINING_DONE_WAIT_DIAG $(date -Is)" >> $L; echo CHAIN_DONE >> $L; exit 0; fi
if [ ! -f $O/SF2P_DEV_EVAL.json ]; then
  $PY sf2p_eval.py $O > $O/eval.log 2>&1
  echo "EVAL rc=$? $(date -Is)" >> $L
fi
echo CHAIN_DONE >> $L
