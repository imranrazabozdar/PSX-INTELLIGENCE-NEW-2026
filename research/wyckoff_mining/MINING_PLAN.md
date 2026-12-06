# Wyckoff 1.0 pattern mining: frozen plan

Frozen 2026-12-06 before any mining was run. Branched from claude/wyckoff-study (PR #80, unmerged) to reuse its panel code
read-only. No existing file changes; proof: empty `git diff --stat claude/wyckoff-study -- . ':!research/wyckoff_mining'`.

## Data
- Stored only: the Wyckoff-study panel (240 stocks, adjusted daily bars 2021-11-30..2026-12-01; live Wyckoff 1.0 score, FULL with 4h on
  2024-08-01+ where 5-minute data exists, else DAILY-ONLY), KSE-100 daily, sector map `analysis/psx_sectors.py` (stocks not mapped = no sector RS).
- Liquidity: 50-day average volume >= 100,000 shares on the event day.

## Events and labels
- Base: Wyckoff-study definition (longest stretch of closes ending at the day, >= 40 days, highest close <= 1.35 x lowest close).
- Event: day t with close[t] > base top of the base ending t-1, liquid. One event per base (a new event needs a base that starts after the
  previous event), so the same breakout is not counted on consecutive days.
- Label over the next 60 sessions, from the event close, using closes: FAIL = a close below the base low comes before any close >= +15%;
  BIG_WIN = a close >= +30% before any close below the base low; WIN = best close +15..30% before any close below the base low; NEUTRAL otherwise.
  Fewer than 60 sessions after the event = INCOMPLETE (excluded).
- "Good" = BIG_WIN + WIN. Outcome tests compare Good vs FAIL (NEUTRAL excluded).
- Control: random liquid non-event stock-days, 5 per event on random dates in the same period, seed 42.

## Features (only data up to and including the event day)
- Wyckoff 1.0: is_consolidating, dry_supply_flag, absorption_active, obv_divergence, bb_compression (NaN where no 4h), macd_confirmation,
  score; also "any READY/EXTREME in the last 5/10/20/60 days".
- Base: length, depth (top/low - 1), slope (% per day of a line fitted to base closes), tests of the top (closes >= 97% of top) and low
  (closes <= 103% of low), spring (a low < 98% of the base low followed by a close above the base low within 5 sessions, inside the base),
  volume trend in the base (mean volume of the second half / first half).
- Volume: up-volume / down-volume over 10/20/60 days; volume 5/10/20-day mean / 60-day mean; breakout-day volume / 50-day mean.
- Breakout day: close position in the day's range, gap (open / previous close - 1), day return.
- Price: returns over 5/10/20/60/120 days; distance to the 120- and 250-day highest high; prior rally (60 days before the base, from the low)
  and prior decline (base low vs highest close in the 60 days before the base); ATR14 / ATR14 20 and 60 days earlier.
- Relative strength: stock return minus KSE-100 return over 5/10/20/60/120 days; minus the equal-weight sector average over 20/60 days.
- Market: KSE-100 close / SMA50 - 1, SMA50 > SMA200, KSE-100 20-day return.
- Calendar: day of week, month.

## Mining (development only: events up to 2025-06-30)
- Continuous features: 5 bins at development-event quintiles (cut points reused out of sample); booleans/categories as they are.
- For each bin: count, hit rate = Good / (Good + FAIL), lift = hit rate / overall development hit rate, two-sided two-proportion z-test
  vs the rest. Bins with < 30 decided events (Good + FAIL) are dropped. Also reported (not used for selection): event frequency in the bin
  vs random days' frequency (lift vs random).
- Pairs: the 20 single features with the smallest p; every pair of their best bins (AND), same test and >= 30 rule.
- Benjamini-Hochberg at FDR 10% over all single bins and pairs tested. Kept = BH-significant.

## Validation
- Out of sample (events 2025-07-01 onward): a kept pattern survives if its OOS lift is on the same side of 1 as in development and the
  one-sided z-test p < 0.05, with >= 15 OOS decided events.
- Placebo: shuffle Good/FAIL labels among development events (seed 42, 20 shuffles), rerun the whole selection; report kept counts (expect ~0).
- Model: logistic regression (numpy, standardised features, medians for missing, L2 = 1.0) on development Good vs FAIL, all numeric features.
  Report out-of-sample AUC; p vs random = share of 1,000 label shuffles of the OOS set with AUC >= the model's. Coefficients listed.
- Compare with V3 (Wyckoff study): apply each surviving pattern to V3's trades (features at the V3 signal day) and report V3 vs
  V3-with-pattern trades, win rate and average R, development and OOS.
- Examples: for the top 3 surviving patterns (by OOS p), 10 events each (5 Good + 5 FAIL where available, seed 42) with dates.
