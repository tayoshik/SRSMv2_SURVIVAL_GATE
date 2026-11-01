# H68 distance ladder: card, generator amendment and design (FROZEN before implementation)

**Trigger.** H69-C (`2cfb126`): H68 is prioritised (owner 2026-11-01). Owner objective: *Measure where localization / task performance breaks as evidence distance increases.*

**Freeze.** Committed before any H68 code, gate output or training. Not edited after results; dated addenda only.

**Authorisation.** Owner: H68 card → generator / audit → small distance ladder may run autonomously. H65, H62, H52 and SFx are not entered.

## 1. Hypothesis card

| Field | H68 |
|---|---|
| Observed | L30C × H60 ON × BASE: near (distance 8–32) solved, far (92–182) neither localized nor learned. Nothing has been measured between 38 and 86: no item has ever had its evidence there |
| Causal hypothesis | Under the fixed BASE recipe, localization and / or task performance degrade with evidence distance, with a transition between near and far |
| Revised wording (after H69) | This is **not** a claim of a hard distance limit. H69 showed long-distance localization is reachable under IMP. H68 measures the transition under BASE only |
| Expected signature | Target-band AUC and localization are high at the shortest band and fall with distance |
| Falsifier | No localization or performance change across D1–D5: all five bands LOCALIZED, or none is, with target-band AUC within 0.05 across cells |
| Strongest confound | A target band of 5 slots differs from the 16-slot far band of L30C. So D-cells are a ladder among themselves and are **not** a replication of L30C; the near band and every other factor are identical across cells |
| Classification | descriptive diagnostic with H60 supervision. Any improvement is `SUPERVISION_STRUCTURE_SIGNAL` territory; never architecture superiority |

## 2. Generator amendment: MT-SUBJ-v3-DIST (`GEN4/mt_subj_v3d.py`)

A new module that imports `mt_subj_v3` unchanged (hash asserted at import) and replaces only the band used by `latent`. `mt_subj_v3.py` is not modified.

**Only change.** In each item, with probability 0.5 the centres are drawn from the **target band** of the cell (the `far` flag = True); otherwise from the near band (slots 25–29). In v3 the first case was FAR (slots 0–15).

| Cell | Target-band slots | Distance | All distances ≥ 90? |
|---|---|---|---|
| D1 | 20–24 | 38–62 | no |
| D2 | 15–19 | 68–92 | no |
| D3 | 10–14 | 98–122 | yes |
| D4 | 5–9 | 128–152 | yes |
| D5 | 0–4 | 158–182 | yes |

**Fixed in every cell (same as L30C):** N = 30 event rows, CHAR IDs, T = 183, oracle, label by placement, fixed verb multiset, centres letter-disjoint, near-miss share 0, near band, 50 / 50 mix, RNG consumption order in `latent`.

The near band is kept in every cell because that is the condition in which the plateau broke; only the distance of the other half moves.

## 3. Gate (Constitution §38 / §38.1 / §38.2)

- Same families, probes, threshold (0.52) and subsets as `mt_gate_v3.py`, by reusing its code with the D generator: 20,000 fit and 20,000 eval per config, seeds `MTv3d-GATE-<cfg>-{fit,eval}`.
- **Subset "far"** means the target band.
- Controls: v1 positive control must BLOCK (via R_COUNT); NULL_LABEL on D5 must PASS; oracle 1.0 on every config.
- Any BLOCK → that cell is not trained, and it is an unexpected shortcut → owner.
- Invariant tests `test_mt_subj_v3d_invariants.py`: same exact assertions as v3 per cell, including identity across y for one latent, and that centres lie in the correct band.

## 4. Design (5 cells, seed 1)

**Fixed recipe:** H60 **ON** (λ = 1.0, evidence-slot aux head as `ld_h6064.py`) × H64 **BASE** (AdamW 3e-4, betas (0.9, 0.95), batch 16, constant lr, wd 0, clip 1.0), 131,072 items, 12,000 updates, T_GLOBAL (d 64, 2 layers, 4 heads). IMP is excluded because it is a training-protocol bundle (owner).

**Data seeds:** `MTv3d-{train,dev,test}-<cell>`. Test is fingerprinted, not evaluated.

No run is added after results: no midpoints, no extra seeds, no IMP.

## 5. Measurements

**Primary (per cell).** Target-band macro AUC of the main head at the final checkpoint on dev-eval (2,000 items), bootstrap CI as before, and the existing classes LEARNABLE / MARGINAL / NOT_LEARNABLE (0.65 / LB > 0.55 / share < 0.90; 0.60 / LB > 0.52 / share < 0.90). Near AUC reported.

**Secondary localization (per cell).** On a fresh split of 20,000 items (`MTv3d-diag-<cell>`), target-band items, by H69 definitions: a (aux top-1), b (QSHUF, seed `H68-qshuf`), Δ = a − b, s (query switch), top-3, top-5, main target-band AUC m, and the band + verb prior.

