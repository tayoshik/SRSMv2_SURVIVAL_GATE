#!/usr/bin/env python3
"""DOE-N1 unified latent-state generator (deterministic oracle; no model or AI judgement in labels).

Surface: 240 fixed-width lines of 6 characters + a 3-character query  ->  every input is exactly
1443 characters (= model positions; char tokenizer). Line kinds:
    "AAvBB;"   event: actor AA, verb v, target BB      "-----;"   padding (not an eligible event)
Verbs acting on the target (causal):  s set Q:=1 (setter := actor) | c clear Q:=0 | k keep (no change)
                                      r recover: Q:=0 iff Q==1 and actor == setter, else no change
Verbs without effect:                 p report "target is 1" | n report "target is 0" | w neutral
'?' replaces a verb (any of the 7 verbs) or '??' an actor (any actor) - the oracle enumerates.
The query "?XX" asks for Q(XX) at the end.  Q starts UNKNOWN (only s/c establish it).
Oracle: the set of reachable Q over all redaction completions; {1} -> YES, {0} -> NO, otherwise
(several values or UNKNOWN) -> INSUFFICIENT_EVIDENCE (= OPEN).

Factors (0 = low difficulty / off, 1 = high difficulty / on):
  A relevant-event density  0: 40 eligible event lines (2 relevant = 5%) + 200 padding lines
                            1: 240 eligible event lines (2 relevant = 1/120 = 0.83%)
  B evidence distance       0: both relevant lines start <= 60 positions before the last position
                            1: both start >= 1000 positions before it
  C contradiction           0: no report lines   1: 4 report lines (p/n) about the subject, report
                            composition 4-0/0-4/3-1/1-3 uniform and independent of the label
  D distractor similarity   0: neutral 'w' events among IDs sharing no letter with the subject
                            1: causal/report verbs; near-miss target IDs (one letter differs) or the
                               subject as actor (structural near-miss); never the subject as target
  E path dependence         0: the last relevant line determines Q   1: the last relevant line is an
                            identical observation (k, or r) whose meaning depends on the history line
  F evidence completeness   0: complete   1: one decisive relation redacted -> OPEN
  G dynamic state           0: no regime change after establishment   1: transition then recovery attempt
Relevant pair (R1 < R2, both target the subject):
  E0G0  R1 = R2 = s (YES) or c (NO)               E0G1  R1 = s; R2 = s (YES) or c (NO, recovered)
  E1G0  R1 = s (YES) or c (NO); R2 = k            E1G1  R1 = s by P; R2 = r by P (NO) or by P' != P (YES)
Redaction: F1 -> decisive element ('?' on R2 verb for E0, on R1 verb for E1G0, '??' on R1 actor for
E1G1). F0 -> E0 cells redact the non-decisive R1 verb in half of the scenarios. Every scenario also
has 2 redacted distractor verbs (so '?' presence is uninformative by itself).
Scenario families (generative topology of distractor events; blocks):
  FAM1 dyadic random | FAM2 hub (70% involve one of 2 hubs) | FAM3 chain (70%: actor = previous
  target) | FAM4 bursty (bursts of 3-6 events on one actor/target pair). Train FAM1+FAM2, test
  held-out FAM3+FAM4. Identity pools: first ID letter A-M (train) vs N-Z (test); second letter A-Z.
Usage: python doe_n1_generator.py OUT_DIR
"""
from __future__ import annotations

import hashlib
import itertools
import json
import random
import sys
from pathlib import Path

N_LINES, LW, QLEN = 240, 6, 3
TOTAL = N_LINES * LW + QLEN  # 1443
LAST = TOTAL - 1
NEAR_ZONE = [i for i in range(N_LINES) if LAST - LW * i <= 60]
FAR_ZONE = [i for i in range(N_LINES) if LAST - LW * i >= 1000]
PAD = "-----;"
ELIG = {0: 40, 1: 240}  # Factor A: eligible event lines (2 relevant each)
VERBS = "sckrpnw"
FACTORS = "ABCDEFG"
POOLS = {"train": "ABCDEFGHIJKLM", "test": "NOPQRSTUVWXYZ"}
FAMILIES = {"train": ("FAM1", "FAM2"), "test": ("FAM3", "FAM4")}
N_TRAIN, N_TEST_PER_CELL = 8192, 240  # Amendment 2 (owner 2026-10-12): train 2048 -> 8192; test unchanged
LABEL_DECISION = {"YES": "ACCEPT", "NO": "CORRECT", "INSUFFICIENT_EVIDENCE": "OPEN"}


