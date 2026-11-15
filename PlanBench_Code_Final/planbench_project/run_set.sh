#!/usr/bin/env bash
# run_set.sh - runs Parts A, B and C for one problem set, for all 3 seeds.
#
#   bash run_set.sh small     (100 problems, 3 blocks   - about 30 minutes)
#   bash run_set.sh main      (500 problems, 4-5 blocks - about 2.5 hours)
#
# If it stops (e.g. the internet drops), run the same command again:
# finished problems are skipped, so it continues where it left off.

set -e                     # stop at the first error
SET="${1:?Give a problem set: small or main}"

for SEED in 1 2 3; do
  echo "===== $SET set, seed $SEED: Part A (baseline) ====="
  python part_A_baseline/run_A.py --set "$SET" --seed "$SEED"
  echo "===== $SET set, seed $SEED: Part B (detailed feedback) ====="
  python part_B_detailed_feedback/run_B.py --set "$SET" --seed "$SEED"
  echo "===== $SET set, seed $SEED: Part C (binary feedback) ====="
  python part_C_binary_feedback/run_C.py --set "$SET" --seed "$SEED"
done

echo "===== Results tables ====="
python analysis/summarize.py
