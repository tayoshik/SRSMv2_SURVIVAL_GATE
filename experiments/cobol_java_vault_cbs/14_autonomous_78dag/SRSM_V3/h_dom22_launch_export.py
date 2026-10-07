#!/usr/bin/env python3
"""D094 launcher: run the FROZEN h_dom22_export_observations.py unchanged with
isolated import provenance (WSL torch venv).

Usage (inside WSL):
  python h_dom22_launch_export.py --role S_star [--memory-run N]
All arguments are passed through to the exporter unchanged.
"""
from __future__ import annotations

import hashlib
import json
import os
import runpy
import sys
from datetime import datetime, timezone
from pathlib import Path

SRSM_V3 = Path(__file__).resolve().parent
ISO_ROOT = SRSM_V3.parents[3]
PRIMARY_ROOT = "/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL"
GIT_DIR = "/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/.git/worktrees/SRSMv2_COBOL_JAVA_DOE3R_FROZEN"
VENV_MARKER = "/venv_bootstrap"
EXPORTER = SRSM_V3 / "h_dom22_export_observations.py"
MANIFEST = SRSM_V3 / "H_DOM22_CODE_MANIFEST.json"


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rewrite(p) -> str:
    s = str(p)
    if (s == PRIMARY_ROOT or s.startswith(PRIMARY_ROOT + "/")) and VENV_MARKER not in s:
        return str(ISO_ROOT) + s[len(PRIMARY_ROOT):]
    return s


class RewritingPath(list):
    def insert(self, i, p):
        super().insert(i, rewrite(p))

    def append(self, p):
        super().append(rewrite(p))

    def extend(self, ps):
        super().extend(rewrite(p) for p in ps)


def bind_imports():
    sys.path = RewritingPath(rewrite(p) for p in sys.path)
    for p in (str(ISO_ROOT / "experiments/cobol_java_vault_cbs/11_tools"), str(ISO_ROOT), str(SRSM_V3)):
        sys.path.insert(0, p)


def audit_modules(modules=None):
    """Return (loaded_project_modules, forbidden_tree_modules)."""
    modules = sys.modules if modules is None else modules
    loaded, forbidden = [], []
    for name, mod in sorted(modules.items()):
        f = getattr(mod, "__file__", None)
        if not f:
            continue
        path = os.path.realpath(f)
        if "SRSMv2_COBOL_JAVA" not in path or VENV_MARKER in path:
            continue
        rec = {"module": name, "path": path, "sha256": sha256_file(path) if os.path.isfile(path) else None}
        loaded.append(rec)
        if path == PRIMARY_ROOT or path.startswith(PRIMARY_ROOT + "/") or not path.startswith(str(ISO_ROOT) + "/"):
            forbidden.append(rec)
    return loaded, forbidden


def obs_dir_for(argv):
    role = argv[argv.index("--role") + 1]
    seed = argv[argv.index("--seed") + 1] if "--seed" in argv else "20260927"
    return SRSM_V3 / "H_DOM22" / "observations" / role / f"seed_{seed}"


def main():
    args = sys.argv[1:]
    os.environ["GIT_DIR"] = GIT_DIR
    os.environ["GIT_WORK_TREE"] = str(ISO_ROOT)
    manifest = json.load(open(MANIFEST, encoding="utf-8"))
    exporter_sha = sha256_file(EXPORTER)
    if exporter_sha != manifest["files"]["h_dom22_export_observations.py"]:
        print("STOP: frozen exporter hash differs from the code manifest", file=sys.stderr)
        return 3
    bind_imports()
    sys.argv = [str(EXPORTER), *args]
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    code = 0
    try:
        runpy.run_path(str(EXPORTER), run_name="__main__")
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
        if not isinstance(e.code, int) and e.code is not None:
            print(str(e.code), file=sys.stderr)
    loaded, forbidden = audit_modules()
    import subprocess
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
    import torch
    record = {"artifact": "H_DOM22_IMPORT_PROVENANCE_RUN", "args": args, "started": started,
              "finished": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "worktree": str(ISO_ROOT), "git_dir": GIT_DIR, "head": head, "branch": branch,
              "exporter_sha256": exporter_sha, "launcher_sha256": sha256_file(Path(__file__)),
              "exporter_exit_code": code,
              "runtime": {"python": sys.version.split()[0], "torch": torch.__version__,
                          "torch_threads": torch.get_num_threads(), "cpu_count": os.cpu_count(),
                          "platform": os.uname().release if hasattr(os, "uname") else None},
              "loaded_project_modules": loaded, "forbidden_tree_modules": forbidden,
              "status": "PASS" if not forbidden else "IMPORT_PROVENANCE_VIOLATION"}
    out_dir = obs_dir_for(args)
    tag = f"memory_run{args[args.index('--memory-run') + 1]}" if "--memory-run" in args else "main"
    if out_dir.exists():
        with open(out_dir / f"provenance_{tag}.json", "w", encoding="utf-8", newline="\n") as f:
            json.dump(record, f, indent=2)
    if forbidden:
        if out_dir.exists():
            out_dir.rename(out_dir.with_name(out_dir.name + ".INVALID"))
        print(f"IMPORT_PROVENANCE_VIOLATION: {[m['path'] for m in forbidden]}", file=sys.stderr)
        return 4
    print(f"launcher: exporter exit {code}; provenance PASS ({len(loaded)} project modules)")
    return code


if __name__ == "__main__":
    sys.exit(main())
