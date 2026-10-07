#!/usr/bin/env python3
"""D098 H-DOM22 T21/T22 three-seed confirmation gate (read-only; after the confirmation
exports, before run_h_dom22.py re-scores with confirmation-seed observations present).

Verdict CONFIRMATION_READY_FOR_SCORING only if every mandatory check passes, else
BLOCK_CONFIRMATION (no warning-only state). Integrity-only: never branches on any
performance value; scores are read only to check finiteness and range.

Per confirmation seed (20260928, 20260929) and role:
  replication entry = the frozen S*/T* cell (same cell id, engine, k, config, architecture,
  parameter count, training corpus, split), seed recorded, checkpoint file hash;
  training result COMPLETE, 0 non-finite losses, provenance seed = seed, data seed 20260927,
  frozen dataset/split/config/architecture, checkpoint hash = replication entry;
  main + 3 memory exports with the same per-run checks as D097 (exporter v2, launcher,
  provenance PASS, D095 causal 40/40, NaN/Inf 0, finite [0,1] scores, exit 0, separation);
  runtime environment identical to Phase 1 (else BLOCK_CONFIRMATION: hardware policy).
Global: identical example ids/order/labels to Phase 1 and between models; one HEAD/branch/
exporter/launcher across all confirmation runs and no code change since; Phase-1 observations
and Phase-1 snapshots unchanged since H5; no unexpected files or dirs.
Writes H_DOM22_CONFIRMATION_GATE.json. Exit 0 = READY, 1 = BLOCK.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import h_dom22_common as c
import h_dom22_observation_gate as g

PRIMARY = 20260927
SEEDS = (20260928, 20260929)
ROLES = g.ROLES
MEMORY_RUNS = g.MEMORY_RUNS
READY, BLOCK = "CONFIRMATION_READY_FOR_SCORING", "BLOCK_CONFIRMATION"
PHASE1_REF = "152692f"  # H5: Phase-1 scoring commit (observations committed at H4 9e8bba8)
RUNTIME_KEYS = ("python", "torch", "torch_threads", "cpu_count", "platform")
IDENTITY_KEYS = ("cell_id", "engine", "renewal_k", "config_sha256", "architecture_sha256", "parameter_count",
                 "training_corpus_sha256", "split_sha256")


def conf_files(seed):
    exp = set()
    for role in ROLES:
        d = f"{role}/seed_{seed}"
        exp |= {f"{d}/{k}.jsonl" for k in g.MAIN_KINDS} | {f"{d}/causal_check_main.json", f"{d}/provenance_main.json"}
        for i in MEMORY_RUNS:
            exp |= {f"{d}/memory_run{i}.jsonl", f"{d}/causal_check_memory_run{i}.json", f"{d}/provenance_memory_run{i}.json"}
    return exp


REL = "experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/"
# Phase-1 artefact -> its source at H5 (snapshot copies must be content-identical git objects)
PHASE1_PAIRS = [(f"H_DOM22/observations/{r}/seed_{PRIMARY}", f"H_DOM22/observations/{r}/seed_{PRIMARY}") for r in ROLES] +                [("H_DOM22_PHASE1_RESULTS.json", "H_DOM22_RESULTS.json"), ("H_DOM22_PHASE1_RESULTS.csv", "H_DOM22_RESULTS.csv"),
                ("H_DOM22_PHASE1", "H_DOM22/__TXX__")]


def git_state(h_obs):
    """(HEAD, HEAD descends from h_obs, files changed h_obs..HEAD (commits), Phase-1 unchanged?, detail)."""
    def git(*a):
        return subprocess.run(["git", "-C", str(c.SRSM_V3), *a], capture_output=True, text=True)

    def obj(rev, rel):
        r = git("rev-parse", f"{rev}:{REL}{rel}")
        return r.stdout.strip() if r.returncode == 0 else None
    head = git("rev-parse", "HEAD").stdout.strip()
    anc = git("merge-base", "--is-ancestor", str(h_obs), "HEAD").returncode == 0 if h_obs else False
    diff = git("diff", "--name-only", str(h_obs), "HEAD") if h_obs else None
    changed = set(diff.stdout.split()) if diff is not None and diff.returncode == 0 else None
    detail, ok = {}, True
    for now, src in PHASE1_PAIRS:
        if src.endswith("__TXX__"):
            for t in c.TEST_IDS:
                same = obj("HEAD", f"{now}/{t}") is not None and obj("HEAD", f"{now}/{t}") == obj(PHASE1_REF, f"H_DOM22/{t}")
                ok &= same
                if not same:
                    detail[f"{now}/{t}"] = "differs from H5"
            continue
        same = obj("HEAD", now) is not None and obj("HEAD", now) == obj(PHASE1_REF, src)
        ok &= same
        if not same:
            detail[now] = "differs from H5"
    st = git("status", "--porcelain", "--", *[str(c.SRSM_V3 / n) for n, _ in PHASE1_PAIRS]).stdout.strip()
    ok &= not st
    detail["worktree_status"] = st[:200]
    return head, anc, changed, ok, detail


def evaluate(obs_root: Path, champs: dict, manifest: dict, exporter_path: Path, launcher_path: Path,
             cbs_root: Path, training: dict, state=git_state, seeds=SEEDS) -> dict:
    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail if isinstance(detail, (int, float)) else str(detail)})
        return bool(ok)

    exporter_sha = manifest["files"]["h_dom22_export_observations.py"]
    launcher_sha = manifest["files"]["h_dom22_launch_export.py"]
    check("exporter_is_d095_v2", exporter_path.is_file() and c.sha256_file(exporter_path) == exporter_sha
          == manifest.get("revision", {}).get("exporter_history", {}).get("v2", {}).get("sha256"), exporter_sha)
    check("launcher_hash_unchanged", launcher_path.is_file() and c.sha256_file(launcher_path) == launcher_sha, launcher_sha)
    check("confirmation_seeds_preregistered", tuple(seeds) == SEEDS, list(seeds))

    exp = g.expected_files()
    for s in seeds:
        exp |= conf_files(s)
    files = {p.relative_to(obs_root).as_posix() for p in obs_root.rglob("*") if p.is_file()} if obs_root.is_dir() else set()
    dirs = {p.relative_to(obs_root).as_posix() for p in obs_root.rglob("*") if p.is_dir()} if obs_root.is_dir() else set()
    exp_dirs = set(ROLES) | {f"{r}/seed_{s}" for r in ROLES for s in (PRIMARY, *seeds)}
    check("all_expected_files_present", exp <= files, sorted(exp - files))
    check("no_unexpected_files", files <= exp, sorted(files - exp))
    check("no_unexpected_dirs", dirs <= exp_dirs, sorted(dirs - exp_dirs))

    try:
        ref_runtime = c.load_json(obs_root / "S_star" / f"seed_{PRIMARY}" / "provenance_main.json").get("runtime", {})
        ref_runtime = {k: ref_runtime.get(k) for k in RUNTIME_KEYS}
    except Exception as exc:  # fail closed
        ref_runtime = None
        check("phase1_runtime_reference_readable", False, exc)
    phase1_align = {}
    for name in g.MAIN_KINDS:
        try:
            rows = c.load_jsonl(obs_root / "S_star" / f"seed_{PRIMARY}" / f"{name}.jsonl")[1:]
            phase1_align[name] = [tuple(r.get(k) for k in g.ALIGN_KEYS[name]) for r in rows]
        except Exception as exc:
            check(f"phase1:{name}:readable", False, exc)

    identity = {"head": set(), "branch": set(), "exporter_sha256": set(), "launcher_sha256": set()}
    valid_runs = 0
    for seed in seeds:
        aligned = {}
        for role in ROLES:
            pfx = f"seed_{seed}:{role}"
            prim = champs.get(role, {})
            rep = champs.get("replications", {}).get(role, {}).get(str(seed), {})
            check(f"{pfx}:replication_is_frozen_cell", bool(rep) and all(rep.get(k) == prim.get(k) for k in IDENTITY_KEYS)
                  and rep.get("seed") == seed and f"confirmation/seed_{seed}/" in str(rep.get("checkpoint_relpath", "")),
                  {k: rep.get(k) for k in ("cell_id", "seed", "checkpoint_relpath")})
            ck = cbs_root / rep.get("checkpoint_relpath", "__missing__")
            check(f"{pfx}:checkpoint_file_hash", ck.is_file() and c.sha256_file(ck) == rep.get("checkpoint_sha256"),
                  rep.get("checkpoint_sha256"))
            tr = training.get((seed, role)) or {}
            pv_t = tr.get("provenance", {})
            check(f"{pfx}:training_provenance", tr.get("status") == "COMPLETE" and tr.get("nonfinite_losses") == 0
                  and tr.get("cell_id") == prim.get("cell_id") and pv_t.get("seed") == seed
                  and pv_t.get("data_seed") == PRIMARY and pv_t.get("decision") == "D098"
                  and pv_t.get("dataset_sha256") == prim.get("training_corpus_sha256")
                  and pv_t.get("split_sha256") == prim.get("split_sha256")
                  and pv_t.get("config_sha256") == prim.get("config_sha256")
                  and pv_t.get("architecture_sha256") == prim.get("architecture_sha256")
                  and pv_t.get("training_budget", {}).get("epochs") == 5
                  and tr.get("checkpoint", {}).get("sha256") == rep.get("checkpoint_sha256"),
                  {"status": tr.get("status"), "nonfinite": tr.get("nonfinite_losses"), "seed": pv_t.get("seed"),
                   "data_seed": pv_t.get("data_seed"), "resumed": tr.get("resumed_from_checkpoint")})
            d = obs_root / role / f"seed_{seed}"

            def header_ok(tag, h):
                cc = h.get("causal_check", {}) if isinstance(h, dict) else {}
                ok = (isinstance(h, dict) and h.get("kind") == "header" and h.get("role") == role and h.get("seed") == seed
                      and h.get("cell_id") == prim.get("cell_id") and h.get("checkpoint_sha256") == rep.get("checkpoint_sha256")
                      and h.get("exporter_sha256") == exporter_sha and h.get("nan_inf_count") == 0
                      and h.get("dtype") == "float32" and h.get("batch_size") == 1 and h.get("device") == "cpu"
                      and cc.get("status") == "PASS" and cc.get("pass") is True and cc.get("pairs") == 20
                      and all(cc.get(k, {}).get("failed_pairs") == 0 and cc.get(k, {}).get("epsilon_multiplier") == 64
                              for k in ("float32", "float64")))
                return check(f"{pfx}:{tag}:header", ok, {"causal": cc.get("status")})

            def audits_ok(tag, header):
                try:
                    ca = c.load_json(d / f"causal_check_{tag}.json")
                    pv = c.load_json(d / f"provenance_{tag}.json")
                except Exception as exc:
                    return check(f"{pfx}:{tag}:audits_readable", False, exc)
                pairs = ca.get("pairs", [])
                a = check(f"{pfx}:{tag}:causal_audit", ca.get("summary") == header.get("causal_check") and len(pairs) == 40
                          and all(p.get("pass") is True for p in pairs)
                          and sorted(p.get("dtype") for p in pairs) == ["float32"] * 20 + ["float64"] * 20,
                          f"{sum(p.get('pass') is True for p in pairs)}/{len(pairs)}")
                want = ["--role", role, "--seed", str(seed)] + ([] if tag == "main" else ["--memory-run", tag[len("memory_run"):]])
                for k in identity:
                    identity[k].add(pv.get(k))
                mods = pv.get("loaded_project_modules") or []
                b = check(f"{pfx}:{tag}:provenance", pv.get("status") == "PASS" and pv.get("forbidden_tree_modules") == []
                          and pv.get("exporter_exit_code") == 0 and pv.get("exporter_sha256") == exporter_sha
                          and pv.get("launcher_sha256") == launcher_sha and pv.get("args") == want and len(mods) > 0
                          and all(str(m.get("path", "")).startswith(str(pv.get("worktree")) + "/") for m in mods),
                          {"status": pv.get("status"), "exit": pv.get("exporter_exit_code"), "args": pv.get("args")})
                rt = {k: (pv.get("runtime") or {}).get(k) for k in RUNTIME_KEYS}
                r = check(f"{pfx}:{tag}:runtime_equivalent_to_phase1", ref_runtime is not None and rt == ref_runtime, rt)
                return a and b and r

            n_before, ok_before = len(checks), sum(x["pass"] for x in checks)
            main_header = None
            aligned[role] = {}
            for name, kind in g.MAIN_KINDS.items():
                try:
                    rows = c.load_jsonl(d / f"{name}.jsonl")
                except Exception as exc:
                    check(f"{pfx}:main:{name}:readable", False, exc)
                    continue
                h, body = (rows[0] if rows else None), rows[1:]
                if name == "classification":
                    main_header = h
                    header_ok("main", h)
                else:
                    check(f"{pfx}:main:{name}:header_identical", h == main_header, "")
                finite = all(isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool)
                             and math.isfinite(r[k]) and 0.0 <= r[k] <= 1.0 for r in body for k in g.SCORE_KEYS[name])
                check(f"{pfx}:main:{name}:rows", len(body) > 0 and all(r.get("kind") == kind for r in body) and finite,
                      f"{len(body)} rows")
                aligned[role][name] = ([tuple(r.get(k) for k in g.ALIGN_KEYS[name]) for r in body],
                                       sorted({tuple(sorted(r)) for r in body}))
            if isinstance(main_header, dict):
                audits_ok("main", main_header)
            if len(checks) > n_before and sum(x["pass"] for x in checks) - ok_before == len(checks) - n_before:
                valid_runs += 1
            for i in MEMORY_RUNS:
                tag = f"memory_run{i}"
                n_before, ok_before = len(checks), sum(x["pass"] for x in checks)
                try:
                    rows = c.load_jsonl(d / f"{tag}.jsonl")
                except Exception as exc:
                    check(f"{pfx}:{tag}:readable", False, exc)
                    continue
                h = rows[0] if rows else None
                header_ok(tag, h)
                m = rows[1:]
                check(f"{pfx}:{tag}:memory_record", len(m) == 1 and m[0].get("kind") == "memory" and m[0].get("run_index") == i
                      and isinstance(m[0].get("peak_rss_bytes"), int) and not isinstance(m[0].get("peak_rss_bytes"), bool)
                      and m[0]["peak_rss_bytes"] > 0, f"{len(m)} rows")
                if isinstance(h, dict):
                    audits_ok(tag, h)
                if sum(x["pass"] for x in checks) - ok_before == len(checks) - n_before:
                    valid_runs += 1
        for name in g.MAIN_KINDS:
            s_, t_ = aligned.get("S_star", {}).get(name), aligned.get("T_star", {}).get(name)
            check(f"seed_{seed}:alignment:{name}", s_ is not None and t_ is not None and s_[0] == t_[0]
                  and s_[0] == phase1_align.get(name) and s_[1] == t_[1] and len(s_[1]) == 1,
                  {"S": len(s_[0]) if s_ else None, "T": len(t_[0]) if t_ else None, "phase1": len(phase1_align.get(name, []))})

    for k, vals in identity.items():
        check(f"single_{k}_across_confirmation_runs", len(vals) == 1 and None not in vals, sorted(map(str, vals)))
    h_obs = next(iter(identity["head"])) if len(identity["head"]) == 1 else None
    head, anc, changed, p1_ok, p1_detail = state(h_obs)
    check("no_code_change_since_confirmation_observations", bool(h_obs) and anc and changed == set(),
          {"H_confirmation_observation": h_obs, "HEAD": head, "changed": sorted(changed) if changed else changed})
    check("phase1_observations_and_snapshots_unchanged", p1_ok, p1_detail)

    failed = [x["check"] for x in checks if not x["pass"]]
    n_expected = 4 * len(ROLES) * len(seeds)
    return {"program_id": "H-DOM22", "artifact": "H_DOM22_CONFIRMATION_GATE", "decision": "D098",
            "verdict": READY if not failed else BLOCK, "H_confirmation_observation": h_obs, "HEAD": head,
            "summary": {"confirmation_runs_valid": f"{valid_runs}/{n_expected}",
                        "unexpected_artifacts": len(files - exp) + len(dirs - exp_dirs)},
            "n_checks": len(checks), "n_passed": len(checks) - len(failed), "failed": failed, "checks": checks}


def load_training():
    out = {}
    run_root = c.CBS_ROOT / "14_autonomous_78dag" / "DOE_SRSM_RESIDUAL" / "03_RUNS" / "frozen_resume" / "confirmation"
    champs = c.load_json(c.CHAMPIONS_PATH)
    for seed in SEEDS:
        for role in ROLES:
            p = run_root / f"seed_{seed}" / f"{champs[role]['cell_id']}.result.json"
            out[(seed, role)] = c.load_json(p) if p.exists() else None
    return out


def main():
    out = evaluate(c.H_DOM22_DIR / "observations", c.load_json(c.CHAMPIONS_PATH), c.load_json(c.CODE_MANIFEST_PATH),
                   c.SRSM_V3 / "h_dom22_export_observations.py", c.SRSM_V3 / "h_dom22_launch_export.py", c.CBS_ROOT,
                   load_training(), seeds=tuple(c.load_json(c.THRESHOLDS_PATH)["statistics"]["confirmation_seeds"][1:]))
    with open(c.SRSM_V3 / "H_DOM22_CONFIRMATION_GATE.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print(f"confirmation gate: {out['verdict']} ({out['n_passed']}/{out['n_checks']})", *out["failed"], sep="\n  ")
    return 0 if out["verdict"] == READY else 1


if __name__ == "__main__":
    sys.exit(main())
