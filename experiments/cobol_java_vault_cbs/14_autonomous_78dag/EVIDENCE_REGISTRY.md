# Formal Evidence Registry

Machine-readable source of truth: `EVIDENCE_REGISTRY.jsonl` (one claim per
line). This file is the human-readable index. Claims are never promoted
from `HYPOTHESIS` to `VERIFIED`/`CONTRADICTED` without the specific
experiment named in `will_be_tested_by` actually running and reporting
its result here.

| Claim ID | Claim | Status | Scope |
|---|---|---|---|
| CLM-B32-001 | Scheduled/mixed-prefix sampling improved SRSM Softmax seed1 free-running CMIR generation | **CONTRADICTED** | B3.2 SRSM Softmax seed1 only |
| CLM-CMIR-N20-001 | Current scalar CMIR fully represents COBOL data declarations | **CONTRADICTED** | 76/581 fields (13.1%) are group headers with no CMIR node |
| CLM-CMIR-N22-001 | The revised IF/EVALUATE mapper handled all attempted current-corpus N22 cases | **VERIFIED** | 619/619 conditions, 100.0%, current corpus only |
| CLM-CMIR-N24-001 | Current CMIR fully supports observed OCCURS usage | **CONTRADICTED** | 0/2 real OCCURS-array usages succeeded |
| CLM-SRSM-STRUCT-001 | Replacing long CMIR generation with structured semantic decisions improves free-running reconstruction | HYPOTHESIS | to be tested by B3.3 |
| CLM-SRSM-SF-001 | SoftmaxFree SRSM improves cross-context semantic decisions vs Softmax | HYPOTHESIS | to be tested by B3.3, Case E/F |
| CLM-CMIR-N24B-001 | N24B's composite/group type extension represents all real group/OCCURS/REDEFINES declarations at the schema level | **VERIFIED** | 119/119 groups, 2/2 group-OCCURS, 4/4 REDEFINES structurally representable; statement-parser integration and REDEFINES runtime-alias semantics remain a disclosed follow-up |
| CLM-B32-002 | Scheduled/mixed-prefix sampling improved SRSM SoftmaxFree (shifted_l1) seed1 free-running CMIR generation | **CONTRADICTED** | B3.2 SRSM SoftmaxFree seed1 only |
| CLM-B32-003 | A standard Transformer control (same scale, same protocol) achieves stable free-running CMIR generation where SRSM does not | **CONTRADICTED** | B3.2 Transformer seed1 only - had the highest teacher-forced acc (90.26%) of all three yet still parse=0/10 |
| CLM-B32-FINAL | B3.2 long-autoregressive-CMIR path is viable for at least one backbone under the scheduled-sampling protocol | **CONTRADICTED** | all 3 seed1 backbones (SRSM-Softmax/SoftmaxFree, Transformer), identical protocol → formal decision: **B3.2 LONG-AUTOREGRESSIVE-CMIR PATH = NOT SUPPORTED** (see `10_reports/BOOTSTRAP_STEP_B3_2_FINAL_REPORT.md`) |

## Update discipline

- Every new claim gets a unique `CLM-<AREA>-<NNN>` ID, appended to the
  `.jsonl` file (never edited in place once VERIFIED/CONTRADICTED - a
  status change is a NEW line referencing the same claim_id with an
  updated status and the experiment that changed it).
- `CONTRADICTED`/`VERIFIED` claims always cite the specific scope they
  apply to - never generalized beyond what was actually measured.
- `HYPOTHESIS` claims are not acted on as if true; they gate whether an
  experiment is worth running, not a conclusion in themselves.
