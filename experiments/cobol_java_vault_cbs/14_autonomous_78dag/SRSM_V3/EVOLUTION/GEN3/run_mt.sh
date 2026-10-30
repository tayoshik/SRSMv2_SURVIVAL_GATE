#!/usr/bin/env bash
# GEN3 cheap falsification on MT-SUBJ: 2 lanes x 3 threads (DOE-L Stage 2 holds 16 of 24 threads), seed 1.
# Each run has an RSS guard (1.5 GB). Skips runs whose result exists. Log: RESULTS/run_mt.log
cd "$(dirname "$0")" || exit 1
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
mkdir -p RESULTS
run() { local tag=$1 arm=$2; shift 2
  [ -f "RESULTS/MT_SUBJ_${tag}_s1.json" ] && return
  OMP_NUM_THREADS=3 $PY mt_subj.py "$arm" 1 "$@" --threads 3 --steps 3000 > "RESULTS/mt_${tag}.out" 2>&1
  echo "MT ${tag} rc=$? $(date -u +%FT%TZ)" >> RESULTS/run_mt.log; }
# run 2 (fix B2): lane A = all SF2-family runs one at a time (RSS ~1.1 GB, guard 1.4 GB); lane B = small softmax runs
( run SF2 SF2; run QSAL QSAL; run ASSOC ASSOC; run READOUT READOUT; run SF2_QF SF2 --qfirst ) &
( run TG TG; run TL TL; run TG_QF TG --qfirst ) &
wait
echo "MT-DONE $(date -u +%FT%TZ)" >> RESULTS/run_mt.log
