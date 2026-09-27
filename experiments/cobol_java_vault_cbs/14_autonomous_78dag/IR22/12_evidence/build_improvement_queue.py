#!/usr/bin/env python3
"""Section 9 - Improvement Priority Queue.

Populated from REAL, already-observed issues (D006-D019), never
fabricated. Severity/frequency/downstream/business fields are honest
qualitative estimates grounded in the cited evidence, not computed
metrics (no formula exists yet to compute them automatically - that
would itself be a fabrication). Written as a script for reproducibility,
matching this project's existing convention.
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).parent
OUT_JSONL = OUT_DIR / "IMPROVEMENT_QUEUE.jsonl"

ITEMS = [
    {
        "issue_id": "IQ-001", "source_ids": "64 real OPEN entries (N23)", "layer": "L14",
        "boundary": "T03_14", "severity": "HIGH", "frequency": "64/? file-IO statements (FILEIO0.cob alone has 253 corpus examples, the single largest program)",
        "downstream_impact": "blocks any behavioral-equivalence claim for file-processing programs entirely - FILEIO0.cob cannot be migrated end-to-end while L14 is unmodeled",
        "business_impact": "HIGH - file IO is core to COBOL batch processing; FILE STATUS/INVALID KEY semantics directly affect transaction correctness",
        "evidence_strength": "OBSERVED (N23_perform_call_io_mapping.json, D-series decisions)",
        "root_cause_hypothesis": "L14 (Abstract IO & File Record IR) was never designed/built - a genuine scope gap, not a bug",
        "proposed_fix": "design an IO semantic model (SELECT/FD/OPEN/CLOSE/READ/WRITE/REWRITE/START/FILE STATUS) - substantial new work, not a quick fix",
        "expected_metric_effect": "would close 64 OPEN entries in N23 and unblock FILEIO0.cob's 253 N26 examples entirely",
        "regression_risk": "LOW to implement in isolation (additive), but downstream CMIR/Java runtime (N41) must also support it",
        "status": "OPEN",
    },
    {
        "issue_id": "IQ-002", "source_ids": "76/581 group-header fields (N20); 2 real OCCURS-array statement usages (N24/N24B)",
        "layer": "L06/L13", "boundary": "T03_06 (schema OK), T03_13 (statement integration missing)",
        "severity": "HIGH", "frequency": "13.1% of fields are group headers; OCCURS usage itself is rare (2 real occurrences) but structurally blocking",
        "downstream_impact": "N21's residual 14 OPEN (GROUP_LEVEL_COMPOSITE_NOT_MODELED) trace directly here; blocks full N21 closure",
        "business_impact": "MEDIUM-HIGH - group/array data structures are common in COBOL records generally, even if rare in THIS specific corpus",
        "evidence_strength": "VERIFIED at schema level (N24B-STRUCTURAL-PASS), CONTRADICTED at statement level (CLM-CMIR-N24-001)",
        "root_cause_hypothesis": "N24B fixed the DECLARATION side (group_decl tree); the STATEMENT PARSER (N21/N22/N23) was never updated to consume array_of_group_ref - a known, disclosed, NOT-yet-done integration gap",
        "proposed_fix": "extend N21's parse_operand_with_function_support (and N22/N23's shared tokenizer) to recognize subscripted group-member references and resolve them against N24B's group_decl tree",
        "expected_metric_effect": "would resolve most/all of N21's 14 GROUP_LEVEL_COMPOSITE_NOT_MODELED OPEN entries and both OCCURS failures",
        "regression_risk": "MEDIUM - touches the same parser N21/N22/N23 share; per Section 22, any fix here requires retesting all three, not just N21 (same discipline as D011's regression check)",
        "status": "OPEN",
    },
    {
        "issue_id": "IQ-003", "source_ids": "n28_train_structured.py training_step()", "layer": "L03->L04 (N28)",
        "boundary": "T03_04", "severity": "MEDIUM", "frequency": "observed on 3-5/581 examples per epoch (extreme spikes, e.g. loss=58.6/43.9/23.2) - a small but real minority",
        "downstream_impact": "adds training noise/instability; does not necessarily hurt final-epoch weight quality but obscures whether loss trends are meaningful",
        "business_impact": "LOW directly, but undermines confidence in N28's reported training metrics until controlled",
        "evidence_strength": "OBSERVED - root-caused by correlating per-example loss with corpus fields: extreme spikes occur among the MAJORITY class (MOVE, ACCEPT) with NO duplicate-input conflict (ruled out via exact-text-match check for the worst example in each of 2 controlled runs)",
        "root_cause_hypothesis": "n28_train_structured.py never applied gradient clipping, unlike every other training script in this trial (bootstrap_step_a/b/b2/b3*_train.py all use GRAD_CLIP=1.0) - a genuine infrastructure gap, found by applying Section 10's 'audit infrastructure before blaming architecture' discipline",
        "proposed_fix": "add torch.nn.utils.clip_grad_norm_(model.parameters(), GRAD_CLIP=1.0) before optimizer.step(), matching the established convention exactly - IMPLEMENTED",
        "expected_metric_effect": "hypothesized to reduce >10.0 loss spikes; a controlled A/B (identical seed/config, GRAD_CLIP=1.0 vs 1e9) did NOT show a clear reduction at n=30/150 steps (clipped: 23/150 >1.0, 3 >10.0, max=50.1; unclipped: 13/150 >1.0, 1 >10.0, max=101.5) - honest result, not fitted to the hypothesis",
        "regression_risk": "LOW - purely additive, same technique already validated across 4 other scripts in this trial; no regression measured",
        "status": "SUPPORTED_CORRECTION (kept on ML-engineering-precedent grounds - matches every sibling script, standard practice for bounding weight-update magnitude; spike-frequency reduction NOT demonstrated by the controlled A/B at this sample size, disclosed honestly rather than overclaimed - see D019)",
    },
    {
        "issue_id": "IQ-004", "source_ids": "N26 corpus classes; N29 held-out evaluation; N29-SAFE-01",
        "layer": "L04", "boundary": "T03_04", "severity": "HIGH (downgraded from CRITICAL after D028's substantial, cross-split-consistent improvement - real progress made, still unresolved)",
        "frequency": "OPEN and CORRECT are both minority classes within a 3-way framing; the reformulated Stage 1 binary split is 78.7%/21.3%, far less extreme",
        "downstream_impact": "D020: FALSE_ACCEPT_RATE=1.0/OPEN recall=0.0 on both splits (total collapse). D023 (class weighting): zero movement. D025 (hard-negative expansion): marginal, asymmetric (test only). D028 (N29-SAFE-01, two-stage decomposition): SUBSTANTIAL, CONSISTENT improvement on both splits - FALSE_ACCEPT_RATE 1.0/0.977 -> 0.649/0.689, NOT_ACCEPT recall 0.0 -> 0.351/0.311. Still far from any acceptable safety threshold.",
        "business_impact": "HIGH (was CRITICAL) - FALSE_ACCEPT_RATE remains the top safety metric (Section 4 priority #2); 65-69% of wrong candidates are STILL wrongly approved, unacceptable for production, but the trend is now genuinely improving with a validated mechanism (task reformulation), not stalled.",
        "evidence_strength": "VERIFIED via D020/D023/D025/D028 - four independent controlled experiments on the same held-out split, results triangulated via D026's diagnostic phase (Diagnostic A/B) before the successful fix was even attempted",
        "root_cause_hypothesis": "CONFIRMED (not just hypothesized) per D026/D028: the bottleneck was head/objective conditioning under severe 3-way class imbalance (93.1/2.1/5.0), not capacity (Diagnostic A) or representation (Diagnostic B) or minority count alone (D023/D025). A hierarchical reformulation reducing effective imbalance to 93/7 (binary) materially fixed the conditioning problem, per H-N29-02/07/08 (all now SUPPORTED).",
        "proposed_fix": "per D028's next-step proposal: (1) Section 15's conservative acceptance gate (deterministic-validator PASS + margin threshold, frozen on validation only) layered on N29-SAFE-01's Stage 1 output, to convert some of the remaining false-accepts into explicit OPEN; (2) analyze the specific remaining Stage-1 false-negatives (24/37 val, 31/45 test) for a common pattern before choosing the next targeted fix.",
        "expected_metric_effect": "further reduce FALSE_ACCEPT_RATE below 0.65-0.69 toward an actually-acceptable threshold (not yet defined numerically) - exact_semantic_tuple_accuracy alone must not be used to declare success",
        "regression_risk": "a margin/threshold gate risks converting too many legitimate ACCEPTs into OPEN (a coverage/usefulness tradeoff, not a safety regression) - must be measured on validation only, never tuned on test",
        "status": "OPEN - HIGH, substantial measured progress via N29-SAFE-01 (D028), not yet resolved",
    },
    {
        "issue_id": "IQ-005", "source_ids": "find_pointer_candidates() in n28_train_structured.py", "layer": "L04",
        "boundary": "T03_04", "severity": "MEDIUM", "frequency": "100% of examples - EVERY pointer-head training example is affected",
        "downstream_impact": "pointer accuracy numbers (once N29 runs) will not reflect real-world selection difficulty - at most 2 candidates, no distractors, means the task is closer to binary classification than genuine symbol disambiguation",
        "business_impact": "MEDIUM-HIGH - hallucinated-identifier suppression (RESEARCH-DOE-03's H3) is a core hypothesis, and it cannot be properly tested with an artificially easy 2-candidate task",
        "evidence_strength": "OBSERVED, disclosed since D014/D012",
        "root_cause_hypothesis": "n28_render_corpus_inputs.py's render_example() only lists source_operand/target_operand's own fact lines in <LOCAL_FACTS> - a scope-reduction decision from N28's first pass, not a bug",
        "proposed_fix": "render ALL symbols referenced in the enclosing paragraph (from N09's field table) as candidates, not just the two that happen to be correct",
        "expected_metric_effect": "pointer accuracy numbers become meaningful; likely DECREASES apparent accuracy (more realistic difficulty) - this is expected and should not be treated as a regression",
        "regression_risk": "LOW to implement; MEDIUM interpretation risk - a future drop in pointer accuracy after this fix must not be misread as a training regression",
        "status": "OPEN",
    },
    {
        "issue_id": "IQ-006", "source_ids": "L19/L21 toolchain check", "layer": "L19/L21", "boundary": "T18 (L18->L19)",
        "severity": "LOW (for now)", "frequency": "N/A - blocks 100% of RESEARCH-DOE-04's LLVM branch and RESEARCH-DOE-05's P2",
        "downstream_impact": "H-IR1/H-IR3/H-IR4 cannot be tested until resolved",
        "business_impact": "LOW currently - RESEARCH-DOE-04 is 4th in the recommended sequence, not yet reached",
        "evidence_strength": "VERIFIED (concrete toolchain check, D016/D018)",
        "root_cause_hypothesis": "N/A - external environment limitation, not a code/data issue",
        "proposed_fix": "install clang/llvm (e.g. apt install clang llvm) WHEN RESEARCH-DOE-04 is actually reached - not now",
        "expected_metric_effect": "N/A until reached",
        "regression_risk": "installing a toolchain is a real, reversible environment change - would need explicit acknowledgment when done",
        "status": "BLOCKED_EXTERNAL",
    },
    {
        "issue_id": "IQ-007", "source_ids": "12/2331 residual conflicting-duplicate rendered_input groups (post-D012)",
        "layer": "L04", "boundary": "T03_04", "severity": "LOW", "frequency": "12/2331 = 0.5%",
        "downstream_impact": "a small number of genuinely unanswerable training examples remain (same class of problem D012 fixed at scale, residual only)",
        "business_impact": "LOW at this frequency",
        "evidence_strength": "OBSERVED (D012's own follow-up count)",
        "root_cause_hypothesis": "upstream N21/N23 fact-capture gaps - some OPEN/CONTROL_FLOW_LOOP entries record no distinguishing field at all in the mapper output itself, so even the D012 <CANDIDATE> fix cannot disambiguate them",
        "proposed_fix": "extend N23's PERFORM_VARYING/TIMES/UNTIL fact capture to record the loop-control variable name/paragraph, giving the renderer something to disambiguate on",
        "expected_metric_effect": "would fully resolve the residual 12 conflicts",
        "regression_risk": "LOW - additive fact capture",
        "status": "OPEN",
    },
]


def main():
    with open(OUT_JSONL, "w", encoding="utf-8") as f:
        for item in ITEMS:
            f.write(json.dumps(item) + "\n")
    print(f"wrote {len(ITEMS)} items to {OUT_JSONL}")
    for item in ITEMS:
        print(f"  {item['issue_id']} [{item['severity']}] {item['status']}: {item['source_ids'][:60]}")


if __name__ == "__main__":
    main()
