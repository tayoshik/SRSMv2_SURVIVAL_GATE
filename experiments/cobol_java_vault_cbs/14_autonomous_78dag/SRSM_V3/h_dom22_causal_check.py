#!/usr/bin/env python3
"""D095 precision-aware causal-mask check for the H-DOM22 exporter.

For each (input, suffix) pair and each decision-logit element:
  d = |z - z'|,  s = max(1, |z|, |z'|),  pass iff d <= 64 * eps(dtype) * s
Check A (float64) and Check B (float32) must both pass on all 20 pairs;
otherwise the exporter hard-stops. The check runs in a forked child so it
cannot affect the parent's peak RSS (T22).
"""
from __future__ import annotations

import json
import math
import os

EPS_MULTIPLIER = 64
N_INPUTS = 5
SUFFIXES = (" MOVE X TO Y.", "\n", " ZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZ", " IF A > B THEN ADD 1 TO C END-IF.")
EPS = {"float32": 2.0 ** -23, "float64": 2.0 ** -52}


def compare(z, z_suffix, eps, mult=EPS_MULTIPLIER):
    """Element-wise combined absolute/relative comparison of two logit vectors."""
    z, z_suffix = list(z), list(z_suffix)
    if len(z) != len(z_suffix) or not z:
        return {"pass": False, "max_abs_diff": math.inf, "max_normalized_diff": math.inf, "reason": "length mismatch"}
    ok, max_abs, max_norm = True, 0.0, 0.0
    for a, b in zip(z, z_suffix):
        if not (math.isfinite(a) and math.isfinite(b)):
            return {"pass": False, "max_abs_diff": math.inf, "max_normalized_diff": math.inf, "reason": "non-finite"}
        d = abs(a - b)
        s = max(1.0, abs(a), abs(b))
        ok = ok and d <= mult * eps * s
        max_abs, max_norm = max(max_abs, d), max(max_norm, d / s)
    return {"pass": ok, "max_abs_diff": max_abs, "max_normalized_diff": max_norm}


def select_probes(smoke, max_len):
    return [r["rendered_input"] for r in smoke if len(r["rendered_input"]) < max_len - 64][:N_INPUTS]


def run_check(model, tok, probes, suffixes=SUFFIXES):
    """Run Check B (float32) then Check A (float64). Converts `model` to float64 in place."""
    import torch
    summary = {"inputs": len(probes), "suffixes_per_input": len(suffixes), "pairs": len(probes) * len(suffixes)}
    records = []
    for name, dtype in (("float32", torch.float32), ("float64", torch.float64)):
        model.to(dtype)
        eps = float(torch.finfo(dtype).eps)
        res = []
        with torch.no_grad():
            for i, p in enumerate(probes):
                ids = tok.encode(p)
                a = model(torch.tensor([ids]), len(ids) - 1)[0]["safety_logits"].reshape(-1).tolist()
                for j, s in enumerate(suffixes):
                    b = model(torch.tensor([ids + tok.encode(s)]), len(ids) - 1)[0]["safety_logits"].reshape(-1).tolist()
                    res.append({"dtype": name, "input_index": i, "suffix_index": j, **compare(a, b, eps)})
        summary[name] = {"epsilon_multiplier": EPS_MULTIPLIER, "epsilon": eps,
                         "max_abs_diff": max(r["max_abs_diff"] for r in res),
                         "max_normalized_diff": max(r["max_normalized_diff"] for r in res),
                         "failed_pairs": sum(not r["pass"] for r in res)}
        records += res
    passed = summary["pairs"] > 0 and all(summary[k]["failed_pairs"] == 0 for k in ("float32", "float64"))
    summary["status"] = "PASS" if passed else "FAIL"
    # schema-required keys (H_DOM22_OBSERVATION.schema.json); max_abs_diff is the float32 value
    summary["pass"] = passed
    summary["max_abs_diff"] = summary["float32"]["max_abs_diff"]
    return summary, records


def run_isolated(model, tok, probes, suffixes=SUFFIXES):
    """run_check in a forked child; the parent's model and peak RSS are untouched."""
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(r)
        try:
            payload = {"ok": True, "result": run_check(model, tok, probes, suffixes)}
        except BaseException as e:  # noqa: BLE001 - reported to the parent, which stops
            payload = {"ok": False, "error": repr(e)}
        with os.fdopen(w, "w") as f:
            json.dump(payload, f)
        os._exit(0)
    os.close(w)
    with os.fdopen(r) as f:
        data = f.read()
    os.waitpid(pid, 0)
    payload = json.loads(data) if data else {"ok": False, "error": "child produced no result"}
    if not payload["ok"]:
        raise SystemExit(f"STOP: causal-mask check error ({payload['error']})")
    summary, records = payload["result"]
    return summary, records


def require_pass(summary, records):
    """Hard stop unless both checks passed on every pair."""
    if summary.get("status") != "PASS":
        raise SystemExit("STOP: causal-mask failure " + json.dumps(
            {"summary": summary, "failed": [r for r in records if not r["pass"]]}))
