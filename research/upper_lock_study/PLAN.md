# Upper-lock study: frozen plan (written before any result was seen)

Read-only. Stored daily OHLCV (Wyckoff replay panel, 240 symbols). Dev 2022-01-01 – 2025-06-30,
OOS 2025-07-01 – 2026-12-01. PASL excluded. No existing file or table changes.

## Upper-lock event
- Limit = max(pct × prev close, Re 1.00). pct: 7.5% to 26 May 2024; 8.0% from 27 May; 8.5% from
  10 Jun; 9.0% from 24 Jun; 9.5% from 8 Jul; 10.0% from 22 Jul 2024 (schedule as supplied by
  owner, not yet verified against the PSX notice).
- Locked: close >= prev close + limit - 0.01. Event also needs volume >= 100k, turnover >= Rs 2M,
  and no lock in the previous 10 sessions ("first lock").

## Test 1: pre-lock diagnostic
Daily tags: consolidation (existing is_consolidating), volume dry-up (existing dry_supply_flag),
hammer (lower wick >= 2× body, upper wick <= body), bullish engulfing, inside bar, strong close
(close location >= 0.85 and RVOL20 >= 1.5). For each tag on day t: P(first lock in t+1..t+5 | tag)
vs P(first lock in t+1..t+5) on all stock-days with volume >= 100k. Report lift and precision,
dev and OOS. A tag "separates" only if OOS lift >= 1.5 and its 95% CI excludes 1.
(4h tags dropped: 5-minute data only from Aug 2024 and too costly for every stock-day.)

## Test 2: post-lock retest entry
After a first-lock day L: on day k in L+1..L+7, the first bar with RVOL20 < 1.0, low > close[L-1]
and either close > open or lower wick >= 50% of range. Enter next open (k+1). One open trade per ticker.
Labels: +20% win / -10% stop (gap fills at open) / 20 sessions; 0.5% cost.
Comparisons: matched random entries (same months); reference "buy next open after the lock".
Splits: <Rs10 vs >=Rs10 (at L), KSE-100 above/below 200-day SMA. p-values by bootstrap of the
difference in mean return vs random; Benjamini–Hochberg at 10% across the 5 OOS comparisons
(all, two price splits, two regime splits).
Pass = OOS mean beats random, survives BH, not driven by <= 2 stocks. Otherwise: closed door.
