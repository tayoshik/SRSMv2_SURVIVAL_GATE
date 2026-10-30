# DOE-E — Long-context efficiency · Preregistration

**Status when committed:**
- `SF2_EFFICIENT` (`sf2_efficient.py`) is written.
- A development check compared one layer against the dense reference: random weights, T 5–1,000, max abs difference 2e-7 to 1.2e-5.
- The equivalence gate has **not** been run.
- No latency or memory of any kind has been measured.

**Purpose.** Q3 of the POST_N2 program: at long context, does an efficient SF2 have a latency / memory advantage over full attention?
- Independent of DOE-L / DOE-C. No capability statement may be drawn from it.
- Owner spec §21–26.

## 1. SF2_EFFICIENT (`sf2_efficient.py`)

`SF2_EFFICIENT` is the frozen SF2 attention (`SF2/srsm_sf2_attention.py`, imported, never modified) computed without any T × T tensor:
- exact chunked scans for the causal EMA (F) and the state channel (G);
- exact prefix top-k for the far selection (C): the top-k of the far prefix is carried across query chunks;
- each query attends to its w = 16 local slots plus its k = 16 selected far slots, through the unchanged `normalize()` and `cap()`.

It subclasses `SF2Attention`, so the parameters and the state_dict are identical. A frozen SF2 checkpoint loads unchanged.

**Only two differences are expected:**
- floating-point summation order;
- the order among exactly tied salience values.

If the gate fails, the result is **ARCHITECTURE_CHANGE**: no benchmark, and the issue is handled separately.

## 2. Equivalence gate (`doe_e_equivalence.py`, run once, writes `EQUIVALENCE_GATE.json`)

**Reference:**
- the frozen N2 checkpoint `DOE_N2/RESULTS/N2_SF2_s20262003.pt` (SF2 seed 3, the most-trained N2 SF2), with the N2 vocabulary;
- plus a random-weight layer with non-trivial far / signed / state parameters.

**Diagnostic set:** the first 400 items of `DOE_N2/DATA/N2_train.jsonl` in file order. This is training data. It is not TEST and not FAM5, and it is not used for any selection.

| Check | Test | Passes if |
|---|---|---|
| G1 short-context output | layer outputs, dense vs efficient, T ∈ {5, 16, 17, 33, 64, 65, 100, 300, 1000, 1500}: random layer, and every trained layer on hidden states of diagnostic items | max abs difference ≤ 1e-4 · max(1, max abs reference) |
| G2 causality | efficient full model, 3 diagnostic items: replace every token from position p on (p = T/4, T/2, 3T/4) | outputs at positions < p change by ≤ 1e-6 |
| G3 selected-event | far set per (layer, query) on the first 20 diagnostic items | identical to the dense selection in ≥ 99.9% of rows |
| G4 gradient sanity (amended, E-A1) | trained model, eval mode, the N2 training loss on 4 diagnostic items; reference = dense SF2 in **float64** | every gradient finite, and per parameter tensor (reference gradient norm > 1e-8): **G4a** efficient float64 vs dense float64 relative L2 ≤ 1e-6 (semantics), **G4b** efficient float32 error vs the float64 reference ≤ max(1e-3, dense float32 error) (numerics) |
| G5 decision equivalence | full trained model on all 400 diagnostic items, frozen N2 `score()` | predicted class identical on ≥ 99.9% of items (≤ 0 disagreements at n = 400), and max abs difference in p_yes ≤ 1e-4 |

**PASS** = G1–G5 all pass.

**Amendment E-A1** (before the gate ran; found in the code smoke test on 1 item):
- **Original G4:** dense float32 vs efficient float32, relative L2 ≤ 1e-3 per tensor. It failed (0.18) on the scalar `w_freq` / `w_geom` of layers 2–3, whose gradient norms are about 1e-7.
- **Float64 check:**
  - efficient and dense gradients are identical (difference 0);
  - the **dense float32 reference itself** is off by 15% (cancellation through the sigmoid with 1 / σ = 100);
  - the efficient float32 is closer to the exact value (4.7e-4).
- So the original test measured the reference's own rounding, not semantics. G4 now compares against the float64 reference, as above.
- The smoke test showed no other check failing.

**Memory rule (DOE-L O-L2).** While DOE-L trains, the gate runs under `ulimit -v` 1.5 GB; the float64 copies are built one at a time.

## 3. Benchmark (`doe_e_benchmark.py`; only after a PASS, and only on an otherwise idle machine)

**Models** (4 layers, d_model 256, 4 heads, the NICHE tiny construction, random initialisation seed 20263201):

| Model | Role |
|---|---|
| `SF2_EFFICIENT` | primary |
| `T_GLOBAL` | primary comparator: the frozen `FixedWindowCausalAttention`, window ≥ T (full causal) |
| `T_GLOBAL_SDPA` | mandatory sensitivity comparator: the same weights, attention computed by `torch.nn.functional.scaled_dot_product_attention(is_causal=True)`, the strongest available full-attention implementation on this CPU |
| `SF2_DENSE` | context only: the reference SF2, as long as it fits in memory |

**Positional table.** The learned positional table (2,048 rows) is enlarged to 16,384 rows for every model. Benchmark weights are untrained; table size does not change the compute per position.

**Settings:**
- batch 1, fp32, CPU, 8 threads for every model, `eval()` and `no_grad`;
- one forward pass over the whole sequence (prefill latency).

**Lengths.** T ∈ {512, 1024, 2048, 4096, 8192}. Then T = 16,384 for each model whose 8,192 run used ≤ 50% of the memory available at start; otherwise "not measured (memory)".

**Runs and measurement:**
- Every (model, T) runs in its own fresh process: build, 3 warm-up passes, then 15 timed passes.
- There are two rounds, with the model order reversed in round 2, so 30 timed passes in total.
- **Peak memory** = peak RSS of the process minus RSS after the model build.
- **Idle-machine rule:** the benchmark refuses to start while any `doe_l_run.py` process is running.

**Responses:**
- median and p95 latency;
- throughput (T / median);
- peak memory;
- the log-log scaling slope fitted over the measured T.

**Crossover.** T_cross is the smallest measured T from which median(SF2_EFFICIENT) < median(T_GLOBAL) at that T and every larger measured T. It is never extrapolated.

**Statistics.** Ratio of medians SF2_EFFICIENT / comparator, with a 95% CI by bootstrap over runs (2,000 resamples, seed 20263200).

## 4. Classification (owner §26; thresholds frozen here)

| Class | Requires (vs `T_GLOBAL`) |
|---|---|
| **EFFICIENCY_NICHE** | at T = 4096 and every larger measured T: ratio < 1, CI upper bound < 1, and peak memory ≤ T_GLOBAL |
| **EFFICIENCY_NICHE_STRONG** | the above, and ratio ≤ 0.67 at every measured T ≥ 8192 |
| **NO_EFFICIENCY_NICHE** | otherwise |

**Sensitivity.** The same criteria are computed against `T_GLOBAL_SDPA` and always reported next to the primary. A niche that holds against `T_GLOBAL` but not against `T_GLOBAL_SDPA` must be stated as "faster than the frozen reference full-attention implementation, not faster than optimised full attention".

## 5. Integrity

- No threshold, length set, run count or model change after any latency is seen.
- Negative results are reported.
- The public `sf2-attention` repository is not changed and makes no performance claim.
- Frozen capability code is not modified.
