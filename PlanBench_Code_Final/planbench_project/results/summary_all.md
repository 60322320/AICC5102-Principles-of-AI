# Results - model gpt-4.1-mini-2025-04-14, temperature 0, seeds [1, 2, 3]

## Table 1 - Part A vs the paper: valid first plans (%)

|  | 3 blocks (100) | 4-5 blocks (500) | All 600 |
|---|---|---|---|
| GPT-4, authors' saved answers, scored by our pipeline | 49/100 (49.0%) | 157/500 (31.4%) | 206/600 (34.3%) |
| GPT-4.1-mini, official scoring (whole answer) | 33.0 ± 2.6 | 12.5 ± 2.2 | 15.9 ± 1.4 |
| GPT-4.1-mini, final [PLAN] block | 78.0 ± 4.0 | 37.8 ± 0.7 | 44.5 ± 0.9 |

## Table 2 - Valid plans after one retry (%)

| Condition | 3 blocks (100) | 4-5 blocks (500) | All 600 |
|---|---|---|---|
| A: no feedback | 78.0 ± 4.0 | 37.8 ± 0.7 | 44.5 ± 0.9 |
| C: binary feedback | 89.3 ± 3.5 | 53.1 ± 1.7 | 59.2 ± 1.7 |
| B: detailed feedback | 90.0 ± 1.0 | 60.0 ± 1.7 | 65.0 ± 1.3 |

## Table 3 - Repair of plans rejected by VAL (main result)

|  | 3 blocks (100) | 4-5 blocks (500) | All 600 |
|---|---|---|---|
| Rejected in Part A (per seed) | 21 ± 4 | 299 ± 4 | 320 ± 6 |
| B repair rate (%) | 55.7 ± 5.2 | 36.6 ± 2.8 | 37.9 ± 3.1 |
| C repair rate (%) | 53.8 ± 6.7 | 25.1 ± 2.0 | 27.0 ± 2.0 |
| B − C (percentage points) | +1.9 ± 11.8 | +11.5 ± 3.8 | +10.9 ± 4.2 |
| Seeds where B beat C | 2/3 | 3/3 | 3/3 |
| Fixed by B only / C only, all seeds (McNemar p) | 10 / 8 (p = 0.815) | 182 / 79 (p = 1.59e-10) | 192 / 87 (p = 2.97e-10) |
| No plan in A / recovered by B / by C, all seeds | 2 / 0 / 0 | 37 / 5 / 5 | 39 / 5 / 5 |

## Table 4 - Per seed

| Set | Seed | A valid | A rejected | A no plan | B fixed | B repair % | C fixed | C repair % | B − C (pp) |
|---|---|---|---|---|---|---|---|---|---|
| 3 blocks (100) | 1 | 78/100 | 21 | 1 | 12 | 57.1 | 11 | 52.4 | +4.8 |
| 3 blocks (100) | 2 | 74/100 | 25 | 1 | 15 | 60.0 | 12 | 48.0 | +12.0 |
| 3 blocks (100) | 3 | 82/100 | 18 | 0 | 9 | 50.0 | 11 | 61.1 | -11.1 |
| 4-5 blocks (500) | 1 | 185/500 | 302 | 13 | 110 | 36.4 | 69 | 22.8 | +13.6 |
| 4-5 blocks (500) | 2 | 191/500 | 299 | 10 | 118 | 39.5 | 77 | 25.8 | +13.7 |
| 4-5 blocks (500) | 3 | 191/500 | 295 | 14 | 100 | 33.9 | 79 | 26.8 | +7.1 |
| All 600 | 1 | 263/600 | 323 | 14 | 122 | 37.8 | 80 | 24.8 | +13.0 |
| All 600 | 2 | 265/600 | 324 | 11 | 133 | 41.0 | 89 | 27.5 | +13.6 |
| All 600 | 3 | 273/600 | 313 | 14 | 109 | 34.8 | 90 | 28.8 | +6.1 |

## Table 5 - Repair by type of VAL error, All 600, all seeds

| Error in the first plan | B fixed | C fixed |
|---|---|---|
| an action was not allowed (precondition) | 349/908 (38%) | 242/908 (27%) |
| all steps ran, goal not reached | 15/52 (29%) | 17/52 (33%) |

## Table 6 - Tokens used, All 600, all seeds

| Part | Input | Output |
|---|---|---|
| A | 1,083,456 | 528,244 |
| B | 964,114 | 159,826 |
| C | 931,792 | 291,071 |
