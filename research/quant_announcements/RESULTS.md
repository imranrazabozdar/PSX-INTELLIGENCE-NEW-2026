# Announcement-event study (PSX): results

Plan: PLAN.md (committed before this run, commit 096513a). Script: announcements_study.py (commit 1f06143, one-line fix below). Full output: output.md, registry.csv.

## Data limitation
The corporate-announcements database is not in this repository, and the production database is not reachable from this session. The only event source is the SCS board-meeting calendar (board_meetings_all.csv: 240 symbols, 10,665 rows, 6 symbols with no data). Events are scheduled board-meeting dates, not announcement contents. The calendar also includes a few placeholder or out-of-range dates (one row dated 1900-01-01), which the study window excludes.

## Event counts (after window, de-duplication and usable-day filters)
- DEV 2022-01-01..2024-06-30: 1,171 events
- VALIDATION 2024-07-01..2025-06-30: 595 events
- OOS 2025-07-01..2026-12-01: 1,015 events
- Total 2,682

The OOS window was already inspected by earlier studies on this repo, so it is contaminated. Only a forward test after 2026-12-01 would be clean.

## Pre-event features (5 features, pre-registered)
Pooled OLS of post5_AR on each feature, clustered-by-month t-statistics.

| Feature | DEV coef (t) | VAL coef (t) | OOS coef (t) | BH pass (OOS) |
|---|---|---|---|---|
| pre5_AR | -0.040 (-0.81) | -0.081 (-1.07) | +0.040 (1.31) | no |
| pre5_volratio | -0.0009 (-7.44) | -0.0003 (-1.83) | +0.0001 (2.49) | no |
| pre5_range | -0.160 (-1.08) | -0.419 (-2.35) | +0.148 (0.71) | no |
| pre5_closeloc | -0.011 (-0.58) | +0.014 (0.47) | +0.003 (0.22) | no |
| pre5_gap | +0.053 (0.38) | -0.343 (-1.44) | +0.207 (0.92) | no |

Pre-registered pass rule: same sign in DEV and VALIDATION, OOS passes BH, OOS executable spread > 0 and above the placebo 95th percentile, DEV executable spread > 0.

## Decile and trading translation
Executable net means (close E+1 to E+5, after 0.5% round-trip cost) for the top decile of each feature:

| Feature | DEV net | VAL net | OOS net | OOS placebo 95th pct | Status |
|---|---|---|---|---|---|
| pre5_AR | -1.51% | -2.52% | -0.75% | 1.65% | FAIL |
| pre5_volratio | -1.97% | -4.29% | -1.00% | 2.16% | FAIL |
| pre5_range | -1.95% | -3.62% | -0.84% | 2.74% | FAIL |
| pre5_closeloc | -1.80% | -2.18% | -1.62% | 2.37% | FAIL |
| pre5_gap | -1.12% | -3.43% | -0.60% | 4.02% | FAIL |

Every feature fails on the DEV executable spread, the OOS executable spread, and the placebo comparison. Theoretical gross means (close E to E+5) are also negative in DEV and VALIDATION for every feature.

## Mutual information (DEV only, used for ranking)
Top feature by MI with post5_AR: pre5_range (0.041 bits). MI with sign: at most 0.008 bits. These are very small.

## Conclusion
FAIL. No pre-event feature passes. Board-meeting dates on this calendar show no pre-event signal that survives the frozen pass rule, costs, or the placebo. Abnormal returns around board meetings are a reaction to scheduled information. They are not evidence of insider trading, and nothing here identifies who traded.

## Notes on the run
- First run crashed: the script stored a one-dimensional market series (kse_pre5) in the event pull. It was unused, so the line was removed (one-line fix, committed with this file). No pre-registered feature or threshold changed.
- Placebo 95th percentile is reported in output.md. Remaining caveats: small VALIDATION sample, month-clustered standard errors, calendar-only events.
