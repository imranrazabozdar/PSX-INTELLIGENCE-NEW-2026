# Cross-sectional ranking study v2 (PSX daily) - pre-registered plan

Written before any analysis. Frozen choices below are not to be changed after results are seen.

## Contamination notice
The OOS window (2025-07-01..2026-12-01) was already inspected by earlier studies in this repository, so it is
contaminated. Results on it are informative but not clean. Only a forward-only test on data dated after
2026-12-01 would be a clean out-of-sample test.

## Periods (frozen)
- DEVELOPMENT: 2022-01-01..2024-06-30 (all feature selection, MI screen, interaction screen, quintile cut-offs)
- VALIDATION: 2024-07-01..2025-06-30 (no choices made here; used only for sign consistency)
- OOS: 2025-07-01..2026-12-01 (evaluated once with frozen choices)

## Universe and data
- Input: wy_panel.pkl (unadjusted prices, ~240 symbols, PASL excluded). Daily |return| > 0.40 set to NaN.
- Index: KSE 100 from indices.csv.
- Sectors: backend/symbol_names.json.
- Usable stock-day: volume >= 100,000, close > 0, all features finite.

## Features at day t (trailing data only)
- REV5 = -(close_t / close_{t-5} - 1)
- MOM12_1 = close_{t-21} / close_{t-252} - 1
- RS_KSE20 = stock 20-day return minus KSE 20-day return
- RS_SEC20 = stock 20-day return minus median 20-day return of same-sector stocks that day
- TURN60 = log median(close * volume) over 60 days
- VOL20 = std of daily returns over 20 days
- VOLCHG = log(mean volume 5d / mean volume 60d)
Each feature is ranked cross-sectionally per day into a percentile in [0,1].

## Targets
- Forward return from close_{t+1} (entry = first tradable close after signal) to close_{t+h}, h in {1,3,5}.
- KSE-relative target: stock forward return minus KSE return over the same window.

## Portfolios
- Rebalance on each day, non-overlapping per horizon h (rebalance every h sessions).
- Long-only top quintile, equal weight.
- Long-short top minus bottom quintile.
- Costs: 0.5% per leg per rebalance.
- Theoretical: gross, close-to-close. Executable: net of costs, entry at next close.

## Conditioning splits
- Liquidity tercile on trailing TURN60.
- KSE regime: KSE close above or below its 200-day SMA as of t.

## Screens (DEVELOPMENT only)
- Mutual information: 5-bin MI (bits) between each feature percentile and the forward rank for h=1,3,5. Features ranked by MI.
- Interaction screen: for pairs among top-3 MI features, 3x3 conditional mean table of forward returns. Interaction
  effect = variance of cell means beyond an additive fit. A pair is noted only if large relative to a shuffle null (200 shuffles).

## Walk-forward rules
- Quintile cut-offs and the feature used are chosen in DEVELOPMENT only.
- VALIDATION picks nothing.
- OOS evaluated once with those frozen choices.

## Tests
- Every feature x horizon x portfolio type x period is reported.
- Daily rank IC and its t-stat. The t-stat overstates significance for overlapping horizons (noted in output).
- Multiple testing: Benjamini-Hochberg at q=0.10 across all OOS IC tests.
- Deflated Sharpe Ratio (Bailey and Lopez de Prado) for the single best executable long-short variant, with N = total
  number of variants tried (counted and reported).
- Placebo: each feature permuted within day across stocks, 200 draws; report 95th percentile of OOS executable long-short mean.

## Pass rule (pre-registered)
A feature/horizon PASSES only if all hold:
1. DEV and VALIDATION IC have the same sign.
2. OOS IC passes BH at q=0.10.
3. OOS executable long-short mean > 0 and above the placebo 95th percentile.
4. DEV executable long-short mean > 0.
Otherwise FAIL.
