# Wyckoff 1.0 pattern mining: results

Plan: MINING_PLAN.md (frozen before running).

Events: dev: {'NEUTRAL': 247, 'BIG_WIN': 184, 'WIN': 125, 'FAIL': 61, 'INCOMPLETE': 1}, OOS: {'NEUTRAL': 143, 'BIG_WIN': 102, 'WIN': 76, 'FAIL': 33, 'INCOMPLETE': 30}
Development hit rate (Good / (Good+FAIL)): 83.5% of 370; OOS: 84.4% of 211.
Random control days: 5010.

## Mining: 270 tests (single bins + pairs), 79 kept after BH (FDR 10%), 1 survive out of sample

| pattern | n | hit | lift | p | p_BH | lift_vs_random | oos_n | oos_hit | oos_lift | oos_p | survives |
|---|---|---|---|---|---|---|---|---|---|---|---|
| k_up =1 & obv_divergence =0 | 295 | 92.88 | 1.11 | 0.00 | 0.00 | 1.40 | 181 | 81.77 | 0.97 | 0.99 | False |
| k_up =0 | 66 | 46.97 | 0.56 | 0.00 | 0.00 | 0.59 | 27 | 100.00 | 1.19 | 0.99 | False |
| k_up =1 | 304 | 91.45 | 1.10 | 0.00 | 0.00 | 1.22 | 184 | 82.07 | 0.97 | 0.99 | False |
| k_up =1 & is_consolidating =0 | 220 | 94.09 | 1.13 | 0.00 | 0.00 | 1.85 | 108 | 79.63 | 0.94 | 0.97 | False |
| month =2 & obv_divergence =0 | 37 | 48.65 | 0.58 | 0.00 | 0.00 | 1.06 | 2 | 50.00 | 0.59 | 0.09 | False |
| month =2 | 37 | 48.65 | 0.58 | 0.00 | 0.00 | 0.86 | 2 | 50.00 | 0.59 | 0.09 | False |
| base_depth <=28.8 | 74 | 60.81 | 0.73 | 0.00 | 0.00 | 1.79 | 43 | 88.37 | 1.05 | 0.79 | False |
| base_depth <=28.8 & obv_divergence =0 | 69 | 63.77 | 0.76 | 0.00 | 0.00 | 1.99 | 41 | 87.80 | 1.04 | 0.75 | False |
| obv_divergence =0 | 359 | 84.96 | 1.02 | 0.00 | 0.00 | 1.16 | 205 | 83.90 | 0.99 | 0.86 | False |
| k_sma50 (1.76,4.02] | 73 | 68.49 | 0.82 | 0.00 | 0.00 | 1.07 | 22 | 81.82 | 0.97 | 0.36 | False |
| k_up =1 & base_len >118 | 68 | 98.53 | 1.18 | 0.00 | 0.01 | 1.58 | 16 | 75.00 | 0.89 | 0.86 | False |
| base_len >118 & is_consolidating =0 | 63 | 98.41 | 1.18 | 0.00 | 0.01 | 2.22 | 11 | 72.73 | 0.86 | 0.86 | False |
| obv_divergence =0 & base_len >118 | 72 | 97.22 | 1.16 | 0.00 | 0.01 | 1.17 | 15 | 73.33 | 0.87 | 0.89 | False |
| k_up =1 & k_ret20 (8.28,11.6] | 72 | 97.22 | 1.16 | 0.00 | 0.01 | 2.09 | 44 | 75.00 | 0.89 | 0.97 | False |
| ret20 <=12 & ret10 <=8.28 | 35 | 62.86 | 0.75 | 0.00 | 0.01 | 0.12 | 19 | 84.21 | 1.00 | 0.49 | False |
| ret20 <=12 | 74 | 70.27 | 0.84 | 0.00 | 0.01 | 0.26 | 35 | 80.00 | 0.95 | 0.22 | False |
| k_up =1 & atr_vs20 >1.45 | 66 | 96.97 | 1.16 | 0.00 | 0.02 | 2.08 | 21 | 61.90 | 0.73 | 1.00 | False |
| base_len >118 | 74 | 95.95 | 1.15 | 0.00 | 0.02 | 1.04 | 16 | 75.00 | 0.89 | 0.86 | False |
| obv_divergence =0 & ret120 (17.4,31.7] | 65 | 96.92 | 1.16 | 0.00 | 0.02 | 2.31 | 24 | 87.50 | 1.04 | 0.33 | False |
| obv_divergence =0 & k_ret20 (8.28,11.6] | 73 | 95.89 | 1.15 | 0.00 | 0.02 | 2.23 | 46 | 76.09 | 0.90 | 0.96 | False |
| k_ret20 (8.28,11.6] | 73 | 95.89 | 1.15 | 0.00 | 0.02 | 2.07 | 46 | 76.09 | 0.90 | 0.96 | False |
| k_up =1 & ret120 (17.4,31.7] | 64 | 96.88 | 1.16 | 0.00 | 0.02 | 2.07 | 24 | 87.50 | 1.04 | 0.33 | False |
| k_up =1 & vol5_vs60 >3.56 | 62 | 96.77 | 1.16 | 0.00 | 0.02 | 6.52 | 30 | 73.33 | 0.87 | 0.96 | False |
| k_up =1 & prior_rally (16.2,27.6] | 62 | 96.77 | 1.16 | 0.00 | 0.02 | 1.45 | 36 | 91.67 | 1.09 | 0.09 | False |
| k_ret20 <=0.915 | 74 | 71.62 | 0.86 | 0.00 | 0.02 | 0.43 | 28 | 85.71 | 1.02 | 0.58 | False |
| k_ret20 (8.28,11.6] & is_consolidating =0 | 61 | 96.72 | 1.16 | 0.00 | 0.02 | 3.17 | 34 | 70.59 | 0.84 | 0.99 | False |
| obv_divergence =0 & k_sma50 (1.76,4.02] | 70 | 71.43 | 0.86 | 0.00 | 0.02 | 1.22 | 22 | 81.82 | 0.97 | 0.36 | False |
| obv_divergence =0 & ret20 <=12 | 70 | 71.43 | 0.86 | 0.00 | 0.02 | 0.30 | 34 | 79.41 | 0.94 | 0.19 | False |
| k_sma50 <=1.76 | 75 | 72.00 | 0.86 | 0.00 | 0.02 | 0.42 | 23 | 91.30 | 1.08 | 0.83 | False |
| k_up =1 & rs_kse120 (-5.2,6.54] | 60 | 96.67 | 1.16 | 0.00 | 0.02 | 1.94 | 27 | 74.07 | 0.88 | 0.94 | False |
| obv_divergence =0 & bb_compression =0 | 135 | 91.11 | 1.09 | 0.00 | 0.02 | 1.90 | 166 | 84.34 | 1.00 | 0.51 | False |
| prior_rally (16.2,27.6] | 68 | 95.59 | 1.14 | 0.00 | 0.02 | 1.26 | 36 | 91.67 | 1.09 | 0.09 | False |
| obv_divergence =0 & vol10_vs60 (1.9,2.48] | 68 | 95.59 | 1.14 | 0.00 | 0.02 | 2.87 | 28 | 89.29 | 1.06 | 0.22 | False |
| k_sma50 (7.28,10.6] | 76 | 94.74 | 1.13 | 0.00 | 0.02 | 1.68 | 68 | 77.94 | 0.92 | 0.96 | False |
| obv_divergence =0 & prior_rally (16.2,27.6] | 67 | 95.52 | 1.14 | 0.00 | 0.03 | 1.50 | 35 | 91.43 | 1.08 | 0.10 | False |
| ret120 (17.4,31.7] | 67 | 95.52 | 1.14 | 0.00 | 0.03 | 1.97 | 26 | 88.46 | 1.05 | 0.27 | False |
| is_consolidating =1 | 107 | 74.77 | 0.90 | 0.00 | 0.03 | 0.49 | 97 | 88.66 | 1.05 | 0.94 | False |
| is_consolidating =0 | 263 | 87.07 | 1.04 | 0.00 | 0.03 | 1.56 | 114 | 80.70 | 0.96 | 0.94 | False |
| obv_divergence =0 & rs_kse120 (-5.2,6.54] | 64 | 95.31 | 1.14 | 0.01 | 0.04 | 1.51 | 30 | 76.67 | 0.91 | 0.89 | False |
| base_depth >34.4 | 72 | 94.44 | 1.13 | 0.01 | 0.04 | 1.34 | 26 | 84.62 | 1.00 | 0.48 | False |

