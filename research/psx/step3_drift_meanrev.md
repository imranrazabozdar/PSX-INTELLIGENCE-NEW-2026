# Step 3: post-announcement drift (S2), mean reversion (S5), profit-taking vs deterioration

Data: adjusted daily prices to 2025-10-27 (holdout from 2025-12-01 untouched). Costs 0.15% per side. Independent case = overlapping holding windows from the same stock counted once; groups under 30 independent cases are marked insufficient and no conclusion is drawn. Out-of-sample windows (2y train / 6m test): W1 2023-09-20..2024-03-20, W2 2024-03-20..2024-09-20, W3 2024-09-20..2025-03-20, W4 2025-03-20..2025-09-20. Window cells show expectancy (independent cases).
Beat buy-and-hold = mean trade return above the KSE-100 return over the same days. Beat random = expectancy above 95% of 400 random draws of the same size from random entry days in the same stocks/regimes using the same exit rule.

## 0. SBP MPC dates and the surprise proxy

- sbp.org.pk (monetary-policy page, press-release index, KIBOR and T-bill pages) returns HTTP 403 to every automated route from this environment, and Business Recorder also refused. Per your rule, MPC dates that could not be checked against SBP are dropped.
- MPC rows: 39; marked verified: 9; verified and before the holdout cut: 2. That is too few to test, so **no MPC event study is run in Step 3**, and MPC rows no longer feed the Stress regime or the deterioration event leg.
- Surprise proxy (policy-rate change vs KIBOR/T-bill move in the prior week): **blocked**: no KIBOR or T-bill series was reachable. Not computed; labelled as missing rather than estimated.
- The non-MPC events (IMF, budgets, elections, political shocks, May-2025 war) are also unverified against primary sources; they are used below only as a labelled sensitivity leg.

## 1. Index falls: profit-taking vs deterioration (loosened definitions)

Profit-taking: KSE 5d <= -3% after a >= 10% rally over the prior 40 days, breadth > 50%, 5d volume above 20d average. Deterioration: same decline with breadth < 40% or breadth down >= 15 pts in 5 days, or MTS book down > 5% in 5 days (2024+), or an unscheduled negative event in the past 5 sessions (unverified list, sensitivity). Episodes = runs of signal days separated by > 5 sessions.

| Signature | Signal days | Episodes (independent) | KSE +5d | +5d up | KSE +20d | +20d up | Verdict |
|---|---|---|---|---|---|---|---|
| Profit-taking | 5 | 1 | +1.88% | 40% | +3.17% | 100% | insufficient evidence (<15 episodes) |
| Deterioration (breadth/MTS only) | 60 | 22 | +2.21% | 72% | +4.10% | 72% |  |
| Deterioration incl. event leg | 60 | 22 | +2.21% | 72% | +4.10% | 72% |  |
| Both flags same day | 4 | 1 | +3.13% | 50% | +3.67% | 100% | insufficient evidence (<15 episodes) |
| All 5d <= -3% falls | 64 | 23 | +2.10% | 70% | +4.04% | 73% |  |

## 2. S2 post-announcement drift (enter t+1 open after board meeting; hold 5/10/20 days)

Announcements with prices (turnover >= PKR 2m/day, not an event day, entry before 2025-10-27): 1571. Surprise without consensus: (a) YoY EPS growth vs same quarter last year, (b) QoQ EPS change, (c) dividend vs same period last year.

### S2 by YoY EPS growth: hold 5 days

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -25..0% | 119 / 116 | 55% | +0.64% | 1.34 | no (-0.01%) | no (81%) | +5.6% (17) | +1.9% (13) | +1.1% (22) | -1.2% (20) |  |
| 0..+25% | 146 / 146 | 40% | -0.80% | 0.70 | no (-1.09%) | no (14%) | +1.4% (17) | -0.9% (15) | +1.5% (26) | -4.3% (20) |  |
| <-25% | 242 / 241 | 38% | -1.00% | 0.61 | no (-1.44%) | no (4%) | +0.0% (21) | -0.6% (23) | -0.3% (49) | -1.7% (39) |  |
| >+25% | 385 / 382 | 44% | -0.25% | 0.90 | no (-0.59%) | no (30%) | +2.5% (76) | +0.5% (50) | +1.6% (53) | -2.1% (53) |  |
| loss both | 213 / 206 | 39% | -1.19% | 0.67 | no (-1.81%) | no (2%) | +4.1% (27) | -1.7% (20) | -0.9% (44) | -4.2% (35) |  |
| n/a | 231 / 221 | 42% | -0.77% | 0.76 | no (-1.58%) | no (10%) | +2.8% (26) | +0.7% (26) | -2.8% (30) | +0.5% (30) |  |
| turn to loss | 126 / 123 | 37% | -1.13% | 0.61 | no (-1.84%) | no (7%) | +2.3% (21) | -3.4% (12) | -0.8% (25) | -4.1% (15) |  |
| turn to profit | 101 / 101 | 35% | -1.41% | 0.63 | no (-2.45%) | no (3%) | +2.4% (19) | -4.4% (16) | -1.4% (28) | +4.9% (6) |  |
| All announcements | 1563 / 1536 | 41% | -0.70% | 0.75 | no (-1.26%) | no (0%) | +2.7% (224) | -0.6% (175) | -0.2% (277) | -2.1% (218) |  |

