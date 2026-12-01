# Sector-wave / catalyst-surge proxy split of OBV+MFI signals

Script: `backend/backtest_sector_catalyst.py` (read-only). Workflow: `multiyear_backtest.yml`, audit `SECTOR_CATALYST`, run 46547277763 on `research/sector-catalyst`, conclusion success.

**Proxy caveat.** These buckets are price and flow proxies, not news catalysts. "Catalyst surge" means a stock-level RVOL of at least 3.0 with turnover of at least Rs 50M, which is an institutional-flow footprint. "Sector wave" means at least 3 other liquid stocks in the same sector moved up more than 3.5% on RVOL of at least 1.5 that session. The news database is not used. Any reading of these buckets as news-driven is unsupported.

## Setup

- Signal: `backend/obv_mfi_scanner.scan_obv_mfi_setup`, unchanged, evaluated on history through each date t0.
- Universe: 240 symbols in `fire_engine/config/fire_config.yaml` `stocks.universe`. The brief said 207; the file has 240 unique symbols. 236 loaded with at least 80 bars; 4 were too short.
- Data: one ordered SELECT per symbol on `daily_ohlc` from 2021-09-01. No failed reads.
- Signal filter: t0 turnover (close x volume) of at least Rs 20M. 903 scanner hits failed this filter; 1,281 hits in total.
- Entry: open of t0+1. Skip rule for t0+1 bars with O==H==L and a gain of at least +9.5%: 0 skipped.
- Friction: 0.45 percentage points round trip, subtracted from every net return.
- Horizons: +Nd is the net close at bar t0+N, for N = 10, 20, 40.
- Clean trailing exit: first of intraday low <= entry x 0.92 (filled at min(open, stop)), or close < 1D Kijun-sen (26-bar) with the exit at the next open, deferred past lower-circuit locks.
- Stop-out (10d): intraday low <= entry x 0.92 within the first 10 entry sessions.
- Sector map: `backend/symbol_names.json` (the cached PSX symbol directory). Sector coverage: 227 of 228 liquid symbols have a sector. The one without is dropped from the sector-wave bucket only. The sector-wave count excludes the signal stock itself.
- Buckets are mutually exclusive by priority: CATALYST_SURGE, then SECTOR_WAVE, else ONLY.
- Swing: the share of signals whose +20d net return is at least +10%. This is my definition, since the brief did not fix one.
- Wilson intervals are 95%.

## Overlap (flags before priority)

| Events | Sector-wave flag | Catalyst-surge flag | Both | Wave only after priority | Surge only after priority |
|---|---|---|---|---|---|
| 378 | 18 | 18 | 1 | 17 | 17 |

## Results

Win% (clean) is the share of clean-exit net returns above zero. Win20 is the share of +20d net returns above zero. Swing is the share of +20d net returns at least +10%. Each interval is a 95% Wilson interval.

| Bucket | Period | n | Win% clean [CI] | Win20 [CI] | Swing [CI] | Median net +10/+20/+40d | Mean net +10/+20/+40d | Clean exit median / mean | Stop-out 10d |
|---|---|---|---|---|---|---|---|---|---|
| TECH_ONLY | ALL | 343 | 28.9 [24.3, 33.9] | 49.3 [43.9, 54.6] | 16.1 [12.6, 20.4] | -0.51 / -0.37 / -1.65 | 0.49 / 1.00 / 2.81 | -1.35 / 0.74 | 20.2% (n=337) |
| TECH_SECTOR_WAVE | ALL | 17 | 29.4 [13.3, 53.1] | 25.0 [10.2, 49.5] | 12.5 [3.5, 36.0] | -2.79 / -4.85 / -7.52 | -0.46 / -1.48 / 1.32 | -1.54 / -0.26 | 11.8% (n=17) |
| TECH_CATALYST_SURGE | ALL | 18 | 11.1 [3.1, 32.8] | 44.4 [24.6, 66.3] | 16.7 [5.8, 39.2] | -6.53 / -0.85 / 1.77 | -5.89 / -0.33 / 2.86 | -3.73 / -2.38 | 55.6% (n=18) |
| TECH_ONLY | 2021-2024 | 102 | 28.4 [20.6, 37.8] | 58.8 [49.1, 67.9] | 28.4 [20.6, 37.8] | 1.01 / 2.46 / 6.83 | 2.91 / 6.70 / 14.17 | -1.69 / 4.34 | 22.5% (n=102) |
| TECH_SECTOR_WAVE | 2021-2024 | 8 | 50.0 [21.5, 78.5] | 37.5 [13.7, 69.4] | 25.0 [7.1, 59.1] | -3.23 / -5.91 / -2.80 | 0.00 / 1.48 / 9.70 | -0.56 / 1.52 | 12.5% (n=8) |
| TECH_CATALYST_SURGE | 2021-2024 | 8 | 12.5 [2.2, 47.1] | 50.0 [21.5, 78.5] | 12.5 [2.2, 47.1] | -4.99 / 1.43 / 8.83 | -3.69 / 3.57 / 8.26 | -3.52 / -1.55 | 50.0% (n=8) |
| TECH_ONLY | 2025-2026 | 241 | 29.0 [23.7, 35.1] | 45.1 [38.8, 51.5] | 10.7 [7.4, 15.4] | -1.02 / -1.57 / -2.66 | -0.56 / -1.49 / -2.22 | -1.21 / -0.79 | 19.1% (n=235) |
| TECH_SECTOR_WAVE | 2025-2026 | 9 | 11.1 [2.0, 43.5] | 12.5 [2.2, 47.1] | 0.0 [0.0, 32.4] | -1.72 / -3.73 / -8.83 | -0.86 / -4.44 / -7.06 | -1.54 / -1.84 | 11.1% (n=9) |
| TECH_CATALYST_SURGE | 2025-2026 | 10 | 10.0 [1.8, 40.4] | 40.0 [16.8, 68.7] | 20.0 [5.7, 51.0] | -8.17 / -6.17 / -7.23 | -7.65 / -3.46 / -3.31 | -4.26 / -3.04 | 60.0% (n=10) |

Clean exits still open at data end: TECH_ONLY 1 (ALL), no others.

## Reading the table

- Sample sizes are small. The sector-wave and catalyst-surge buckets have 17 and 18 events over the full period. Their intervals overlap the ONLY bucket almost everywhere. No bucket shows a result that is clearly different from the baseline.
- The catalyst-surge bucket is the weakest on the clean exit (median -3.73%) and has the highest 10-day stop-out rate (55.6%). In both periods its +10d median is negative.
- The sector-wave bucket's point estimates are also below the baseline on the +20d median and the clean-exit median. The sample is too small to call this.
- The baseline TECH_ONLY bucket has a positive mean and a negative median at each horizon. Its mean is pulled up by a right tail.
- For TECH_ONLY, the 2025-2026 period is weaker than 2021-2024 on the +20d win rate, the swing rate and the +10d, +20d and +40d medians and means. The clean-exit win rate and median are about the same in both periods. The surge bucket is weak in both.

## Not established

This run does not show that sector waves or catalyst surges add edge over the OBV+MFI signal. It also does not test news catalysts, which were out of scope. A useful follow-up would be a larger sample, for example a longer history or a looser RVOL threshold, reported with the same intervals.
