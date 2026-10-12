#!/usr/bin/env python3
"""CAND-SF2-001 cost-crossover measurement (RL-006). Attention module only (one layer, d_model 256, 4 heads):
the full model's learned position table stops at 2048 positions, and the attention is the only part that
differs between arms. CPU fp32, batch 1, 1 thread, eval mode, 2 warm-up + 5 timed forwards, median; each
(arm, T) runs in its own subprocess so the peak RSS is its own. Run on a quiet machine only.
Arms: SF2 (dense, frozen v1), CAND_SF2_001 (streaming, same function), T_GLOBAL (full causal softmax).
T in {256, 512, 1024, 2048, 4096, 8192}; a configuration that needs > 6 GB is recorded SKIPPED_MEMORY.
Usage: python ev_cost_crossover.py OUT_JSON      (parent)
       python ev_cost_crossover.py --child ARM T (internal)
"""
import json
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path

TS = (256, 512, 1024, 2048, 4096, 8192)
ARMS = ("T_GLOBAL", "SF2", "CAND_SF2_001")


def est_bytes(arm, T):
    # rough peak of dense T x T tensors: T_GLOBAL ~4 x (H*T^2) floats; SF2 dense ~10 x (H*T^2) + 3 x T^2 bool/float
    return {"T_GLOBAL": 4 * 4 * T * T * 4, "SF2": 10 * 4 * T * T * 4 + 3 * T * T * 4, "CAND_SF2_001": 64 * T * 256 * 4}[arm]


def child(arm, T):
    import torch
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "11_tools"))
    from ev_candidates import CANDIDATES, SF2Attention
    from n29_transformer_control_attention import FixedWindowCausalAttention
    torch.set_num_threads(1)
    torch.manual_seed(0)
    if arm == "T_GLOBAL":
        m = FixedWindowCausalAttention(d_model=256, n_heads=4, window_size=T + 1, dropout=0.0)
    elif arm == "SF2":
        m = SF2Attention(256, 4, window=16, topk=16, dropout=0.0)
    else:
        m = CANDIDATES["CAND_SF2_001"](256, 4, window=16, topk=16, dropout=0.0)
    m.eval()
    x = torch.randn(1, T, 256)
    ms = []
    with torch.no_grad():
        for i in range(7):
            t0 = time.perf_counter()
            m(x)
            if i >= 2:
                ms.append((time.perf_counter() - t0) * 1e3)
    print(json.dumps({"arm": arm, "T": T, "median_ms": statistics.median(ms),
                      "peak_rss_MB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024}))


def main(out):
    res = []
    for T in TS:
        for arm in ARMS:
            if est_bytes(arm, T) > 6e9:
                res.append({"arm": arm, "T": T, "status": "SKIPPED_MEMORY", "estimated_GB": est_bytes(arm, T) / 1e9})
                print(json.dumps(res[-1]), flush=True)
                continue
            p = subprocess.run([sys.executable, __file__, "--child", arm, str(T)], capture_output=True, text=True)
            line = [l for l in p.stdout.splitlines() if l.startswith("{")]
            res.append(json.loads(line[-1]) if line else {"arm": arm, "T": T, "status": "FAILED", "stderr": p.stderr[-400:]})
            print(json.dumps(res[-1]), flush=True)
    by = {(r["arm"], r["T"]): r.get("median_ms") for r in res}
    cross = [T for T in TS if by.get(("CAND_SF2_001", T)) and by.get(("T_GLOBAL", T)) and by[("CAND_SF2_001", T)] < by[("T_GLOBAL", T)]]
    summary = {"artifact": "CAND_SF2_001_COST_CROSSOVER", "measurements": res,
               "crossover_T_vs_T_GLOBAL": min(cross) if cross else None,
               "falsifier": "no crossover vs T_GLOBAL up to T = 8192 -> H01 cost claim CONTRADICTED",
               "verdict": "CROSSOVER_FOUND" if cross else "NO_CROSSOVER_UP_TO_8192"}
    Path(out).write_text(json.dumps(summary, indent=1) + "\n")
    print("SUMMARY", json.dumps({k: summary[k] for k in ("crossover_T_vs_T_GLOBAL", "verdict")}))


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        child(sys.argv[2], int(sys.argv[3]))
    else:
        main(sys.argv[1])
