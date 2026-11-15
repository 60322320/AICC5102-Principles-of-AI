"""
summarize.py - makes the results tables and figure for the paper.

Reads  results/small/{A,B,C}/run_seed*.json  and  results/main/{A,B,C}/run_seed*.json
Writes results/summary_<all|small|main>.md      tables to copy into the paper
       results/summary_<...>_per_seed.csv        the same numbers per seed
       results/fig_valid_rate_<...>.png          bar chart

What is measured
  valid rate   valid plans / number of problems  (for B and C: after the one retry)
  repair rate  plans fixed by the retry / plans VAL rejected in Part A   <- main measure
  B - C        repair rate of B minus repair rate of C, in percentage points, per seed
  no plan      answers with nothing to extract; B and C send them the same message,
               so they are counted separately and not included in the repair rate
All "mean ± std" values are over the 3 seeds.
"""
import argparse
import csv
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared import settings
from shared.io_utils import read_json

parser = argparse.ArgumentParser()
parser.add_argument("--set", choices=["all", "small", "main"], default="all")
CHOICE = parser.parse_args().set
SETS = ["small", "main"] if CHOICE == "all" else [CHOICE]
RESULTS = settings.PROJECT / "results"
NAMES = {"small": "3 blocks (100)", "main": "4-5 blocks (500)", "all": "All 600"}


def load_part(part, seed, sets):
    """All rows of one part and seed, for one or more sets.
    Keys are (set, problem ID), so the two sets can be combined.
    Returns None if a file is missing (that seed has not been run yet)."""
    rows = {}
    for s in sets:
        path = RESULTS / s / part / f"run_seed{seed}.json"
        if not path.exists():
            return None
        for row in read_json(path)["rows"]:
            rows[(s, row["instance_id"])] = row
    return rows


def percent(part, whole):
    return 100.0 * part / whole if whole else float("nan")


def mean_std(values, fmt="{:.1f} ± {:.1f}"):
    values = [v for v in values if not math.isnan(v)]
    if not values:
        return "–"
    std = statistics.stdev(values) if len(values) > 1 else 0.0
    return fmt.format(statistics.mean(values), std)


