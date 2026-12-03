# Step 7: holdout (run once)

Signals 2025-12-01 .. 2026-12-01 (data end). Rules exactly as frozen in PREREGISTERED_RULES.md (commits bd69cff, 87d16a3 and the Step 6b freeze). Costs 0.15% per side. Trades still open at the data end are closed at the last close (marked 'open at end'). Beat buy-and-hold = trade return above KSE-100 over the same days. Beat random = expectancy above 95% of 400 equal-size draws from random holdout entries in the same stocks with the same exit rule.

KSE-100 over the holdout: +6.5% buy-and-hold, deepest fall 22.6%. Regime days: Neutral 79, Bull 69, Correction 63, Stress 38.

## Each rule

| Rule | Version | Trades / independent | Open at end | Win rate | Expectancy | Profit factor | Alpha vs KSE (beat B&H?) | Random expectancy | Beat random? | Pre-holdout expectancy (same rule) |
|---|---|---|---|---|---|---|---|---|---|---|
| S2-A (insufficient, <30) | orig | 8 / 8 | 0 | 12% | -3.63% | 0.24 | +0.23% (yes) | -0.30% | no (8%) | +4.18% |
| S2-B | orig | 76 / 76 | 0 | 45% | -0.38% | 0.87 | -0.97% (no) | -0.19% | no (38%) | +2.13% |
| S2-C | orig | 38 / 38 | 1 | 45% | -0.04% | 0.99 | -1.78% (no) | -0.08% | no (54%) | +2.77% |
| S2-C-G (insufficient, <30) | orig | 15 / 15 | 1 | 47% | -1.66% | 0.56 | -2.44% (no) | -0.54% | no (36%) | +4.38% |
| S5-Q | orig | 374 / 195 | 11 | 53% | -0.79% | 0.81 | -1.18% (no) | -0.36% | no (5%) | +1.39% |
| S2-A (insufficient, <30) | impr | 8 / 8 | 0 | 0% | -11.46% | 0.00 | -1.20% (no) | -0.55% | no (0%) | +8.85% |
| S2-B | impr | 76 / 75 | 0 | 37% | -1.89% | 0.60 | -2.54% (no) | -0.21% | no (12%) | +3.95% |
| S2-C | impr | 38 / 38 | 4 | 50% | -0.75% | 0.86 | -2.52% (no) | -1.19% | no (61%) | +4.31% |
| S2-C-G (insufficient, <30) | impr | 15 / 15 | 2 | 33% | -3.43% | 0.41 | -5.00% (no) | -0.51% | no (26%) | +6.76% |
| S5-Q | impr | 133 / 88 | 8 | 38% | -1.41% | 0.79 | -2.21% (no) | -0.24% | no (21%) | +5.66% |

## Combined portfolio (sizes 2% S2-A/S5-Q, 5% S2-B/S2-C/S2-C-G; 100% exposure cap; 30% sector cap; one position per stock; no new longs in Stress)

Realized equity (marked at exits). Random portfolio = each accepted trade replaced by a random holdout entry in the same stock with the same exit rule (300 runs).

| Portfolio | Signals | Trades taken | Return | Max drawdown (realized) | KSE-100 B&H | Beat B&H? | Random portfolio median return | Beat random (pct) |
|---|---|---|---|---|---|---|---|---|
| Original rules (S2-A, S2-B, S2-C, S5-Q) | 496 | 302 | -5.2% | 13.0% | +6.5% | no | -1.5% | 19% |
| Improved rules (S2-A, S2-B, S2-C, S5-Q) | 255 | 166 | -17.2% | 21.3% | +6.5% | no | -2.6% | 0% |
| Original with S2-C-G instead of S2-C | 473 | 296 | -3.3% | 10.6% | +6.5% | no | -2.4% | 40% |
| Improved with S2-C-G instead of S2-C | 232 | 162 | -13.1% | 18.5% | +6.5% | no | -0.5% | 1% |

Note: the portfolio is never more than partly invested (see trades taken vs. sizes), so its return should also be read per unit of exposure: compare rule alphas above, not only the portfolio total against a 100%-invested index.
