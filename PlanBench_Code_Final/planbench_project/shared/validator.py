"""
validator.py - checks a model's answer with VAL. Used the same way by every part.

check_response(problem_id, answer) does three steps:
  1. extract the plan from the answer (PlanBench's own extractor)
  2. run VAL on the plan
  3. if VAL rejects it, turn VAL's report into plain English (PlanBench's own function)

It returns a dictionary:
  status        'valid', 'rejected' (VAL said no) or 'no_plan' (nothing could be extracted)
  failure_type  'precondition' (an action was not allowed), 'goal' (all steps ran
                but the goal was not reached), 'no_plan', or None if valid
  plan          the extracted plan (PDDL text)
  n_actions     number of actions in the plan
  feedback      the plain-English error message (used by Part B), or None
  val_output    VAL's raw output, kept for checking
"""
import os
import subprocess
import tempfile
from pathlib import Path

from shared import settings
from shared.planbench import final_plan_text, official_extract, reformat_feedback, validation_message


def _find_validate_program():
    """Path of VAL's `validate` program, from VAL=... in the .env file."""
    if not settings.VAL_DIR:
        raise SystemExit("VAL is not set. Add VAL=/home/<you>/VAL to the .env file.")
    for name in ("validate", "Validate"):
        path = Path(settings.VAL_DIR) / name
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    raise SystemExit(f"Could not find the 'validate' program in VAL={settings.VAL_DIR}")


def run_val(problem_id, plan_file):
    """Run `validate -v domain problem plan` and read VAL's 'Plan Repair Advice'.

    The logic is the same as PlanBench's own get_val_feedback().
    """
    command = [_find_validate_program(), "-v", str(settings.DOMAIN_FILE),
               settings.INSTANCE_FILE.format(problem_id), str(plan_file)]
    output = subprocess.run(command, capture_output=True, text=True, timeout=120).stdout

    # Collect the lines of VAL's "Plan Repair Advice" section.
    advice, in_advice = [], False
    for line in output.split("\n"):
        if "Plan Repair" in line:
            in_advice = True
            continue
        if "Failed plans" in line:
            in_advice = False
        if in_advice and line:
            advice.append(line)

    unmet_preconditions, unmet_goals = reformat_feedback(advice)
    feedback = {
        "validation_info": {"is_valid_plan": "Plan valid" in output},
        "validation_message": "\n".join(unmet_goals or unmet_preconditions),
        "unmet_info": {"unmet_precond": unmet_preconditions, "unmet_goal": unmet_goals},
    }
    return feedback, output


def check_response(problem_id, answer, whole_response=False):
    """Score one answer.

    whole_response=True  -> the OFFICIAL PlanBench scoring (extract from every line).
    whole_response=False -> our final-[PLAN]-block rule (used for A, B and C).
    """
    text = (answer or "") if whole_response else final_plan_text(answer)

    with tempfile.TemporaryDirectory() as tmp:
        plan_file = Path(tmp) / "plan.pddl"

        # Step 1: extract the plan.
        plan = official_extract(text, plan_file)
        n_actions = len([line for line in plan.splitlines() if line.strip()])
        if n_actions == 0:
            return {"status": "no_plan", "failure_type": "no_plan", "plan": "", "n_actions": 0,
                    "feedback": None, "val_output": ""}

        # Step 2: check it with VAL.
        val_feedback, val_output = run_val(problem_id, plan_file)

    if val_feedback["validation_info"]["is_valid_plan"]:
        return {"status": "valid", "failure_type": None, "plan": plan, "n_actions": n_actions,
                "feedback": None, "val_output": val_output}

    # Step 3: rejected - describe the error in plain English.
    failure_type = "goal" if val_feedback["unmet_info"]["unmet_goal"] else "precondition"
    return {"status": "rejected", "failure_type": failure_type, "plan": plan, "n_actions": n_actions,
            "feedback": validation_message(val_feedback), "val_output": val_output}
