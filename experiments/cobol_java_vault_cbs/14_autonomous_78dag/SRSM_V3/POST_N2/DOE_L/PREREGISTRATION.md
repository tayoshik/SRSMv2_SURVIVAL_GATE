# DOE-L — Learnability Design · Preregistration

**Status when committed:**
- No DOE-L model has been trained.
- DOE-N2-A is still finishing, for its R1 report only.
- DOE-L training starts only after the N2-A final artifacts are frozen.
- The development corpora exist and the DOE-L audit is **READY** (`GENERATOR_AUDIT.json`).
- Runner, gate, analysis and launcher are written and tested: gate fixture tests 8/8, WSL runner smoke test.

**Purpose.** Identify a training regime under which each primary architecture reliably learns the shortcut-free task. **DOE-L is not an SF2-vs-Transformer comparison.** No capability or superiority statement may be drawn from it.

**Primary architectures:** SF2, T_GLOBAL, T_GLOBAL_PM (constructions frozen in DOE-N2-A, `RUN_ENV_AND_CONFIG.json`).
**Diagnostic only:** T_LOCAL (not run in DOE-L unless needed as a diagnostic).

## 1. Data (development only)

**Generator** (`doe_l_generator.py`): the corrected N2 lineage plus the **N2.1** fix.
- The swap partner M's position is drawn from the decisive line's own distribution (same zone; later of two draws for E0, earlier for E1).
- **Reason:** with the plain N2 rule, the first DOE-L audit was BLOCKED by the frozen nuisance rule (mark-position probe trained on 32k, near region, CI LB 0.5226 > 0.52).
- **Unchanged:** twins, equal `?` structure, formatting, uniform distractor verbs, FFD block, oracle.

**Corpora** (`doe_l_data.py`; seeds `DOE-L-dev-*`):

| Corpus | Contents |
|---|---|
| `DEV_TRAIN_32K` | full factorial over A..H, 128 latents per combination, FAM1 / FAM2, train identity pool |
| `DEV_TRAIN_8K` | the nested balanced subset (32 per combination) |
| `DEV_VAL` | twin pairs, test identity pool, FAM3 / FAM4. **Far population** = 32 MF B=1 + 16 FFD cells × 40 pairs = 1,920 pairs. Near diagnostic = 32 MF B=0 cells × 10 pairs |

**Never used for protocol selection:** N2 TEST and the sealed FAM5. FAM5 stays sealed.

**Audit READY:**
- no duplicates within, or against any N1 / N2 split (including FAM5, compared as text only);
- independent solver 100%;
- identical marks in every item;
- twins differ only by the swap;
- far oracle 100%; local oracle uninformative on far items;
- FFD candidate positions ≥ 108 (≥ 64 required);
- every nuisance-only probe at chance: worst CI LB 0.500, near-region mark position 0.501;
- curriculum pools non-empty;
- regeneration bit-identical.

## 2. Factors and exact semantics (`doe_l_run.py`, `TRAINING_PROTOCOLS.json`)

**Frozen from N1 / N2:**
- the training step and optimiser (NICHE-D2: AdamW, wd 0, betas 0.9 / 0.95, base lr 1e-4);
- checkpoint selection by 3-way validation accuracy on the 10% hash split;
- fixed data order;
- CPU fp32.

**A chunk** is 8,192 training steps (one N2 epoch). Validation runs after every chunk.

| Factor | LOW | HIGH |
|---|---|---|
| A training examples | 8,192 (`DEV_TRAIN_8K`) | 32,768 (`DEV_TRAIN_32K`) |
| B curriculum | OFF | ON: stage 1 = chunks 1–2, near items only (B = 0); stage 2 = chunks 3–4, near + dense-far (B = 0, or A = 0); stage 3 = the full target mixture for every later chunk (`doe_l_curriculum.py`) |
| C learning-rate multiplier | 0.5 × (lr 5e-5) | 2.0 × (lr 2e-4) |
| D update budget | 1 × (cap 12 chunks, patience 3) | 2 × (cap 24 chunks, patience 6) |

**Curriculum rules.** Early stopping and best-checkpoint selection count only validation points of the final, target-task stage. The curriculum is fixed and never adapted to observed performance. The vocabulary is always built from `DEV_TRAIN_32K`.

## 3. Design

2^(4−1) Resolution IV, generator **D = ABC** (I = ABCD). Main effects are clear of all 2FIs; the 2FIs are aliased in pairs (AB = CD, AC = BD, AD = BC), verified in `DESIGN_MATRIX.csv`.

