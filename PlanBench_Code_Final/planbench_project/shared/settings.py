"""
settings.py - every setting of the experiment, in one place.

Parts A, B and C all read their settings from this file. That is what makes
the comparison fair: nobody can accidentally use a different model,
temperature or prompt in one part.
"""
import os
from pathlib import Path

# Load OPENAI_API_KEY and VAL from the .env file (if python-dotenv is installed).
try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

PROJECT = Path(__file__).resolve().parents[1]          # the planbench_project folder
if load_dotenv:
    load_dotenv(PROJECT / ".env")

# ---------------------------------------------------------------------------
# 1. Where the official PlanBench files are
#    (copied unchanged from https://github.com/karthikv792/LLMs-Planning)
# ---------------------------------------------------------------------------
BENCH = PROJECT / "original" / "LLMs-Planning" / "plan-bench"
DOMAIN_FILE = BENCH / "instances" / "blocksworld" / "generated_domain.pddl"   # Blocksworld rules

# Folder that contains the compiled VAL program called `validate` (set in .env).
VAL_DIR = os.getenv("VAL", "")

# ---------------------------------------------------------------------------
# 2. The two official problem sets
#    The paper's 600 Blocksworld problems are stored as two separate sets.
#    GPT-4 in the paper: 49/100 + 157/500 = 206/600 (34.3%).
# ---------------------------------------------------------------------------
PROBLEM_SETS = {
    "small": {                                   # 100 problems with 3 blocks
        "config": "blocksworld_3.yaml",
        "folder": "blocksworld_3",
        "instances": "generated_basic_3",
        "ids": list(range(2, 102)),              # problem IDs 2 ... 101
        "label": "3 blocks",
    },
    "main": {                                    # 500 problems with 4-5 blocks
        "config": "blocksworld.yaml",
        "folder": "blocksworld",
        "instances": "generated_basic",
        "ids": list(range(2, 502)),              # problem IDs 2 ... 501
        "label": "4-5 blocks",
    },
}


def use_set(name):
    """Point all file paths at one problem set ('small' or 'main').

    Script calls this, based on its --set option.
    Results of each set are saved in their own folder: results/small or results/main.
    """
    global PROBLEM_SET, CONFIG_FILE, PROMPT_FILE, INSTANCE_FILE, GPT4_RESULTS, INSTANCE_IDS, RESULTS
    s = PROBLEM_SETS[name]
    PROBLEM_SET = name
    CONFIG_FILE = BENCH / "configs" / s["config"]                                    # action wording
    PROMPT_FILE = BENCH / "prompts" / s["folder"] / "task_1_plan_generation.json"    # official prompts
    INSTANCE_FILE = str(BENCH / "instances" / "blocksworld" / s["instances"] / "instance-{}.pddl")
    GPT4_RESULTS = BENCH / "results" / s["folder"] / "gpt-4_chat" / "task_1_plan_generation.json"
    INSTANCE_IDS = s["ids"]
    RESULTS = PROJECT / "results" / name


def add_set_argument(parser):
    """Adds the --set option to a script's command line."""
    parser.add_argument("--set", choices=["small", "main"], default="main",
                        help="small = 100 problems (3 blocks), main = 500 problems (4-5 blocks)")


use_set("main")   # default until a script chooses a set

# ---------------------------------------------------------------------------
# 3. Experiment settings - identical for Parts A, B and C
# ---------------------------------------------------------------------------
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini-2025-04-14")
TEMPERATURE = 0          # as in PlanBench's original code for GPT-4
SEEDS = [1, 2, 3]        # three runs; the seed is passed to the API

# The system message PlanBench's original code uses for chat models.
SYSTEM_PROMPT = "You are the planner assistant who comes up with correct plans."

# Sent after the feedback in Parts B and C (exactly the same words in both).
RETRY_INSTRUCTION = ("Please provide a corrected plan for the same problem. "
                     "Write the plan between [PLAN] and [PLAN END], one action per line.")

# Part C’s entire message
# Part C's feedback. It is the first sentence of Part B's detailed message,
# so Part C is exactly Part B with the details removed.
GENERIC_FEEDBACK = "The above plan is invalid."

# Sent in BOTH Part B and Part C when no plan could be read from the answer
# (VAL has nothing to check, so there is no detailed message to give).
UNREADABLE_FEEDBACK = ("Your plan could not be read: no valid actions were found. "
                       "Use the action wording from the problem description, for example "
                       "'unstack the red block from on top of the blue block'.")