### S2 by YoY EPS growth: hold 10 days

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -25..0% | 119 / 116 | 55% | +1.94% | 1.82 | no (-0.11%) | no (86%) | +7.8% (17) | +7.3% (13) | +3.9% (22) | +0.1% (20) |  |
| 0..+25% | 146 / 146 | 42% | -0.27% | 0.92 | no (-1.57%) | no (17%) | +3.4% (17) | +0.5% (15) | +3.1% (26) | +0.4% (20) |  |
| <-25% | 242 / 241 | 42% | -0.80% | 0.77 | no (-2.24%) | no (2%) | +3.2% (21) | +0.9% (23) | +1.2% (49) | -2.4% (39) |  |
| >+25% | 385 / 382 | 44% | +0.84% | 1.28 | no (-0.60%) | no (59%) | +5.9% (76) | +2.1% (50) | +3.1% (53) | +0.2% (53) |  |
| loss both | 213 / 205 | 46% | +0.57% | 1.16 | no (-1.58%) | no (42%) | +6.4% (27) | +2.7% (20) | +1.4% (44) | -2.2% (35) |  |
| n/a | 231 / 220 | 45% | +0.15% | 1.04 | no (-1.56%) | no (25%) | +4.2% (26) | +5.9% (26) | -0.7% (30) | -0.1% (30) |  |
| turn to loss | 126 / 123 | 47% | +0.05% | 1.02 | no (-1.98%) | no (27%) | +5.3% (21) | -0.2% (12) | -0.4% (25) | +0.3% (15) |  |
| turn to profit | 101 / 101 | 44% | +0.66% | 1.16 | no (-1.71%) | no (54%) | +7.4% (19) | -3.2% (16) | +3.0% (28) | +6.5% (6) |  |
| All announcements | 1563 / 1534 | 45% | +0.35% | 1.11 | no (-1.37%) | no (7%) | +5.5% (224) | +2.2% (175) | +1.8% (277) | -0.5% (218) |  |

### S2 by QoQ EPS change: hold 10 days

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -25..0% | 170 / 168 | 43% | +0.04% | 1.02 | no (-1.52%) | no (22%) | +4.7% (17) | +1.9% (25) | +2.4% (24) | +1.2% (19) |  |
| 0..+25% | 195 / 195 | 46% | +0.13% | 1.04 | no (-1.27%) | no (27%) | +4.3% (32) | +1.0% (29) | +2.0% (33) | +2.1% (28) |  |
| <-25% | 301 / 298 | 45% | -0.07% | 0.98 | no (-1.76%) | no (14%) | +3.5% (42) | +3.3% (36) | +1.2% (46) | -0.1% (51) |  |
| >+25% | 379 / 376 | 46% | +0.78% | 1.25 | no (-0.74%) | no (56%) | +6.1% (60) | +2.5% (39) | +3.5% (65) | -1.5% (50) |  |
| loss both | 273 / 257 | 44% | -0.00% | 1.00 | no (-2.12%) | no (14%) | +5.0% (33) | +3.1% (23) | +0.0% (60) | -2.4% (38) |  |
| n/a | 16 / 15 | 38% | -4.12% | 0.34 | no (-4.50%) | no (3%) | +0.8% (2) | +4.1% (1) | +6.7% (2) | -0.5% (1) | insufficient (n<30 independent) |
| turn to loss | 125 / 123 | 45% | -0.19% | 0.94 | no (-2.08%) | no (20%) | +5.8% (20) | -3.6% (13) | +0.2% (24) | -1.1% (17) |  |
| turn to profit | 104 / 102 | 50% | +3.19% | 1.99 | yes (+0.88%) | yes (97%) | +12.5% (18) | +6.4% (9) | +3.5% (23) | +0.4% (14) |  |
| All announcements | 1563 / 1534 | 45% | +0.35% | 1.11 | no (-1.37%) | no (7%) | +5.5% (224) | +2.2% (175) | +1.8% (277) | -0.5% (218) |  |

### S2 by Dividend vs last year: hold 10 days

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cut | 64 / 64 | 38% | +0.05% | 1.02 | no (-1.48%) | no (36%) | +1.0% (7) | -3.9% (4) | +2.3% (9) | -0.4% (10) |  |
| increase | 165 / 162 | 36% | -1.54% | 0.52 | no (-2.89%) | no (0%) | +0.7% (31) | -3.6% (22) | +0.8% (28) | +0.8% (17) |  |
| initiation | 127 / 127 | 39% | -1.39% | 0.67 | no (-2.91%) | no (2%) | +3.3% (17) | -0.4% (18) | +0.7% (18) | -0.6% (23) |  |
| none both/unknown | 1086 / 1061 | 48% | +0.95% | 1.28 | no (-0.96%) | no (68%) | +7.0% (158) | +4.2% (121) | +2.2% (201) | -0.6% (147) |  |
| omission | 63 / 62 | 51% | +0.79% | 1.30 | no (-0.53%) | no (52%) | +8.2% (7) | -4.6% (4) | +1.6% (12) | -0.3% (10) |  |
| same | 58 / 58 | 31% | -1.75% | 0.43 | no (-2.02%) | no (4%) | -4.2% (4) | -0.6% (6) | -2.5% (9) | -1.0% (11) |  |
| All announcements | 1563 / 1534 | 45% | +0.35% | 1.11 | no (-1.37%) | no (10%) | +5.5% (224) | +2.2% (175) | +1.8% (277) | -0.5% (218) |  |

