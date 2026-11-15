"""
PART A - Baseline (reproduction of PlanBench).          Owner: Samar Ahmed

Runs PlanBench Task 1 (plan generation) exactly as the original code does for chat models:
  - the official one-shot prompt for each problem
  - PlanBench's system message
  - temperature 0
  - no feedback

Every answer is scored two ways:
  check_official : PlanBench's extractor over the whole answer (the paper's exact scoring)
  check          : the same extractor over the final [PLAN] block (our rule, used for A, B and C)

Usage, from the planbench_project folder:
    python part_A_baseline/run_A.py --set small --seed 1
    python part_A_baseline/run_A.py --set small --seed 1 --ids 2 3 4     (quick test on 3 problems)
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # so "shared" can be imported
from shared import llm, settings
from shared.io_utils import read_json, write_json
from shared.planbench import load_prompts
from shared.validator import check_response


def run(seed, ids=None, client=None, overwrite=False):
    out_file = settings.RESULTS / "A" / f"run_seed{seed}.json"

    # If this run was started before, keep the problems that already finished.
    finished = {}
    if out_file.exists() and not overwrite:
        finished = {row["instance_id"]: row for row in read_json(out_file)["rows"] if "api_error" not in row}

    rows = []
    for prompt in load_prompts(ids or settings.INSTANCE_IDS):
        problem_id = prompt["instance_id"]
        if problem_id in finished:
            rows.append(finished[problem_id])
            continue

        row = {"instance_id": problem_id, "seed": seed, "query": prompt["query"],
               "ground_truth_plan": prompt.get("ground_truth_plan")}
        messages = [{"role": "system", "content": settings.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt["query"]}]
        try:
            answer, tokens, info = llm.chat(messages, seed, client=client)
            row.update(response=answer, usage=tokens, meta=info,
                       check=check_response(problem_id, answer),                              # our rule
                       check_official=check_response(problem_id, answer, whole_response=True))  # paper's rule
            status = f"{row['check']['status']} (official parser: {row['check_official']['status']})"
        except Exception as error:                     # e.g. internet drop: rerun later
            row["api_error"] = f"{type(error).__name__}: {error}"
            status = "API ERROR - run the same command again to retry"

        rows.append(row)
        print(f"[A {settings.PROBLEM_SET} seed {seed}] ID {problem_id}: {status}", flush=True)

        # Save after every problem, so nothing is lost if the run stops.
        write_json(out_file, {"part": "A", "problem_set": settings.PROBLEM_SET, "seed": seed,
                              "model": settings.MODEL, "temperature": settings.TEMPERATURE,
                              "system_prompt": settings.SYSTEM_PROMPT, "rows": rows})
    return out_file


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Part A: baseline (no feedback)")
    settings.add_set_argument(parser)
    parser.add_argument("--seed", type=int, required=True, choices=settings.SEEDS)
    parser.add_argument("--ids", type=int, nargs="+", help="only these problem IDs (for a quick test)")
    parser.add_argument("--overwrite", action="store_true", help="redo problems that are already finished")
    args = parser.parse_args()
    settings.use_set(args.set)
    print("Saved:", run(args.seed, args.ids, overwrite=args.overwrite))
