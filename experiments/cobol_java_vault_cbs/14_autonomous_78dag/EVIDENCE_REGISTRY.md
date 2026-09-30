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
| CLM-B32-LONGSER-001 | Long autoregressive CMIR serialization succeeds under the tested B3.2 protocol | **CONTRADICTED** | same evidence as CLM-B32-FINAL, alternate naming used in the interim report |
| CLM-B32-SRSM-001 | B3.2 failure is SRSM-specific | **CONTRADICTED** | within tested scope - Transformer had the highest teacher-forced acc (90.26%) of the three yet failed identically |
| CLM-N21-FUNC-001 | Previous N21 implementation handled all COMPUTE+FUNCTION expressions correctly | **CONTRADICTED** | 19 real COMPUTE statements across 7 programs mis-parsed FUNCTION as a bare variable (D011) |
| CLM-N21-FUNC-002 | Revised N21 implementation handles the 19 identified real FUNCTION-related cases | **VERIFIED** | current regression corpus; N22/N23 re-verified byte-identical, no regression |
| CLM-N25-STRUCT-001 | N25's structured interface can represent ACCEPT/FUNCTION_CALL/CORRECT/OPEN decisions | **VERIFIED** | within current N26 teacher corpus (2214 ACCEPT + 37 CORRECT + 80 OPEN examples) |
| CLM-N28-TRAIN-001 | The corrected structured pipeline can train at >1000-example scale without diverging | OBSERVED | 1059/2331 examples, 1 epoch, mean_loss=0.4257; no acceptance gate defined yet - not a passed gate, just an observation |
| CLM-RDOE-H1 | Structured semantic decisions (vs long autoregressive CMIR) itself improves free-running reconstruction | HYPOTHESIS | tested by RESEARCH-DOE-01; blocked on N29-N36 |
| CLM-RDOE-H2 | SoftmaxFree improves long-range/cross-context decisions specifically (stratified) | HYPOTHESIS | tested by RESEARCH-DOE-02 |
| CLM-RDOE-H3 | Classifier+pointer output structurally eliminates hallucination vs free-text | HYPOTHESIS | tested by RESEARCH-DOE-03; free-text baseline not yet built |
| CLM-RDOE-H4 | Static/GnuCOBOL-derived facts improve a learned model's semantic decision accuracy | HYPOTHESIS | tested by RESEARCH-DOE-04; related to but distinct from N20-N24B's deterministic-mapping success |
| CLM-RDOE-H5 | Integrated LLM+validator+SoftmaxFree+CMIR pipeline improves final behavioral equivalence | HYPOTHESIS | tested by RESEARCH-DOE-05; longest lead time |
| CLM-RDOE-HIR1 | CMIR-mediated lowering beats direct lowering on behavioral equivalence | HYPOTHESIS | tested by RESEARCH-DOE-04; LLVM branch BLOCKED_EXTERNAL (no toolchain) |
| CLM-RDOE-HIR2 | CMIR-mediated lowering beats direct lowering on traceability/auditability | HYPOTHESIS | tested by RESEARCH-DOE-04 |
| CLM-RDOE-HIR3 | Direct lowering may win on performance; CMIR wins on semantic preservation | HYPOTHESIS | tested by RESEARCH-DOE-04 |
| CLM-RDOE-HIR4 | SoftmaxFree SRSM's value is target-language-independent (pre-CMIR semantic layer) | HYPOTHESIS | tested by RESEARCH-DOE-04; most consequential if verified |
| CLM-IR22-001 | The 22-layer model is a reference taxonomy, not a requirement to physically traverse all 22 formats | DEFINITION | - |
| CLM-IR22-002 | The primary verification unit is the inter-layer boundary, not the layer | DEFINITION | - |
| CLM-IR22-003 | CMIR-mediated lowering reduces semantic divergence vs direct LLVM/JVM lowering | HYPOTHESIS | tested by RESEARCH-DOE-04; blocked on LLVM toolchain + direct bytecode emitter |
| CLM-IR22-004 | A downward deterministically sufficient layer exists in the CMIR family | OPEN | tested by IR22-08; do not assume L04 is sufficient |
| CLM-IR22-005 | SoftmaxFree's value is at high-level semantic boundaries, not low-level serialization | HYPOTHESIS | same claim as CLM-RDOE-HIR4 under IR22 naming |
| CLM-IR22-006 | Semantic leakage concentrates in a small subset of boundaries | HYPOTHESIS | tested by IR22-06, needs boundary metrics at scale |
| CLM-IR22-B32-001 | B3.2 proves every individual CMIR layer/boundary is defective | **CONTRADICTED** | B3.2 evaluated the COUPLED long-serialization route only, never isolated an individual boundary - evidence against coupled long-serialization, not against every CMIR layer |
| CLM-N29-001 | N28's decision head generalizes across ACCEPT/CORRECT/OPEN on held-out programs, not just the majority class | **CONTRADICTED** | FALSE_ACCEPT_RATE=1.0, OPEN recall=0.0 on BOTH val (n=230) and test (n=248) - model collapsed to always-predict-ACCEPT; 97% decision "accuracy" is base-rate matching, not discrimination |
| CLM-N29-002 | The 100% false-accept rate is a precise, low-variance estimate | OPEN | only 3-7 minority-class examples per split evaluated - direction (consistent 0% across both splits) is solid, exact rate is not |
| CLM-N29-AUDIT-001 | N28's decision-head collapse is a held-out generalization failure only | **CONTRADICTED** | TRAIN false_accept_rate=1.0 (12/12), TRAIN open_recall=0.0 (0/29) - model fails on its OWN training minority examples too; other heads learn fine (>96%) on the same examples |
| CLM-N29-AUDIT-002 | The collapse stems from a label/masking/index-mismatch bug | **CONTRADICTED** | direct code inspection ruled out label encoding mismatch, active-task dilution (works opposite direction), and split/candidate-pair leakage |
| CLM-N29-AUDIT-003 | decision_head's output is input-dependent | **CONTRADICTED** | 25 inspected TRAIN examples show near-constant decision_logits regardless of true class - converged to a near-prior-matching constant, not learned discrimination; motivates N29-IMB-01 |
| CLM-N29-IMB01-001 | Moderate class-weighted loss (8x/5x) resolves the FALSE_ACCEPT_RATE=1.0/OPEN-recall=0.0 collapse | **CONTRADICTED** | confusion matrices numerically IDENTICAL to unweighted D020 result despite verified genuinely-different model weights; motivates N29-IMB-02 (hard-negative expansion) next |
| CLM-N29-IMB02-001 | Deterministic hard-negative expansion (9.75x more CORRECT examples) resolves the collapse | CONDITIONAL | marginal/asymmetric: test FAR 1.0->0.977 (1/43 first-ever correct catch), validation FAR unchanged (33/33); still critically unsafe - motivates N29-SAFE-01 or a much larger negative corpus next |
| CLM-N29-DIAGA-001 | Architecture lacks sufficient local capacity for ACCEPT/CORRECT/OPEN discrimination | **CONTRADICTED** | balanced 12/12/12 memorization test: 94.4% decision accuracy, FALSE_ACCEPT_RATE=0.0, OPEN recall=91.7% - PASS, rules out fundamental capacity failure |
| CLM-N29-DIAGB-001 | decide_hidden is candidate-blind (no candidate-validity signal) | **CONTRADICTED** | S_cand=0.72(D020)->0.90(D025), not near-zero, increased after hard-negative expansion - points primary suspect to head/objective conditioning, not representation |
| CLM-N29-SAFE01-001 | Two-stage safety-head decomposition materially improves FALSE_ACCEPT_RATE over direct 3-way classification | **SUPPORTED** | FALSE_ACCEPT_RATE 1.0->0.649 (val), 0.977->0.689 (test) - first CONSISTENT cross-split improvement in this line; still far from safe (0.65-0.69 remains unacceptable) |
| CLM-N29-D030-001 | Margin-threshold operating points selected on validation transfer their exact FAR target to test | **CONTRADICTED** | validation FAR 0.19/0.08/0.03/0.0 -> test FAR 0.27/0.22/0.18/0.13 at the SAME frozen tau - real +0.08 to +0.15 generalization gap; thresholding still beats raw argmax on test (0.69->0.13-0.27), mechanism works but exact targets don't transfer |
| CLM-N29-D031-001 | Deterministic symbol-existence validator (V1) meaningfully reduces FAR beyond margin thresholding alone | CONDITIONAL | real reduction at unthresholded op point (0.649->0.541 val, 0.689->0.622 test) but near-zero incremental value once combined with the FAR<=0.10 threshold - substantial overlap; only 1/7 planned rules implemented. Found+fixed a figurative-constant bug (D031b) while building this. |
| CLM-N29-D032-001 | V1 provides complementary safety value beyond the margin gate | **CONTRADICTED** | V\M = 0% on both splits - V1's contribution is entirely subsumed by the margin gate once thresholded |
| CLM-N29-D032-002 | Residual false accepts are a homogeneous set of hard mechanical corruptions | **CONTRADICTED** | residual mixes deliberate corruptions (WRONG_TARGET dominant, 62.5% test) with a genuine OPEN/ambiguity case - two different problems needing different solutions |
| CLM-N29-D033A-001 | A pure PIC/type-compatibility validator (V6) could catch the large majority of WRONG_TARGET/WRONG_SOURCE corruptions | CONDITIONAL | real but partial ceiling: 63.0%/45.2% differ in PIC type (catchable), but 35.2%/54.8% are same-type hard negatives no type check can ever catch - quantifies the genuine relational-reasoning tier |
| CLM-N29-D033B-001 | V6 provides genuine complementary safety value beyond the margin gate | CONDITIONAL | V6\M=3 (test, nonzero) vs V1's 0 on both splits; FAR 0.174->0.109 at 1.0 validator efficiency; asymmetric (V6\M=0 on validation) - promising but unconfirmed on independent data (no fresh holdout available in this 24-program corpus) |

