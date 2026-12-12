# Quant discovery programme v3: hidden regimes, synchronisation, nonlinear microstructure

Pre-registered before any result from this programme is examined. Commit of this file precedes the code.

## 0. Rejection registry
`REJECTED.md` (committed with this plan) lists every hypothesis already tested and failed on this repo:
PASL template matching; upper-lock tags and retest; lead-lag (KSE, top-20 turnover peers, sector peers);
cross-sectional factors v1 (REV5, MOM12_1, LOWVOL20, ILLIQ60) and v2 (42 specs); announcement-calendar
pre-event features (5). New experiments below do NOT re-test any of these. Overlap is noted explicitly.

## 1. Data audit (done before planning; see output.md section 0)
- Source: scratchpad `wy_panel.pkl`: 254,346 rows, 240 symbols, daily OHLCV, 2021-09-20..2026-12-01, unadjusted prices.
- Index: `indices.csv` (KSE 100, KMI 30, KSE ALL), 2021..2026.
- Intraday: `m5/` 216 symbols, 5-minute bars from 2024-06-20 only. Not used in v3 (too short, and microstructure
  experiments below use daily bars only, to keep one data-frequency and avoid survivorship in the intraday sample).
- Not available: 1-minute history; the APK's data; the corporate-announcement database; circuit-limit history per day
  (regulation schedule is taken as given: 10% or Re 1, whichever higher, from 22 Jul 2024; earlier schedule unverified).
- Survivorship: the 240 symbols are today's stored list. Delisted names are absent. Bias direction is upward for
  long-only results; reported as a limitation, not corrected.
- Corporate actions: no adjustment file is loaded (PR #83 unmerged). Daily |return| > 40% is set to NaN, as in v2.
- Non-trading days: stock-days with zero volume or missing close are unusable; forward-fill is used only for
  price levels in return construction, and any day with ffill is excluded from event-level features.

## 2. Periods (chronological, frozen)
- DEV (exploration): 2021-09-20 .. 2024-06-30.
- VAL (confirmatory, pre-registered rules applied once): 2024-07-01 .. 2025-06-30.
- Previously inspected (contaminated, reported as secondary only): 2025-07-01 .. 2026-12-01.
  No experiment is confirmed on this window. It is shown only so readers can see it, not to select.

## 3. Experiment A: hidden market regimes (KSE-100)
Question: do latent regimes of the market (volatility and return level) predict the next 20-session return
distribution and dispersion better than a trailing-volatility rule?
- Model: 2- and 3-state Gaussian HMM (hmmlearn), inputs = KSE-100 daily log return and 10-day realised vol (log).
  Fit on DEV only. Number of states frozen at 2 in advance; 3 reported as a sensitivity only.
- Decode regimes on VAL using the DEV-fitted parameters (forward filtering only; no smoothing, no look-ahead).
- Outcome: next-20-session KSE log return and next-20-session realised vol.
- Test: mean outcome by regime in VAL, with a block bootstrap (block 20 sessions) CI and a
  trailing-vol-quintile benchmark (the HMM must beat a simple rule, not just be non-zero).
- Transition test: P(regime changes within 5 sessions) vs unconditional, in VAL.
- Pass rule (A): HMM regime gives a VAL spread in next-20d return (high-risk minus low-risk) with the same sign
  as DEV, bootstrap 95% CI excludes 0, AND the HMM spread exceeds the trailing-vol-quintile spread in VAL.
  A spread is not a trade: trading the regime is a separate executable test (long KSE-100 proxy only when the
  "calm" regime is active, costs 0.5% per switch) and must be net positive in VAL.

## 4. Experiment B: unusual cross-sectional synchronisation (breadth extremes)
Question: do days of extreme synchronised behaviour (breadth extremes, high correlation with the mean) predict
the next 5 sessions of the cross-section or of the market?
- Daily breadth = share of usable stocks with positive return. Synchronisation = mean pairwise correlation of
  stock returns over the trailing 20 sessions (computed from the rank-normalised return matrix, vectorised).
- Events: days where breadth is in the top or bottom 5% of DEV and synchronisation in its top 10% of DEV.
- Outcome: next-5-session equal-weight market return, and next-5-session long-short cross-sectional spread
  (top vs bottom quintile by trailing 5-day reversal).
- Placebo: same number of random days drawn from the same months.
- Pass rule (B): sign of the event effect is the same in DEV and VAL, |t| > 2 (Newey-West, lag 5) in VAL, and the
  event effect exceeds the 95th percentile of the placebo distribution in VAL. Benjamini-Hochberg at q=0.10 across
  the 4 outcome x direction tests.

## 5. Experiment C: nonlinear microstructure interactions (stock-day level, daily bars)
Question: which combinations of microstructure proxies (volume shock, turnover, volatility compression, price-volume
divergence, Amihud illiquidity, close location) carry nonlinear information about the next 5-session return
that linear OLS misses?
- Features (computed from trailing data only, shifted one day): vshock = log(vol/60d median); compress = 5d range /
  60d range; pvdiv = sign(5d return) * sign(5d change in volume z); amihud = |r|/turnover (20d mean); clos = close
  location in day range (3d mean); plus lagged 5d return.
- Step 1 (DEV only): mutual information (k-nearest-neighbour MI, sklearn `mutual_info_regression`, 5 features at a
  time, n_neighbors=5) between each feature and the next-5-day return, and between each pair (interaction MI) and the
  outcome. Top 3 features / pairs are frozen from DEV.
- Step 2: a gradient-boosted tree (sklearn `HistGradientBoostingRegressor`, depth 3, 200 iterations, fixed) fitted on
  DEV only, using the frozen features. Predictions on VAL, ranked cross-sectionally each day.
- Test: top-decile minus bottom-decile next-5-day return on VAL, executable (open t+1 to close t+5, net of 0.5% round trip),
  and a random-decile placebo (same days, random stocks, 200 draws).
- Pass rule (C): VAL top-minus-bottom decile spread is positive after costs, exceeds the 95th percentile of the placebo, and
  the DEV spread of the same model is positive. Also a linear benchmark (OLS on the same features) must be beaten on VAL;
  otherwise the "nonlinear" claim is not supported.
- Multiple testing: 3 frozen feature sets only, no search beyond step 1.

## 6. Discovery vs confirmation
- Exploration (choosing features, states, pairs) uses DEV only.
- Confirmation (VAL) applies frozen choices once. A failure in VAL is final for that experiment.
- The previously inspected window is reported, not used.

## 7. Interpretation rules
- A pass is a statistical discovery candidate. It is NOT a trading edge until it is net profitable in VAL under costs
  and beats its placebo. No experiment here makes a trading recommendation.
- No inference about insiders, institutions or intent from price or volume. Abnormal activity is not evidence of who traded.
- No parameter optimisation after a result is seen. If a rule fails, it is reported as failed.