**LOCALIZED (frozen for H68):** Δ ≥ 0.15 and s ≥ 0.60 and Wilson LB(a) > Wilson UB(b). Unlike H69, there is no condition on m, because here a band may legitimately be learned.
**UNLOCALIZED:** Δ < 0.03 and s < 0.40.
**PARTIAL:** anything else.

## 6. Outcomes (mechanical)

- **Localization transition:** the first band in D1 → D5 that is not LOCALIZED; distance interval reported between it and the previous band.
- **Performance transition:** the same, for LEARNABLE.
- `DISTANCE_TRANSITION_FOUND`: at least one band LOCALIZED and at least one later band not.
- `NO_TRANSITION_ALL_LOCALIZED`: all five LOCALIZED.
- `TRANSITION_BELOW_D1`: D1 not LOCALIZED (the break is at distance < 38).
- `NON_MONOTONE`: a not-LOCALIZED band precedes a LOCALIZED band; reported as is, with the first failure as the transition.

**Owner return after the ladder:**
- any of D3–D5 LEARNABLE → **clean far-learnable regime found** (stop condition);
- a D1 or D2 LEARNABLE is a clean intermediate-distance regime, reported to the owner, with no replication or further run started;
- any BLOCK, integrity problem, or oracle need.

Otherwise report the transition and propose next steps. No follow-up run starts without approval.

## 7. Compute

| Stage | Estimate |
|---|---|
| Gate: 7 runs (D1–D5, v1, NULL), parallel lanes | ≈ 30–40 min wall |
| Training: 5 cells, ≈ 11–12 min each, parallel lanes | ≈ 15–20 min wall |
| Secondary analysis | ≈ 10 min |

Not a large compute expansion. Parallel lanes change only wall time; each run keeps its own fixed thread count.

## Addendum (2026-11-01, before any gate output): compute only

**Incident.** The first gate launch used 7 parallel lanes and ran out of memory after about 3 minutes (WSL has 7.8 GB, shared with docker services). The kernel OOM killer ended the gate and also the user-session `dbus.service` (socket-activated; `dbus.socket` stayed active). Docker services stayed healthy. **No gate output existed: 0 configs finished, so no result was seen or lost.** The §7 parallel plan was my error.

**Change (wall time only).** The gate runs 1 lane at a time (≈ 3 h instead of 30–40 min). Training runs 2 lanes at a time (≈ 30–35 min). Nothing in the design, seeds, thresholds, probes or data changes. `mt_gate_v3d.py` and the generator are unchanged.

**Addendum correction (2026-11-01).** The incident was larger than first recorded. After the addendum above, the WSL VM restarted (Docker daemon restarted at 19:55:23). medusa, storefront and postgres came back automatically; `topology-app-1` and `topology-db-1` have no restart policy and stayed stopped (exit 255), with volume `topology_topology_pg` present. "Docker services stayed healthy" above was true only when checked. Those containers were not started by this work; that is the owner's decision. Per-process memory ceilings were added to the gate and training drivers. No design change.

**Addendum correction 2 (2026-11-01, supersedes the two statements above about what restarted).**

- **Observed:** after the OOM at about 19:52, the Ubuntu distro instance rebooted at least three times (about 19:55:23, 19:57:12, 19:59:04, from the systemd boot sequence in the journal), while the WSL kernel uptime stayed continuous. So neither "the WSL VM restarted" nor "only the Docker daemon restarted" was right.
- **Effect:** at each reboot medusa, storefront and postgres restarted; `topology-app-1` and `topology-db-1` stayed stopped (exit 255).
- **Gate:** three launches after the OOM produced no output. Launch 1 and 2 left no trace. Launch 3 (shell trace) reached `mt_gate_v3d.py v1`, and its session ended at 19:58:38 with no `rc=` line, so the session was ended from outside; the journal shows no new OOM after the first. **0 configs have run.**
- **Cause:** UNKNOWN. A boot on 2026-10-30 ended the same way (`init.scope: Failed with result 'oom-kill'`, 6.9 GB peak), so this failure mode predates this work, although the 7-lane launch triggered it this time.
- **Status:** H68 is halted before any gate result. No further launch until the owner decides.

**Addendum 3 (2026-11-01, after the gate, before any training): restart and gate result.**

- **Restart:** the owner approved `wsl --shutdown`. After it, the gate ran in one lane from about 20:15 to 23:38 without interruption. This lifts the halt recorded in correction 2.
- **Gate:** ALL_PASS, recorded in `MT_SUBJ_V3D_AUDIT_FREEZE.md`. No design, seed, threshold or probe changed.
- **Cause of the earlier silent session endings:** still UNKNOWN. The restart cleared the symptom; it does not explain it.
