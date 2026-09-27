#!/usr/bin/env python3
"""N28 (continued) - training loop for StructuredSRSM over the rendered
N26/N28 corpus.

Scope of THIS pass, disclosed: trains the classification heads
(decision, operation, condition_operator) via multi-task loss,
normalized by active-task count per example (F01/F02), no scheduled
sampling (F03). Pointer heads (source/target/control_target operand
selection) are NOT yet wired into the loss here - implementing them
requires locating each candidate symbol's exact token position in the
rendered input, a separate, more involved step deferred to a follow-up
pass so this one can be verified small first, per the user's explicit
"implement carefully, verify in small steps" instruction.

Also discloses a real corpus gap found while building this: N26's
positive-example builders only used `cmir_node != OPEN` entries from
N21/N22/N23, so EVERY example in the corpus has decision=ACCEPT or
decision=CORRECT - none has decision=OPEN. The OPEN class in
decision_head's vocabulary is therefore never actually trained on by
real examples in this pass. Recorded as a follow-up for N26, not
silently worked around here.
"""
import json
import random
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from tokenizer_utils import SimpleTokenizer  # noqa: E402
from optimizer import configure_optimizers  # noqa: E402
from n28_structured_srsm_model import (  # noqa: E402
    StructuredSRSM, DECISION_VOCAB, OPERATION_VOCAB, CONDITION_OP_VOCAB, OPEN_REASON_VOCAB,
)

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
CORPUS_PATH = FACT_GRAPH / "N28_rendered_corpus.jsonl"
OUT = FACT_GRAPH / "N28_training_smoke_result.json"
CKPT_PATH = FACT_GRAPH.parent.parent / "12_checkpoints" / "n28_structured_scaleup" / "checkpoint.pt"

import string as _string  # noqa: E402

GRAD_CLIP = 1.0  # matches every other training script in this trial (bootstrap_step_a/b/b2/b3*_train.py) - n28 never had it, see D019

DECISION_IDX = {v: i for i, v in enumerate(DECISION_VOCAB)}
OPERATION_IDX = {v: i for i, v in enumerate(OPERATION_VOCAB)}
CONDOP_IDX = {v: i for i, v in enumerate(CONDITION_OP_VOCAB)}
OPEN_REASON_IDX = {v: i for i, v in enumerate(OPEN_REASON_VOCAB)}


def build_vocab(texts):
    pool = "".join(texts) + "<COBOL></COBOL><LOCAL_FACTS></LOCAL_FACTS><DECIDE>"
    pool += _string.ascii_letters + _string.digits + _string.punctuation + " \n\t"
    vocab = sorted(set(pool))
    return SimpleTokenizer(vocab)


def load_corpus():
    examples = []
    for line in open(CORPUS_PATH, encoding="utf-8"):
        examples.append(json.loads(line))
    return examples


def example_labels(ex):
    labels = {}
    if ex.get("decision") in DECISION_IDX:
        labels["decision"] = DECISION_IDX[ex["decision"]]
    if ex.get("operation") in OPERATION_IDX:
        labels["operation"] = OPERATION_IDX[ex["operation"]]
    if ex.get("condition_operator") in CONDOP_IDX:
        labels["condition_operator"] = CONDOP_IDX[ex["condition_operator"]]
    if ex.get("open_reason") in OPEN_REASON_IDX:
        labels["open_reason"] = OPEN_REASON_IDX[ex["open_reason"]]
    return labels


def find_pointer_candidates(text, ex):
    """Locates each candidate symbol's position within the <LOCAL_FACTS>
    segment specifically (not <COBOL>, to avoid ambiguous multiple
    occurrences of a short name inside source code) and returns
    (candidate_positions, correct_index_for_source, correct_index_for_target).

    SCOPE NOTE, disclosed: the current renderer (n28_render_corpus_inputs.py)
    only lists source_operand's and target_operand's OWN fact lines in
    <LOCAL_FACTS> - so this pointer task currently has at most 2 real
    candidates (no distractor symbols), which is a real, narrow limitation,
    not a proper test of selection among many plausible symbols. A richer
    version would render ALL symbols referenced in the enclosing paragraph
    as candidates - not done in this pass; noted as a follow-up."""
    facts_start = text.find("<LOCAL_FACTS>")
    facts_end = text.find("</LOCAL_FACTS>")
    if facts_start == -1 or facts_end == -1:
        return [], None, None
    facts_start += len("<LOCAL_FACTS>\n")

    candidates = []  # list of (name, char_position)
    for name in (ex.get("source_operand"), ex.get("target_operand")):
        if name is None:
            continue
        pos = text.find(name, facts_start, facts_end)
        if pos != -1 and name not in [c[0] for c in candidates]:
            candidates.append((name, pos))

    source_idx = next((i for i, (n, _) in enumerate(candidates) if n == ex.get("source_operand")), None)
    target_idx = next((i for i, (n, _) in enumerate(candidates) if n == ex.get("target_operand")), None)
    positions = [pos for _, pos in candidates]
    return positions, source_idx, target_idx


