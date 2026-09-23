# SRSM COBOL→Java Independent Verification Trial — VAULT-CBS Phase 1

**Status: BLOCKED (at SRSM checkpoint / training — not at environment or data)**
**Run date (UTC): 2026-09-23**

This report covers Phases -1 through 22 only, per the execution instructions'
scope for the first Claude Code run. **No COBOL→Java translation has been
attempted or claimed in this trial.** This report exists to establish the
protected trial environment, the ground-truth Oracle, the honest SRSM
capability audit, and the zero-silent-omission source manifest that all
future translation work in this trial must be measured against.

---

## 1. Repository Protection

| Item | Value |
|---|---|
| Original repository (Windows) | `C:\Project\SRSMv2` |
| Original repository (Git Bash / POSIX) | `/c/Project/SRSMv2` |
| Original repository git status | **NOT a git repository** (no `.git`) |
| Original repository file count | 250 |
| Original repository size | 1.4 GB |
| Trial repository (Windows) | `C:\Project\SRSMv2_COBOL_JAVA_TRIAL` |
| Trial repository (Git Bash / POSIX) | `/c/Project/SRSMv2_COBOL_JAVA_TRIAL` |
| Copy method | `cp -a` (rsync not available in this environment; WSL/`wsl.exe` was avoided for the copy itself due to a known `$VAR`-scrubbing pitfall — Git Bash's native `/c/` mount was used instead) |
| Copy verification | file count 250=250, size 1.4G=1.4G — **PASS** |
| Trial repository git | Freshly initialized in the trial copy only (original had no git history to preserve). Baseline commit `5e79ff948487d20210238fbcc37c0c07a964f4d2` on `master`, all work done on branch `experiment/cobol-java-vault-cbs`. |
| Post-run contamination check | Original file count (250), size (1.4G), git status (still not a repo), and both input archive SHA256 hashes are **all unchanged**. **Verdict: NO_CONTAMINATION.** |

Guard files `TRIAL_REPOSITORY.txt` and `ORIGINAL_REPOSITORY_DO_NOT_TOUCH.txt`
were placed at the trial repository root.

## 2. Input Assets

| File | SHA256 |
|---|---|
| `cobol-banking-system-main.zip` | `4ab2380da12bc9b0e27b5073720b07ef4f72f46f48e0b2cb1fc54103edad20bd` |
| `gnucobol-3.2_win.7z` | `2d2aacf80cbff1c5328d7896b31e27c5a760c38a863d4474aba37be9a6f0884f` |

Both copied read-only into `00_inputs/` before extraction; the `Downloads`
originals were never modified (hashes re-verified identical at the end of
the run).

**Deviation from instructions (user-approved):** `gnucobol-3.2_win.7z`
contains only the GnuCOBOL **3.2 Windows source distribution** (Visual
Studio 2005–2022 project files, `configure`/`Makefile.am`) — no prebuilt
`cobc.exe`. Building it would have required setting up an MSVC/MinGW +
flex/bison toolchain. The user was asked and chose instead to install
GnuCOBOL via `sudo apt install gnucobol` inside their pre-existing WSL
Ubuntu 24.04 distribution, giving **GnuCOBOL 3.1.2.0** — close to but not
identical to the requested 3.2. This is recorded as a known deviation, not
hidden.

## 3. VAULT-CBS Inventory

| Metric | Value |
|---|---|
| Total files in archive | 79 |
| COBOL files (`.cob`/`.cbl`/`.cpy`) | 73 |
| `src/` programs | 24 (6,388 LOC) |
| `tests/` suites | 31 (25,356 LOC measured vs 25,512 claimed in README — 156-line delta, unexplained, recorded as OPEN) |
| `copybooks/` | 18 (711 LOC — matches README exactly) |
| **Total COBOL LOC** | **32,455** |

Full listing: `02_inventory/cobol_files.txt`, per-file LOC:
`02_inventory/cobol_loc.txt`.

## 4. GnuCOBOL Environment

- Requested: GnuCOBOL 3.2 (Windows, from user-provided archive) — **BASELINE_ENVIRONMENT_BLOCKED** initially, because the archive has no prebuilt binary.
- User decision: install via WSL Ubuntu 24.04's `apt` package `gnucobol3`.
- Actually used: **GnuCOBOL 3.1.2.0**, invoked from the trial repository's copy of VAULT-CBS via `/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/...` inside WSL.
- Full `cobc --version` output: `03_oracle/gnucobol_version.txt`.

## 5. Original COBOL Test Oracle (Phase 16) — established via `make test`

```
Suites run:     30
Compile errors: 0
Total failures: 0
========================================
ALL TESTS PASSED
```

- **612 / 612 tests passed** (verified by summing every suite's
  `RESULTS: NNN/NNN PASSED` line — matches README's claim exactly).
- Wall clock: **11.37s** (`time make test`).
- Full transcript: `03_oracle/test_run_stdout.log`.
- Exit code: `03_oracle/test_run_exitcode.txt` = `EXITCODE=0`.

**This 612/612 pass, not any Claude Code judgment, is the authoritative
behavioral Oracle that any future generated Java must be checked against.**

**Known limitation found (not a VAULT-CBS bug, not modified):** the
Makefile's generic `all` target (`cobc -x -free ...` per `src/*.cob`) fails
for 23 of the 24 `src/` modules with `error: executable program requested
but PROCEDURE/ENTRY has USING clause`, because those modules are
`CALL`-able subroutines, not standalone programs, and need `-m` rather than
`-x` compilation. Only `src/hello.cob` (the sole module without a
`PROCEDURE DIVISION USING` clause) builds under `make all`. The README only
documents `make test` as the supported build path, which is unaffected and
passed cleanly. The original `Makefile` and all COBOL source were **not
modified** to "fix" this (absolute principle #4).

## 6. SRSM Capability Audit (Phase 17) — the most important finding

Audited directly from the trial repository's own source, **not assumed**:

- **Architecture**: SRSM v2.0 — Renewal Event Kernel attention (O(kN)),
  K41 Kolmogorov positional scaling bias, Leray-Hopf energy projection,
  regularity monitor (Q, τ). Standard **Softmax is present** in the
  attention pipeline (see README architecture diagram) — **SRSM is NOT
  softmax-free**, contrary to any assumption that might be made from the
  "O(kN)" framing.
- **`tiny` config preset** (the one all found checkpoints use):
  `d_model=256, n_layers=4, n_heads=4, d_ff=1024, renewal_k=32` (dataclass
  default). Docstring claims "~5M parameters" — **NOT independently
  verified**, because `torch` is not installed in this Python environment
  and checkpoints could not be loaded. Recorded as OPEN, not asserted as
  fact.
- **Tokenizer**: `SimpleTokenizer` (`tokenizer_utils.py`) — a plain
  character-level tokenizer built from whatever text is handed to it. It
  has no COBOL/Java awareness of its own; it is only as good as what it is
  trained on.
- **Checkpoints found**: **29**, all named `*_needle_step<N>.pt`, split
  between `robust_srsm_tiny_needle` and `robust_transformer_tiny_needle`
  (i.e., an SRSM-vs-Transformer-baseline comparison on a synthetic
  needle-in-haystack retrieval benchmark).
- **Exhaustive search for "cobol" / "java" (case-insensitive)** across every
  filename and every `.py` file in the trial repository (outside the
  `experiments/` directory this trial itself created) returned **zero
  hits**.

> **VERDICT: `SRSM_TRANSLATION_NOT_YET_TRAINED`**
>
> No SRSM checkpoint in this repository has ever seen a single line of
> COBOL or Java. Per instructions section 18, this is stated explicitly
> rather than silently assumed, and per section 19/33, no Java produced by
> Claude Code in a future step may ever be recorded as "SRSM output"
> without a matching checkpoint/provenance record proving otherwise.

## 7. SRSM Translation Provenance Schema (Phase 19, established for future use)

Every future Java generation in this trial must carry a record of this
shape (SRSM first pass):

```json
{
  "generator": "SRSM",
  "checkpoint": "checkpoint_XXXX.pt",
  "source": "REGDCHK0.cob",
  "seed": 1,
  "generation_parameters": {"temperature": 0.0, "top_k": null},
  "timestamp": "2026-XX-XXTXX:XX:XXZ",
  "output_sha256": "..."
}
```

And separately, any Claude Code repair:

```json
{
  "repair_agent": "Claude Code",
  "repaired_source_sha256": "<sha256 of the SRSM output before repair>",
  "repair_count": 3,
  "repair_notes": "..."
}
```

These two records are **never merged into one "success" claim** — per
section 33, `SRSM_FIRST_PASS`, `SRSM_PLUS_AUTO_REPAIR`, and `MANUAL_REPAIR`
are always tallied separately.

## 8. Source Manifest & Silent Omission Accounting (Phases 20–21)

Built mechanically (regex-based structural scan, not semantic
interpretation) by `11_tools/build_source_manifest.py` over all 73 COBOL
files:

| Construct | Count | Construct | Count |
|---|---:|---|---:|
| PROGRAM-ID | 55 | GO TO | 97 |
| SECTION | 80 | READ | 51 |
| PARAGRAPH | 843 | WRITE | 22 |
| COPY | 103 | REWRITE | 14 |
| CALL | 723 | OPEN | 39 |
| PERFORM | 987 | CLOSE | 21 |
| PERFORM...THRU | 22 | PIC | 1,519 |
| IF | 1,361 | COMP | 11 |
| EVALUATE | 82 | COMP-3 | 0 |
| REDEFINES | 4 | OCCURS | 5 |
| OCCURS DEPENDING ON | 0 | 88-level | 2 (undercount — see limitation below) |

**Total Source IDs assigned: 6,041** (`SRC-00000001` … `SRC-00006041`).

Manifest limitation, disclosed rather than hidden: the 88-level detector
only matches a level number at the start of a line and likely undercounts
condition-names that are indented differently or continued across lines.
This is a tooling limitation, not a claim about VAULT-CBS's actual
88-level usage.

**Silent Omission accounting:**

```
TOTAL                 = 6,041
TRANSLATED             = 0
OPEN                    = 6,041   (reason on every one: SRSM_TRANSLATION_NOT_YET_TRAINED)
IGNORED_WITH_REASON    = 0
SILENTLY_OMITTED       = 0
```

`6,041 = 0 + 6,041 + 0 + 0` — **the formula holds. SILENTLY_OMITTED = 0.**

Files: `02_inventory/source_manifest.jsonl`, `.csv`,
`02_inventory/dependency_graph.json`, `10_reports/source_coverage.csv`,
`10_reports/open_items.csv`, `10_reports/semantic_differences.csv`
(placeholder — no Java exists yet to diff).

## 9. First Program Selection (Phase 22)

Two candidates were selected for different purposes, not one:

- **SRSM Bootstrap Step A pair** (instructions §26): **`hello.cob`** (6
  LOC) — `DISPLAY` + `STOP RUN`, zero `COPY`/`CALL`/file-I/O, the only
  module in the whole codebase without a `PROCEDURE DIVISION USING`
  clause. This is the right minimal pair to test whether SRSM can even
  memorize one COBOL→Java translation before anything larger is attempted.
- **First real VAULT-CBS module** (instructions §22 criteria): **`REGDCHK0.cob`**
  (96 LOC, Regulation D transfer-limit check) — 2 `COPY` deps
  (`CPYCONST`, `CPYACCT`), 0 `CALL` deps, 0 file I/O, and a pure linear
  `IF`/`GOBACK` chain (no `PERFORM`, no `EVALUATE`, no loops). This is the
  smallest real business-logic module meeting every selection criterion.
  `AUDTLOG0.cob` (91 LOC) was considered and rejected for this slot only
  because it adds `EVALUATE`/`PERFORM`/`ON SIZE ERROR` control-flow
  complexity that `REGDCHK0` avoids.

Neither has been translated. This is a selection for future work, not a
completed step.

## 10. Repair Accounting (Phase 33 framing, pre-registered)

```
SRSM_FIRST_PASS        = 0
SRSM_PLUS_AUTO_REPAIR  = 0
MANUAL_REPAIR (Claude)  = 0
```

All zero because nothing has been translated — not because anything was
hidden.

## 11. Known Limitations / Open Items of This Run

1. `torch` is not installed in the Python environment used for this trial;
   SRSM parameter count and checkpoint internals were **not** empirically
   verified — only what is derivable from `config_presets.py` source and
   checkpoint **filenames** was used.
2. GnuCOBOL 3.1.2.0 was used instead of the user-provided 3.2 source
   archive (see §4) — a user-approved deviation, not a silent substitution.
3. `tests/` LOC measured at 25,356 vs README's claimed 25,512 (0.6% delta)
   — not investigated further.
4. `make all` (generic target) fails for 23/24 `src/` modules for the
   structural reason given in §5 — the officially-documented `make test`
   path is unaffected and fully passed.
5. Peak RAM was not measured for this run (only `time`'s wall-clock was
   captured for `make test`: 11.37s real).

## 12. Exact Reproduction Commands

```bash
# From Git Bash, repo root = /c/Project/SRSMv2_COBOL_JAVA_TRIAL
cd experiments/cobol_java_vault_cbs
python 11_tools/build_source_manifest.py
python 11_tools/build_coverage_reports.py

# Oracle (from WSL Ubuntu, GnuCOBOL 3.1.2 via apt):
wsl -d Ubuntu -e bash -lc "cd /mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/01_cobol_original/cobol-banking-system-main && make test"
```

## 13. Final Verdict

```
READY_FOR_FIRST_SRSM_COBOL_TO_JAVA_TRANSLATION : NO
BLOCKED : YES
BLOCKED_AT : SRSM checkpoint / training (Bootstrap Step A of section 26 has not been run)
```

Everything upstream of that point — repository protection, copy
verification, GnuCOBOL environment, the 612/612 Original-COBOL Oracle, the
honest SRSM capability audit, the 6,041-entry zero-silent-omission Source
Manifest, and the first-program selection — is complete and reproducible
from the commands in §12.

---
*Generated during this trial run. Claude Code performed all inventory,
manifest-building, environment setup coordination, and report-writing in
this document; it did not generate, repair, or claim any COBOL→Java
translation output, because none was attempted.*
