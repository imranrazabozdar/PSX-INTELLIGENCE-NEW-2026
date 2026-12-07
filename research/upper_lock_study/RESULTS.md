# Upper-lock study: results (run 2026-12-07)

**Verdict: closed door.** Nothing passed the frozen criteria. Full numbers in `output.md`; trades in `retest_trades.csv`.

## Test 1: do candle tags precede first upper locks?
No tag reached the frozen bar (OOS lift >= 1.5 with CI above 1). Base rate of a first lock within
5 days is about 4.3–4.7% of liquid stock-days.
- Bullish engulfing, OOS: lift 1.25 (CI 1.02–1.47), 5.9% vs 4.7%. In dev it was 0.94. Not stable.
- Consolidation: 0.91 in dev, 1.10 in OOS. Not stable either.
- Hammer, inside bar, dry-up, strong close: about 1.0 or below in both periods.

## Test 2: post-lock retest entry
| | period | n | win | fail | avg net |
|---|---|---|---|---|---|
| Random, same months | OOS | 4149 | 15.7% | 36.8% | -0.34% |
| Buy next open after lock | OOS | 715 | 25.6% | 55.7% | -0.25% |
| Retest entry | OOS | 368 | 25.5% | 44.6% | **+0.71%** (p = 0.041) |
| Retest entry | dev | 604 | 19.9% | 45.9% | -0.30% (random -0.16%) |

- OOS looks better than random, but fails Benjamini–Hochberg (best p 0.041 vs threshold 0.020),
  and the same rule lost money in dev. A result that appears in only one period is not an edge.
- Not driven by one stock (excluding the top 2 stocks: +0.82%).
- Locks raise volatility both ways: more +20% wins (about 25% vs 16%) but also more -10% stops.

Caveats: unadjusted prices; circuit schedule as supplied by the owner, unverified; 4h tags dropped
(see PLAN.md); OOS ends 1 Dec 2026, so trades need 20 sessions and late-2026 locks are excluded.
