#!/usr/bin/env python3
"""DOE-7C Stage 0/1 - concrete SIZE vs GRAPH partition strategies over
the real 24-program COBOL corpus (6388 real lines, hello.cob excluded
as trivial). Pure data engineering - no models, no agents, runs
independently of DOE-3R.

Factor A- (SIZE): greedy bin-packing by LOC alone, in a fixed
(alphabetical) program order, ignoring all dependency structure -
mirrors the user's own "naive 10k-line chunking" baseline, scaled to
this corpus's real size.

Factor A+ (GRAPH): connected components of the REAL Program<->Copybook
bipartite usage graph (from N09, the same verified graph used by
DOE-5G) - programs sharing >=1 copybook land in the same work unit;
programs with disjoint copybook sets never do. This is the same "no
fabricated dependency" discipline as D071/D072: uses only real,
already-verified relations.
"""
import json
from pathlib import Path

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
SRC_DIR = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/01_cobol_original/cobol-banking-system-main/src")
OUT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/JAVA/DOE7C_PILOT/partition_design.json")

SIZE_TARGET_LOC = 350  # analogous, scaled-down stand-in for "10k lines" on this ~6.4k-line corpus


def main():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json", encoding="utf-8"))
    programs = {p["program"]: sorted(p.get("copybooks_used") or []) for p in n09["per_program"]}

    loc = {}
    for f in sorted(SRC_DIR.glob("*.cob")):
        if f.name == "hello.cob":
            continue
        loc[f.name] = sum(1 for _ in open(f, encoding="utf-8", errors="replace"))

    # --- Factor A- SIZE: greedy bin-pack in alphabetical order, dependency-blind ---
    size_units = []
    current, current_loc = [], 0
    for prog in sorted(loc):
        if current and current_loc + loc[prog] > SIZE_TARGET_LOC:
            size_units.append(current)
            current, current_loc = [], 0
        current.append(prog)
        current_loc += loc[prog]
    if current:
        size_units.append(current)

    # --- Factor A+ GRAPH: connected components of Program<->Copybook graph ---
    parent = {p: p for p in programs}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    copybook_to_programs = {}
    for prog, cbs in programs.items():
        for cb in cbs:
            copybook_to_programs.setdefault(cb, []).append(prog)
    for cb, progs in copybook_to_programs.items():
        for i in range(1, len(progs)):
            union(progs[0], progs[i])

    components = {}
    for prog in programs:
        components.setdefault(find(prog), []).append(prog)
    graph_units = sorted(components.values(), key=lambda u: -sum(loc.get(p, 0) for p in u))

    def unit_summary(units):
        return [{"programs": sorted(u), "total_loc": sum(loc.get(p, 0) for p in u)} for u in units]

    size_summary = unit_summary(size_units)
    graph_summary = unit_summary(graph_units)

    # Illustrative cross-boundary "cut" comparison for AUDTLOG0 specifically
    audtlog_size_unit = next(u for u in size_summary if "AUDTLOG0.cob" in u["programs"])
    audtlog_graph_unit = next(u for u in graph_summary if "AUDTLOG0.cob" in u["programs"])

    out = {
        "node": "DOE-7C-STAGE-0-1", "task": "PARTITION_DESIGN",
        "total_programs": len(programs), "total_loc": sum(loc.values()),
        "size_target_loc": SIZE_TARGET_LOC,
        "size_partition": {"n_units": len(size_summary), "units": size_summary},
        "graph_partition": {"n_units": len(graph_summary), "units": graph_summary},
        "illustrative_example_AUDTLOG0": {
            "size_partition_groups_it_with": [p for p in audtlog_size_unit["programs"] if p != "AUDTLOG0.cob"],
            "graph_partition_groups_it_with": [p for p in audtlog_graph_unit["programs"] if p != "AUDTLOG0.cob"],
            "shared_copybook_reason": "CPYAUDT",
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in out.items() if k not in ("size_partition", "graph_partition")}, indent=2))
    print(f"SIZE units: {len(size_summary)}  GRAPH units: {len(graph_summary)}")
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
