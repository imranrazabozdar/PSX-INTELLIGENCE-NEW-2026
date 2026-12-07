## Test 1: pre-lock diagnostic (tag on day t, first lock within t+1..t+5)
| tag | period | tag days | P(lock | tag) | base P(lock) | lift | 95% CI |
|---|---|---|---|---|---|---|---|
| consolidation | dev | 48437 | 3.95% | 4.33% | 0.91 | 0.87–0.95 |
| dry_up | dev | 90632 | 4.31% | 4.33% | 1.00 | 0.96–1.03 |
| hammer | dev | 3614 | 4.37% | 4.33% | 1.01 | 0.86–1.16 |
| bull_engulf | dev | 3494 | 4.09% | 4.33% | 0.94 | 0.79–1.10 |
| inside_bar | dev | 13317 | 4.45% | 4.33% | 1.03 | 0.95–1.11 |
| strong_close | dev | 4476 | 3.66% | 4.33% | 0.85 | 0.72–0.97 |
| consolidation | OOS | 31252 | 5.18% | 4.70% | 1.10 | 1.05–1.16 |
| dry_up | OOS | 54817 | 4.83% | 4.70% | 1.03 | 0.99–1.07 |
| hammer | OOS | 2006 | 4.24% | 4.70% | 0.90 | 0.71–1.09 |
| bull_engulf | OOS | 1912 | 5.86% | 4.70% | 1.25 | 1.02–1.47 |
| inside_bar | OOS | 8948 | 4.81% | 4.70% | 1.02 | 0.93–1.12 |
| strong_close | OOS | 2552 | 4.35% | 4.70% | 0.93 | 0.76–1.09 |

## Test 2: post-lock retest entry
| group | period | n | win | fail | avg net |
|---|---|---|---|---|---|
| random, same months | dev | 6798 | 16.5% | 37.0% | -0.16% |
| buy next open after lock | dev | 1054 | 25.8% | 46.1% | +0.78% |
| retest, all | dev | 604 | 19.9% | 45.9% | -0.30% |
| retest, <Rs10 | dev | 91 | 31.9% | 51.6% | +2.41% |
| retest, >=Rs10 | dev | 513 | 17.7% | 44.8% | -0.79% |
| retest, KSE up | dev | 484 | 21.9% | 44.4% | +0.10% |
| retest, KSE down | dev | 120 | 11.7% | 51.7% | -1.94% |
| random, same months | OOS | 4149 | 15.7% | 36.8% | -0.34% |
| buy next open after lock | OOS | 715 | 25.6% | 55.7% | -0.25% |
| retest, all | OOS | 368 | 25.5% | 44.6% | +0.71% | p=0.041
| retest, <Rs10 | OOS | 56 | 32.1% | 51.8% | +1.16% | p=0.167
| retest, >=Rs10 | OOS | 312 | 24.4% | 43.3% | +0.63% | p=0.078
| retest, KSE up | OOS | 296 | 25.3% | 42.2% | +0.78% | p=0.052
| retest, KSE down | OOS | 72 | 26.4% | 54.2% | +0.44% | p=0.281

BH (10%) on OOS retest comparisons vs random:
- retest, all: p=0.041, BH threshold 0.020 -> fail
- retest, KSE up: p=0.052, BH threshold 0.040 -> fail
- retest, >=Rs10: p=0.078, BH threshold 0.060 -> fail
- retest, <Rs10: p=0.167, BH threshold 0.080 -> fail
- retest, KSE down: p=0.281, BH threshold 0.100 -> fail

OOS retest trades by stock (top 5): {'FEM': 7, 'SAIF': 6, 'TSPL': 6, 'AGL': 5, 'AICL': 5}
OOS retest avg excluding top 2 stocks: +0.82%
First-lock events: dev 1054, OOS 715
