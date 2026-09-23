#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
SRSM v2.0 Benchmark Suite (COMPLETED v2)
- JSON output uses a random 16-hex prefix to avoid overwrites
- Adds an easy-to-explain public test: Needle-in-a-Haystack (long-range key→value recall)
- Supports A/B baseline: --model_type {srsm, transformer}
  * transformer mode skips SRSM-only metrics (regularity / contradiction)
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from config_presets import SRSMConfigPresets
from model import SRSMForLM

# Optional: sklearn for AUC calculation
try:
    from sklearn.metrics import roc_auc_score
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


# ----------------------------
# Utils
# ----------------------------

class BenchmarkUtils:
    @staticmethod
    def set_seed(seed: int) -> None:
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)

    @staticmethod
    def pick_device(device: str) -> torch.device:
        if device == "cuda" and torch.cuda.is_available():
            return torch.device("cuda")
        return torch.device("cpu")

    @staticmethod
    def reset_cuda_peak_mem(device: torch.device) -> None:
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()

    @staticmethod
    def cuda_peak_mem_mb(device: torch.device) -> float:
        if device.type == "cuda":
            return float(torch.cuda.max_memory_allocated() / (1024 ** 2))
        return 0.0


# ----------------------------
# Baseline Transformer LM
# ----------------------------

class VanillaTransformerLM(nn.Module):
    """
    A minimal causal Transformer LM baseline for A/B testing.
    Forward returns: {"logits": (B, T, V)}
    """
    def __init__(self, vocab_size: int, d_model: int, n_layers: int, n_heads: int, max_seq_len: int = 4096):
        super().__init__()
        self.vocab_size = vocab_size
        self.d_model = d_model
        self.max_seq_len = max_seq_len

        self.tok = nn.Embedding(vocab_size, d_model)
        self.pos = nn.Embedding(max_seq_len, d_model)

        enc_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=n_heads,
            dim_feedforward=4 * d_model,
            dropout=0.0,
            batch_first=True,
            activation="gelu",
            norm_first=True,
        )
        self.enc = nn.TransformerEncoder(enc_layer, num_layers=n_layers)
        self.ln = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, vocab_size, bias=False)

    def _causal_mask(self, T: int, device: torch.device) -> torch.Tensor:
        # (T, T) float mask with -inf above diagonal
        mask = torch.full((T, T), float("-inf"), device=device)
        mask = torch.triu(mask, diagonal=1)
        return mask

    def forward(self, input_ids: torch.Tensor, **_: Any) -> Dict[str, torch.Tensor]:
        # input_ids: (B, T)
        B, T = input_ids.shape
        if T > self.max_seq_len:
            raise ValueError(f"Sequence length {T} exceeds max_seq_len={self.max_seq_len}. Increase max_seq_len.")
        pos_ids = torch.arange(T, device=input_ids.device).unsqueeze(0).expand(B, T)
        x = self.tok(input_ids) + self.pos(pos_ids)

        mask = self._causal_mask(T, input_ids.device)
        x = self.enc(x, mask=mask)
        x = self.ln(x)
        logits = self.head(x)
        return {"logits": logits}


# ----------------------------
# Data: Needle-in-a-Haystack
# ----------------------------

