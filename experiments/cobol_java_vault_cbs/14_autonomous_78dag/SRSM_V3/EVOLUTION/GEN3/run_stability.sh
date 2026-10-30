#!/usr/bin/env bash
# GEN3 EXPLORATORY_STABILITY_AUDIT (STABILITY_AUDIT_PLAN.md), started only after the frozen verdict 82b584d.
# Candidate: H28 READOUT (the only PASS). Paired seeds 2-6 for READOUT and SF2; seed 1 = the frozen run 2b.
# Budget / data / metric identical to MT-SUBJ run 2b. One lane (SF2-family RSS ~1.3 GB, guard 1.4 GB) beside DOE-L Stage 2.
# Seeds are interleaved (SF2 then READOUT per seed) so that any partial result stays paired. Log: RESULTS/run_stab.log
cd "$(dirname "$0")" || exit 1
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
echo "STAB-START $(date -u +%FT%TZ) mt_subj.py sha256 $(sha256sum mt_subj.py | cut -d' ' -f1)" >> RESULTS/run_stab.log
run() { local arm=$1 seed=$2
  [ -f "RESULTS/MT_SUBJ_${arm}_s${seed}.json" ] && return
  OMP_NUM_THREADS=3 $PY mt_subj.py "$arm" "$seed" --threads 3 --steps 3000 > "RESULTS/mt_${arm}_s${seed}.out" 2>&1
  echo "STAB ${arm} s${seed} rc=$? $(date -u +%FT%TZ)" >> RESULTS/run_stab.log; }
for s in 2 3 4 5 6; do run SF2 "$s"; run READOUT "$s"; done
echo "STAB-DONE $(date -u +%FT%TZ)" >> RESULTS/run_stab.log
