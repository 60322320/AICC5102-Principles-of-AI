"""
PART A - Reproduction check of the paper's evaluation.  Owner: Samar Ahmed

The PlanBench repository includes the authors' own GPT-4 answers for all 600
Blocksworld problems in the paper (100 with 3 blocks + 500 with 4-5 blocks).
This script scores every one of those saved answers with our pipeline
(PlanBench's extractor + VAL) and compares with the authors' verdicts.

Expected: 49/100 + 157/500 = 206/600 (34.3%), the number in the paper's Table 1.
No API calls - it costs nothing.

Usage:  python part_A_baseline/reproduce_paper_gpt4.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # so "shared" can be imported
from shared import settings                        # noqa: E402
from shared.io_utils import read_json, write_json  # noqa: E402
from shared.validator import check_response        # noqa: E402

total = {"n": 0, "authors_valid": 0, "our_valid": 0, "agreement": 0}
per_set = {}

for set_name in ("small", "main"):
    settings.use_set(set_name)
    saved = read_json(settings.GPT4_RESULTS)          # the authors' saved GPT-4 answers

    rows = []
    for answer in saved["instances"]:
        our_verdict = check_response(answer["instance_id"], answer["llm_raw_response"],
                                     whole_response=True)["status"] == "valid"   # paper's scoring
        rows.append({"instance_id": answer["instance_id"],
                     "authors_valid": bool(answer["llm_correct"]), "our_valid": our_verdict})

    summary = {"label": settings.PROBLEM_SETS[set_name]["label"], "n": len(rows),
               "authors_valid": sum(r["authors_valid"] for r in rows),
               "our_valid": sum(r["our_valid"] for r in rows),
               "agreement": sum(r["authors_valid"] == r["our_valid"] for r in rows)}
    write_json(settings.RESULTS / "reproduction_gpt4_saved.json", {"summary": summary, "rows": rows})
    per_set[set_name] = summary
    for key in total:
        total[key] += summary[key]
    print(f"{set_name:5} ({summary['label']}): authors {summary['authors_valid']}/{summary['n']}, "
          f"our pipeline {summary['our_valid']}/{summary['n']}, agreement {summary['agreement']}/{summary['n']}")

print(f"TOTAL: authors {total['authors_valid']}/{total['n']} ({100 * total['authors_valid'] / total['n']:.1f}%), "
      f"our pipeline {total['our_valid']}/{total['n']}, agreement {total['agreement']}/{total['n']}")
print("Paper (Table 1): GPT-4, one-shot Blocksworld = 206/600 (34.3%)")
write_json(settings.PROJECT / "results" / "reproduction_gpt4_600.json", {"per_set": per_set, "total": total})
