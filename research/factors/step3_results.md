# Step 3: JKP Pakistan factors - discovery 2007-2016, confirmation 2017-2025

Frozen plan: research/factors/PREREGISTERED_FACTORS.md (commit 496671d). Metric = long-leg tercile (published direction) minus the Pakistan market factor, monthly, net of 0.6% x assumed turnover. NW t (6 lags). * = factor placed by hand in a theme (verified vs Table 9).

## Data-quality funnel

- Factors in the theme map: 140; portfolio file missing: 0; with a file: 140.
- Fewer than 60 discovery or confirmation months even before the n >= 30 rule: 9.
- Dropped additionally by the n >= 30 stocks per portfolio-month rule: 19.
- **Included: 112 factors.**

## Family-wide tests

- BH (FDR 10%) on discovery: 0 of 112 significant. Discovery pass (t > 2, >= 60% positive years, BH): 0. Confirmation pass: **0**.
- Hansen SPA, discovery: p = 0.422 (best: f_score); confirmation: p = 0.002 (best: ocf_me).

## Themes (equal-weight average of member factors' net excess per month)

| Theme | Members (hand) | Disc net/mo | Disc t | Years + | Conf net/mo | Conf t | 1994-2006 net (t) | 2007-15 | 2016-25 | Disc pass | Conf pass | Excl. hand-mapped: disc t / conf t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| quality | 10 (0) | +0.28% | 1.87 | 80% | -0.16% | -1.38 | +0.10% (0.23) | +0.29% | -0.12% | no | no | same |
| profit_growth | 12 (0) | +0.15% | 1.39 | 70% | -0.03% | -0.28 | +0.45% () | +0.15% | -0.01% | no | no | same |
| value | 13 (0) | +0.14% | 0.80 | 60% | +0.34% | 3.03 | +0.27% (1.10) | +0.13% | +0.33% | no | no | same |
| size | 4 (1) | +0.17% | 0.75 | 50% | -0.03% | -0.26 | -0.06% (-0.13) | +0.19% | -0.03% | no | no | 1.47 / -0.64 |
| momentum | 6 (1) | +0.12% | 0.65 | 50% | +0.01% | 0.05 | +0.28% (0.47) | +0.16% | -0.01% | no | no | 0.15 / 0.03 |
| investment | 20 (1) | +0.08% | 0.59 | 60% | -0.03% | -0.33 | +1.47% () | +0.08% | -0.03% | no | no | 0.45 / -0.44 |
| profitability | 4 (0) | +0.04% | 0.14 | 50% | +0.19% | 0.84 |  () | +0.06% | +0.16% | no | no | same |
| accruals | 5 (0) | +0.01% | 0.03 | 57% | -0.04% | -0.19 |  () | -0.05% | +0.01% | no | no | same |
| low_risk | 12 (1) | -0.08% | -0.68 | 40% | -0.08% | -0.58 | -0.39% (-0.62) | -0.05% | -0.10% | no | no | -0.77 / -0.43 |
| debt_issuance | 7 (0) | -0.17% | -1.04 | 50% | -0.11% | -1.37 | +0.55% () | -0.20% | -0.09% | no | no | same |
| seasonality | 8 (0) | -0.15% | -1.31 | 30% | -0.17% | -2.44 | +0.25% () | -0.16% | -0.15% | no | no | same |
| low_leverage | 7 (0) | -0.29% | -2.54 | 20% | -0.32% | -3.61 | +0.42% () | -0.29% | -0.32% | no | no | same |
| short_term_reversal | 4 (0) | -0.46% | -3.68 | 20% | -0.12% | -0.87 | -0.17% (-0.29) | -0.41% | -0.20% | no | no | same |

## Factors that passed discovery

| Factor | Theme | Assumed turnover | Disc net/mo (t) | Years + | BH-adj p | Conf net/mo (t) | Break-even turnover disc / conf | 1994-2006 net (t) | 2007-15 vs 2016-25 | Confirmed |
|---|---|---|---|---|---|---|---|---|---|---|

## Top 15 included factors by discovery t (pass or not), for context

| Factor | Theme | Disc net (t) | Years + | Conf net (t) | Break-even turnover (disc) |
|---|---|---|---|---|---|
| fcf_me | value | +0.82% (2.32) | 100% | +0.36% (2.19) | 152% |
| inv_gr1a | investment | +0.62% (2.25) | 70% | +0.24% (1.24) | 119% |
| inv_gr1 | investment | +0.55% (2.21) | 71% | +0.18% (0.94) | 106% |
| niq_at_chg1 | profit_growth | +0.33% (2.18) | 78% | +0.07% (0.39) | 86% |
| niq_be | profit_growth | +0.45% (1.90) | 88% | -0.28% (-0.91) | 105% |
| dolvol_126d | size | +0.53% (1.88) | 70% | -0.18% (-1.17) | 103% |
| qmj_growth | quality | +0.43% (1.86) | 88% | -0.03% (-0.17) | 87% |
| f_score | profitability | +0.40% (1.86) | 100% | -0.23% (-1.33) | 82% |
| mispricing_perf | quality | +0.45% (1.82) | 78% | +0.03% (0.10) | 90% |
| opex_at | quality | +0.44% (1.76) | 86% | -0.32% (-1.39) | 88% |
| dgp_dsale | quality | +0.63% (1.73) | 80% | -0.30% (-2.13) | 119% |
| eqnpo_12m | value | +0.49% (1.72) | 70% | +0.47% (2.18) | 97% |
| sale_bev | quality | +0.42% (1.69) | 70% | -0.36% (-2.09) | 85% |
| ppeinv_gr1a | investment | +0.34% (1.63) | 70% | -0.02% (-0.13) | 71% |
| dsale_dinv | profit_growth | +0.49% (1.60) | 83% | -0.25% (-1.28) | 112% |

## Weakening after 2015 (all included factors)

- Mean net excess across factors: 2007-2015 +0.05%/month vs 2016-2025 -0.03%/month; 57% of factors were weaker after 2015.
- Sign agreement discovery vs confirmation (net excess): 48% of included factors; rank correlation of discovery and confirmation net excess: +0.05.

All factor rows (including excluded ones and reasons): results/factors/step3_factors.csv; themes: step3_themes.csv and step3_themes_excl_hand.csv.
