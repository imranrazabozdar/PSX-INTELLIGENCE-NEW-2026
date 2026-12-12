# Base rates: STL-like Phase D shelf states

Script: research/setups/stl_shelf_baserates.py. Data: adjusted daily bars, 242 symbols, 2021-09-20..2026-12-01.
Outcome within 20 sessions: breakout = first close above the shelf ceiling; cancel = first close <= EMA20; else expired.
Returns from the next open, net 0.6% round trip. Independent = one case per stock per 20 sessions.

| Set | indep. cases | breakout | cancel | expired | med. days to outcome | r5 mean / win | r10 mean / win | r20 mean / win | median worst dip 20d |
|---|---|---|---|---|---|---|---|---|---|
| all ACTIVE_SHELF | 917 | 46% | 50% | 5% | 5 | -0.4% / 37% | +0.0% / 39% | +2.8% / 43% | -8.4% |
| shelf day 8-12 | 520 | 39% | 57% | 4% | 5 | -1.0% / 36% | +0.9% / 43% | +2.3% / 44% | -8.7% |
| + rvol>=4 | 43 | 44% | 53% | 2% | 6 | -5.6% / 28% | -6.7% / 28% | -6.9% / 33% | -10.3% |
| + spike to ceiling, close 0.5-4% below (STL-like) | 11 | 64% | 27% | 9% | 4 | -0.1% / 36% | -2.1% / 36% | -0.9% / 36% | -5.9% |
| STL-like, any shelf day | 98 | 61% | 35% | 4% | 5 | -0.4% / 33% | +0.6% / 43% | +5.8% / 45% | -8.4% |
| close<=100 STL-like any day | 82 | 61% | 35% | 4% | 5 | +0.0% / 35% | +1.8% / 43% | +8.2% / 46% | -8.7% |

Shelf day 8-12, by outcome (r20 mean):

- breakout: 202 cases, r20 +10.6%
- cancel: 299 cases, r20 -3.2%
- expired: 19 cases, r20 -0.2%

Notes: descriptive only, no rule search. Not applied: the A+ PRIME badge, Wyckoff READY, the KSE-correlation and MTS context
(too few cases left once those are added). "Breakout" here is any close above the ceiling (no volume test). The exact
STL-like set has 11 independent cases: under the 15-case floor, so treat it as insufficient evidence.
