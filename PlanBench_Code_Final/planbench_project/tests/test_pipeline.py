"""
test_pipeline.py - offline check of the whole pipeline. No API key, no cost.

Uses a FAKE model (so nothing is sent to OpenAI) and the REAL VAL, on a few
problems from each set. It checks that:
  - VAL accepts the official correct plans
  - our final-[PLAN]-block rule ignores the model's reasoning text
  - wrong plans are rejected and get PlanBench's detailed message
  - Parts B and C send exactly the same conversation apart from the feedback
  - answers with no plan get the same message in B and C
The test writes to a temporary folder, never to results/.

Usage:  python tests/test_pipeline.py
"""
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "part_A_baseline"))
from shared import settings
from shared.feedback import run_condition
from shared.io_utils import read_json
from shared.planbench import config, load_prompts
from shared.validator import check_response
import run_A

TEST_IDS = [2, 3, 4, 5, 6, 7]
all_ok = True


def check(condition, description):
    global all_ok
    print(("PASS " if condition else "FAIL ") + description)
    all_ok &= bool(condition)


def correct_plan_text(prompt):
    """The official correct plan for a problem, written as the model would write it."""
    colour = {name.replace(" block", ""): name for name in config()["encoded_objects"].values()}
    steps = []
    for line in prompt["ground_truth_plan"].strip().splitlines():
        action, *blocks = line.strip("() ").split()
        steps.append(config()["actions"][action].format(*[colour[b] for b in blocks]))
    return "[PLAN]\n" + "\n".join(steps) + "\n[PLAN END]"


class FakeModel:
    """Pretends to be the OpenAI client.
    First attempt: a wrong plan (problem 6: an answer with no plan at all).
    Retry: even problem IDs are fixed, odd ones repeat the same mistake."""

    def __init__(self, prompts):
        self.prompts = prompts
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, model, messages, temperature, seed):
        self.calls.append(messages)
        problem_id = next(i for i, p in self.prompts.items() if p["query"] == messages[1]["content"])
        if len(messages) == 2:                                   # Part A
            text = "I will think about it." if problem_id == 6 else "[PLAN]\npick up the red block\n[PLAN END]"
        elif problem_id % 2 == 0:                                # retry: fixed
            text = correct_plan_text(self.prompts[problem_id])
        else:                                                    # retry: same mistake
            text = messages[2]["content"]
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
                               usage=SimpleNamespace(prompt_tokens=100, completion_tokens=20),
                               model=model, system_fingerprint="test")


for set_name in ("small", "main"):
    print(f"\n--- {set_name} set ---")
    settings.use_set(set_name)
    settings.RESULTS = Path(tempfile.mkdtemp())
    prompts = {p["instance_id"]: p for p in load_prompts(TEST_IDS)}

    # 1. Scoring
    check(all(check_response(i, correct_plan_text(prompts[i]))["status"] == "valid" for i in TEST_IDS),
          "VAL accepts the official correct plans")
    noisy = "First I could pick up the red block, but it is not clear.\n" + correct_plan_text(prompts[2])
    check(check_response(2, noisy)["status"] == "valid", "final [PLAN] block rule ignores reasoning text")
    short = correct_plan_text(prompts[2]).replace(" block", "")
    check(check_response(2, short)["status"] == "valid", "short names ('yellow') are understood")

    # 2. Part A with the fake model
    fake = FakeModel(prompts)
    run_A.run(1, TEST_IDS, client=fake)
    part_a = {r["instance_id"]: r for r in read_json(settings.RESULTS / "A" / "run_seed1.json")["rows"]}
    check(part_a[6]["check"]["status"] == "no_plan", "an answer with no plan is recorded as no_plan")
    check(all(part_a[i]["check"]["status"] == "rejected" for i in TEST_IDS if i != 6), "wrong plans are rejected")
    check(all(part_a[i]["check"]["feedback"].startswith(settings.GENERIC_FEEDBACK) for i in TEST_IDS if i != 6),
          "B's detailed message starts with C's message (C = B without the details)")
    if set_name == "small":
        print("\nExample of Part B's feedback (problem 2):\n" + part_a[2]["check"]["feedback"] + "\n")

    # 3. Parts B and C with the fake model
    start = len(fake.calls)
    run_condition("B", 1, TEST_IDS, client=fake)
    b_calls = fake.calls[start:]
    run_condition("C", 1, TEST_IDS, client=fake)
    c_calls = fake.calls[start + len(b_calls):]
    part_b = {r["instance_id"]: r for r in read_json(settings.RESULTS / "B" / "run_seed1.json")["rows"]}
    part_c = {r["instance_id"]: r for r in read_json(settings.RESULTS / "C" / "run_seed1.json")["rows"]}

    same_conversation = all(b[:3] == c[:3] and b[3]["content"].endswith(settings.RETRY_INSTRUCTION)
                            and c[3]["content"].endswith(settings.RETRY_INSTRUCTION)
                            for b, c in zip(b_calls, c_calls))
    check(len(b_calls) == len(c_calls) == len(TEST_IDS) and same_conversation,
          "B and C send the same conversation; only the feedback differs")
    check(part_b[6]["feedback"] == part_c[6]["feedback"] == settings.UNREADABLE_FEEDBACK,
          "the no-plan answer gets the same message in B and C")
    check(all(part_c[i]["feedback"] == settings.GENERIC_FEEDBACK for i in TEST_IDS if i != 6),
          "C sends only 'The above plan is invalid.'")
    check(all(part_b[i]["final_status"] == ("valid" if i % 2 == 0 else "rejected") for i in TEST_IDS if i != 6),
          "retries are checked with VAL")

print("\nALL TESTS PASSED" if all_ok else "\nSOME TESTS FAILED")
sys.exit(0 if all_ok else 1)
