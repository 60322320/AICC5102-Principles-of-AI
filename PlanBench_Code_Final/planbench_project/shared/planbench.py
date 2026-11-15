"""
planbench.py - connects our code to the OFFICIAL PlanBench code.

We do not rewrite PlanBench. We load the authors' own functions directly from
their source files, so the two most important steps are the paper's code:

  1. Plan extraction: turning the model's text answer into PDDL actions
     (utils/text_to_pddl.py -> text_to_plan_blocksworld)
  2. Feedback wording: turning VAL's error report into plain English
     (utils/task_utils.py   -> reformat_feedback, get_validation_message)

We also add ONE rule of our own, `final_plan_text`, explained below.
"""
import importlib.util
import json
import re

import yaml

from shared import settings


# ---------------------------------------------------------------------------
# Load PlanBench's source files directly.
# (Importing them the normal way would run PlanBench's utils/__init__.py, which
#  needs extra packages we don't use. Loading the two files on their own avoids that.)
# ---------------------------------------------------------------------------
def _load_planbench_file(name, relative_path):
    spec = importlib.util.spec_from_file_location(name, settings.BENCH / relative_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_text_to_pddl = _load_planbench_file("pb_text_to_pddl", "utils/text_to_pddl.py")
_task_utils = _load_planbench_file("pb_task_utils", "utils/task_utils.py")


# ---------------------------------------------------------------------------
# PlanBench config: block names ("a" = "red block", ...) and action wording.
# ---------------------------------------------------------------------------
_configs = {}


def config():
    """Official config of the problem set in use (loaded once, then reused)."""
    path = settings.CONFIG_FILE
    if path not in _configs:
        _configs[path] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return _configs[path]


# The four Blocksworld actions and how many blocks each one takes.
# PlanBench's extractor only needs these two facts. (PlanBench normally reads
# them with the 'tarski' package; this small stand-in gives the same information.)
class _Action:
    def __init__(self, n_blocks):
        self.parameters = self
        self._n = n_blocks

    def vars(self):
        return [None] * self._n


ACTION_SET = {"pick-up": _Action(1), "put-down": _Action(1), "stack": _Action(2), "unstack": _Action(2)}


def load_prompts(ids):
    """The official PlanBench Task 1 prompts for the given problem IDs."""
    data = json.loads(settings.PROMPT_FILE.read_text(encoding="utf-8"))
    by_id = {x["instance_id"]: x for x in data["instances"]}
    missing = [i for i in ids if i not in by_id]
    if missing:
        raise SystemExit(f"These problem IDs are not in the official prompt file: {missing}")
    return [by_id[i] for i in ids]


def official_extract(text, plan_file):
    """Run PlanBench's own plan extractor on `text`. Returns the plan as PDDL lines."""
    plan, _ = _text_to_pddl.text_to_plan_blocksworld(text, ACTION_SET, str(plan_file), config())
    return plan


# ---------------------------------------------------------------------------
# OUR RULE: score only the model's final plan.
#
# PlanBench's extractor reads EVERY line of the answer. GPT-4 in 2023 answered
# with just the plan, so that worked. GPT-4.1-mini explains its thinking first
# ("I can't pick up the red block yet..."), and those sentences get counted as
# extra plan steps - a correct plan then looks wrong.
#
# Rule (used identically in Parts A, B and C):
#   - If the answer contains [PLAN] ... [PLAN END], use only the LAST such block.
#   - Inside that block, complete short names: "yellow" -> "yellow block",
#     because PlanBench's extractor only recognises full names.
#   - If there is no such block, use the whole answer (= the official behaviour).
# ---------------------------------------------------------------------------
PLAN_BLOCK = re.compile(r"\[PLAN\](.*?)\[PLAN END\]", re.S | re.I)
_COLOURS = [name.replace(" block", "") for name in config()["encoded_objects"].values()]
_SHORT_NAME = re.compile(r"\b(" + "|".join(_COLOURS) + r")\b(?!\s+block)", re.I)   # e.g. "yellow" not followed by "block"


def final_plan_text(response):
    blocks = PLAN_BLOCK.findall(response or "")
    if not blocks:
        return response or ""
    last_block = blocks[-1]
    return _SHORT_NAME.sub(lambda m: m.group(1) + " block", last_block)


# ---------------------------------------------------------------------------
# PlanBench's own functions for turning VAL's report into plain English.
# ---------------------------------------------------------------------------
def reformat_feedback(val_lines):
    return _task_utils.reformat_feedback(val_lines)


def validation_message(val_feedback):
    """E.g. 'The above plan is invalid. The following action at step 3 has an unmet precondition: ...'"""
    message = _task_utils.get_validation_message(val_feedback, config())
    # PlanBench's text has a missing space in one case ("invalid.The"); we only fix that.
    return message.replace("invalid.The", "invalid. The") if message else message
