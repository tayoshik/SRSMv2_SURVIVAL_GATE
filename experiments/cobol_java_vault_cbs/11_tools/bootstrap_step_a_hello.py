#!/usr/bin/env python3
"""
Bootstrap Step A: hello.cob -> Hello.java single-pair memorization test.

Does NOT modify any SRSM architecture file (config.py, model.py, attention.py,
regularity_monitor.py, renewal_kernel.py, k41_scaling.py, leray_hopf.py).
Uses SRSMForLM / SRSMConfigPresets.tiny() exactly as they exist in the trial
repository, with random initialization (no needle checkpoint is loaded).

Usage (run from inside the venv_bootstrap Python, WSL):
    python bootstrap_step_a_hello.py --model srsm --seed 1
    python bootstrap_step_a_hello.py --model transformer --seed 1
"""
import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

SRSM_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")
EXP_ROOT = SRSM_ROOT / "experiments" / "cobol_java_vault_cbs"
sys.path.insert(0, str(SRSM_ROOT))

from config_presets import SRSMConfigPresets          # noqa: E402
from model import SRSMForLM                             # noqa: E402
from tokenizer_utils import create_char_tokenizer        # noqa: E402
from optimizer import configure_optimizers                # noqa: E402
from quick_train import VanillaTransformerLM              # noqa: E402  (existing tiny Transformer baseline)

COBOL_PATH = EXP_ROOT / "04_srsm_input" / "bootstrap_step_a" / "hello.cob"
JAVA_REF_PATH = EXP_ROOT / "04_srsm_input" / "bootstrap_step_a" / "reference" / "Hello.java"
COBOL_ORACLE_STDOUT = EXP_ROOT / "03_oracle" / "bootstrap_step_a" / "cobol_stdout.bin"

TAG_COBOL_OPEN = "<COBOL>\n"
TAG_COBOL_CLOSE = "\n</COBOL>\n"
TAG_JAVA_OPEN = "<JAVA>\n"
TAG_JAVA_CLOSE = "\n</JAVA>"

MAX_STEPS = 3000
LOG_EVERY = 50
GRAD_CLIP = 1.0