| Cell | n_train | curriculum | lr × | budget |
|---|---|---|---|---|
| P1 | 8,192 | OFF | 0.5 | 1 |
| P2 | 8,192 | OFF | 2.0 | 2 |
| P3 | 8,192 | ON | 0.5 | 2 |
| P4 | 8,192 | ON | 2.0 | 1 |
| P5 | 32,768 | OFF | 0.5 | 2 |
| P6 | 32,768 | OFF | 2.0 | 1 |
| P7 | 32,768 | ON | 0.5 | 1 |
| P8 | 32,768 | ON | 2.0 | 2 |

The other half fraction (R1–R8, I = −ABCD) is preregistered as the **rescue search space**.

**Seeds:**
- Stage 1 sentinel: 20263001;
- Stage 2 and rescue: 20263101.

## 4. Responses and the learnability gate (`doe_l_gate.py`; thresholds frozen here)

| Response | Definition |
|---|---|
| L1 | far pair-AUC on DEV_VAL = share of far twin pairs with s(present) > s(missing), ties ½; s = 1 − (1 − p_yes) · p_open\|not-yes; 95% CI by bootstrap over pairs (2,000, seed 20263000) |
| L2 | largest predicted-class fraction over all DEV_VAL items |
| L3 | validation loss and accuracy trajectory, reported |
| L4 | convergence status (`stopped`, best chunk vs first final-stage chunk) |

**Classes:**

| Class | Requires |
|---|---|
| **LEARNABLE** | L1 ≥ 0.65, **and** CI LB > 0.55, **and** L2 < 0.90, **and** a non-trivial best checkpoint |
| **MARGINALLY_LEARNABLE** | L1 ≥ 0.60, CI LB > 0.52, L2 < 0.90, non-trivial (and not LEARNABLE) |
| **NOT_LEARNABLE** | otherwise |

**Non-trivial best checkpoint:** the best chunk is later than the first final-stage validation point, or that first point's validation accuracy is ≥ validation majority + 0.05.

## 5. Stages and mechanical decisions

1. **Stage 1 — T_GLOBAL sentinel** (8 cells, seed 20263001; `run_doe_l_stage1.sh`, then `doe_l_stage1_analyze.py` once).
   - Main effects of A–D on L1 are reported; the 2FI chains are reported only.
   - **Selection of the top two protocols:** passes LEARNABLE, then highest L1, then lowest training seconds.
2. **Stage 2 — cross-architecture validation:** top two protocols × {SF2, T_GLOBAL, T_GLOBAL_PM}, fresh paired seed 20263101 (6 trainings). If one protocol is LEARNABLE for all three → **COMMON_PROTOCOL_FOUND**, frozen.
3. **Rescue (only if no common protocol):**
   - each architecture that has not reached LEARNABLE gets **at most 4** further trials, the same budget for each;
   - the trials are the top 4 of R1–R8 ranked by the Stage-1 main-effects model of L1 (`rescue_rank`);
   - seed 20263101; validation data only;
   - no new optimiser, loss, architecture or data representation.
4. **Final class per architecture:** the best class reached over its Stage-2 and rescue protocols. LEARNABLE / MARGINALLY_LEARNABLE / NOT_LEARNABLE_WITHIN_SEARCH_BUDGET.
5. **Branch** (`branch`):

| Outcome | Result |
|---|---|
| T_GLOBAL or SF2 NOT_LEARNABLE_WITHIN_SEARCH_BUDGET | **CAPABILITY_COMPARISON_BLOCKED_BY_LEARNABILITY** → efficiency branch |
| all three LEARNABLE | **DOE_C_ELIGIBLE** |
| otherwise | DOE_C_NOT_ELIGIBLE_MARGINAL_LEARNABILITY |

## 6. Integrity

**Never:**
- change thresholds after results;
- use TEST or FAM5 for protocol selection;
- open FAM5;
- drop failed runs silently;
- give one model extra budget post hoc;
- read BLOCKED as a win;
- delete negative evidence.

**Monitoring** (`doe_l_status.sh`) shows progress only. Metrics are read at each stage's preregistered analysis. Amendments are committed before the affected results are observed.

## 7. Compute (CPU only, measured N1 / N2 rates)

| Stage | Work | Wall-clock |
|---|---|---|
| Stage 1 | T_GLOBAL chunk ≈ 1.6–2.2 h (8 threads, 3 concurrent workers); 4 cells cap 12, 4 cells cap 24; worst case 144 chunks ≈ 3.5–4.5 days, about 1.5–2.5 days with early stopping; DEV_VAL evaluation ≈ 40 min per cell | — |
| Stage 2 | SF2 chunk ≈ 5–7 h; a budget-2 protocol can reach 24 chunks for SF2 | up to about 7 days in the worst case |
| Rescue | ≤ 4 × (failing architectures) more trainings | — |

The owner is informed when DOE-L finishes, or earlier if learnability cannot be reached or an integrity problem occurs.
