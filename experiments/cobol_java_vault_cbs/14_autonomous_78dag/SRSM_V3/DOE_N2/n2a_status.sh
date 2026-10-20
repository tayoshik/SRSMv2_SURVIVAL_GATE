#!/usr/bin/env bash
# DOE-N2-A monitor: progress only (epochs, elapsed, shard counts, memory). Never prints accuracies or scores.
N2=/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/DOE_N2
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
cd "$N2" || exit 1
date
echo "--- processes"
ps -eo pid,tty,etime,rss,args | grep '[d]oe_n2_run.py' | awk '{printf "%7s %-3s %12s %6dMB ", $1, $2, $3, $4/1024; for (i=7;i<=NF;i++) printf "%s ", $i; print ""}'
echo "--- training (epoch, elapsed_s only)"
$PY - <<'EOF'
import json, glob, os
for p in sorted(glob.glob("RESULTS/N2_*_s*.log")):
    tag = os.path.basename(p)[3:-4]
    rows = [json.loads(l) for l in open(p) if l.strip()]
    done = os.path.exists(f"RESULTS/N2_{tag}_train_meta.json")
    print(f"{tag:22s} epochs={len(rows):2d} elapsed_s={rows[-1]['elapsed_s'] if rows else 0:7d} {'DONE' if done else 'running'}")
sh = glob.glob("RESULTS/shards/*_meta.json")
print(f"--- eval shards done: {len(sh)}   merged score files: {len(glob.glob('RESULTS/N2_*_scores.jsonl'))}")
EOF
echo "--- memory"; free -m | head -2
echo "--- events"; grep '^N2A' RESULTS/run_n2a.log 2>/dev/null | tail -6
