# Phase A Report — Governance and Autonomous Infrastructure

**Nodes N01-N06: all CLOSED.**

| Node | Title | Result |
|---|---|---|
| N01 | Protect Original Repository | CLOSED. Full SHA256 manifest of `C:\Project\SRSMv2` (250 files, 1,459,132,963 bytes) and the VAULT-CBS source `01_cobol_original` (112 files, 7,447,733 bytes). Counts match Step B3.1's independent contamination check exactly. NO_CONTAMINATION baseline established. |
| N02 | Discover Runtime Environment | CLOSED. Python 3.12.3 (system and `venv_bootstrap`), PyTorch 2.14.0+cpu (no CUDA), OpenJDK 21.0.12.1, GnuCOBOL 3.1.2.0, Git 2.43.0, 24 logical cores (i7-13700F), 7.6GiB RAM, 398GB free disk. No CUDA - explains the slow wall-clock times observed in every prior Step. `pyyaml` installed user-space into `venv_bootstrap`, no other gaps. |
| N03 | Reconstruct Canonical Experimental State | CLOSED. Real `git log --all`/`git branch -a` enumeration (not recalled from memory): 11 committed steps from initial baseline through B3.1 (`119b7bf`). Step B3.2 (scheduled-sampling re-screen) found genuinely **RUNNING, uncommitted** at discovery time - recorded honestly as incomplete, not assumed finished. |
| N04 | Provenance and Artifact Manifest | CLOSED. SHA256 manifest: 26 checkpoint files, 401 `dataset_b2` files, 400 `dataset_b3_ir` files, 29 authored tool scripts (venv packages correctly excluded after an initial over-broad glob), 38 result JSONs. |
| N05 | Resume/Checkpoint Framework | CLOSED. No new code needed - formalized three already-proven resumability granularities from Steps B3.1/B3.2 (node-level via this DAG's own ledger, pair-level via `provenance.json` skip-check, sub-pair-level via `.partial_generation.json`) as the binding contract for every later long-running node. One accepted gap: mid-training-loop checkpointing does not yet exist (not needed so far - no training run has been interrupted mid-loop, only the much longer free-generation phase has). |
| N06 | Autonomous DAG Scheduler | CLOSED. `dag78_ledger.py` implemented (`init`/`transition`/`runnable`/`status` over `RUN_STATE.json` + append-only `NODE_LEDGER.jsonl`). Three acceptance tests run against an isolated temp copy, all PASS: node-state persistence, dependency gating, resume-after-restart. |

## Decisions logged this phase

- **D001**: user explicitly lifted the standing REGDCHK0.cob prohibition for this program's N67 candidate pool (a genuine user decision, not autonomous - see `DECISION_LOG.md`).
- **D002**: DAG branch created from committed HEAD (`119b7bf`), not from the concurrently-running, uncommitted B3.2 experiment, to avoid disturbing that job (resource-protection policy: one major training job at a time).
- **D003**: disclosed to the user that literal continuous 3-month unattended execution is not this session's actual operating mechanism; real operating model is autonomous node-by-node resolution across many turns/scheduled wakeups.

## Metrics

```
Nodes CLOSED:  6 / 78
Nodes PENDING: 72 / 78
OPEN / FAILED / BLOCKED_EXTERNAL: 0
Silent omissions: 0
Claude repairs: 0 (no model output produced yet)
```

## Concurrent external job

Step B3.2 (SRSM-softmax seed1, scheduled-sampling training) continues
running in the background, untouched, on its own branch
(`experiment/cobol-java-vault-cbs-step-b3-2-scheduled-sampling`). It will
be picked up and inventoried by a later pass once it completes; it does
not block any Phase A-B node.

## Next runnable node

**N07 — Complete COBOL Source Inventory** (Phase B: Deterministic COBOL
front-end). Continuing without waiting for approval, per instructions.
