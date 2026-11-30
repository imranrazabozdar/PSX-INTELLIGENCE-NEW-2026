# Spring Ignition scanner: backtest summary

Status: the v2 rule set is implemented and unit-tested. The v2 funnel, PASL diagnostic and
backtest were run on `feat/spring-ignition-scanner` (commit 8ab0906) via the REST dispatch
route. All figures below come from those runs. Every run wrote 0 rows to Turso.

| Mode | Run | Conclusion | Turso writes |
|---|---|---|---|
| SPRING_DIAG | 46539141902 | success | 0 |
| SPRING_FUNNEL | 46539259740 | success | 0 |
| SPRING_BACKTEST | 46539462068 | success | 0 |

## Threshold policy

The thresholds were chosen on the cross-sectional distribution of the 228-symbol universe
(stated design targets for "a coil" and "an ignition" on PSX daily bars), not tuned until
PASL fires. PASL is one example, used as a calibration case and not as the training set:
the refactor was not fit to PASL dates. Out-of-sample judgement is by trigger counts,
hit rates, failure rates and year-by-year splits across the whole universe. The PASL
result below is reported as-is; thresholds were not loosened after seeing it.

## Rule set (v1 baseline vs v2 as coded)

| Element | v1 (baseline run) | v2 (current code) |
|---|---|---|
| Stage 1 core | stderr < 1.5%, MA pinch < 2.5% (all required) | Core 1a: stderr < 2.0% AND MA pinch < 3.5%; Core 1b: OBV slope30 >= 0 OR PVT slope30 >= 0 |
| Stage 1 other | Close >= 0.97 x min(W Senkou), RVI5 min < 25, VolOsc5 min < -25, OBV and PVT both >= 0, MFI50 max >= 70, KST rule (all required) | Composite score, need 3 of 5: (a) Close >= 0.95 x min(W Senkou); (b) RVI5 min < 30; (c) VolOsc5 min < -20; (d) MFI50 max >= 65; (e) KST > 0 or (KST > signal and rising 3 bars) |
| Stage 2 window | coil within prior 1-5 sessions | coil within prior 1-7 sessions |
| Stage 2 core | Close > KC upper, Close > cloud, Close >= 0.98 x VPVR POC, RVI > 60, VolOsc > 30, SE ratio >= 2.5, PKR 5m >= 5M (all required) | Core 1a: Close > KC upper(20,1); Core 1b: Close > max(1D Senkou A, B); Core 2a: VolOsc > 25; Core 2b: Close x Volume >= 5M |
| Stage 2 expansion | (folded into the above) | Composite, need 1 of 2: (a) RVI10 > 55; (b) StdErr14 / StdErr14.shift(2) >= 2.0 |
| VPVR POC | hard gate | quality column only (`vpvr_quality`); not a gate |
| Stage 3 | unchanged | unchanged |

The v1 numbers were: Stage 1 zero signals on all 228 symbols, Stage 2 zero triggers,
Stage 3 zero events.

## Funnel (cumulative stock-days, 2021-09..2026-11, all symbols)

Source: `analysis/spring_funnel.py` (`SPRING_FUNNEL`, run 46539259740). 253,536 stock-days
in window across 228 symbols with at least 300 bars.

| # | Gate (cumulative) | Survivors | % of total | Dropped at gate |
|---|---|---:|---:|---:|
| 0 | all stock-days in window | 253,536 | 100% | - |
| 1 | S1 core 1a: stderr < 0.020 and MA pinch < 0.035 | 51,919 | 20.48% | 201,617 |
| 2 | S1 core 1b: OBV or PVT slope30 >= 0 | 39,968 | 15.76% | 11,951 |
| 3 | S1 composite score >= 3 of 5 | 26,149 | 10.31% | 13,819 |
| 4 | S2 recency: Stage 1 within prior 1-7 sessions | 22,943 | 9.05% | 3,206 |
| 5 | S2 core 1a: Close > KC upper(20,1) | 3,669 | 1.45% | 19,274 |
| 6 | S2 core 1b: Close > max(1D Senkou A, B) | 3,083 | 1.22% | 586 |
| 7 | S2 core 2a: Vol_Osc > 25 | 628 | 0.25% | 2,455 |
| 8 | S2 core 2b: Close x Volume >= 5M | 574 | 0.23% | 54 |
| 9 | S2 expansion >= 1 of 2 | 418 | 0.16% | 156 |

