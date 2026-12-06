# Wyckoff 1.0 / STL-shelf study: frozen rules

Frozen 2026-12-06 before any test was run. No rule changes after this commit; a bug fix is stated in the report and everything is rerun.

## Data (stored only; nothing downloaded)
- Daily OHLCV, back-adjusted for bonus/rights (the research store built in the earlier PSX program, `px_adj.pkl`): 242 symbols,
  2021-11-30 .. 2026-12-01. Missing: the ~350 other PSX symbols; 2026-12-02..04 daily bars (so STL on 4 Dec cannot be scored);
  data before 2021-11-30.
- 5-minute bars (216 symbols, 2024-06-20 .. 2026-12-02, unadjusted) -> 4-hour bars by `resample("4h", offset="1h")` (09:00-13:00,
  13:00-17:00 PKT). This approximates the SCS 240-minute feed the live scanner uses; there is no stored 4h history before 2024-06.
- KSE-100 daily closes for the index link.
- Segment (normal / non-compliant / defaulter): no list is stored in the repo -> `unknown` for every stock, so V4 = V2 and V5 = V2 + MA filter.
- Liquidity: 50-day average volume (days t-49..t) >= 100,000 shares on the signal date.
- Development period: signals up to 2025-06-30. Out-of-sample: 2025-07-01 onward. Signals with < 20 (Part C) / < 60 (Part A labels)
  trading days after them are INCOMPLETE: listed, excluded from statistics.

