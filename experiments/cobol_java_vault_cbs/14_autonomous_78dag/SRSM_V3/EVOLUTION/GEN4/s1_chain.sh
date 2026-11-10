#!/bin/bash
# Stage 1 chain (GEN4/S1_CARD.md). Idempotent: completed runs are skipped, interrupted runs resume from the last checkpoint
# only if the resume test passed (RESULTS_S1/RESUME_OK). Re-launched by the Windows-side watcher after a VM restart.
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
ulimit -v 6000000
O=RESULTS_S1; T=RESULTS_S1_RESUMETEST
mkdir -p $O $T
L=$O/chain.log
echo "CHAIN_START $(date -Is)" >> $L
# 1. resume test (seed 99, oq, 2,000 updates): continuous vs stop at 1,000 + resume
if [ ! -f $O/RESUME_OK ] && [ ! -f $O/RESUME_FAIL ]; then
  rm -rf $T/a $T/b
  $PY s1_train.py oq 99 $T/a --steps 2000 > $T/a.log 2>&1
  $PY s1_train.py oq 99 $T/b --steps 2000 --stop-at 1000 > $T/b1.log 2>&1
  $PY s1_train.py oq 99 $T/b --steps 2000 --resume > $T/b2.log 2>&1
  ha=$(grep '"done"' $T/a/run.log | sed 's/.*state_hash": "\([0-9a-f]*\)".*/\1/')
  hb=$(grep '"done"' $T/b/run.log | sed 's/.*state_hash": "\([0-9a-f]*\)".*/\1/')
  if [ -n "$ha" ] && [ "$ha" = "$hb" ]; then echo "$ha" > $O/RESUME_OK; echo "RESUME_TEST PASS $ha $(date -Is)" >> $L
  else echo "a=$ha b=$hb" > $O/RESUME_FAIL; echo "RESUME_TEST FAIL a=$ha b=$hb $(date -Is)" >> $L; fi
fi
# 2. four runs in ABBA order
for run in "oq 10" "sham 10" "sham 11" "oq 11"; do
  set -- $run
  tag="S1_$1_s$2"
  [ -f $O/$tag.pt ] && continue
  if [ -f $O/${tag}_ckpt.pt ]; then
    if [ -f $O/RESUME_OK ]; then
      echo "RESUME $tag $(date -Is)" >> $L
      $PY s1_train.py $1 $2 $O --resume > $O/$tag.log 2>&1
    else
      n=$(grep -c "RESTART_FROM_SCRATCH $tag" $L)
      if [ "$n" -ge 1 ]; then echo "STOP O0 exhausted for $tag $(date -Is)" >> $L; echo CHAIN_STOP >> $L; exit 3; fi
      echo "RESTART_FROM_SCRATCH $tag $(date -Is)" >> $L
      mv $O/${tag}_ckpt.pt $O/${tag}_ckpt_invalid_$(date +%s).pt
      $PY s1_train.py $1 $2 $O > $O/$tag.log 2>&1
    fi
  else
    echo "RUN $tag $(date -Is)" >> $L
    $PY s1_train.py $1 $2 $O > $O/$tag.log 2>&1
  fi
  rc=$?
  echo "END $tag rc=$rc $(date -Is)" >> $L
  [ $rc -ne 0 ] && { echo CHAIN_STOP >> $L; exit $rc; }
done
# 3. evaluation (opened only now: all four runs valid)
if [ ! -f $O/S1_EVAL.json ]; then
  $PY s1_eval.py $O > $O/eval.log 2>&1
  echo "EVAL rc=$? $(date -Is)" >> $L
fi
echo CHAIN_DONE >> $L
