# Spring Ignition scanner: backtest summary

Status: the v2 rule set is implemented and unit-tested. The v2 backtest, funnel and PASL
diagnostic have NOT been run yet (the session's `gh` CLI was not authenticated, so the
workflow dispatches could not be made). Every "pending" cell below is to be filled from
the next `SPRING_FUNNEL`, `SPRING_DIAG` and `SPRING_BACKTEST` runs of
`.github/workflows/multiyear_backtest.yml`. No number in this file is an estimate.

## Threshold policy

The thresholds were chosen on the cross-sectional distribution of the 228-symbol universe
(stated design targets for "a coil" and "an ignition" on PSX daily bars), not tuned until
PASL fires. PASL is one example, used as a calibration case and not as the training set:
the refactor was not fit to PASL dates. Out-of-sample judgement is by trigger counts,
hit rates, failure rates and year-by-year splits across the whole universe.

## Rule set (v1 baseline vs v2 as coded)

| Element | v1 (baseline run) | v2 (current code) |
|---|---|---|
| Stage 1 core | stderr < 1.5%, MA pinch < 2.5% (all required) | Core 1a: stderr < 2.0% AND MA pinch < 3.5%; Core 1b: OBV slope30 >= 0 OR PVT slope30 >= 0 |
| Stage 1 other | Close >= 0.97 x min(W Senkou), RVI5 min < 25, VolOsc5 min < -25, OBV and PVT both >= 0, MFI50 max >= 70, KST rule (all required) | Composite score, need 3 of 5: (a) Close >= 0.95 x min(W Senkou); (b) RVI5 min < 30; (c) VolOsc5 min < -20; (d) MFI50 max >= 65; (e) KST > 0 or (KST > signal and rising 3 bars) |
| Stage 2 window | coil within prior 1-5 sessions | coil within prior 1-7 sessions |
| Stage 2 core | Close > KC upper, Close > cloud, Close >= 0.98 x VPVR POC, RVI > 60, VolOsc > 30, SE ratio >= 2.5, PKR 5m >= 5M (all required) | Core 1a: Close > KC upper(20,1); Core 1b: Close > max(1D Senkou A, B); Core 2a: VolOsc > 25; Core 2b: Close x Volume >= 5M |
| Stage 2 expansion | (folded into the above) | Composite, need 1 of 2: (a) RVI10 > 55; (b) StdErr14 / StdErr14.shift(2) >= 2.0 |
| VPVR POC | hard gate | quality column only (`vpvr_quality` = overhead volume share in top 30% of 60-bar range); not a gate |
| Stage 3 | unchanged | unchanged |

Indicator definitions are unchanged. The v1 numbers were: Stage 1 zero signals on all 228
symbols, Stage 2 zero triggers, Stage 3 zero events.

## Funnel (cumulative stock-days, 2021-09..2026-11, all symbols)

Produced by `analysis/spring_funnel.py` (`SPRING_FUNNEL` mode). PENDING: not yet run on
Turso. The script prints survivors after each gate, the largest drops, and a by-year split.

| # | Gate (cumulative) | Survivors | Dropped |
|---|---|---:|---:|
| 0 | all stock-days in window | pending | - |
| 1 | S1 core 1a | pending | pending |
| 2 | S1 core 1b | pending | pending |
| 3 | S1 score >= 3 of 5 | pending | pending |
| 4 | S2 recency (1-7 sessions) | pending | pending |
| 5 | S2 core 1a (KC upper) | pending | pending |
| 6 | S2 core 1b (1D cloud) | pending | pending |
| 7 | S2 core 2a (VolOsc > 25) | pending | pending |
| 8 | S2 core 2b (liquidity) | pending | pending |
| 9 | S2 expansion >= 1 of 2 | pending | pending |

Top bottleneck gates: pending.

## PASL diagnostic

Data access: PASL is listed in the `stocks.universe` section of `fire_engine/config/fire_config.yaml`
and in `watchlist_breakout_audit.py`. The exclusion list (`fire_engine/excluded_sectors_config.py`,
`EXCLUDED_SYMBOLS_FLAT = []`) is empty, so no config excludes PASL. No symbol-variant mapping
exists; the calibration uses the exact string `PASL`. The local `psx_v2.db` has no
`daily_ohlc` table, so PASL is only readable through the Turso read path (the same path
`SPRING_BACKTEST` uses, credentials `LIBSQL_URL` and `LIBSQL_AUTH_TOKEN`). The prior
`SPRING_BACKTEST` log shows the PASL window was readable (106 sessions, 2026-07-01..11-30).

Day-by-day table (2026-09-25..2026-11-30, every indicator and True/False per condition):
produced by `analysis/spring_diag.py` (`SPRING_DIAG` mode). PENDING: not yet run.

## PASL calibration (v2): pending

Expected (from the calibration notes): Stage 2 around 2026-10-14, Stage 3 2026-11-24..11-30.
v2 result: pending. Reported as-is whether or not it reproduces; a miss is not patched by
loosening thresholds.

## Backtest (v2): pending

Required metrics, to be filled from `SPRING_BACKTEST`: stage counts; win rate; median and
mean returns at +10d, +20d, +40d and to Stage 3 exit; 10-day spring-low failure rate; top
10 winners; each by year.

| Metric | v1 | v2 |
|---|---|---|
| Stage 1 signals | 0 | pending |
| Stage 2 triggers | 0 | pending |
| Win rate | n/a | pending |
| Median / mean return +10d, +20d, +40d, to Stage 3 | n/a | pending |
| 10-day spring-low failure rate | n/a | pending |

## Next steps

1. Authenticate `gh` (or dispatch by hand) and run `SPRING_FUNNEL`, `SPRING_DIAG`, then
   `SPRING_BACKTEST` on `feat/spring-ignition-scanner`. Fetch each log (tail 600 lines).
2. Fill the pending cells above from those logs. Do not adjust thresholds on the PASL dates.
