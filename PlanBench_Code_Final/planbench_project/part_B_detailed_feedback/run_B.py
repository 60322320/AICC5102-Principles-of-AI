"""
PART B - Detailed VAL feedback (the extension).          Owner: Maryam Alkhaldi

For every plan that VAL rejected in Part A, the model is told exactly what went
wrong, using PlanBench's own plain-English version of VAL's report, e.g.

    The above plan is invalid. The following action at step 3 has an unmet precondition:
    pick up the red block
    The unmet precondition is:
    the red block is clear

It then gets ONE retry, which is checked with VAL exactly like Part A.
The retry logic is in shared/feedback.py

Usage (run Part A for the same --set and --seed first):
    python part_B_detailed_feedback/run_B.py --set small --seed 1
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared import settings
from shared.feedback import run_condition

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Part B: detailed VAL feedback + one retry")
    settings.add_set_argument(parser)
    parser.add_argument("--seed", type=int, required=True, choices=settings.SEEDS)
    parser.add_argument("--ids", type=int, nargs="+", help="only these problem IDs (for a quick test)")
    parser.add_argument("--overwrite", action="store_true", help="redo problems that are already finished")
    args = parser.parse_args()
    settings.use_set(args.set)
    print("Saved:", run_condition("B", args.seed, args.ids, overwrite=args.overwrite))
