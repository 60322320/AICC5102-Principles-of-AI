"""
PART A - Re-scoring the first exploratory baseline run (28 Oct).  Owner: Samar Ahmed

The first run (50 problems, API default settings) scored 8/50 with PlanBench's
official scoring. This script scores the same saved answers again, two ways,
to show how much of that low score came from the extractor reading the
model's reasoning as plan steps.

Usage:  python part_A_baseline/rescore_first_run.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # so "shared" can be imported
from shared import settings                        # noqa: E402
from shared.io_utils import read_json, write_json  # noqa: E402
from shared.validator import check_response        # noqa: E402

settings.use_set("main")                           # the first run used problems 2-51 of the main set
folder = settings.PROJECT / "results" / "A_first_run_28oct"

rows = []
for answer in read_json(folder / "baseline_evaluated_50.json")["instances"]:
    official = check_response(answer["instance_id"], answer["llm_raw_response"], whole_response=True)
    final_block = check_response(answer["instance_id"], answer["llm_raw_response"])
    rows.append({"instance_id": answer["instance_id"], "recorded_valid": bool(answer["llm_correct"]),
                 "official": official["status"], "official_n_actions": official["n_actions"],
                 "final_block": final_block["status"], "final_block_n_actions": final_block["n_actions"]})

print(f"Recorded in the first run (official scoring): {sum(r['recorded_valid'] for r in rows)}/50 valid")
print(f"Re-scored, official (whole answer):           {sum(r['official'] == 'valid' for r in rows)}/50 valid")
print(f"Re-scored, final [PLAN] block only:           {sum(r['final_block'] == 'valid' for r in rows)}/50 valid")
write_json(folder / "rescored.json", rows)