Top 15 development tests before BH (for context):

| pattern | n | hit | lift | p | p_BH |
|---|---|---|---|---|---|
| k_up =1 & obv_divergence =0 | 295 | 92.88 | 1.11 | 0.00 | 0.00 |
| k_up =1 | 304 | 91.45 | 1.10 | 0.00 | 0.00 |
| k_up =0 | 66 | 46.97 | 0.56 | 0.00 | 0.00 |
| k_up =1 & is_consolidating =0 | 220 | 94.09 | 1.13 | 0.00 | 0.00 |
| month =2 | 37 | 48.65 | 0.58 | 0.00 | 0.00 |
| month =2 & obv_divergence =0 | 37 | 48.65 | 0.58 | 0.00 | 0.00 |
| base_depth <=28.8 | 74 | 60.81 | 0.73 | 0.00 | 0.00 |
| base_depth <=28.8 & obv_divergence =0 | 69 | 63.77 | 0.76 | 0.00 | 0.00 |
| obv_divergence =0 | 359 | 84.96 | 1.02 | 0.00 | 0.00 |
| k_sma50 (1.76,4.02] | 73 | 68.49 | 0.82 | 0.00 | 0.00 |
| k_up =1 & base_len >118 | 68 | 98.53 | 1.18 | 0.00 | 0.01 |
| base_len >118 & is_consolidating =0 | 63 | 98.41 | 1.18 | 0.00 | 0.01 |
| k_up =1 & k_ret20 (8.28,11.6] | 72 | 97.22 | 1.16 | 0.00 | 0.01 |
| obv_divergence =0 & base_len >118 | 72 | 97.22 | 1.16 | 0.00 | 0.01 |
| ret20 <=12 & ret10 <=8.28 | 35 | 62.86 | 0.75 | 0.00 | 0.01 |

