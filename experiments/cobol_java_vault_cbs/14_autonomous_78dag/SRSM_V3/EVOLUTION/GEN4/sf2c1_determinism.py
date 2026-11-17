#!/usr/bin/env python3
"""SF2 C1 determinism check (RL-060 disclosure; before the confirmation card). Diagnostic only, gates nothing.
Runs the frozen sf2c1_train.main unchanged (seed 99, 2,000 updates) with torch.set_num_threads pinned to THREADS by a wrapper,
so that repeated runs at 2 threads (the training setting) and at 1 thread can be compared by their final state hash.
Usage (WSL venv): python sf2c1_determinism.py THREADS OUTDIR"""
import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sf2c1_train as CT  # noqa: E402

n = int(sys.argv[1])
_set = torch.set_num_threads
_set(n)
torch.set_num_threads = lambda k: _set(n)
sys.argv = ["sf2c1_train.py", "99", sys.argv[2], "--steps", "2000"]
CT.main()
