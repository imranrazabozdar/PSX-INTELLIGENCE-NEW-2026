# Wyckoff 1.0 / STL-shelf study: results

Rules: RULES_FROZEN.md. Returns in %, from the signal close (Part A).

## Part A3: first WATCH / READY / EXTREME day per episode vs baselines

### all

| group | n | r5_mean | r20_mean | r20_med | r60_mean | r60_med | above_top_60 | below_low_60 | MFE60_med | MAE60_med |
|---|---|---|---|---|---|---|---|---|---|---|
| WATCH | 2077 | 0.8 | 3.7 | 0.6 | 8.7 | 1.2 | 44.8 | 45.9 | 16.6 | -10.7 |
| WATCH random same-date | 20770 | 0.7 | 3.2 | 0.4 | 7.9 | 0.7 | 45.7 | 44.7 | 16.6 | -11.6 |
| READY | 2063 | 0.9 | 3.7 | 0.6 | 8.7 | 1.2 | 44.9 | 45.8 | 16.6 | -10.7 |
| READY random same-date | 20630 | 0.8 | 3.6 | 0.3 | 8.2 | 0.9 | 45.6 | 45.0 | 16.7 | -11.5 |
| EXTREME | 356 | 0.5 | 3.3 | 0.3 | 5.9 | 0.4 | 41.8 | 53.2 | 15.7 | -10.6 |
| EXTREME random same-date | 3560 | 0.5 | 3.9 | 0.5 | 8.1 | 0.3 | 48.7 | 44.9 | 16.3 | -11.8 |
| other liquid stock-days (20k sample) | 20000 | 0.6 | 2.5 | -0.3 | 8.0 | 0.7 | 44.5 | 45.2 | 16.4 | -12.2 |

### excl. CNERGY

| group | n | r5_mean | r20_mean | r20_med | r60_mean | r60_med | above_top_60 | below_low_60 | MFE60_med | MAE60_med |
|---|---|---|---|---|---|---|---|---|---|---|
| WATCH | 2063 | 0.9 | 3.7 | 0.6 | 8.6 | 1.2 | 44.7 | 45.9 | 16.7 | -10.7 |
| WATCH random same-date | 20630 | 0.7 | 3.3 | 0.4 | 7.8 | 0.7 | 46.1 | 45.2 | 17.0 | -11.5 |
| READY | 2049 | 0.9 | 3.7 | 0.6 | 8.6 | 1.1 | 44.8 | 45.9 | 16.6 | -10.7 |
| READY random same-date | 20490 | 0.8 | 3.6 | 0.5 | 7.9 | 0.7 | 45.7 | 44.9 | 16.8 | -11.5 |
| EXTREME | 354 | 0.5 | 3.3 | 0.3 | 5.9 | 0.2 | 41.4 | 53.6 | 15.6 | -10.7 |
| EXTREME random same-date | 3540 | 0.4 | 4.0 | 0.5 | 9.1 | 0.6 | 50.1 | 45.4 | 16.0 | -11.9 |

### after design date

| group | n | r5_mean | r20_mean | r20_med | r60_mean | r60_med | above_top_60 | below_low_60 | MFE60_med | MAE60_med |
|---|---|---|---|---|---|---|---|---|---|---|
| WATCH | 176 | 0.8 | 4.1 | 1.4 | nan | nan | nan | nan | 9.8 | -4.8 |
| WATCH random same-date | 1760 | 0.3 | 3.7 | 1.8 | nan | nan | nan | nan | 10.0 | -4.6 |
| READY | 176 | 0.8 | 4.1 | 1.4 | nan | nan | nan | nan | 9.8 | -4.8 |
| READY random same-date | 1760 | 0.8 | 4.1 | 0.8 | nan | nan | nan | nan | 10.0 | -4.8 |
| EXTREME | 52 | 0.3 | 2.8 | 2.3 | nan | nan | nan | nan | 9.8 | -4.2 |
| EXTREME random same-date | 520 | -0.0 | 5.4 | 3.2 | nan | nan | nan | nan | 10.1 | -4.9 |

## Part A4: each component alone (liquid stock-days, flag True vs False)

Diff = mean(True) - mean(False) per month, averaged; t over months.

