#!/usr/bin/env python3
"""DOE-8P-R1 - CALL-graph correction audit (D077). D075 found D074's
"0 CALL edges" claim was wrong - N15_cross_file_resolution.json has 14
real, already-verified caller->callee edges. This script re-runs the
SAME P0/P1/P2/P3 comparison as D074's n29_doe8p_partition_compare.py,
now including those CALL edges, weighted HIGHER than copybook-sharing
per the user's own taxonomy (CALL = stronger execution-semantic
relation than shared-schema). D074's original script is left
UNMODIFIED as a record of what was actually run at that time; this is
a separate, explicitly-labeled correction, not a silent edit.

Weight ratio fixed BEFORE running, per pre-registration discipline:
w_CALL = 5.0 per verified call edge (unweighted contribution).
w_COPYBOOK = 1.0 per shared copybook (unweighted, matches D074's P2),
or hub-discounted 1/degree(copybook) (matches D074's P3). CALL edges
are NOT hub-discounted (a direct point-to-point call relationship
does not have the same "many unrelated programs share a common
utility" dilution problem a widely-used copybook does).
"""
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
SRC_DIR = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/01_cobol_original/cobol-banking-system-main/src")
OUT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/DOE_DOM22_PARTITION/DOE8P_R1_call_corrected_comparison.json")

TARGET_LOC = 350
HARD_UPPER = 700
W_CALL = 5.0
W_COPYBOOK = 1.0


def load_data():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json", encoding="utf-8"))
    programs = {p["program"]: sorted(p.get("copybooks_used") or []) for p in n09["per_program"]}
    n15 = json.load(open(FACT_GRAPH / "N15_cross_file_resolution.json", encoding="utf-8"))
    call_edges_raw = [(b["caller"], b["callee"]) for b in n15["call_parameter_bindings"]]
    loc = {}
    for f in sorted(SRC_DIR.glob("*.cob")):
        if f.name == "hello.cob":
            continue
        loc[f.name] = sum(1 for _ in open(f, encoding="utf-8", errors="replace"))
    return programs, call_edges_raw, loc


def pairwise_edges(programs, call_edges_raw, weighted):
    copybook_degree = defaultdict(int)
    for cbs in programs.values():
        for cb in cbs:
            copybook_degree[cb] += 1
    copybook_to_programs = defaultdict(list)
    for prog, cbs in programs.items():
        for cb in cbs:
            copybook_to_programs[cb].append(prog)

    edges = defaultdict(float)
    for cb, progs in copybook_to_programs.items():
        w = (W_COPYBOOK / copybook_degree[cb]) if weighted else W_COPYBOOK
        for a, b in combinations(sorted(progs), 2):
            edges[(a, b)] += w

    call_edge_count = 0
    for caller, callee in call_edges_raw:
        if caller not in programs or callee not in programs or caller == callee:
            continue
        a, b = (caller, callee) if caller < callee else (callee, caller)
        edges[(a, b)] += W_CALL
        call_edge_count += 1

    return edges, copybook_degree, call_edge_count


def total_edge_weight(edges):
    return sum(edges.values())


def cut_ratio(edges, cluster_of):
    total = total_edge_weight(edges)
    if total == 0:
        return 0.0, 0.0
    cut = sum(w for (a, b), w in edges.items() if cluster_of[a] != cluster_of[b])
    return cut / total, cut


def partition_size(loc):
    units, current, current_loc = [], [], 0
    for prog in sorted(loc):
        if current and current_loc + loc[prog] > TARGET_LOC:
            units.append(current)
            current, current_loc = [], 0
        current.append(prog)
        current_loc += loc[prog]
    if current:
        units.append(current)
    return units


def partition_connected_component(programs, call_edges_raw):
    parent = {p: p for p in programs}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    copybook_to_programs = defaultdict(list)
    for prog, cbs in programs.items():
        for cb in cbs:
            copybook_to_programs[cb].append(prog)
    for cb, progs in copybook_to_programs.items():
        for i in range(1, len(progs)):
            union(progs[0], progs[i])
    for caller, callee in call_edges_raw:
        if caller in programs and callee in programs:
            union(caller, callee)

    components = defaultdict(list)
    for prog in programs:
        components[find(prog)].append(prog)
    return list(components.values())


def partition_balanced(programs, loc, edges, hard_upper=HARD_UPPER):
    clusters = {p: [p] for p in programs}
    cluster_loc = {p: loc.get(p, 0) for p in programs}

    def cluster_pair_weight(c1, c2):
        total = 0.0
        for a in clusters[c1]:
            for b in clusters[c2]:
                key = (a, b) if a < b else (b, a)
                total += edges.get(key, 0.0)
        return total

    active = list(clusters.keys())
    while True:
        best, best_w = None, 0.0
        for i in range(len(active)):
            for j in range(i + 1, len(active)):
                c1, c2 = active[i], active[j]
                if cluster_loc[c1] + cluster_loc[c2] > hard_upper:
                    continue
                w = cluster_pair_weight(c1, c2)
                if w > best_w:
                    best_w, best = w, (c1, c2)
        if best is None:
            break
        c1, c2 = best
        clusters[c1] = clusters[c1] + clusters[c2]
        cluster_loc[c1] = cluster_loc[c1] + cluster_loc[c2]
        del clusters[c2]
        del cluster_loc[c2]
        active = list(clusters.keys())
    return list(clusters.values())


