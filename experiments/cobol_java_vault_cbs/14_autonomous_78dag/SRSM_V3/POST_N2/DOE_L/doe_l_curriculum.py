#!/usr/bin/env python3
"""DOE-L curriculum rules (frozen; torch-free so the audit and the runner share one definition).
Curriculum ON: stage 1 = chunks 1-2 near items only (B=0); stage 2 = chunks 3-4 near + dense-far (B=0, or A=0);
stage 3 = the full target mixture for every later chunk. Curriculum OFF: stage 3 throughout."""


def stage_of(chunk_idx, curriculum):
    if not curriculum:
        return 3
    return 1 if chunk_idx < 2 else (2 if chunk_idx < 4 else 3)


def eligible(ex, stage):
    f = ex["factors"]
    if stage == 1:
        return f["B"] == 0
    if stage == 2:
        return f["B"] == 0 or f["A"] == 0
    return True
