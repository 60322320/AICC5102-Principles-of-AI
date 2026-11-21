"""
extra_checks.py - extra numbers reported in the paper that summarize.py does not print.

Reads ONLY the saved files in results/ and the authors' saved GPT-4 answers in original/.
No API calls, no VAL, no cost, and it changes no files.

Usage, from the planbench_project folder:
    python analysis/extra_checks.py

It prints:
  1. Answers with a complete [PLAN] ... [PLAN END] block (GPT-4.1-mini Part A and GPT-4)
  2. Median answer length in characters (GPT-4.1-mini Part A and GPT-4)
  3. Net additional repairs of B over C, by problem set
  4. B - C repair-rate difference with a 95% problem-level bootstrap interval
  5. The same comparison on B/C pairs with matching backend fingerprints
  6. Output tokens per retry in B and C, by problem set
"""
import json
import random
import re
import statistics
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT / "results"
BENCH_RESULTS = PROJECT / "original" / "LLMs-Planning" / "plan-bench" / "results"
SETS = {"small": ("3 blocks", "blocksworld_3"), "main": ("4-5 blocks", "blocksworld")}
SEEDS = [1, 2, 3]
PLAN_BLOCK = re.compile(r"\[PLAN\](.*?)\[PLAN END\]", re.S | re.I)   # same pattern as shared/planbench.py


def rows(problem_set, part, seed):
    """Rows of one saved run, keyed by problem ID."""
    path = RESULTS / problem_set / part / f"run_seed{seed}.json"
    return {r["instance_id"]: r for r in json.loads(path.read_text(encoding="utf-8"))["rows"]}


def fixed(row):
    return row.get("final_status") == "valid"


# ---------------------------------------------------------------------------
# Load everything once
# ---------------------------------------------------------------------------
A, B, C = {}, {}, {}
for s in SETS:
    for seed in SEEDS:
        A[s, seed], B[s, seed], C[s, seed] = rows(s, "A", seed), rows(s, "B", seed), rows(s, "C", seed)

# Paired outcomes of every plan VAL rejected in Part A: (set, problem) -> [(B fixed, C fixed, same fingerprint), ...]
pairs = {}
for (s, seed), b_rows in B.items():
    for pid, b in b_rows.items():
        if b.get("first_status") == "rejected":
            c = C[s, seed][pid]
            same_fp = (b.get("meta") or {}).get("system_fingerprint") == (c.get("meta") or {}).get("system_fingerprint")
            pairs.setdefault((s, pid), []).append((fixed(b), fixed(c), same_fp))

print("=" * 72)
print("1. Answers with a complete [PLAN] ... [PLAN END] block")
answers = [r.get("response") or "" for (s, seed), a in A.items() for r in a.values()]
print(f"   GPT-4.1-mini, Part A: {sum(bool(PLAN_BLOCK.search(x)) for x in answers)} / {len(answers)}")
gpt4 = []
for s, (_, folder) in SETS.items():
    saved = json.loads((BENCH_RESULTS / folder / "gpt-4_chat" / "task_1_plan_generation.json").read_text(encoding="utf-8"))
    gpt4 += [x.get("llm_raw_response") or "" for x in saved["instances"]]
print(f"   GPT-4, authors' saved answers: {sum(bool(PLAN_BLOCK.search(x)) for x in gpt4)} / {len(gpt4)}")

print("\n2. Median answer length (characters)")
print(f"   GPT-4.1-mini, Part A: {statistics.median(len(x) for x in answers):,.0f}")
print(f"   GPT-4, authors' saved answers: {statistics.median(len(x) for x in gpt4):,.0f}")

print("\n3. Net additional repairs of B over C (all seeds)")
total_net = 0
for s, (label, _) in SETS.items():
    b = sum(x[0] for k, v in pairs.items() if k[0] == s for x in v)
    c = sum(x[1] for k, v in pairs.items() if k[0] == s for x in v)
    total_net += b - c
    print(f"   {label:<10}: B fixed {b}, C fixed {c}, net {b - c:+d}")
print(f"   {'All 600':<10}: net {total_net:+d}")

print("\n4. B - C repair rate, pooled over seeds, 95% problem-level bootstrap")
print("   (resample problems rejected in at least one seed, keeping all seeds of a problem together;")
print("    5,000 resamples, percentile interval, random seed 0)")


def pooled_diff(keys):
    outcomes = [x for k in keys for x in pairs[k]]
    return 100 * (sum(x[0] for x in outcomes) - sum(x[1] for x in outcomes)) / len(outcomes)


rng = random.Random(0)
for name, keep in [("3 blocks", lambda k: k[0] == "small"), ("4-5 blocks", lambda k: k[0] == "main"),
                   ("All 600", lambda k: True)]:
    keys = [k for k in pairs if keep(k)]
    boot = sorted(pooled_diff(rng.choices(keys, k=len(keys))) for _ in range(5000))
    print(f"   {name:<10}: {len(keys)} problems, B - C = {pooled_diff(keys):+.1f} points, "
          f"95% CI [{boot[124]:+.1f}, {boot[4874]:+.1f}]")

print("\n5. Pairs with matching backend fingerprints (B and C retries of the same plan)")
all_pairs = [x for v in pairs.values() for x in v]
same = [x for x in all_pairs if x[2]]
b_rate, c_rate = 100 * sum(x[0] for x in same) / len(same), 100 * sum(x[1] for x in same) / len(same)
print(f"   different fingerprints: {len(all_pairs) - len(same)} of {len(all_pairs)} pairs")
print(f"   matching pairs: {len(same)}; B repaired {b_rate:.1f}%, C {c_rate:.1f}%, difference {b_rate - c_rate:+.1f} points")

print("\n6. Output tokens in the retries (rejected and no-plan answers, all seeds)")
for s, (label, _) in SETS.items():
    for part, store in [("B", B), ("C", C)]:
        retried = [r for seed in SEEDS for r in store[s, seed].values() if r.get("retried")]
        out = sum((r.get("usage") or {}).get("output_tokens", 0) for r in retried)
        print(f"   {label:<10} {part}: {out:>8,} output tokens over {len(retried)} retries "
              f"= {out / len(retried):,.0f} per retry")
print("=" * 72)
