# Pre-registered rules (frozen before the holdout)

Frozen: 2026-12-03T17:05:54Z, on top of commit ed7eb7c. Holdout = 2025-12-01 .. 2026-12-01, not yet opened.
Step 7 tests exactly these versions, unchanged. Anything Step 6 finds goes in "Step 6 additions" below, which is
frozen in its own commit before the holdout is opened. Nothing in this file may change after the holdout is looked at.

## Common definitions (all rules)

- **Data**: daily OHLCV from the SCS chart feed, back-adjusted for bonus and rights (Step 2 `adjust()`), costs 0.15% per side.
- **Signal day t**: everything is known at the close of t. **Entry** = open of the next session (t+1). No entry if t+1 opens
  locked at the upper circuit. An exit that falls on a locked-down bar (high = low at the lower limit) fills at the next open.
- **Regime** (Step 2 `regimes()`, label at close of t, KSE-100): Stress if 5d return < -5% or 20d-volatility percentile > 0.9
  (the MPC/unverified-event leg is NOT used); else Bull if close > MA50 > MA200, MA50 rising and breadth > 50%;
  else Correction if close < MA50; else Neutral.
- **Portfolio gate**: no new longs when the regime is Stress (all rules).
- **Liquidity**: 20-day average daily turnover (close x volume, days t-20..t-1) >= PKR 10m. Order size <= 5% of that turnover;
  if the size below would exceed it, cut the order to 5%.
- **Size**: S2-A and S5-Q 2% of equity per trade; S2-B and S2-C 5% per trade. Total open exposure <= 100% of equity;
  when full, new signals are skipped (first come, first served; same-day ties by higher 20d turnover).
- **Sector cap** (added 2026-12-03 before the holdout, from your Step 7 plan): open exposure in one PSX sector <= 30% of equity; a signal that would breach it is skipped.
- **One position per stock**: if a stock is already held by any rule, a new signal in it is skipped.
- **Excluded days**: no signal on a day where the stock has a bonus, rights or cash-dividend ex-date or a flagged
  +-30% move in the past 5 sessions (S5-Q), or on the signal day itself (S2).

## S2: post-announcement drift (board meeting results)

Signal day = the last session on or before the board-meeting date; entry = next session's open (must be within 7 calendar
days of the meeting). EPS = quarterly EPS from the PSX board-meeting calendar.

| Rule | Condition at signal | Version | Exit | Stop | Size |
|---|---|---|---|---|---|
| S2-A | Regime = Bull AND YoY EPS growth > +25% (same quarter last year, both positive) | Original (Step 3) | Close of the 10th session after entry | none | 2% |
| | | Improved (Step 5) | Close of the 20th session after entry | none | 2% |
| S2-B | Stock bucket = FOLLOWER (rolling 250-day corr with KSE-100 >= 0.6, label from the latest month start) AND YoY EPS growth > +25% | Original | 10th session close | none | 5% |
| | | Improved | 20th session close | none | 5% |
| S2-C | Previous quarter EPS <= 0 AND this quarter EPS > 0 (QoQ turn to profit) | Original | 10th session close | none | 5% |
| | | Improved | 20th session close | none | 5% |

### S2-C-G (added after looking at the 2022 check)

Frozen 2026-12-03, before the holdout, in its own commit. Identical to S2-C (both versions: 10-day and 20-day time exit, no stop,
5% size) with one extra condition: regime at the signal close = Bull or Neutral. Added after the Nov-2021..Dec-2022 stress check
showed 7 of 8 S2-C trades losing; that is in-sample knowledge, so the holdout reports S2-C and S2-C-G side by side.

## S5-Q: quiet sharp drop, mean reversion

Signal: regime Bull or Neutral; no board meeting for the stock in the 3 calendar days to t; signal day not a lower-circuit
lock; drop = 1-day return <= -7% OR 3-day <= -10% OR 5-day <= -15%; drop-day volume / 20-day average volume (rvol) as below.
"Drop high" = close 1, 3 or 5 sessions earlier (the first drop condition that matches, in that order).

| Version | Volume | Target | Time exit | Stop | Size |
|---|---|---|---|---|---|
| Original (Step 3) | rvol < 2 | 50% retrace of the drop (close + 0.5 x (drop high - close)) | close of the 5th session | none | 2% |
| Improved (Step 5) | 1 <= rvol < 2 | none | close of the 10th session | disaster stop 15% below entry (fills at the open if gapped through) | 2% |

## Step 6 additions

Frozen 2026-12-03 after Step 6. **No additions.** 116 pattern tests (volume confirmation, failure conditions, calendar/rollover,
absorption/distribution, sector and cluster playbooks) on both versions of all 4 rules: 1 was BH-significant at FDR 10%
(S5-Q orig, gap down >= 3% at entry) and it failed the placebo check (random entries with the same gap did as well),
so 0 patterns passed. The rules above go to the holdout unchanged.

Not adopted, tracked in hints_watchlist.md: S2-A in commercial banks (-1.7% vs +5.8% for other sectors, 26 cases, BH p 0.12);
S2-C had 8/8 losing trades in the 2022 bear stretch (no Bull gate) - proposal left to the user, not applied.

## Step 6b additions

Frozen 2026-12-03 before the holdout. **None.** 93 tests (5-minute time-of-day volume and entry timing, futures rollover /
expiry / settlement flags from the PSX last-Friday rule, intraday absorption/distribution and VWAP reclaim/loss, and the
do-not-trade list D1-D6) on both versions of all 5 rules: 0 BH-significant at FDR 10%, 0 passed. Entering S2-A 30 minutes
after the open instead of at the open added +0.5% (raw p 0.03, BH-adj 0.21) - not adopted. The rules go to the holdout unchanged.
