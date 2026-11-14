#!/bin/bash
# SF2 C1 development chain (GEN4/SF2_C1_CARD.md). Idempotent: resume test (seed 99, 2,000 updates), runs s40 then s41,
# evaluation (fail-closed inside sf2c1_eval.py: C1_FROZEN marker, complete manifest, no case-insensitive collision).
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
ulimit -v 6000000
O=RESULTS_SF2C1; T=RESULTS_SF2C1_RESUMETEST
mkdir -p $O $T
L=$O/chain.log
echo "CHAIN_START $(date -Is)" >> $L
[ -f $O/C1_FROZEN ] || { echo "STOP not frozen $(date -Is)" >> $L; echo CHAIN_STOP >> $L; exit 4; }
dup=$(ls $O | tr 'A-Z' 'a-z' | sort | uniq -d)
[ -z "$dup" ] || { echo "STOP name collision: $dup $(date -Is)" >> $L; echo CHAIN_STOP >> $L; exit 5; }
h() { grep '"done"' $T/$1/run.log | sed 's/.*state_hash": "\([0-9a-f]*\)".*/\1/'; }
# 1. resume test: c1, c2 uninterrupted; r stopped at 1,000 and resumed
if [ ! -f $O/RESUME_OK ] && [ ! -f $O/RESUME_FAIL ]; then
  rm -rf $T/c1 $T/c2 $T/r
  $PY sf2c1_train.py 99 $T/c1 --steps 2000 > $T/c1.log 2>&1
  $PY sf2c1_train.py 99 $T/c2 --steps 2000 > $T/c2.log 2>&1
  $PY sf2c1_train.py 99 $T/r --steps 2000 --stop-at 1000 > $T/r1.log 2>&1
  $PY sf2c1_train.py 99 $T/r --steps 2000 --resume > $T/r2.log 2>&1
  c1=$(h c1); c2=$(h c2); r=$(h r); res=$(grep -c '"event": "resume"' $T/r/run.log)
  echo "DETERMINISM c1=$c1 c2=$c2 $( [ "$c1" = "$c2" ] && echo SAME || echo DIFF ) $(date -Is)" >> $L
  if [ -n "$c1" ] && [ "$c1" = "$r" ] && [ "$res" = "1" ]; then echo "$r" > $O/RESUME_OK; echo "RESUME_TEST PASS $r $(date -Is)" >> $L
  else echo "c1=$c1 r=$r resumed=$res" > $O/RESUME_FAIL; echo "RESUME_TEST FAIL c1=$c1 r=$r resumed=$res $(date -Is)" >> $L; fi
fi
# 2. development runs in card order
for s in 40 41; do
  tag="SF2C1_s$s"
  [ -f $O/$tag.pt ] && continue
  if [ -f $O/${tag}_ckpt.pt ]; then
    if [ -f $O/RESUME_OK ]; then
      echo "RESUME $tag $(date -Is)" >> $L
      $PY sf2c1_train.py $s $O --resume > $O/$tag.log 2>&1
    else
      n=$(grep -c "RESTART_FROM_SCRATCH $tag" $L)
      if [ "$n" -ge 1 ]; then echo "STOP restart exhausted for $tag $(date -Is)" >> $L; echo CHAIN_STOP >> $L; exit 3; fi
      echo "RESTART_FROM_SCRATCH $tag $(date -Is)" >> $L
      mv $O/${tag}_ckpt.pt $O/${tag}_ckpt_invalid_$(date +%s).pt
      $PY sf2c1_train.py $s $O > $O/$tag.log 2>&1
    fi
  else
    echo "RUN $tag $(date -Is)" >> $L
    $PY sf2c1_train.py $s $O > $O/$tag.log 2>&1
  fi
  rc=$?
  echo "END $tag rc=$rc $(date -Is)" >> $L
  [ $rc -ne 0 ] && { echo CHAIN_STOP >> $L; exit $rc; }
done
# 3. evaluation (fail-closed gate inside)
if [ ! -f $O/SF2C1_DEV_EVAL.json ]; then
  $PY sf2c1_eval.py $O > $O/eval.log 2>&1
  echo "EVAL rc=$? $(date -Is)" >> $L
fi
echo CHAIN_DONE >> $L
