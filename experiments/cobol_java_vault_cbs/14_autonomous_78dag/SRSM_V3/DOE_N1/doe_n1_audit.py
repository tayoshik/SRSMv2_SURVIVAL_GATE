#!/usr/bin/env python3
"""DOE-N1 generator / shortcut / leakage / design audit -> BLOCK_RUN if any check fails.
Independent of the generator's oracle: the symbolic solver below is a separate implementation.
Usage: python doe_n1_audit.py DATA_DIR OUT_JSON
"""
import collections
import csv
import itertools
import json
import sys
from pathlib import Path

LW, NL = 6, 240


def solve(text):
    """Independent solver: forward simulation over sets of (Q, setter) states."""
    x = text[-2:]
    states = {(None, None)}
    for i in range(NL):
        ln = text[i * LW:i * LW + LW]
        if ln == "-----;" or ln[3:5] != x:
            continue
        actors = [ln[:2]] if ln[:2] != "??" else ["#UNKNOWN"]
        verbs = [ln[2]] if ln[2] != "?" else list("sckrpnw")
        nxt = set()
        for q, st in states:
            for a in actors:
                for v in verbs:
                    if v == "s":
                        nxt.add((1, a))
                    elif v == "c":
                        nxt.add((0, None))
                    elif v == "r" and q == 1:
                        if "#UNKNOWN" in (a, st):
                            nxt.update({(0, None), (1, st)})
                        elif a == st:
                            nxt.add((0, None))
                        else:
                            nxt.add((q, st))
                    else:
                        nxt.add((q, st))
        states = nxt
    qs = {q for q, _ in states}
    return "YES" if qs == {1} else "NO" if qs == {0} else "INSUFFICIENT_EVIDENCE"


def lookup_acc(rows, key):
    """Best in-sample lookup classifier accuracy (optimistic upper bound) and majority rate."""
    by = collections.defaultdict(collections.Counter)
    for r in rows:
        by[key(r)][r["label"]] += 1
    acc = sum(c.most_common(1)[0][1] for c in by.values()) / len(rows)
    maj = collections.Counter(r["label"] for r in rows).most_common(1)[0][1] / len(rows)
    return acc, maj


def subj_lines(r):
    t, x = r["rendered_input"], r["subject"]
    return [t[i * LW:i * LW + LW] for i in range(NL) if t[i * LW + 3:i * LW + 5] == x and t[i * LW:i * LW + LW] != "-----;"]


