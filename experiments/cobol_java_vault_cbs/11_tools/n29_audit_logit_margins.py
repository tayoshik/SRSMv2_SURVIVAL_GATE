#!/usr/bin/env python3
"""Phase N29-AUDIT continued: inspect raw decision_logits for known TRAIN
OPEN/CORRECT examples, to distinguish "severe collapse" (huge negative
margin, near-saturated) from "mild majority bias" (small margin,
correctable by reweighting) - per Master Instruction Section 11's
mandate to check per-class logits/margins before concluding root cause.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))
import torch
import random

from config_presets import SRSMConfigPresets
from n28_structured_srsm_model import StructuredSRSM, DECISION_VOCAB
from n28_train_structured import load_corpus
from n29_structured_eval import rebuild_train_tokenizer, CKPT_PATH

DECISION_IDX = {v: i for i, v in enumerate(DECISION_VOCAB)}


def main():
    n_smoke, max_len_env = 581, 1500
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    tokenizer = rebuild_train_tokenizer(n_smoke, max_len_env)
    config = SRSMConfigPresets.tiny()
    model = StructuredSRSM(config, tokenizer.vocab_size)
    for block in model.model.blocks:
        block.attention.normalization = "softmax"
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    examples = load_corpus()
    examples = [e for e in examples if e.get("split") == "train"]
    rng = random.Random(20260927)
    rng.shuffle(examples)
    examples = [e for e in examples if len(e["rendered_input"]) <= max_len_env]
    smoke_set = examples[:n_smoke]

    open_examples = [e for e in smoke_set if e.get("decision") == "OPEN"][:10]
    correct_examples = [e for e in smoke_set if e.get("decision") == "CORRECT"][:10]
    accept_examples = [e for e in smoke_set if e.get("decision") == "ACCEPT"][:5]

    print(f"ACCEPT idx={DECISION_IDX['ACCEPT']} CORRECT idx={DECISION_IDX['CORRECT']} OPEN idx={DECISION_IDX['OPEN']}")
    for label, group in [("OPEN", open_examples), ("CORRECT", correct_examples), ("ACCEPT(control)", accept_examples)]:
        print(f"\n=== {label} examples (true decision) ===")
        for ex in group:
            text = ex["rendered_input"]
            ids = tokenizer.encode(text)
            input_ids = torch.tensor([ids], dtype=torch.long)
            decide_position = len(ids) - 1
            with torch.no_grad():
                outputs, _ = model(input_ids, decide_position)
            logits = outputs["decision_logits"]
            probs = torch.softmax(logits, dim=-1)
            true_idx = DECISION_IDX[ex["decision"]]
            margin = (logits[DECISION_IDX["ACCEPT"]] - logits[true_idx]).item()
            print(f"  {ex['example_id']} logits={logits.tolist()} probs={[round(p,4) for p in probs.tolist()]} "
                  f"true={ex['decision']} margin(ACCEPT-true)={margin:.3f}")


if __name__ == "__main__":
    main()
