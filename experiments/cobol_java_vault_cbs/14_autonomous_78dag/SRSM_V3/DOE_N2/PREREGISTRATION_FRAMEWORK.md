# DOE-N2 — Confirmation and Mechanism Decomposition · Preregistered framework

**Status when committed:**
- No DOE-N1 model has been trained; no N1 result exists.
- This file freezes everything in N2 **except the niche**. The niche slot is filled mechanically from DOE-N1 `RESULTS.json` (`niche_primary`, `niche_secondary`) by the frozen N1 selection rule.
- The filled-in N2 preregistration is committed before any N2 data are generated.
- **No new niche search inside N2** (program §25).

## Branch on the DOE-N1 outcome (mechanical)

| N1 verdict | N2 action |
|---|---|
| `CANDIDATE_NICHE_PENDING_HOSTILE_REVIEW` and the niche survives N1 hostile review | **positive branch:** confirmation on the frozen niche + mechanism decomposition |
| `NO_CREDIBLE_SF2_SIGNAL__STOP_RULE`, or the niche fails hostile review | **negative branch:** no confirmation of an SF2 niche. The mechanism DOE still runs on one frozen pre-specified regime — the predicted-regime cell N1-15 (A B C D E = 1, F = 0, G = 0) — to test Decision B (transferable mechanism). Then the final synthesis |

## Arms (frozen)

- **Mechanism DOE** (`n2_mech_attention.py`, `N2_MICRO_OK`, commit `b130ed4`): a 2^(4−1) Resolution IV half fraction with M4 = M1·M2·M3:
  - TG
  - TG+M3+M4
  - TG+M2+M4
  - TG+M2+M3
  - TG+M1+M4
  - TG+M1+M3
  - TG+M1+M2
  - TG+M1+M2+M3+M4
- Every arm equals T_GLOBAL exactly at initialisation.
- **Mechanisms:**
  - M1 = learned salience key prior;
  - M2 = signed evidence mix;
  - M3 = dual polarity channels;
  - M4 = gated state memory.
