# Wyckoff 1.0 pattern mining v3: new labels, regime splits, block placebo (frozen plan)

Frozen 2026-12-06 before any v3 computation. Same events, features, windows, selection, validation, model and V3 comparison as
MINING_PLAN_v2.md. Only these change; outputs use the suffix `_v3`; v1/v2 files stay unchanged.

## Labels
- Entry = the open of the session after the event day. Breakout level = the base top that was broken.
- FAIL = within the first 20 sessions after the event, a close < 95% of the breakout level OR a close <= 90% of the entry price.
- WIN = a close >= 120% of the entry price, within 60 sessions, before any FAIL.
- NEUTRAL otherwise. Fewer than 60 sessions after the event = INCOMPLETE. Outcome tests: WIN vs FAIL (NEUTRAL excluded).
  (Checked in time order each session: the FAIL test first while within 20 sessions, then the WIN test.)

## Regime split
- Regime at the event day: KSE-100 SMA50 > SMA200 (UP) or not (DOWN). Every table (event counts, kept patterns in development and out
  of sample, the model AUC, the V3 comparison) is also reported by regime. Selection itself is unchanged (not done per regime).

## Placebo
- As before: 20 plain label shuffles through the whole selection.
- Added: 20 monthly block-bootstrap placebos: for each development month, labels are drawn with replacement from one randomly chosen
  development month (seed 42 + run), so month-level clustering of outcomes is kept while the link to features is broken; then the whole
  selection is rerun and the kept count reported.

## Conclusion rule
- If no point-in-time pattern survives out of sample, RESULTS_v3.md states that conclusion and the work stops.