### S2 by YoY EPS growth: hold 20 days

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -25..0% | 119 / 115 | 51% | +3.23% | 2.13 | no (-0.84%) | no (73%) | +12.8% (16) | +7.7% (13) | +4.7% (22) | +1.1% (20) |  |
| 0..+25% | 146 / 143 | 51% | +1.08% | 1.33 | no (-1.59%) | no (20%) | +11.2% (16) | +4.7% (15) | +4.6% (25) | +2.6% (20) |  |
| <-25% | 242 / 233 | 47% | +1.27% | 1.35 | no (-1.72%) | no (19%) | +12.0% (21) | +5.1% (23) | +2.7% (44) | +2.2% (39) |  |
| >+25% | 385 / 371 | 50% | +2.79% | 1.74 | no (-0.61%) | no (73%) | +12.8% (74) | +2.6% (48) | +3.8% (50) | +6.8% (53) |  |
| loss both | 213 / 189 | 50% | +4.16% | 2.22 | yes (+0.11%) | no (93%) | +17.0% (23) | +2.1% (20) | +2.6% (38) | +8.6% (34) |  |
| n/a | 231 / 213 | 45% | +1.86% | 1.44 | no (-1.35%) | no (42%) | +11.7% (25) | +8.9% (26) | +2.1% (29) | +5.0% (29) |  |
| turn to loss | 126 / 119 | 46% | +1.18% | 1.32 | no (-2.51%) | no (26%) | +7.3% (20) | -1.2% (12) | +1.5% (24) | +2.0% (14) |  |
| turn to profit | 101 / 94 | 52% | +4.94% | 2.26 | no (-0.17%) | no (92%) | +12.3% (16) | +0.4% (16) | +10.7% (24) | +8.2% (6) |  |
| All announcements | 1563 / 1477 | 49% | +2.49% | 1.68 | no (-1.02%) | no (73%) | +12.5% (211) | +3.9% (173) | +3.8% (256) | +4.8% (215) |  |

### S2 (hold 10d) by regime x YoY surprise

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bull · YoY >+25% | 124 / 124 | 57% | +4.35% | 2.99 | yes (+0.66%) | yes (99%) | +9.3% (39) | +5.2% (31) | +3.1% (7) | +4.3% (20) |  |
| Bull · YoY turn to profit | 42 / 42 | 50% | +2.39% | 1.59 | no (-0.92%) | no (80%) | +9.0% (11) | -4.2% (12) | +24.2% (3) | +6.0% (5) |  |
| Bull · YoY <-25% | 61 / 60 | 51% | +1.57% | 1.66 | no (-1.83%) | no (73%) | +6.3% (11) | +1.6% (18) | +3.4% (6) | -0.2% (14) |  |
| Bull · YoY turn to loss | 40 / 39 | 55% | +1.70% | 1.60 | no (-2.13%) | no (70%) | +7.1% (10) | +2.5% (8) | -1.3% (3) | -0.1% (8) |  |
| Correction · YoY >+25% | 56 / 55 | 43% | +0.48% | 1.22 | no (-2.08%) | no (48%) | +3.0% (20) | +0.1% (11) | -4.2% (7) | -1.9% (1) |  |
| Correction · YoY turn to profit | 17 / 17 | 65% | +4.93% | 4.52 | yes (+2.58%) | no (92%) | +13.0% (5) | -1.0% (2) | +3.7% (4) |  | insufficient (n<30 independent) |
| Correction · YoY <-25% | 37 / 37 | 57% | +1.64% | 2.53 | no (-1.08%) | no (74%) | +6.7% (4) | -2.7% (2) | +1.0% (8) |  |  |
| Correction · YoY turn to loss | 21 / 21 | 52% | +0.98% | 1.49 | no (-2.29%) | no (60%) | +6.1% (5) | -5.8% (3) | -3.9% (5) | +12.5% (1) | insufficient (n<30 independent) |
| Neutral · YoY >+25% | 111 / 110 | 45% | +0.53% | 1.19 | no (-0.19%) | no (46%) | +1.5% (17) | -6.2% (8) | +4.5% (39) | -2.3% (7) |  |
| Neutral · YoY turn to profit | 27 / 27 | 33% | -1.44% | 0.65 | no (-4.24%) | no (18%) | -3.5% (2) | +0.8% (2) | -1.1% (20) |  | insufficient (n<30 independent) |
| Neutral · YoY <-25% | 83 / 83 | 37% | -0.75% | 0.77 | no (-1.92%) | no (12%) | -4.8% (6) | -0.8% (3) | +0.8% (35) | -9.0% (4) |  |
| Neutral · YoY turn to loss | 42 / 41 | 48% | +0.39% | 1.15 | no (-1.06%) | no (52%) | +2.3% (5) | -5.2% (1) | +0.8% (17) | +13.3% (1) |  |
| Stress · YoY >+25% | 37 / 37 | 51% | -0.73% | 0.84 | no (-2.31%) | no (23%) |  |  |  | -2.2% (25) |  |
| Stress · YoY turn to profit | 4 / 4 | 25% | -1.34% | 0.78 | no (-2.30%) | no (36%) | -16.5% (1) |  | +19.2% (1) |  | insufficient (n<30 independent) |
| Stress · YoY <-25% | 25 / 25 | 44% | -2.32% | 0.43 | no (-3.21%) | no (7%) |  |  |  | -2.6% (21) | insufficient (n<30 independent) |
| Stress · YoY turn to loss | 6 / 6 | 33% | +1.22% | 2.08 | no (-1.46%) | no (63%) | -1.4% (1) |  |  | +2.3% (4) | insufficient (n<30 independent) |