def main():
    d, out = Path(sys.argv[1]), Path(sys.argv[2])
    tr = [json.loads(l) for l in open(d / "N1_train.jsonl", encoding="utf-8")]
    te = [json.loads(l) for l in open(d / "N1_test.jsonl", encoding="utf-8")]
    tw = [json.loads(l) for l in open(d / "N1_test_twins.jsonl", encoding="utf-8")]
    cfg = json.load(open(d.parent / "GENERATOR_CONFIG.json"))
    checks = {}

    def chk(name, ok, **info):
        checks[name] = {"pass": bool(ok), **info}

    # 1 cross-split duplicates / identity pools
    trt = {r["rendered_input"] for r in tr}
    chk("01_no_cross_split_duplicates", not (trt & {r["rendered_input"] for r in te + tw}))
    letters = lambda rows: {r["subject"][0] for r in rows}
    chk("01b_identity_pools_disjoint", not (letters(tr) & letters(te)))
    # 2 independent solver reproduces every label
    bad = [r["scenario_id"] for r in tr + te + tw if solve(r["rendered_input"]) != r["label"]]
    chk("02_independent_solver_100pct", not bad, n_mismatch=len(bad), examples=bad[:5])
    # 3 exact length identical everywhere (length carries no information)
    lens = {len(r["rendered_input"]) for r in tr + te + tw}
    chk("03_all_inputs_identical_length", lens == {1443}, lengths=sorted(lens))
    # 4 label balance per cell x family (complete: YES 50%; incomplete: all OPEN)
    bal = {}
    for (cell, fam), rows in itertools.groupby(sorted(te, key=lambda r: (r["cell"], r["family"])), key=lambda r: (r["cell"], r["family"])):
        rows = list(rows)
        c = collections.Counter(r["label"] for r in rows)
        bal[f"{cell}|{fam}"] = dict(c)
    ok4 = all((set(v) == {"INSUFFICIENT_EVIDENCE"}) or (v.get("YES", 0) == v.get("NO", 0) and len(v) == 2) for v in bal.values())
    chk("04_label_balance_per_cell_family", ok4, n_groups=len(bal))
    trc = collections.Counter((tuple(sorted(r["factors"].items())), r["underlying"]) for r in tr)
    chk("04b_train_full_factorial_balanced", len(set(trc.values())) == 1 and len(trc) == 256, groups=len(trc))
    comp = [r for r in te if r["factors"]["F"] == 0]
    # 5 factor/format lookup must not predict the label (complete items)
    pos = [r for r in comp]
    acc5, maj5 = lookup_acc(pos, lambda r: (r["factors"]["B"], r["relevant_lines"][1] - r["relevant_lines"][0] > 3))
    chk("05_position_gap_lookup", acc5 <= maj5 + 0.10, acc=acc5, majority=maj5)
    acc5b, maj5b = lookup_acc(comp, lambda r: (tuple(r["factors"].values()), r["family"]))
    chk("05b_factor_family_lookup", acc5b <= maj5b + 0.10, acc=acc5b, majority=maj5b)
    # 6 contradiction: majority vote over all subject lines must not solve C-high cells; reports alone uninformative
    def vote(r):
        s = sum({"s": 1, "p": 1, "c": -1, "n": -1}.get(l[2], 0) for l in subj_lines(r))
        return "YES" if s > 0 else "NO" if s < 0 else None
    ch = [r for r in comp if r["factors"]["C"] == 1]
    mv = sum((vote(r) == r["label"]) + 0.5 * (vote(r) is None) for r in ch) / len(ch)
    chk("06_majority_vote_not_sufficient_in_C_high", mv <= 0.70, majority_vote_acc=mv)
    rep = lambda r: "YES" if sum({"p": 1, "n": -1}.get(l[2], 0) for l in subj_lines(r)) > 0 else "NO"
    racc = sum(rep(r) == r["label"] for r in ch) / len(ch)
    chk("06b_reports_alone_uninformative", abs(racc - 0.5) <= 0.10, report_only_acc=racc)
    # 7 local-window shortcut on FAR cells: verb bag of the last 60 characters -> label
    far = [r for r in comp if r["factors"]["B"] == 1]
    acc7, maj7 = lookup_acc(far, lambda r: tuple(sorted(collections.Counter(r["rendered_input"][-60:][2::6]).items())))
    chk("07_last60_lexical_far", acc7 <= maj7 + 0.10, acc=acc7, majority=maj7)
    # 8 'any ? on a subject line' alone must not decide OPEN across all cells
    q = lambda r: any("?" in l[:3] for l in subj_lines(r))
    acc8 = sum(q(r) == (r["label"] == "INSUFFICIENT_EVIDENCE") for r in te) / len(te)
    chk("08_subject_redaction_presence_not_perfect", acc8 < 1.0, acc=acc8,
        note="legitimate partial cue (locating a redacted subject line is part of the task); must not be perfect")
    # 9 distance zones as declared
    dist_ok = all((min(r["evidence_distance"]) >= 1000) if r["factors"]["B"] else (max(r["evidence_distance"]) <= 60) for r in tr + te)
    chk("09_distance_levels_realized", dist_ok)
    # 10 Factor-A orthogonality: relevant positions, length, query position and label independent of A
    def corr(xs, ys):
        n = len(xs); mx, my = sum(xs) / n, sum(ys) / n
        sx = sum((a - mx) ** 2 for a in xs) ** .5; sy = sum((b - my) ** 2 for b in ys) ** .5
        return sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / (sx * sy) if sx and sy else 0.0
    A = [r["factors"]["A"] for r in te]
    cr = {"relevant_line_R1": corr(A, [r["relevant_lines"][0] for r in te]),
          "relevant_line_R2": corr(A, [r["relevant_lines"][1] for r in te]),
          "label_yes": corr([r["factors"]["A"] for r in comp], [r["label"] == "YES" for r in comp]),
          "n_subject_lines": corr(A, [len(subj_lines(r)) for r in te])}
    chk("10_factor_A_not_aliased", all(abs(v) < 0.10 for v in cr.values()), correlations=cr,
        constant=["input length 1443", "query position 1440-1442", "relevant events = 2"],
        by_definition="eligible-event count (40 vs 240) IS Factor A (density = 2/eligible); padding count = 240 - eligible")
    dens = sorted({r["realized_event_density"] for r in te})
    chk("10b_density_levels", dens == [2 / 240, 2 / 40], realized=dens)
    # 11 design properties (Resolution IV; priority interactions on distinct alias chains)
    dp = cfg["design_properties"]
    chk("11_design_resolution_iv", dp["resolution_iv"] and dp["orthogonal_mains"] and dp["balanced"]
        and dp["priority_interactions_distinct_chains"] and dp["predicted_regime_cell_complete_evidence"], **dp)
    # 12 twins: byte-identical except the history line; label flipped
    byid = {r["scenario_id"]: r for r in te}
    tw_ok = all(sum(a != b for a, b in zip(t["rendered_input"], byid[t["twin_of"]]["rendered_input"])) <= 2
                and t["label"] != byid[t["twin_of"]]["label"] for t in tw)
    chk("12_counterfactual_twins_minimal", tw_ok, n=len(tw))
    # 13 no demographic / natural-language tokens
    chk("13_no_demographic_tokens", all(set(r["rendered_input"]) <= set("ABCDEFGHIJKLMNOPQRSTUVWXYZsckrpnw?-;") for r in tr + te + tw))
    overall = "READY" if all(v["pass"] for v in checks.values()) else "BLOCK_RUN"
    res = {"artifact": "DOE_N1_GENERATOR_AUDIT", "overall": overall, "checks": checks,
           "per_cell_family_labels": bal, "data_sha256": cfg["data_sha256"]}
    out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    for k, v in checks.items():
        print(("PASS " if v["pass"] else "FAIL ") + k, {kk: vv for kk, vv in v.items() if kk not in ("pass", "two_factor_alias_chains", "examples", "note")})
    print("OVERALL", overall)


if __name__ == "__main__":
    main()
