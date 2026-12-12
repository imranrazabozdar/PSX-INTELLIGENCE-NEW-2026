# Step 2 - regime layer (pre-holdout data only: to Oct-2025)

## Corporate actions after adjustment
- Ex-dates matched: 824; bonus/right ex-dates back-adjusted: 30; remaining unexplained bonus/right gaps: 9.
- Cash-dividend ex-days flagged as event days: 755.
- Remaining single-day moves beyond +-30% not on an ex-date: 102 in 43 symbols (flagged event_day, excluded).
- Delisted names added with history: ['PMPK', 'PHDL', 'GLPL', 'SCL'].

## Circuit model
- Locked days, historical band (7.5% -> 10% Jul-2024, or Rs1): up 766, down 259; flat 10% (or Rs1): up 495, down 125.

## Regime days and KSE-100 forward returns (entry next open)

| Regime | Days | KSE +5d | KSE +10d | KSE +20d | +20d win |
|---|---|---|---|---|---|
| Bull | 263 | +1.08% | +2.62% | +5.59% | 76% |
| Correction | 149 | +0.83% | +1.87% | +3.74% | 85% |
| NA | 199 | -0.23% | -0.33% | -0.54% | 46% |
| Neutral | 221 | +0.01% | +0.46% | +1.79% | 59% |
| Stress | 132 | +1.12% | +1.52% | +2.18% | 61% |

## Index falls: profit-taking vs deterioration signature (5d KSE <= -3% on a down day)

| Signature | Days | KSE +5d | +5d win | KSE +20d | +20d win |
|---|---|---|---|---|---|
| Profit-taking (after +5% rally, high volume, breadth >= 45%) | 1 | -3.18% | 0% | +1.12% | 100% |
| Deterioration (breadth -10pts / MTS rising / unscheduled event) | 33 | +2.32% | 73% | +4.44% | 76% |
| Other falls | 8 | +2.08% | 88% | +3.98% | 75% |
| All days | 964 | +0.53% | 58% | +2.70% | 65% |
- MTS aggregate available from Jan-2024 only, so the MTS leg covers 2024-25.

## Flows as a regime input (usable next day; quintiles of 5-day sums)

| Flow | Days | Q1 (most selling) +5d / +20d | Q5 (most buying) +5d / +20d | Spearman IC +5d / +20d |
|---|---|---|---|---|
| Foreign net (regular mkt) | 442 | +1.79% / +7.09% | +0.23% / +3.02% | -0.211 / -0.266 |
| Off-market net (all) | 322 | +1.47% / +3.83% | +0.05% / +3.28% | -0.079 / +0.074 |
| Off-market net (companies) | 279 | +0.74% / +4.28% | +1.20% / +3.69% | -0.001 / -0.151 |

## Bucket x regime: forward returns from next open (liquid >= PKR 25m, event days excluded, rolling past-only buckets)

| Regime | Bucket | Stock-days | +5d | +10d | +20d | +20d vs KSE | +20d win |
|---|---|---|---|---|---|---|---|
| Bull | CONTRARIAN | 109 | -0.19% | -2.72% | -4.39% | -10.66% | 33% |
| Bull | FOLLOWER | 4437 | +0.49% | +1.69% | +4.21% | -0.97% | 58% |
| Bull | INDEPENDENT | 398 | -0.22% | +1.81% | +5.98% | +0.19% | 47% |
| Bull | PARTIAL | 14591 | +0.48% | +1.66% | +3.96% | -1.19% | 54% |
| Correction | CONTRARIAN | 26 | -2.92% | -9.66% | -23.53% | -27.35% | 12% |
| Correction | FOLLOWER | 1384 | +1.07% | +2.54% | +5.00% | +0.09% | 67% |
| Correction | INDEPENDENT | 113 | -1.03% | -1.00% | -3.55% | -7.15% | 27% |
| Correction | PARTIAL | 2902 | +0.84% | +2.46% | +4.34% | -0.57% | 61% |
| Neutral | CONTRARIAN | 78 | +7.67% | +20.23% | +28.29% | +25.34% | 46% |
| Neutral | FOLLOWER | 2170 | -0.38% | +0.33% | +2.77% | +0.40% | 54% |
| Neutral | INDEPENDENT | 362 | +0.06% | -0.52% | -2.55% | -5.37% | 36% |
| Neutral | PARTIAL | 6455 | -0.21% | +0.28% | +1.74% | -1.05% | 49% |
| Stress | CONTRARIAN | 103 | -0.07% | +2.23% | +5.16% | +2.51% | 56% |
| Stress | FOLLOWER | 1655 | +0.96% | +0.47% | -0.25% | -2.07% | 43% |
| Stress | INDEPENDENT | 360 | -0.42% | -0.72% | -0.13% | -2.60% | 43% |
| Stress | PARTIAL | 6317 | +1.17% | +1.23% | +1.32% | -0.84% | 48% |

## Walk-forward plan: 2-year train / 6-month test / roll 6 months -> 4 out-of-sample windows before the holdout (Dec-2023..May-2024, Jun..Nov-2024, Dec-2024..May-2025, Jun..Nov-2025). Holdout Dec-2025..Dec-2026 untouched.

Survivorship caveat: universe mostly survivors (4 delisted names added); results biased upward.
