# Spring Ignition scanner: backtest summary

Source: `SPRING_BACKTEST` run of `.github/workflows/multiyear_backtest.yml`
(run 46486116195, ref `feat/spring-ignition-scanner`, read-only, `analysis/spring_backtest.py`).
Coverage: 228 symbols with at least 300 daily bars scanned; 9 skipped for short history.
Database reads: 238 (one ordered SELECT per symbol, plus the symbol list); non-read statements refused: 0.

## Result

| Metric | Value |
|---|---|
| Total Stage 2 (IGNITION_BREAKOUT) triggers | 0 |
| Stage 3 (TRAILING_EXIT) events | 0 |
| Win rate | n/a (no triggers) |
| Median / mean max return at +10d, +20d, +40d, to Stage 3 exit | n/a (no triggers) |
| 10-day spring-low failure rate | n/a (no triggers) |
| Top 10 winners | n/a (no triggers) |

No Stage 1 (PRE_IGNITION_COIL) signal fired on any symbol in the run either, so the zero
trigger count is at the first stage, not only at the breakout.

## PASL calibration (Jul-Nov 2026): NOT reproduced

Log line from the run: `PASL calibration 2026-07-01..2026-11-30 (106 sessions)`,
`no Stage 1/2/3 signal in the window`.

- Stage 2 expected around 2026-10-14: not reproduced (no Stage 2 date found).
- Stage 3 expected 2026-11-24 to 2026-11-30: not reproduced (no Stage 3 date found).

## Live watchlist hits

None. No `WATCHLIST_SYMBOLS` name showed PRE_IGNITION_COIL or IGNITION_BREAKOUT on its
latest bar in this run. This came from the same full-universe SELECT pass, not a separate read.

## Interpretation

Stage 1 requires about ten conditions to hold on the same bar, including a 14-bar
regression standard error below 1.5% of price and a 5-bar minimum of Vol_Osc below -25.
On a synthetic random walk, each condition passes at a sensible rate on its own (roughly
1.5% to 70%), but their conjunction produces no events. The zero result on real PSX data
is consistent with that, which points at the stated thresholds rather than the indicator
code. The unit tests cover every indicator and the state machine; they do not validate
the thresholds. Loosening thresholds to match the PASL dates would be curve-fitting and
was not done.

Next step if the thresholds are to be examined: a per-condition pass-count and PASL
per-date dump, run as a separate, approved dispatch.
