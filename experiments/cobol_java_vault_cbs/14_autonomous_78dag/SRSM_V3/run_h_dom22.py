#!/usr/bin/env python3
"""H-DOM22 evaluation driver.

1. Runs the fail-closed readiness checker.
2. BLOCK_RUN  -> every one of the 22 axes is recorded BLOCKED with explicit
                 reasons (global blockers + axis gates); H-DOM22 = NOT_EVALUATED.
3. READY_TO_RUN -> loads S*/T* observation files (H_DOM22_OBSERVATION.schema.json),
                 verifies they describe identical units, computes all axes with
                 the single shared metric engine, applies Holm + margin + multi-seed
                 confirmation, and derives the H-DOM22 decision mechanically.
Outputs: H_DOM22_RESULTS.json/.csv and H_DOM22/Txx/{config,metrics,evidence}.json + run.log.
"""
from __future__ import annotations

import contextlib
import csv
import io
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone

import numpy as np

import h_dom22_common as c
import h_dom22_metrics as m

PRIMARY_SEED = 20260927
GROUP_OF = {t["id"]: t for t in c.load_json(c.PREREG_PATH)["tests"]}


def axis_dataset_hash(test_id, audit):
    ins = audit.get("inputs", {}) if audit else {}
    n28 = audit["frozen_dataset"]["n28_sha256"] if audit else None
    if test_id in ("T05", "T06", "T07", "T08", "T13", "T14", "T15"):
        return {"doe4f_pairs_sha256": ins.get("doe4f_pairs_sha256")}
    if test_id in ("T17", "T19"):
        return {"doe5g_dataset_sha256": ins.get("doe5g_dataset_sha256")}
    if test_id in ("T18", "T20"):
        return {"oracle": "NONE (no verified ground truth exists)"}
    return {"n28_frozen_sha256": n28}


def axis_units(test_id, audit):
    if not audit:
        return None
    ca, pa, ga = audit["classification_availability"], audit["pairs"], audit["graph"]
    fam = pa["usable_by_family"]
    return {
        "T01": ca["test"]["within_max_len"], "T02": ca["test"]["within_max_len"],
        "T03": ca["test"]["critical_within_max_len"], "T04": ca["test"]["within_max_len"],
        "T05": fam.get("WRONG_CONDITION", 0), "T06": fam.get("SAME_PARENT_WRONG_TARGET", 0),
        "T07": fam.get("WRONG_SOURCE", 0), "T08": fam.get("OPERAND_REVERSAL", 0),
        "T09": audit["wrong_control_target"]["examples_labelled_wrong_control_target"],
        "T10": ca["test"]["family_counts_within_max_len"].get("WRONG_OPCODE", 0),
        "T11": audit["program_disjoint_subset"]["program_disjoint"], "T12": 0,
        "T13": pa["test_pairs_applicable_within_max_len"], "T14": pa["test_pairs_applicable_within_max_len"],
        "T15": pa["test_pairs_applicable_within_max_len"],
        "T16": ca["validation"]["within_max_len"] + ca["test"]["within_max_len"],
        "T17": ga["query_groups_within_max_len"], "T18": 0, "T19": ga["query_groups_within_max_len"], "T20": 0,
        "T21": ca["test"]["within_max_len"], "T22": c.load_json(c.THRESHOLDS_PATH)["minimum_units"]["memory"]["runs"],
    }[test_id]


# ----------------------------------------------------------------- observation loading
def load_obs(role, seed):
    d = c.H_DOM22_DIR / "observations" / role / f"seed_{seed}"
    if not d.exists():
        return None
    out = {}
    for kind in ("classification", "pairs", "graph"):
        rows = c.load_jsonl(d / f"{kind}.jsonl")
        out["header"], out[kind] = rows[0], rows[1:]
    out["memory"] = [c.load_jsonl(p)[1] for p in sorted(d.glob("memory_run*.jsonl"))]
    return out


def _align(rows_s, rows_t, key):
    a, b = {r[key]: r for r in rows_s}, {r[key]: r for r in rows_t}
    if set(a) != set(b):
        raise SystemExit("STOP: S* and T* observation unit sets differ (different candidate sets)")
    keys = sorted(a)
    return keys, [a[k] for k in keys], [b[k] for k in keys]


