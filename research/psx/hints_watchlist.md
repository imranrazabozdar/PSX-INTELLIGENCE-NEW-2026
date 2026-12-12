# Hints watchlist (not trading rules)

These signals pointed the right way but had fewer than 30 independent cases, or were otherwise too thin to adopt.
Track them forward: recheck on the holdout (Step 7) and in paper trading. Do not trade them on their own.

| Hint | Rule (all inputs known at the signal-day close) | Cases (pre-holdout, Jan-2024 .. Oct-2025) | Result | Source |
|---|---|---|---|---|
| Market-wide MTS unwind | Total NCCPL MTS open amount (sum over stocks) down > 5% over 5 sessions | 92 days / 19 episodes | KSE-100 +5.5% next 20d, up 85% of the time (vs +3.9% / 76% when MTS book builds > 5%) | Step 4 §2b |
| Single-stock forced unwind | Stock's MTS amount down >= 30% in 10 sessions AND price down >= 10% in 10 sessions | 309 obs / 18 independent | +1.3% vs KSE next 20d, 75% up; but 18% chance of a further -15% drawdown | Step 4 §2a |
| Rally without MTS crowding (warning) | Price +15% in 10 sessions while the stock is NOT in the top MTS-share quintile | 1,079 obs / 44 independent | -3.1% vs KSE next 20d, 49% up, 19% chance of a -15% drawdown (vs 9% base) | Step 4 §1c |
| S2-A weak in commercial banks | S2-A signal where sector = COMMERCIAL BANKS | 26 independent | -1.7% / 10d vs +5.8% other sectors; raw p 0.002, BH-adj 0.12, placebo +0.4% | Step 6 |
| S2-C fails in bear markets | S2-C signal outside Bull/Neutral | 8 trades (2022) | 1 of 8 won, -6.7% (10d) / -9.7% (20d) per trade | Step 5b bear check |

Forward log: append one row per occurrence with date, symbol (if stock-level), and the 20-day outcome once known.

| Date | Hint | Symbol | KSE / stock +20d | Notes |
|---|---|---|---|---|
