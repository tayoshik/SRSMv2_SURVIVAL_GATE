#!/usr/bin/env python3
"""D097 H-DOM22 observation completeness gate (read-only; after all 8 exports, before run_h_dom22.py).

Verdict is OBSERVATIONS_READY_FOR_SCORING only if every mandatory check passes, else
BLOCK_SCORING (no warning-only state). Checks: S*/T* main present; memory runs 3/3 each;
per run: checkpoint hash, exporter v2 hash, launcher provenance PASS with 0 forbidden-tree
modules, D095 float64+float32 causal PASS with 0 failed pairs and 40/40 audit records,
nan_inf_count 0, finite scores in [0,1], exit code 0; main files hold only semantic rows and
memory files exactly one memory row; S*/T* identical example ids, order, labels and row
schema; single HEAD/branch/exporter/launcher across runs; no unexpected files or dirs;
gate HEAD descends from the observation HEAD with only the four D097 paths changed; runtime
ledger script byte-identical to its during-run hash.
Writes H_DOM22_OBSERVATION_GATE.json. Exit 0 = READY, 1 = BLOCK.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import h_dom22_common as c

SEED = 20260927
ROLES = ("S_star", "T_star")
MEMORY_RUNS = (0, 1, 2)
MAIN_KINDS = {"classification": "classification", "pairs": "pair", "graph": "graph"}
SCORE_KEYS = {"classification": ("score_not_safe",), "pairs": ("score_pos", "score_neg"),
              "graph": ("score_not_safe", "edge_score")}
# identity / label fields compared between S* and T* (everything except model outputs and timings)
ALIGN_KEYS = {"classification": ("example_id", "split", "source_path", "family", "true_safety", "n_chars"),
              "pairs": ("pair_key", "family", "position", "length", "interference"),
              "graph": ("query_group_id", "program", "candidate_copybook", "label_true_edge")}
READY, BLOCK = "OBSERVATIONS_READY_FOR_SCORING", "BLOCK_SCORING"
# exactly these four paths may change between the observation HEAD and the gate HEAD (D097 commit)
D097_ALLOWED_CHANGES = {f"experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/{n}" for n in (
    "D097_H_DOM22_OBSERVATION_COMPLETENESS_GATE.md", "h_dom22_observation_gate.py", "test_h_dom22_observation_gate.py",
    "H_DOM22/build_runtime_ledger.py")}
# operational ledger script (not scoring logic): sha256 recorded during the 8 runs (2026-10-07T14:16:37Z)
RUNTIME_LEDGER_SCRIPT_SHA_DURING_RUNS = "d8c32fce222aa22cdbc9a6c4bbf88c004cca3b162bdbb8b464bb0aefc10d11eb"


def git_lineage(h_obs):
    """(H_gate, H_gate descends from h_obs, files changed h_obs..H_gate). Fail-closed on git errors."""
    def git(*a):
        return subprocess.run(["git", "-C", str(c.SRSM_V3), *a], capture_output=True, text=True)
    head = git("rev-parse", "HEAD").stdout.strip()
    anc = git("merge-base", "--is-ancestor", str(h_obs), "HEAD").returncode == 0
    diff = git("diff", "--name-only", str(h_obs), "HEAD")
    changed = set(diff.stdout.split()) if diff.returncode == 0 else None
    return head, anc, changed


def expected_files():
    exp = set()
    for role in ROLES:
        d = f"{role}/seed_{SEED}"
        exp |= {f"{d}/{k}.jsonl" for k in MAIN_KINDS} | {f"{d}/causal_check_main.json", f"{d}/provenance_main.json"}
        for i in MEMORY_RUNS:
            exp |= {f"{d}/memory_run{i}.jsonl", f"{d}/causal_check_memory_run{i}.json", f"{d}/provenance_memory_run{i}.json"}
    return exp


def evaluate(obs_root: Path, champs: dict, manifest: dict, exporter_path: Path, cbs_root: Path,
             launcher_path: Path, lineage=git_lineage, ledger_script_path: Path = None,
             ledger_script_sha_during_runs: str = RUNTIME_LEDGER_SCRIPT_SHA_DURING_RUNS) -> dict:
    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail if isinstance(detail, (int, float)) else str(detail)})
        return bool(ok)

    exporter_sha = manifest["files"]["h_dom22_export_observations.py"]
    launcher_sha = manifest["files"].get("h_dom22_launch_export.py")
    check("exporter_is_d095_v2", manifest.get("revision", {}).get("exporter_history", {}).get("v2", {}).get("sha256")
          == exporter_sha and exporter_path.is_file() and c.sha256_file(exporter_path) == exporter_sha, exporter_sha)
    check("launcher_hash_unchanged", launcher_path.is_file() and c.sha256_file(launcher_path) == launcher_sha, launcher_sha)
    ledger_sha_at_gate = c.sha256_file(ledger_script_path) if ledger_script_path and ledger_script_path.is_file() else None
    check("runtime_ledger_script_hash_unchanged", ledger_sha_at_gate == ledger_script_sha_during_runs,
          {"during_runs": ledger_script_sha_during_runs, "at_gate": ledger_sha_at_gate})

    exp = expected_files()
    files = {p.relative_to(obs_root).as_posix() for p in obs_root.rglob("*") if p.is_file()} if obs_root.is_dir() else set()
    dirs = {p.relative_to(obs_root).as_posix() for p in obs_root.rglob("*") if p.is_dir()} if obs_root.is_dir() else set()
    check("all_expected_files_present", exp <= files, sorted(exp - files))
    check("no_unexpected_files", files <= exp, sorted(files - exp))
    check("no_unexpected_dirs", dirs <= set(ROLES) | {f"{r}/seed_{SEED}" for r in ROLES}, sorted(dirs))

    identity = {"head": set(), "branch": set(), "exporter_sha256": set(), "launcher_sha256": set()}
    runs_ok = {"main": 0, "memory": 0}
    aligned = {}
    for role in ROLES:
        d = obs_root / role / f"seed_{SEED}"
        ent = champs[role]
        ck = cbs_root / ent["checkpoint_relpath"]
        check(f"{role}:checkpoint_file_hash", ck.is_file() and c.sha256_file(ck) == ent["checkpoint_sha256"], ent["checkpoint_sha256"])

        def header_ok(tag, h):
            cc = h.get("causal_check", {}) if isinstance(h, dict) else {}
            ok = (isinstance(h, dict) and h.get("kind") == "header" and h.get("role") == role and h.get("seed") == SEED
                  and h.get("cell_id") == ent["cell_id"] and h.get("checkpoint_sha256") == ent["checkpoint_sha256"]
                  and h.get("exporter_sha256") == exporter_sha and h.get("nan_inf_count") == 0
                  and h.get("dtype") == "float32" and h.get("batch_size") == 1 and h.get("device") == "cpu"
                  and cc.get("status") == "PASS" and cc.get("pass") is True and cc.get("pairs") == 20
                  and all(cc.get(k, {}).get("failed_pairs") == 0 and cc.get(k, {}).get("epsilon_multiplier") == 64
                          for k in ("float32", "float64")))
            return check(f"{role}:{tag}:header", ok, {"causal": cc.get("status"), "nan_inf": (h or {}).get("nan_inf_count")})

        def audits_ok(tag, header):
            try:
                ca = c.load_json(d / f"causal_check_{tag}.json")
                pv = c.load_json(d / f"provenance_{tag}.json")
            except Exception as exc:  # fail closed
                return check(f"{role}:{tag}:audits_readable", False, exc)
            pairs = ca.get("pairs", [])
            a = check(f"{role}:{tag}:causal_audit", ca.get("summary") == header.get("causal_check") and len(pairs) == 40
                      and all(p.get("pass") is True for p in pairs)
                      and sorted(p.get("dtype") for p in pairs) == ["float32"] * 20 + ["float64"] * 20,
                      f"{sum(p.get('pass') is True for p in pairs)}/{len(pairs)} records pass")
            want_args = ["--role", role] + ([] if tag == "main" else ["--memory-run", tag[len("memory_run"):]])
            for k in identity:
                identity[k].add(pv.get(k))
            mods = pv.get("loaded_project_modules") or []
            b = check(f"{role}:{tag}:provenance", pv.get("status") == "PASS" and pv.get("forbidden_tree_modules") == []
                      and pv.get("exporter_exit_code") == 0 and pv.get("exporter_sha256") == exporter_sha
                      and pv.get("launcher_sha256") == launcher_sha and pv.get("args") == want_args and len(mods) > 0
                      and all(str(m.get("path", "")).startswith(str(pv.get("worktree")) + "/") for m in mods),
                      {"status": pv.get("status"), "exit": pv.get("exporter_exit_code"),
                       "forbidden": len(pv.get("forbidden_tree_modules") or []), "loaded": len(mods)})
            return a and b

        # main (semantic) observation
        n_ok_before = sum(x["pass"] for x in checks)
        n_before = len(checks)
        main_header = None
        aligned[role] = {}
        for name, kind in MAIN_KINDS.items():
            try:
                rows = c.load_jsonl(d / f"{name}.jsonl")
            except Exception as exc:
                check(f"{role}:main:{name}:readable", False, exc)
                continue
            h, body = (rows[0] if rows else None), rows[1:]
            if name == "classification":
                main_header = h
                header_ok("main", h)
            else:
                check(f"{role}:main:{name}:header_identical", h == main_header, "")
            finite = all(isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool)
                         and math.isfinite(r[k]) and 0.0 <= r[k] <= 1.0 for r in body for k in SCORE_KEYS[name])
            check(f"{role}:main:{name}:rows", len(body) > 0 and all(r.get("kind") == kind for r in body) and finite,
                  f"{len(body)} rows")
            aligned[role][name] = ([tuple(r.get(k) for k in ALIGN_KEYS[name]) for r in body],
                                   sorted({tuple(sorted(r)) for r in body}))
        if isinstance(main_header, dict):
            audits_ok("main", main_header)
        if len(checks) > n_before and sum(x["pass"] for x in checks) - n_ok_before == len(checks) - n_before:
            runs_ok["main"] += 1

        # memory runs: T22 evidence only, never semantic observations
        for i in MEMORY_RUNS:
            tag = f"memory_run{i}"
            n_ok_before, n_before = sum(x["pass"] for x in checks), len(checks)
            try:
                rows = c.load_jsonl(d / f"{tag}.jsonl")
            except Exception as exc:
                check(f"{role}:{tag}:readable", False, exc)
                continue
            h = rows[0] if rows else None
            header_ok(tag, h)
            m = rows[1:]
            check(f"{role}:{tag}:memory_record", len(m) == 1 and m[0].get("kind") == "memory" and m[0].get("run_index") == i
                  and isinstance(m[0].get("peak_rss_bytes"), int) and not isinstance(m[0].get("peak_rss_bytes"), bool)
                  and m[0]["peak_rss_bytes"] > 0, f"{len(m)} rows")
            if isinstance(h, dict):
                audits_ok(tag, h)
            if sum(x["pass"] for x in checks) - n_ok_before == len(checks) - n_before:
                runs_ok["memory"] += 1

    for name in MAIN_KINDS:
        s, t = aligned.get("S_star", {}).get(name), aligned.get("T_star", {}).get(name)
        check(f"alignment:{name}:ids_order_labels", s is not None and t is not None and s[0] == t[0],
              {"S_star": len(s[0]) if s else None, "T_star": len(t[0]) if t else None})
        check(f"alignment:{name}:schema", s is not None and t is not None and s[1] == t[1] and len(s[1]) == 1, "")
    for k, vals in identity.items():
        check(f"single_{k}_across_runs", len(vals) == 1 and None not in vals, sorted(map(str, vals)))
    h_obs = next(iter(identity["head"])) if len(identity["head"]) == 1 else None
    h_gate, anc, changed = lineage(h_obs) if h_obs else (None, False, None)
    check("gate_head_descends_from_observation_head", bool(h_obs) and anc, {"H_observation": h_obs, "H_gate": h_gate})
    check("only_d097_changes_since_observation_head", changed is not None and changed <= D097_ALLOWED_CHANGES,
          sorted(changed - D097_ALLOWED_CHANGES) if changed is not None else "git diff failed")

    failed = [x["check"] for x in checks if not x["pass"]]
    return {"program_id": "H-DOM22", "artifact": "H_DOM22_OBSERVATION_GATE", "decision": "D097",
            "verdict": READY if not failed else BLOCK, "H_observation": h_obs, "H_gate": h_gate,
            "runtime_ledger_script_hash_during_runs": ledger_script_sha_during_runs,
            "runtime_ledger_script_hash_at_gate": ledger_sha_at_gate,
            "summary": {"main_exports_valid": f"{runs_ok['main']}/2", "memory_exports_valid": f"{runs_ok['memory']}/6",
                        "runs_valid": f"{runs_ok['main'] + runs_ok['memory']}/8",
                        "unexpected_artifacts": len(files - exp) + len(dirs - (set(ROLES) | {f"{r}/seed_{SEED}" for r in ROLES}))},
            "n_checks": len(checks), "n_passed": len(checks) - len(failed), "failed": failed, "checks": checks}


def main():
    out = evaluate(c.H_DOM22_DIR / "observations", c.load_json(c.CHAMPIONS_PATH), c.load_json(c.CODE_MANIFEST_PATH),
                   c.SRSM_V3 / "h_dom22_export_observations.py", c.CBS_ROOT, c.SRSM_V3 / "h_dom22_launch_export.py",
                   ledger_script_path=c.H_DOM22_DIR / "build_runtime_ledger.py")
    with open(c.SRSM_V3 / "H_DOM22_OBSERVATION_GATE.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print(f"observation gate: {out['verdict']} ({out['n_passed']}/{out['n_checks']})", *out["failed"], sep="\n  ")
    return 0 if out["verdict"] == READY else 1


if __name__ == "__main__":
    sys.exit(main())