| component | outcome | share_true | mean_true | mean_false | monthly_diff | t | months |
|---|---|---|---|---|---|---|---|
| is_consolidating | 20d return % | 52.83 | 2.81 | 2.30 | 0.54 | 1.13 | 58 |
| is_consolidating | % above base top in 60d | 52.83 | 43.30 | 47.23 | -2.07 | -1.54 | 56 |
| dry_supply_flag | 20d return % | 94.03 | 2.56 | 2.83 | 0.93 | 1.27 | 58 |
| dry_supply_flag | % above base top in 60d | 94.03 | 44.35 | 53.56 | -2.55 | -1.03 | 56 |
| absorption_active | 20d return % | 42.80 | 3.18 | 2.13 | 0.12 | 0.39 | 58 |
| absorption_active | % above base top in 60d | 42.80 | 48.05 | 42.44 | 2.39 | 2.68 | 56 |
| obv_divergence | 20d return % | 16.11 | 1.97 | 2.69 | 0.22 | 0.59 | 58 |
| obv_divergence | % above base top in 60d | 16.11 | 37.85 | 46.28 | -4.64 | -4.36 | 56 |
| macd_confirmation | 20d return % | 49.10 | 3.58 | 1.63 | -0.25 | -0.56 | 58 |
| macd_confirmation | % above base top in 60d | 49.10 | 51.25 | 38.87 | 8.27 | 7.55 | 56 |
| bb_compression | 20d return % | 43.81 | 2.22 | 4.00 | -0.88 | -1.56 | 28 |
| bb_compression | % above base top in 60d | 43.81 | 48.71 | 53.15 | -3.50 | -2.48 | 26 |

## Episode outcomes (READY/EXTREME episodes)

- all: n=1838 {'FAILED_TO_FIRE': 664, 'SUCCESS': 507, 'NO_RESULT': 360, 'NO_BASE': 291, 'FAILED_BREAKOUT': 16}
- excl. CNERGY: n=1826 {'FAILED_TO_FIRE': 662, 'SUCCESS': 502, 'NO_RESULT': 359, 'NO_BASE': 288, 'FAILED_BREAKOUT': 15}
- after design date: n=0 {}
- dev (<= 2025-06-30): n=1042 {'FAILED_TO_FIRE': 445, 'SUCCESS': 291, 'NO_RESULT': 165, 'NO_BASE': 131, 'FAILED_BREAKOUT': 10}
- OOS (>= 2025-07-01): n=796 {'FAILED_TO_FIRE': 219, 'SUCCESS': 216, 'NO_RESULT': 195, 'NO_BASE': 160, 'FAILED_BREAKOUT': 6}
- INCOMPLETE (listed in A_all_episodes.csv): 225

## Part B

Review sheet: 40 episodes (20 SUCCESS of 507, 20 FAILED of 680).

### Specific checks (READY/EXTREME days in the window; daily score shown)

- CNERGY 2025-03-01..2025-07-31: READY/EXTREME on 10 days: 2025-04-09 READY(70,f), 2025-06-11 READY(70,f), 2025-06-12 READY(70,f), 2025-07-14 READY(70,f), 2025-07-16 READY(70,f), 2025-07-17 READY(70,f), 2025-07-22 READY(70,f), 2025-07-24 EXTREME(100,f), 2025-07-25 EXTREME(100,f), 2025-07-28 EXTREME(100,f); WATCH days: 0; max score 100; last stored day 2026-12-01 tier 0 score 40
- ALAC 2025-02-01..2025-05-31: READY/EXTREME on 10 days: 2025-02-04 READY(70,f), 2025-02-06 READY(70,f), 2025-03-14 READY(70,f), 2025-03-17 READY(70,f), 2025-04-16 READY(70,f), 2025-04-17 READY(70,f), 2025-04-18 READY(70,f), 2025-04-21 READY(70,f), 2025-04-22 READY(70,f), 2025-04-23 READY(70,f); WATCH days: 0; max score 80; last stored day 2026-12-01 tier 2 score 70
- ALAC 2026-02-01..2026-06-15: READY/EXTREME on 3 days: 2026-04-08 READY(70,f), 2026-04-28 READY(70,f), 2026-05-06 READY(80,f); WATCH days: 0; max score 80; last stored day 2026-12-01 tier 2 score 70
- PASL 2026-07-01..2026-10-31: READY/EXTREME on 9 days: 2026-07-31 EXTREME(100,f), 2026-08-03 READY(70,f), 2026-08-04 READY(70,f), 2026-08-05 READY(70,f), 2026-08-06 READY(70,f), 2026-08-07 READY(70,f), 2026-08-10 READY(70,f), 2026-09-18 READY(70,f), 2026-09-21 READY(70,f); WATCH days: 0; max score 100; last stored day 2026-12-01 tier 0 score 20
- JSCL 2026-07-01..2026-10-16: READY/EXTREME on 11 days: 2026-09-29 READY(70,f), 2026-09-30 READY(70,f), 2026-10-01 READY(70,f), 2026-10-02 READY(70,f), 2026-10-05 READY(70,f), 2026-10-06 READY(70,f), 2026-10-07 READY(70,f), 2026-10-08 READY(70,f), 2026-10-09 READY(70,f), 2026-10-12 EXTREME(100,f), 2026-10-13 EXTREME(100,f); WATCH days: 0; max score 100; last stored day 2026-12-01 tier 0 score 40
- STL 2026-09-01..2026-12-04: READY/EXTREME on 13 days: 2026-09-22 READY(80,f), 2026-09-23 READY(80,f), 2026-09-24 READY(80,f), 2026-09-25 READY(80,f), 2026-10-01 READY(70,f), 2026-10-29 READY(70,f), 2026-10-30 READY(70,f), 2026-11-02 READY(70,f), 2026-11-05 EXTREME(100,f), 2026-11-06 EXTREME(100,f), 2026-11-10 READY(80,f), 2026-11-18 READY(70,f), 2026-11-19 READY(70,f); WATCH days: 0; max score 100; last stored day 2026-12-01 tier 0 score 40

