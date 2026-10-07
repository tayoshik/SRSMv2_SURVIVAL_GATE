#!/usr/bin/env python3
"""D093 repository_scope gate tests (cases A-F).

A/B/C read the real directories only (git rev-parse / merge-base / file
existence; nothing is written there). D/E/F build throw-away repositories in
a temporary directory.
"""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import check_h_dom22_readiness as rd

CANONICAL = Path(r"C:\Project\SRSMv2_COBOL_JAVA_TRIAL")
ISOLATED = Path(r"C:\Project\SRSMv2_COBOL_JAVA_DOE3R_FROZEN")
ORIGINAL = Path(r"C:\Project\SRSMv2")
GIT_ID = ["-c", "user.name=h-dom22-test", "-c", "user.email=h-dom22-test@invalid", "-c", "core.autocrlf=false"]


def git(cwd, *args):
    subprocess.run(["git", *GIT_ID, "-C", str(cwd), *args], check=True, capture_output=True)


def plant_markers(root: Path):
    for rel in rd.PROJECT_MARKERS + (rd.SRSM_V3_REL + "/H_DOM22_PREREG.json",):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}\n", encoding="utf-8")


class RepositoryScope(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="hdom22_scope_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_A_canonical_trial_repository_passes(self):
        if not CANONICAL.exists():
            self.skipTest("canonical trial repository not present")
        ok, d = rd.repository_scope(CANONICAL)
        self.assertTrue(ok, d)
        self.assertTrue(d["head"])

    def test_B_isolated_worktree_passes(self):
        if not ISOLATED.exists():
            self.skipTest("isolated worktree not present")
        ok, d = rd.repository_scope(ISOLATED)
        self.assertTrue(ok, d)
        self.assertIn("srsmv2_cobol_java_trial/.git", rd._norm_path(d["git_common_dir"]))

    def test_C_original_repository_fails(self):
        ok, d = rd.repository_scope(ORIGINAL)
        self.assertFalse(ok)

    def test_C2_forbidden_path_is_detected_even_as_git_repo(self):
        self.assertTrue(rd._within(r"C:\Project\SRSMv2", rd.FORBIDDEN_REPO_PATH))
        self.assertTrue(rd._within("/mnt/c/Project/SRSMv2/x", rd.FORBIDDEN_REPO_PATH))
        self.assertFalse(rd._within(r"C:\Project\SRSMv2_COBOL_JAVA_TRIAL", rd.FORBIDDEN_REPO_PATH))

    def test_D_unrelated_git_repository_fails(self):
        repo = self.tmp / "unrelated"
        repo.mkdir()
        git(repo, "init", "-q")
        (repo / "README").write_text("x\n")
        git(repo, "add", "README")
        git(repo, "commit", "-q", "-m", "unrelated")
        ok, d = rd.repository_scope(repo)
        self.assertFalse(ok)
        self.assertTrue(any("lineage" in r for r in d["reasons"]))

    def test_E_copied_markers_without_git_fails(self):
        copy = self.tmp / "SRSMv2_COBOL_JAVA_TRIAL"   # even with the canonical name
        copy.mkdir()
        plant_markers(copy)
        ok, d = rd.repository_scope(copy)
        self.assertFalse(ok)
        self.assertIn("not inside a git work tree", d["reasons"])

    def test_F_foreign_lineage_repo_and_worktree_fail(self):
        repo = self.tmp / "SRSMv2_COBOL_JAVA_TRIAL"   # name spoofing must not help
        repo.mkdir()
        git(repo, "init", "-q")
        plant_markers(repo)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "markers but foreign lineage")
        ok, d = rd.repository_scope(repo)
        self.assertFalse(ok)
        self.assertTrue(any("lineage" in r for r in d["reasons"]))
        wt = self.tmp / "foreign_worktree"
        git(repo, "worktree", "add", "-q", str(wt))
        ok2, d2 = rd.repository_scope(wt)
        self.assertFalse(ok2)
        self.assertTrue(any("lineage" in r for r in d2["reasons"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