### S2 (hold 10d) by liquidity bucket x YoY surprise

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| High >50m · YoY >+25% | 163 / 160 | 47% | +0.74% | 1.24 | no (-0.87%) | no (48%) | +5.5% (31) | +0.2% (19) | +3.1% (26) | +0.2% (29) |  |
| High >50m · YoY turn to profit | 43 / 43 | 35% | +0.45% | 1.10 | no (-1.35%) | no (48%) | +3.3% (6) | -3.0% (8) | +4.1% (14) | +14.3% (3) |  |
| High >50m · YoY <-25% | 81 / 80 | 44% | +0.25% | 1.09 | no (-1.27%) | no (37%) | +10.2% (3) | +0.3% (11) | +0.5% (22) | +2.6% (13) |  |
| High >50m · YoY turn to loss | 30 / 28 | 43% | -1.35% | 0.56 | no (-3.23%) | no (16%) | -0.3% (2) | -4.7% (3) | -3.0% (6) | +4.5% (5) | insufficient (n<30 independent) |
| Low <10m · YoY >+25% | 84 / 84 | 44% | +0.77% | 1.24 | no (-0.59%) | no (50%) | +9.0% (16) | +3.5% (12) | +0.2% (10) | -3.2% (8) |  |
| Low <10m · YoY turn to profit | 34 / 34 | 50% | +1.33% | 1.33 | no (-1.67%) | no (64%) | +10.7% (9) | -8.1% (5) | +1.8% (6) | +3.5% (2) |  |
| Low <10m · YoY <-25% | 78 / 78 | 40% | -2.07% | 0.54 | no (-3.32%) | no (1%) | +1.0% (13) | +1.0% (4) | +2.1% (8) | -5.9% (11) |  |
| Low <10m · YoY turn to loss | 53 / 53 | 47% | +0.51% | 1.17 | no (-1.62%) | no (47%) | +3.3% (12) | +5.0% (4) | -0.5% (10) | -4.9% (5) |  |
| Mid 10-50m · YoY >+25% | 138 / 138 | 41% | +1.00% | 1.35 | no (-0.30%) | no (64%) | +4.6% (29) | +3.2% (19) | +5.0% (17) | +2.1% (16) |  |
| Mid 10-50m · YoY turn to profit | 24 / 24 | 50% | +0.08% | 1.02 | no (-2.40%) | no (46%) | +5.9% (4) | +4.6% (3) | +2.0% (8) | -10.8% (1) | insufficient (n<30 independent) |
| Mid 10-50m · YoY <-25% | 83 / 83 | 41% | -0.61% | 0.80 | no (-2.17%) | no (13%) | +4.8% (5) | +1.8% (8) | +1.5% (19) | -4.4% (15) |  |
| Mid 10-50m · YoY turn to loss | 43 / 42 | 49% | +0.47% | 1.15 | no (-1.56%) | no (46%) | +10.4% (7) | -1.6% (5) | +1.4% (9) | +0.4% (5) |  |

### S2 (hold 10d) by stock bucket x YoY surprise

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CONTRARIAN · YoY >+25% | 16 / 16 | 31% | -2.33% | 0.54 | no (-3.23%) | no (10%) | -0.7% (3) | -5.1% (1) | +6.5% (4) | -7.6% (5) | hint only; insufficient (n<30 independent) |
| CONTRARIAN · YoY turn to profit | 3 / 3 | 67% | -1.31% | 0.68 | no (-5.43%) | no (42%) |  |  | -1.3% (3) |  | hint only; insufficient (n<30 independent) |
| CONTRARIAN · YoY <-25% | 5 / 5 | 80% | +3.62% | 27.68 | yes (+0.68%) | no (79%) | +5.2% (2) |  | +7.7% (1) | -0.7% (1) | hint only; insufficient (n<30 independent) |
| CONTRARIAN · YoY turn to loss | 2 / 2 | 0% | -7.83% | 0.00 | no (-12.99%) | no (8%) | -6.1% (1) |  | -9.6% (1) |  | hint only; insufficient (n<30 independent) |
| FOLLOWER · YoY >+25% | 60 / 59 | 67% | +3.82% | 3.49 | yes (+1.47%) | yes (98%) | +9.0% (15) | +6.5% (6) | +5.7% (2) | +6.5% (9) |  |
| FOLLOWER · YoY turn to profit | 8 / 8 | 50% | +6.28% | 4.79 | yes (+3.65%) | no (88%) | +16.6% (2) | +0.3% (3) | -5.1% (1) | +21.6% (1) | insufficient (n<30 independent) |
| FOLLOWER · YoY <-25% | 36 / 36 | 67% | +3.91% | 3.43 | yes (+1.60%) | yes (96%) | +19.0% (2) | +3.9% (6) | +8.5% (4) | +2.2% (4) |  |
| FOLLOWER · YoY turn to loss | 20 / 20 | 40% | -1.54% | 0.54 | no (-2.52%) | no (20%) | +5.2% (3) | -2.7% (1) | -6.5% (1) | +7.3% (1) | insufficient (n<30 independent) |
| INDEPENDENT · YoY >+25% | 19 / 19 | 53% | +1.21% | 1.24 | no (-1.68%) | no (61%) | +6.6% (5) | -9.7% (2) | +3.2% (4) | -9.6% (3) | insufficient (n<30 independent) |
| INDEPENDENT · YoY turn to profit | 9 / 9 | 33% | -0.66% | 0.91 | no (-4.16%) | no (42%) | +25.1% (2) | -16.5% (2) | -4.7% (5) |  | insufficient (n<30 independent) |
| INDEPENDENT · YoY <-25% | 24 / 24 | 33% | -4.59% | 0.26 | no (-5.54%) | no (2%) | +4.3% (2) | +3.2% (1) | -6.2% (6) | -9.2% (10) | insufficient (n<30 independent) |
| INDEPENDENT · YoY turn to loss | 17 / 17 | 71% | +1.36% | 1.34 | no (-0.36%) | no (64%) |  | +10.6% (1) | +4.1% (5) | -4.0% (7) | insufficient (n<30 independent) |
| PARTIAL · YoY >+25% | 217 / 217 | 47% | +1.74% | 1.68 | no (-0.61%) | no (86%) | +5.3% (53) | +2.1% (41) | +2.7% (43) | +0.6% (36) |  |
| PARTIAL · YoY turn to profit | 66 / 66 | 50% | +1.90% | 1.61 | no (-0.92%) | no (76%) | +5.2% (14) | -1.7% (11) | +6.1% (19) | +3.5% (5) |  |
| PARTIAL · YoY <-25% | 119 / 118 | 40% | -0.22% | 0.92 | no (-2.45%) | no (18%) | +0.7% (15) | -0.3% (16) | +1.4% (38) | -0.4% (24) |  |
| PARTIAL · YoY turn to loss | 63 / 62 | 48% | +1.39% | 1.60 | no (-2.21%) | no (68%) | +6.0% (17) | -1.0% (10) | -0.8% (18) | +3.2% (7) |  |
| unlabelled · YoY >+25% | 73 / 71 | 19% | -3.69% | 0.21 | no (-1.42%) | no (0%) |  |  |  |  |  |
| unlabelled · YoY turn to profit | 15 / 15 | 13% | -6.60% | 0.13 | no (-5.81%) | no (0%) | -16.5% (1) |  |  |  | insufficient (n<30 independent) |
| unlabelled · YoY <-25% | 58 / 58 | 29% | -3.70% | 0.28 | no (-3.06%) | no (0%) |  |  |  |  |  |
| unlabelled · YoY turn to loss | 24 / 22 | 38% | -2.41% | 0.31 | no (-1.18%) | no (6%) |  |  |  |  | insufficient (n<30 independent) |

