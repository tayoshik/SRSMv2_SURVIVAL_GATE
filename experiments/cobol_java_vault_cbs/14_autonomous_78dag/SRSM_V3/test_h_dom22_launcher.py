#!/usr/bin/env python3
"""D094 launcher tests (run in the WSL torch venv). No model is evaluated."""
import subprocess
import sys
import types
import unittest
from pathlib import Path

import h_dom22_launch_export as L

PY = sys.executable
SNIPPET_IMPORTS = ("import n29_doe3r_screening, n29_safe01_model, n29_safe01_train, n29_safe01_eval, "
                   "tokenizer_utils, config_presets, h_dom22_common, check_h_dom22_readiness")


def run_snippet(bind: bool):
    code = (
        "import sys, json\n"
        f"sys.path.insert(0, {str(L.SRSM_V3)!r})\n"
        "import h_dom22_launch_export as L\n"
        + ("L.bind_imports()\n" if bind else
           f"sys.path.insert(0, {str(L.ISO_ROOT / 'experiments/cobol_java_vault_cbs/11_tools')!r})\n")
        + SNIPPET_IMPORTS + "\n"
        "loaded, forbidden = L.audit_modules()\n"
        "print(json.dumps({'loaded': [m['path'] for m in loaded], 'forbidden': [m['path'] for m in forbidden]}))\n")
    out = subprocess.run([PY, "-c", code], capture_output=True, text=True, check=True)
    import json
    return json.loads(out.stdout.strip().splitlines()[-1])


class Rewrite(unittest.TestCase):
    def test_primary_root_rewritten(self):
        self.assertEqual(L.rewrite(L.PRIMARY_ROOT), str(L.ISO_ROOT))
        self.assertEqual(L.rewrite(L.PRIMARY_ROOT + "/experiments/x"), str(L.ISO_ROOT) + "/experiments/x")

    def test_venv_and_unrelated_untouched(self):
        v = L.PRIMARY_ROOT + "/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/lib/python3.12/site-packages"
        self.assertEqual(L.rewrite(v), v)
        self.assertEqual(L.rewrite("/usr/lib/python3.12"), "/usr/lib/python3.12")
        self.assertEqual(L.rewrite(L.PRIMARY_ROOT + "_OTHER"), L.PRIMARY_ROOT + "_OTHER")


class Audit(unittest.TestCase):
    def fake(self, path):
        m = types.ModuleType("fake")
        m.__file__ = path
        return m

    def test_primary_module_is_forbidden(self):
        mods = {"x": self.fake(str(L.SRSM_V3 / "h_dom22_common.py")),
                "y": self.fake(L.PRIMARY_ROOT + "/config_presets.py")}
        loaded, forbidden = L.audit_modules(mods)
        self.assertEqual([m["module"] for m in forbidden], ["y"])

    def test_foreign_srsm_tree_is_forbidden(self):
        mods = {"z": self.fake("/mnt/c/Project/SRSMv2_COBOL_JAVA_OTHER/a.py")}
        _, forbidden = L.audit_modules(mods)
        self.assertEqual(len(forbidden), 1)


class Integration(unittest.TestCase):
    def test_without_binding_primary_tree_leaks(self):
        r = run_snippet(bind=False)
        self.assertTrue(any(p.startswith(L.PRIMARY_ROOT + "/") for p in r["forbidden"]),
                        "control: unbound imports were expected to reach the primary tree")

    def test_with_binding_all_project_modules_isolated(self):
        r = run_snippet(bind=True)
        self.assertEqual(r["forbidden"], [])
        self.assertTrue(any(p.endswith("/config_presets.py") for p in r["loaded"]))
        self.assertTrue(all(p.startswith(str(L.ISO_ROOT) + "/") for p in r["loaded"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