## Part C: variants (entry next open, costs 0.25%/side, R after costs)

### Primary config (stop = close below base low, COMBINED exit)

| variant | period | stop | exit | trades | win_rate | avg_R | med_R | PF | maxDD_R | worst_R | avg_days | per_month | p_random | p_BH | survives |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V0 | dev | base low | COMBINED | 40 | 50.00 | 0.21 | -0.01 | 1.87 | -3.17 | -1.38 | 18.88 | 1.06 | 1.00 | nan |  |
| V0 | OOS | base low | COMBINED | 17 | 47.06 | 0.21 | -0.10 | 1.77 | -3.08 | -1.22 | 17.41 | 1.13 | 0.82 | 1.00 | no |
| V1 | dev | base low | COMBINED | 565 | 44.42 | 0.07 | -0.07 | 1.30 | -47.02 | -1.31 | 19.55 | 13.87 | 1.00 | nan |  |
| V1 | OOS | base low | COMBINED | 322 | 41.93 | 0.07 | -0.10 | 1.37 | -12.07 | -1.18 | 19.41 | 20.18 | 1.00 | 1.00 | no |
| V2 | dev | base low | COMBINED | 291 | 44.33 | 0.07 | -0.09 | 1.34 | -17.65 | -1.31 | 19.45 | 7.15 | 1.00 | nan |  |
| V2 | OOS | base low | COMBINED | 239 | 42.26 | 0.06 | -0.10 | 1.33 | -10.77 | -1.02 | 19.68 | 15.07 | 1.00 | 1.00 | no |
| V3 | dev | base low | COMBINED | 411 | 52.07 | 0.15 | 0.02 | 1.84 | -13.72 | -1.31 | 19.48 | 11.20 | 1.00 | nan |  |
| V3 | OOS | base low | COMBINED | 357 | 46.50 | 0.10 | -0.04 | 1.53 | -12.80 | -1.11 | 19.62 | 22.70 | 1.00 | 1.00 | no |
| V4 | dev | base low | COMBINED | 291 | 44.33 | 0.07 | -0.09 | 1.34 | -17.65 | -1.31 | 19.45 | 7.15 | 1.00 | nan |  |
| V4 | OOS | base low | COMBINED | 239 | 42.26 | 0.06 | -0.10 | 1.33 | -10.77 | -1.02 | 19.68 | 15.07 | 1.00 | 1.00 | no |
| V5 | dev | base low | COMBINED | 212 | 44.81 | 0.06 | -0.07 | 1.26 | -14.50 | -1.31 | 19.57 | 5.30 | 1.00 | nan |  |
| V5 | OOS | base low | COMBINED | 175 | 42.86 | 0.05 | -0.10 | 1.28 | -10.28 | -1.02 | 19.63 | 11.20 | 1.00 | 1.00 | no |

All stop/exit combinations: C_variant_stats.csv.

### excl. CNERGY, all periods, primary config

| variant | trades | win_rate | avg_R | med_R | PF |
|---|---|---|---|---|---|
| V0 | 55 | 49.09 | 0.22 | -0.04 | 1.94 |
| V1 | 879 | 43.57 | 0.07 | -0.08 | 1.32 |
| V2 | 527 | 43.26 | 0.06 | -0.10 | 1.32 |
| V3 | 761 | 49.54 | 0.12 | -0.00 | 1.70 |
| V4 | 527 | 43.26 | 0.06 | -0.10 | 1.32 |
| V5 | 385 | 43.90 | 0.05 | -0.09 | 1.25 |

### after design date, all periods, primary config

| variant | trades | win_rate | avg_R | med_R | PF |
|---|---|---|---|---|---|
| V0 | 1 | 100.00 | 1.99 | 1.99 | inf |
| V1 | 5 | 60.00 | 0.25 | 0.04 | 2.34 |
| V2 | 3 | 66.67 | 0.52 | 0.08 | 3.78 |
| V3 | 5 | 60.00 | 0.56 | 0.19 | 2.95 |
| V4 | 3 | 66.67 | 0.52 | 0.08 | 3.78 |
| V5 | 1 | 100.00 | 2.03 | 2.03 | inf |

