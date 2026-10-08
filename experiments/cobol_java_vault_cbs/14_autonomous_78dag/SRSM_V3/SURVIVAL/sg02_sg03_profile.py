#!/usr/bin/env python3
"""SG02/SG03 — T21 latency and T22 memory root-cause profiling (diagnostic; not an H-DOM22 result).

Frozen Phase-1 champions S*/T* (checkpoint hashes verified), CPU, fp32, batch 1,
torch.set_num_threads(1), eval, no_grad — the T21/T22 benchmark conditions.
Inputs: VALIDATION-split examples within MAX_LEN (test split untouched), chosen
deterministically at length quantiles. No label or score is read or reported.

Instrumentation is non-invasive: SRSMAttention / component methods are wrapped in
torch.profiler.record_function labels (same calls, same arguments, same outputs).

Usage (WSL venv):
  python sg02_sg03_profile.py latency   -> SG02_LATENCY_PROFILE.json
  python sg02_sg03_profile.py memory ROLE LEN_INDEX  (one fresh process per call)
"""
from __future__ import annotations

import json
import os
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRSM_V3 = HERE.parent
sys.path.insert(0, str(SRSM_V3))
import h_dom22_launch_export as L  # noqa: E402

os.environ["GIT_DIR"] = L.GIT_DIR          # process-local only (D096)
os.environ["GIT_WORK_TREE"] = str(L.ISO_ROOT)
L.bind_imports()

import torch  # noqa: E402
import h_dom22_common as c  # noqa: E402
from tokenizer_utils import SimpleTokenizer  # noqa: E402
from n29_doe3r_screening import build_model  # noqa: E402
from n29_safe01_train import MAX_LEN  # noqa: E402

torch.set_num_threads(1)
QUANTILES = (0.1, 0.25, 0.5, 0.75, 0.9, 1.0)


def load(role):
    champs = c.load_json(c.CHAMPIONS_PATH)
    ent = champs[role]
    p = c.CBS_ROOT / ent["checkpoint_relpath"]
    if c.sha256_file(p) != ent["checkpoint_sha256"]:
        raise SystemExit("STOP: checkpoint hash mismatch")
    recs, _ = c.load_frozen_corpus("N28_rendered_corpus.jsonl")
    smoke = c.doe3r_smoke_set(recs)
    vocab = c.doe3r_vocab(smoke)
    tok = SimpleTokenizer(vocab)
    model, cfg = build_model(ent["engine"], ent["renewal_k"], len(vocab))
    model.load_state_dict(torch.load(p, map_location="cpu")["model_state"])
    model.eval()
    val = sorted((r for r in recs if r.get("split") == "validation" and len(r["rendered_input"]) <= MAX_LEN),
                 key=lambda r: (len(r["rendered_input"]), r["example_id"]))
    probes = [val[min(len(val) - 1, int(q * (len(val) - 1)))] for q in QUANTILES]
    return ent, model, cfg, tok, probes


LABELS = {}


def instrument(model):
    """Wrap SRSM attention stages / FFN / blocks in record_function labels (behaviour unchanged)."""
    from torch.profiler import record_function

    def wrap(obj, name, label):
        fn = getattr(obj, name)

        def wrapped(*a, **k):
            with record_function(label):
                return fn(*a, **k)
        setattr(obj, name, wrapped)
        LABELS[label] = True

    for blk in model.structured.model.blocks:
        att = blk.attention
        if type(att).__name__ == "SRSMAttention":
            wrap(att.regularity, "forward", "srsm.regularity_monitor")
            wrap(att.regularity, "compute_tau", "srsm.regularity_tau")
            wrap(att, "_qkv", "attn.qkv_proj")
            wrap(att, "_scores", "attn.qk_scores")
            wrap(att, "_apply_k41", "srsm.k41_bias")
            wrap(att.renewal, "forward", "srsm.renewal_mask")
            wrap(att.renewal, "estimate_complexity_reduction", "srsm.renewal_complexity_stat")
            wrap(att, "_normalize_attention", "srsm.shifted_l1_normalize+diagnostics")
            wrap(att, "_compute_diagnostics", "srsm.attention_diagnostics")
            wrap(att, "_apply_leray_hopf", "srsm.leray_hopf")
            wrap(att.o_proj, "forward", "attn.o_proj")
        wrap(att, "forward", "block.attention_total")
    return model