Largest bottleneck gates (stock-days removed): S1 core 1a (201,617), S2 core 1a KC upper
(19,274), S1 composite score >= 3 (13,819).

Survivors by year (cumulative):

| Gate | ALL | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|
| stock-days | 253,536 | 10,005 | 43,733 | 43,418 | 49,851 | 55,345 | 51,184 |
| S1 core 1a | 51,919 | 449 | 10,772 | 9,310 | 9,361 | 11,140 | 10,887 |
| S1 core 1b | 39,968 | 236 | 8,064 | 7,196 | 6,988 | 9,062 | 8,422 |
| S1 score >= 3 | 26,149 | 50 | 3,226 | 4,235 | 5,661 | 7,168 | 5,809 |
| S2 recency | 22,943 | 34 | 2,686 | 3,705 | 5,036 | 6,363 | 5,119 |
| S2 core 1a (KC) | 3,669 | 2 | 223 | 811 | 879 | 981 | 773 |
| S2 core 1b (cloud) | 3,083 | 0 | 136 | 726 | 719 | 881 | 621 |
| S2 core 2a (VolOsc) | 628 | 0 | 26 | 118 | 145 | 178 | 161 |
| S2 core 2b (liquidity) | 574 | 0 | 23 | 102 | 132 | 164 | 153 |
| S2 expansion | 418 | 0 | 12 | 69 | 100 | 117 | 120 |

## PASL diagnostic

Data access: PASL is listed in the `stocks.universe` section of `fire_engine/config/fire_config.yaml`
and in `watchlist_breakout_audit.py`. The exclusion list is empty and there is no symbol-variant
mapping; the calibration uses the exact string `PASL`. The local `psx_v2.db` has no `daily_ohlc`
table, so PASL is read through the Turso read path (run 46539141902 read 1,285 bars).

Source: `analysis/spring_diag.py` (`SPRING_DIAG`), 2026-09-25..2026-11-30, 1,284 bars of history.

What fails, by date:

- **1a (stderr < 0.020 and MA pinch < 0.035)** passes only on 2026-10-06 to 2026-10-13 (6 sessions
  in the table, plus the earlier pinch-only rows that fail stderr). On those days the composite
  score is 1 or 2, below the required 3, so S1 is false.
- **From 2026-10-14 onward** the score reaches 3 or 4 on most sessions, but 1a fails because
  stderr_pct rises above 0.020 (0.054 on 10-14, reaching 0.19 by 11-27). S1 is therefore false
  on every date in the window (the S1 column is False throughout).
- **S2 recency** therefore never has a prior S1 to look back to. It is False on every row, so S2
  is False on every row, even where the other S2 gates pass.
- **Other S2 gates on 2026-10-14 onward:** KC upper (Close > KC upper) and the 1D cloud pass on most
  sessions from 10-14; Vol_Osc > 25 passes on about half; liquidity passes from 10-14. Expansion
  passes on 10-14 (SE ratio 3.98), 10-15, and most of 11-04 to 11-30 via the SE-ratio leg. Those
  passes do not rescue S2 because recency is False.

## PASL calibration (v2): not reproduced

Expected (from the calibration notes): Stage 2 around 2026-10-14, Stage 3 2026-11-24..11-30.

- Stage 2 dates found: **none**. The 2026-10-14 bar passes the S2 core gates and the expansion
  gate, but fails recency (no S1 in the prior 7 sessions under v2 rules).
- Stage 3 dates found: **none**. The backtest's PASL block lists only `PRE_IGNITION_COIL` states
  on 2026-07-03..07-13 and 2026-09-01..09-04, and PASL has zero rows in the 791-trigger file.
- Reported as-is. The miss is not patched by loosening thresholds or by changing the recency window.

