# Bootstrap Step B0 — Causality Audit and Repair

**Run date (UTC): 2026-09-23**
**Evidence branch (Step A, untouched): `experiment/cobol-java-vault-cbs` @ `c99c3619e83f08cd5eedd2c80e09860bdfa509b4`**
**Repair branch (this report): `experiment/cobol-java-vault-cbs-causal-fix`**
**Original repository (`C:\Project\SRSMv2`) untouched — verified before and after.**

```
BOOTSTRAP STEP B0

Legacy causal leak:
CONFIRMED (two independent defects, not one)

First divergence component:
Defect 1 — regularity_monitor.py::_tail_energy_fft (legacy_global): block0_Q
Defect 2 — leray_hopf.py::LerayHopfProjector.forward excess-mass term: logits
           (only visible AFTER defect 1 was fixed — see §3)

Causal repair:
Both defects fixed on this branch only (regularity_monitor.py, leray_hopf.py,
attention.py). Neither model.py nor config.py was touched. Original repo
untouched.

Prefix invariance:
PASS (100/100, max difference across every captured component = 0.0)

Test cases:
100 (50 synthetic random-vocab across lengths 16/32/64/128/256 x 10, plus
50 using the real Step A hello.cob prefix with random future continuations)

Max future-dependent difference:
0.0 (exact, single-threaded deterministic execution)

Step A causal regression (fresh random init, new checkpoints, same gate
as original Step A):
seed1 = PASS (loss=0.007069, target_acc=100%, free-gen exact match=PASS,
              javac=PASS, execute=PASS, semantic_equivalence=PASS, repair=0)
seed2 = PASS (loss=0.006426, target_acc=100%, free-gen exact match=PASS,
              javac=PASS, execute=PASS, semantic_equivalence=PASS, repair=0)
seed3 = PASS (loss=0.007038, target_acc=100%, free-gen exact match=PASS,
              javac=PASS, execute=PASS, semantic_equivalence=PASS, repair=0)

Gate:
A-CAUSAL-ROBUST-PASS
```

---

## 1. Why B0 was necessary

Step A (`experiment/cobol-java-vault-cbs`) reached A-ROBUST-PASS, but its
own report flagged an unresolved audit concern: `regularity_monitor.py`'s
tail-energy FFT appeared to use whole-sequence information. Step A's
`laminar_fraction=1.0` throughout training meant the renewal mask
degenerated to "attend to everything causal," which could have hidden a
real defect rather than proving its absence. B0 exists to settle that with
evidence, not assumption, before any further training investment.

## 2. Evidence preserved, not overwritten

The Step A branch and its commit `c99c3619e83f08cd5eedd2c80e09860bdfa509b4`
were left untouched; all repair work happened on a new branch,
`experiment/cobol-java-vault-cbs-causal-fix`, created from that exact
commit. The original `C:\Project\SRSMv2` repository was re-verified
unchanged (file count, size, git status) both before this work started and
is re-verified again at the end of this report (§7).

`renewal_k` correction (recorded, not silently reconciled): the
`SRSMConfig` dataclass default is `32` (`config.py`); the `tiny` preset
actually used by every experiment overrides it to `16`
(`config_presets.py`). Both are independently re-confirmed here by
executing `print(config.renewal_k)` against the live code — not
guessed — matching the earlier Step A report's own correction.

## 3. Defect 1 — non-causal FFT in the Regularity Monitor

**Confirmed by the Prefix Invariance Test** (see §5) run against the
unmodified code: **100/100 cases failed**, with the earliest-diverging
captured component being `block0_Q` — the very first layer's regularity
score already differed when only future (post-prefix) tokens were changed.
A Transformer control run through the identical test harness passed
100/100 with `max_diff=0.0`, proving the defect is SRSM-specific and not a
test-harness artifact.

**Root cause**: `_tail_energy_fft()` ran `torch.fft.rfft` over the *entire*
sequence, collapsed the high-frequency tail to one scalar per batch, and
broadcast that identical scalar to every position via `.expand(B, T)`. So
`Q(i)` — and therefore `is_laminar(i)`, which decides which positions are
eligible "renewal events" for attention — depended on tokens at positions
`> i` for every `i`, including the very first token.

