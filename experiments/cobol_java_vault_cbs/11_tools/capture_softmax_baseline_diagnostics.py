#!/usr/bin/env python3
"""
Lightweight retrofit: load an existing Step B (softmax) checkpoint and
capture attention_diagnostics via a single forward pass, without
retraining or re-running the expensive free-generation evaluation.
Needed because the softmax baseline runs predate the diagnostics
instrumentation added for the Step B-SF A/B trial.
"""
import json
import sys
from pathlib import Path

import torch

SRSM_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")
EXP_ROOT = SRSM_ROOT / "experiments" / "cobol_java_vault_cbs"
sys.path.insert(0, str(SRSM_ROOT))
torch.set_num_threads(1)

from config_presets import SRSMConfigPresets  # noqa: E402
from model import SRSMForLM                    # noqa: E402
from tokenizer_utils import SimpleTokenizer     # noqa: E402

TAG_COBOL_OPEN = "<COBOL>\n"
TAG_COBOL_CLOSE = "\n</COBOL>\n"
TAG_JAVA_OPEN = "<JAVA>\n"


def main():
    for seed in (1, 2, 3):
        ckpt_path = EXP_ROOT / "12_checkpoints" / "bootstrap_step_b" / f"srsm_seed{seed}" / "checkpoint.pt"
        ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        tokenizer = SimpleTokenizer(ckpt["tokenizer_vocab"])
        config = SRSMConfigPresets.tiny()
        model = SRSMForLM(config, tokenizer.vocab_size)
        model.load_state_dict(ckpt["state_dict"])
        model.eval()

        val_dir = EXP_ROOT / "dataset" / "validation" / "b033"
        meta = json.load(open(val_dir / "meta.json"))
        cobol_text = (val_dir / "Input.cob").read_text(encoding="utf-8").replace("\r\n", "\n")
        java_text = (val_dir / f"{meta['java_class_name']}.java").read_text(encoding="utf-8").replace("\r\n", "\n")
        prefix = TAG_COBOL_OPEN + cobol_text + TAG_COBOL_CLOSE + TAG_JAVA_OPEN
        full = prefix + java_text
        ids = tokenizer.encode(full)

        with torch.no_grad():
            hidden_states, stats = model.model(torch.tensor([ids], dtype=torch.long), return_stats=True)

        per_block = [b.attention.last_attention_diagnostics for b in model.model.blocks
                     if b.attention.last_attention_diagnostics is not None]
        keys = per_block[0].keys()
        attn_diag = {k: sum(d[k] for d in per_block) / len(per_block) for k in keys}

        result_path = EXP_ROOT / "10_reports" / f"bootstrap_step_b_srsm_seed{seed}.json"
        result = json.load(open(result_path, encoding="utf-8"))
        result["attention_diagnostics"] = attn_diag
        result["attention_diagnostics_retrofit_note"] = (
            "Captured after the fact via capture_softmax_baseline_diagnostics.py "
            "(single forward pass over validation pair b033 using the already-trained "
            "checkpoint) since the original softmax baseline run predates diagnostics "
            "instrumentation. training_wall_seconds and peak_ram_kb were NOT captured "
            "during the original run and are not retroactively available - left absent "
            "rather than fabricated."
        )
        json.dump(result, open(result_path, "w", encoding="utf-8"), indent=2, default=str)
        print(f"seed{seed}: {json.dumps(attn_diag)}")


if __name__ == "__main__":
    main()