### Pre-announcement run-up (10 sessions before the meeting, return vs KSE)

| YoY category | n | Mean run-up vs KSE | Post 10d net (run-up > +5%) | n | Post 10d net (run-up < -5%) | n |
|---|---|---|---|---|---|---|
| -25..0% | 119 | -1.19% | +0.46% | 12 | +2.97% | 26 |
| 0..+25% | 146 | -1.01% | -0.25% | 22 | -1.86% | 28 |
| <-25% | 242 | -2.74% | -4.93% | 23 | +0.01% | 85 |
| >+25% | 385 | +1.83% | +0.49% | 107 | +1.55% | 63 |
| loss both | 213 | -0.42% | -0.73% | 37 | +1.55% | 84 |
| n/a | 231 | -0.14% | +2.07% | 43 | -0.40% | 74 |
| turn to loss | 126 | -1.46% | -0.05% | 16 | +0.75% | 52 |
| turn to profit | 101 | +5.06% | -1.45% | 38 | +0.76% | 20 |
- Rank correlation run-up vs post-10d return: -0.026.

### Foreign-flow overlay on S2 (heavy foreign selling + local absorption at signal; thresholds from each training window)

| Window | All S2 (YoY >+25% or turn to profit) exp / n | With flow flag exp / n | Without flag exp / n |
|---|---|---|---|
| W1 | +6.19% / 95 | +nan% / 0 | +nan% / 0 |
| W2 | +0.85% / 67 | +nan% / 0 | +nan% / 0 |
| W3 | +3.10% / 81 | +3.68% / 76 | -5.77% / 5 |
| W4 | +0.87% / 59 | +1.98% / 13 | +0.55% / 46 |