# ---------------------------------------------------------------- design (frozen)
def design_matrix():
    """2^(7-3) Resolution IV: base A,B,C,F; D = ABC, E = -ABF, G = ACF. Plus 4 anchors."""
    rows = []
    for a, b, c, f in itertools.product((-1, 1), repeat=4):
        d, e, g = a * b * c, -a * b * f, a * c * f
        rows.append(dict(zip(FACTORS, (a, b, c, d, e, f, g))))
    cells = [{"cell": f"N1-{i + 1:02d}", "kind": "fraction", **{k: int(v > 0) for k, v in r.items()}}
             for i, r in enumerate(rows)]
    base = dict.fromkeys(FACTORS, 0)
    for name, hi in (("ANC-EASY", None), ("ANC-FAR", "B"), ("ANC-DISTRACT", "D"), ("ANC-CONTRA", "C")):
        cells.append({"cell": name, "kind": "anchor", **base, **({hi: 1} if hi else {})})
    return cells


def design_properties(cells):
    frac = [c for c in cells if c["kind"] == "fraction"]
    col = {f: tuple(2 * c[f] - 1 for c in frac) for f in FACTORS}

    def word(fs):
        out = [1] * len(frac)
        for f in fs:
            out = [x * y for x, y in zip(out, col[f])]
        return tuple(out)

    def norm(t):
        return t if t[0] == 1 else tuple(-x for x in t)
    mains = {f: norm(word(f)) for f in FACTORS}
    two = {a + b: norm(word(a + b)) for a, b in itertools.combinations(FACTORS, 2)}
    chains = {}
    for k, v in two.items():
        chains.setdefault(v, []).append(k)
    priority = ["AB", "AC", "BE", "CF", "EG"]
    pred = [c["cell"] for c in frac if all(c[f] for f in "ABCDE")]
    return {
        "orthogonal_mains": all(sum(x * y for x, y in zip(col[f], col[g])) == 0 for f, g in itertools.combinations(FACTORS, 2)),
        "balanced": all(sum(col[f]) == 0 for f in FACTORS),
        "resolution_iv": len(set(mains.values())) == 7 and not (set(mains.values()) & set(two.values())),
        "two_factor_alias_chains": sorted(sorted(v) for v in chains.values()),
        "priority_interactions_distinct_chains": len({two[p] for p in priority}) == len(priority),
        "predicted_regime_cell": pred,
        "predicted_regime_cell_complete_evidence": bool(pred) and all(c["F"] == 0 for c in frac if c["cell"] in pred),
    }


# ---------------------------------------------------------------- oracle (deterministic)
def parse(text):
    lines = [text[i * LW:(i + 1) * LW] for i in range(N_LINES)]
    return lines, text[N_LINES * LW + 1:N_LINES * LW + 3]


def oracle(text):
    lines, x = parse(text)
    subj = [(ln[0:2], ln[2]) for ln in lines if ln != PAD and ln[3:5] == x]
    choices = []
    for actor, verb in subj:
        acts = [actor] if actor != "??" else ["??ANY"]
        verbs = [verb] if verb != "?" else list(VERBS)
        choices.append([(a, v) for a in acts for v in verbs])
    setters = {a for a, v in itertools.chain.from_iterable(choices) if a != "??ANY"}
    outcomes = set()
    for combo in itertools.product(*choices):
        q, setter, amb = None, None, False
        for actor, verb in combo:
            if verb == "s":
                q, setter = 1, actor
            elif verb == "c":
                q, setter = 0, None
            elif verb == "r" and q == 1:
                if actor == "??ANY" or setter == "??ANY":
                    amb = True  # an unknown actor may or may not equal the setter
                elif actor == setter:
                    q = 0
        if amb:
            outcomes.update({0, 1})
        else:
            outcomes.add(q)
    del setters
    if outcomes == {1}:
        return "YES"
    if outcomes == {0}:
        return "NO"
    return "INSUFFICIENT_EVIDENCE"


# ---------------------------------------------------------------- generation
def ids_of(pool):
    """First letter from the split's pool (identity split, as ARH); second letter from A-Z so that
    every letter's embedding is trained."""
    return [a + b for a in pool for b in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if a != b]


