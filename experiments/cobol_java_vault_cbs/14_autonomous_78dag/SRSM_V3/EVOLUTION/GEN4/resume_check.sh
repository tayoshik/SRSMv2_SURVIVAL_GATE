#!/bin/bash
# Resume / determinism check for l1_train.py (RL-051 audit). The L1 chain test (steps 1000, --stop-at 500) never resumed mid-run,
# because --stop-at only acts at a checkpoint (every 1,000). Here: 2 uninterrupted 2,000-update runs (determinism) and
# 1 run stopped at 1,000 and resumed to 2,000 (resume). Optional env for the run is passed through (e.g. OMP_DYNAMIC=FALSE).
# Usage: bash resume_check.sh OUTDIR
cd "$(dirname "$0")"
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
ulimit -v 6000000
T=$1; [ -e "$T" ] && { echo "STOP: $T exists"; exit 2; }
mkdir -p $T
h() { grep '"done"' $T/$1/run.log | sed 's/.*state_hash": "\([0-9a-f]*\)".*/\1/'; }
$PY l1_train.py shiftqkv 99 $T/c1 --steps 2000 > $T/c1.log 2>&1
$PY l1_train.py shiftqkv 99 $T/c2 --steps 2000 > $T/c2.log 2>&1
$PY l1_train.py shiftqkv 99 $T/r --steps 2000 --stop-at 1000 > $T/r1.log 2>&1
$PY l1_train.py shiftqkv 99 $T/r --steps 2000 --resume > $T/r2.log 2>&1
c1=$(h c1); c2=$(h c2); r=$(h r)
k1=$(grep '"step": 1000' $T/c1/run.log | sed 's/.*ckpt_sha": "\([0-9a-f]*\)".*/\1/'); kr=$(grep '"step": 1000' $T/r/run.log | sed 's/.*ckpt_sha": "\([0-9a-f]*\)".*/\1/')
res=$(grep -c '"event": "resume"' $T/r/run.log)
echo "c1=$c1 c2=$c2 r=$r ckpt1000_c1=$k1 ckpt1000_r=$kr resumed=$res" | tee $T/RESULT
