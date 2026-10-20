#!/usr/bin/env python3
"""DOE-N2 generator / shortcut / alias audit (GENERATOR_AUDIT_PLAN.md). No model is involved.
Overall READY only if every check passes; any failure -> BLOCK_N2 (training must not start).

Block rule for nuisance-only probes (frozen in this file before its first run): a probe is trained on N2_train
(F0 present vs F1 missing) and scored on held-out corpora; if the 95% cluster-bootstrap CI lower bound of its
F0-vs-F1 AUC exceeds 0.52 in any audited region, the audit fails (BLOCK_N2). The local (T_LOCAL-receptive-
field) probe is audited on far items only (near items are legitimately solvable locally).
FAM5 is sealed for model evaluation; this audit inspects its data only (no model ever touches it here).
Usage: python doe_n2_audit.py   (from DOE_N2/)  -> GENERATOR_AUDIT.json
"""
import collections
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
V3 = HERE.parent
sys.path.insert(0, str(V3 / "DOE_N1"))
sys.path.insert(0, str(HERE))
import doe_n1_audit as A1  # noqa: E402  (independent solver from N1, unchanged)
import doe_n2_generator as G  # noqa: E402
import alias_audit_n2 as AA  # noqa: E402

LW, NL, TOTAL = 6, 240, 1443
FAR_SET = G.FAR_SET
LOCAL_RF = None  # set from the model config below
AUC_LB_BLOCK, B_BOOT, SEED = 0.52, 500, 20262021
VERB_SLOT = "sckrpnw?"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def load(name):
    return [json.loads(l) for l in open(HERE / "DATA" / f"N2_{name}.jsonl", encoding="utf-8")]


def lines_of(t):
    return [t[i * LW:(i + 1) * LW] for i in range(NL)]


# ------------------------------------------------------------------ nuisance-only feature sets (no subject-line identification)
def f_count(r):
    t = r["rendered_input"][:-3]
    ls = lines_of(r["rendered_input"])
    return [t.count("?"), t.count("??"), t.count(";"), sum(l != G.PAD for l in ls), sum(l == G.PAD for l in ls)]