## Backtest (v2)

Source: `analysis/spring_backtest.py` (`SPRING_BACKTEST`, run 46539462068). 228 symbols scanned,
9 skipped (short history). Artifact includes `spring_backtest.md` and `spring_backtest_triggers.csv`.

Stage 1 signal count: the backtest report does not print a separate Stage 1 count. The funnel
gives 26,149 stock-days passing all three S1 gates (core 1a, core 1b and composite score >= 3).

| Metric | v1 | v2 |
|---|---|---|
| Stage 1 stock-days (from funnel) | 0 | 26,149 |
| Stage 2 triggers | 0 | 791 (764 exited by Stage 3, 27 still open) |
| Win rate (realized > 0) | n/a | 39.3% |
| Median max return, +10d (n=781) | n/a | +3.93% (mean +7.54%) |
| Median max return, +20d (n=764) | n/a | +7.11% (mean +12.91%) |
| Median max return, +40d (n=755) | n/a | +10.82% (mean +19.29%) |
| Median max return, to Stage 3 exit (n=790) | n/a | +7.00% (mean +18.52%) |
| Realized return (n=791) | n/a | median -2.93%, mean +5.17% |
| 10-day spring-low failure rate | n/a | 10.4% (n=781) |

Results by year (triggers grouped by entry year; realized = to exit or last close):

| Year | n | Win rate | Median realized | Mean realized | 10d spring-fail |
|---|---:|---:|---:|---:|---:|
| 2022 | 50 | 22.0% | -4.29% | -2.90% | 14.0% |
| 2023 | 134 | 53.0% | +0.88% | +8.48% | 9.7% |
| 2024 | 186 | 46.8% | -1.28% | +8.73% | 12.4% |
| 2025 | 222 | 45.5% | -1.25% | +8.01% | 5.0% |
| 2026 | 199 | 20.6% | -4.19% | -1.54% | 13.6% |

Top 10 winners by realized return:

| Symbol | Entry | Exit | Realized | Days held |
|---|---|---|---:|---:|
| SSGC | 2024-10-23 | 2025-01-07 | +294.37% | 53 |
| BOP | 2025-07-01 | 2026-01-30 | +256.04% | 151 |
| FFC | 2024-03-26 | 2025-02-04 | +199.34% | 211 |
| CPHL | 2024-08-15 | 2025-02-28 | +193.56% | 138 |
| 786 | 2026-02-11 | 2026-04-10 | +176.92% | 40 |
| THCCL | 2023-09-25 | 2024-06-10 | +147.29% | 174 |
| NCPL | 2025-11-26 | 2026-06-29 | +134.72% | 142 |
| SPEL | 2024-07-10 | 2024-09-05 | +116.88% | 38 |
| PRL | 2026-07-08 | 2026-09-15 | +116.24% | 47 |
| PSO | 2024-09-20 | 2025-02-03 | +113.18% | 95 |

Read-out: the median and mean diverge sharply. The median realized return is negative and the
mean is positive, so the average is carried by a small number of large winners. 2022 and 2026 are
weak years on this rule set; 2023 to 2025 are positive on mean. The 2026 split is the most recent
out-of-sample year and is the weakest.

Live watchlist (latest bar, 2026-11-30): 37 symbols show `PRE_IGNITION_COIL` in the report
(for example ABL, FFC, HBL, LUCK, MCB, OGDC, PSO). This is a watch state, not a Stage 2 trigger.

## Out-of-sample caveat

Thresholds were chosen on the cross-sectional distribution of the universe and not fit to PASL.
PASL is one example. The PASL calibration did not reproduce under v2, and the strongest in-sample
winners above are not evidence of an edge without a forward test. Judge v2 on the universe-wide
counts, failure rates and year splits, not on PASL.

## Next steps

1. Decide whether the recency gate (S1 within prior 1-7 sessions) is too strict. PASL shows the
   S1 core fails on the dates where S2 gates pass. Any change must be validated on the universe
   split, not on PASL.
2. Keep the Stage 1 count visible in the backtest report (it is currently only in the funnel).
