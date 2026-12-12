# Cross-sectional factor study: results

Pre-registered in `PLAN.md` (committed before the run). Code `xs_study.py`, tables `output.md`, rows `registry.csv`.

## Verdict: FAIL for all four factors (0 of 4 pass)

| Factor | Dev IC (t) | OOS IC (t) | Dev net spread (t) | OOS net spread (t) | OOS perm. 95th pct | Status |
|---|---|---|---|---|---|---|
| F1 rev5 (short-term reversal) | +0.052 (8.9) | +0.065 (9.8) | -0.80% (-2.2) | -0.74% (-1.8) | -0.56% | FAIL |
| F2 mom12_1 (momentum) | +0.015 (2.4) | -0.007 (-1.1) | -0.64% (-2.0) | -0.84% (-2.6) | -0.52% | FAIL |
| F3 lowvol20 (low volatility) | +0.053 (8.1) | +0.078 (10.2) | -1.67% (-4.0) | -1.40% (-3.4) | -0.55% | FAIL |
| F4 illiq60 (illiquidity) | -0.040 (-6.1) | -0.039 (-4.6) | -0.87% (-2.2) | -0.79% (-2.1) | -0.51% | FAIL |

## What the numbers say
- **Rank information exists, but it doesn't pay after costs.** F1 and F3 have strong, same-sign rank correlations in development and test, so the ranking is informative. The long-minus-short decile spread is still negative net of costs.
- **Gross, the spreads are small and positive.** Net spread = gross - 1.0% (2 legs x 0.5% cost). So gross spreads are roughly +0.2% (F1 dev), +0.2% (F1 OOS), +0.4% (F3 dev), +0.4% (F3 OOS) per 5-day period, which is too small for this market's costs and spread.
- **Momentum (F2) has no out-of-sample rank information** (IC -0.007, p = 0.27).
- **Mutual information (dev, descriptive):** F3 highest (0.023 bits), then F1 (0.008), F4 (0.005), F2 (0.002). Small in all cases.
- **Null benchmark:** permutation nulls sit near -0.5% net, so the factor-based spreads don't beat random ranking either, but the factor ranking is consistent with the rank IC above.

## Caveats
- **IC t-stats are overstated.** The forward return is a 5-day horizon rebalanced daily, so consecutive daily ICs overlap and are autocorrelated. Plain t-stats ignore that, so the true significance is lower. This does not change the verdict; every factor already fails the net-spread test.
- **Contamination:** the reversal idea came from the lead-lag OOS run on this same window. F1 is therefore not a fresh test; only a result on new data (after Dec 2026) would count as confirmation.
- Prices are unadjusted for corporate actions (PR #83 still open); daily |return| > 40% removed.
- Survivorship: stock list is today's listed universe, so delisted names are missing.
- Costs: flat 0.5% per leg per rebalance; real PSX impact for thin names may be larger.
- Single-run design with 4 factors; no parameter was changed after looking at results.

## Decision
No factor is carried forward. The lead-lag and cross-sectional studies together point the same way: rank signals exist in PSX daily data (reversal, low volatility), but their gross edge is smaller than PSX trading costs. The next step worth considering is a per-trade cost check on the 1–5 day reversal idea with realistic spread assumptions, using fresh data only.
