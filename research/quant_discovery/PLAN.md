# PSX lead-lag study: pre-registered plan

Written and committed before any analysis is run.

## Hypothesis
Thinly traded PSX stocks react to market, peer-sector and large-cap moves with a delay. Leader returns on day t predict follower returns on day t+1 (and cumulatively on t+1..t+3).

## Data
- Panel: `wy_panel.pkl` (columns date, symbol, open, high, low, close, volume). Prices are unadjusted.
- Index: `indices.csv`, rows with symbol == "KSE 100".
- Sectors: `backend/symbol_names.json`, field `map[SYMBOL].sector`. Symbols with no sector get no sector peers.
- Data folder read from env var `PSX_DATA`, default is the scratchpad path.
- Calendar: union of panel and index dates. Returns are computed only between consecutive calendar rows where both closes exist.
- Corporate-action filter: any close-to-close daily return with |ret| > 0.40 is set to NaN. Any multi-day window that includes such a day is invalid.

## Usability and liquidity
- A stock-day is usable if volume >= 100,000 and close > 0.
- Turnover = close * volume. Trailing 60-day median turnover, min_periods = 40, data up to and including day t.
- Liquidity bucket on day t: percentile rank of trailing median turnover among usable stocks that day. Bottom = pct <= 1/3. Top = pct > 2/3. The middle tercile is excluded.

## Leaders (all from data up to day t)
- **L1**: KSE-100 close-to-close return on day t.
- **L2**: equal-weight mean of day-t returns of the 20 largest stocks by trailing median turnover as of t-1, excluding the follower. Implementation: rank the stocks by trailing turnover as of t-1. If the follower is in the top 20, use the top 21 minus the follower. Otherwise use the top 20. Only valid day-t returns count (usable and not corporate-action filtered). Require at least 10 valid peers.
- **L3**: equal-weight mean of day-t returns of the follower's sector peers (same sector string), excluding the follower, using valid returns only. Require >= 3 valid peers.

## Targets
- r(t+1) = close(t+1)/close(t) - 1. Horizon 1.
- r(t+1..t+3) = close(t+3)/close(t) - 1. Horizon 3. All three daily returns must be valid.
- The follower must be usable on day t. The target must exist.

## Periods
- Development: signal dates 2022-01-01 to 2025-06-30.
- Out-of-sample (OOS): signal dates 2025-07-01 to 2026-12-01. Nothing is tuned on OOS.

## Tests (12 = 3 leaders x 2 horizons x 2 liquidity groups)
**(a) Pooled slope.** Within the liquidity group, on stock-days with valid leader, own day-t return and target, run OLS: target ~ const + leader + own_ret. Report the leader coefficient, a t-stat with standard errors clustered by date (CR1 small-sample correction; per-date score sums), and a two-sided p-value. p-values use the normal approximation (scipy is not available; G is large so this is close).

**Multiple testing.** Benjamini-Hochberg at q = 10% across the 12 OOS slope p-values. Pass requires a BH pass on OOS.

**(b) Trading translation.** Each signal day t, within the liquidity group, go long usable stock-days where:
1. the leader value on day t is >= the 80th percentile of that leader's DEV distribution (pooled over DEV stock-days for L2/L3, over DEV days for L1), and
2. the follower's own day-t return < the leader's day-t return (laggards).

Equal weight. Two entry variants:
- **open**: entry open(t+1), exit close(t+h). h=1 means exit close(t+1). h=3 means exit close(t+3).
- **close**: entry close(t+1), exit close(t+1+h). h=1 means exit close(t+2). h=3 means exit close(t+4).

Costs: 0.5% round trip is subtracted from each trade's gross return. Trade stats: n, mean, median, win rate, profit factor. Daily portfolio series = mean of that day's trades (zero on days with no trades). Annualized Sharpe = mean/std * sqrt(252) on the daily series over the period calendar. Max drawdown on the cumulative daily series.

The trading variants run: 12 tests x 2 entry modes = 24 variants. Overlapping holds (h=3) are treated as independent trades. This is an approximation.

**Tradable variant per test:** the entry mode with the higher DEV mean net return. Chosen on DEV only. Its OOS result is what the pass rule uses.

**(c) Benchmark.** For each test's tradable variant, on the same signal dates and the same number of trades per date, draw random usable stock-days from the same liquidity group (with valid entry/exit). Report the mean net trade return across 200 random draws, and the fraction of draws whose mean is below the strategy's.

**Deflated Sharpe Ratio (DSR).** Bailey and Lopez de Prado. Computed on the daily OOS series of the tradable variant. Number of trials N = 24 (all trading variants run). SR0 uses the variance of the 24 OOS daily Sharpes. Skew and kurtosis are from the daily series. DSR is reported for every variant; the pass rule uses DSR > 0.95 for the tradable variant of each test. The "best" variant for STEP 3 is the one with the highest DEV Sharpe. The highest OOS Sharpe is reported only as a post-hoc label.

## Pass rule (pre-registered)
An effect (one of the 12 tests) PASSES only if all three hold:
1. The OOS slope has the same sign as the DEV slope.
2. The OOS slope survives BH at q = 10% across the 12 OOS tests.
3. The tradable variant (b) has positive mean net return in OOS and DSR > 0.95.

Otherwise it is reported as FAIL, with the reason. All failures are reported in full.

## Outputs
- `research/quant_discovery/leadlag.py`
- `research/quant_discovery/output.md`: all tables, dev and OOS side by side.
- `research/quant_discovery/registry.csv`: one row per test per period, columns id, hypothesis, leader, horizon, liquidity_group, period, n, coef, tstat, p, bh_pass, mean_ret, win_rate, pf, sharpe, dsr, status (plus trade_mode, the variant used for the trading columns).
- `research/quant_discovery/RESULTS.md`: verdict first, then key numbers, then caveats.

## Known limitations (stated up front)
- Unadjusted prices; the 0.40 filter is a heuristic.
- Survivorship: the universe is today's listed stocks.
- Close-to-close signals are not tradable. Only the open/close variants are tradable.
- Clustered SEs by date are approximations with a normal p-value.
