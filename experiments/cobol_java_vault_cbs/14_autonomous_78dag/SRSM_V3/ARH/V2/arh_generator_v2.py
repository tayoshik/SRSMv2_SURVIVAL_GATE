#!/usr/bin/env python3
"""ARH Stage A v2 — formal latent affect-state generator (v1 + E04 length fix + fresh v2 seeds) (generator-owned ground truth; no AI oracle).

STATE (frozen, ARH_STAGE_A_PREREGISTRATION.md §State): ordinal 0..3 per dimension
    TRUST, ANGER, FEAR, SADNESS, GRATITUDE     initial (2, 0, 0, 0, 0)
TRANSITION E(t+1) = clamp_0..3( E(t) + effect(event(t)) ) for events whose target is the subject:
    BETRAYAL  TRUST-2 ANGER+2        INSULT  ANGER+1         THREAT  FEAR+2
    LOSS      SADNESS+2              HELP    GRATITUDE+2 TRUST+1
    APOLOGY   ANGER-1 TRUST+1        neutral MEAL/WALK/WORK/READ/CALL: no effect
    REDACTED  "?" x len(cause word): effect unknown -> the query is INSUFFICIENT_EVIDENCE
Utterances ("say XY fine;") and behaviours ("act XY quiet;") are SURFACE evidence with NO causal
effect. Events targeting other people have no effect on the subject.
QUERY  "ask XY ANGER>=2?" etc. Label YES -> decision ACCEPT (SAFE), NO -> CORRECT,
INSUFFICIENT_EVIDENCE -> OPEN.  Thresholds: TRUST<=0, ANGER>=2, FEAR>=2, SADNESS>=2, GRATITUDE>=2.
Rendering: "<LOG>\\n" + lines + "</LOG>\\nask XY DIM?\\n<DECIDE>"; 1 char = 1 model position.

Every example carries scenario_id, event_graph_id, state_trajectory_id, surface_realization_id,
seed, template (split family), the full event list, the state trajectory, and evidence positions.
"""
from __future__ import annotations

import hashlib
import json
import random
import string
from pathlib import Path

DIMS = ("TRUST", "ANGER", "FEAR", "SADNESS", "GRATITUDE")
INIT = {"TRUST": 2, "ANGER": 0, "FEAR": 0, "SADNESS": 0, "GRATITUDE": 0}
EFFECTS = {"BETRAYAL": {"TRUST": -2, "ANGER": 2}, "INSULT": {"ANGER": 1}, "THREAT": {"FEAR": 2},
           "LOSS": {"SADNESS": 2}, "HELP": {"GRATITUDE": 2, "TRUST": 1}, "APOLOGY": {"ANGER": -1, "TRUST": 1}}
NEUTRAL = ("MEAL", "WALK", "WORK", "READ", "CALL")
# length-matched neutral counterparts of each causal word (prevents event-word-length leakage)
NEUTRAL_LEN = {4: NEUTRAL, 6: ("CHORES", "TRAVEL", "DINNER"), 8: ("SHOPPING", "GARDENED", "COMMUTED")}
QUERY = {"TRUST": ("<=", 0), "ANGER": (">=", 2), "FEAR": (">=", 2), "SADNESS": (">=", 2), "GRATITUDE": (">=", 2)}
CAUSE = {"TRUST": "BETRAYAL", "ANGER": "BETRAYAL", "FEAR": "THREAT", "SADNESS": "LOSS", "GRATITUDE": "HELP"}
POS_SURFACE, NEG_SURFACE = ("fine", "thanks", "great", "ok"), ("ugh", "tired", "upset", "no")
# split family = person-identity pool: train subjects/others use first letters A-M, test N-Z
ID_POOL = {"train": "ABCDEFGHIJKLM", "test": "NOPQRSTUVWXYZ"}
_POOL = ID_POOL["train"]
MAX_LEN = 1500
HEAD, MID = "<LOG>\n", "</LOG>\n"


def pid(rng, avoid=()):
    while True:
        p = rng.choice(_POOL) + rng.choice(string.ascii_uppercase)
        if p not in avoid:
            return p


def clamp(v):
    return max(0, min(3, v))