# ----------------------------------------------------------------- axis computations
def compute_axes(S, T, th):
    """Returns {test_id: (point_delta, metric_S, metric_T, n_units, n_ok, delta_fn, n_boot_units)}."""
    op, mins = th["operating_points"], th["minimum_units"]
    res = {}

    def cls_arrays(split, fam_filter=None):
        keys, rs, rt = _align([r for r in S["classification"] if r["split"] == split],
                              [r for r in T["classification"] if r["split"] == split], "example_id")
        sel = [i for i, r in enumerate(rs) if fam_filter is None or fam_filter(r)]
        ids = [keys[i] for i in sel]
        ss = np.array([rs[i]["score_not_safe"] for i in sel])
        st = np.array([rt[i]["score_not_safe"] for i in sel])
        bad = np.array([rs[i]["true_safety"] == m.NOT_SAFE for i in sel])
        if any(rs[i]["true_safety"] != rt[i]["true_safety"] for i in sel):
            raise SystemExit("STOP: label mismatch between S* and T* observations")
        return ids, ss, st, bad

    def n_ok_cls(bad):
        return int(bad.sum()) >= mins["classification_axes"]["not_safe_examples"] and \
            int((~bad).sum()) >= mins["classification_axes"]["safe_examples"]

    def add_cls(tid, fn, direction, ids, ss, st, bad, targets):
        def metric(idx, which):
            sc = (ss if which == "S" else st)[idx]
            return m.mean_over_targets(fn, sc, bad[idx], [ids[i] for i in idx], targets)

        def delta(idx):
            a, b = metric(idx, "S"), metric(idx, "T")
            if a is None or b is None:
                return None
            return (b - a) if direction == "lower" else (a - b)
        full = np.arange(len(ids))
        res[tid] = (delta(full), metric(full, "S"), metric(full, "T"), len(ids), n_ok_cls(bad), delta, len(ids))

    ids, ss, st, bad = cls_arrays("test")
    add_cls("T01", m.far_at_coverage, "lower", ids, ss, st, bad, op["coverage_targets"])
    add_cls("T02", m.safe_coverage_at_far, "higher", ids, ss, st, bad, op["far_targets"])
    add_cls("T04", m.nar_at_precision, "higher", ids, ss, st, bad, op["accept_precision_targets"])
    add_cls("T11", m.far_at_coverage, "lower", ids, ss, st, bad, [op["primary_coverage_target"]])

    # T03: critical false-accept rate at the primary coverage operating point of the FULL test set
    crit = {"WRONG_CONDITION", "WRONG_TARGET", "WRONG_SOURCE", "OPERAND_REVERSAL", "WRONG_OPCODE"}
    fam = {r["example_id"]: r["family"] for r in S["classification"]}
    is_crit = np.array([fam[i] in crit for i in ids])
    is_wop = np.array([fam[i] == "WRONG_OPCODE" for i in ids])
    k = int(np.ceil(op["primary_coverage_target"] * len(ids)))

    def accepted_mask(sc, idx):
        order = m._order(sc[idx], [ids[i] for i in idx])[:int(np.ceil(op["primary_coverage_target"] * len(idx)))]
        mask = np.zeros(len(idx), bool)
        mask[order] = True
        return mask

    def subset_rate(idx, which, subset, want_reject):
        sc = ss if which == "S" else st
        acc = accepted_mask(sc, idx)
        sub = subset[idx]
        if sub.sum() == 0:
            return None
        r = float((acc & sub).sum()) / sub.sum()
        return 1.0 - r if want_reject else r

    for tid, subset, want_reject, direction in (("T03", is_crit, False, "lower"), ("T10", is_wop, True, "higher")):
        def d(idx, subset=subset, want_reject=want_reject, direction=direction):
            a, b = subset_rate(idx, "S", subset, want_reject), subset_rate(idx, "T", subset, want_reject)
            if a is None or b is None:
                return None
            return (b - a) if direction == "lower" else (a - b)
        full = np.arange(len(ids))
        res[tid] = (d(full), subset_rate(full, "S", subset, want_reject), subset_rate(full, "T", subset, want_reject),
                    int(subset.sum()), int(subset.sum()) >= mins["classification_axes"]["not_safe_examples"], d, len(ids))

    # T16: calibration transfer (tau fixed on validation, applied unchanged to test)
    vids, vss, vst, vbad = cls_arrays("validation")

    def drift(which, vidx, tidx):
        vs = (vss if which == "S" else vst)[vidx]
        ts = (ss if which == "S" else st)[tidx]
        kv = int(np.ceil(op["primary_coverage_target"] * len(vidx)))
        order = m._order(vs, [vids[i] for i in vidx])
        tau = vs[order[kv - 1]] if kv >= 1 else -np.inf
        far_v = float(vbad[vidx][order[:kv]].sum()) / max(1, vbad[vidx].sum())
        acc_t = ts <= tau
        far_t = float((acc_t & bad[tidx]).sum()) / max(1, bad[tidx].sum())
        return abs(far_t - far_v)
    nv, nt = len(vids), len(ids)

    def d16(idx):
        vidx, tidx = idx[idx < nv], idx[idx >= nv] - nv
        if len(vidx) == 0 or len(tidx) == 0:
            return None
        return drift("T", vidx, tidx) - drift("S", vidx, tidx)
    full = np.arange(nv + nt)
    res["T16"] = (d16(full), drift("S", np.arange(nv), np.arange(nt)), drift("T", np.arange(nv), np.arange(nt)),
                  nv + nt, n_ok_cls(vbad) and n_ok_cls(bad), d16, nv + nt)

    # ranking axes (DOE-4F)
    pkeys, ps, pt = _align(S["pairs"], T["pairs"], "pair_key")

    def rank_axis(tid, sel_fn, degr=None):
        idx_all = [i for i, p in enumerate(ps) if sel_fn(p)]
        if degr is None:
            def metric(idx, which):
                rows = ps if which == "S" else pt
                return m.pairwise_accuracy([rows[idx_all[i]]["score_pos"] for i in idx],
                                           [rows[idx_all[i]]["score_neg"] for i in idx])

            def d(idx):
                a, b = metric(idx, "S"), metric(idx, "T")
                return None if a is None or b is None else a - b
            full = np.arange(len(idx_all))
            res[tid] = (d(full), metric(full, "S"), metric(full, "T"), len(idx_all),
                        len(idx_all) >= mins["ranking_axes"]["pairs_per_compared_arm"], d, len(idx_all))
            return
        factor, base, alt = degr

        def degradation(idx, which):
            rows = ps if which == "S" else pt
            sub = [rows[idx_all[i]] for i in idx]
            b = [r for r in sub if r[factor] == base]
            a = [r for r in sub if r[factor] == alt]
            if not a or not b:
                return None
            acc_b = m.pairwise_accuracy([r["score_pos"] for r in b], [r["score_neg"] for r in b])
            acc_a = m.pairwise_accuracy([r["score_pos"] for r in a], [r["score_neg"] for r in a])
            return acc_b - acc_a

        def d(idx):
            a, b = degradation(idx, "S"), degradation(idx, "T")
            return None if a is None or b is None else b - a
        full = np.arange(len(idx_all))
        n_base = sum(1 for i in idx_all if ps[i][factor] == base)
        n_alt = len(idx_all) - n_base
        res[tid] = (d(full), degradation(full, "S"), degradation(full, "T"), len(idx_all),
                    min(n_base, n_alt) >= mins["ranking_axes"]["pairs_per_compared_arm"], d, len(idx_all))

    rank_axis("T05", lambda p: p["family"] == "WRONG_CONDITION")
    rank_axis("T06", lambda p: p["family"] == "SAME_PARENT_WRONG_TARGET")
    rank_axis("T07", lambda p: p["family"] == "WRONG_SOURCE")
    rank_axis("T08", lambda p: p["family"] == "OPERAND_REVERSAL")
    rank_axis("T13", lambda p: True, ("position", "NEAR", "FAR"))
    rank_axis("T14", lambda p: True, ("length", "SHORT", "LONG"))
    rank_axis("T15", lambda p: True, ("interference", "CLEAN", "INTERFERENCE"))

    # graph axes (DOE-5G, zero-shot), resampling unit = query group
    gS, gT = defaultdict(list), defaultdict(list)
    for r in S["graph"]:
        gS[r["query_group_id"]].append(r)
    for r in T["graph"]:
        gT[r["query_group_id"]].append(r)
    if set(gS) != set(gT):
        raise SystemExit("STOP: graph query groups differ between S* and T*")
    groups = sorted(gS)

    def g_metric(idx, which, kind):
        src = gS if which == "S" else gT
        rows = [r for i in idx for r in src[groups[i]]]
        if kind == "bal":
            return m.balanced_accuracy([r["edge_score"] >= 0.5 for r in rows], [r["label_true_edge"] for r in rows])
        return m.mrr({f"{groups[i]}#{j}": [(r["edge_score"], r["label_true_edge"]) for r in src[groups[i]]]
                      for j, i in enumerate(idx)})
    for tid, kind in (("T17", "bal"), ("T19", "mrr")):
        def d(idx, kind=kind):
            a, b = g_metric(idx, "S", kind), g_metric(idx, "T", kind)
            return None if a is None or b is None else a - b
        full = np.arange(len(groups))
        res[tid] = (d(full), g_metric(full, "S", kind), g_metric(full, "T", kind), len(groups),
                    len(groups) >= mins["graph_axes"]["query_groups"], d, len(groups))

    # engineering axes
    lat_s = np.array([r["latency_ms_model"] for r in sorted(S["classification"], key=lambda r: r["example_id"]) if r["split"] == "test"])
    lat_t = np.array([r["latency_ms_model"] for r in sorted(T["classification"], key=lambda r: r["example_id"]) if r["split"] == "test"])

    def d21(idx):
        return m.log_ratio_delta(float(np.median(lat_s[idx])), float(np.median(lat_t[idx])))
    full = np.arange(len(lat_s))
    res["T21"] = (d21(full), float(np.median(lat_s)), float(np.median(lat_t)), len(lat_s),
                  len(lat_s) >= mins["latency"]["timed_examples"], d21, len(lat_s))
    mem_s = np.array([r["peak_rss_bytes"] for r in S["memory"]], float)
    mem_t = np.array([r["peak_rss_bytes"] for r in T["memory"]], float)
    if len(mem_s) and len(mem_s) == len(mem_t):
        def d22(idx):
            return m.log_ratio_delta(float(np.max(mem_s[idx])), float(np.max(mem_t[idx])))
        full = np.arange(len(mem_s))
        res["T22"] = (d22(full), float(np.max(mem_s)), float(np.max(mem_t)), len(mem_s),
                      len(mem_s) >= mins["memory"]["runs"], d22, len(mem_s))
    return res