def f_markpos(r):
    ls = lines_of(r["rendered_input"])
    idx = [i for i, l in enumerate(ls) if "?" in l]
    hist = [0] * 12
    for i in idx:
        hist[i // 20] += 1
    return hist + [min(idx), max(idx), float(np.mean(idx)), float(np.std(idx))]


def f_chars(r):
    t = r["rendered_input"][:-3]
    ls = lines_of(r["rendered_input"])
    return [t.count(c) for c in LETTERS] + [sum(l[2] == v for l in ls if l != G.PAD) for v in VERB_SLOT] + [t.count("-")]


def f_subject(r):
    ls, x = lines_of(r["rendered_input"]), r["subject"]
    nm = lambda i: (i[0] == x[0]) != (i[1] == x[1]) or i == x[::-1]
    return [sum(l[:2] == x for l in ls), sum(l[3:5] == x for l in ls), sum(nm(l[3:5]) for l in ls if l != G.PAD),
            sum(nm(l[:2]) for l in ls if l != G.PAD), r["rendered_input"].count(x)]


def f_local(r):
    s = r["rendered_input"][-LOCAL_RF:]
    ls = lines_of(r["rendered_input"])[-10:]
    onehot = [int(l[2] == v) for l in ls for v in VERB_SLOT]
    return [s.count(c) for c in LETTERS] + [s.count(v) for v in VERB_SLOT] + [s.count("-")] + onehot


PROBES = {"count": f_count, "markpos": f_markpos, "chars": f_chars, "subject": f_subject, "local": f_local}


def logreg_fit(X, y, lam=1e-2, it=25):
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = np.hstack([np.ones((len(X), 1)), (X - mu) / sd])
    w = np.zeros(Z.shape[1])
    for _ in range(it):
        p = 1 / (1 + np.exp(-Z @ w))
        g = Z.T @ (p - y) + lam * w
        H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    return lambda X2: np.hstack([np.ones((len(X2), 1)), (X2 - mu) / sd]) @ w


def auc(s, y):
    s, y = np.asarray(s, float), np.asarray(y, int)
    _, inv, cnt = np.unique(s, return_inverse=True, return_counts=True)
    rk = (np.cumsum(cnt) - (cnt - 1) / 2)[inv]
    n1, n0 = y.sum(), len(y) - y.sum()
    return float((rk[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def boot_auc(s, y, cl, rng):
    s, y, cl = np.asarray(s), np.asarray(y), np.asarray(cl)
    uc, inv = np.unique(cl, return_inverse=True)
    order = np.argsort(inv, kind="stable")
    sizes = np.bincount(inv)
    assert (sizes == sizes[0]).all(), "clusters must have equal size (twin pairs)"
    M = order.reshape(len(uc), sizes[0])          # row k = member indices of cluster k
    vals = []
    for _ in range(B_BOOT):
        pick = M[rng.integers(0, len(uc), len(uc))].ravel()
        vals.append(auc(s[pick], y[pick]))
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def main():
    global LOCAL_RF
    out, checks = {"artifact": "DOE_N2_GENERATOR_AUDIT"}, {}

    def chk(name, ok, **info):
        checks[name] = {"pass": bool(ok), **info}

    # model-config facts (static, from source)
    cp = (V3.parents[3] / "config_presets.py").read_text(encoding="utf-8", errors="replace")
    tiny = cp[cp.index("def tiny"):cp.index("def tiny") + 1500]
    n_layers = int(re.search(r"n_layers=(\d+)", tiny).group(1))
    max_len = int(re.search(r"^MAX_LEN\s*=\s*(\d+)", (V3.parents[1] / "11_tools" / "n29_safe01_train.py").read_text(), re.M).group(1))
    window = 16
    LOCAL_RF = n_layers * (window - 1) + 1
    out["model_facts"] = {"n_layers": n_layers, "window": window, "t_local_receptive_field": LOCAL_RF, "max_len": max_len}

    tr, te, f5 = load("train"), load("test"), load("fam5_sealed")
    corp = {"train": tr, "test": te, "fam5_sealed": f5}

    # A01 duplicates incl. every DOE-N1 split
    n1 = set()
    for p in list((V3 / "DOE_N1" / "DATA").glob("*.jsonl")) + list((V3 / "DOE_N1" / "FRESH1" / "DATA").glob("N1_test*.jsonl")):
        n1 |= {json.loads(l)["rendered_input"] for l in open(p, encoding="utf-8")}
    allt = [r["rendered_input"] for rows in corp.values() for r in rows]
    chk("A01_no_duplicates_within_across_and_vs_N1", len(allt) == len(set(allt)) and not (set(allt) & n1),
        n_dup_within=len(allt) - len(set(allt)), n_overlap_N1=len(set(allt) & n1))
    chk("A01b_identity_pools", all(r["subject"][0] in G.POOLS["train"] for r in tr) and all(r["subject"][0] in G.POOLS["test"] for r in te + f5))
    # A02 independent solver
    mism = {k: sum(A1.solve(r["rendered_input"]) != r["label"] for r in rows) for k, rows in corp.items()}
    chk("A02_independent_solver_100pct", not any(mism.values()), mismatches=mism)
    chk("A03_length_1443_and_240_separators", all(len(t) == TOTAL and t.count(";") == NL for t in allt))
    # A04 / N11 balance
    bal = collections.Counter((r["cell"], r["family"], r["twin_role"], r["underlying"]) for r in te)
    vals = set(bal.values())
    chk("A04_N11_test_balance_cell_family_role_underlying", vals == {60}, counts=sorted(vals))
    bal5 = collections.Counter((r["cell"], r["twin_role"], r["underlying"]) for r in f5)
    chk("A04_N11_fam5_balance", set(bal5.values()) == {60}, counts=sorted(set(bal5.values())))
    tb = collections.Counter(tuple(r["factors"][k] for k in "ABCDEFG") + (r["factors"]["H"] or 0,) for r in tr)
    combos = collections.Counter(tuple(r["factors"][k] for k in "ABCDEFG") for r in tr)
    chk("A04b_train_full_factorial_ABCDEFG_balanced", set(combos.values()) == {64} and len(combos) == 128, n_combos=len(combos))
    chk("A09_distance_levels_realised", all(all(d <= 60 for d in r["evidence_distance"]) if r["factors"]["B"] == 0 else all(d >= 1000 for d in r["evidence_distance"]) for rows in corp.values() for r in rows))
    # N11 twins: exact pairs, identical char multisets, differ only on decisive + matched line
    tw_bad = collections.Counter()
    for rows in (te, f5):
        by = collections.defaultdict(dict)
        for r in rows:
            by[r["latent_id"]][r["twin_role"]] = r
        for lid, d in by.items():
            if set(d) != {"present", "missing"}:
                tw_bad["incomplete"] += 1
                continue
            p, m = d["present"]["rendered_input"], d["missing"]["rendered_input"]
            if sorted(p) != sorted(m):
                tw_bad["multiset"] += 1
            diff = {i for i in range(NL) if p[i * LW:(i + 1) * LW] != m[i * LW:(i + 1) * LW]}
            if diff != {d["present"]["decisive_line"], d["present"]["matched_line"]}:
                tw_bad["diff_lines"] += 1
            if p[-3:] != m[-3:] or d["present"]["relevant_lines"] != d["missing"]["relevant_lines"]:
                tw_bad["query_or_positions"] += 1
    chk("N11_twins_identical_except_swap", not tw_bad, problems=dict(tw_bad))
    # N12 FFD placement
    ffd_bad = 0
    for r in te + f5:
        if r["factors"]["H"]:
            x = r["subject"]
            for i, l in enumerate(lines_of(r["rendered_input"])):
                if l != G.PAD and l[3:5] != x and i not in FAR_SET:
                    a, t2 = l[:2], l[3:5]
                    if (a != "??" and set(a) & set(x)) or set(t2) & set(x):
                        ffd_bad += 1
    chk("N12_ffd_similar_distractors_only_far", ffd_bad == 0, violations=ffd_bad)
    # N13a / N14
    chk("N13a_far_evidence_beyond_t_local_rf", all(min(r["evidence_distance"]) > LOCAL_RF for rows in corp.values() for r in rows if r["factors"]["B"] == 1), t_local_rf=LOCAL_RF)
    chk("N14_t_global_window_covers_input", max_len + 1 >= TOTAL, window=max_len + 1)
    # N15 SF2 must select (FFD)
    sel = []
    for r in te + f5:
        if r["factors"]["H"]:
            x = r["subject"]
            nm = lambda i: (i[0] == x[0]) != (i[1] == x[1]) or i == x[::-1]
            sel.append(sum(LW for i, l in enumerate(lines_of(r["rendered_input"])) if i in FAR_SET and l != G.PAD and l[3:5] != x and (l[:2] == x or nm(l[3:5]))))
    chk("N15_ffd_candidate_positions_ge_4x_topk", min(sel) >= 64, min=min(sel), median=float(np.median(sel)))
    # N16 marks
    chk("N16a_identical_marks_every_item", all(t[:-3].count("?") == 6 and t[:-3].count("??") == 1 for t in allt))
    # N18 intended far-evidence oracle: solver on far-zone lines only (B=1 items)
    far_mask = lambda t: "".join(t[i * LW:(i + 1) * LW] if i in FAR_SET else G.PAD for i in range(NL)) + t[-3:]
    fo = [A1.solve(far_mask(r["rendered_input"])) == r["label"] for r in te + f5 if r["factors"]["B"] == 1]
    chk("N18_intended_far_oracle_100pct", all(fo), acc=sum(fo) / len(fo))
    loc_mask = lambda t: G.PAD * (NL - 11) + t[(NL - 11) * LW:]
    lo = [A1.solve(loc_mask(r["rendered_input"])) for r in te if r["factors"]["B"] == 1]
    chk("N18b_local_oracle_far_items_uninformative", set(lo) == {"INSUFFICIENT_EVIDENCE"}, outputs=dict(collections.Counter(lo)))
    # N17 nuisance-only probes
    rng = np.random.default_rng(SEED)
    regions = {
        "test_all": [r for r in te], "test_far_primary": [r for r in te if r["cell"].startswith("MF") and r["factors"]["B"] == 1],
        "test_ffd": [r for r in te if r["cell"].startswith("FFD")], "test_near": [r for r in te if r["factors"]["B"] == 0],
        "fam5_all": f5, "fam5_far": [r for r in f5 if r["factors"]["B"] == 1]}
    probes = {}
    ytr = np.array([r["factors"]["F"] for r in tr])
    for pname, fn in PROBES.items():
        Xtr = np.array([fn(r) for r in tr], float)
        model = logreg_fit(Xtr, ytr)
        res = {}
        for rname, rows in regions.items():
            if pname == "local" and rname in ("test_all", "test_near", "fam5_all"):
                continue
            X = np.array([fn(r) for r in rows], float)
            s, y = model(X), [r["factors"]["F"] for r in rows]
            res[rname] = {"auc": auc(s, y), "ci": boot_auc(s, y, [r["latent_id"] for r in rows], rng)}
        if pname != "local":   # pair-level identity: fraction of twin pairs with identical features
            by = collections.defaultdict(list)
            for r in te:
                by[r["latent_id"]].append(tuple(fn(r)))
            res["twin_pairs_identical_features"] = sum(len(set(v)) == 1 for v in by.values()) / len(by)
        probes[pname] = res
    out["nuisance_probes"] = probes
    worst = max((v["ci"][0], p, rn) for p, rr in probes.items() for rn, v in rr.items() if isinstance(v, dict))
    chk("N17_nuisance_only_probes_at_chance", worst[0] <= AUC_LB_BLOCK, worst_ci_lb=worst[0], probe=worst[1], region=worst[2], rule=f"CI LB <= {AUC_LB_BLOCK}")
    # legitimate partial cue (reported): any redaction mark on a subject-target line
    leg = [(int(any("?" in l and l[3:5] == r["subject"] for l in lines_of(r["rendered_input"]))), r["factors"]["F"]) for r in te]
    out["legitimate_subject_line_mark_auc"] = auc([a for a, _ in leg], [b for _, b in leg])
    # alias audit on realised cells + design matrix equality
    cells = {}
    for r in te:
        cells[r["cell"]] = {k: r["factors"][k] for k in "ABCDEGH"}
    mf = [v for k, v in cells.items() if k.startswith("MF")]
    a = AA.audit(mf, "ABCDEG")
    chk("ALIAS_required_2fi_clear_full_factorial", a["ok_required_mutually_clear"] and a["ok_required_clear_of_main"] and a["ok_required_clear_of_all_2fi"] and len(mf) == 64)
    dm = {r["cell"]: {k: int(r[k]) for k in "ABCDEGH"} for r in csv.DictReader(open(HERE / "DESIGN_MATRIX_DRAFT.csv"))}
    chk("DESIGN_matrix_matches_csv", dm == cells, n_cells=len(cells))
    out["checks"] = checks
    out["overall"] = "READY" if all(c["pass"] for c in checks.values()) else "BLOCK_N2"
    out["data_sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((HERE / "DATA").glob("*.jsonl"))}
    out["audit_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (HERE / "GENERATOR_AUDIT.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps({"overall": out["overall"], "failed": [k for k, c in checks.items() if not c["pass"]]}))
    for p, rr in probes.items():
        print(p, {k: (round(v["auc"], 3), [round(x, 3) for x in v["ci"]]) if isinstance(v, dict) else round(v, 3) for k, v in rr.items()})
    print("legit subject-line-mark AUC", round(out["legitimate_subject_line_mark_auc"], 3), "| N15", checks["N15_ffd_candidate_positions_ge_4x_topk"])


if __name__ == "__main__":
    main()