### S2 grid (YoY >+25% or turn to profit; 10-day time stop): stop x target x signal-day volume

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| stop none · target none · any | 486 / 484 | 44% | +0.80% | 1.25 | no (-0.83%) | no (76%) | +6.2% (95) | +0.8% (66) | +3.1% (81) | +0.9% (59) |  |
| stop none · target none · rvol>=1.5 | 331 / 329 | 46% | +1.21% | 1.41 | no (-0.58%) | no (62%) | +6.3% (68) | -0.0% (53) | +4.2% (57) | +1.6% (38) |  |
| stop none · target 0.05 · any | 486 / 484 | 56% | -0.19% | 0.93 | no (-0.98%) | no (2%) | +2.5% (95) | -0.4% (66) | +0.7% (81) | -0.2% (59) |  |
| stop none · target 0.05 · rvol>=1.5 | 331 / 329 | 58% | +0.14% | 1.06 | no (-0.77%) | no (32%) | +2.7% (68) | -0.7% (53) | +0.6% (57) | +1.1% (38) |  |
| stop none · target 0.1 · any | 486 / 484 | 46% | +0.07% | 1.02 | no (-1.15%) | no (12%) | +4.3% (95) | -0.1% (66) | +1.7% (81) | +0.7% (59) |  |
| stop none · target 0.1 · rvol>=1.5 | 331 / 329 | 48% | +0.40% | 1.14 | no (-0.97%) | no (42%) | +4.3% (68) | -0.9% (53) | +2.0% (57) | +2.0% (38) |  |
| stop 0.05 · target none · any | 486 / 484 | 34% | -0.05% | 0.98 | no (-0.98%) | no (92%) | +5.3% (95) | -0.6% (66) | +0.6% (81) | -0.8% (59) |  |
| stop 0.05 · target none · rvol>=1.5 | 331 / 329 | 35% | +0.17% | 1.06 | no (-0.93%) | yes (95%) | +5.4% (68) | -0.9% (53) | +0.7% (57) | -0.5% (38) |  |
| stop 0.05 · target 0.05 · any | 486 / 484 | 45% | -0.57% | 0.78 | no (-0.93%) | no (72%) | +1.7% (95) | -1.5% (66) | -0.4% (81) | -0.6% (59) |  |
| stop 0.05 · target 0.05 · rvol>=1.5 | 331 / 329 | 47% | -0.39% | 0.84 | no (-0.85%) | no (57%) | +2.0% (68) | -1.5% (53) | -0.6% (57) | -0.3% (38) |  |
| stop 0.05 · target 0.1 · any | 486 / 484 | 36% | -0.50% | 0.83 | no (-1.13%) | no (21%) | +3.3% (95) | -1.3% (66) | -0.2% (81) | -0.3% (59) |  |
| stop 0.05 · target 0.1 · rvol>=1.5 | 331 / 329 | 38% | -0.25% | 0.91 | no (-1.10%) | no (40%) | +3.4% (68) | -1.5% (53) | -0.3% (57) | +0.8% (38) |  |
| stop 0.08 · target none · any | 486 / 484 | 40% | +0.15% | 1.04 | no (-0.93%) | no (76%) | +5.7% (95) | +1.2% (66) | +1.9% (81) | -2.2% (59) |  |
| stop 0.08 · target none · rvol>=1.5 | 331 / 329 | 42% | +0.68% | 1.22 | no (-0.63%) | yes (96%) | +5.8% (68) | +0.5% (53) | +2.8% (57) | -1.1% (38) |  |
| stop 0.08 · target 0.05 · any | 486 / 484 | 52% | -0.55% | 0.81 | no (-0.98%) | no (14%) | +2.1% (95) | -0.6% (66) | -0.1% (81) | -1.3% (59) |  |
| stop 0.08 · target 0.05 · rvol>=1.5 | 331 / 329 | 54% | -0.22% | 0.92 | no (-0.78%) | no (73%) | +2.4% (68) | -0.6% (53) | -0.3% (57) | -0.5% (38) |  |
| stop 0.08 · target 0.1 · any | 486 / 484 | 42% | -0.43% | 0.87 | no (-1.15%) | no (34%) | +3.7% (95) | -0.1% (66) | +0.7% (81) | -1.4% (59) |  |
| stop 0.08 · target 0.1 · rvol>=1.5 | 331 / 329 | 45% | +0.11% | 1.04 | no (-0.89%) | no (78%) | +3.8% (68) | -0.4% (53) | +1.1% (57) | +0.7% (38) |  |

## 3. S5 mean reversion after sharp drops (Bull/Neutral regimes; ex-days, bonus/rights, dividend and flagged +-30% days excluded)

Entry next open. Base exit: 50% retrace of the drop (target), stop below the signal-day low, 5-day time stop. News proxy = board meeting in the 3 days to the signal (Investify titles only cover Jul-2025+, so not used pre-holdout). Circuit-lock drops are separate; an exit falling on a locked-down bar fills at the next open (trap counted).

### S5 base rule by drop type

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1d <= -7% · no news | 418 / 266 | 17% | -0.87% | 0.37 | no (-1.28%) | no (88%) | -0.5% (32) | -1.4% (64) | -0.5% (61) | -0.8% (65) |  |
| 1d <= -7% · news-driven proxy | 83 / 56 | 8% | -1.00% | 0.20 | no (-1.25%) | no (59%) | -0.0% (7) | -1.2% (7) | -0.8% (17) | -1.6% (6) |  |
| 3d <= -10% · no news | 629 / 235 | 29% | -0.66% | 0.72 | no (-0.94%) | yes (100%) | -2.0% (58) | -1.1% (54) | +0.3% (55) | -0.5% (35) |  |
| 3d <= -10% · news-driven proxy | 100 / 33 | 23% | -0.32% | 0.82 | no (-0.87%) | yes (99%) | +2.7% (0) | -0.5% (6) | +0.1% (15) | +1.2% (2) |  |
| 5d <= -15% · no news | 310 / 33 | 24% | -0.30% | 0.88 | no (-0.71%) | yes (100%) | +0.5% (5) | -1.5% (9) | +0.4% (11) | -0.3% (7) |  |
| 5d <= -15% · news-driven proxy | 24 / 0 | 25% | -0.08% | 0.94 | no (-1.19%) | no (94%) |  | -0.3% (0) | +0.7% (0) | -0.3% (0) | insufficient (n<30 independent) |
| Lower-circuit lock day · no news | 17 / 3 | 0% | -2.99% | 0.00 | no (-3.12%) | no (1%) | -4.8% (0) | -1.3% (1) | -2.0% (2) | -10.3% (0) | insufficient (n<30 independent) |
| Lower-circuit lock day · news-driven proxy | 4 / 3 | 25% | -1.60% | 0.27 | no (-3.08%) | no (28%) |  | +1.0% (2) |  | -4.2% (1) | insufficient (n<30 independent) |
- Exit trapped by a lower lock: 7 of 21 circuit-drop trades; 20 of 1564 other drops.

### S5 (no-news drops, all types) by regime

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bull | 846 / 336 | 24% | -0.62% | 0.70 | no (-1.07%) | yes (100%) | -1.5% (71) | -1.2% (85) | +1.1% (60) | -0.9% (78) |  |
| Neutral | 528 / 201 | 23% | -0.74% | 0.64 | no (-0.94%) | yes (100%) | -1.3% (24) | -1.6% (43) | -0.5% (69) | +0.6% (29) |  |