def scenario(rng, lv, fam, split, label_target, sid):
    pool = POOLS[split]
    all_ids = ids_of(pool)
    x = rng.choice(all_ids)
    others = [i for i in all_ids if i != x]
    a1 = rng.choice(others)
    E, G = lv["E"], lv["G"]
    if E == 0 and G == 0:
        v = "s" if label_target == "YES" else "c"
        rel = [[a1, v], [rng.choice(others), v]]
    elif E == 0 and G == 1:
        rel = [[a1, "s"], [rng.choice(others), "s" if label_target == "YES" else "c"]]
    elif E == 1 and G == 0:
        rel = [[a1, "s" if label_target == "YES" else "c"], [rng.choice(others), "k"]]
    else:
        a2 = a1 if label_target == "NO" else rng.choice([o for o in others if o != a1])
        rel = [[a1, "s"], [a2, "r"]]
    if lv["F"] == 1:
        if E == 0:
            rel[1][1] = "?"
        elif G == 0:
            rel[0][1] = "?"
        else:
            rel[0][0] = "??"
    elif E == 0 and rng.random() < 0.5:
        rel[0][1] = "?"
    # positions
    zone = FAR_ZONE if lv["B"] else NEAR_ZONE
    p1, p2 = sorted(rng.sample(zone, 2))
    n_elig = ELIG[lv["A"]]
    rest = [i for i in range(N_LINES) if i not in (p1, p2)]
    elig = sorted(rng.sample(rest, n_elig - 2))
    lines = [PAD] * N_LINES
    lines[p1] = f"{rel[0][0]}{rel[0][1]}{x};"
    lines[p2] = f"{rel[1][0]}{rel[1][1]}{x};"
    # reports (contradiction)
    n_rep = 4 if lv["C"] else 0
    rep_pos = rng.sample(elig, n_rep)
    if n_rep:
        n_pos = rng.choice((4, 0, 3, 1))
        verbs = ["p"] * n_pos + ["n"] * (4 - n_pos)
        rng.shuffle(verbs)
        for p, v in zip(rep_pos, verbs):
            lines[p] = f"{rng.choice(others)}{v}{x};"
    # distractors
    dpos = [p for p in elig if p not in rep_pos]
    if lv["D"]:
        near = [i for i in others if (i[0] == x[0]) != (i[1] == x[1]) or i == x[::-1]]
        cand = others
    else:
        cand = [i for i in others if not (set(i) & set(x))]
    hubs = rng.sample(cand, 2)
    prev_t, burst = None, []
    for p in dpos:
        if fam == "FAM2" and rng.random() < 0.7:
            h = rng.choice(hubs)
            act, tgt = (h, rng.choice([c for c in cand if c != h])) if rng.random() < 0.5 else (rng.choice([c for c in cand if c != h]), h)
        elif fam == "FAM3" and prev_t is not None and rng.random() < 0.7:
            act, tgt = prev_t, rng.choice([c for c in cand if c != prev_t])
        elif fam == "FAM4":
            if not burst:
                pair = rng.sample(cand, 2)
                burst = [pair] * rng.randint(3, 6)
            act, tgt = burst.pop()
        else:
            act, tgt = rng.sample(cand, 2)
        prev_t = tgt
        if lv["D"]:
            u = rng.random()
            if u < 0.5:
                tgt = rng.choice(near)
            elif u < 0.75:
                act = x
            verb = rng.choice("sckrpn")
        else:
            verb = "w"
        if tgt == x:  # never a subject-targeting distractor
            tgt = rng.choice([c for c in cand if c != x and c != act])
        lines[p] = f"{act}{verb}{tgt};"
    for p in rng.sample(dpos, 2):  # 2 redacted distractor verbs in every scenario
        lines[p] = lines[p][:2] + "?" + lines[p][3:]
    text = "".join(lines) + "?" + x
    assert len(text) == TOTAL
    lab = oracle(text)
    expect = "INSUFFICIENT_EVIDENCE" if lv["F"] else label_target
    if lab != expect:
        raise AssertionError(f"oracle {lab} != intended {expect} for {sid}")
    return {
        "scenario_id": sid, "split": split, "family": fam, "subject": x, "factors": {k: lv[k] for k in FACTORS},
        "label": lab, "underlying": label_target, "decision": LABEL_DECISION[lab], "rendered_input": text,
        "relevant_lines": [p1, p2], "evidence_distance": [LAST - LW * p1, LAST - LW * p2],
        "event_count_total": n_elig, "event_count_relevant": 2, "model_position_count": TOTAL,
        "character_count": TOTAL, "realized_event_density": 2 / n_elig, "realized_character_density": 12 / TOTAL,
        "rel": rel,
    }


