#!/usr/bin/env bash
# DOE-N2-A monitor (owner rule 2026-10-21): shows ONLY process alive/dead, current epoch index, elapsed time,
# checkpoint created, exit codes, OOM / exception. No accuracy, loss, prediction distribution or comparison
# (quarantined until the preregistered analysis stage). Reads epoch logs for the epoch index and elapsed_s only.
N2=/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/DOE_N2
PY=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python
cd "$N2" || exit 1
date
echo "--- alive processes"
ps -eo pid,tty,etime,rss,args | grep '[d]oe_n2_run.py' | awk '{printf "%7s %-3s %12s %6dMB ", $1, $2, $3, $4/1024; for (i=7;i<=NF;i++) printf "%s ", $i; print ""}'
pgrep -f 'run_n2a' >/dev/null && echo "launcher: alive" || echo "launcher: NOT running"
echo "--- jobs (epoch index, elapsed, checkpoint, exit code)"
$PY - <<'EOF'
import json, glob, os, re
codes = {}
if os.path.exists("RESULTS/run_n2a.log"):
    for l in open("RESULTS/run_n2a.log"):
        m = re.match(r"N2A (train|eval\+merge) (\S+) s(\d+)(?: (\S+))? rc=(\d+)", l)
        if m:
            codes[(m.group(1), m.group(2), m.group(3), m.group(4))] = m.group(5)
for p in sorted(glob.glob("RESULTS/N2_*_s*.log")):
    tag = os.path.basename(p)[3:-4]
    arm, seed = tag.rsplit("_s", 1)
    n, el = 0, 0
    for l in open(p):
        if l.strip():
            n += 1
            el = json.loads(l)["elapsed_s"]   # only the elapsed field is read
    ck = os.path.exists(f"RESULTS/N2_{tag}.pt")
    rc = codes.get(("train", arm, seed, None), "-")
    print(f"{tag:22s} epochs_completed={n:2d} elapsed_s={el:7d} checkpoint={'yes' if ck else 'no ':3s} train_exit={rc}")
for (kind, arm, seed, corpus), rc in sorted(codes.items()):
    if kind == "eval+merge":
        print(f"eval+merge {arm}_s{seed} {corpus}: exit={rc}")
print(f"eval shards completed: {len(glob.glob('RESULTS/shards/*_meta.json'))}")
EOF
echo "--- OOM / exceptions (file names only)"
grep -lE "Traceback|MemoryError|Killed|STOP:|SEALED|Error" RESULTS/out/*.out 2>/dev/null || echo "none"
dmesg 2>/dev/null | grep -i "out of memory\|oom-kill" | tail -2
echo "--- memory"; free -m | head -2
