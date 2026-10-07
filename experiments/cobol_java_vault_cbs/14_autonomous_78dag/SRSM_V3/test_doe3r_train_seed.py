#!/usr/bin/env python3
"""D098 tests for doe3r_frozen_runner --train-seed (WSL torch venv). No training is run."""
import json
import unittest

import doe3r_frozen_runner as R

LIB = R.isolated_imports()
CHAMPS = json.load(open(R.SRSM_V3 / "H_DOM22_CHAMPIONS.json", encoding="utf-8"))
VOCAB = 97


class TrainSeed(unittest.TestCase):
    def test_default_provenance_and_paths_unchanged(self):
        p = R.provenance("X", "d", "s", "v", "c", "a")
        self.assertEqual(set(p), {"cell_id", "dataset_sha256", "split_sha256", "tokenizer_sha256", "config_sha256",
                                  "architecture_sha256", "seed", "training_budget", "optimizer"})
        self.assertEqual(p["seed"], 20260927)
        self.assertEqual(R.output_dirs(), (R.CKPT_ROOT, R.RUN_DIR))

    def test_confirmation_provenance_and_paths(self):
        p = R.provenance("X", "d", "s", "v", "c", "a", 20260928)
        self.assertEqual((p["seed"], p["data_seed"], p["decision"]), (20260928, 20260927, "D098"))
        ck, run = R.output_dirs(20260929)
        self.assertEqual(ck, R.CKPT_ROOT / "confirmation" / "seed_20260929")
        self.assertEqual(run, R.RUN_DIR / "confirmation" / "seed_20260929")

    def test_same_config_and_architecture_as_champions_at_every_seed(self):
        for role in ("S_star", "T_star"):
            ent = CHAMPS[role]
            for seed in (20260927, 20260928, 20260929):
                _, cfg, arch, n = R.build(LIB, ent["engine"], ent["renewal_k"], VOCAB, seed)
                self.assertEqual((cfg, arch, n), (ent["config_sha256"], ent["architecture_sha256"],
                                                  ent["parameter_count"]), (role, seed))

    def test_seed_changes_only_initial_weights(self):
        torch = LIB["torch"]
        ent = CHAMPS["T_star"]
        a = R.build(LIB, ent["engine"], ent["renewal_k"], VOCAB, 20260927)[0].state_dict()
        a2 = R.build(LIB, ent["engine"], ent["renewal_k"], VOCAB, 20260927)[0].state_dict()
        b = R.build(LIB, ent["engine"], ent["renewal_k"], VOCAB, 20260928)[0].state_dict()
        self.assertTrue(all(torch.equal(a[k], a2[k]) for k in a))
        self.assertTrue(any(not torch.equal(a[k], b[k]) for k in a))

    def test_data_seed_fixed(self):
        self.assertEqual(R.SEED, 20260927)


if __name__ == "__main__":
    unittest.main(verbosity=2)
