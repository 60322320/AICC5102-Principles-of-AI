# PlanBench: does detailed validator feedback help an LLM fix invalid plans?

AICC5102 Principles of AI, Fall 2026, Section 1, Research Reproduction and Extension.

**Research question:** Does giving an LLM detailed validator feedback help it fix invalid
Blocksworld plans more than just telling it the plan is invalid?

**Paper:** Valmeekam et al., *PlanBench: An Extensible Benchmark for Evaluating Large Language
Models on Planning and Reasoning about Change*, NeurIPS 2023 (Datasets and Benchmarks).

**Code:** <https://github.com/karthikv792/LLMs-Planning> (MIT License). The official files this
project needs are copied unchanged into `original/LLMs-Planning/`.

## The three parts

| Part | Owner | What it does | Role |
|---|---|---|---|
| A | Samar Ahmed (60094682)| Official PlanBench prompts, no feedback | Reproduction (baseline) |
| B | Maryam Alkhaldi (60322320) | Rejected plan → VAL's detailed error message → one retry | Extension |
| C | Maryam Almohamadi (60325208) | Rejected plan → "The above plan is invalid." → one retry | Ablation (B without the details) |


## Folders

```
README.md                    this file
run_set.sh                   runs A, B and C for one problem set, all 3 seeds
shared/                      code used by ALL parts - this is what keeps the test fair
  settings.py                  every setting: model, temperature, seeds, prompts, feedback texts
  llm.py                       the only place the model is called
  planbench.py                 loads the OFFICIAL PlanBench extractor and feedback functions
  validator.py                 checks an answer with VAL: valid / rejected / no plan
  feedback.py                  one retry with feedback - used by both Part B and Part C
part_A_baseline/             Samar Ahmed
  run_A.py                     the baseline runs
  reproduce_paper_gpt4.py      re-scores the authors' saved GPT-4 answers (no API cost)
  rescore_first_run.py         re-scores our first exploratory run (28 Oct)
part_B_detailed_feedback/    Maryam Alkhaldi:    run_B.py
part_C_binary_feedback/      Maryam Almohamadi: run_C.py
analysis/summarize.py        results tables and figure for the paper
tests/test_pipeline.py       offline test with a fake model and the real VAL (no cost)
original/LLMs-Planning/      official PlanBench files (prompts, problems, extractor, GPT-4 answers)
results/                     everything the runs produce
  A_first_run_28oct/           the first exploratory run (50 problems), kept unchanged
  small/  main/                results per problem set (A/, B/, C/), created by the runs
  summary_all.md               the tables for the paper, created by analysis/summarize.py
```

## Problems: the paper's 600, as two official sets

| Set | Option | Problems | Blocks | GPT-4 in the paper |
|---|---|---|---|---|
| Small | `--set small` | 100 (IDs 2-101) | 3 | 49 valid |
| Main | `--set main` | 500 (IDs 2-501) | 4-5 | 157 valid |
| **Total** | | **600** | | **206 valid (34.3%)** |

## Keeping the test fair

All settings live in `shared/settings.py` and are the same for every part:

- **Model and settings:** `gpt-4.1-mini-2025-04-14` (a fixed version), temperature 0, and
  PlanBench's own system message for chat models, as in the original code.
- **Runs:** 3 runs per set (API seeds 1, 2, 3), reported as mean ± std.
- **B and C retry exactly the same rejected plans from Part A.** The conversation, the retry
  instruction, the model and the VAL check are the same code (`shared/feedback.py`). Only the
  feedback text differs:
  - B gets PlanBench's own plain-English version of VAL's diagnosis: the failing step and the
    condition that wasn't met, or the goal condition that wasn't reached.
  - C gets "The above plan is invalid." This is the first sentence of B's message.
- Plans that are already valid get no feedback. Answers with no readable plan get the same
  "could not be read" message in B and C, and are counted separately.

### How answers are scored

PlanBench's extractor reads every line of an answer. GPT-4.1-mini explains its reasoning before
giving the plan, so its sentences get counted as plan steps. Part A therefore saves two scores:

- `check_official`: the paper's exact scoring (the whole answer). Use this to compare with the paper.
- `check`: the same extractor applied only to the model's last `[PLAN] ... [PLAN END]` block,
  with short names completed ("yellow" becomes "yellow block"). Parts A, B and C all use this
  score for the experiment.

## Setup (Ubuntu / WSL, once)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # OPENAI_API_KEY and VAL folder in .env
```

`VAL` is the folder containing the compiled `validate` program. We used **VAL Version 4**
(the PDDL+ plan validation tool by Long, Howey, Cresswell and Fox), source downloaded from
<https://github.com/KCL-Planning/VAL> and built on Ubuntu (WSL):

```bash
sudo apt install build-essential flex bison
cd ~/VAL && make validate        # in the downloaded VAL source folder
./validate                       # should print "VAL: The PDDL+ plan validation tool ... Version 4"
```

Then set `VAL=/home/<you>/VAL` in `.env`. To check that your VAL build gives the same verdicts as
the authors', run `python part_A_baseline/reproduce_paper_gpt4.py` (should show 206/600, agreement 600/600).

## Commands, in order

Open Ubuntu, start with:

```bash
cd ~/planbench_project && source .venv/bin/activate
```

```bash
# 1. Offline checks - free
python tests/test_pipeline.py                    # should end with ALL TESTS PASSED
python part_A_baseline/reproduce_paper_gpt4.py   # should show 206/600, agreement 600/600
python part_A_baseline/rescore_first_run.py      # 8/50 official vs 18/50 final block

# 2. Small set: 100 problems, about 30 minutes
bash run_set.sh small

# 3. Main set: 500 problems, about 2.5 hours
bash run_set.sh main

# 4. Tables and figure (also run automatically at the end of run_set.sh)
python analysis/summarize.py

# 5. Extra numbers in the paper (bootstrap intervals, fingerprint check, token split) - free
python analysis/extra_checks.py
```

- **If a run stops** (internet, sleep), run the same command again. Finished problems are saved
  and skipped, so it continues where it left off.


## Measures (`analysis/summarize.py`)

- **Valid-plan rate:** valid plans out of all problems (for B and C, after the retry).
- **Repair rate (main measure):** plans fixed by the retry ÷ plans VAL rejected in Part A.
- **B − C:** the difference in repair rate, in percentage points, per seed. Also reported: how
  many seeds B won, and an exact McNemar test on the plans fixed by only one of B or C.
- **Also reported:** repair rate by type of VAL error, answers with no plan, and tokens used.
