"""
PART C - Binary feedback (the ablation).                 Owner: Maryam Almohamadi

Same as Part B, on exactly the same rejected plans from Part A, but the model is
only told:

    The above plan is invalid.

This is the first sentence of Part B's message, so Part C is Part B with the
details removed. Everything else - the conversation, retry instruction, model,
temperature, seed and VAL check - is the shared code in shared/feedback.py.

Usage (run Part A for the same --set and --seed first):
    python part_C_binary_feedback/run_C.py --set small --seed 1
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # so "shared" can be imported
from shared import settings                    # noqa: E402
from shared.feedback import run_condition      # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Part C: binary feedback + one retry")
    settings.add_set_argument(parser)
    parser.add_argument("--seed", type=int, required=True, choices=settings.SEEDS)
    parser.add_argument("--ids", type=int, nargs="+", help="only these problem IDs (for a quick test)")
    parser.add_argument("--overwrite", action="store_true", help="redo problems that are already finished")
    args = parser.parse_args()
    settings.use_set(args.set)
    print("Saved:", run_condition("C", args.seed, args.ids, overwrite=args.overwrite))