## Placebo (labels shuffled, 20 runs): kept counts [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 24, 0, 0, 0, 0, 0, 0, 0, 0, 5] (mean 1.45)

## Logistic regression: AUC dev 0.919, OOS 0.415; p vs shuffled labels 0.963 (null 95th pct 0.595)

Largest coefficients (standardised): k_up +0.99, vol5_vs60 +0.91, ret120 -0.81, vol10_vs60 -0.66, base_depth +0.63, updn_vol20 +0.60, base_len +0.59, ret60 -0.56, rs_kse120 +0.55, obv_divergence -0.55, dist_hi250 +0.53, base_slope +0.52

## V3 vs V3 + surviving pattern

| pattern | period | trades | win | avgR |
|---|---|---|---|---|
| V3 (all) | dev | 411 | 52.07 | 0.15 |
| V3 + ret20 (16.2,21] | dev | 57 | 59.65 | 0.07 |
| V3 (all) | OOS | 357 | 46.50 | 0.10 |
| V3 + ret20 (16.2,21] | OOS | 48 | 50.00 | 0.18 |

## Top-3 surviving patterns: example events

| pattern | symbol | event_date | period | label |
|---|---|---|---|---|
| ret20 (16.2,21] | PASL | 2023-11-17 | dev | WIN |
| ret20 (16.2,21] | AGSML | 2025-12-31 | OOS | WIN |
| ret20 (16.2,21] | FPJM | 2026-07-07 | OOS | BIG_WIN |
| ret20 (16.2,21] | MFL | 2023-11-23 | dev | WIN |
| ret20 (16.2,21] | AKBL | 2023-11-23 | dev | WIN |
| ret20 (16.2,21] | TPLRF1 | 2025-09-17 | OOS | FAIL |
| ret20 (16.2,21] | BIPL | 2023-06-27 | dev | FAIL |
| ret20 (16.2,21] | IMAGE | 2022-02-09 | dev | FAIL |
| ret20 (16.2,21] | AKBL | 2026-01-06 | OOS | FAIL |
| ret20 (16.2,21] | UCAPM | 2025-12-29 | OOS | FAIL |
