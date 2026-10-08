#!/usr/bin/env python3
"""D098 replication-registration tests (synthetic training results; no checkpoint is read)."""
import copy
import unittest

import h_dom22_common as c
import h_dom22_register_replications as rr

PRIM = c.load_json(c.CHAMPIONS_PATH)["T_star"]
SEED = 20260928
GOOD = {"status": "COMPLETE", "cell_id": PRIM["cell_id"], "nonfinite_losses": 0, "parameter_count": PRIM["parameter_count"],
        "resumed_from_checkpoint": False,
        "checkpoint": {"path": f"12_checkpoints/doe3r/confirmation/seed_{SEED}/{PRIM['cell_id']}/checkpoint.pt", "sha256": "abc"},
        "provenance": {"seed": SEED, "data_seed": 20260927, "dataset_sha256": PRIM["training_corpus_sha256"],
                       "split_sha256": PRIM["split_sha256"], "config_sha256": PRIM["config_sha256"],
                       "architecture_sha256": PRIM["architecture_sha256"], "training_budget": {"epochs": 5}}}


class Register(unittest.TestCase):
    def test_good_result_registers_frozen_cell_without_validation_metrics(self):
        e = rr.entry(PRIM, GOOD, SEED, "abc")
        self.assertEqual((e["cell_id"], e["config_sha256"], e["seed"], e["checkpoint_sha256"]),
                         (PRIM["cell_id"], PRIM["config_sha256"], SEED, "abc"))
        self.assertNotIn("validation_metrics_used", e)
        self.assertNotIn("validation", e)
        self.assertEqual(e["dataset_attestation"], "HASH_BOUND (provenance embedded in checkpoint)")

    def test_each_mismatch_refuses(self):
        mutations = [("status", lambda r: r.update(status="RUNNING")),
                     ("cell", lambda r: r.update(cell_id="SRSM_FIXED_SOFTMAX_k32")),
                     ("nonfinite", lambda r: r.update(nonfinite_losses=2)),
                     ("seed", lambda r: r["provenance"].update(seed=20260929)),
                     ("data_seed", lambda r: r["provenance"].update(data_seed=SEED)),
                     ("dataset", lambda r: r["provenance"].update(dataset_sha256="x")),
                     ("config", lambda r: r["provenance"].update(config_sha256="x")),
                     ("epochs", lambda r: r["provenance"]["training_budget"].update(epochs=4)),
                     ("ckpt_sha", lambda r: r["checkpoint"].update(sha256="zzz")),
                     ("ckpt_path", lambda r: r["checkpoint"].update(path="12_checkpoints/doe3r/X/checkpoint.pt"))]
        for name, mut in mutations:
            bad = copy.deepcopy(GOOD)
            mut(bad)
            with self.assertRaises(SystemExit, msg=name):
                rr.entry(PRIM, bad, SEED, "abc")


if __name__ == "__main__":
    unittest.main(verbosity=2)
