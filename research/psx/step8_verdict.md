# Step 8: verdict and paper-trading sheet

## Verdict: no rule passed the holdout. Do not trade any of them with real money.

Holdout (signals 2025-12-01 .. 2026-12-01, run once, rules frozen beforehand; see step7_holdout.md). KSE-100 +6.5% with a 22.6% fall
inside the year; 38 Stress days.

| Rule | Pre-holdout expectancy | Holdout expectancy | Beat KSE? | Beat random? | Verdict |
|---|---|---|---|---|---|
| S2-A orig / impr | +4.2% / +8.9% | -3.6% / -11.5% (8 trades) | no | no | FAIL (too few trades; all evidence negative) |
| S2-B orig / impr | +2.1% / +4.0% | -0.4% / -1.9% (76) | no | no | FAIL |
| S2-C orig / impr | +2.8% / +4.3% | -0.0% / -0.8% (38) | no | no | FAIL |
| S2-C-G orig / impr (added after the 2022 check) | +4.4% / +6.8% | -1.7% / -3.4% (15) | no | no | FAIL |
| S5-Q orig / impr | +1.4% / +5.7% | -0.8% / -1.4% (374 / 133) | no | no (5% / 21%) | FAIL |
| Combined portfolio (4 variants) | | -3.3% to -17.2%, max DD 10.6%-21.3% | no (KSE +6.5%) | no (1%-40%) | FAIL |

What this says:
- **The 2023-25 edges did not survive a new year.** All pre-holdout results came from one strong bull market; in a choppier year
  with a 22% fall every rule went negative.
- **The "improved" grid versions did worse than the originals in every rule.** The grid picked settings that fit 2023-25; that is
  overfitting, and the holdout caught it.
- **Drawdowns were larger than the Monte Carlo predicted** (improved portfolio 21% realized vs < 15% at the 95th percentile):
  resampling a bull market understates risk.
- What held up from earlier work is descriptive, not tradable on its own: hot runs / post-circuit chases are traps; high-volume
  drops keep falling; foreign selling and MTS unwinds have tended to precede index rebounds (hints only).

## Paper-trading sheet (paper only; for forward tracking, not for capital)

Track only the ORIGINAL versions (less fitted) plus the hints, for at least 6 months, with the same scan every evening after
the close. Promote nothing to real money unless it beats both KSE-100 and random entries over >= 30 independent paper trades.

| Rule | Daily scan (at close of t) | Entry | Exit | Stop | Paper size |
|---|---|---|---|---|---|
| S2-A | Board meeting today/last session; quarterly EPS > +25% vs same quarter last year (both positive); KSE regime Bull; 20d avg turnover >= PKR 10m; not an ex-date | t+1 open (skip if upper-locked) | close of 10th session | none | 2% |
| S2-B | As S2-A but stock bucket FOLLOWER (250d corr >= 0.6) instead of the Bull condition; regime not Stress | t+1 open | 10th session close | none | 5% |
| S2-C / S2-C-G | Previous quarter EPS <= 0, this quarter > 0; turnover >= PKR 10m; regime not Stress (S2-C-G: Bull or Neutral) | t+1 open | 10th session close | none | 5% |
| S5-Q | Regime Bull/Neutral; 1d <= -7% or 3d <= -10% or 5d <= -15%; drop-day volume < 2x 20d avg; no board meeting in 3 days; no ex-date/±30% day in 5 sessions; not lower-locked; turnover >= PKR 10m | t+1 open | 50% retrace of the drop, else close of 5th session | none (paper) | 2% |
| Hints | See hints_watchlist.md (MTS unwind, forced unwind, rally without MTS crowding, S2-A banks, S2-C bear) | log only | log 20d outcome | | 0 |

Portfolio rules for paper: total exposure <= 100%, sector <= 30%, one position per stock, no new longs in Stress.
Log template: results/psx/paper_trading_log.csv (date, rule, symbol, signal close, entry open, exit date, exit price, net %, KSE same days, notes).