def run(model, tok, text):
    ids = tok.encode(text)
    with torch.no_grad():
        return model(torch.tensor([ids]), len(ids) - 1)


def latency():
    from torch.profiler import profile, ProfilerActivity
    out = {"artifact": "SG02_LATENCY_PROFILE", "conditions": {"device": "cpu", "dtype": "float32", "batch": 1,
                                                               "threads": torch.get_num_threads(), "torch": torch.__version__},
           "inputs": "validation split within MAX_LEN, length quantiles " + str(QUANTILES), "roles": {}}
    for role in ("S_star", "T_star"):
        ent, model, cfg, tok, probes = load(role)
        instrument(model)
        run(model, tok, probes[0]["rendered_input"])  # warm-up
        rows = []
        for q, pr in zip(QUANTILES, probes):
            t0 = time.perf_counter()
            run(model, tok, pr["rendered_input"])
            wall = (time.perf_counter() - t0) * 1e3
            with profile(activities=[ProfilerActivity.CPU], profile_memory=True, record_shapes=False) as prof:
                run(model, tok, pr["rendered_input"])
            ka = prof.key_averages()
            total_us = sum(e.self_cpu_time_total for e in ka)
            stages = {e.key: {"cpu_ms": e.cpu_time_total / 1e3, "calls": e.count,
                              "cpu_mem_alloc_MB": e.cpu_memory_usage / 2**20}
                      for e in ka if e.key in LABELS}
            ops = sorted(({"op": e.key, "self_cpu_ms": e.self_cpu_time_total / 1e3, "calls": e.count,
                           "self_cpu_mem_MB": e.self_cpu_memory_usage / 2**20}
                          for e in ka if e.key not in LABELS), key=lambda d: -d["self_cpu_ms"])[:15]
            rows.append({"quantile": q, "example_id": pr["example_id"], "n_chars": len(pr["rendered_input"]),
                         "wall_ms_unprofiled": wall, "profiled_total_self_cpu_ms": total_us / 1e3,
                         "stages": stages, "top_ops_by_self_cpu": ops})
            print(role, q, len(pr["rendered_input"]), round(wall, 1), "ms", flush=True)
        out["roles"][role] = {"cell": ent["cell_id"], "config": {"d_model": cfg.d_model, "n_layers": cfg.n_layers,
                              "n_heads": cfg.n_heads, "d_ff": cfg.d_ff, "renewal_k": cfg.renewal_k},
                              "parameters": sum(p.numel() for p in model.parameters()), "rows": rows}
    (HERE / "SG02_LATENCY_PROFILE.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


def rss_mb():
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith("VmRSS"):
                return int(line.split()[1]) / 1024


def memory(role, idx):
    import gc
    rec = {"role": role, "stage_rss_MB": {}}
    rec["stage_rss_MB"]["after_imports"] = rss_mb()
    ent, model, cfg, tok, probes = load(role)
    gc.collect()
    rec["stage_rss_MB"]["after_load_model_and_corpus"] = rss_mb()
    rec["param_MB"] = sum(p.numel() * p.element_size() for p in model.parameters()) / 2**20
    rec["buffer_MB"] = sum(b.numel() * b.element_size() for b in model.buffers()) / 2**20
    pr = probes[idx]
    rec["n_chars"] = len(pr["rendered_input"])
    peak_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    run(model, tok, pr["rendered_input"])
    rec["stage_rss_MB"]["after_forward"] = rss_mb()
    rec["peak_rss_MB_before_forward"] = peak_before
    rec["peak_rss_MB_after_forward"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    # persistent debug state retained on modules after forward (largest tensors)
    kept = []
    for name, mod in model.named_modules():
        for attr in ("last_regularity_scores", "last_turbulence_gates", "last_event_info", "last_complexity",
                     "last_attention_diagnostics"):
            v = getattr(mod, attr, None)
            vals = v.values() if isinstance(v, dict) else [v]
            for t in vals:
                if torch.is_tensor(t):
                    kept.append({"module": name, "attr": attr, "MB": t.numel() * t.element_size() / 2**20,
                                 "shape": list(t.shape)})
    rec["retained_debug_tensors_MB"] = sum(k["MB"] for k in kept)
    rec["retained_debug_tensors_top"] = sorted(kept, key=lambda k: -k["MB"])[:5]
    print(json.dumps(rec))


if __name__ == "__main__":
    if sys.argv[1] == "latency":
        latency()
    else:
        memory(sys.argv[2], int(sys.argv[3]))