### S5 (no-news drops, all types) by liquidity

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| High >50m | 643 / 254 | 25% | -0.38% | 0.79 | no (-0.77%) | yes (100%) | -1.2% (50) | -0.9% (60) | +0.6% (80) | -1.1% (34) |  |
| Low <10m | 205 / 79 | 19% | -1.61% | 0.40 | no (-1.74%) | no (0%) | -1.6% (10) | -2.8% (24) | -2.1% (15) | +1.3% (12) |  |
| Mid 10-50m | 526 / 204 | 25% | -0.65% | 0.70 | no (-1.04%) | yes (100%) | -1.6% (35) | -1.2% (44) | -0.1% (34) | -0.7% (61) |  |

### S5 (no-news drops, all types) by stock bucket

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CONTRARIAN | 179 / 42 | 18% | -0.93% | 0.65 | no (-1.54%) | no (67%) | -1.7% (3) | -4.1% (15) | +0.7% (14) | +2.8% (6) | hint only;  |
| FOLLOWER | 25 / 19 | 24% | -0.11% | 0.90 | no (-0.12%) | yes (96%) | +1.3% (9) |  | -1.2% (2) | -0.1% (2) | insufficient (n<30 independent) |
| INDEPENDENT | 215 / 78 | 27% | -0.42% | 0.79 | no (-0.85%) | yes (100%) | +11.6% (2) | -0.4% (12) | -0.0% (30) | -0.8% (25) |  |
| PARTIAL | 832 / 348 | 24% | -0.71% | 0.65 | no (-1.02%) | yes (100%) | -1.6% (74) | -1.0% (87) | +0.0% (71) | -0.9% (73) |  |
| unlabelled | 123 / 50 | 24% | -0.56% | 0.73 | no (-0.71%) | yes (96%) | -2.7% (7) | +0.5% (14) | -1.3% (12) | +3.5% (1) |  |

### Foreign-flow overlay on S5 (no-news drops)

| Window | All exp / n | With flow flag exp / n | Without flag exp / n |
|---|---|---|---|
| W1 | -1.41% / 173 | +nan% / 0 | +nan% / 0 |
| W2 | -1.31% / 354 | +nan% / 0 | +nan% / 0 |
| W3 | +0.05% / 396 | -0.41% / 317 | +1.91% / 79 |
| W4 | -0.61% / 256 | -0.93% / 72 | -0.48% / 184 |

### S5 grid (no-news drops, non-circuit): stop x target x signal-day volume; 5-day time stop

| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| stop none · target 25% retrace · any | 1357 / 561 | 70% | +0.88% | 1.43 | yes (+0.10%) | yes (100%) | +1.2% (96) | +0.6% (132) | +1.2% (139) | +1.4% (111) |  |
| stop none · target 25% retrace · rvol>=2 | 269 / 157 | 61% | -0.73% | 0.78 | no (-1.35%) | no (4%) | -0.9% (13) | -2.0% (35) | -0.1% (36) | -0.6% (41) |  |
| stop none · target 25% retrace · rvol<2 | 1088 / 480 | 72% | +1.28% | 1.74 | yes (+0.46%) | yes (100%) | +1.5% (86) | +1.2% (114) | +1.5% (124) | +2.0% (86) |  |
| stop none · target 50% retrace · any | 1357 / 561 | 61% | +1.23% | 1.42 | yes (+0.26%) | yes (100%) | +1.4% (96) | +0.7% (132) | +2.1% (139) | +1.3% (111) |  |
| stop none · target 50% retrace · rvol>=2 | 269 / 157 | 57% | -0.65% | 0.84 | no (-1.44%) | no (10%) | -0.8% (13) | -2.6% (35) | +0.3% (36) | -1.4% (41) |  |
| stop none · target 50% retrace · rvol<2 | 1088 / 480 | 63% | +1.69% | 1.64 | yes (+0.68%) | yes (100%) | +1.7% (86) | +1.5% (114) | +2.5% (124) | +2.1% (86) |  |
| stop none · target 100% retrace · any | 1357 / 561 | 53% | +1.22% | 1.34 | no (-0.04%) | yes (100%) | +1.3% (96) | +0.5% (132) | +2.7% (139) | +1.2% (111) |  |
| stop none · target 100% retrace · rvol>=2 | 269 / 157 | 48% | -1.01% | 0.80 | no (-1.93%) | no (0%) | +0.0% (13) | -3.0% (35) | +0.3% (36) | -2.3% (41) |  |
| stop none · target 100% retrace · rvol<2 | 1088 / 480 | 54% | +1.77% | 1.54 | yes (+0.42%) | yes (100%) | +1.5% (86) | +1.4% (114) | +3.3% (124) | +2.3% (86) |  |
| stop none · target none (time exit) · any | 1357 / 561 | 50% | +1.17% | 1.30 | no (-0.32%) | yes (100%) | +1.1% (96) | -0.3% (132) | +3.0% (139) | +1.6% (111) |  |
| stop none · target none (time exit) · rvol>=2 | 269 / 157 | 46% | -0.66% | 0.87 | no (-1.70%) | no (11%) | +0.8% (13) | -2.6% (35) | +0.3% (36) | -2.2% (41) |  |
| stop none · target none (time exit) · rvol<2 | 1088 / 480 | 51% | +1.62% | 1.46 | yes (+0.02%) | yes (100%) | +1.1% (86) | +0.2% (114) | +3.6% (124) | +2.7% (86) |  |
| stop below signal low · target 25% retrace · any | 1357 / 561 | 28% | -0.81% | 0.52 | no (-1.20%) | yes (100%) | -0.6% (96) | -1.3% (132) | -0.7% (139) | -0.7% (111) |  |
| stop below signal low · target 25% retrace · rvol>=2 | 269 / 157 | 20% | -0.80% | 0.45 | no (-1.11%) | yes (100%) | -0.7% (13) | -0.9% (35) | -0.9% (36) | -0.9% (41) |  |
| stop below signal low · target 25% retrace · rvol<2 | 1088 / 480 | 29% | -0.82% | 0.53 | no (-1.22%) | yes (100%) | -0.6% (86) | -1.4% (114) | -0.6% (124) | -0.7% (86) |  |
| stop below signal low · target 50% retrace · any | 1357 / 561 | 24% | -0.64% | 0.69 | no (-0.99%) | yes (100%) | -1.3% (96) | -1.3% (132) | +0.1% (139) | -0.6% (111) |  |
| stop below signal low · target 50% retrace · rvol>=2 | 269 / 157 | 18% | -0.95% | 0.49 | no (-1.23%) | no (76%) | -1.3% (13) | -1.2% (35) | -1.4% (36) | -0.7% (41) |  |
| stop below signal low · target 50% retrace · rvol<2 | 1088 / 480 | 26% | -0.56% | 0.73 | no (-0.93%) | yes (100%) | -1.3% (86) | -1.3% (114) | +0.4% (124) | -0.5% (86) |  |
| stop below signal low · target 100% retrace · any | 1357 / 561 | 21% | -0.40% | 0.82 | no (-0.89%) | yes (100%) | -1.2% (96) | -1.4% (132) | +0.8% (139) | -0.4% (111) |  |
| stop below signal low · target 100% retrace · rvol>=2 | 269 / 157 | 15% | -0.89% | 0.55 | no (-1.22%) | no (66%) | -0.7% (13) | -1.5% (35) | -1.3% (36) | -0.5% (41) |  |
| stop below signal low · target 100% retrace · rvol<2 | 1088 / 480 | 22% | -0.28% | 0.88 | no (-0.81%) | yes (100%) | -1.3% (86) | -1.4% (114) | +1.3% (124) | -0.4% (86) |  |
| stop below signal low · target none (time exit) · any | 1357 / 561 | 19% | -0.27% | 0.89 | no (-0.90%) | yes (99%) | -1.6% (96) | -1.8% (132) | +1.4% (139) | +0.1% (111) |  |
| stop below signal low · target none (time exit) · rvol>=2 | 269 / 157 | 14% | -0.64% | 0.69 | no (-0.99%) | no (56%) | -0.1% (13) | -1.5% (35) | -0.5% (36) | -0.1% (41) |  |
| stop below signal low · target none (time exit) · rvol<2 | 1088 / 480 | 20% | -0.18% | 0.93 | no (-0.87%) | yes (99%) | -1.9% (86) | -1.8% (114) | +1.8% (124) | +0.2% (86) |  |
| stop -5% from entry · target 25% retrace · any | 1357 / 561 | 49% | -0.59% | 0.78 | no (-1.06%) | yes (100%) | -0.2% (96) | -0.9% (132) | -0.5% (139) | -0.4% (111) |  |
| stop -5% from entry · target 25% retrace · rvol>=2 | 269 / 157 | 45% | -1.35% | 0.55 | no (-1.75%) | no (7%) | -1.6% (13) | -1.8% (35) | -1.6% (36) | -0.8% (41) |  |
| stop -5% from entry · target 25% retrace · rvol<2 | 1088 / 480 | 51% | -0.40% | 0.84 | no (-0.89%) | yes (100%) | +0.0% (86) | -0.7% (114) | -0.2% (124) | -0.3% (86) |  |
| stop -5% from entry · target 50% retrace · any | 1357 / 561 | 41% | -0.39% | 0.88 | no (-0.90%) | yes (100%) | +0.2% (96) | -1.0% (132) | +0.3% (139) | -0.5% (111) |  |
| stop -5% from entry · target 50% retrace · rvol>=2 | 269 / 157 | 41% | -1.26% | 0.64 | no (-1.76%) | no (0%) | -0.8% (13) | -2.5% (35) | -1.2% (36) | -0.9% (41) |  |
| stop -5% from entry · target 50% retrace · rvol<2 | 1088 / 480 | 42% | -0.17% | 0.94 | no (-0.68%) | yes (100%) | +0.3% (86) | -0.7% (114) | +0.6% (124) | -0.3% (86) |  |
| stop -5% from entry · target 100% retrace · any | 1357 / 561 | 34% | -0.30% | 0.92 | no (-0.98%) | yes (100%) | +0.1% (96) | -1.2% (132) | +1.1% (139) | -0.7% (111) |  |
| stop -5% from entry · target 100% retrace · rvol>=2 | 269 / 157 | 33% | -1.41% | 0.63 | no (-2.01%) | no (0%) | +0.1% (13) | -2.6% (35) | -1.5% (36) | -1.3% (41) |  |
| stop -5% from entry · target 100% retrace · rvol<2 | 1088 / 480 | 35% | -0.02% | 0.99 | no (-0.72%) | yes (100%) | +0.1% (86) | -0.9% (114) | +1.6% (124) | -0.5% (86) |  |
| stop -5% from entry · target none (time exit) · any | 1357 / 561 | 32% | -0.26% | 0.93 | no (-1.12%) | yes (96%) | -0.6% (96) | -1.8% (132) | +1.7% (139) | -0.6% (111) |  |
| stop -5% from entry · target none (time exit) · rvol>=2 | 269 / 157 | 32% | -1.20% | 0.70 | no (-1.89%) | no (12%) | +1.1% (13) | -2.9% (35) | -1.2% (36) | -1.4% (41) |  |
| stop -5% from entry · target none (time exit) · rvol<2 | 1088 / 480 | 32% | -0.03% | 0.99 | no (-0.93%) | yes (100%) | -0.8% (86) | -1.5% (114) | +2.3% (124) | -0.3% (86) |  |