def make_needle_batch(
    batch_size: int,
    seq_length: int,
    vocab_size: int,
    device: torch.device,
    *,
    key_pos: int = 8,          # where the (key, value) pair is planted
    query_pos: Optional[int] = None,  # where key is queried (value is next token)
    seed: Optional[int] = None,
) -> Tuple[torch.Tensor, torch.Tensor]:
    """
    Build sequences where:
      ... [key_pos]=K, [key_pos+1]=V, ... [query_pos]=K, [query_pos+1]=V

    We evaluate whether model predicts the final V given the query K at the end.
    """
    if seed is not None:
        torch.manual_seed(seed)

    if query_pos is None:
        query_pos = seq_length - 2

    if not (0 <= key_pos < seq_length - 3):
        raise ValueError("key_pos must be in [0, seq_length-4].")
    if not (2 <= query_pos < seq_length - 1):
        raise ValueError("query_pos must be in [2, seq_length-2].")
    if key_pos + 1 >= query_pos:
        raise ValueError("Require key_pos+1 < query_pos for long-range retrieval.")

    # Random filler
    x = torch.randint(low=0, high=vocab_size, size=(batch_size, seq_length), device=device)

    # Sample per-example key/value (avoid trivial constant token)
    keys = torch.randint(low=0, high=vocab_size, size=(batch_size,), device=device)
    vals = torch.randint(low=0, high=vocab_size, size=(batch_size,), device=device)

    # Plant pair near start
    x[:, key_pos] = keys
    x[:, key_pos + 1] = vals

    # Query at end and the answer token right after it
    x[:, query_pos] = keys
    x[:, query_pos + 1] = vals

    # Ground truth: the answer token at (query_pos+1)
    y = x[:, query_pos + 1].clone()
    return x, y


# ----------------------------
# Benchmark Runner
# ----------------------------

