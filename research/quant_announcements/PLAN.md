# Announcement-event study (PSX) - pre-registered plan

Written before any event analysis.

## Data source and limitation (stated up front)
The corporate-announcements database is NOT available as a file in this repository, and the production database is not reachable from this session. The only historical event source used is the SCS board-meeting calendar (one request per symbol through backend/scs_announcements.py `fetch_board_meetings`), which returns every board meeting on file with date, period, EPS, dividend, bonus, right and ex-date. Only board meetings with a non-null meeting date are used. This is a narrower event set than the full announcements feed, and it is a calendar of scheduled meetings, not the content of the announcement, so the event date is the meeting date, not the release time.

## Contamination notice
The OOS window (2025-07-01..2026-12-01) was already inspected by earlier studies on this repo and is contaminated. Only a forward-only test after 2026-12-01 would be clean.

## Events
- Each board meeting with a non-null meeting date falling on a usable trading day in 2022-01-01..2026-12-01.
- Event day E = that date, or the first trading day on or after it.
- Same-stock de-duplication: if the same stock has another event within the previous 10 sessions, drop the later one and keep the first.

## Abnormal returns
- AR_d = stock return minus KSE-100 return on day d (market-adjusted).
- SAR_d = stock return minus equal-weight sector peer median return on day d (sector-adjusted). Both reported.

## Pre-event features (trailing to E-1 only)
- pre5_AR: cumulative AR over E-5..E-1
- pre5_volratio: mean volume over E-5..E-1 divided by the 60-day median volume
- pre5_range: mean (high - low) / close over E-5..E-1
- pre5_closeloc: mean close location within the day's range over E-5..E-1
- pre5_gap: |open_{E-1} / close_{E-2} - 1|

## Outcomes
- post5_AR: cumulative AR over E+1..E+5
- post1_AR: AR on E+1
- direction proxy: sign(post5_AR)

## Splits (chronological, frozen; assigned by event date)
- DEV 2022-01-01..2024-06-30; VALIDATION 2024-07-01..2025-06-30; OOS 2025-07-01..2026-12-01.

## Analyses (DEV first; VALIDATION and OOS evaluated with frozen choices)
1. Pooled OLS of post5_AR on each pre-feature. Standard errors clustered by event month (cluster-robust t via month-level score sums); the method is stated in output.md.
2. Mutual information (5 bins) between each pre-feature and sign(post5_AR) and post5_AR. DEV only, used for ranking.
3. Decile spread of post5_AR by pre-feature (top decile minus bottom decile) per period.
4. 3x3 conditional table for the top-MI pair per period.
5. Regime split: KSE above/below 200-day SMA at E-1.
6. Liquidity tercile split on trailing 60-day median turnover.

## Placebo
For each event stock, draw 200 random usable dates from that stock's own usable days, excluding dates within 10 sessions of a real event. Recompute the same statistics. Report the placebo 95th percentile.

## Trading translation
Long if the pre-feature is in its DEV-determined top decile. Entry at close E+1, exit at close E+5 (no use of event-day information). Cost 0.5% round trip. Report theoretical (close E to close E+5) and executable (close E+1 to close E+5, net of cost).

## Multiple testing
BH at q=0.10 across all OOS coefficient tests.

## Pass rule (pre-registered)
A pre-feature PASSES only if: DEV and VALIDATION coefficients have the same sign; the OOS coefficient passes BH; the OOS executable spread is > 0 and > the placebo 95th percentile; the DEV executable spread is > 0. Otherwise FAIL.

## Interpretation
No pattern here is evidence of insider trading. Abnormal activity around a board meeting is a market reaction to scheduled information, not a signal about who traded on it. No event-day information is used in any trade.
