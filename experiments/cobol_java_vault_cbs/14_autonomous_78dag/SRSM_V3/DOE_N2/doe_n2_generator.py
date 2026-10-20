#!/usr/bin/env python3
"""DOE-N2 corrected generator: DOE-N1 rules (doe_n1_generator.py, imported unchanged: oracle, parse, ids_of,
line format, zones, pools) with changes G1-G6 (GENERATOR_AUDIT_PLAN.md).

G1  evidence-present / evidence-missing COUNTERFACTUAL TWINS from one latent scenario (test corpora).
G2  H = far-only hard distractors (FFD block): all distractor lines in the far zone; similar-ID (D-type)
    distractors only there; lines elsewhere padding (A=0) or dissimilar-ID events (A=1).
G3  fresh seeds DOE-N2-*.
G4  training: full factorial over A,B,C,D,E,F,G,H (H no-op unless B=D=1) x 32 = 8192, independent latents.
G5  identical redaction marks in every item: 4 verb marks ('?') + 1 actor mark ('??') = 6 '?' characters.
    Twins differ ONLY by a swap: present twin = decisive element shown, matched line M redacted; missing twin =
    decisive element redacted, M shown. M is the distractor line nearest to the decisive line and carries the
    decisive element's value (same verb letter, or same actor ID), so both twins have identical character
    multisets, line counts, mark counts, lengths and positions of every other line.
G6  distractor verbs uniform over 'sckrpnw' at both D levels (D manipulates ID similarity only), so that M can
    carry any decisive verb without being anomalous; in E1G1 the setter a1 shares no letter with the subject
    (so M can carry a1 inside dissimilar-ID context).
Families: train FAM1/FAM2; TEST FAM3/FAM4; sealed external holdout FAM5 (ring topology).
Usage: python doe_n2_generator.py OUT_DIR
"""
from __future__ import annotations

import hashlib
import itertools
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "DOE_N1"))
import doe_n1_generator as G1  # noqa: E402  (frozen N1 generator; only helpers and constants are used)

N_LINES, LW, TOTAL, LAST, PAD = G1.N_LINES, G1.LW, G1.TOTAL, G1.LAST, G1.PAD
NEAR_ZONE, FAR_ZONE = G1.NEAR_ZONE, G1.FAR_ZONE
FAR_SET = set(FAR_ZONE)
ELIG, POOLS, LABEL_DECISION = G1.ELIG, G1.POOLS, G1.LABEL_DECISION
DVERBS = "sckrpnw"
N_VERB_MARKS, N_ACTOR_MARKS = 4, 1
N_TRAIN, N_TEST_LATENT, N_FAM5_LATENT = 8192, 240, 120
SEEDS = {"train": "DOE-N2-train", "train_order": "DOE-N2-train-order", "test": "DOE-N2-test", "fam5": "DOE-N2-fam5-sealed"}


def design_cells():
    cells = []
    for i, (a, b, c, d, e, g) in enumerate(itertools.product((0, 1), repeat=6)):
        cells.append({"cell": f"MF-{i:02d}", "block": "MAIN_FACTORIAL", "A": a, "B": b, "C": c, "D": d, "E": e, "G": g, "H": 0})
    for j, (a, c, e, g) in enumerate(itertools.product((0, 1), repeat=4)):
        cells.append({"cell": f"FFD-{j:02d}", "block": "FAR_FAR_DISTRACTOR", "A": a, "B": 1, "C": c, "D": 1, "E": e, "G": g, "H": 1})
    return cells


def dissimilar(ids, x):
    return [i for i in ids if not (set(i) & set(x))]