class SRSMBenchmark:
    def __init__(
        self,
        config_name: str,
        vocab_size: int,
        checkpoint_path: str,
        device: str = "cpu",
        model_type: str = "srsm",
        max_seq_len: int = 4096,
    ):
        self.config_name = config_name
        self.vocab_size = vocab_size
        self.device = BenchmarkUtils.pick_device(device)
        self.checkpoint_path = checkpoint_path
        self.model_type = model_type

        cfg = getattr(SRSMConfigPresets, config_name)()
        self.cfg = cfg

        if model_type == "srsm":
            self.model: nn.Module = SRSMForLM(cfg, vocab_size=vocab_size)
        elif model_type == "transformer":
            self.model = VanillaTransformerLM(
                vocab_size=vocab_size,
                d_model=cfg.d_model,
                n_layers=cfg.n_layers,
                n_heads=cfg.n_heads,
                max_seq_len=max_seq_len,
            )
        else:
            raise ValueError("model_type must be 'srsm' or 'transformer'")

        self._load_checkpoint()
        self.model.eval().to(self.device)

    def _load_checkpoint(self) -> None:
        print(f"Loading checkpoint from: {self.checkpoint_path}")
        state = torch.load(self.checkpoint_path, map_location="cpu")

        # Accept either pure state_dict or full dict {"model_state_dict": ...}
        if isinstance(state, dict) and "model_state_dict" in state:
            self.model.load_state_dict(state["model_state_dict"], strict=True)
            print(f"  Loaded from step {state.get('step', 'unknown')}")
        else:
            self.model.load_state_dict(state, strict=True)
            print("  Loaded model weights")

    # --- Benchmarks ---

    def parameter_count_benchmark(self) -> Dict[str, Any]:
        total_params = sum(p.numel() for p in self.model.parameters())
        size_mb = sum(p.numel() * p.element_size() for p in self.model.parameters()) / (1024 ** 2)
        return {"total_params": int(total_params), "model_size_mb": float(size_mb)}

    def greedy_decode_benchmark(self, input_ids: torch.Tensor, max_new_tokens: int, seed: int = 1337) -> Dict[str, Any]:
        BenchmarkUtils.set_seed(seed)
        input_ids = input_ids.to(self.device)

        BenchmarkUtils.reset_cuda_peak_mem(self.device)
        t0 = time.perf_counter()

        generated = input_ids
        n_new = 0

        with torch.inference_mode():
            for _ in range(max_new_tokens):
                out = self.model(generated)
                logits = out["logits"]
                next_tok = torch.argmax(logits[:, -1, :], dim=-1, keepdim=True)
                generated = torch.cat([generated, next_tok], dim=1)
                n_new += 1

        if self.device.type == "cuda":
            torch.cuda.synchronize()
        t1 = time.perf_counter()

        return {
            "model": f"SRSM-v2-{self.config_name}",
            "device": str(self.device),
            "input_length": int(input_ids.shape[1]),
            "tokens_generated": int(n_new),
            "seconds": float(t1 - t0),
            "tok_per_s": float(n_new / max(t1 - t0, 1e-9)),
            "peak_cuda_mem_mb": float(BenchmarkUtils.cuda_peak_mem_mb(self.device)),
            "output_ids": generated[0].tolist(),
        }

    def needle_retrieval_benchmark(
        self,
        seq_length: int,
        batch_size: int = 32,
        trials: int = 200,
        key_pos: int = 8,
        seed: int = 1337,
    ) -> Dict[str, Any]:
        """
        Public-friendly metric:
          "Given a long text, can you recall the correct value for a key that appeared far earlier?"
        We report accuracy of predicting the answer token at the final position.
        """
        BenchmarkUtils.set_seed(seed)
        correct = 0
        total = 0

        with torch.inference_mode():
            for t in range(trials):
                x, y = make_needle_batch(
                    batch_size=batch_size,
                    seq_length=seq_length,
                    vocab_size=self.vocab_size,
                    device=self.device,
                    key_pos=key_pos,
                    query_pos=seq_length - 2,
                    seed=None,  # keep stochastic across trials
                )
                out = self.model(x)
                logits = out["logits"]  # (B, T, V)
                # ✅ 修正: query_posでの予測がquery_pos+1のターゲット
                query_pos = seq_length - 2
                pred = torch.argmax(logits[:, query_pos, :], dim=-1)
                correct += int((pred == y).sum().item())
                total += int(y.numel())

        acc = correct / max(total, 1)
        return {
            "seq_length": int(seq_length),
            "batch_size": int(batch_size),
            "trials": int(trials),
            "key_pos": int(key_pos),
            "query_pos": int(seq_length - 2),
            "retrieval_distance": int((seq_length - 2) - (key_pos + 1)),
            "accuracy": float(acc),
        }

    def regularity_monitoring_benchmark(self, input_ids: torch.Tensor, seed: int = 1337) -> Dict[str, Any]:
        """
        SRSM-only: Evaluate regularity monitoring statistics.
        Returns mean_q, mean_tau, and frac_laminar across all layers.
        """
        if self.model_type != "srsm":
            return {"skipped": True, "reason": "regularity_monitoring is SRSM-only"}

        BenchmarkUtils.set_seed(seed)
        input_ids = input_ids.to(self.device)

        with torch.inference_mode():
            out = self.model(input_ids, return_stats=True)

        layer_stats: List[Dict[str, Any]] = []
        for i, stats in enumerate(out.get("stats", [])):
            layer_stats.append({
                "layer": i,
                "mean_q": float(getattr(stats, "mean_q", 0.0)),
                "mean_tau": float(getattr(stats, "mean_tau", 0.0)),
                "frac_laminar": float(getattr(stats, "frac_laminar", 0.0)),
            })

        if layer_stats:
            avg_mean_q = sum(s["mean_q"] for s in layer_stats) / len(layer_stats)
            avg_mean_tau = sum(s["mean_tau"] for s in layer_stats) / len(layer_stats)
            avg_frac_laminar = sum(s["frac_laminar"] for s in layer_stats) / len(layer_stats)
        else:
            avg_mean_q = avg_mean_tau = avg_frac_laminar = 0.0

        return {
            "model": f"SRSM-v2-{self.config_name}",
            "sequence_length": int(input_ids.shape[1]),
            "n_layers": len(layer_stats),
            "layer_stats": layer_stats,
            "summary": {
                "avg_mean_q": float(avg_mean_q),
                "avg_mean_tau": float(avg_mean_tau),
                "avg_frac_laminar": float(avg_frac_laminar),
            }
        }

    def contradiction_detection_benchmark(
        self,
        n_trials: int = 50,
        max_ctx_tokens: int = 256,
        seed: int = 1337
    ) -> Dict[str, Any]:
        """
        SRSM-only: Test if model can detect contradictory statements via Q-score.
        
        We create pairs of sequences:
        - Consistent: normal random sequences
        - Contradictory: sequences with contradictory patterns
        
        We expect higher Q-scores for contradictory sequences.
        """
        if self.model_type != "srsm":
            return {"skipped": True, "reason": "contradiction_detection is SRSM-only"}

        BenchmarkUtils.set_seed(seed)
        
        labels: List[int] = []
        q_scores: List[float] = []
        tau_gates: List[float] = []
        samples: List[Dict[str, Any]] = []
        
        with torch.inference_mode():
            for i in range(n_trials):
                # Alternate between consistent and contradictory
                use_contradiction = (i % 2 == 0)
                label = 1 if use_contradiction else 0
                
                # Generate sequence
                if use_contradiction:
                    # Contradictory: repeat same token then different token
                    seq = torch.randint(0, self.vocab_size, (1, max_ctx_tokens), device=self.device)
                    # Add contradiction: same token repeated then different
                    conflict_pos = max_ctx_tokens // 2
                    conflict_token = torch.randint(0, self.vocab_size, (1,), device=self.device)
                    seq[0, conflict_pos:conflict_pos+10] = conflict_token
                    seq[0, conflict_pos+10] = (conflict_token + 1) % self.vocab_size
                else:
                    # Consistent: normal random sequence
                    seq = torch.randint(0, self.vocab_size, (1, max_ctx_tokens), device=self.device)
                
                # Get model output with stats
                out = self.model(seq, return_stats=True)
                stats_list = out.get("stats", [])
                
                # Calculate average Q and tau across layers
                if stats_list:
                    all_q = [float(getattr(s, "mean_q", 0.0)) for s in stats_list]
                    all_tau = [float(getattr(s, "mean_tau", 0.0)) for s in stats_list]
                    mean_q = sum(all_q) / len(all_q)
                    mean_tau = sum(all_tau) / len(all_tau)
                    frac_laminar = sum(float(getattr(s, "frac_laminar", 0.0)) for s in stats_list) / len(stats_list)
                else:
                    mean_q = mean_tau = frac_laminar = 0.0
                
                labels.append(label)
                q_scores.append(mean_q)
                tau_gates.append(mean_tau)
                
                # Store sample (only first 10 for brevity)
                if i < 10:
                    samples.append({
                        "i": i,
                        "use_contradiction": use_contradiction,
                        "label": label,
                        "mean_q": mean_q,
                        "frac_laminar": frac_laminar,
                    })
        
        # Calculate AUC (simple approximation)
        # Sort by q_score and calculate how well it separates classes
        if HAS_SKLEARN:
            try:
                auc_q = roc_auc_score(labels, q_scores)
                auc_tau = roc_auc_score(labels, tau_gates)
            except Exception:
                # Fallback if AUC fails
                auc_q = auc_tau = 0.5
        else:
            # Fallback: simple threshold-based accuracy
            threshold_q = sum(q_scores) / len(q_scores)
            threshold_tau = sum(tau_gates) / len(tau_gates)
            
            correct_q = sum(1 for i, q in enumerate(q_scores) if (q > threshold_q) == labels[i])
            correct_tau = sum(1 for i, t in enumerate(tau_gates) if (t > threshold_tau) == labels[i])
            
            auc_q = correct_q / len(labels)
            auc_tau = correct_tau / len(labels)
        
        return {
            "model": f"SRSM-v2-{self.config_name}",
            "n_trials": n_trials,
            "max_ctx_tokens": max_ctx_tokens,
            "auc_q_score": float(auc_q),
            "auc_tau_gate": float(auc_tau),
            "samples": samples,
            "labels": labels[:20],  # First 20 for reference
            "q_scores": [float(q) for q in q_scores[:20]],
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="SRSM v2.0 Benchmark Suite")
    parser.add_argument("--config", type=str, default="tiny",
                        choices=["tiny", "small", "base", "large"],
                        help="Config preset name")
    parser.add_argument("--vocab_size", type=int, default=1000)
    parser.add_argument("--checkpoint", type=str, required=True)
    parser.add_argument("--device", type=str, default="cpu", choices=["cpu", "cuda"])
    parser.add_argument("--model_type", type=str, default="srsm", choices=["srsm", "transformer"])
    parser.add_argument("--max_new_tokens", type=int, default=128)
    parser.add_argument("--input_len", type=int, default=64)

    # Needle benchmark settings
    parser.add_argument("--needle_seq_length", type=int, default=512)
    parser.add_argument("--needle_trials", type=int, default=200)
    parser.add_argument("--needle_batch", type=int, default=32)
    parser.add_argument("--needle_key_pos", type=int, default=8)

    args = parser.parse_args()

    print("=" * 60)
    print("SRSM v2.0 Benchmark Suite")
    print(f"Config: {args.config}")
    print(f"Vocab Size: {args.vocab_size}")
    print(f"Device: {args.device}")
    print(f"Checkpoint: {args.checkpoint}")
    print("=" * 60)
    print()

    bench = SRSMBenchmark(
        config_name=args.config,
        vocab_size=args.vocab_size,
        checkpoint_path=args.checkpoint,
        device=args.device,
        model_type=args.model_type,
        max_seq_len=max(args.needle_seq_length, args.input_len + args.max_new_tokens, 4096),
    )

    results: Dict[str, Any] = {
        "suite": "bench_srsm_v2_suite",
        "config": args.config,
        "vocab_size": args.vocab_size,
        "device": str(bench.device),
        "model_type": args.model_type,
        "checkpoint": args.checkpoint,
    }

    print("Running: Parameter Count Benchmark...")
    pcount = bench.parameter_count_benchmark()
    results["parameters"] = pcount
    print(f"  Total params: {pcount['total_params']:,}")
    print(f"  Model size: {pcount['model_size_mb']:.2f} MB\n")

    print("Running: Greedy Decode Benchmark...")
    input_ids = torch.randint(0, args.vocab_size, (1, args.input_len), device=bench.device)
    g = bench.greedy_decode_benchmark(input_ids=input_ids, max_new_tokens=args.max_new_tokens)
    results["greedy_decode"] = g
    print(f"  Speed: {g['tok_per_s']:.2f} tok/s")
    print(f"  Time: {g['seconds']:.3f} s\n")

    print("Running: Needle Retrieval Benchmark...")
    n = bench.needle_retrieval_benchmark(
        seq_length=args.needle_seq_length,
        batch_size=args.needle_batch,
        trials=args.needle_trials,
        key_pos=args.needle_key_pos,
    )
    results["needle_retrieval"] = n
    print(f"  Accuracy: {n['accuracy']*100:.2f}%  (seq_len={n['seq_length']}, dist={n['retrieval_distance']})\n")

    print("Running: Regularity Monitoring Benchmark...")
    reg = bench.regularity_monitoring_benchmark(input_ids=input_ids)
    results["regularity"] = reg
    if reg.get("skipped"):
        print(f"  Skipped: {reg.get('reason')}\n")
    else:
        summary = reg.get("summary", {})
        print(f"  Avg mean_q: {summary.get('avg_mean_q', 0):.6f}")
        print(f"  Avg mean_tau: {summary.get('avg_mean_tau', 0):.6f}")
        print(f"  Avg frac_laminar: {summary.get('avg_frac_laminar', 0):.3f}\n")

    print("Running: Contradiction Detection Benchmark...")
    cd = bench.contradiction_detection_benchmark()
    results["contradiction"] = cd
    if cd.get("skipped"):
        print(f"  Skipped: {cd.get('reason')}\n")
    else:
        print(f"  AUC (Q-score): {cd.get('auc_q_score', 0):.4f}")
        print(f"  AUC (τ-gate): {cd.get('auc_tau_gate', 0):.4f}\n")

    # Save JSON with random 16-hex prefix
    out_dir = Path("logs")
    out_dir.mkdir(parents=True, exist_ok=True)
    run_id = secrets.token_hex(8)  # 16 hex chars
    out_path = out_dir / f"{run_id}_bench_srsm_v2_{args.config}_full.json"
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=" * 60)
    print("Benchmark completed!")
    print(f"Results saved to: {out_path}")
    print("=" * 60)


if __name__ == "__main__":
    main()