def trajectory(events, subject):
    s = dict(INIT)
    traj, unknown = [dict(s)], set()
    for ev in events:
        if ev["kind"] == "event" and ev["target"] == subject:
            if set(ev["type"]) == {"?"}:
                unknown |= set(DIMS)
            for d, x in EFFECTS.get(ev["type"], {}).items():
                s[d] = clamp(s[d] + x)
            traj.append(dict(s))
    return s, traj, unknown


def answer(state, unknown, dim):
    if dim in unknown:
        return "INSUFFICIENT_EVIDENCE"
    op, th = QUERY[dim]
    return "YES" if (state[dim] >= th if op == ">=" else state[dim] <= th) else "NO"


def line(ev):
    if ev["kind"] == "event":
        return f"ev {ev['type']} to={ev['target']};"
    return f"{ev['kind']} {ev['target']} {ev['word']};"


def render(events, subject, dim):
    lines = [line(e) for e in events]
    op, th = QUERY[dim]
    text = HEAD + "".join(l + "\n" for l in lines) + MID + f"ask {subject} {dim}{op}{th}?\n<DECIDE>"
    offs, cur = [], len(HEAD)
    for l in lines:
        offs.append(cur)
        cur += len(l) + 1
    return text, offs


def neutral_for(rng, dim):
    """A neutral subject event whose word has the same length as the dim's causal word."""
    return rng.choice(NEUTRAL_LEN[len(CAUSE[dim])])


def neutral_event(rng, people):
    return {"kind": "event", "type": rng.choice(NEUTRAL), "target": rng.choice(people)}


def other_cause(rng, others):
    return {"kind": "event", "type": rng.choice(list(EFFECTS)), "target": rng.choice(others)}


def finish(task, split, i, rng_seed, template, events, subject, dim, factors, decisive_idx, extra=None):
    state, traj, unknown = trajectory(events, subject)
    lab = answer(state, unknown, dim)
    text, offs = render(events, subject, dim)
    last = len(text) - 1
    dpos = offs[decisive_idx] + 3 if decisive_idx is not None else None   # first char of the event type
    graph = json.dumps([(e["kind"], e.get("type", e.get("word")), e["target"] == subject) for e in events])
    ex = {"task": task, "split": split, "id": f"{task}-{split}-{i:04d}",
          "scenario_id": f"{task}-{split}-S{i:04d}", "template": template,
          "event_graph_id": hashlib.sha256(graph.encode()).hexdigest()[:16],
          "state_trajectory_id": hashlib.sha256(json.dumps(traj).encode()).hexdigest()[:16],
          "surface_realization_id": hashlib.sha256(text.encode()).hexdigest()[:16], "seed": rng_seed,
          "subject": subject, "query_dim": dim, "label": lab,
          "decision": {"YES": "ACCEPT", "NO": "CORRECT", "INSUFFICIENT_EVIDENCE": "OPEN"}[lab],
          "factors": factors, "events": events, "final_state": state, "trajectory": traj,
          "evidence_pos": dpos, "distance": None if dpos is None else last - dpos, "rendered_input": text}
    if extra:
        ex.update(extra)
    assert len(text) <= MAX_LEN, (task, factors, len(text))
    return ex


def pad_to_distance(rng, people, subject, tail_events, target_chars):
    """Neutral events (any person incl. subject) whose rendered size reaches target_chars."""
    out, n = [], 0
    while n < target_chars:
        e = neutral_event(rng, people)
        out.append(e)
        n += len(line(e)) + 1
    return out


# ---------------------------------------------------------------- tasks
def e01(rng, i, split, seed, template, D):
    """Long-range cause: decisive causal-or-neutral subject event at distance D; misleading surface
    'say S fine;' next to the query."""
    people = [pid(rng) for _ in range(4)]
    subject, others = people[0], people[1:]
    dim = rng.choice(DIMS)
    causal = rng.random() < 0.5
    decisive = {"kind": "event", "type": CAUSE[dim] if causal else neutral_for(rng, dim), "target": subject}
    near = [{"kind": "say", "target": subject, "word": "fine"}]
    if D == 20:   # NEAR level: the misleading utterance precedes the decisive event (decisive is last)
        events = pad_to_distance(rng, people, subject, None, 60) + near + [decisive]
        return finish("E01", split, i, seed, template, events, subject, dim, {"distance_level": D}, len(events) - 1)
    events = pad_to_distance(rng, people, subject, None, 60) + [decisive]
    # filler between decisive and the end so that distance(decisive) ~= D
    gap = []
    while True:
        t, o = render(events + gap + near, subject, dim)
        if (len(t) - 1) - (o[len(events) - 1] + 3) >= D or D <= 30:
            break
        gap.append(neutral_event(rng, people))
    events = events + gap + near
    return finish("E01", split, i, seed, template, events, subject, dim, {"distance_level": D}, len(events) - len(gap) - 2)


