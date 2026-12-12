# PSX volume intelligence study: pre-registered plan

Central question: does trading volume contain information about future PSX stock movements that price, volatility and liquidity do not explain?

Committed before any result from this study is examined.

## 1. Data and periods
- Daily OHLCV, 240 symbols, 2021-09-20..2026-12-01 (scratchpad `wy_panel.pkl`, unadjusted prices). KSE-100 and sector map from `backend/symbol_names.json`.
- Intraday 5-minute data exists for 216 symbols from 2024-06-20 only. Not used: too short to hold a DEV window, and it would make the study frequency-mixed. Stated as a limitation.
- DEV (exploration, all selection): 2021-09-20..2024-06-30.
- VAL (confirmation, frozen rules applied once): 2024-07-01..2025-06-30. **Not clean:** the PASL and upper-lock studies used 2022-01-01..2025-06-30 as development.
- LEG (2025-07-01..2026-12-01): previously inspected by several studies. Reported as a re-look only, never as confirmation.
- Conclusion: no clean out-of-sample window exists in the repository. Any positive finding is a candidate for a future forward test.

## 2. Causal feature rules (information at close t only)
All volume baselines exclude day t (shifted by 1). Feature families:
- F1 relative-volume shocks: rv_k = V_t / median(V_{t-k..t-1}), k in {5, 10, 20, 60}.
- F2 acceleration: log(mean V_{t-4..t} / mean V_{t-19..t-5}); consecutive-high-volume run length (rv_20 > 1.5).
- F3 absorption: rv_20 >= 2 and |ret_t| <= 0.5 x 20-day mean |ret|; close location in the day's range.
- F4 price-volume divergence: 10-day correlation of daily return with daily log-volume change; sign disagreement count over 5 days.
- F5 compression-to-expansion: range_5 / range_60 (below 0.5) combined with rv_5 >= 1.5.
- F6 shock direction: sign(ret_t) on days where rv_20 >= 2 (momentum vs reversal candidate).
- F7 turnover and liquidity: log turnover (close x volume, 60-day median), Amihud (20-day mean of |ret| / turnover), and products with rv_20.
- F8 synchronization: share of stocks with rv_20 >= 2 on day t (market volume breadth); sector-level share.
- F9 large-move context: volume at t-5..t-1 before a day with |ret_t| >= 2 x vol_20; volume at t+1..t+3 after it (only the before-part is used as a predictor; after-part is descriptive, contemporaneous).
- F10 regime: KSE-100 above its 200-day SMA at t.

## 3. Outcomes
- Forward log return from close t to close t+h, for h in {1, 3, 5, 10, 20}. Cross-sectional excess = minus the same-day universe mean.
- Executable outcome for trading claims only: open t+1 to close t+h, net of 0.5% round trip.
- Contemporaneous outcome: same-day |return| and return (reported separately; never used as a predictor).

## 4. Methods (all on DEV unless stated)
1. Cross-sectional daily Spearman IC of each feature with each excess forward return. Significance uses non-overlapping sampling (every h-th day) to avoid overlap inflation.
2. Contemporaneous vs predictive comparison: corr(feature_t, same-day |return|) vs corr(feature_t, next-h excess return).
3. Incremental value: nested cross-sectional models (OLS on ranks, and HistGradientBoosting depth 3) predicting next-h excess return. Baseline = {ret1, ret5, ret20, vol20, log turnover, Amihud}. Baseline + volume features. Evaluate the increment on VAL by daily IC difference with a block bootstrap (block 20 days).
4. Nonlinear screen: mutual information (kNN, 5 neighbours) between each feature and the excess return, DEV only, with a within-date shuffle placebo.
5. Conditional probability mining: discretised 3-day sequences of (rv_20 bin, return-sign), for each horizon, DEV frequency >= 200 events; lift vs the unconditional base rate of top-tercile excess return. Patterns passing DEV are tested on VAL with BH at q=0.10 across all pattern tests.
6. Clustering: KMeans (k=4, DEV-fitted) on the last-10-day standardised relative-volume profile; forward excess return by cluster on VAL.
7. Change-point detection: not performed in this round (stated as not done).

## 5. Pass rule (confirmatory, VAL)
A volume feature is a candidate only if ALL hold:
- Rank IC in DEV and VAL has the same sign, and the VAL IC passes BH at q=0.10 across all feature x horizon tests.
- Its incremental value over the baseline is positive on VAL with a block-bootstrap 95% CI above 0.
- For the executable trading translation (top decile, long only, net of cost): positive on VAL and above the 95th percentile of the within-date shuffle placebo.
- Robust to dropping the top 5 best days (positive VAL mean).
Failing any condition = FAIL for that feature. A candidate is not a trading edge until it survives the same tests in a future forward window.

## 6. Multiplicity and overlap
- BH at q=0.10 across all VAL feature x horizon tests.
- Non-overlapping sampling for IC t-statistics. Block bootstrap for increments.

## 7. Survivorship and data
- The 240-symbol list is today's; delisted names are absent (upward bias on long-only results). Stated, not corrected.
- Corporate actions are not adjusted. Daily |return| above 40% is masked, as in earlier studies.

## 8. Interpretation rules
- No abnormal volume is evidence of insider or institutional trading. Volume correlation is not intent.
- Contemporaneous associations are not predictions and are not traded.
- Exploratory discoveries are labelled as such. Only VAL-passing rules, under this plan, are called candidates.
