# H100 result: inference-time Oq-m with gate bypass (forward only; registration `03bb811`)

**Run.** `RESULTS_H100/H100_ANALYSIS.json`, 19.5 min (10:18–10:38). 300 far contexts × 3 queries × 6 verb permutations.

## Registered rule → outcome

| Model | C_m: actual / Oq-m / sham₃-m | Oq-m − sham₃-m [95 % CI] | Recovered (point > 0.10 and LB > 0) |
|---|---|---|---|
| H88 s6 | 0.000 / 0.028 / −0.003 | +0.031 [0.014, 0.048] | no |
| H88 s7 | 0.000 / −0.009 / −0.001 | −0.008 [−0.016, 0.000] | no |
| H88 s8 | 0.000 / −0.037 / −0.004 | −0.032 [−0.044, −0.021] | no |
| H88 s9 | −0.001 / 0.083 / −0.009 | +0.092 [0.069, 0.118] | no |
| H94 s6 | −0.005 / −0.007 / −0.005 | −0.002 [−0.018, 0.015] | no |
| H94 s7 | −0.023 / 0.070 / −0.026 | +0.097 [0.078, 0.116] | no |
| H94 s8 | −0.002 / −0.014 / 0.000 | −0.014 [−0.020, −0.009] | no |
| H94 s9 | −0.004 / −0.104 / −0.003 | −0.101 [−0.119, −0.084] | no |

**Recovered: H88 0 / 4, H94 0 / 4.** Under the registered rule, the reader does not already read the supplied content, and **Stage 1 proceeds as specified**. It still needs the owner's approval.

## Descriptive

- **Small positive effects.** Supplying the queried row through the bypass gives small positive C_m in H88 s9 and H94 s7, about +0.09. These are the two models with the highest H97 selection rate (H88 s9) and partial far content use. Far triple accuracy stays ≤ 0.003 everywhere.
- **H94 s9 moves away from the supplied row** (C_m −0.10). The supplied verb is actively avoided, consistent with an elimination habit or an anti-correlated readout. It is noted, not interpreted further.
- **The near-zero result is now stronger than H97's.** H97's oracle did not bypass the gate. Here the forced positions have scale 1 and receive mass comparable to Stage 1 (init 0.14–0.17). The readout still does not use them in 6 / 8 models.

## Checks

- **Under forcing** (layer 1, decision position):
  - the selected far count is always 16;
  - all 3 forced positions are selected exactly once;
  - forcing pushes out about 3.1 keys per item.
- **C_m bootstrap coverage** on a synthetic noisy matcher (30 % noise) against a verb-ignoring model: true difference 0.707; 40 replicates of 100 contexts; 95 % CI coverage **0.95**.
- **Aux-loss audit** (code):
  - the loss is main CE + 1.0 × CE(head(z), e[2]), where z is the final normalised state at the decision position and e[2] is the queried centre slot (30-way);
  - it acts on the final representation, not on attention or salience;
  - it is a plain CE, with no inf or mask cases;
  - the minimum loss of 0 is achievable in principle;
  - each training example carries one query (batch 16).

  Under Oq-m the queried slot's content is supplied, so the aux target becomes easier there than under sham. This is part of the composite intervention, as the integrated conclusion requires.
- **Sham hash.** It now excludes verb tokens, so the sham row is stable under verb permutation (registration amendment). The Stage-1 card must use the same hash.

## WSL restarts: investigation and proposed countermeasures (owner)

**Events.** The System log shows only Hyper-V VmSwitch teardown and re-creation of the WSL VM NIC at 2026-11-09 18:07:44–48 and 2026-11-10 09:03:58–09:04:01. There is no Kernel-Power or Windows Update event in either window. Docker Desktop is not running, and there is no `.wslconfig`.

**Cause.** Undetermined.

**Proposals** (each needs the owner, because they change the machine's settings):
- add `.wslconfig` with an explicit `memory=` limit and `vmIdleTimeout=-1`, so that the VM is not stopped as idle when the launching console detaches;
- pause Windows Update and set active hours for the training window;
- launch the training through a persistent session, a `wsl` instance kept alive by a long-running `sleep` in a separate window, so that the VM keeps a client;
- save 1k-step checkpoints with optimizer state and RNG state, and allow a resume only after a passed bit-identity test.