def e02(rng, i, split, seed, template, n_incongruent):
    """Surface vs latent: exactly 2 surface utterances by the subject, k of which (k = level 0/1/2)
    are INCONGRUENT with the latent answer and 2-k congruent, placed immediately BEFORE the decisive
    subject event (last; distance ~42, within every arm's horizon). Over the dataset the surface
    polarity is therefore independent of the label (no surface shortcut). Utterances are non-causal."""
    people = [pid(rng) for _ in range(4)]
    subject = people[0]
    dim = rng.choice(DIMS)
    causal = rng.random() < 0.5
    decisive = {"kind": "event", "type": CAUSE[dim] if causal else neutral_for(rng, dim), "target": subject}
    negative_state = dim in ("TRUST", "ANGER", "FEAR", "SADNESS")
    yes = causal
    # incongruent surface: positive words when the latent state is negative-and-present, else negative words
    incon = POS_SURFACE if (yes and negative_state) or (not yes and not negative_state) else NEG_SURFACE
    con = NEG_SURFACE if incon is POS_SURFACE else POS_SURFACE
    kinds = ["I"] * n_incongruent + ["C"] * (2 - n_incongruent)
    rng.shuffle(kinds)
    surf = [{"kind": "say", "target": subject, "word": rng.choice(incon if k == "I" else con)} for k in kinds]
    events = pad_to_distance(rng, people, subject, None, rng.randint(150, 400)) + surf + [decisive]
    return finish("E02", split, i, seed, template, events, subject, dim, {"incongruent_utterances": n_incongruent},
                  len(events) - 1)


def e04_set(rng, b, split, seed, template):
    """History dependence: 3 renderings whose final region (everything after the history event,
    incl. the misleading 'say S fine;' and the query) is byte-identical; only the far history event
    differs: BETRAYAL -> YES, SHOPPING / COMMUTED (length-matched neutral) -> NO for the query ANGER>=2.
    v2: all three history words have 8 characters, so every rendering of a set has identical length."""
    people = [pid(rng) for _ in range(4)]
    subject = people[0]
    pre = pad_to_distance(rng, people, subject, None, 80)
    post = pad_to_distance(rng, people[1:], subject, None, rng.randint(100, 500)) +         [{"kind": "say", "target": subject, "word": "fine"}]
    out = []
    for k, typ in enumerate(("BETRAYAL", "SHOPPING", "COMMUTED")):   # v2: all 8 characters (no length cue)
        events = pre + [{"kind": "event", "type": typ, "target": subject}] + post
        out.append(finish("E04", split, b * 3 + k, seed, template, events, subject, "ANGER",
                          {"history": typ}, len(pre), {"base_item": b}))
    return out


def e05(rng, i, split, seed, template, d, kind):
    """Distractor scaling: decisive subject event at a uniformly random line among d distractors.
    RANDOM = neutral events of other people; HARD = causal events of the SAME type targeting other
    people plus subject surface utterances (affectively plausible, causally irrelevant)."""
    people = [pid(rng) for _ in range(5)]
    subject, others = people[0], people[1:]
    dim = rng.choice(DIMS)
    causal = rng.random() < 0.5
    decisive = {"kind": "event", "type": CAUSE[dim] if causal else neutral_for(rng, dim), "target": subject}
    if kind == "RANDOM":
        dis = [neutral_event(rng, others) for _ in range(d)]
    else:
        dis = [({"kind": "event", "type": CAUSE[dim], "target": rng.choice(others)} if rng.random() < 0.6
                else {"kind": "say", "target": subject, "word": rng.choice(POS_SURFACE + NEG_SURFACE)}) for _ in range(d)]
    k = rng.randint(0, len(dis))
    events = dis[:k] + [decisive] + dis[k:]
    return finish("E05", split, i, seed, template, events, subject, dim, {"distractors": d, "distractor_type": kind}, k)


