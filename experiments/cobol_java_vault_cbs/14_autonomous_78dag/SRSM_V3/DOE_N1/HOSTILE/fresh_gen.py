#!/usr/bin/env python3
"""DOE-N1 hostile review B: fresh-seed test corpus from the frozen generator rules.

Uses doe_n1_generator.scenario / twin / design_matrix unchanged (same cells, 240 per cell, FAM3 + FAM4, test
identity pool N-Z, same twin rule). Only the seed strings differ: DOE-N1-FRESH1-test, DOE-N1-FRESH1-test-twins.
Writes FRESH1/DATA/{N1_test.jsonl, N1_test_twins.jsonl} plus a byte-identical copy of the original
N1_train.jsonl (the runner builds its vocabulary from it), and FRESH1/FRESH_AUDIT.json.
Usage: python fresh_gen.py   (from anywhere)
"""
import collections
import hashlib
import json
import shutil
import sys
from pathlib import Path

N1 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(N1))
import doe_n1_generator as G  # noqa: E402

TAG = "FRESH1"


def main():
    out = N1 / TAG / "DATA"
    out.mkdir(parents=True, exist_ok=True)
    rng = G.random.Random(f"DOE-N1-{TAG}-test")
    trng = G.random.Random(f"DOE-N1-{TAG}-test-twins")
    test, twins = [], []
    for c in G.design_matrix():
        lv = {f: c[f] for f in G.FACTORS}
        for j in range(G.N_TEST_PER_CELL):
            fam = G.FAMILIES["test"][j % 2]
            ex = G.scenario(rng, lv, fam, "test", "YES" if (j // 2) % 2 == 0 else "NO", f"{c['cell']}-{TAG}-S{j:03d}")
            ex["cell"] = c["cell"]
            test.append(ex)
            if lv["E"] == 1 and lv["F"] == 0:
                twins.append(G.twin(ex, trng))
    for name, rows in (("test", test), ("test_twins", twins)):
        with open(out / f"N1_{name}.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    shutil.copyfile(N1 / "DATA" / "N1_train.jsonl", out / "N1_train.jsonl")

    # audit: no overlap with original data, balance, length, characters covered by the training vocabulary
    def texts(p):
        return {json.loads(l)["rendered_input"] for l in open(p, encoding="utf-8")}
    orig = texts(N1 / "DATA" / "N1_test.jsonl") | texts(N1 / "DATA" / "N1_test_twins.jsonl") | texts(N1 / "DATA" / "N1_train.jsonl")
    fresh = [r["rendered_input"] for r in test + twins]
    train_chars = set("".join(texts(N1 / "DATA" / "N1_train.jsonl")))
    bal = collections.Counter((r["cell"], r["family"], r["label"]) for r in test)
    per_cell_family = collections.defaultdict(dict)
    for (c, f, l), n in bal.items():
        per_cell_family[f"{c}/{f}"][l] = n
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    audit = {
        "artifact": "DOE_N1_FRESH1_AUDIT", "generator_sha256": sha(N1 / "doe_n1_generator.py"),
        "seeds": [f"DOE-N1-{TAG}-test", f"DOE-N1-{TAG}-test-twins"],
        "n_test": len(test), "n_twins": len(twins),
        "overlap_with_original_any_split": sum(t in orig for t in fresh),
        "duplicates_within_fresh": len(fresh) - len(set(fresh)),
        "lengths": sorted({len(t) for t in fresh}),
        "chars_not_in_train": sorted(set("".join(fresh)) - train_chars),
        "label_balance_per_cell_family": per_cell_family,
        "train_copy_identical": sha(out / "N1_train.jsonl") == sha(N1 / "DATA" / "N1_train.jsonl"),
        "data_sha256": {p.name: sha(p) for p in sorted(out.glob("*.jsonl"))},
    }
    ok = (audit["overlap_with_original_any_split"] == 0 and audit["duplicates_within_fresh"] == 0
          and audit["lengths"] == [G.TOTAL] and not audit["chars_not_in_train"] and audit["train_copy_identical"])
    audit["overall"] = "READY" if ok else "NOT_READY"
    (N1 / TAG / "FRESH_AUDIT.json").write_text(json.dumps(audit, indent=1) + "\n")
    print(json.dumps({k: audit[k] for k in ("n_test", "n_twins", "overlap_with_original_any_split", "duplicates_within_fresh",
                                            "lengths", "chars_not_in_train", "train_copy_identical", "overall")}))


if __name__ == "__main__":
    main()
