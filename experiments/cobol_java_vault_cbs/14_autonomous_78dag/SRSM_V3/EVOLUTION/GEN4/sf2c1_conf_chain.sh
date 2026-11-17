#!/bin/bash
# SF2 C1 confirmation chain (GEN4/SF2_C1_CONFIRM_CARD.md). Idempotent: runs s50..s53 (frozen sf2c1_train.py), then the
# fail-closed evaluation. Resume from a checkpoint is allowed because the C1 resume test passed (RESULTS_SF2C1/RESUME_OK).
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
ulimit -v 6000000
O=RESULTS_SF2C1_CONF
mkdir -p $O
L=$O/chain.log
echo "CHAIN_START $(date -Is)" >> $L
[ -f $O/CONF_FROZEN ] || { echo "STOP not frozen $(date -Is)" >> $L; echo CHAIN_STOP >> $L; exit 4; }
dup=$(ls $O | tr 'A-Z' 'a-z' | sort | uniq -d)
[ -z "$dup" ] || { echo "STOP name collision: $dup $(date -Is)" >> $L; echo CHAIN_STOP >> $L; exit 5; }
for s in 50 51 52 53; do
  tag="SF2C1_s$s"
  [ -f $O/$tag.pt ] && continue
  if [ -f $O/${tag}_ckpt.pt ]; then
    if [ -f RESULTS_SF2C1/RESUME_OK ]; then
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
if [ ! -f $O/SF2C1_CONFIRM_EVAL.json ]; then
  $PY sf2c1_confirm_eval.py $O > $O/eval.log 2>&1
  echo "EVAL rc=$? $(date -Is)" >> $L
fi
echo CHAIN_DONE >> $L