def training_step(model, optimizer, tokenizer, ex, max_len=2000):
    text = ex["rendered_input"]
    if len(text) > max_len:
        return None  # skip pathologically long ones in this smoke pass, disclosed via skipped_count
    ids = tokenizer.encode(text)
    input_ids = torch.tensor([ids], dtype=torch.long)
    decide_position = len(ids) - 1  # <DECIDE> is always the last rendered token

    labels = example_labels(ex)
    if not labels:
        return None

    optimizer.zero_grad()
    outputs, _ = model(input_ids, decide_position)
    losses = []
    if "decision" in labels:
        losses.append(F.cross_entropy(outputs["decision_logits"].unsqueeze(0),
                                        torch.tensor([labels["decision"]])))
    if "operation" in labels:
        losses.append(F.cross_entropy(outputs["operation_logits"].unsqueeze(0),
                                        torch.tensor([labels["operation"]])))
    positions, source_idx, target_idx = find_pointer_candidates(text, ex)
    positions = [min(p, len(ids) - 1) for p in positions]  # char offset == token index (char-level tokenizer)
    if positions:
        if source_idx is not None:
            scores = model.pointer_scores(outputs["hidden_states"], outputs["decide_hidden"], positions, "source")
            losses.append(F.cross_entropy(scores.unsqueeze(0), torch.tensor([source_idx])))
        if target_idx is not None:
            scores = model.pointer_scores(outputs["hidden_states"], outputs["decide_hidden"], positions, "target")
            losses.append(F.cross_entropy(scores.unsqueeze(0), torch.tensor([target_idx])))
    if "condition_operator" in labels:
        losses.append(F.cross_entropy(outputs["condition_operator_logits"].unsqueeze(0),
                                        torch.tensor([labels["condition_operator"]])))
    if "open_reason" in labels:
        losses.append(F.cross_entropy(outputs["open_reason_logits"].unsqueeze(0),
                                        torch.tensor([labels["open_reason"]])))
    loss = sum(losses) / len(losses)  # F01: normalized by active-task count
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), GRAD_CLIP)
    optimizer.step()
    return loss.item()