**Fix**: `RegularityMonitor` gained an `fft_mode` parameter, default
`"causal_reference"`. The new `_tail_energy_fft_causal_reference` computes,
independently for every position `t`, an FFT over only
`hidden_states[:, :t+1, :]`. The original method is preserved verbatim as
`_tail_energy_fft_legacy_global`, selectable only for regression testing.
Per instructions §10, correctness was prioritized over speed: this is an
O(T) individual-FFT reference implementation, not an optimized streaming
one. `model.py` and `config.py` were **not** touched — the new default
parameter value alone changes behavior for every future model
instantiation.

## 4. Defect 2 — uniform excess-mass redistribution in Leray-Hopf, found *after* fixing defect 1

After applying the defect-1 fix alone and re-running the Prefix Invariance
Test, every captured `block{i}_Q` value matched exactly — but **20/100
cases still failed, now first diverging only at `logits`**, not at any
regularity component. This is exactly the scenario instructions §8/§9 warn
against resolving by assumption: a second, independent leak existed
downstream of the regularity/renewal subsystem entirely.

Two false leads were ruled out with direct evidence before accepting this
as real: (a) multi-threaded floating-point non-determinism — ruled out by
confirming `torch.fft.rfft` on a bit-identical input gives an exact `0.0`
difference under `torch.set_num_threads(1)`, and re-running the full test
under that setting with the same ~20-failure result; (b) short-sequence FFT
numerical noise — inconsistent with the pattern (all 20 failures
concentrated exactly at `T=16` and `T=32`, `0` at `T=64/128/256` and `0` on
all 50 real-data cases, with magnitudes ~1e-4–3e-4, far above float32
FFT rounding noise at those sizes).

**Root cause**: in `LerayHopfProjector.forward`, the peak-redistribution
step `x_projected = x_projected + (excess / T)` added the redistributed
excess mass **uniformly across all `T` key columns** — including columns
the renewal/causal mask had already disallowed and softmax had already
driven to ~0. This silently reintroduces a small nonzero attention weight
on disallowed (e.g. future) positions, leaking their **value vectors**
directly into the attention output for any row whose peak exceeded the
`(1 - eta)` threshold — a defect entirely independent of the renewal
mask's event selection, so fixing defect 1 alone could never have hidden
or fixed it.

**Fix**: `LerayHopfProjector.forward` gained an optional `valid_mask`
parameter. When provided, both the initial row-normalization and the
excess-mass redistribution are restricted to valid (mask=True) positions
only; invalid positions are forced to exactly `0`, never `clamp_min`.
`SRSMAttention._apply_renewal` (`attention.py`) now also returns the
boolean renewal mask it already computed (previously discarded after
building the masked scores), and `forward()` passes it through
`_apply_leray_hopf` into the projector. Omitting `valid_mask` preserves the
original formula, for backward-compatible/standalone use outside the SRSM
attention pipeline (e.g. `leray_hopf.py`'s own `__main__` example).

## 5. Prefix Invariance Test — method and full results

Tool: `experiments/cobol_java_vault_cbs/11_tools/test_srsm_causality.py`.
For two sequences `A = prefix + future_A` and `B = prefix + future_B`
sharing an identical prefix, the test compares, at position
`t = len(prefix) - 1`: the token+position embedding, every block's
regularity `Q` score, and the final logits, between the two forward passes
(`model.eval()`, dropout off, `torch.set_num_threads(1)` for bit-exact
determinism). Tolerance `1e-5`; both fixes together achieved exact `0.0`.

100 cases per run: synthetic random-vocab sequences at lengths
`{16, 32, 64, 128, 256}` x 10 cases each (50), plus 50 cases using the real
Step A `hello.cob` prefix (`<COBOL>...</COBOL><JAVA>\n`) with random future
continuations.

| Run | Passed | Failed | Max logit diff | Max any-component diff | First divergence |
|---|---:|---:|---:|---:|---|
| SRSM, `legacy_global` (before any fix) | 0 | 100 | 0.000341 | 0.000604 | `block0_Q` |
| SRSM, `causal_reference` (defect 1 fixed only) | 80 | 20 | 0.000341 | 0.000341 | `logits` |
| SRSM, `causal_reference` (both fixes) | **100** | **0** | **0.0** | **0.0** | none |
| SRSM, `legacy_global` (both fixes, regression check) | 0 | 100 | 0.0 | 0.000604 | `block0_Q` |
| Transformer control | 100 | 0 | 0.0 | 0.0 | none |

The `legacy_global` regression check (last-but-one row) confirms the test
harness itself was not accidentally weakened by the leray_hopf fix — it
still correctly detects the (deliberately still-present, when that mode is
explicitly selected) FFT leak. The Transformer control row confirms
`SRSM_CAUSALITY_DEFECT_CONFIRMED` is SRSM-specific: the exact same harness
against an architecturally-causal model (explicit triangular mask) finds
nothing to fix.

Full per-case JSON: `09_logs/bootstrap_step_b0/causality_test_{srsm_legacy_global,srsm_causal_reference,transformer_na}.json`.
Aggregate: `10_reports/bootstrap_step_b0_results.json`.

## 6. Step A causal regression (B0-4)

Re-ran Step A's exact gate (per `11_tools/bootstrap_step_a_hello.py`,
unchanged) with fresh random initialization and new checkpoints — no
checkpoint from the pre-fix Step A run was reused — on this branch's
causal-fixed model:

