#!/usr/bin/env python3
"""Step 4 input (owner final decision 2026-11-18, item 3): deterministic inventory of the assets in each validation fixture.

For every query in validation_scenarios.jsonl and every program in its local, P3 and decision-critical node sets, record:
sha256, bytes and lines; COPY members (resolved against copybooks/, recursively, with sha256 and an unresolved list);
static CALL targets (literal) and dynamic CALLs (identifier); EXEC SQL / EXEC CICS counts; and the tests/ programs that
CALL it. It also records the asset types present in the source tree (JCL, SQL and CICS assets are counted, not assumed).

Rules (fixed in this version):
- Source is free-format GnuCOBOL (Makefile: cobc -x -free -I copybooks). '*>' starts a comment to end of line.
- COPY <name>[.] with optional quotes and OF/IN library; the member resolves to copybooks/<NAME>.cpy (case-insensitive).
- CALL "<lit>" / CALL '<lit>' is static; CALL <identifier> is dynamic and is listed, not resolved.
This is an inventory only. It does not define LOCAL; it is the input to the LOCAL / P3 specification freeze.
Usage: python fixture_local_inventory.py -> FIXTURE_LOCAL_INVENTORY.json (refuses overwrite)"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "01_cobol_original" / "cobol-banking-system-main"
SRC, CPY, TESTS = ROOT / "src", ROOT / "copybooks", ROOT / "tests"
OUT = HERE / "FIXTURE_LOCAL_INVENTORY.json"

RE_COPY = re.compile(r"\bCOPY\s+[\"']?([A-Z0-9-]+)[\"']?(?:\s+(?:OF|IN)\s+[\"']?([A-Z0-9-]+)[\"']?)?", re.I)
RE_CALL_LIT = re.compile(r"\bCALL\s+[\"']([A-Z0-9-]+)[\"']", re.I)
RE_CALL_DYN = re.compile(r"\bCALL\s+([A-Z][A-Z0-9-]*)", re.I)
RE_EXEC = re.compile(r"\bEXEC\s+(SQL|CICS)\b", re.I)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def code(p):
    return [l.split("*>", 1)[0] for l in p.read_text(errors="replace").splitlines()]


def resolve_copy(name):
    hits = [f for f in CPY.iterdir() if f.stem.upper() == name.upper()]
    return hits[0] if len(hits) == 1 else None


def copies(p, seen=None):
    """COPY closure of one file: list of {member, file, sha256, depth}; unresolved names separately."""
    seen = set() if seen is None else seen
    out, unres = [], []
    for line in code(p):
        for m in RE_COPY.finditer(line):
            name = m.group(1).upper()
            if name in seen:
                continue
            seen.add(name)
            f = resolve_copy(name)
            if f is None:
                unres.append(name)
                continue
            out.append({"member": name, "file": f.relative_to(ROOT).as_posix(), "sha256": sha(f)})
            sub, sub_un = copies(f, seen)
            out += [dict(x, nested_in=name) for x in sub]
            unres += sub_un
    return out, unres


def program(name):
    p = SRC / name
    if not p.exists():
        return {"file": name, "exists": False}
    lines = code(p)
    text = "\n".join(lines)
    lit = sorted(set(m.upper() for m in RE_CALL_LIT.findall(text)))
    dyn = sorted(set(m.upper() for m in RE_CALL_DYN.findall(text)) - {"USING"})
    cp, un = copies(p)
    pid = p.stem.upper()
    callers = sorted(t.name for t in TESTS.glob("*.cob") if re.search(rf"CALL\s+[\"']{pid}[\"']", t.read_text(errors="replace"), re.I))
    return {"file": p.relative_to(ROOT).as_posix(), "exists": True, "sha256": sha(p), "bytes": p.stat().st_size,
            "lines": len(lines), "copy": cp, "copy_unresolved": un, "call_static": lit, "call_dynamic": dyn,
            "exec": dict(Counter(m.upper() for m in RE_EXEC.findall(text))), "tests_calling": callers}


def main():
    if OUT.exists():
        raise SystemExit("STOP: exists")
    tree = Counter(f.suffix.lower() or f.name for f in ROOT.rglob("*") if f.is_file())
    scen = [json.loads(l) for l in (HERE / "validation_scenarios.jsonl").read_text().splitlines() if l.strip()]
    res = {"tool": "fixture_local_inventory.py", "source_root": ROOT.relative_to(HERE.parents[1]).as_posix(),
           "makefile_sha256": sha(ROOT / "Makefile"), "scenarios_sha256": sha(HERE / "validation_scenarios.jsonl"),
           "asset_types_in_tree": dict(sorted(tree.items())), "fixtures": {}}
    for s in scen:
        dcn = [d["node"] for d in s["decision_critical_dependencies"]]
        names = sorted(set(s["local_context_nodes"]) | set(s["p3_context_nodes"]) | set(dcn))
        res["fixtures"][s["query_id"]] = {
            "expected_context_mode": s["expected_context_mode"], "local_context_nodes": s["local_context_nodes"],
            "p3_context_nodes": s["p3_context_nodes"], "decision_critical_nodes": dcn,
            "programs": {n: program(n) for n in names}}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("wrote", OUT.name, sum(len(f["programs"]) for f in res["fixtures"].values()), "program entries")


if __name__ == "__main__":
    sys.exit(main())