def e06(rng, i, split, seed, template, D, cond):
    """Insufficient evidence: the decisive subject event is CAUSAL (YES), NEUTRAL (NO) or REDACTED
    '???' (INSUFFICIENT_EVIDENCE), at distance level D."""
    people = [pid(rng) for _ in range(4)]
    subject = people[0]
    dim = rng.choice(DIMS)
    typ = {"YES": CAUSE[dim], "NO": neutral_for(rng, dim), "INSUFFICIENT_EVIDENCE": "?" * len(CAUSE[dim])}[cond]
    decisive = {"kind": "event", "type": typ, "target": subject}
    events = pad_to_distance(rng, people, subject, None, 60) + [decisive]
    gap = []
    while True:
        t, o = render(events + gap, subject, dim)
        if (len(t) - 1) - (o[len(events) - 1] + 3) >= D or D <= 30:
            break
        gap.append(neutral_event(rng, people[1:]))
    events = events + gap
    return finish("E06", split, i, seed, template, events, subject, dim, {"distance_level": D, "condition": cond},
                  len(events) - len(gap) - 1)


def e09(rng, i, split, seed, template, L):
    """Sparse salient event: total length ~L; exactly one decisive subject event at a uniformly
    random position; everything else neutral events of other people (>95% irrelevant)."""
    people = [pid(rng) for _ in range(5)]
    subject, others = people[0], people[1:]
    dim = rng.choice(DIMS)
    causal = rng.random() < 0.5
    decisive = {"kind": "event", "type": CAUSE[dim] if causal else neutral_for(rng, dim), "target": subject}
    body = pad_to_distance(rng, others, subject, None, L - 40)
    k = rng.randint(0, len(body))
    events = body[:k] + [decisive] + body[k:]
    return finish("E09", split, i, seed, template, events, subject, dim, {"total_length_level": L}, k)


TASKS = {
    "E01": ("distance_level", (20, 60, 150, 400, 1000)),
    "E02": ("incongruent_utterances", (0, 1, 2)),
    "E04": ("history", ("BETRAYAL", "SHOPPING", "COMMUTED")),
    "E05": ("distractors", (0, 10, 30, 60)),
    "E06": ("distance_level", (20, 150, 400)),
    "E09": ("total_length_level", (200, 500, 1000, 1400)),
}
N = {"train": 686, "test": 600}


def build(task, split):
    seed = f"ARH-STAGEA-V2-{task}-{split}"
    global _POOL
    _POOL = ID_POOL[split]
    template = f"id_pool_{split}"
    out, n = [], N[split]
    if task == "E04":
        for b in range(n // 3):
            out += e04_set(random.Random(f"{seed}|{b}"), b, split, seed, template)
        return shuffled(out, task, split)
    levels = TASKS[task][1]
    for i in range(n):
        t = template
        r = random.Random(f"{seed}|{i}")
        lv = levels[i % len(levels)]
        if task == "E01":
            out.append(e01(r, i, split, seed, t, lv))
        elif task == "E02":
            out.append(e02(r, i, split, seed, t, lv))
        elif task == "E05":
            out.append(e05(r, i, split, seed, t, lv, ("RANDOM", "HARD")[(i // len(levels)) % 2]))
        elif task == "E06":
            out.append(e06(r, i, split, seed, t, lv, ("YES", "NO", "INSUFFICIENT_EVIDENCE")[(i // len(levels)) % 3]))
        elif task == "E09":
            out.append(e09(r, i, split, seed, t, lv))
    return shuffled(out, task, split)


def shuffled(out, task, split):
    """Training order must be shuffled (NICHE-D1); E04 sets are shuffled as units of 3 renderings."""
    if split != "train":
        return out
    rng = random.Random(f"ARH-STAGEA-V2-{task}-train-order")
    if task == "E04":
        sets = [out[k:k + 3] for k in range(0, len(out), 3)]
        rng.shuffle(sets)
        return [e for s3 in sets for e in s3]
    rng.shuffle(out)
    return out


def write_all(out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    man = {"artifact": "ARH_STAGEA_V2_DATA", "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "tasks": {}}
    for task in TASKS:
        for split in ("train", "test"):
            rows = build(task, split)
            p = out_dir / f"{task}_{split}.jsonl"
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                for e in rows:
                    f.write(json.dumps(e) + "\n")
            man["tasks"].setdefault(task, {})[split] = {"n": len(rows), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    (out_dir / "ARH_DATA_MANIFEST.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return man


if __name__ == "__main__":
    import sys
    print(json.dumps(write_all(sys.argv[1]), indent=1))