## Design date
- `fire_engine/run_wyckoff_batch.py` and `fire_engine/wyckoff_detector.py` were first committed 2026-09-27 (bdbd7fa, PR #36).
  Results are shown for: (1) all; (2) excluding CNERGY; (3) signals after 2026-09-27 only.

## Part A: Wyckoff 1.0 exactly as coded (`fire_engine/wyckoff_detector.py`, imported read-only, config from fire_config.yaml = defaults)
- Gates (both required for any tier): consolidating = 20-day (high max - low min)/low min <= 8% OR /ATR14 <= 4.5;
  MACD(12,26,9) line > signal OR histogram > 0 and rising.
- Points: 4h Bollinger(20, 2) width <= 0.10 (20 pts, last 4h bar of the day); supply dry-up = >= 2 days in 10 with volume < 0.5 x SMA20,
  remembered 10 days (20 pts); absorption = volume >= 2 x SMA20 and (range/ATR14 <= 1.45 or |close-open|/ATR14 <= 0.85), remembered 8 days
  (30 pts); OBV divergence = z-normalised 15-day OBV slope > 0.05 and price slope <= 0.02 (30 pts).
- WATCH >= 60, READY >= 70, EXTREME >= 85 (with both gates).
- Point-in-time: every indicator in the detector is trailing (rolling windows, causal EWMs), so it is run once over each stock's full
  daily history. The live scan uses a 90-day window, which changes EWM warm-up slightly; agreement is checked on a sample.
- Score used: FULL (with 4h) on dates >= 2024-08-01 for stocks with 5-minute data; DAILY-ONLY (Bollinger part = 0, max 80, so no EXTREME)
  elsewhere. Column `score_mode` says which. Agreement of daily-only vs full tiers is reported where both exist.
- Episodes: per stock, an episode starts on the first day with a WATCH+ signal; it ends after 10 consecutive trading days without one.
  Group statistics use the first WATCH / READY / EXTREME day of each episode.
- Forward stats from the signal close: returns at 5/20/60 days; % closing above base top / below base low within 60 days; MFE/MAE (60d highs/lows).
  Baselines: (i) all other liquid stock-days; (ii) random liquid stock-days on the same dates (10 per signal, seed 42).
- Components: each flag (consolidating, dry-up, absorption, OBV divergence, MACD gate, Bollinger compression) True vs False on liquid
  stock-days: mean 20d return and % breaking above the base top within 60d; t-test on monthly differences (months as independent units).
- Outcome labels (from the first READY/EXTREME day, 60 trading days, base measured at that day): SUCCESS = closed above base top, then
  closed >= +15% above the signal close before any close below base low; FAILED_BREAKOUT = closed above base top, then closed below base
  low; FAILED_TO_FIRE = closed below base low without a close above base top; NO_RESULT otherwise; NO_BASE if no base exists.

## Base (used everywhere)
- At day t: the longest stretch of consecutive closes ENDING at t (up to 250 days) whose highest close <= 1.35 x lowest close; a base needs
  >= 40 days. Base top = highest close, base low = lowest close in it. (Interpretation: the stretch must end at t, i.e. the base the stock
  is currently in; otherwise "close above the base top" is undefined.)
- prior_move_pct = base-start close / lowest close in the 60 days before the base - 1. decline_before_base_pct = base low / highest close
  in the 60 days before the base - 1; "post-decline base" if <= -30%, else "flat base".
- Index link: 250-day correlation of daily returns with KSE-100 at t: >= 0.5 FOLLOWS, 0.2-0.5 PARTIAL, < 0.2 AGAINST.

## Part C variants (alongside the live system; nothing replaced)
- V0: STL shelf rule as in research/setups/stl_shelf_baserates.py ("STL-like, any shelf day"): Phase D ACTIVE_SHELF (fire_engine.phase_d_detector,
  read-only, last 80 bars), RVOL >= 4, day high >= 99% of the shelf ceiling, close 0.5-4% below it. Trigger: first close above the ceiling
  within 20 sessions, before a close <= EMA20. Base low for stop (a) = Part C base low if one exists at the trigger day, else the shelf low.
- V1: close[t] > base top of the base ending t-1, volume[t] >= 2 x mean volume t-50..t-1. One signal per base (a new signal needs a base starting
  after the previous signal).
- V2: V1 + a READY/EXTREME day in t-60..t.
- V3: READY/EXTREME in t-60..t + close[t] > highest close of t-120..t-1 + volume >= 2 x average; at most one signal per stock per 20 sessions.
  Stop (a) uses the base low if a base exists at t-1, else the lowest close of t-40..t-1.
- V4: V2 excluding non-compliant/defaulter stocks (no list stored -> identical to V2).
- V5: V4 + SMA50[t] >= SMA50[t-10].
- Entry: next open (skipped if that bar is locked at the upper limit: open = high = low above the prior close). Signal-day close recorded.
- Stops (close-based): (a) close < base low; (b) close < EMA20 (that day's EMA20). R = entry - stop level at entry (EMA20 of the signal day for (b));
  trades with R <= 0 are skipped for that stop. A stop on a lower-locked day fills at the next open.
- Exits: 2R target (fills at entry + 2R, or the open if it gaps above); 20-session time exit (close of entry + 19, i.e. 20 sessions held).
  Reported: COMBINED (stop + target + time, primary), TIME_ONLY (stop + 20d), TARGET_ONLY (stop + target, 60-session cap).
- Costs: 0.25% per side, deducted in R.
- Stats per variant, dev and OOS separately: trades, win rate (R > 0), avg R, median R, profit factor, max drawdown (cumulative R by exit
  date), worst trade, avg days held, trades per month.
- Random benchmark: per trade, a random liquid entry day for the same stock in the same calendar month, same stop distance in % and the same
  exits; 1,000 draws, seed 42; p = share of draws with avg R >= the variant's. BH at FDR 10% across the variants' OOS p-values (primary config:
  stop (a), COMBINED). A variant survives only if OOS avg R > 0 and its BH-adjusted p < 0.10.
- Splits: post-decline vs flat base; FOLLOWS / PARTIAL / AGAINST.

## Part D
- Variants with >= 15 trades (primary config): V#_all_trades.csv, V#_review_sheet.csv (up to 15 winners R > 0 + 15 losers, seed 42, shuffled,
  no outcomes), V#_review_key.csv, V#_top_bottom.csv. C_changed_cases.csv: V1 trades removed by V2 / V5 and V0 trades with no V2 trade in the
  same stock within 10 sessions (removed); V3 trades with no V1 trade within 10 sessions (added); with outcomes.
