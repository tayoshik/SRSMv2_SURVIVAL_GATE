#!/usr/bin/env python3
"""DOE-4F (D070) Step 1 - Stage-1 paired scenario dataset builder.

Builds the 2^3 (C x D x E) = 8 evaluation scenarios, per admitted
Hard-family (B+) positive/negative pair, for BOTH candidate members -
16 rendered texts per blocking pair. Does NOT require trained models
(S*/T* champions) - pure text/rendering engineering, so it can proceed
in parallel while DOE-3R (D068) trains in the background.

Admission gate extends D043's admit_pair() (WRONG_CONDITION,
SAME_PARENT_WRONG_TARGET) to the two additional Hard families named in
D070: OPERAND_REVERSAL and WRONG_SOURCE. Their corpus schema was
directly inspected before writing this (not assumed): both carry
corrupted_from_example_id (positive twin) and family-specific
candidate_* fields exactly like the two already-handled families, so
the same general admission pattern applies with family-specific
single-mutation checks.

Factor C (Position): C- Near = no trailing filler (baseline
rendering). C+ Far = filler inserted between the candidate line and
<DECIDE>, reusing D052/DOE-2's trailing-filler technique - pushes the
corrupted field further from the readout position without touching
its content.

Factor D (Context Interference): D- Clean = baseline. D+ = a REAL
paragraph from a DIFFERENT, unrelated source program (never
fabricated text) spliced into the COBOL segment after the example's
own paragraph text - realistic, decision-irrelevant, deterministically
selected.

Factor E (Context Length): E- Short = baseline. E+ Long = a REAL
paragraph from a different unrelated program PREPENDED before the
example's own paragraph text (inside <COBOL>...</COBOL>), increasing
total sequence length and prefix length WITHOUT changing the
candidate-field-to-<DECIDE> distance (that is Factor C's job alone) -
keeping the two factors independently manipulable.

Cells that would exceed MAX_LEN after transformation are recorded as
NOT_APPLICABLE, never silently dropped or fabricated.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from n28_train_structured import load_corpus  # noqa: E402
from n28_render_corpus_inputs import (  # noqa: E402
    build_paragraph_cache, render_example, TAG_COBOL_OPEN, TAG_COBOL_CLOSE, TAG_DECIDE)
from n29_safe01_train import MAX_LEN  # noqa: E402
from n29_d043_hard_pair_corpus import pic_category  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
DOE_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/DOE_DOM22_FACTORIAL")
OUT = DOE_ROOT / "01_DATASET" / "DOE4F_stage1_dataset.jsonl"
PREREG_OUT = DOE_ROOT / "00_PREREG" / "DOE4F_stage1_admitted_pairs.json"

HARD_FAMILIES = ("WRONG_CONDITION", "SAME_PARENT_WRONG_TARGET", "OPERAND_REVERSAL", "WRONG_SOURCE")

FILLER = "x" * 30  # same filler convention as D052/DOE-2, for Factor C (position)
DE_FILLER_CHARS = 150  # Factor D/E filler size cap - kept modest (comparable in
# spirit to Factor C's 30-char filler) so LONG+INTERFERENCE combined does not
# structurally exceed MAX_LEN for most base examples. A first attempt at this
# script used the full filler paragraph (~460 chars) and found only 3/94
# admitted pairs retained all 8 scenario cells within MAX_LEN=1500 - this cap
# is the fix, disclosed here rather than silently applied.


def admit_pair_extended(pos, neg, family, field_by_name):
    """D043's admit_pair(), extended with OPERAND_REVERSAL/WRONG_SOURCE
    branches (their schema verified by direct inspection before writing
    this - both carry corrupted_from_example_id + family-specific
    candidate_* fields, matching the existing two families' pattern)."""
    checks = {}
    checks["1_positive_deterministically_correct"] = (pos.get("decision") == "ACCEPT")
    checks["2_negative_deterministically_wrong"] = (neg.get("decision") in ("CORRECT", "OPEN"))
    checks["3_same_source_context"] = (pos.get("source_path") == neg.get("source_path")
                                        and pos.get("paragraph") == neg.get("paragraph"))
    if family == "WRONG_CONDITION":
        checks["4_single_semantic_mutation"] = (neg.get("candidate_condition_operator") is not None
                                                  and neg.get("candidate_condition_operator") != pos.get("condition_operator"))
    elif family == "SAME_PARENT_WRONG_TARGET":
        checks["4_single_semantic_mutation"] = (neg.get("candidate_target_operand") != pos.get("target_operand")
                                                  and neg.get("candidate_source_operand", pos.get("source_operand")) == pos.get("source_operand"))
    elif family == "OPERAND_REVERSAL":
        checks["4_single_semantic_mutation"] = (neg.get("candidate_source_operand") == pos.get("target_operand")
                                                  and neg.get("candidate_target_operand") == pos.get("source_operand"))
    elif family == "WRONG_SOURCE":
        checks["4_single_semantic_mutation"] = (neg.get("candidate_source_operand") != pos.get("source_operand")
                                                  and neg.get("candidate_target_operand", pos.get("target_operand")) == pos.get("target_operand"))
    else:
        checks["4_single_semantic_mutation"] = False
    checks["5_rendering_differs"] = (pos.get("rendered_input") != neg.get("rendered_input"))
    checks["6_no_label_inversion"] = (pos.get("decision") != neg.get("decision"))
    checks["7_same_split_no_leakage"] = (pos.get("split") == neg.get("split"))
    checks["8_stratified_family_tagged"] = family in HARD_FAMILIES
    checks["9_not_trivial_invalid_symbol"] = (neg.get("error_type") != "INVALID_SYMBOL")
    checks["10_provenance_preserved"] = bool(pos.get("example_id") and neg.get("example_id")
                                               and neg.get("corrupted_from_example_id") == pos.get("example_id"))
    admitted = all(checks.values())
    return admitted, checks


def find_admitted_pairs(all_examples, field_by_name):
    by_id = {e["example_id"]: e for e in all_examples}
    candidates = []
    for ex in all_examples:
        et = ex.get("error_type")
        if et == "WRONG_CONDITION":
            candidates.append((ex, "WRONG_CONDITION"))
        elif et == "WRONG_TARGET":
            program = ex.get("source_path")
            fields = field_by_name.get(program, {})
            true_field = fields.get(ex.get("target_operand"))
            cand_field = fields.get(ex.get("candidate_target_operand"))
            if (true_field is not None and cand_field is not None
                    and pic_category(true_field) == pic_category(cand_field)
                    and true_field.get("parent") == cand_field.get("parent")):
                candidates.append((ex, "SAME_PARENT_WRONG_TARGET"))
        elif et == "OPERAND_REVERSAL":
            candidates.append((ex, "OPERAND_REVERSAL"))
        elif et == "WRONG_SOURCE":
            candidates.append((ex, "WRONG_SOURCE"))

    pairs, rejected = [], []
    for neg, family in candidates:
        pos = by_id.get(neg.get("corrupted_from_example_id"))
        if pos is None:
            rejected.append({"neg_id": neg["example_id"], "family": family, "reason": "no_positive_twin"})
            continue
        admitted, checks = admit_pair_extended(pos, neg, family, field_by_name)
        record = {"positive_id": pos["example_id"], "negative_id": neg["example_id"], "family": family,
                   "split": pos.get("split"), "checks": checks, "admitted": admitted}
        (pairs if admitted else rejected).append(record)
    return pairs, rejected, by_id


def build_scenario(pos_ex, neg_ex, para_text, field_by_name, position, interference, length, filler_para_text):
    """Returns (pos_text, neg_text, applicable: bool, reason) for one
    (C,D,E) scenario, re-rendered from source via render_example() so
    Factor C/D/E transformations are applied identically & independently
    to both pair members."""
    def transform(ex):
        base = render_example(ex, para_text, field_by_name)
        text = base
        if length == "LONG" and filler_para_text:
            text = text.replace(TAG_COBOL_OPEN, TAG_COBOL_OPEN + filler_para_text + "\n", 1)
        if interference == "INTERFERENCE" and filler_para_text:
            text = text.replace(TAG_COBOL_CLOSE, "\n" + filler_para_text + TAG_COBOL_CLOSE, 1)
        if position == "FAR":
            text = text.replace(TAG_DECIDE, f"{FILLER}\n{TAG_DECIDE}", 1)
        return text

    pos_text = transform(pos_ex)
    neg_text = transform(neg_ex)
    if len(pos_text) > MAX_LEN or len(neg_text) > MAX_LEN:
        return None, None, False, f"exceeds MAX_LEN ({len(pos_text)}/{len(neg_text)} > {MAX_LEN})"
    return pos_text, neg_text, True, None


def main():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    para_text, field_by_name = build_paragraph_cache(n09)

    all_examples = load_corpus()
    pairs, rejected, by_id = find_admitted_pairs(all_examples, field_by_name)

    by_family = {}
    for p in pairs:
        by_family[p["family"]] = by_family.get(p["family"], 0) + 1
    print(f"admitted Hard-family pairs: {len(pairs)}  rejected: {len(rejected)}  by_family={by_family}", flush=True)

    PREREG_OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump({"admitted_pairs": pairs, "rejected": rejected, "by_family": by_family},
               open(PREREG_OUT, "w", encoding="utf-8"), indent=2)
    print("wrote:", PREREG_OUT)

    # Deterministic filler-paragraph source for Factor D/E: the first
    # paragraph of a different, fixed, unrelated program - same real
    # program text reused for every scenario, so any effect is
    # attributable to the FACTOR, not to which filler text was chosen.
    filler_program = None
    filler_para = None
    for prog, paras in para_text.items():
        for pname, ptext in paras.items():
            if ptext.strip():
                filler_program, filler_para, filler_text_full = prog, pname, ptext
                break
        if filler_program:
            break
    filler_text = filler_text_full[:DE_FILLER_CHARS]
    print(f"filler paragraph: {filler_program}/{filler_para} "
          f"({len(filler_text_full)} chars full, truncated to {len(filler_text)})", flush=True)

    scenarios = []
    n_applicable = 0
    n_not_applicable = 0
    for pair in pairs:
        pos_ex = by_id[pair["positive_id"]]
        neg_ex = by_id[pair["negative_id"]]
        if pos_ex.get("source_path") == filler_program:
            continue  # never use the example's own program as its own "irrelevant" filler
        for position in ("NEAR", "FAR"):
            for interference in ("CLEAN", "INTERFERENCE"):
                for length in ("SHORT", "LONG"):
                    pos_text, neg_text, applicable, reason = build_scenario(
                        pos_ex, neg_ex, para_text, field_by_name, position, interference, length, filler_text)
                    rec = {
                        "positive_id": pair["positive_id"], "negative_id": pair["negative_id"],
                        "family": pair["family"], "split": pair["split"],
                        "position": position, "interference": interference, "length": length,
                        "applicable": applicable, "reason": reason,
                        "positive_rendered_input": pos_text, "negative_rendered_input": neg_text,
                    }
                    scenarios.append(rec)
                    if applicable:
                        n_applicable += 1
                    else:
                        n_not_applicable += 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        for rec in scenarios:
            f.write(json.dumps(rec) + "\n")

    print(f"scenarios written: {len(scenarios)} (applicable={n_applicable}, not_applicable={n_not_applicable})", flush=True)
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
