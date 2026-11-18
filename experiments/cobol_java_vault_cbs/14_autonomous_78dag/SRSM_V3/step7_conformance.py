#!/usr/bin/env python3
"""Step 7 conformance check, exactly as frozen in GATE_A_CARD.md §5 (clauses S1-S7 mandatory, N1-N2 recorded).
Writes STEP7_RESULT.json (refuses overwrite). Verdict rule: CONFORMANT if all S pass; NON_CONFORMANT if any S fails;
CONFORMANCE_UNCONFIRMED if no S fails but a mandatory clause is undecidable. S6 clause values (holds / violated) are
corpus findings and do not enter the verdict."""
from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "STEP7_RESULT.json"
CARD_SHA = {"context_controller.py": "ec30b4ab0b022a64"}
STDLIB = {"__future__", "argparse", "json", "collections", "dataclasses", "pathlib", "typing"}
WSL_ROOT = "/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/01_cobol_original/cobol-banking-system-main"


def sha(p):
    return hashlib.sha256((HERE / p).read_bytes()).hexdigest()


def s1():
    got = sha("context_controller.py")[:16]
    return {"pass": got == CARD_SHA["context_controller.py"], "sha256_prefix": got}


def unittest_run(mod):
    r = subprocess.run([sys.executable, "-m", "unittest", mod], cwd=HERE, capture_output=True, text=True)
    tail = (r.stderr or r.stdout).strip().splitlines()[-3:]
    return {"pass": r.returncode == 0, "returncode": r.returncode, "tail": tail}


def s3():
    from context_controller import route
    rows = {}
    for line in (HERE / "validation_scenarios.jsonl").read_text().splitlines():
        if line.strip():
            s = json.loads(line)
            r = route(s)
            rows[s["query_id"]] = {"mode": r["context_mode"], "expected": s["expected_context_mode"],
                                   "p3_bc": r.get("bundling_completeness"), "expected_p3_bc": s.get("expected_p3_bc")}
    ok = all(v["mode"] == v["expected"] and v["p3_bc"] == v["expected_p3_bc"] for v in rows.values())
    return {"pass": ok, "fixtures": rows}


def s4():
    import local_p3_spec as LP
    rec = json.loads((HERE / "LOCAL_P3_SPEC_V1.json").read_text())
    units, check, _ = LP.p3_units()
    diffs = [] if units == rec["p3_units"] else ["p3_units"]
    scen = [json.loads(l) for l in (HERE / "validation_scenarios.jsonl").read_text().splitlines() if l.strip()]
    for s in scen:
        tgt = s["local_context_nodes"]
        dcn = [d["node"] for d in s["decision_critical_dependencies"]]
        loc, _ = LP.context(tgt)
        clo, _ = LP.context(tgt + [n for n in dcn if n not in tgt])
        f = rec["fixtures"][s["query_id"]]
        if loc != f["LOCAL"] or clo != f["CLOSURE_missing_only"]:
            diffs.append(s["query_id"])
    return {"pass": not diffs and all(check.values()), "diffs": diffs, "regeneration_checks": check}


def s5():
    import structural_analysis as SA
    rec = json.loads((HERE / "STRUCTURAL_ANALYSIS_V1.json").read_text())
    lp, _ = SA.regime([{"T"}], lambda local: [p | {"T"} for p in SA.subsets(("A", "B", "C"))])
    gen, _ = SA.regime([s for s in SA.subsets(SA.U) if s], lambda local: [s for s in SA.subsets(SA.U) if s])
    return {"pass": lp == rec["LP_v1_regime"] and gen == rec["general_regime"],
            "LP_v1_equal": lp == rec["LP_v1_regime"], "general_equal": gen == rec["general_regime"]}


def symbols(prog):
    cmd = (f"cd '{WSL_ROOT}' && cobc -fsyntax-only -free -I copybooks -t /tmp/s7.lst --tsymbols src/{prog} >/dev/null 2>&1; "
           f"cat /tmp/s7.lst")
    out = subprocess.run(["wsl", "-e", "bash", "-lc", cmd], capture_output=True, encoding="utf-8", errors="replace").stdout
    sizes = {}
    for m in re.finditer(r"^(\d{5})\s+[A-Z-]+(?:\s+[A-Z-]+)?\s+(\d{2})\s+([A-Z0-9-]+)", out, re.M):
        sizes.setdefault(m.group(3).upper(), int(m.group(1)))
    return sizes


def s6():
    cl = json.loads((HERE / "CONTRACT_CLAUSES_CL1.json").read_text())
    progs = sorted({c["caller"] for c in cl["clauses"]} | {c["callee"] for c in cl["clauses"]})
    sym = {p: symbols(p) for p in progs}
    rows = []
    for c in cl["clauses"]:
        if c["type"] == "K1_ARITY":
            rows.append({"id": c["id"], "decidable": True, "holds": len(c["args"]) == len(c["params"])})
            continue
        i = c["position"] - 1
        a = sym[c["caller"]].get(c["args"][i]) if i < len(c["args"]) else None
        p = sym[c["callee"]].get(c["params"][i]) if i < len(c["params"]) else None
        dec = a is not None and p is not None
        rows.append({"id": c["id"], "arg": c["args"][i] if i < len(c["args"]) else None, "arg_bytes": a,
                     "param": c["params"][i] if i < len(c["params"]) else None, "param_bytes": p,
                     "decidable": dec, "holds": (a == p) if dec else None})
    n_dec = sum(r["decidable"] for r in rows)
    return {"pass": n_dec == len(rows), "decidable": n_dec, "total": len(rows),
            "violated": [r["id"] for r in rows if r["holds"] is False], "clauses": rows}


def s7():
    tree = ast.parse((HERE / "context_controller.py").read_text())
    mods = {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
           {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    pat = re.compile(r"validation_scenarios\.jsonl[\"']\s*\)\s*\.\s*(write_text|write_bytes|open\([^)]*[\"'][wa])|"
                     r"open\([^)]*validation_scenarios[^)]*[\"'][wa]")
    writers = sorted(p.relative_to(HERE).as_posix() for p in HERE.rglob("*.py") if pat.search(p.read_text(errors="replace")))
    return {"pass": mods <= STDLIB and not writers, "controller_imports": sorted(mods), "scenario_writers": writers,
            "method": "static: ast imports of context_controller.py; regex for writes to validation_scenarios.jsonl in all SRSM_V3 *.py"}


def main():
    if OUT.exists():
        raise SystemExit("STOP: exists")
    S = {"S1": s1(), "S2": unittest_run("test_context_controller"), "S3": s3(), "S4": s4(), "S5": s5(), "S6": s6(), "S7": s7()}
    N = {"N1": unittest_run("test_x22_portfolio"), "N2": {"status": "NOT_APPLICABLE", "reason": "CT-v1 has no implementation"}}
    undecidable = [k for k, v in S.items() if v.get("pass") is None]
    failed = [k for k, v in S.items() if v.get("pass") is False]
    verdict = "NON_CONFORMANT" if failed else ("CONFORMANCE_UNCONFIRMED" if undecidable else "CONFORMANT")
    res = {"card": "SRSM_V3/GATE_A_CARD.md", "verdict": verdict, "failed": failed, "mandatory": S, "recorded": N}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(verdict, failed, {k: v["pass"] for k, v in S.items()}, "N1", N["N1"]["pass"])
    print("S6", S["S6"]["decidable"], "/", S["S6"]["total"], "violated", S["S6"]["violated"])


if __name__ == "__main__":
    main()
