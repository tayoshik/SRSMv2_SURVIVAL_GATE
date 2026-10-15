# EV02 — Weakness Ledger

**Status values:** OPEN / SUPPORTED / CONTRADICTED / FIXED / UNRESOLVED.

**Sources:**
- H-DOM22 (R2: nS 0, nT 2, nE 0, nI 14, nB 6);
- Survival Gate (SG02/SG03 profiling; T07X / T06X INCONCLUSIVE, T10X BLOCKED);
- NICHE Stage A;
- SF2 development log;
- ARH Stage A v1 (MIXED);
- DOE-N1 preparation (smoke latencies);
- `ARCHITECTURE_MAP.md`.

| ID | Arch | Observed symptom | Reproduction | Root-cause confidence | Mechanism implicated | Possible intervention | Expected benefit | Risk | Cost | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| W01 | S\* | Reach without selection: S\* never beats T_local / T_global on ARH v1; collapses on E06 | ARH v1 `RESULTS/`; NICHE hostile review | high | event selection by laminarity + recency (`renewal_kernel.py`), independent of content | learned semantic salience | far evidence selected by content | — | — | **FIXED by SF2** (E06: 100% content-following) |
| W02 | S\* | Prefix-FFT regularity dominates runtime | SG02/SG03 profile | high | `RegularityMonitor` causal prefix FFT, O(T² log T·D) | streaming regularity | cost | changes semantics | — | **FIXED by SF2** (new semantics) |
| W03 | S\* | Events beyond the k-th most recent laminar event are unreachable | N00 receptive-field audit | high | last-k recency renewal | content-based top-k | reach | — | — | **FIXED by SF2** |
| W04 | SF2 | Sparse access implemented densely: SF2 is slower than T_global (ARH v1 E06 40 vs 15 ms; DOE-N1 smoke at 1443 positions 4.6 s vs 0.5 s) | `ARCHITECTURE_MAP.md` fact 1; smoke log | high (code) | dense [B,T,T] candidate / top-k, dense EMA matrix, dense state kernel | streaming top-k + gather attention + recurrent EMA / state (same function) | Success B (sparse-access cost niche) becomes possible | implementation-equivalence bugs | none | SUPPORTED |
| W05 | SF2 | Query-independent salience: all queries share one far-key ranking | code (`allowed_mask`) | high (code); behavioural impact unknown | sal_j = ⟨a, h_j⟩ | query-conditioned selection score | subject- or query-specific retrieval under near-miss distractors | becomes a "top-k Transformer" (loses SRSM identity); cost | +O(T·k·r) | OPEN |
| W06 | SF2 | Unselected relevant keys get no gradient; learnability depended on initialisation (v0 E02 0.50 → v1 0.77) | SF2_DEV_LOG | medium | hard top-k + bias only on selected keys | stochastic or soft exploration of selection; straight-through | faster / more reliable learning of far selection | noise | small | OPEN |
| W07 | SF2 | Far mass is a global scalar: no retrieval-on-demand | code (`far_gate`) | high (code) | `sigmoid(far_gate)` shared by every row | per-query gate from local confidence (uncertainty-triggered retrieval) | fewer irrelevant remote interactions; abstention | gate collapse | tiny | OPEN |
| W08 | SF2 | State-channel write gate ignores whether the event changes the latent state | code (`state`) | medium | g_t = sigmoid(W_g h_t)·laminar_t | admission by predicted state change | path dependence / recovery | — | small | OPEN |
| W09 | SF2 | Sign of evidence = sign of the raw q·k score, not semantic polarity | code (`normalize`) | medium | signed channel = raw / ‖raw‖₁ | explicit support / opposition channels with a learned polarity head | contradiction handling (Factor C) | — | small | OPEN |
| W10 | SF2 | All-on E02 0.77 while single mechanisms reach 0.97–1.00: mechanisms interfere | SF2_DEV_LOG | medium | joint initialisation / optimisation of C+E+G | gate mechanisms by learned use; single-cause variants | attribution | — | — | OPEN |
| W11 | all | lr 1e-3 collapses to constant output; H-DOM22 champions were trained at 1e-3 (S\* val BA 0.488) | NICHE-D2 | high | optimiser setting | fixed by NICHE-D2 protocol (lr 1e-4) | — | — | — | FIXED (training protocol, not architecture) |
| W12 | S\* | No local window: reading multi-character events depends on laminarity | code | medium | renewal mask = self + events only | — (fixed in SF2 by a local window) | — | — | — | FIXED by SF2 |
| W13 | SF2 | Selection is made from the layer input at layer 1: before mixing, h_j carries only the character and position, so salience cannot express "the event about subject X" | code + reasoning | medium | salience on raw early representations | selection after local event composition (event-level pooling, then salience) | event-level rather than character-level selection | — | small | OPEN |
| W14 | SF2 | Exactly k = 16 far keys at every position and in every context | code | medium | fixed top-k | adaptive k | cost on easy items; recall on hard items | — | — | OPEN |
| W15 | SF2 | Slow early learnability: Evolution dev task (363 positions) val stayed at majority 0.46 for 4 epochs while loss fell; T_global reached 0.56 | `RUNS/EV_SF2.log`, `GEN1B_PROTOCOL.md` | medium | top-k selection + far gate init −4 + signed mix: far paths start nearly closed (W06) | longer minimum budget (protocol, gen-1b); architecturally: exploration on selection (H07), adaptive gate (H03) | determines whether SF2 descendants can be evaluated at all | — | — | OPEN |

**W15 qualification (2026-10-13, RL-010a; the row above is unchanged).** Under the gen-1b budget, SF2's validation does not stay *at* majority. After epoch 1 it falls *below* majority (0.30–0.46) while its training loss falls (1.21 → 0.97), and T_LOCAL and S\* do the same. The symptom is a generalisation failure at 1024 examples, not slow start-up. The EV dev validation set (n = 82, SE ≈ 0.055) is too small to separate arms reliably. Whether W15 survives at 8192 examples is tested by RL-010a (H24).

**W15 update (2026-10-15, RL-010a).** At 8192 examples (DOE-N1), SF2's validation rises from 0.49 to 0.75 by epoch 3 (majority 0.507). W15 is **resolved by data scale** (training data, not an architecture fix). It does not appear at N1 scale. At 1024 examples it remains a property of the small-data regime, so it applies to every Evolution verdict made there (RL-011).
