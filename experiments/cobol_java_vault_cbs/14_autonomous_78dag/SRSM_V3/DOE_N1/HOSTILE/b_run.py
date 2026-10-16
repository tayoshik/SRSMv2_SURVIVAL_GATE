#!/usr/bin/env python3
"""DOE-N1 hostile review B runner: the frozen doe_n1_run.py protocol (unchanged file, imported) with exactly one
change per arm.
  T_GLOBAL_PM            model = DOE_N2/n2_arms.make_pm (frozen in f06eadb, before any N1 result): T_GLOBAL with
                         d_ff widened to match SF2's parameter count; seed 20261008 unchanged.
  SF2_S2, T_GLOBAL_S2    arm unchanged; niche_run.SEED 20261008 -> 20261018 (initialisation + dropout RNG).
                         Data, data order, optimiser, convergence rule and evaluation unchanged.
  SF2, T_GLOBAL, T_LOCAL eval only (fresh-corpus evaluation of the original checkpoints).
Usage: python b_run.py train|eval ARM DATA_DIR OUT_DIR
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
N1 = HERE.parent
sys.path.insert(0, str(N1))
sys.path.insert(0, str(N1.parent / "DOE_N2"))
import doe_n1_run as R  # noqa: E402  (imports arh_run_v2 -> arh_run -> niche_run)
import n2_arms  # noqa: E402  (imports the same arh_run module object)

SEED2 = 20261018
A, N = R.A, R.N
_orig_make = A.make


def make(arm, vocab):
    if arm == "T_GLOBAL_PM":
        model, info = n2_arms.make_pm(vocab)
        return model, info
    if arm.endswith("_S2"):
        return _orig_make(arm[:-3], vocab)
    return _orig_make(arm, vocab)


def main():
    arm = sys.argv[2]
    if arm not in ("T_GLOBAL_PM", "SF2_S2", "T_GLOBAL_S2", "SF2", "T_GLOBAL", "T_LOCAL"):
        raise SystemExit(f"STOP: arm {arm} not authorised for hostile review B")
    if arm.endswith("_S2"):
        N.SEED = SEED2
    if sys.argv[1] == "train" and arm in ("SF2", "T_GLOBAL", "T_LOCAL"):
        raise SystemExit("STOP: original arms are evaluation-only in B")
    A.make = make
    assert n2_arms.A is A, "n2_arms must share the arh_run module"
    return R.main()


if __name__ == "__main__":
    sys.exit(main())
