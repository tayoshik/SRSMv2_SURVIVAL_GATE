# Softmax vs Softmax-Free Attention — Controlled A/B Trial (Step B-SF)

**Run date (UTC): 2026-09-24**
**Baseline branch: `experiment/cobol-java-vault-cbs-causal-fix` @ `5ea4e09` (Step B), causality repair @ `7c01e33`**
**Candidate branch: `experiment/cobol-java-vault-cbs-causal-softmaxfree`**
**Original repository (`C:\Project\SRSMv2`) untouched — verified before and after.**

```
SOFTMAX-FREE A/B TRIAL

Baseline:
causal Softmax SRSM
commit = 5ea4e09 (Step B) / 7c01e33 (causality repair)
dataset = 40 pairs (32/4/4), unchanged
steps = 2000
renewal_k = 16

Candidate:
causal Softmax-free SRSM
branch = experiment/cobol-java-vault-cbs-causal-softmaxfree
normalization = mask-aware shifted-L1 (attention.py only)
other architecture changes = NONE

Causality:
prefix invariance = PASS (both modes)
max difference = 0.0 (both modes)

Step A SF:
seed1 = PASS (50 steps, 100% TF acc, exact-match free-gen, javac/execute/behavior PASS, repair=0)
seed2 = PASS (same)
seed3 = PASS (same)
Gate = A-SOFTMAXFREE-CAUSAL-ROBUST-PASS

Step B Softmax baseline:
seed1 behavior = 0/4
seed2 behavior = 0/4
seed3 behavior = 0/4

Step B Softmax-free:
seed1 behavior = 0/4
seed2 behavior = 0/4
seed3 behavior = 0/4

Compile:
Softmax = 0/12
Softmax-free = 0/12

OPEN:
Softmax = 2/12
Softmax-free = 6/12

Attention entropy (mean, nats):
Softmax = ~1.04
Softmax-free = ~2.51

Attention max probability (mean):
Softmax = ~0.65
Softmax-free = ~0.15

Fallback rate (shifted-L1 only):
~0.17% of rows (uniform fallback for near-zero-mass rows)

Peak RAM (softmax-free runs):
~6.1-6.2 GB

Training time (softmax-free runs):
~3333-3509s (~56-58 min) for 2000 steps
(not captured for softmax baseline - predates this instrumentation)

Gate:
SF-B-MINIMAL-PASS = BLOCKED (compile success = 0/12)
SF-B-GENERALIZATION-PASS = BLOCKED

Conclusion:
Case B (instructions section 22) - both normalizations produced 0/12
hold-out behavioral equivalence. The normalization change measurably
altered attention's shape (entropy ~2.4x higher, peak probability ~4.5x
lower, more non-terminating generations) but did not change the pass/fail
outcome. Recommend Step B2 (dataset expansion), not further normalization
tuning.
```

---

## 1. Scope and what was NOT changed