def twin(ex, rng):
    """Counterfactual twin for E-ON complete scenarios: identical text except the history (R1),
    changed so that the oracle label flips; the current observation (R2 line) is byte-identical."""
    t, (p1, _) = ex["rendered_input"], ex["relevant_lines"]
    line = t[LW * p1:LW * (p1 + 1)]
    if ex["factors"]["G"] == 0:
        new = line[:2] + ("c" if line[2] == "s" else "s") + line[3:]
    else:
        r2 = t[LW * ex["relevant_lines"][1]:LW * ex["relevant_lines"][1] + 2]
        pool = ids_of(POOLS[ex["split"]])
        if ex["label"] == "NO":  # matched actors -> pick a different setter
            act = rng.choice([i for i in pool if i not in (r2, ex["subject"])])
        else:
            act = r2
        new = act + line[2:]
    tt = t[:LW * p1] + new + t[LW * (p1 + 1):]
    lab = oracle(tt)
    assert lab != ex["label"] and lab != "INSUFFICIENT_EVIDENCE"
    out = dict(ex, rendered_input=tt, label=lab, decision=LABEL_DECISION[lab], twin_of=ex["scenario_id"])
    out["scenario_id"] = ex["scenario_id"] + "-CF"
    return out


def build(out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    cells = design_matrix()
    props = design_properties(cells)
    # train: full 2^7 factorial, balanced, FAM1/FAM2, N_TRAIN / 128 scenarios per factor combination
    rng = random.Random("DOE-N1-train")
    train = []
    combos = list(itertools.product((0, 1), repeat=7))
    k = 0
    for combo in combos:
        lv = dict(zip(FACTORS, combo))
        for j in range(N_TRAIN // len(combos)):
            fam = FAMILIES["train"][j % 2]
            train.append(scenario(rng, lv, fam, "train", "YES" if (j // 2) % 2 == 0 else "NO", f"N1-train-S{k:05d}"))
            k += 1
    random.Random("DOE-N1-train-order").shuffle(train)
    # test: every frozen cell, 240 scenarios (120 FAM3 + 120 FAM4), labels balanced per family
    rng = random.Random("DOE-N1-test")
    test, twins = [], []
    trng = random.Random("DOE-N1-test-twins")
    for c in cells:
        lv = {f: c[f] for f in FACTORS}
        for j in range(N_TEST_PER_CELL):
            fam = FAMILIES["test"][j % 2]
            ex = scenario(rng, lv, fam, "test", "YES" if (j // 2) % 2 == 0 else "NO", f"{c['cell']}-S{j:03d}")
            ex["cell"] = c["cell"]
            test.append(ex)
            if lv["E"] == 1 and lv["F"] == 0:
                twins.append(twin(ex, trng))
    for name, rows in (("train", train), ("test", test), ("test_twins", twins)):
        with open(out_dir / f"N1_{name}.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    with open(out_dir.parent / "DESIGN_MATRIX.csv", "w", encoding="utf-8", newline="\n") as f:
        f.write("cell,kind," + ",".join(FACTORS) + "\n")
        for c in cells:
            f.write(f"{c['cell']},{c['kind']}," + ",".join(str(c[k]) for k in FACTORS) + "\n")
    sha = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out_dir.glob("*.jsonl"))}
    cfg = {"artifact": "DOE_N1_GENERATOR_CONFIG", "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "n_lines": N_LINES, "line_width": LW, "input_length": TOTAL, "near_zone_lines": [min(NEAR_ZONE), max(NEAR_ZONE)],
           "far_zone_lines": [min(FAR_ZONE), max(FAR_ZONE)], "factor_A_levels": {"0": "2/40 = 5% event density",
           "1": "2/240 = 0.833% event density (1 per 120)"}, "n_train": len(train), "n_test": len(test),
           "n_test_twins": len(twins), "test_per_cell": N_TEST_PER_CELL, "families": FAMILIES, "pools": POOLS,
           "seeds": ["DOE-N1-train", "DOE-N1-train-order", "DOE-N1-test", "DOE-N1-test-twins"],
           "design_properties": props, "data_sha256": sha}
    (out_dir.parent / "GENERATOR_CONFIG.json").write_text(json.dumps(cfg, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: cfg[k] for k in ("n_train", "n_test", "n_test_twins", "design_properties")}, indent=1))


if __name__ == "__main__":
    build(Path(sys.argv[1]))
