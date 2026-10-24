#!/usr/bin/env python3
"""DOE-L generator / shortcut / reproducibility audit (no model). Overall READY or BLOCK_DOE_L.
Reuses the frozen N2 audit probes and solver (DOE_N2/doe_n2_audit.py, DOE_N1/doe_n1_audit.py). Block rule for
nuisance-only probes as in N2 (frozen): 95% CI LB of F0-vs-F1 AUC must be <= 0.52 in every audited region.
FAM5 / N2 TEST texts are read only to prove non-overlap (no model, no label use).
Usage: python doe_l_audit.py   (from DOE_L/) -> GENERATOR_AUDIT.json
"""
import collections
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
V3 = HERE.parents[1]
sys.path.insert(0, str(V3 / "DOE_N2"))
sys.path.insert(0, str(V3 / "DOE_N1"))
import doe_n1_audit as A1  # noqa: E402
import doe_n2_audit as A2  # noqa: E402
import doe_n2_generator as G  # noqa: E402

A2.LOCAL_RF = 61   # T_LOCAL receptive field (4 layers x 15 + 1), as audited in N2
LB_BLOCK = 0.52


def load(p):
    with open(p, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh]


def main():
    D = HERE / "DATA"
    t32, t8, val = load(D / "DEV_TRAIN_32K.jsonl"), load(D / "DEV_TRAIN_8K.jsonl"), load(D / "DEV_VAL.jsonl")
    checks, out = {}, {"artifact": "DOE_L_GENERATOR_AUDIT"}

    def chk(name, ok, **info):
        checks[name] = {"pass": bool(ok), **info}

    texts = [r["rendered_input"] for r in t32 + val]
    other = set()
    for p in list((V3 / "DOE_N1" / "DATA").glob("*.jsonl")) + list((V3 / "DOE_N1" / "FRESH1" / "DATA").glob("N1_test*.jsonl")) + list((V3 / "DOE_N2" / "DATA").glob("*.jsonl")):
        with open(p, encoding="utf-8") as fh:
            other |= {json.loads(l)["rendered_input"] for l in fh}
    chk("no_duplicates_within_and_vs_all_N1_N2_incl_FAM5_text_only", len(texts) == len(set(texts)) and not (set(texts) & other),
        dup_within=len(texts) - len(set(texts)), overlap_prior=len(set(texts) & other))
    ids32 = {r["scenario_id"] for r in t32}
    per = collections.Counter(r["scenario_id"].split("-j")[0] for r in t8)
    chk("nested_8k_subset_balanced", {r["scenario_id"] for r in t8} <= ids32 and len(per) == 256 and set(per.values()) == {32})
    mism = sum(A1.solve(r["rendered_input"]) != r["label"] for r in t32 + val)
    chk("independent_solver_100pct", mism == 0, mismatches=mism)
    chk("marks_identical_every_item", all(t[:-3].count("?") == 6 and t[:-3].count("??") == 1 for t in texts))
    chk("length_and_separators", all(len(t) == 1443 and t.count(";") == 240 for t in texts))
    by = collections.defaultdict(dict)
    for r in val:
        by[r["latent_id"]][r["twin_role"]] = r
    bad = 0
    for d in by.values():
        p, m = d["present"]["rendered_input"], d["missing"]["rendered_input"]
        diff = {i for i in range(240) if p[i * 6:(i + 1) * 6] != m[i * 6:(i + 1) * 6]}
        bad += sorted(p) != sorted(m) or diff != {d["present"]["decisive_line"], d["present"]["matched_line"]}
    chk("devval_twins_identical_except_swap", bad == 0, problems=bad, pairs=len(by))
    far = [r for r in val if r["population"] == "far"]
    fo = [A1.solve("".join(r["rendered_input"][i * 6:(i + 1) * 6] if i in G.FAR_SET else G.PAD for i in range(240)) + r["rendered_input"][-3:]) == r["label"] for r in far]
    chk("intended_far_oracle_100pct", all(fo))
    lo = {A1.solve(G.PAD * 229 + r["rendered_input"][229 * 6:]) for r in far}
    chk("local_oracle_uninformative_on_far", lo == {"INSUFFICIENT_EVIDENCE"}, outputs=sorted(lo))
    ffd = [r for r in val if r["factors"]["H"]]
    sel = []
    for r in ffd:
        x = r["subject"]
        nm = lambda i: (i[0] == x[0]) != (i[1] == x[1]) or i == x[::-1]
        sel.append(sum(6 for i in range(240) if i in G.FAR_SET and (l := r["rendered_input"][i * 6:(i + 1) * 6]) != G.PAD and l[3:5] != x and (l[:2] == x or nm(l[3:5]))))
    chk("ffd_candidates_ge_64", min(sel) >= 64, min=min(sel))
    # nuisance-only probes (trained on DEV_TRAIN_8K and on DEV_TRAIN_32K, scored on DEV_VAL far / near)
    rng = np.random.default_rng(20263002)
    probes = {}
    regions = {"devval_far": far, "devval_near": [r for r in val if r["population"] == "near"]}
    for trname, tr in (("8k", t8), ("32k", t32)):
        ytr = np.array([r["factors"]["F"] for r in tr])
        for pname, fn in A2.PROBES.items():
            model = A2.logreg_fit(np.array([fn(r) for r in tr], float), ytr)
            for rn, rows in regions.items():
                if pname == "local" and rn == "devval_near":
                    continue
                s = model(np.array([fn(r) for r in rows], float))
                y = [r["factors"]["F"] for r in rows]
                probes[f"{trname}/{pname}/{rn}"] = {"auc": A2.auc(s, y), "ci": A2.boot_auc(s, y, [r["latent_id"] for r in rows], rng)}
    worst = max((v["ci"][0], k) for k, v in probes.items())
    chk("nuisance_only_probes_at_chance", worst[0] <= LB_BLOCK, worst_ci_lb=worst[0], where=worst[1], rule=f"CI LB <= {LB_BLOCK}")
    out["nuisance_probes"] = probes
    # curriculum pools (fit split) per corpus
    sys.path.insert(0, str(HERE))
    from doe_l_curriculum import eligible  # noqa: E402
    is_val = lambda e: int(hashlib.sha256(str(e.get("base_item", e["scenario_id"])).encode()).hexdigest(), 16) % 10 == 0   # = arh_run_v2.is_val
    pools = {}
    for name, rows in (("8k", t8), ("32k", t32)):
        fit = [e for e in rows if not is_val(e)]
        pools[name] = {f"stage{s}": sum(eligible(e, s) for e in fit) for s in (1, 2, 3)}
    chk("curriculum_pools_nonempty", all(v > 0 for d in pools.values() for v in d.values()), pools=pools)
    # reproducibility: regenerate and compare hashes
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "-I", str(HERE / "doe_l_data.py"), str(Path(tmp) / "x" / "DATA")], check=True, capture_output=True)
        same = all(hashlib.sha256((Path(tmp) / "x" / "DATA" / f).read_bytes()).hexdigest() == hashlib.sha256((D / f).read_bytes()).hexdigest()
                   for f in ("DEV_TRAIN_32K.jsonl", "DEV_TRAIN_8K.jsonl", "DEV_VAL.jsonl"))
    chk("regeneration_bit_identical", same)
    out["checks"] = checks
    out["overall"] = "READY" if all(c["pass"] for c in checks.values()) else "BLOCK_DOE_L"
    out["data_sha256"] = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(D.glob("*.jsonl"))}
    out["audit_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (HERE / "GENERATOR_AUDIT.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps({"overall": out["overall"], "failed": [k for k, c in checks.items() if not c["pass"]], "worst_probe_ci_lb": worst}))


if __name__ == "__main__":
    main()