### Splits (all periods, primary config)

| variant | split | group | trades | win_rate | avg_R |
|---|---|---|---|---|---|
| V0 | base_type | NA | 25 | 56.00 | 0.34 |
| V0 | base_type | flat | 25 | 52.00 | 0.22 |
| V0 | base_type | post-decline | 7 | 14.29 | -0.29 |
| V0 | index_link | FOLLOWS | 31 | 41.94 | 0.13 |
| V0 | index_link | NA | 2 | 100.00 | 1.29 |
| V0 | index_link | PARTIAL | 24 | 54.17 | 0.23 |
| V1 | base_type | flat | 506 | 49.01 | 0.11 |
| V1 | base_type | post-decline | 381 | 36.22 | 0.00 |
| V1 | index_link | AGAINST | 49 | 34.69 | -0.00 |
| V1 | index_link | FOLLOWS | 370 | 45.14 | 0.06 |
| V1 | index_link | NA | 45 | 20.00 | -0.37 |
| V1 | index_link | PARTIAL | 423 | 45.63 | 0.13 |
| V2 | base_type | flat | 269 | 49.81 | 0.12 |
| V2 | base_type | post-decline | 261 | 36.78 | 0.01 |
| V2 | index_link | AGAINST | 33 | 33.33 | -0.11 |
| V2 | index_link | FOLLOWS | 226 | 41.15 | 0.04 |
| V2 | index_link | NA | 12 | 33.33 | -0.21 |
| V2 | index_link | PARTIAL | 259 | 47.10 | 0.13 |
| V3 | base_type | NA | 245 | 43.27 | 0.10 |
| V3 | base_type | flat | 425 | 54.82 | 0.14 |
| V3 | base_type | post-decline | 98 | 41.84 | 0.10 |
| V3 | index_link | AGAINST | 49 | 55.10 | 0.25 |
| V3 | index_link | FOLLOWS | 300 | 51.67 | 0.10 |
| V3 | index_link | PARTIAL | 419 | 47.26 | 0.12 |
| V4 | base_type | flat | 269 | 49.81 | 0.12 |
| V4 | base_type | post-decline | 261 | 36.78 | 0.01 |
| V4 | index_link | AGAINST | 33 | 33.33 | -0.11 |
| V4 | index_link | FOLLOWS | 226 | 41.15 | 0.04 |
| V4 | index_link | NA | 12 | 33.33 | -0.21 |
| V4 | index_link | PARTIAL | 259 | 47.10 | 0.13 |
| V5 | base_type | flat | 230 | 49.13 | 0.10 |
| V5 | base_type | post-decline | 157 | 36.31 | -0.02 |
| V5 | index_link | AGAINST | 22 | 36.36 | -0.10 |
| V5 | index_link | FOLLOWS | 174 | 41.95 | 0.04 |
| V5 | index_link | NA | 5 | 20.00 | -0.46 |
| V5 | index_link | PARTIAL | 186 | 47.31 | 0.10 |

## Part D files

- V0: 57 completed trades (28 winners, 29 losers); review sheet 30 rows
- V1: 887 completed trades (386 winners, 501 losers); review sheet 30 rows
- V2: 530 completed trades (230 winners, 300 losers); review sheet 30 rows
- V3: 768 completed trades (380 winners, 388 losers); review sheet 30 rows
- V4: 530 completed trades (230 winners, 300 losers); review sheet 30 rows
- V5: 387 completed trades (170 winners, 217 losers); review sheet 30 rows
- added: in V3, no V1 trade within 10 sessions: 471 trades, win 46%, avg R +0.07
- removed: in V0, no V2 trade within 10 sessions: 38 trades, win 50%, avg R +0.15
- removed: in V1, not V2: 357 trades, win 44%, avg R +0.07
- removed: in V2, not V5: 143 trades, win 42%, avg R +0.10

## Notes
- Score: FULL (4h from stored 5-minute bars) on 2024-08-01+ for 216 stocks, DAILY-ONLY elsewhere. Daily-only vs full tier agreement where both
  exist: 92.8% (97,428 liquid stock-days); most disagreements are days the 4h Bollinger points lift a daily 0 to READY.
- Full-history replay vs the live 90-day window (check_live_window.py): tier agreement 100%, score 99.8% (500 random days).
- Random benchmark (same stock, same month) averaged above every variant (e.g. V3 dev: random +0.26R vs +0.15R). Random days in the
  breakout month often sit before the breakout and ride it, so this benchmark is strict, but it is the frozen one. No variant beats it.
- After the design date (2026-09-27) there are no 60-day-complete episodes yet and 1-5 trades per variant: no evidence either way.
- Missing data: ~350 PSX symbols not stored; daily bars after 2026-12-01 (STL on 2-4 Dec not scored); segment lists; 4h before 2024-06.