def lf_normalize(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def set_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def build_sequences():
    cobol_text = lf_normalize(COBOL_PATH.read_text(encoding="utf-8"))
    java_text = lf_normalize(JAVA_REF_PATH.read_text(encoding="utf-8"))
    prefix = TAG_COBOL_OPEN + cobol_text + TAG_COBOL_CLOSE + TAG_JAVA_OPEN
    target = java_text + TAG_JAVA_CLOSE
    full = prefix + target
    return cobol_text, java_text, prefix, target, full


def get_logits(model, model_kind: str, input_ids: torch.Tensor):
    if model_kind == "srsm":
        hidden_states, stats = model.model(input_ids, return_stats=True)
        logits = model.lm_head(hidden_states)
        return logits, stats
    else:
        out = model(input_ids)
        return out["logits"], None


def avg_stats(stats_list):
    if not stats_list:
        return {"Q": "NOT_AVAILABLE", "tau": "NOT_AVAILABLE", "laminar_fraction": "NOT_AVAILABLE"}
    qs = [s.mean_q for s in stats_list]
    taus = [s.mean_tau for s in stats_list]
    lams = [s.frac_laminar for s in stats_list]
    return {
        "Q": sum(qs) / len(qs),
        "tau": sum(taus) / len(taus),
        "laminar_fraction": sum(lams) / len(lams),
    }


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [i] + [0] * lb
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[lb]


def first_mismatch(ref: str, gen: str):
    n = min(len(ref), len(gen))
    for i in range(n):
        if ref[i] != gen[i]:
            return i, ref[i], gen[i]
    if len(ref) != len(gen):
        return n, (ref[n] if n < len(ref) else "<EOF>"), (gen[n] if n < len(gen) else "<EOF>")
    return None, None, None


def run_java(java_src: str, workdir: Path):
    workdir.mkdir(parents=True, exist_ok=True)
    src_path = workdir / "Hello.java"
    src_path.write_text(java_src, encoding="utf-8")
    compile_proc = subprocess.run(
        ["javac", "Hello.java"], cwd=str(workdir), capture_output=True, text=True, timeout=60
    )
    result = {
        "compile_returncode": compile_proc.returncode,
        "compile_stderr": compile_proc.stderr,
        "compile_pass": compile_proc.returncode == 0,
        "execute_pass": False,
        "execute_returncode": None,
        "stdout_bytes_hex": None,
        "stdout_matches_oracle": False,
    }
    if not result["compile_pass"]:
        return result
    run_proc = subprocess.run(
        ["java", "Hello"], cwd=str(workdir), capture_output=True, timeout=60
    )
    result["execute_returncode"] = run_proc.returncode
    result["execute_pass"] = run_proc.returncode == 0
    (workdir / "stdout.bin").write_bytes(run_proc.stdout)
    (workdir / "stderr.txt").write_bytes(run_proc.stderr)
    result["stdout_bytes_hex"] = run_proc.stdout.hex()
    oracle_bytes = COBOL_ORACLE_STDOUT.read_bytes()
    result["stdout_matches_oracle"] = (run_proc.stdout == oracle_bytes) and (run_proc.returncode == 0)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["srsm", "transformer"], required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--weight_decay", type=float, default=0.0)
    ap.add_argument("--max_steps", type=int, default=MAX_STEPS)
    ap.add_argument("--normalization", choices=["softmax", "shifted_l1"], default="softmax")
    args = ap.parse_args()

    set_seed(args.seed)

    log_dir = EXP_ROOT / "09_logs" / "bootstrap_step_a"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"training_{args.model}_seed{args.seed}.log"
    log_f = open(log_path, "w", encoding="utf-8")

    def log(msg):
        print(msg)
        log_f.write(msg + "\n")
        log_f.flush()

    log(f"=== Bootstrap Step A | model={args.model} seed={args.seed} ===")
    log(f"config source: SRSMConfigPresets.tiny() from {SRSM_ROOT}/config_presets.py (NOT guessed)")

    cobol_text, java_text, prefix, target, full = build_sequences()
    tokenizer = create_char_tokenizer([full])
    vocab_size = tokenizer.vocab_size

    # --- Phase 8: tokenizer round-trip and vocab coverage checks ---
    required_substrings = [cobol_text, java_text, "<COBOL>", "</COBOL>", "<JAVA>", "</JAVA>", "\n", " "]
    missing_chars = set()
    for s in required_substrings:
        for ch in s:
            if ch not in tokenizer.char_to_idx:
                missing_chars.add(ch)
    roundtrip_ok = tokenizer.decode(tokenizer.encode(full)) == full
    log(f"vocab_size = {vocab_size}")
    log(f"missing_required_chars = {sorted(missing_chars)}")
    log(f"tokenizer_roundtrip_pass = {roundtrip_ok}")
    if not roundtrip_ok or missing_chars:
        log("BOOTSTRAP_TOKENIZER_FAILURE")
        json.dump({"status": "BOOTSTRAP_TOKENIZER_FAILURE", "missing_chars": sorted(missing_chars),
                   "roundtrip_ok": roundtrip_ok}, open(log_dir / f"result_{args.model}_seed{args.seed}.json", "w"))
        return

    input_ids_list = tokenizer.encode(full)
    target_start = len(prefix)  # char-level tokenizer: token index == char index
    input_token_count = len(tokenizer.encode(prefix))
    target_token_count = len(tokenizer.encode(target))
    full_token_count = len(input_ids_list)
    log(f"input_token_count(prefix) = {input_token_count}")
    log(f"target_token_count = {target_token_count}")
    log(f"full_sequence_token_count = {full_token_count}")
    assert input_token_count == target_start, "char-level tokenizer index mismatch"

    device = torch.device("cpu")
    input_ids = torch.tensor([input_ids_list], dtype=torch.long, device=device)
    labels = input_ids.clone()
    labels[:, :target_start] = -100

    if args.model == "srsm":
        config = SRSMConfigPresets.tiny()
        log(f"SRSM tiny config (from source, not guessed): {json.dumps(config.to_dict())}")
        model = SRSMForLM(config, vocab_size).to(device)
        for block in model.model.blocks:
            block.attention.normalization = args.normalization
        log(f"attention normalization = {args.normalization}")
        param_count = model.model.get_num_params()
    else:
        d_model, n_layers, n_heads = 256, 4, 4  # matches SRSM tiny preset for architecture-matched control
        model = VanillaTransformerLM(vocab_size=vocab_size, d_model=d_model, n_layers=n_layers,
                                      n_heads=n_heads, max_seq_len=2048).to(device)
        param_count = sum(p.numel() for p in model.parameters())
        log(f"Transformer control config: d_model={d_model} n_layers={n_layers} n_heads={n_heads} (matched to SRSM tiny)")

    log(f"param_count = {param_count}")

    optimizer = configure_optimizers(model, learning_rate=args.lr, weight_decay=args.weight_decay, betas=(0.9, 0.95))
    log(f"optimizer = AdamW lr={args.lr} weight_decay={args.weight_decay} betas=(0.9,0.95) grad_clip={GRAD_CLIP} "
        f"(betas/grad_clip taken from training_config.py defaults; lr/weight_decay tuned for single-example overfit sanity test)")

    # --- Phase 10: position audit before training ---
    model.eval()
    with torch.no_grad():
        logits0, _ = get_logits(model, args.model, input_ids)
    pred_pos = target_start - 1
    tgt_pos = target_start
    tgt_token_id = input_ids[0, tgt_pos].item()
    log(f"POSITION AUDIT: logits[:, {pred_pos}, :] must predict input_ids[:, {tgt_pos}] (token_id={tgt_token_id})")
    position_audit_pass = (0 <= pred_pos < logits0.shape[1]) and (tgt_pos < input_ids.shape[1])
    log(f"position_audit_pass = {position_audit_pass}")
    if not position_audit_pass:
        log("BOOTSTRAP STOPPED: position audit failed")
        json.dump({"status": "POSITION_AUDIT_FAILURE"}, open(log_dir / f"result_{args.model}_seed{args.seed}.json", "w"))
        return

    model.train()
    history = []
    final_loss = None
    final_acc = None
    grad_failure = False

    for step in range(1, args.max_steps + 1):
        optimizer.zero_grad()
        logits, stats = get_logits(model, args.model, input_ids)
        shift_logits = logits[:, :-1, :]
        shift_labels = labels[:, 1:]
        loss = F.cross_entropy(
            shift_logits.reshape(-1, vocab_size),
            shift_labels.reshape(-1),
            ignore_index=-100,
        )

        if step == 1:
            loss_finite = torch.isfinite(loss).item()
            log(f"STEP 1 GRADIENT CHECK: loss={loss.item():.6f} finite={loss_finite}")

        loss.backward()

        if step == 1:
            total_norm = 0.0
            any_grad = False
            for p in model.parameters():
                if p.grad is not None:
                    any_grad = True
                    total_norm += p.grad.data.norm(2).item() ** 2
            total_norm = total_norm ** 0.5
            log(f"STEP 1 GRADIENT CHECK: any_grad_exists={any_grad} grad_norm={total_norm:.6f}")
            if (not loss_finite) or (not any_grad) or (total_norm == 0.0):
                grad_failure = True
                log("BOOTSTRAP_GRADIENT_FAILURE")
                json.dump({"status": "BOOTSTRAP_GRADIENT_FAILURE", "loss_finite": loss_finite,
                           "any_grad": any_grad, "grad_norm": total_norm},
                          open(log_dir / f"result_{args.model}_seed{args.seed}.json", "w"))
                return

        grad_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), GRAD_CLIP).item()
        optimizer.step()

        if step % LOG_EVERY == 0 or step == 1:
            with torch.no_grad():
                pred_ids = shift_logits.argmax(dim=-1)
                mask = (shift_labels != -100)
                correct = (pred_ids[mask] == shift_labels[mask]).float().mean().item() if mask.any() else 0.0
                s = avg_stats(stats) if stats else {"Q": "NOT_AVAILABLE", "tau": "NOT_AVAILABLE", "laminar_fraction": "NOT_AVAILABLE"}
            log(f"step={step} loss={loss.item():.6f} target_acc={correct*100:.3f}% grad_norm={grad_norm:.6f} "
                f"Q={s['Q']} tau={s['tau']} laminar_frac={s['laminar_fraction']}")
            history.append({"step": step, "loss": loss.item(), "target_accuracy": correct,
                             "grad_norm": grad_norm, "Q": s["Q"], "tau": s["tau"], "laminar_fraction": s["laminar_fraction"]})
            final_loss = loss.item()
            final_acc = correct
            if final_loss <= 0.01 and final_acc >= 1.0:
                log(f"Early stop: loss<=0.01 and target_acc=100% at step {step}")
                break

    # --- Teacher-forced final accuracy ---
    model.eval()
    with torch.no_grad():
        logits, _ = get_logits(model, args.model, input_ids)
        shift_logits = logits[:, :-1, :]
        shift_labels = labels[:, 1:]
        pred_ids = shift_logits.argmax(dim=-1)
        mask = (shift_labels != -100)
        teacher_forced_acc = (pred_ids[mask] == shift_labels[mask]).float().mean().item() if mask.any() else 0.0
    log(f"FINAL teacher_forced_target_accuracy = {teacher_forced_acc*100:.3f}%")

    # --- Free-running greedy generation ---
    prefix_ids = tokenizer.encode(prefix)
    gen_ids = list(prefix_ids)
    max_new_tokens = len(target) + 50
    with torch.no_grad():
        for _ in range(max_new_tokens):
            cur = torch.tensor([gen_ids], dtype=torch.long, device=device)
            logits, _ = get_logits(model, args.model, cur)
            next_id = int(logits[0, -1, :].argmax().item())
            gen_ids.append(next_id)
            partial = tokenizer.decode(gen_ids[len(prefix_ids):])
            if partial.endswith("</JAVA>"):
                break
    generated_suffix = tokenizer.decode(gen_ids[len(prefix_ids):])
    if generated_suffix.endswith("</JAVA>"):
        generated_java = generated_suffix[: -len("</JAVA>")]
        if generated_java.endswith("\n"):
            generated_java = generated_java[:-1]
        free_gen_terminated = True
    else:
        generated_java = generated_suffix
        free_gen_terminated = False

    exact_match = (generated_java == java_text)
    log(f"free_generation_terminated_with_close_tag = {free_gen_terminated}")
    log(f"free_generation_exact_match = {exact_match}")

    mismatch_pos, ref_char, gen_char = first_mismatch(java_text, generated_java)
    lev_dist = levenshtein(java_text, generated_java)
    char_acc = 1.0 - (lev_dist / max(len(java_text), 1))
    log(f"first_mismatch_position={mismatch_pos} ref_char={ref_char!r} gen_char={gen_char!r} "
        f"levenshtein={lev_dist} char_accuracy={char_acc*100:.3f}%")

    # --- Save generated Java + compile/execute regardless of exact match ---
    out_dir = EXP_ROOT / "05_srsm_output" / "bootstrap_step_a" / f"{args.model}_seed{args.seed}"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "Hello.java").write_text(generated_java, encoding="utf-8")

    java_result = run_java(generated_java, EXP_ROOT / "09_logs" / "bootstrap_step_a" / f"java_run_{args.model}_seed{args.seed}")
    log(f"javac compile_pass = {java_result['compile_pass']}")
    log(f"java execute_pass = {java_result['execute_pass']}")
    log(f"stdout_matches_oracle = {java_result['stdout_matches_oracle']}")

    gen_sha256 = hashlib.sha256(generated_java.encode("utf-8")).hexdigest()

    # --- Checkpoint ---
    ckpt_dir = EXP_ROOT / "12_checkpoints" / "bootstrap_step_a" / f"{args.model}_seed{args.seed}"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    torch.save({
        "state_dict": model.state_dict(),
        "model_kind": args.model,
        "config": (config.to_dict() if args.model == "srsm" else
                   {"d_model": 256, "n_layers": 4, "n_heads": 4, "max_seq_len": 2048}),
        "tokenizer_vocab": tokenizer.vocab,
        "seed": args.seed,
        "final_step": history[-1]["step"] if history else 0,
        "final_loss": final_loss,
    }, ckpt_dir / "checkpoint.pt")
    log(f"checkpoint saved: {ckpt_dir / 'checkpoint.pt'}")

    gate_pass = (
        final_loss is not None and final_loss <= 0.01
        and teacher_forced_acc >= 1.0
        and exact_match
        and java_result["compile_pass"]
        and java_result["execute_pass"]
        and java_result["stdout_matches_oracle"]
        and not grad_failure
    )

    result = {
        "generator": "SRSM" if args.model == "srsm" else "TransformerControl",
        "task": "BOOTSTRAP_STEP_A_HELLO",
        "model_init": "random",
        "checkpoint_input": None,
        "seed": args.seed,
        "source": "hello.cob",
        "reference_target_author": "Claude Code",
        "param_count": param_count,
        "training_steps": history[-1]["step"] if history else 0,
        "final_loss": final_loss,
        "teacher_forced_accuracy": teacher_forced_acc,
        "free_generation_terminated_with_close_tag": free_gen_terminated,
        "free_generation_exact_match": exact_match,
        "first_mismatch_position": mismatch_pos,
        "levenshtein_distance": lev_dist,
        "char_accuracy": char_acc,
        "javac": java_result["compile_pass"],
        "java_execution": java_result["execute_pass"],
        "semantic_equivalence": java_result["stdout_matches_oracle"],
        "claude_repair_count": 0,
        "generated_output_sha256": gen_sha256,
        "gate_pass": gate_pass,
        "history": history,
        "position_audit_pass": position_audit_pass,
        "tokenizer_roundtrip_pass": roundtrip_ok,
        "vocab_size": vocab_size,
    }
    result_path = log_dir.parent.parent / "10_reports" / f"bootstrap_step_a_{args.model}_seed{args.seed}.json"
    result_path.parent.mkdir(parents=True, exist_ok=True)
    json.dump(result, open(result_path, "w", encoding="utf-8"), indent=2, default=str)
    log(f"GATE_PASS = {gate_pass}")
    log(f"result written to {result_path}")
    log_f.close()


if __name__ == "__main__":
    main()