| Seed | Steps | Final loss | Teacher-forced acc | Free-gen exact match | javac | execute | Semantic equiv. | Repair |
|---|---:|---:|---:|---|---|---|---|---:|
| 1 | 100 | 0.007069 | 100.000% | PASS | PASS | PASS | PASS | 0 |
| 2 | 50 | 0.006426 | 100.000% | PASS | PASS | PASS | PASS | 0 |
| 3 | 50 | 0.007038 | 100.000% | PASS | PASS | PASS | PASS | 0 |

3/3 seeds fully passed every original Step A gate criterion with zero
Claude Code repair. **Gate: A-CAUSAL-ROBUST-PASS.**

Result/checkpoint files: `10_reports/bootstrap_step_a_srsm_seed{1,2,3}.json`,
`12_checkpoints/bootstrap_step_a/srsm_seed{1,2,3}/checkpoint.pt` — these
paths are shared with the original Step A run by design (same script, same
output convention); on this branch they now hold the **post-fix** rerun
results. The pre-fix Step A results remain intact and unambiguous on the
`experiment/cobol-java-vault-cbs` branch's own commit history, which this
branch never touches.

Transformer control was not re-run in B0-4: no code path it uses was
modified, and its Prefix Invariance result (§5) already confirms it was
never affected.

## 7. Original repository re-verification

```
C:\Project\SRSMv2
git status --short  -> fatal: not a git repository (unchanged: still NO_GIT)
file count           -> 250 (unchanged)
size                  -> 1.4G (unchanged)
```

**Verdict: NO_CONTAMINATION.**

## 8. Gate and next action

```
B0 CAUSALITY AUDIT           = PASS (2 defects found and fixed)
CAUSAL PREFIX INVARIANCE     = PASS (100/100, exact 0.0)
STEP A RE-RUN                = A-CAUSAL-ROBUST-PASS (3/3 seeds)
```

All three Step B entry conditions (instructions §16) are met. Step B
(compositional hold-out generalization trial) is authorized to begin on
this branch. `REGDCHK0.cob` remains out of scope until Step B concludes.

## Reproduction

```bash
wsl -d Ubuntu -e bash -lc "cd /mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools && \
  ./venv_bootstrap/bin/python test_srsm_causality.py --model srsm --fft_mode legacy_global --seed 1 && \
  ./venv_bootstrap/bin/python test_srsm_causality.py --model srsm --fft_mode causal_reference --seed 1 && \
  ./venv_bootstrap/bin/python test_srsm_causality.py --model transformer --seed 1"
```