- **External reference arms:** SF2 (v1 `dd5e6bd`), and S\* (ancestor; included if the N1 timing shows it is feasible, otherwise reported BLOCKED_COST).
- **Parameter-matched control:** T_global_PM (d_ff widened to SF2's parameter count) is a reference arm whenever an SF2 > T_global claim is tested.
- **Aliasing.** Main effects are clear of two-factor interactions; the 2FIs are aliased in pairs: M1M2 = M3M4, M1M3 = M2M4, M1M4 = M2M3.

## Data

- Fresh generator seeds `DOE-N2-<split>-<seed-block>` and fresh surface realisations.
- Families: train FAM1 + FAM2; test FAM3 + FAM4, plus a fresh structural family **FAM5** (distractor topology "ring": actor → target cycles), implemented and audited before N2 data.
- Identity holdout as in N1.
- 400 test scenarios per frozen niche cell (200 per test family + FAM5 extra 200).
- DOE-N1 test items are never reused.
- Training uses the N1 full-factorial train mixture design (fresh seeds).
- The generator audit must be READY.

## Training

- **3 seeds:** 20261008, 20261009, 20261010, for every arm.
- Protocol as N1: NICHE-D2 optimiser, ARH-v2 convergence control, common cap 12.
- Seed-level results are always reported.
- CONVERGENCE_NOT_ESTABLISHED is flagged per seed and arm.

## Endpoints and statistics

**Primary confirmation endpoint (positive branch):** Δ = SF2 − T_GLOBAL on the primary niche cell. The primary score is R1 (complete) or R2 (incomplete), as in N1. CONFIRMED requires all of:
1. Δ > 0 in all 3 seeds;
2. each seed Δ ≥ 0.05 (reported; "preferably" per program §32, not required);
3. the hierarchical cluster-bootstrap 95% CI lower bound is > 0 (resample seeds, then scenario families, then scenarios; B = 10000, seed 20261008);
4. the Holm-adjusted p < 0.05 within the confirmatory family below;
5. leave-one-family-out: Δ > 0 with each test family removed;
6. the effect survives parameter-matched T_global (SF2 − T_global_PM > 0, CI LB > 0).

**Strongest claim:** the CI LB ≥ 0.05 (MES), where feasible.

**Confirmatory family (Holm, FWER 0.05), 6 contrasts:**
- C1: SF2 − TG on the primary niche;
- C2: SF2 − TG on the secondary niche (if any);
- C3–C6: the main effects of M1, M2, M3, M4 on the primary score in the niche (mean over the 4 arms with the mechanism minus the 4 without, seed-averaged).

Mechanism 2FI chains are reported, not tested.

**p-values:** a one-sided hierarchical bootstrap (the proportion of bootstrap Δ ≤ 0), computed for each contrast.

## Secondary (preregistered, reported)

- R3 critical false accept, R4 calibration, R5 counterfactual consistency, R9 recovery, R10 latency, R11 memory.
- **Stability niche (program §38):** a stability endpoint counts only if it was named in the filled-in N2 preregistration before data, as the endpoint the N1 results pointed to: the largest |SF2 − TG| secondary response in N1 with Δ_primary < 0.05.
- **Practical-win threshold (frozen now):** SF2 latency ≤ 3× T_global at the niche context length, measured sequentially (1 thread, 50 items); or a Pareto advantage under a fixed memory budget.
- **Sparse-access niche (program §37):** SF2 ≈ T_global (|Δ| < 0.05), SF2 − T_local ≥ 0.10, and measured cost(SF2) < cost(T_global) at the tested length. With the dense SF2 implementation this is expected to fail by construction (W04). CAND-001 is not an N2 arm (it was not frozen into N2 before DOE-N1).

## Decision mapping (program §39, mechanical)

| Condition | Decision |
|---|---|
| C1 CONFIRMED (all criteria above, hostile review passed) | **A — CONTINUE_SRSM_AS_NICHE_ARCHITECTURE** (in that niche only) |
| not A, and ≥ 1 of C3–C6 Holm-significant with a positive effect ≥ 0.05, positive in all 3 seeds and in each test family | **B — PIVOT_SRSM_MECHANISMS_INTO_TRANSFORMER** (that mechanism) |
| neither | **C — FREEZE_SRSM_AS_INDEPENDENT_ARCHITECTURE** |

## Hostile review (mandatory before A or B)

The review checks: receptive field, parameter count (T_global_PM), convergence per seed, family concentration (LOFO), length / position / template leakage (audit), label imbalance, generator artifacts (FAM5), seed instability, and cherry-picking (only the mechanically selected niche is tested).

## Not allowed after N2 data exist

Changing arms, seeds, endpoints, thresholds, the contrast family, the niche, or the decision mapping. An SF3 discovered in the Evolution Lab cannot enter N2 (program §40).

## Addendum 1 — parameter counts (`n2_arms.py`, measured before any N1 result)

**Parameter counts** (vocab 100):

| Arm | Parameters |
|---|---|
| T_GLOBAL = TG | 3,914,798 |
| SF2 | 4,441,166 |
| T_GLOBAL_PM | 4,442,162 (d_ff 1024 → 1281) |
| TG+M1+M2 | 3,915,838 |
| TG+M1+M4, TG+M1+M3, TG+M2+M3, TG+M2+M4 | ≈ 4.44 M |
| TG+M3+M4, TG+M1+M2+M3+M4 | ≈ 4.97 M |

- M3 and M4 each add about 525k parameters; M1 and M2 add about 1k.
- **Rule:** a C5 (M3) or C6 (M4) main effect counts toward Decision B only if, additionally, the best arm containing that mechanism beats T_GLOBAL_PM on the niche (all 3 seeds, hierarchical CI LB > 0). Otherwise it is classified as CAPACITY_EXPLAINED.
- The full model with every mechanism is exactly T_GLOBAL at initialisation (logit difference 0.0).
