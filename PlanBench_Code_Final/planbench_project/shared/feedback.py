"""
feedback.py - one retry with feedback. Used by BOTH Part B and Part C.

How it works, for every problem:
  1. Read Part A's saved answer for the same problem and seed.
  2. If it was already valid -> nothing to do.
  3. Otherwise continue the SAME conversation with one feedback message:
        system message -> original prompt -> the model's first answer -> feedback + retry instruction
  4. Check the new answer with VAL, exactly like Part A.

Part B and Part C call run_condition() with "B" or "C" and nothing else changes,
so the ONLY difference between them is the feedback text (see feedback_text below).
"""
import time

from shared import llm, settings
from shared.io_utils import read_json, write_json
from shared.validator import check_response


def feedback_text(condition, first_check):
    """The feedback message - the only thing that differs between B and C."""
    if first_check["status"] == "no_plan":
        return settings.UNREADABLE_FEEDBACK          # same message in B and C
    if condition == "B":
        # detailed: VAL's diagnosis in plain English (falls back to the binary
        # message in the rare case VAL gives no advice to translate)
        return first_check["feedback"] or settings.GENERIC_FEEDBACK
    if condition == "C":
        return settings.GENERIC_FEEDBACK             # binary: "The above plan is invalid."
    raise ValueError(f"Unknown condition {condition}")


def run_condition(condition, seed, ids=None, client=None, overwrite=False):
    # --- Part A's answers for this seed are the starting point ---
    a_file = settings.RESULTS / "A" / f"run_seed{seed}.json"
    if not a_file.exists():
        raise SystemExit(f"Run Part A first for --set {settings.PROBLEM_SET} --seed {seed} (missing {a_file}).")
    part_a = {row["instance_id"]: row for row in read_json(a_file)["rows"]}

    # --- If this run was started before, reuse the finished problems ---
    out_file = settings.RESULTS / condition / f"run_seed{seed}.json"
    finished = {}
    if out_file.exists() and not overwrite:
        finished = {row["instance_id"]: row for row in read_json(out_file)["rows"]
                    if row.get("final_status") != "api_error"}

    rows = []
    for problem_id in ids or settings.INSTANCE_IDS:
        if problem_id in finished:
            rows.append(finished[problem_id])
            continue

        a = part_a[problem_id]
        row = {"instance_id": problem_id, "condition": condition, "seed": seed,
               "first_status": a.get("check", {}).get("status"),
               "first_failure_type": a.get("check", {}).get("failure_type")}

        if "api_error" in a:                                  # Part A failed for this problem
            row.update(retried=False, final_status="skipped_api_error_in_A")
        elif a["check"]["status"] == "valid":                 # already valid: no feedback needed
            row.update(retried=False, final_status="valid")
        else:                                                 # rejected or no plan: give feedback, retry once
            feedback = feedback_text(condition, a["check"])
            messages = [
                {"role": "system", "content": settings.SYSTEM_PROMPT},
                {"role": "user", "content": a["query"]},                       # original prompt
                {"role": "assistant", "content": a["response"]},               # the model's first answer
                {"role": "user", "content": feedback + "\n\n" + settings.RETRY_INSTRUCTION},
            ]
            row.update(retried=True, feedback=feedback)
            try:
                answer, tokens, info = llm.chat(messages, seed, client=client)
                check = check_response(problem_id, answer)                   # same scoring as Part A
                row.update(response=answer, usage=tokens, meta=info, check=check,
                           final_status=check["status"])
            except Exception as error:                        # e.g. internet drop: rerun later
                row.update(api_error=f"{type(error).__name__}: {error}", final_status="api_error")
                time.sleep(2)

        rows.append(row)
        print(f"[{condition} {settings.PROBLEM_SET} seed {seed}] ID {problem_id}: "
              f"{row['first_status']} -> {row['final_status']}", flush=True)

        # Save after every problem, so nothing is lost if the run stops.
        write_json(out_file, {"part": condition, "problem_set": settings.PROBLEM_SET, "seed": seed,
                              "model": settings.MODEL, "temperature": settings.TEMPERATURE, "rows": rows})
    return out_file
