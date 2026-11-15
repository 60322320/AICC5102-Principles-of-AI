# Experiment A - Baseline Results

## Experimental Setup
- Benchmark: PlanBench
- Domain: Blocksworld
- Model: GPT-4.1-mini
- Task: Plan Generation (T1)
- Problems: 50 (IDs 2-51)
- Evaluation: PlanBench with VAL

## Results
- Total problems: 50
- Correct plans: 8
- Accuracy: 16.0%
- Rejected extracted plans: 34
- Extraction failures: 8

## Correct Problem IDs
[12, 18, 19, 20, 26, 42, 46, 50]

## Extraction Failure IDs
[6, 14, 16, 23, 29, 36, 38, 51]

## Discussion
The model successfully generated valid plans for
8 out of 50 problems.

Some responses could not be converted into executable
plans, while other extracted plans were rejected
by the evaluator.

These results represent the baseline performance
under the current evaluation procedure.