def latent(rng, lv, fam, split, underlying):
    """One latent scenario: the shared skeleton of both twins (everything except where the moved mark sits)."""
    all_ids = G1.ids_of(POOLS[split])
    x = rng.choice(all_ids)
    others = [i for i in all_ids if i != x]
    dis = dissimilar(others, x)
    E, G = lv["E"], lv["G"]
    a1 = rng.choice(dis if (E == 1 and G == 1) else others)
    if E == 0 and G == 0:
        v = "s" if underlying == "YES" else "c"
        rel = [[a1, v], [rng.choice(others), v]]
    elif E == 0 and G == 1:
        rel = [[a1, "s"], [rng.choice(others), "s" if underlying == "YES" else "c"]]
    elif E == 1 and G == 0:
        rel = [[a1, "s" if underlying == "YES" else "c"], [rng.choice(others), "k"]]
    else:
        a2 = a1 if underlying == "NO" else rng.choice([o for o in others if o != a1])
        rel = [[a1, "s"], [a2, "r"]]
    dec_idx, dec_kind = (1, "verb") if E == 0 else ((0, "verb") if G == 0 else (0, "actor"))
    nondec_r1 = (E == 0 and rng.random() < 0.5)  # N1 rule: non-decisive R1 verb redacted in half of E0 (both twins)
    h = int(lv["H"] and lv["B"] and lv["D"])
    zone = FAR_ZONE if lv["B"] else NEAR_ZONE
    p1, p2 = sorted(rng.sample(zone, 2))
    n_elig = ELIG[lv["A"]]
    rest = [i for i in range(N_LINES) if i not in (p1, p2)]
    if h and lv["A"] == 0:   # G2: all events in the far zone, near / middle zones padding only
        rest = [i for i in rest if i in FAR_SET]
    elig = sorted(rng.sample(rest, n_elig - 2))
    lines = [PAD] * N_LINES
    rep_pos = rng.sample(elig, 4) if lv["C"] else []
    if rep_pos:
        n_pos = rng.choice((4, 0, 3, 1))
        verbs = ["p"] * n_pos + ["n"] * (4 - n_pos)
        rng.shuffle(verbs)
        for p, vv in zip(rep_pos, verbs):
            lines[p] = f"{rng.choice(others)}{vv}{x};"
    dpos = [p for p in elig if p not in rep_pos]
    near_miss = [i for i in others if (i[0] == x[0]) != (i[1] == x[1]) or i == x[::-1]]
    hubs = {k: rng.sample(c, 2) for k, c in (("hard", others), ("dis", dis))}
    rings = {k: rng.sample(c, 8) for k, c in (("hard", others), ("dis", dis))}
    prev_t, burst, ring_i = None, [], 0
    for p in dpos:
        hard = bool(lv["D"]) and (not h or p in FAR_SET)
        kind = "hard" if hard else "dis"
        cand = others if hard else dis
        if fam == "FAM2" and rng.random() < 0.7:
            hb = rng.choice(hubs[kind])
            act, tgt = (hb, rng.choice([c for c in cand if c != hb])) if rng.random() < 0.5 else (rng.choice([c for c in cand if c != hb]), hb)
        elif fam == "FAM3" and prev_t in cand and rng.random() < 0.7:
            act, tgt = prev_t, rng.choice([c for c in cand if c != prev_t])
        elif fam == "FAM4":
            if not burst or not set(burst[0]) <= set(cand):
                pair = rng.sample(cand, 2)
                burst = [pair] * rng.randint(3, 6)
            act, tgt = burst.pop()
        elif fam == "FAM5" and rng.random() < 0.7:
            r = rings[kind]
            act, tgt = r[ring_i % 8], r[(ring_i + 1) % 8]
            ring_i += 1
        else:
            act, tgt = rng.sample(cand, 2)
        prev_t = tgt
        if hard:
            u = rng.random()
            if u < 0.5:
                tgt = rng.choice(near_miss)
            elif u < 0.75:
                act = x
        if tgt == x:
            tgt = rng.choice([c for c in cand if c != x and c != act])
        if act == tgt:
            act = rng.choice([c for c in cand if c not in (x, tgt)])
        lines[p] = f"{act}{rng.choice(DVERBS)}{tgt};"
    lines[p1] = f"{rel[0][0]}{rel[0][1]}{x};"
    lines[p2] = f"{rel[1][0]}{rel[1][1]}{x};"
    dec_line = (p1, p2)[dec_idx]
    # matched line M: nearest distractor to the decisive line, carrying the decisive element's value (G5)
    dist = sorted(dpos, key=lambda p: (abs(p - dec_line), rng.random()))
    m = dist[0]
    ml = lines[m]
    lines[m] = (ml[:2] + rel[dec_idx][1] + ml[3:]) if dec_kind == "verb" else (rel[0][0] + ml[2:])
    if lines[m][:2] == lines[m][3:5]:
        raise RuntimeError("degenerate M line")
    # shared marks (both twins)
    marks = []  # (line, kind)
    if nondec_r1:
        marks.append((p1, "verb"))
    pool = [p for p in dpos if p != m]
    need_v = N_VERB_MARKS - (dec_kind == "verb") - int(nondec_r1)
    need_a = N_ACTOR_MARKS - (dec_kind == "actor")
    chosen = rng.sample(pool, need_v + need_a)
    marks += [(p, "verb") for p in chosen[:need_v]] + [(p, "actor") for p in chosen[need_v:]]
    return {"x": x, "lv": dict(lv), "h_eff": h, "fam": fam, "split": split, "underlying": underlying, "lines": lines,
            "p1": p1, "p2": p2, "dec_line": dec_line, "dec_kind": dec_kind, "m": m, "marks": marks, "rel": rel,
            "n_elig": n_elig}