## Update discipline

### SRSM-v3 architecture update (D085)

| Claim ID | Claim | Status | Scope |
|---|---|---|---|
| CLM-SRSMV3-D085-001 | The context-controller prototype reproduces the frozen D079/D080/D082/D084 policy routes | **VERIFIED** | 6 unit tests and four hand-audited fixtures; automated dependency discovery and new-system performance remain open |
| CLM-SRSMV3-D086-001 | The X22 reference implementation enforces registry, sparse routing, non-majority arbitration, complementarity metrics, and the AND kill rule | **VERIFIED** | 8 X22 tests, 14 combined tests; software mechanics only, with no predictive ensemble claim |
| CLM-SRSMV3-D087-001 | X05 is mechanically fixed as the Softmax control and X06-X12 as seven mapped SoftmaxFree logical types | **VERIFIED** | 9 X22 tests, 15 combined tests; design/software contract only, with all predictive benefits still OPEN |
| CLM-SRSMV3-D088-001 | X22-06 finds strict static unique rescues for X07/S15 and X09/S11; no X06-X12 candidate triggers the AND Kill Rule | **VERIFIED** | 176 static mechanism cells and 18 tests; no learned or predictive claim |
| CLM-SRSMV3-D089-001 | DOE-X22-COMP derives F05/Ri/FRR/UR and identifies both distinct rescuers and an X06/X10/X11/X12 redundancy cluster | **VERIFIED** | Immutable D088 static result and 21 tests; dynamic and ensemble value remain open |
| CLM-SRSMV3-D090-001 | DOE-X22-COMP Stage 2 fixes the dynamic complementarity protocol and execution gates before results | **VERIFIED** | Protocol mechanics only; no dynamic training or performance result |

- Every new claim gets a unique `CLM-<AREA>-<NNN>` ID, appended to the
  `.jsonl` file (never edited in place once VERIFIED/CONTRADICTED - a
  status change is a NEW line referencing the same claim_id with an
  updated status and the experiment that changed it).
- `CONTRADICTED`/`VERIFIED` claims always cite the specific scope they
  apply to - never generalized beyond what was actually measured.
- `HYPOTHESIS` claims are not acted on as if true; they gate whether an
  experiment is worth running, not a conclusion in themselves.
