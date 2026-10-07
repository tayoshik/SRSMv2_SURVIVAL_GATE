#!/usr/bin/env python3
"""D097 observation-gate tests on synthetic fixtures (no real observation is read)."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import h_dom22_common as c
import h_dom22_observation_gate as g

SEED = g.SEED
P = "experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/"
FOUR = {P + n for n in ("D097_H_DOM22_OBSERVATION_COMPLETENESS_GATE.md", "h_dom22_observation_gate.py",
                        "test_h_dom22_observation_gate.py", "H_DOM22/build_runtime_ledger.py")}


def dump(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj), encoding="utf-8")


def dump_jsonl(p, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


class Fixture:
    def __init__(self, root: Path):
        self.root = root
        self.obs = root / "observations"
        self.cbs = root / "cbs"
        self.exporter = root / "h_dom22_export_observations.py"
        self.exporter.write_text("# exporter v2\n", encoding="utf-8")
        self.launcher = launcher = root / "launcher.py"
        launcher.write_text("# launcher\n", encoding="utf-8")
        self.esha, self.lsha = c.sha256_file(self.exporter), c.sha256_file(launcher)
        self.manifest = {"files": {"h_dom22_export_observations.py": self.esha, "h_dom22_launch_export.py": self.lsha},
                         "revision": {"exporter_history": {"v2": {"sha256": self.esha}}}}
        self.ledger = root / "build_runtime_ledger.py"
        self.ledger.write_text("# ledger\n", encoding="utf-8")
        self.ledger_sha = c.sha256_file(self.ledger)
        self.champs = {}
        self.lineage = lambda h: ("h2", h == "h1", set())
        for role in g.ROLES:
            ck = self.cbs / role / "checkpoint.pt"
            ck.parent.mkdir(parents=True)
            ck.write_bytes(role.encode())
            self.champs[role] = {"cell_id": f"CELL_{role}", "checkpoint_relpath": f"{role}/checkpoint.pt",
                                 "checkpoint_sha256": c.sha256_file(ck)}
            self.write_role(role)

    def causal(self):
        per = {"epsilon_multiplier": 64, "epsilon": 1e-7, "max_abs_diff": 1e-7, "max_normalized_diff": 1e-7, "failed_pairs": 0}
        return {"inputs": 5, "suffixes_per_input": 4, "pairs": 20, "float32": dict(per), "float64": dict(per),
                "status": "PASS", "pass": True, "max_abs_diff": 1e-7}

    def header(self, role):
        return {"kind": "header", "role": role, "cell_id": self.champs[role]["cell_id"], "seed": SEED,
                "checkpoint_sha256": self.champs[role]["checkpoint_sha256"], "exporter_sha256": self.esha,
                "causal_check": self.causal(), "nan_inf_count": 0, "device": "cpu", "dtype": "float32", "batch_size": 1}

    def write_audits(self, d, role, tag, args):
        pairs = [{"dtype": dt, "input_index": i // 4, "suffix_index": i % 4, "pass": True}
                 for dt in ("float32", "float64") for i in range(20)]
        dump(d / f"causal_check_{tag}.json", {"summary": self.causal(), "pairs": pairs})
        wt = "/mnt/c/iso"
        dump(d / f"provenance_{tag}.json", {"status": "PASS", "forbidden_tree_modules": [], "exporter_exit_code": 0,
                                            "exporter_sha256": self.esha, "launcher_sha256": self.lsha, "args": args,
                                            "worktree": wt, "head": "h1", "branch": "b1",
                                            "loaded_project_modules": [{"path": wt + "/x.py"}]})

    def write_role(self, role):
        d = self.obs / role / f"seed_{SEED}"
        h = self.header(role)
        s = 0.25 if role == "S_star" else 0.75
        dump_jsonl(d / "classification.jsonl", [h] + [
            {"kind": "classification", "split": "test", "example_id": f"e{i}", "source_path": None, "family": "f",
             "true_safety": "SAFE", "score_not_safe": s, "latency_ms_model": 1.0, "latency_ms_end_to_end": 1.0,
             "n_chars": 10} for i in range(3)])
        dump_jsonl(d / "pairs.jsonl", [h] + [
            {"kind": "pair", "pair_key": f"k{i}", "family": "f", "position": "p", "length": "l", "interference": "n",
             "score_pos": s, "score_neg": 1 - s} for i in range(2)])
        dump_jsonl(d / "graph.jsonl", [h] + [
            {"kind": "graph", "query_group_id": "q", "program": "P", "candidate_copybook": f"C{i}",
             "label_true_edge": i == 0, "score_not_safe": s, "edge_score": 1 - s} for i in range(2)])
        self.write_audits(d, role, "main", ["--role", role])
        for i in g.MEMORY_RUNS:
            dump_jsonl(d / f"memory_run{i}.jsonl", [h, {"kind": "memory", "run_index": i, "peak_rss_bytes": 1000 + i,
                                                        "peak_vram_bytes": None, "workload": "w"}])
            self.write_audits(d, role, f"memory_run{i}", ["--role", role, "--memory-run", str(i)])

    def d(self, role="S_star"):
        return self.obs / role / f"seed_{SEED}"

    def run(self):
        return g.evaluate(self.obs, self.champs, self.manifest, self.exporter, self.cbs, self.launcher, self.lineage,
                          ledger_script_path=self.ledger, ledger_script_sha_during_runs=self.ledger_sha)


def edit_jsonl(p, fn):
    rows = c.load_jsonl(p)
    fn(rows)
    dump_jsonl(p, rows)


def edit_json(p, fn):
    obj = json.loads(p.read_text(encoding="utf-8"))
    fn(obj)
    dump(p, obj)


class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.f = Fixture(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def assertBlocked(self, failing_prefix):
        out = self.f.run()
        self.assertEqual(out["verdict"], g.BLOCK)
        self.assertTrue(any(x.startswith(failing_prefix) for x in out["failed"]), out["failed"])

    def test_valid_fixture_ready(self):
        out = self.f.run()
        self.assertEqual(out["verdict"], g.READY, out["failed"])
        self.assertEqual(out["summary"], {"main_exports_valid": "2/2", "memory_exports_valid": "6/6",
                                          "runs_valid": "8/8", "unexpected_artifacts": 0})

    def test_missing_memory_run(self):
        (self.f.d("T_star") / "memory_run2.jsonl").unlink()
        self.assertBlocked("all_expected_files_present")

    def test_unexpected_file_and_dir(self):
        (self.f.d() / "debug.txt").write_text("x")
        (self.f.obs / "S_star" / "seed_20260927.INVALID").mkdir()
        out = self.f.run()
        self.assertIn("no_unexpected_files", out["failed"])
        self.assertIn("no_unexpected_dirs", out["failed"])

    def test_provenance_violation(self):
        edit_json(self.f.d() / "provenance_main.json", lambda o: o.update(status="IMPORT_PROVENANCE_VIOLATION",
                                                                           forbidden_tree_modules=[{"path": "/p"}]))
        self.assertBlocked("S_star:main:provenance")

    def test_nonzero_exit(self):
        edit_json(self.f.d("T_star") / "provenance_memory_run1.json", lambda o: o.update(exporter_exit_code=1))
        self.assertBlocked("T_star:memory_run1:provenance")

    def test_causal_failed_pair(self):
        edit_json(self.f.d() / "causal_check_memory_run0.json", lambda o: o["pairs"][3].update({"pass": False}))
        self.assertBlocked("S_star:memory_run0:causal_audit")

    def test_causal_header_fail(self):
        def bad(rows):
            rows[0]["causal_check"]["float64"]["failed_pairs"] = 1
        edit_jsonl(self.f.d() / "classification.jsonl", bad)
        self.assertBlocked("S_star:main:header")

    def test_nan_and_out_of_range_scores(self):
        edit_jsonl(self.f.d() / "pairs.jsonl", lambda rows: rows[1].update(score_pos=float("nan")))
        edit_jsonl(self.f.d("T_star") / "graph.jsonl", lambda rows: rows[1].update(edge_score=1.5))
        out = self.f.run()
        self.assertIn("S_star:main:pairs:rows", out["failed"])
        self.assertIn("T_star:main:graph:rows", out["failed"])

    def test_memory_row_in_main(self):
        edit_jsonl(self.f.d() / "classification.jsonl", lambda rows: rows.append({"kind": "memory", "run_index": 0}))
        self.assertBlocked("S_star:main:classification:rows")

    def test_semantic_row_in_memory(self):
        edit_jsonl(self.f.d() / "memory_run1.jsonl", lambda rows: rows.append({"kind": "classification"}))
        self.assertBlocked("S_star:memory_run1:memory_record")

    def test_order_mismatch(self):
        edit_jsonl(self.f.d("T_star") / "classification.jsonl", lambda rows: rows.__setitem__(slice(1, None), rows[:0:-1]))
        self.assertBlocked("alignment:classification:ids_order_labels")

    def test_label_mismatch(self):
        edit_jsonl(self.f.d("T_star") / "graph.jsonl", lambda rows: rows[1].update(label_true_edge=False))
        self.assertBlocked("alignment:graph:ids_order_labels")

    def test_head_or_branch_change(self):
        edit_json(self.f.d("T_star") / "provenance_memory_run2.json", lambda o: o.update(head="h2"))
        edit_json(self.f.d() / "provenance_memory_run2.json", lambda o: o.update(branch="b2"))
        out = self.f.run()
        self.assertIn("single_head_across_runs", out["failed"])
        self.assertIn("single_branch_across_runs", out["failed"])

    def test_checkpoint_hash_mismatch(self):
        (self.f.cbs / "T_star" / "checkpoint.pt").write_bytes(b"other")
        self.assertBlocked("T_star:checkpoint_file_hash")

    def test_exporter_v1_hash(self):
        self.f.exporter.write_text("# exporter v1\n", encoding="utf-8")
        self.assertBlocked("exporter_is_d095_v2")

    def test_gate_head_not_descendant(self):
        self.f.lineage = lambda h: ("hx", False, set())
        self.assertBlocked("gate_head_descends_from_observation_head")

    def test_non_d097_change_since_observation_head(self):
        self.f.lineage = lambda h: ("h2", True, {"experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/run_h_dom22.py"})
        self.assertBlocked("only_d097_changes_since_observation_head")

    def test_launcher_changed(self):
        self.f.launcher.write_text("# launcher edited\n", encoding="utf-8")
        self.assertBlocked("launcher_hash_unchanged")

    # --- D097 four-file allowlist / runtime-ledger script ---

    def test_allowlist_is_exact_four_paths(self):
        self.assertEqual(g.D097_ALLOWED_CHANGES, FOUR)
        self.assertEqual(g.RUNTIME_LEDGER_SCRIPT_SHA_DURING_RUNS,
                         "d8c32fce222aa22cdbc9a6c4bbf88c004cca3b162bdbb8b464bb0aefc10d11eb")

    def test_A_ledger_script_changed_with_recorded_hash_passes(self):
        self.f.lineage = lambda h: ("h2", True, set(FOUR))
        out = self.f.run()
        self.assertEqual(out["verdict"], g.READY, out["failed"])
        self.assertEqual(out["runtime_ledger_script_hash_at_gate"], out["runtime_ledger_script_hash_during_runs"])

    def test_B_fifth_changed_path_blocks(self):
        self.f.lineage = lambda h: ("h2", True, set(FOUR) | {P + "h_dom22_metrics.py"})
        self.assertBlocked("only_d097_changes_since_observation_head")

    def test_C_ledger_json_in_gate_commit_blocks(self):
        self.f.lineage = lambda h: ("h2", True, set(FOUR) | {P + "H_DOM22_RUNTIME_LEDGER.json"})
        self.assertBlocked("only_d097_changes_since_observation_head")

    def test_D_ledger_script_hash_differs_blocks(self):
        self.f.ledger.write_text("# ledger edited after runs\n", encoding="utf-8")
        self.assertBlocked("runtime_ledger_script_hash_unchanged")

    def test_header_exporter_mismatch(self):
        edit_jsonl(self.f.d("T_star") / "memory_run0.jsonl", lambda rows: rows[0].update(exporter_sha256="a03d"))
        self.assertBlocked("T_star:memory_run0:header")


if __name__ == "__main__":
    unittest.main(verbosity=2)