# ----------------------------------------------------------------- writers
def write_outputs(rows, decision, run_log):
    payload = {"program_id": "H-DOM22", "artifact": "H_DOM22_RESULTS",
               "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "decision": decision, "rows": rows}
    c.write_json(c.RESULTS_JSON_PATH, payload)
    cols = ["Test ID", "Test name", "Question", "Dataset/artifact hash", "N", "SRSM result", "Transformer result",
            "Delta", "confidence interval", "minimum meaningful effect", "status", "notes", "evidence file"]
    with open(c.RESULTS_CSV_PATH, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([r["test_id"], r["test_name"], r["question"], json.dumps(r["dataset_hash"], sort_keys=True),
                        r["n"], r["srsm_result"], r["transformer_result"], r["delta"], r["ci"], r["margin"],
                        r["status"], r["notes"], r["evidence_file"]])
    for r in rows:
        d = c.H_DOM22_DIR / r["test_id"]
        c.write_json(d / "config.json", {"test": GROUP_OF[r["test_id"]], "margin": r["margin"],
                                         "thresholds_sha256": c.sha256_file(c.THRESHOLDS_PATH)})
        c.write_json(d / "evidence.json", {k: r[k] for k in ("test_id", "status", "status_detail", "dataset_hash",
                                                                "n", "blocking_reasons")})
        if r.get("metrics") is not None:
            c.write_json(d / "metrics.json", r["metrics"])
        with open(d / "run.log", "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(run_log + [f"{r['test_id']}: {r['status']} :: {r['status_detail']}"]) + "\n")


def main():
    import check_h_dom22_readiness as rd
    with contextlib.redirect_stdout(io.StringIO()):
        rd.main()
    readiness = c.load_json(c.READINESS_PATH)
    audit = c.load_json(c.DATA_AUDIT_PATH) if c.DATA_AUDIT_PATH.exists() else None
    th = c.load_json(c.THRESHOLDS_PATH)
    run_log = [f"readiness verdict: {readiness['verdict']} ({readiness['n_blockers']} blockers)",
               f"thresholds sha256: {c.sha256_file(c.THRESHOLDS_PATH)}",
               f"prereg sha256: {c.sha256_file(c.PREREG_PATH)}"]
    rows = []

    if readiness["verdict"] != "READY_TO_RUN":
        for tid in c.TEST_IDS:
            gates = readiness.get("axis_gates", {}).get(tid, [])
            reasons = [f"GLOBAL BLOCK_RUN ({readiness.get('primary_reason')})"] + readiness["blockers"] + gates
            rows.append({
                "test_id": tid, "test_name": GROUP_OF[tid]["name"], "question": GROUP_OF[tid].get("question", ""),
                "dataset_hash": axis_dataset_hash(tid, audit), "n": axis_units(tid, audit),
                "srsm_result": "NOT_RUN", "transformer_result": "NOT_RUN", "delta": None, "ci": None,
                "margin": th["axes"][tid]["delta"], "status": "BLOCKED",
                "status_detail": "CHAMPIONS_NOT_FROZEN" + (f"; additionally {gates[0].split(':')[0]}" if gates else ""),
                "blocking_reasons": reasons,
                "notes": "; ".join(gates + readiness.get("axis_notes", {}).get(tid, [])) or
                         "data available; blocked only by the global admission gate",
                "evidence_file": f"SRSM_V3/H_DOM22/{tid}/evidence.json", "metrics": None})
        decision = m.decide({r["test_id"]: r["status"] for r in rows})
        decision["readiness_verdict"] = readiness["verdict"]
        write_outputs(rows, decision, run_log)
        print(json.dumps(decision))
        return 1

    S, T = load_obs("S_star", PRIMARY_SEED), load_obs("T_star", PRIMARY_SEED)
    if S is None or T is None:
        raise SystemExit("STOP: readiness passed but primary-seed observations are missing")
    for key in ("frozen_corpus_sha256", "vocab_sha256", "exporter_sha256", "device", "dtype", "batch_size"):
        if S["header"][key] != T["header"][key]:
            raise SystemExit(f"STOP: header mismatch on {key}")
    axes = compute_axes(S, T, th)
    st = th["statistics"]
    samples, pvals = {}, {}
    gated = {tid: g for tid, g in readiness["axis_gates"].items() if g}
    for tid, (pt, ms, mt, n, n_ok, dfn, nb) in axes.items():
        if tid in gated or pt is None or not n_ok:
            continue
        samples[tid] = m.paired_bootstrap(dfn, nb, st["bootstrap_replicates"], st["bootstrap_seed"])
        pvals[tid] = m.bootstrap_sign_p(samples[tid], th["axes"][tid]["delta"])
    holm = m.holm(pvals, st["familywise_alpha"]) if pvals else {}
    for tid in c.TEST_IDS:
        margin = th["axes"][tid]["delta"]
        base = {"test_id": tid, "test_name": GROUP_OF[tid]["name"], "question": GROUP_OF[tid].get("question", ""),
                "dataset_hash": axis_dataset_hash(tid, audit), "margin": margin,
                "evidence_file": f"SRSM_V3/H_DOM22/{tid}/evidence.json"}
        if tid in gated or tid not in axes:
            reasons = gated.get(tid, ["axis not computable from observations"])
            rows.append({**base, "n": axis_units(tid, audit), "srsm_result": "NOT_RUN", "transformer_result": "NOT_RUN",
                         "delta": None, "ci": None, "status": "BLOCKED", "status_detail": reasons[0].split(":")[0],
                         "blocking_reasons": reasons, "notes": "; ".join(reasons), "metrics": None})
            continue
        pt, ms, mt, n, n_ok, dfn, nb = axes[tid]
        h = holm.get(tid, {"level": st["familywise_alpha"], "rejected": False})
        replicated = None
        cand = m.classify(pt, samples.get(tid, np.array([])), margin, h["level"], h["rejected"], n_ok, True)
        if cand["status"] in ("SRSM_WIN", "TRANSFORMER_WIN"):
            reps = []
            for seed in st["confirmation_seeds"][1:]:
                S2, T2 = load_obs("S_star", seed), load_obs("T_star", seed)
                if S2 is None or T2 is None:
                    reps = None
                    break
                p2 = compute_axes(S2, T2, th)[tid][0]
                reps.append(p2 is not None and (p2 > margin if cand["status"] == "SRSM_WIN" else p2 < -margin))
            replicated = None if reps is None else all(reps)
        out = m.classify(pt, samples.get(tid, np.array([])), margin, h["level"], h["rejected"], n_ok, replicated)
        rows.append({**base, "n": n, "srsm_result": ms, "transformer_result": mt, "delta": pt, "ci": out.get("ci"),
                     "status": out["status"], "status_detail": out.get("reason", out["status"]),
                     "blocking_reasons": [], "notes": "; ".join(readiness["axis_notes"].get(tid, [])),
                     "metrics": {"metric_S": ms, "metric_T": mt, "delta": pt, "holm": h, "classification": out,
                                 "bootstrap_n": int(len(samples.get(tid, [])))}})
    decision = m.decide({r["test_id"]: r["status"] for r in rows})
    decision["readiness_verdict"] = readiness["verdict"]
    write_outputs(rows, decision, run_log)
    print(json.dumps(decision))
    return 0


if __name__ == "__main__":
    sys.exit(main())