def main():
    import os
    torch.manual_seed(20260927)  # fixed seed for reproducible model init, matching this trials established discipline
    examples = load_corpus()
    # N26's program-level train/val/test split (added after discovering
    # N28 had been training on the WHOLE corpus with no held-out data -
    # every prior "mean_loss" number was training loss only, not a
    # generalization measure). This script trains on split=="train"
    # ONLY; N29 evaluates on validation/test separately.
    n_before_split = len(examples)
    examples = [e for e in examples if e.get("split") == "train"]
    print(f"train-split filter: {n_before_split} -> {len(examples)} examples "
          f"(validation/test held out for N29)", flush=True)
    rng = random.Random(20260927)
    rng.shuffle(examples)
    n_smoke = int(os.environ.get("N28_SMOKE_N", "50"))
    max_len_env = int(os.environ.get("N28_MAX_LEN", "2000"))
    examples = [e for e in examples if len(e["rendered_input"]) <= max_len_env]
    smoke_set = examples[:n_smoke]  # small, verified-first subset per the user's instruction
    print(f"smoke_set_size={len(smoke_set)} max_len={max_len_env}", flush=True)

    tokenizer = build_vocab([ex["rendered_input"] for ex in smoke_set])
    config = SRSMConfigPresets.tiny()
    model = StructuredSRSM(config, tokenizer.vocab_size)
    for block in model.model.blocks:
        block.attention.normalization = "softmax"
    optimizer = configure_optimizers(model, learning_rate=1e-3, weight_decay=0.0, betas=(0.9, 0.95))

    n_epochs = int(os.environ.get("N28_EPOCHS", "3"))
    losses = []
    epoch_losses = []
    skipped = 0
    start_epoch, start_i = 0, 0

    # Resumability against the recurring SIGTERM/host-interruption pattern
    # already documented throughout this trial (bootstrap_step_b3_1/b3_2's
    # per-pair provenance resume, .partial_generation.json checkpointing) -
    # this is the same discipline applied to N28's own loop, not present
    # before this scale-up pass. Deterministic because smoke_set is built
    # from a fixed seed + fixed n_smoke/max_len, so the SAME run config
    # reconstructs an identical smoke_set/tokenizer on resume.
    if CKPT_PATH.exists() and os.environ.get("N28_RESUME", "1") == "1":
        ckpt = torch.load(CKPT_PATH, map_location="cpu")
        if ckpt.get("smoke_set_size") == len(smoke_set) and ckpt.get("max_len") == max_len_env:
            model.load_state_dict(ckpt["model_state"])
            optimizer.load_state_dict(ckpt["optimizer_state"])
            losses = ckpt["completed_epoch_losses"]
            start_epoch = ckpt["epoch"]
            start_i = ckpt["next_i"]
            epoch_losses = ckpt.get("in_progress_epoch_losses", [])
            print(f"RESUMED from checkpoint: epoch={start_epoch} next_i={start_i} "
                  f"completed_epochs={len(losses)} in_progress_losses={len(epoch_losses)}", flush=True)
        else:
            print("checkpoint found but config mismatch (smoke_set_size/max_len differ) - starting fresh", flush=True)

    CKPT_PATH.parent.mkdir(parents=True, exist_ok=True)
    CKPT_SAVE_EVERY = int(os.environ.get("N28_CKPT_EVERY", "50"))

    for epoch in range(start_epoch, n_epochs):
        for i, ex in enumerate(smoke_set):
            if epoch == start_epoch and i < start_i:
                continue
            loss = training_step(model, optimizer, tokenizer, ex, max_len=max_len_env)
            if loss is None:
                skipped += 1
                continue
            epoch_losses.append(loss)
            print(f"  epoch={epoch} ex={i} loss={loss:.4f}", flush=True)
            if (i + 1) % CKPT_SAVE_EVERY == 0:
                torch.save({"model_state": model.state_dict(), "optimizer_state": optimizer.state_dict(),
                            "epoch": epoch, "next_i": i + 1, "completed_epoch_losses": losses,
                            "in_progress_epoch_losses": epoch_losses,
                            "smoke_set_size": len(smoke_set), "max_len": max_len_env}, CKPT_PATH)
        losses.append(sum(epoch_losses) / len(epoch_losses) if epoch_losses else None)
        print(f"epoch={epoch} mean_loss={losses[-1]}", flush=True)
        epoch_losses = []
        start_i = 0
        torch.save({"model_state": model.state_dict(), "optimizer_state": optimizer.state_dict(),
                    "epoch": epoch + 1, "next_i": 0, "completed_epoch_losses": losses,
                    "smoke_set_size": len(smoke_set), "max_len": max_len_env}, CKPT_PATH)

    result = {
        "node": "N28-train-smoke",
        "smoke_set_size": len(smoke_set),
        "epochs": n_epochs,
        "epoch_mean_losses": losses,
        "loss_decreased": losses[0] is not None and losses[-1] is not None and losses[-1] < losses[0],
        "skipped_per_epoch": skipped // n_epochs,
        "scope_note": ("classification heads (decision/operation/condition_operator/open_reason) AND "
                        "source/target pointer heads now all trained via the multi-task loss. N26 was "
                        "extended with 80 real decision=OPEN examples (from N21/N23's own unresolved-"
                        "mapping records, reason codes GROUP_LEVEL_COMPOSITE_NOT_MODELED/"
                        "STATEMENT_PARSE_FAILED/FILE_IO_NOT_MODELED - all genuinely observed, none "
                        "invented), so decision_head's OPEN class and open_reason_head now have real "
                        "training signal (previously a disclosed gap: 0 OPEN examples). A real bug was "
                        "found and fixed while widening the corpus: n28_render_corpus_inputs.py never "
                        "rendered N25's own <CANDIDATE> input segment, so a positive and its "
                        "OPERAND_REVERSAL negative twin (same paragraph/target field) rendered to "
                        "BYTE-IDENTICAL input text with contradictory decision labels - the actual cause "
                        "of large per-example loss spikes (up to loss=29) seen before this fix, not model "
                        "instability. After adding <CANDIDATE> rendering (operation/source_operand/"
                        "target_operand/condition_operator of the specific proposal being judged, per "
                        "N25 section 1 and its worked Example 3), conflicting-duplicate input groups fell "
                        "from 67 to 12 (out of 2331 examples; the residual 12 stem from genuine upstream "
                        "N21/N23 fact-capture gaps - some OPEN/CONTROL_FLOW_LOOP entries record no "
                        "distinguishing field at all - disclosed, not silently patched here). "
                        "Gradient clipping (GRAD_CLIP=1.0, matching every sibling training script in "
                        "this trial) was added after that fix (D019); a controlled A/B (identical seed/"
                        "config, clip on vs effectively off) did NOT show a clear reduction in loss-spike "
                        "frequency at n=30/150 steps - kept anyway on ML-engineering-precedent grounds "
                        "(bounds weight-update magnitude), NOT because spike reduction was demonstrated. "
                        "Isolated single-example loss spikes (up to ~50-100 on individual hard examples) "
                        "remain a genuine, disclosed characteristic of single-example (batch=1) SGD on "
                        "this multi-task/multi-class corpus, distinct from the D012 data-bug class of "
                        "spike. Pointer task is still NARROW (at most 2 real candidates per example - "
                        "source_operand and target_operand themselves, no distractor symbols - see "
                        "find_pointer_candidates docstring), a real limitation; richer candidate "
                        "rendering remains a disclosed follow-up. control_target pointer head still "
                        "unused (no PERFORM/CALL examples wired into the loss yet)."),
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps(result, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
