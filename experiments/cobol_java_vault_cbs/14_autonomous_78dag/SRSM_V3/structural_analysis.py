#!/usr/bin/env python3
"""Step 6 (owner final decision 2026-11-18): structural analysis of the SRSM-v3 4-state controller. See SRSM_V3_STRUCTURAL_ANALYSIS.md.

Compares the unchanged context_controller.route (LOCAL / P3_BUNDLED / CLOSURE / OPEN) with two 2-state reference routers that
start from the fixed LOCAL (LP-v1) and add the missing decision-critical nodes (missing-only CLOSURE), else OPEN:
  2S       : routable iff every missing node is available_for_closure.
  2S+cache : the same, but a node in the precomputed P3 unit also counts as available (P3 as a co-location cache).
Enumerated exhaustively over a 4-node universe {T, A, B, C} (T = target), every P3 set, dependency set and availability
assignment, with dependency_evidence_complete True. Two LOCAL regimes:
  LP-v1   : LOCAL = {T}, and the P3 unit contains T (LOCAL is a subset of P3; true for every P3 unit under LP-v1).
  general : LOCAL and P3 arbitrary non-empty (DOE-7C SIZE-unit form, kept for comparison only).
No model, no training, no product data. Writes STRUCTURAL_ANALYSIS_V1.json (refuses overwrite)."""
from __future__ import annotations

import hashlib
import json
from itertools import chain, combinations
from pathlib import Path

from context_controller import route

HERE = Path(__file__).resolve().parent
OUT = HERE / "STRUCTURAL_ANALYSIS_V1.json"
U = ("T", "A", "B", "C")


def subsets(xs):
    return [set(c) for c in chain.from_iterable(combinations(xs, r) for r in range(len(xs) + 1))]


def two_state(local, p3, deps, avail, cache):
    missing = deps - local
    ok = missing <= (avail | p3 if cache else avail)
    return ("LOCAL" if not missing else "CLOSURE") if ok else "OPEN", (local | deps) if ok else None


def case(local, p3, deps, avail):
    q = {"query_id": "x", "dependency_evidence_complete": True, "local_context_nodes": sorted(local),
         "p3_context_nodes": sorted(p3),
         "decision_critical_dependencies": [{"node": d, "relation": "R", "available_for_closure": d in avail} for d in sorted(deps)]}
    r = route(q)
    sel4 = set(r["selected_context_nodes"]) if r["context_mode"] != "OPEN" else None
    return r["context_mode"], r.get("base_mode"), sel4


def regime(locals_, p3s):
    c = {"cases": 0, "routable_4S_ne_2S": 0, "routable_4S_ne_2Scache": 0, "4S_routes_2S_opens": 0, "2S_routes_4S_opens": 0,
         "2Scache_routes_4S_opens": 0, "dep_coverage_incomplete_when_routed": 0,
         "4S_context_minus_2Scache_not_P3_peer": 0, "2Scache_context_not_subset_of_4S": 0,
         "4S_context_strictly_larger": 0, "mode_counts": {}, "p3_base_closure": 0}
    ex = []
    for local in locals_:
        for p3 in p3s(local):
            for deps in subsets(U):
                for avail in subsets(sorted(deps)):
                    m4, base, s4 = case(local, p3, deps, avail)
                    m2, _ = two_state(local, p3, deps, avail, False)
                    mc, sc = two_state(local, p3, deps, avail, True)
                    c["cases"] += 1
                    c["mode_counts"][m4] = c["mode_counts"].get(m4, 0) + 1
                    r4, r2, rc = m4 != "OPEN", m2 != "OPEN", mc != "OPEN"
                    c["routable_4S_ne_2S"] += r4 != r2
                    c["routable_4S_ne_2Scache"] += r4 != rc
                    c["4S_routes_2S_opens"] += r4 and not r2
                    c["2S_routes_4S_opens"] += r2 and not r4
                    c["2Scache_routes_4S_opens"] += rc and not r4
                    if r4 and len(ex) < 3 and not r2:
                        ex.append({"local": sorted(local), "p3": sorted(p3), "deps": sorted(deps), "avail": sorted(avail), "4S": m4, "2S": m2})
                    if m4 == "CLOSURE" and base == "P3":
                        c["p3_base_closure"] += 1
                    if r4:
                        c["dep_coverage_incomplete_when_routed"] += not deps <= s4
                    if r4 and rc:
                        extra = s4 - sc
                        c["4S_context_minus_2Scache_not_P3_peer"] += not extra <= (p3 - deps)
                        c["2Scache_context_not_subset_of_4S"] += not sc <= s4
                        c["4S_context_strictly_larger"] += bool(extra)
    return c, ex


def fixtures():
    out = {}
    for line in (HERE / "validation_scenarios.jsonl").read_text().splitlines():
        if not line.strip():
            continue
        s = json.loads(line)
        r = route(s)
        local, p3 = set(s["local_context_nodes"]), set(s["p3_context_nodes"])
        deps = {d["node"] for d in s["decision_critical_dependencies"]}
        avail = {d["node"] for d in s["decision_critical_dependencies"] if d["available_for_closure"]}
        mc, sc = two_state(local, p3, deps, avail, True)
        out[s["query_id"]] = {"risk": s["risk_level"], "expected": s["expected_context_mode"], "4S_mode": r["context_mode"],
                              "4S_base": r.get("base_mode"), "4S_context": r.get("selected_context_nodes"),
                              "2Scache_mode": mc, "2Scache_context": sorted(sc) if sc else None,
                              "local_subset_of_p3": local <= p3,
                              "4S_extra_nodes": sorted(set(r.get("selected_context_nodes") or []) - (sc or set()))}
    return out


def main():
    if OUT.exists():
        raise SystemExit("STOP: exists")
    sha = lambda p: hashlib.sha256((HERE / p).read_bytes()).hexdigest()
    lp, lp_ex = regime([{"T"}], lambda local: [p | {"T"} for p in subsets(("A", "B", "C"))])
    gen, gen_ex = regime([s for s in subsets(U) if s], lambda local: [s for s in subsets(U) if s])
    res = {"tool": "structural_analysis.py", "controller_sha256": sha("context_controller.py"),
           "scenarios_sha256": sha("validation_scenarios.jsonl"), "universe": U,
           "LP_v1_regime": lp, "LP_v1_examples_4S_routes_2S_opens": lp_ex,
           "general_regime": gen, "general_examples_4S_routes_2S_opens": gen_ex, "fixtures": fixtures()}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({"LP_v1": lp, "general": gen}, indent=1))


if __name__ == "__main__":
    main()
