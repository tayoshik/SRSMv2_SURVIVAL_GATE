#!/usr/bin/env python3
"""D098 confirmation-gate tests on synthetic fixtures (no real observation is read)."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import h_dom22_common as c
import h_dom22_confirmation_gate as cg
import test_h_dom22_observation_gate as tg

RUNTIME = {"python": "3.12.3", "torch": "2.14.0+cpu", "torch_threads": 1, "cpu_count": 24, "platform": "wsl2"}


class ConfFixture(tg.Fixture):
    def __init__(self, root):
        super().__init__(root)
        for role in cg.ROLES:  # Phase-1 provenance gains the runtime reference
            for tag in ["main"] + [f"memory_run{i}" for i in cg.MEMORY_RUNS]:
                tg.edit_json(self.obs / role / f"seed_{cg.PRIMARY}" / f"provenance_{tag}.json",
                             lambda o: o.update(runtime=dict(RUNTIME)))
            self.champs[role].update(engine=f"E_{role}", renewal_k=16, config_sha256=f"cfg_{role}",
                                     architecture_sha256=f"arch_{role}", parameter_count=100,
                                     training_corpus_sha256="corpus", split_sha256="split")
        self.champs["replications"] = {r: {} for r in cg.ROLES}
        self.training = {}
        for seed in cg.SEEDS:
            for role in cg.ROLES:
                self.write_conf(seed, role)
        self.state = lambda h: ("hc", h == "hc", set(), True, {})

    def write_conf(self, seed, role):
        rel = f"confirmation/seed_{seed}/{role}/checkpoint.pt"
        ck = self.cbs / rel
        ck.parent.mkdir(parents=True, exist_ok=True)
        ck.write_bytes(f"{role}{seed}".encode())
        prim = self.champs[role]
        rep = {k: prim[k] for k in cg.IDENTITY_KEYS}
        rep.update(seed=seed, checkpoint_relpath=rel, checkpoint_sha256=c.sha256_file(ck))
        self.champs["replications"][role][str(seed)] = rep
        self.training[(seed, role)] = {
            "status": "COMPLETE", "nonfinite_losses": 0, "cell_id": prim["cell_id"], "resumed_from_checkpoint": False,
            "checkpoint": {"sha256": rep["checkpoint_sha256"]},
            "provenance": {"seed": seed, "data_seed": cg.PRIMARY, "decision": "D098",
                           "dataset_sha256": "corpus", "split_sha256": "split", "config_sha256": prim["config_sha256"],
                           "architecture_sha256": prim["architecture_sha256"], "training_budget": {"epochs": 5}}}
        d = self.obs / role / f"seed_{seed}"
        h = self.header(role)
        h.update(seed=seed, checkpoint_sha256=rep["checkpoint_sha256"])
        src = self.obs / role / f"seed_{cg.PRIMARY}"
        for name in ("classification", "pairs", "graph"):
            rows = c.load_jsonl(src / f"{name}.jsonl")
            tg.dump_jsonl(d / f"{name}.jsonl", [h] + rows[1:])
        self.audits(d, "main", ["--role", role, "--seed", str(seed)])
        for i in cg.MEMORY_RUNS:
            tg.dump_jsonl(d / f"memory_run{i}.jsonl", [h, {"kind": "memory", "run_index": i, "peak_rss_bytes": 5 + i,
                                                           "peak_vram_bytes": None, "workload": "w"}])
            self.audits(d, f"memory_run{i}", ["--role", role, "--seed", str(seed), "--memory-run", str(i)])

    def audits(self, d, tag, args):
        self.write_audits(d, None, tag, args)
        tg.edit_json(d / f"provenance_{tag}.json", lambda o: o.update(runtime=dict(RUNTIME), head="hc"))

    def d(self, seed=20260928, role="S_star"):
        return self.obs / role / f"seed_{seed}"

    def run(self):
        return cg.evaluate(self.obs, self.champs, self.manifest, self.exporter, self.launcher, self.cbs,
                           self.training, self.state)


class ConfirmationGate(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.f = ConfFixture(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def assertBlocked(self, prefix):
        out = self.f.run()
        self.assertEqual(out["verdict"], cg.BLOCK)
        self.assertTrue(any(x.startswith(prefix) for x in out["failed"]), out["failed"])

    def test_valid_fixture_ready(self):
        out = self.f.run()
        self.assertEqual(out["verdict"], cg.READY, out["failed"])
        self.assertEqual(out["summary"], {"confirmation_runs_valid": "16/16", "unexpected_artifacts": 0})

    def test_seeds_are_preregistered(self):
        self.assertEqual(cg.SEEDS, tuple(c.load_json(c.THRESHOLDS_PATH)["statistics"]["confirmation_seeds"][1:]))

    def test_missing_memory_run(self):
        (self.f.d(20260929, "T_star") / "memory_run1.jsonl").unlink()
        self.assertBlocked("all_expected_files_present")

    def test_unexpected_file(self):
        (self.f.d() / "notes.txt").write_text("x")
        self.assertBlocked("no_unexpected_files")

    def test_extra_seed_dir(self):
        (self.f.obs / "S_star" / "seed_20260930").mkdir()
        self.assertBlocked("no_unexpected_dirs")

    def test_replication_different_config(self):
        self.f.champs["replications"]["T_star"]["20260928"]["config_sha256"] = "other"
        self.assertBlocked("seed_20260928:T_star:replication_is_frozen_cell")

    def test_replication_different_cell(self):
        self.f.champs["replications"]["S_star"]["20260929"]["cell_id"] = "SRSM_FIXED_SOFTMAX_k32"
        self.assertBlocked("seed_20260929:S_star:replication_is_frozen_cell")

    def test_checkpoint_hash_mismatch(self):
        (self.f.cbs / "confirmation/seed_20260928/S_star/checkpoint.pt").write_bytes(b"x")
        self.assertBlocked("seed_20260928:S_star:checkpoint_file_hash")

    def test_training_nonfinite(self):
        self.f.training[(20260929, "T_star")]["nonfinite_losses"] = 1
        self.assertBlocked("seed_20260929:T_star:training_provenance")

    def test_training_seed_mismatch(self):
        self.f.training[(20260928, "S_star")]["provenance"]["seed"] = 20260927
        self.assertBlocked("seed_20260928:S_star:training_provenance")

    def test_data_seed_changed(self):
        self.f.training[(20260928, "T_star")]["provenance"]["data_seed"] = 20260928
        self.assertBlocked("seed_20260928:T_star:training_provenance")

    def test_training_missing(self):
        self.f.training[(20260929, "S_star")] = None
        self.assertBlocked("seed_20260929:S_star:training_provenance")

    def test_runtime_differs(self):
        tg.edit_json(self.f.d(20260929, "T_star") / "provenance_memory_run2.json",
                     lambda o: o["runtime"].update(torch="2.15.0+cpu"))
        self.assertBlocked("seed_20260929:T_star:memory_run2:runtime_equivalent_to_phase1")

    def test_causal_failure(self):
        tg.edit_json(self.f.d() / "causal_check_main.json", lambda o: o["pairs"][0].update({"pass": False}))
        self.assertBlocked("seed_20260928:S_star:main:causal_audit")

    def test_provenance_violation(self):
        tg.edit_json(self.f.d(20260929) / "provenance_memory_run0.json",
                     lambda o: o.update(status="IMPORT_PROVENANCE_VIOLATION"))
        self.assertBlocked("seed_20260929:S_star:memory_run0:provenance")

    def test_nan_score(self):
        tg.edit_jsonl(self.f.d(20260929, "T_star") / "classification.jsonl",
                      lambda rows: rows[1].update(score_not_safe=float("nan")))
        self.assertBlocked("seed_20260929:T_star:main:classification:rows")

    def test_header_seed_wrong(self):
        tg.edit_jsonl(self.f.d() / "pairs.jsonl", lambda rows: rows[0].update(seed=20260927))
        self.assertBlocked("seed_20260928:S_star:main:pairs:header_identical")

    def test_alignment_differs_from_phase1(self):
        for role in cg.ROLES:
            tg.edit_jsonl(self.f.d(20260928, role) / "graph.jsonl", lambda rows: rows[1].update(candidate_copybook="X"))
        self.assertBlocked("seed_20260928:alignment:graph")

    def test_head_differs_across_runs(self):
        tg.edit_json(self.f.d(20260929, "T_star") / "provenance_main.json", lambda o: o.update(head="hx"))
        self.assertBlocked("single_head_across_confirmation_runs")

    def test_code_changed_since_observations(self):
        self.f.state = lambda h: ("hd", True, {"x/run_h_dom22.py"}, True, {})
        self.assertBlocked("no_code_change_since_confirmation_observations")

    def test_phase1_changed(self):
        self.f.state = lambda h: ("hc", True, set(), False, {"H_DOM22_PHASE1_RESULTS.json": "differs from H5"})
        self.assertBlocked("phase1_observations_and_snapshots_unchanged")


if __name__ == "__main__":
    unittest.main(verbosity=2)
