#!/usr/bin/env python3
"""Contract-clause list CL-v1 for CT-v1 row 1 (registration only; nothing is evaluated here). See CONTRACT_CLAUSES_CL1.md.

Scope: every static CALL whose caller and callee both lie in some fixture's missing-only CLOSURE program set
(LP-v1: LOCAL target plus decision-critical nodes, validation_scenarios.jsonl).
Clause types (deterministically checkable with the compiler symbol table, `cobc --tsymbols`, on the frozen evidence set):
  K1 arity : number of USING arguments at the CALL = number of USING parameters of the callee's PROCEDURE DIVISION.
  K2 size  : for each position i, byte size of the caller's argument i = byte size of the callee's parameter i.
Writes CONTRACT_CLAUSES_CL1.json (refuses overwrite)."""
from __future__ import annotations

import json
import re
from pathlib import Path

import fixture_local_inventory as FI

HERE = Path(__file__).resolve().parent
OUT = HERE / "CONTRACT_CLAUSES_CL1.json"
STOP = re.compile(r"^(IF|MOVE|END-CALL|ON|NOT|PERFORM|EVALUATE|DISPLAY|ADD|SUBTRACT|COMPUTE|SET|INITIALIZE|GOBACK|CALL|"
                  r"WHEN|ELSE|END-IF|STRING|EXIT|STOP|CONTINUE|WRITE|READ|OPEN|CLOSE)$", re.I)
SKIP = {"BY", "REFERENCE", "CONTENT", "VALUE"}


def using_list(text):
    """Identifiers after USING, up to the first period or statement verb."""
    out = []
    for tok in re.findall(r"[A-Z0-9][A-Z0-9-]*|\.", text, re.I):
        if tok == "." or STOP.match(tok):
            break
        if tok.upper() not in SKIP:
            out.append(tok.upper())
    return out


def calls(prog):
    lines = FI.code(FI.SRC / prog)
    res = []
    for i, line in enumerate(lines):
        m = re.search(r"\bCALL\s+\"([A-Z0-9-]+)\"\s+USING\b(.*)", line, re.I)
        if m:
            res.append((i + 1, m.group(1).upper(), using_list(m.group(2) + " " + " ".join(lines[i + 1:i + 12]))))
    return res


def params(prog):
    lines = FI.code(FI.SRC / prog)
    for i, line in enumerate(lines):
        m = re.search(r"PROCEDURE\s+DIVISION\s+USING\b(.*)", line, re.I)
        if m:
            return i + 1, using_list(m.group(1) + " " + " ".join(lines[i + 1:i + 12]))
    return None, []


def main():
    if OUT.exists():
        raise SystemExit("STOP: exists")
    scen = [json.loads(l) for l in (HERE / "validation_scenarios.jsonl").read_text().splitlines() if l.strip()]
    sets = {s["query_id"]: [s["local_context_nodes"][0]] + [d["node"] for d in s["decision_critical_dependencies"]] for s in scen}
    clauses, seen = [], set()
    for qid, progs in sets.items():
        for caller in progs:
            for line, callee, args in calls(caller):
                if callee + ".cob" not in progs or (caller, line) in seen:
                    continue
                seen.add((caller, line))
                pline, prm = params(callee + ".cob")
                base = {"caller": caller, "call_line": line, "callee": callee + ".cob", "callee_using_line": pline,
                        "args": args, "params": prm, "fixtures": [q for q, ps in sets.items() if caller in ps and callee + ".cob" in ps]}
                clauses.append(dict(base, id=f"K1-{caller[:-4]}-{line}", type="K1_ARITY"))
                for k in range(max(len(args), len(prm))):
                    clauses.append(dict(base, id=f"K2-{caller[:-4]}-{line}-{k + 1}", type="K2_SIZE", position=k + 1))
    res = {"version": "CL-v1", "doc": "SRSM_V3/CONTRACT_CLAUSES_CL1.md", "checker": "cobc --tsymbols (GnuCOBOL 3.1.2)",
           "source_sha256": {p: FI.sha(FI.SRC / p) for p in sorted({c["caller"] for c in clauses} | {c["callee"] for c in clauses})},
           "clauses": clauses}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    for c in clauses:
        if c["type"] == "K1_ARITY":
            print(c["id"], c["callee"], c["args"], c["params"], c["fixtures"])
    print(len(clauses), "clauses")


if __name__ == "__main__":
    main()