def mark(line, kind):
    return (line[:2] + "?" + line[3:]) if kind == "verb" else ("??" + line[2:])


def render(L, missing):
    lines = list(L["lines"])
    for p, k in L["marks"]:
        lines[p] = mark(lines[p], k)
    tgt = L["dec_line"] if missing else L["m"]
    lines[tgt] = mark(lines[tgt], L["dec_kind"])
    text = "".join(lines) + "?" + L["x"]
    assert len(text) == TOTAL
    lab = G1.oracle(text)
    want = "INSUFFICIENT_EVIDENCE" if missing else L["underlying"]
    if lab != want:
        raise AssertionError(f"oracle {lab} != {want}")
    return text, lab


def item(L, missing, sid, cell=None, latent_id=None):
    text, lab = render(L, missing)
    lv = L["lv"]
    return {"scenario_id": sid, "split": L["split"], "family": L["fam"], "subject": L["x"],
            "factors": {**{k: lv[k] for k in "ABCDEG"}, "F": int(missing), "H": L["h_eff"]},
            "label": lab, "underlying": L["underlying"], "decision": LABEL_DECISION[lab], "rendered_input": text,
            "relevant_lines": [L["p1"], L["p2"]], "evidence_distance": [LAST - LW * L["p1"], LAST - LW * L["p2"]],
            "decisive_line": L["dec_line"], "decisive_kind": L["dec_kind"], "matched_line": L["m"],
            "mark_lines": sorted(p for p, _ in L["marks"]), "event_count_total": L["n_elig"],
            "cell": cell, "latent_id": latent_id, "twin_role": "missing" if missing else "present",
            "twin_of": None if not missing else sid[:-2] + "-P"}


def safe_latent(rng, *a):
    for _ in range(50):
        try:
            return latent(rng, *a)
        except RuntimeError:
            continue
    raise RuntimeError("latent generation failed 50 times")


def build(out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEEDS["train"])
    train, k = [], 0
    for combo in itertools.product((0, 1), repeat=8):
        lv = dict(zip("ABCDEFGH", combo))
        for j in range(N_TRAIN // 256):
            L = safe_latent(rng, lv, ("FAM1", "FAM2")[j % 2], "train", "YES" if (j // 2) % 2 == 0 else "NO")
            train.append(item(L, bool(lv["F"]), f"N2-train-S{k:05d}"))
            k += 1
    random.Random(SEEDS["train_order"]).shuffle(train)
    corpora = {"train": train}
    for name, seed, fams, n_lat in (("test", SEEDS["test"], ("FAM3", "FAM4"), N_TEST_LATENT),
                                    ("fam5_sealed", SEEDS["fam5"], ("FAM5",), N_FAM5_LATENT)):
        rng = random.Random(seed)
        rows = []
        for c in design_cells():
            lv = {f: c[f] for f in "ABCDEGH"}
            for j in range(n_lat):
                L = safe_latent(rng, lv, fams[j % len(fams)], "test", "YES" if (j // len(fams)) % 2 == 0 else "NO")
                lid = f"{c['cell']}-{name.upper()[:4]}-L{j:03d}"
                rows += [item(L, False, lid + "-P", c["cell"], lid), item(L, True, lid + "-M", c["cell"], lid)]
        corpora[name] = rows
    sha = {}
    for name, rows in corpora.items():
        p = out_dir / f"N2_{name}.jsonl"
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        sha[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    cfg = {"artifact": "DOE_N2_GENERATOR_CONFIG", "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "n1_generator_sha256": hashlib.sha256(Path(G1.__file__).read_bytes()).hexdigest(), "seeds": SEEDS,
           "n_train": len(train), "n_test": len(corpora["test"]), "n_fam5_sealed": len(corpora["fam5_sealed"]),
           "marks_per_item": {"verb": N_VERB_MARKS, "actor": N_ACTOR_MARKS}, "data_sha256": sha}
    (out_dir.parent / "GENERATOR_CONFIG.json").write_text(json.dumps(cfg, indent=1) + "\n")
    print(json.dumps({k: cfg[k] for k in ("n_train", "n_test", "n_fam5_sealed")}))


if __name__ == "__main__":
    build(Path(sys.argv[1]))
