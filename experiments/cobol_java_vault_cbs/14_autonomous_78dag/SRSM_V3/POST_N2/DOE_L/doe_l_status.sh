#!/usr/bin/env bash
# DOE-L monitor: process alive/dead, chunk index, elapsed, checkpoint, exit codes, exceptions, memory. No metrics.
L=/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/POST_N2/DOE_L
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
cd "$L" || exit 1
date
echo "--- alive"; ps -eo pid,tty,etime,rss,args | grep '[d]oe_l_run.py' | awk '{printf "%7s %-3s %12s %6dMB ", $1, $2, $3, $4/1024; for (i=7;i<=NF;i++) printf "%s ", $i; print ""}'
pgrep -f 'run_doe_l' >/dev/null && echo "launcher: alive" || echo "launcher: NOT running"
echo "--- jobs (chunk index, elapsed, checkpoint)"
$PY - <<'EOF'
import json, glob, os
for p in sorted(glob.glob("RESULTS/L_*.log")):
    tag = os.path.basename(p)[2:-4]
    n, el = 0, 0
    for l in open(p):
        if l.strip():
            n += 1; el = json.loads(l)["elapsed_s"]     # elapsed only
    print(f"{tag:28s} chunks_completed={n:2d} elapsed_s={el:7d} checkpoint={'yes' if os.path.exists(f'RESULTS/L_{tag}.pt') else 'no'} "
          f"devval_scores={'yes' if os.path.exists(f'RESULTS/L_{tag}_devval_scores.jsonl') else 'no'}")
EOF
echo "--- events"; grep '^DOEL' RESULTS/run_doe_l.log 2>/dev/null | tail -8
echo "--- exceptions (file names)"; grep -lE "Traceback|MemoryError|Killed|STOP:" RESULTS/out/*.out 2>/dev/null || echo none
echo "--- memory"; free -m | head -2