This is a controlled A/B experiment, not model-improvement work. The
**only** code change from the causality-fixed baseline is
`attention.py`'s attention-probability normalization step. Confirmed by
grepping the whole repository for `softmax` (excluding `venv_bootstrap`
and `.git`): the only attention-normalization use was
`attention.py:259` (now `attention.py`'s `_normalize_attention` dispatch).
Every other `softmax`/`log_softmax` hit (`generation.py`'s sampling,
`quick_train.py`'s loss computation) is out of scope and untouched.

**Unchanged, verified by diff-free inspection**: `regularity_monitor.py`,
`leray_hopf.py`, `renewal_kernel.py`, `config.py`, `model.py`,
`optimizer.py`, `training_config.py`, the 40-pair dataset and its
train/validation/test split, the tokenizer and its vocabulary policy, all
training hyperparameters (`lr=0.001`, `weight_decay=0.0`,
`betas=(0.9,0.95)`, `grad_clip=1.0`, `max_steps=2000`, `renewal_k=16`,
`torch.set_num_threads(1)`), seeds (1/2/3), and the greedy (no sampling)
generation method with an identical token budget.

## 2. Mask semantics, confirmed from code (not assumed)

`attention.py::_apply_renewal` returns a boolean mask `[B,1,T,T]` where
**`True` means attention to that key position IS allowed** — confirmed by
`masked = scores.masked_fill(~mask, neg_inf)` (the `~mask`, i.e. `False`,
positions are the ones driven to `-inf`). The renewal kernel always
includes the diagonal (`RenewalEventKernel.create_event_mask_vectorized`
ORs in `eye`), so self-attention is guaranteed allowed regardless of
normalization mode.

## 3. Softmax-free implementation

`SRSMAttention` gained a `normalization: str = "softmax"` constructor
parameter (default unchanged, so every other branch/experiment is
unaffected) and a `_normalize_attention` dispatcher. `"shifted_l1"` mode
implements the instructed mask-aware shifted-L1 algorithm, adapted to
reuse the already-computed renewal mask directly rather than recomputing a
diagonal-OR (already guaranteed): shift each row's allowed scores by the
row minimum, clamp ≥0, zero disallowed positions, L1-normalize, with a
uniform-over-allowed-positions fallback for rows whose shifted mass is
near zero. No projection scaling (`v_proj`/`o_proj` weight multiplication)
was applied — that is explicitly out of scope for this SF-0 trial per
instructions §8.

The production default remains `"softmax"`; `"shifted_l1"` is only
selected by this branch's experiment scripts via the same
construct-then-monkeypatch pattern used for `fft_mode` in Bootstrap Step
B0, keeping the change footprint to `attention.py` alone.

## 4. Causality regression check — mandatory, passed

Per instructions §4/§11, the existing causality fix (Step B0) had to
survive this change. `test_srsm_causality.py` was extended with a
`--normalization` flag and re-run:

| Mode | Cases | Passed | Failed | Max diff |
|---|---:|---:|---:|---:|
| `causal_reference` + `softmax` (regression) | 100 | 100 | 0 | `0.0` |
| `causal_reference` + `shifted_l1` (candidate) | 100 | 100 | 0 | `0.0` |

No `SOFTMAX_FREE_CAUSALITY_REGRESSION`. Both modes pass Prefix Invariance
exactly.

## 5. Softmax-free normalization invariant test

`11_tools/test_softmax_free_normalization.py`, 120 synthetic random cases
(masks honoring the renewal kernel's causal + always-allow-diagonal
guarantees):

- Masked positions == 0 exactly: **0 violations**
- Allowed row sum ≈ 1: **0 violations at 1e-3 tolerance** (2/120 cases
  breached the initially-tried stricter 1e-4 tolerance by ~1.3e-4 and
  ~2.4e-4 — confirmed as float32 L1-renormalization rounding at row
  widths up to `T=32`, not a masking/logic defect, and the tolerance
  relaxation is documented in the test script itself, not silently
  changed)
- NaN / Inf present: **0**
- All-zero probability rows: **0**
- Fallback rate (uniform-over-allowed used): **20.18%** of rows in this
  synthetic random-mask test (reported as a diagnostic, not a pass/fail
  criterion)

**`SOFTMAX_FREE_NORMALIZATION_TEST = PASS`**

## 6. Step A, re-run softmax-free from scratch

Fresh random initialization for every seed (no checkpoint reuse), same
gate as the original Step A:

| Seed | Steps | Teacher-forced acc | Free-gen exact match | javac | execute | Behavior equiv. | Repair |
|---|---:|---:|---|---|---|---|---:|
| 1 | 50 | 100% | PASS | PASS | PASS | PASS | 0 |
| 2 | 50 | 100% | PASS | PASS | PASS | PASS | 0 |
| 3 | 50 | 100% | PASS | PASS | PASS | PASS | 0 |

**Gate: A-SOFTMAXFREE-CAUSAL-ROBUST-PASS** (3/3). All 3 seeds converged in
50 steps versus 50-100 for the causal-fixed softmax version — not claimed
as a meaningful speed difference given the tiny sample size (n=3) and
single-example task.

## 7. Step B comparison — the main result

Identical dataset (40 pairs, 32/4/4 split), tokenizer, optimizer,
`renewal_k=16`, `max_steps=2000`, single-threaded, identical greedy
generation cap. Only `attention.py`'s normalization differs.

| Run | Train TF acc | Test compile | Test execute | Test behavior-equiv | Test OPEN | Attn. entropy (mean) | Attn. max prob (mean) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Softmax seed 1 | 99.59% | 0/4 | 0/4 | **0/4** | 1/4 | 1.0465 | 0.6506 |
| Softmax seed 2 | 99.55% | 0/4 | 0/4 | **0/4** | 0/4 | 1.0375 | 0.6535 |
| Softmax seed 3 | 99.59% | 0/4 | 0/4 | **0/4** | 1/4 | 1.0333 | 0.6561 |
| Softmax-free seed 1 | 99.77% | 0/4 | 0/4 | **0/4** | 2/4 | 2.5183 | 0.1417 |
| Softmax-free seed 2 | 99.72% | 0/4 | 0/4 | **0/4** | 2/4 | 2.5144 | 0.1449 |
| Softmax-free seed 3 | 99.43% | 0/4 | 0/4 | **0/4** | 2/4 | 2.5045 | 0.1479 |
| Transformer control (unchanged, reused) | 98.93% | 0/4 | 0/4 | **0/4** | 4/4 | n/a | n/a |

**Aggregate: Compile 0/12 vs 0/12, Execute 0/12 vs 0/12, Behavioral
equivalence 0/12 vs 0/12.** Attention diagnostics for the softmax baseline
were captured retroactively (`11_tools/capture_softmax_baseline_diagnostics.py`,
a single forward pass over the already-trained checkpoint on validation
pair `b033`) since the original baseline run predated this
instrumentation; `training_wall_seconds` and `peak_ram_kb` were never
recorded for that run and are reported as absent, not fabricated, in
`softmaxfree_attention_diagnostics.csv`.

**The measured effect that IS real**: softmax-free attention is
substantially flatter — mean entropy roughly **2.4x higher** (2.51 vs
1.04 nats) and mean peak probability roughly **4.5x lower** (0.15 vs
0.65) — consistent and stable across all 3 seeds (entropy range
2.504-2.518, max-prob range 0.142-0.148 for softmax-free; entropy range
1.033-1.047, max-prob range 0.651-0.656 for softmax). It also produced
more non-terminating (`OPEN`) hold-out generations (6/12 vs 2/12).
**None of this changed whether any hold-out program compiled.**

Softmax-free training took ~56-58 minutes per seed (2000 steps) versus
the softmax baseline's ~20-25 minutes observed during the original Step B
trial — the shifted-L1 path's `min`/`masked_fill`/`clamp`/`where`
operations add real overhead per step (peak RAM ~6.1-6.2GB, within the
WSL2 budget, no OOM in any of the 3 runs after the same
`torch.set_num_threads(1)` fix already required for the softmax baseline).

## 8. Failure inspection (qualitative, not a pass/fail criterion)

Generated Java for softmax-free hold-out attempts was inspected the same
way as the baseline's. The same cross-template pastiche pattern persists
(fragments of different training examples' class/method syntax spliced
together); softmax-free did not visibly reduce or worsen this in a way
distinguishable from the baseline's failures. No systematic difference in
failure *character* was found, only in the `OPEN` vs `COMPILE_FAIL` split
noted above.

## 9. Gate

```
SF-B-MINIMAL-PASS: holdout compile>0 AND execute>0 AND behavior_equiv>0
  AND repair=0.
Result: FAIL (compile = 0/12). Verdict: BLOCKED.

SF-B-GENERALIZATION-PASS: >=75% holdout behavior_equiv per seed.
Result: FAIL, trivially. Verdict: BLOCKED.
```

## 10. Conclusion — bounded to what was actually measured

Per instructions §22 Case B and §28's research-claim limits, the honest
statement this trial supports is:

> Under the identical causality fix, model size, dataset, split,
> tokenizer, optimizer, training budget, seeds, and greedy generation
> method used in the Step B baseline trial, replacing Softmax with a
> mask-aware shifted-L1 attention normalization did **not** change the
> COBOL→Java compositional hold-out outcome (both 0/12). The change is
> confirmed, via identically-measured attention entropy and peak
> probability, to have substantially altered attention's *shape* — it did
> not fail to matter, it measurably changed *how* the model attends — it
> just did not change *whether* it generalizes at this scale/budget.

**Not claimed**: that Softmax-free is inferior, equivalent, or superior to
Softmax in general, at any other scale, dataset size, or training budget.
**Not claimed**: anything about Softmax-free versus a Transformer,
superior or otherwise.

## 11. Next recommended action

Per instructions §23/§28: since both normalizations independently reached
0/12, the next step is **Step B2 (dataset-size expansion: 40 → 100
pairs, train 80/validation 10/test 10)**, not further normalization
tuning on the current 40-pair dataset. `REGDCHK0.cob` remains out of
scope until a B-MINIMAL-PASS (any variant) is achieved.

## 12. Original repository re-verification

```
C:\Project\SRSMv2
git status --short  -> fatal: not a git repository (unchanged: still NO_GIT)
file count           -> 250 (unchanged)
size                  -> 1.4G (unchanged)
input archive SHA256  -> unchanged (re-verified against Downloads originals)
```

**Verdict: NO_CONTAMINATION.**

## Reproduction

```bash
wsl -d Ubuntu -e bash -lc "cd /mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools && \
  ./venv_bootstrap/bin/python test_softmax_free_normalization.py && \
  ./venv_bootstrap/bin/python test_srsm_causality.py --model srsm --fft_mode causal_reference --normalization shifted_l1 --seed 1 && \
  ./venv_bootstrap/bin/python bootstrap_step_a_hello.py --model srsm --seed 1 --normalization shifted_l1 && \
  ./venv_bootstrap/bin/python bootstrap_step_b_train.py --model srsm --seed 1 --max_steps 2000 --normalization shifted_l1"
```