def mcnemar_p(only_b, only_c):
    """Exact two-sided McNemar test on problems fixed by only one of B and C."""
    n = only_b + only_c
    if n == 0:
        return 1.0
    k = min(only_b, only_c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def count_tokens(rows):
    used_in = sum((row.get("usage") or {}).get("input_tokens") or 0 for row in rows.values())
    used_out = sum((row.get("usage") or {}).get("output_tokens") or 0 for row in rows.values())
    return used_in, used_out


# ---------------------------------------------------------------------------
# The analysis, for one group of sets (e.g. just "small", or "small"+"main")
# ---------------------------------------------------------------------------
def analyse(sets):
    n_problems = sum(len(settings.PROBLEM_SETS[s]["ids"]) for s in sets)
    per_seed = []
    fixed_only_by_b = fixed_only_by_c = 0
    by_failure = {c: {"precondition": [0, 0], "goal": [0, 0]} for c in "BC"}   # [fixed, total]
    tokens = {p: [0, 0] for p in "ABC"}

    for seed in settings.SEEDS:
        part_a = load_part("A", seed, sets)
        if part_a is None:
            continue                                   # this seed is not finished yet

        # Part A: how did the first attempts go?
        status = {key: row.get("check", {}).get("status") for key, row in part_a.items()}
        rejected = {key for key, s in status.items() if s == "rejected"}
        no_plan = {key for key, s in status.items() if s == "no_plan"}
        r = {"seed": seed, "n": n_problems,
             "A_valid": sum(s == "valid" for s in status.values()),
             "A_valid_official": sum(row.get("check_official", {}).get("status") == "valid" for row in part_a.values()),
             "A_rejected": len(rejected), "A_no_plan": len(no_plan),
             "api_errors": sum("api_error" in row for row in part_a.values())}
        t = count_tokens(part_a); tokens["A"][0] += t[0]; tokens["A"][1] += t[1]

        # Parts B and C: which plans did the retry fix?
        fixed = {}
        for part in "BC":
            rows = load_part(part, seed, sets)
            if rows is None:
                continue
            fixed[part] = {key for key, row in rows.items() if row.get("retried") and row.get("final_status") == "valid"}
            r[f"{part}_valid"] = r["A_valid"] + len(fixed[part])
            r[f"{part}_repaired"] = len(fixed[part] & rejected)
            r[f"{part}_repair_rate"] = percent(r[f"{part}_repaired"], len(rejected))
            r[f"{part}_recovered"] = len(fixed[part] & no_plan)
            r["api_errors"] += sum(row.get("final_status") == "api_error" for row in rows.values())
            for key in rejected:
                kind = part_a[key]["check"]["failure_type"]
                by_failure[part][kind][1] += 1
                by_failure[part][kind][0] += key in fixed[part]
            t = count_tokens(rows); tokens[part][0] += t[0]; tokens[part][1] += t[1]

        if "B" in fixed and "C" in fixed:
            r["B_minus_C_pp"] = r["B_repair_rate"] - r["C_repair_rate"]
            fixed_only_by_b += len((fixed["B"] - fixed["C"]) & rejected)
            fixed_only_by_c += len((fixed["C"] - fixed["B"]) & rejected)
        per_seed.append(r)

    return {"n": n_problems, "per_seed": per_seed, "only_b": fixed_only_by_b, "only_c": fixed_only_by_c,
            "by_failure": by_failure, "tokens": tokens}


groups = {s: analyse([s]) for s in SETS}
if len(SETS) > 1:
    groups["all"] = analyse(SETS)
if not any(g["per_seed"] for g in groups.values()):
    raise SystemExit("No results yet. Run Part A first (see README.md).")
columns = list(groups)                                   # e.g. ["small", "main", "all"]


def values(key, group):
    """One number per finished seed, for one group."""
    return [r[key] for r in groups[group]["per_seed"] if key in r]


def table_header(first_column):
    return [f"| {first_column} | " + " | ".join(NAMES[c] for c in columns) + " |",
            "|---" * (len(columns) + 1) + "|"]


# ---------------------------------------------------------------------------
# Build the tables
# ---------------------------------------------------------------------------
lines = [f"# Results - model {settings.MODEL}, temperature {settings.TEMPERATURE}, seeds {settings.SEEDS}", ""]
for c in columns:
    done = len(groups[c]["per_seed"])
    if done < len(settings.SEEDS):
        lines.append(f"NOTE: {NAMES[c]} has only {done} finished seed(s).")

# Table 1: Part A next to the paper's GPT-4 result
lines += ["## Table 1 - Part A vs the paper: valid first plans (%)", ""] + table_header("")
reproduction_file = RESULTS / "reproduction_gpt4_600.json"
if reproduction_file.exists():
    rep = read_json(reproduction_file)
    gpt4 = dict(rep["per_set"], all=rep["total"])
    lines.append("| GPT-4, authors' saved answers, scored by our pipeline | " + " | ".join(
        f"{gpt4[c]['our_valid']}/{gpt4[c]['n']} ({percent(gpt4[c]['our_valid'], gpt4[c]['n']):.1f}%)" for c in columns) + " |")
for key, label in (("A_valid_official", "GPT-4.1-mini, official scoring (whole answer)"),
                   ("A_valid", "GPT-4.1-mini, final [PLAN] block")):
    lines.append(f"| {label} | " + " | ".join(
        mean_std([percent(v, groups[c]['n']) for v in values(key, c)]) for c in columns) + " |")

# Table 2: overall validity after one retry
lines += ["", "## Table 2 - Valid plans after one retry (%)", ""] + table_header("Condition")
for key, label in (("A_valid", "A: no feedback"), ("C_valid", "C: binary feedback"), ("B_valid", "B: detailed feedback")):
    lines.append(f"| {label} | " + " | ".join(
        mean_std([percent(v, groups[c]['n']) for v in values(key, c)]) for c in columns) + " |")

# Table 3: the main result - repair rate
lines += ["", "## Table 3 - Repair of plans rejected by VAL (main result)", ""] + table_header("")
for key, label, fmt in (("A_rejected", "Rejected in Part A (per seed)", "{:.0f} ± {:.0f}"),
                        ("B_repair_rate", "B repair rate (%)", "{:.1f} ± {:.1f}"),
                        ("C_repair_rate", "C repair rate (%)", "{:.1f} ± {:.1f}"),
                        ("B_minus_C_pp", "B − C (percentage points)", "{:+.1f} ± {:.1f}")):
    lines.append(f"| {label} | " + " | ".join(mean_std(values(key, c), fmt) for c in columns) + " |")
lines.append("| Seeds where B beat C | " + " | ".join(
    f"{sum(v > 0 for v in values('B_minus_C_pp', c))}/{len(values('B_minus_C_pp', c))}" for c in columns) + " |")
lines.append("| Fixed by B only / C only, all seeds (McNemar p) | " + " | ".join(
    f"{groups[c]['only_b']} / {groups[c]['only_c']} (p = {mcnemar_p(groups[c]['only_b'], groups[c]['only_c']):.3g})"
    for c in columns) + " |")
lines.append("| No plan in A / recovered by B / by C, all seeds | " + " | ".join(
    f"{sum(values('A_no_plan', c))} / {sum(values('B_recovered', c))} / {sum(values('C_recovered', c))}"
    for c in columns) + " |")

# Table 4: every seed separately
lines += ["", "## Table 4 - Per seed", "",
          "| Set | Seed | A valid | A rejected | A no plan | B fixed | B repair % | C fixed | C repair % | B − C (pp) |",
          "|---|---|---|---|---|---|---|---|---|---|"]
for c in columns:
    for r in groups[c]["per_seed"]:
        cell = lambda key, fmt="{}": fmt.format(r[key]) if key in r else "–"
        lines.append(f"| {NAMES[c]} | {r['seed']} | {r['A_valid']}/{r['n']} | {r['A_rejected']} | {r['A_no_plan']} | "
                     f"{cell('B_repaired')} | {cell('B_repair_rate', '{:.1f}')} | {cell('C_repaired')} | "
                     f"{cell('C_repair_rate', '{:.1f}')} | {cell('B_minus_C_pp', '{:+.1f}')} |")

# Table 5: what kind of error did the rejected plans have?
widest = [c for c in columns if groups[c]["per_seed"]][-1]   # largest group with results
bf = groups[widest]["by_failure"]
lines += ["", f"## Table 5 - Repair by type of VAL error, {NAMES[widest]}, all seeds", "",
          "| Error in the first plan | B fixed | C fixed |", "|---|---|---|"]
for kind, label in (("precondition", "an action was not allowed (precondition)"), ("goal", "all steps ran, goal not reached")):
    cell = lambda part: f"{bf[part][kind][0]}/{bf[part][kind][1]} ({percent(*bf[part][kind]):.0f}%)" if bf[part][kind][1] else "–"
    lines.append(f"| {label} | {cell('B')} | {cell('C')} |")

# Table 6: tokens used
tk = groups[widest]["tokens"]
lines += ["", f"## Table 6 - Tokens used, {NAMES[widest]}, all seeds", "", "| Part | Input | Output |", "|---|---|---|"]
lines += [f"| {p} | {tk[p][0]:,} | {tk[p][1]:,} |" for p in "ABC"]

errors = sum(r.get("api_errors", 0) for c in columns for r in groups[c]["per_seed"])
if errors:
    lines += ["", f"WARNING: {errors} API errors. Run the same commands again to retry them before reporting."]

# ---------------------------------------------------------------------------
# Save the tables, the CSV and the figure
# ---------------------------------------------------------------------------
(RESULTS / f"summary_{CHOICE}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
with open(RESULTS / f"summary_{CHOICE}_per_seed.csv", "w", newline="", encoding="utf-8") as f:
    all_rows = [dict(set=c, **r) for c in columns for r in groups[c]["per_seed"]]
    fields = sorted({k for r in all_rows for k in r}, key=lambda k: (k not in ("set", "seed"), k))
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(all_rows)
print("\n".join(lines))

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    fig, ax = plt.subplots(figsize=(5.5, 2.3))
    bars = (("A_valid", "A: no feedback", "#7F7F7F"), ("C_valid", "C: binary", "#E69F00"), ("B_valid", "B: detailed", "#0072B2"))
    x, width = np.arange(len(columns)), 0.26
    for j, (key, label, colour) in enumerate(bars):
        per_group = [[percent(v, groups[c]["n"]) for v in values(key, c)] for c in columns]
        ax.bar(x + (j - 1) * width, [statistics.mean(v) if v else 0 for v in per_group], width,
               yerr=[statistics.stdev(v) if len(v) > 1 else 0 for v in per_group], capsize=2, color=colour, label=label)
    ax.set_xticks(x, [NAMES[c] for c in columns])
    ax.set_ylabel("Valid plans (%)")
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, fontsize=7, ncol=3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(RESULTS / f"fig_valid_rate_{CHOICE}.png", dpi=200)
    print("Figure saved:", RESULTS / f"fig_valid_rate_{CHOICE}.png")
except ImportError:
    print("matplotlib is not installed - skipping the figure")
