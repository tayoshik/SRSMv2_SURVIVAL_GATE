#!/usr/bin/env python3
"""DOE-N2-A PRE-RUN FREEZE (run inside the WSL training environment, before any training):
environment (Python / PyTorch / NumPy / CUDA / CPU / RAM) and, for every preregistered arm x seed, the architecture
hash (sha256 of str(model)), parameter count and initial-weight hash (sha256 over the state_dict in key order),
built exactly as doe_n2_run.py builds them (vocabulary from N2_train.jsonl). -> RUN_ENV_AND_CONFIG.json"""
import hashlib
import json
import os
import platform
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.argv = [sys.argv[0], "freeze"]
sys.path.insert(0, str(HERE))
import doe_n2_run as R  # noqa: E402

torch, np = R.torch, __import__("numpy")


def state_sha(m):
    h = hashlib.sha256()
    for k, v in sorted(m.state_dict().items()):
        h.update(k.encode())
        h.update(v.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def cpu_info():
    try:
        txt = Path("/proc/cpuinfo").read_text()
        names = [l.split(":", 1)[1].strip() for l in txt.splitlines() if l.startswith("model name")]
        mem = [l for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemTotal")]
        return {"model": names[0] if names else None, "logical_cpus": len(names), "mem_total": mem[0].split(":")[1].strip() if mem else None}
    except OSError:
        return {}


def main():
    data = HERE / "DATA"
    env = {"python": sys.version, "platform": platform.platform(), "torch": torch.__version__, "numpy": np.__version__,
           "cuda_available": bool(torch.cuda.is_available()), "gpu": None, "torch_default_threads": torch.get_num_threads(),
           "omp_num_threads_env": os.environ.get("OMP_NUM_THREADS"), "cpu": cpu_info(), "device_policy": "CPU fp32 only"}
    arms = {}
    for arm in R.ARMS:
        for seed in (R.SEEDS if arm != "T_LOCAL" else R.SEEDS[:1]):
            tr, tok, model = R.setup(arm, seed, data)
            blocks = [{"attn": type(b.attention).__name__, **{k: getattr(b.attention, k) for k in ("window_size", "window", "topk", "flags", "eta", "eps_star")
                       if hasattr(b.attention, k)}} for b in model.structured.model.blocks]
            desc = str(model) + json.dumps(blocks, sort_keys=True, default=str)
            arms[f"{arm}_s{seed}"] = {"arch_sha256": hashlib.sha256(desc.encode()).hexdigest(), "attention_blocks": blocks,
                                      "parameters": sum(p.numel() for p in model.parameters()),
                                      "init_state_sha256": state_sha(model), "vocab_size": tok.vocab_size}
    cfg = {f"{a}": next(v["arch_sha256"] for k, v in arms.items() if k.startswith(a + "_s")) for a in R.ARMS}
    same_arch_across_seeds = all(v["arch_sha256"] == cfg[k.rsplit("_s", 1)[0]] for k, v in arms.items())
    out = {"artifact": "DOE_N2A_RUN_ENV_AND_CONFIG", "environment": env, "arm_seed": arms, "configuration_hash_by_arm": cfg,
           "arch_identical_across_seeds": same_arch_across_seeds,
           "init_differs_across_seeds": {a: len({v["init_state_sha256"] for k, v in arms.items() if k.startswith(a + "_s")}) ==
                                         (3 if a != "T_LOCAL" else 1) for a in R.ARMS},
           "runner_sha256": R.sha(R.__file__)}
    (HERE / "RUN_ENV_AND_CONFIG.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("configuration_hash_by_arm", "arch_identical_across_seeds", "init_differs_across_seeds")}, indent=1))
    print({k: v["parameters"] for k, v in arms.items()})


if __name__ == "__main__":
    main()
