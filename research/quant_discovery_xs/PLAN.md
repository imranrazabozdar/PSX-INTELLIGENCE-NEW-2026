# Cross-sectional factor study: frozen plan (written before any result)

Read-only. Input: stored daily OHLCV (wy_panel.pkl, ~240 symbols, Sep 2021 – Dec 2026), KSE-100 from indices.csv.
Development 2022-01-01 – 2025-06-30. Out-of-sample (OOS) 2025-07-01 – 2026-12-01. PASL excluded.
Caveat fixed in advance: the reversal seen in the lead-lag OOS run (research/quant_discovery) came from this
same OOS window, so OOS here is contaminated for reversal-type factors. A pass only counts if it also holds in dev.

## Data rules
- Daily return |r| > 0.40 set to NaN (corporate-action artefacts; prices are not adjusted).
- Usable stock-day: volume >= 100,000 and close > 0.

## Factors (all use data up to and including day t; ranked cross-sectionally each day, percentile 0–1)
- F1 rev5: -(close_t / close_{t-5} - 1). Short-term reversal (high = recent loser).
- F2 mom12_1: close_{t-21} / close_{t-252} - 1. Momentum skipping the last month (needs 252 days).
- F3 lowvol20: -std of daily returns over t-19..t. Low-volatility preference.
- F4 illiq60: -median over t-59..t of (close*volume). Illiquidity premium (high = least liquid).

## Target and trading
- Forward return R = close_{t+5} / close_{t+1} - 1 (entry at close of t+1, the first tradable close after the signal).
- Long-short decile spread: each day, equal-weight top decile minus bottom decile by factor percentile;
  held for 5 days, rebalanced every 5 sessions (non-overlapping). Cost 0.5% round trip per position per rebalance.
- Net spread per period = gross spread - 0.5% x 2 (both legs turn over; 1.0% of gross per period).

## Tests (4 factors x 2 periods = 8 tests)
- Daily rank IC: Spearman correlation of factor with R across usable stocks, each day. Report mean IC,
  t-stat of the daily IC series (t = mean / (sd/sqrt(n)), noting it ignores autocorrelation), and sign.
- Net long-short spread mean per 5-day period, with a count of periods and an approximate t-stat.
- Null benchmark: 200 random permutations of each factor across stocks within each day; the 95th
  percentile of the permuted OOS net spread mean is the bar.
- Descriptive only (not a pass criterion): binned mutual information between factor percentile
  (5 bins) and R, dev period. Report to rank factors.

## Multiple testing and pass rule
- Benjamini–Hochberg at q = 0.10 across the 8 OOS IC t-stats (two-sided normal p).
- PASS for a factor only if ALL hold:
  1. dev mean IC and OOS mean IC have the same sign and dev mean IC is positive or negative consistent with the factor's stated direction (F1–F4 are defined so that positive IC is the hypothesised direction);
  2. OOS IC passes BH;
  3. OOS net long-short spread mean > 0 AND above the 95th percentile of the permutation null;
  4. dev net long-short spread mean > 0.
- Otherwise FAIL, reported in full. No parameter changes after seeing results.

## Outputs
research/quant_discovery_xs/xs_study.py, output.md (all tables), registry.csv (one row per test),
RESULTS.md (verdict first, caveats, contamination note).