def analyze(name, units, programs, loc, edges_unweighted, edges_weighted):
    cluster_of = {}
    for idx, u in enumerate(units):
        for p in u:
            cluster_of[p] = idx

    r1, _ = cut_ratio(edges_unweighted, cluster_of)
    r2, _ = cut_ratio(edges_weighted, cluster_of)

    sizes = [sum(loc.get(p, 0) for p in u) for u in units]
    mean_size = sum(sizes) / len(sizes) if sizes else 0
    variance = sum((s - mean_size) ** 2 for s in sizes) / len(sizes) if sizes else 0
    cv = (variance ** 0.5 / mean_size) if mean_size else 0
    r4 = sum(1 for s in sizes if s > HARD_UPPER) / len(sizes) if sizes else 0

    ext = []
    for u in units:
        s = set()
        for p in u:
            for cb in programs.get(p, []):
                s.add(cb)
        ext.append(len(s))

    return {
        "policy": name, "n_units": len(units),
        "R1_cut_ratio_unweighted": round(r1, 4),
        "R2_weighted_cut_ratio": round(r2, 4),
        "R3_size_balance": {"max_LOC": max(sizes) if sizes else 0, "mean_LOC": round(mean_size, 1), "coefficient_of_variation": round(cv, 3)},
        "R4_oversize_violation_rate": round(r4, 4),
        "R5_external_dependency_per_unit_mean": round(sum(ext) / len(ext), 2) if ext else 0,
        "largest_unit_program_fraction": round(max((len(u) for u in units), default=0) / len(programs), 3),
        "programs_per_unit": [len(u) for u in units],
        "audtlog0_cluster_membership": sorted(next((u for u in units if "AUDTLOG0.cob" in u), [])),
    }


def main():
    programs, call_edges_raw, loc = load_data()
    edges_unweighted, copybook_degree, n_call = pairwise_edges(programs, call_edges_raw, weighted=False)
    edges_weighted, _, _ = pairwise_edges(programs, call_edges_raw, weighted=True)
    print(f"Loaded {n_call} real CALL edges (of {len(call_edges_raw)} raw N15 bindings) + copybook-sharing edges", flush=True)

    p0 = partition_size(loc)
    p1 = partition_connected_component(programs, call_edges_raw)
    p2 = partition_balanced(programs, loc, edges_unweighted)
    p3 = partition_balanced(programs, loc, edges_weighted)

    results = {
        "P0_SIZE": analyze("P0_SIZE", p0, programs, loc, edges_unweighted, edges_weighted),
        "P1_CONNECTED_COMPONENT": analyze("P1_CONNECTED_COMPONENT", p1, programs, loc, edges_unweighted, edges_weighted),
        "P2_BALANCED_GRAPH": analyze("P2_BALANCED_GRAPH", p2, programs, loc, edges_unweighted, edges_weighted),
        "P3_SEMANTIC_WEIGHTED_BALANCED_GRAPH": analyze("P3_SEMANTIC_WEIGHTED_BALANCED_GRAPH", p3, programs, loc, edges_unweighted, edges_weighted),
    }

    size_baseline = results["P0_SIZE"]
    selection = {}
    for name, r in results.items():
        if name == "P0_SIZE":
            continue
        selection[name] = {
            "criterion_1_zero_oversize": r["R4_oversize_violation_rate"] == 0.0,
            "criterion_2_weighted_cut_below_size_baseline": r["R2_weighted_cut_ratio"] < size_baseline["R2_weighted_cut_ratio"],
            "criterion_3_largest_unit_not_pathological": r["largest_unit_program_fraction"] < 0.5,
            "criterion_4_external_context_le_size_baseline": r["R5_external_dependency_per_unit_mean"] <= size_baseline["R5_external_dependency_per_unit_mean"] * 1.5,
        }
        selection[name]["ALL_CRITERIA_MET"] = all(selection[name].values())

    pilot_cluster_original = sorted(["ACHRECV0.cob", "AUDTLOG0.cob", "EODPROC0.cob", "EOMPROC0.cob"])
    pilot_cluster_unchanged = results["P3_SEMANTIC_WEIGHTED_BALANCED_GRAPH"]["audtlog0_cluster_membership"] == pilot_cluster_original

    out = {
        "node": "DOE-8P-R1", "task": "CALL_GRAPH_CORRECTION_AUDIT",
        "weight_scheme": {"w_CALL": W_CALL, "w_COPYBOOK": W_COPYBOOK, "call_hub_discounted": False, "copybook_hub_discounted_in_P3": True},
        "n_real_call_edges_used": n_call,
        "results": results,
        "selection_against_prereg_criteria": selection,
        "P_star_recommendation": next((n for n, s in selection.items() if s["ALL_CRITERIA_MET"]), "NONE_MET_ALL_CRITERIA"),
        "DOE7C_P1_pilot_cluster_original": pilot_cluster_original,
        "DOE7C_P1_pilot_cluster_unchanged_under_P3_corrected": pilot_cluster_unchanged,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in out.items() if k != "results"}, indent=2))
    print(json.dumps(results, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
