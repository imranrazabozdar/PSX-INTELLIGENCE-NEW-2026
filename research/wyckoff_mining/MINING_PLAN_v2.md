# Wyckoff 1.0 pattern mining v2: expanded features (frozen plan)

Frozen 2026-12-06 before any v2 computation. Replaces point 2 (features) of MINING_PLAN.md; everything else in MINING_PLAN.md
(data, liquidity, events, labels, random control, validation rules, placebo, model, V3 comparison, examples) is unchanged.
v1 files stay as they are; v2 writes files with the suffix `_v2`.

## Windows
W = 10, 20, 40, 60, 90, 120, 250 trading days, all ending at the event day (bars up to and including t).
"Base" = the Wyckoff-study base ending t-1 (the one being broken). Pivots: a swing high (low) at day j = the highest high (lowest low)
of days j-5..j+5; it becomes known only at j+5 (no look-ahead). Level clusters = pivots within +-2% of each other (greedy, sorted by price).

## Features (window families marked [w])
a) Time: base length; tightest window = the w with the smallest (highest close / lowest close - 1) / sqrt(w); range tightness [w];
   days since the 250-day highest high and lowest low; days since the last confirmed swing high / low; share of closes in the upper half
   of the window's range [w]; day of week; month; calendar days to the nearest quarter end (signed: negative = before).
b) Support/resistance: touches of the resistance cluster broken on the event day (pivot-high cluster with level between 98% of the base top
   and the event close) [w] and that level's age in days [w]; breakout-touch category 0-1 / 2 / 3 / 4+ [w]; room to run = distance to the
   nearest pivot-high cluster above the close [w] (none = 100%); distance to the nearest pivot-low cluster below [w]; round numbers: a multiple
   of 5 / 10 / 50 / 100 PKR between the previous close and the event close (4 flags); role reversal = number of pivot lows within 2% of an
   older pivot-high cluster that price had closed above [w]; overhead supply = % of volume traded at closes above the event close [w].
c) Volume: base dry-up = lowest 10-day mean volume in the base / 50-day and / 120-day mean at the base end; mean volume over w / 250-day mean [w];
   up-day / down-day volume [w] and inside the base; biggest-volume base day: close position in the base range (0 = low, 1 = high);
   volume profile: position of the highest-volume price bin (10 bins of the base range) and % of base volume in the top 20% of the range;
   anchored VWAP from the base start: event close / AVWAP - 1 and the share of base days closing above it; breakout volume / 20- and 50-day mean;
   AFTER-EVENT (flagged, not point-in-time, excluded from the model and the V3 test): volume on days t+1..t+3 / 50-day mean.
d) Highs/lows: higher lows inside the base (count of rising consecutive pivot lows, slope of pivot lows in %/day); lower highs (count);
   triangle (both >= 2); springs inside the base recovering within 1 / 3 / 5 days (a low < 98% of the base low, a close back above the base low
   within k days); shakeouts [w] = days with range > 1.5 x ATR14, a down close, volume > 2 x 20-day mean, and a close above that day's open
   within 5 days; new 250-day closing high on the event day; distance to the highest high in all stored data up to t; breakout candle:
   close position in the day's range, gap %, body / ATR14.
e) Trend/context: prior rally and prior decline before the base; slope of SMA20 / SMA50 / SMA200 (% change over 10 days); ATR14 contraction
   [w] (ATR now / ATR w days ago) and Bollinger(20,2) width contraction [w]; relative strength vs KSE-100 [w] and vs sector [w]
   (analysis/psx_sectors.py; unmapped = missing); KSE-100 above SMA50 (%), SMA50 > SMA200, KSE-100 return [w]; breadth = % of liquid stocks
   above their SMA50 on the event day; Wyckoff 1.0 components, score, and READY/EXTREME in the last [w] days.

## Selection (development only)
1. Every feature (each window separately) binned at development quintiles (categories/flags as they are); two-proportion z-test per bin
   (Good vs FAIL), bins with >= 30 decided events.
2. Each window family: the best window = the window whose best bin has the smallest p. Only that window goes forward.
3. Pairs: the 20 best features after step 2, pairs of their best bins (AND).
4. Benjamini-Hochberg at FDR 10% over ALL tests run in steps 1 and 3 (every window counted). Kept = BH-significant bins from the best windows and pairs.
5. Out of sample: only the kept patterns at their chosen window, same survival rule as v1. Placebo: 20 label shuffles through steps 1-4.
Model: logistic regression on the best-window version of every point-in-time feature (after-event features excluded), as in v1.
