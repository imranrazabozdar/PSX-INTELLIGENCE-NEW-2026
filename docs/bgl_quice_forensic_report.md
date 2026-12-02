# BGL vs QUICE forensic: footprints tested on all stocks

BGL-type "quiet absorption" (day t, BGL 1-Dec-2026): tight 20-day base (high/low range <= 10%), day up only +1..+5%,
  volume >= 3x the 20-day median, close in the top 20% of the day range, >= 50% of the day's volume after 13:00 PKT.
QUICE-type "exhaustion" (day t, QUICE 1-Dec-2026): already >= +20% in 5 sessions, day >= +7.5%,
  >= 50% of the day's volume in the first hour.
Outcome: buy t+1 open (skip if t+1 opens locked +9.5% or more... counted separately), next-day move, 14-day net (0.35% cost).
Baseline for BGL-type: same tight base and +1..+5% day WITHOUT the volume/late-buying footprint.

102,562 stock-days, 216 stocks (liquidity >= Rs 0.5M/day).

| Group | Half | n | Next day up | Next-day median | Gap>=+5% next open | 14d win | 14d median | 14d mean |
|---|---|---|---|---|---|---|---|---|
| All stock-days | H1 to Jun-25 | 37891 | 46% | -0.1% | 3% | 48% | -0.4% | +2.0% |
| All stock-days | H2 Jul-25+ | 64671 | 45% | -0.2% | 2% | 44% | -1.3% | +inf% |
| BGL-type quiet absorption | H1 to Jun-25 | 15 | 33% | -0.6% | 0% | 67% | +1.3% | +3.0% |
| BGL-type quiet absorption | H2 Jul-25+ | 48 | 58% | +0.7% | 2% | 58% | +0.8% | +1.9% |
| Tight base + volume, but buying early | H1 to Jun-25 | 18 | 67% | +0.2% | 0% | 61% | +1.1% | +2.4% |
| Tight base + volume, but buying early | H2 Jul-25+ | 51 | 57% | +0.3% | 0% | 59% | +1.2% | +3.3% |
| Tight base + small up day, no footprint | H1 to Jun-25 | 409 | 50% | +0.0% | 0% | 50% | -0.1% | +2.3% |
| Tight base + small up day, no footprint | H2 Jul-25+ | 944 | 55% | +0.2% | 0% | 54% | +0.6% | +1.5% |
| QUICE-type exhaustion (morning-heavy) | H1 to Jun-25 | 189 | 63% | +4.2% | 47% | 41% | -5.5% | +2.7% |
| QUICE-type exhaustion (morning-heavy) | H2 Jul-25+ | 378 | 66% | +8.0% | 54% | 44% | -4.8% | +4.1% |
| Hot run, volume later in day | H1 to Jun-25 | 296 | 57% | +1.5% | 24% | 42% | -3.3% | +0.4% |
| Hot run, volume later in day | H2 Jul-25+ | 497 | 61% | +2.6% | 26% | 43% | -4.0% | +6.4% |

## Recent BGL-type hits (last 40)

| Date | Stock | Day | Vol x | Late share | Next day | 14d |
|---|---|---|---|---|---|---|
| 2025-09-26 | FFC | +2.6% | 5.1 | 62% | +3.1% | +4.3% |
| 2025-09-29 | FFC | +3.1% | 3.1 | 51% | -1.0% | +1.4% |
| 2025-09-30 | KOHC | +4.9% | 5.8 | 82% | +1.8% | -6.7% |
| 2025-10-02 | APL | +4.7% | 16.3 | 68% | +3.9% | +4.5% |
| 2025-11-20 | EPQL | +1.4% | 3.4 | 89% | +0.5% | +11.3% |
| 2025-11-28 | SCBPL | +2.6% | 4.1 | 60% | +2.4% | +5.2% |
| 2025-12-09 | APL | +2.7% | 3.1 | 52% | -1.2% | -4.0% |
| 2025-12-09 | BIPL | +3.7% | 3.7 | 89% | +6.6% | -2.1% |
| 2025-12-10 | FCEPL | +4.8% | 15.9 | 68% | -1.6% | -4.6% |
| 2025-12-15 | SNBL | +1.6% | 3.0 | 73% | -0.4% | +4.5% |
| 2025-12-19 | KEL | +4.3% | 6.0 | 76% | +4.3% | +6.8% |
| 2026-01-01 | HMB | +2.8% | 3.7 | 62% | +0.4% | +1.4% |
| 2026-01-02 | MEBL | +1.5% | 3.2 | 64% | +2.2% | +4.3% |
| 2026-01-02 | SAZEW | +3.4% | 3.7 | 76% | +3.1% | +11.5% |
| 2026-01-06 | ILP | +3.1% | 4.5 | 61% | -0.4% | +0.9% |
| 2026-01-20 | CPHL | +4.8% | 5.6 | 95% | -0.1% | -3.4% |
| 2026-02-04 | HMB | +4.8% | 8.7 | 85% | -0.2% | -4.6% |
| 2026-06-10 | ILP | +2.0% | 4.8 | 57% | -0.6% | +25.2% |
| 2026-06-11 | POL | +1.9% | 3.2 | 64% | +0.7% | -1.6% |
| 2026-06-12 | ILP | +3.9% | 10.3 | 54% | +8.1% | +13.3% |
| 2026-06-15 | FABL | +3.9% | 4.3 | 56% | +3.2% | +8.9% |
| 2026-06-16 | KAPCO | +2.1% | 4.1 | 53% | -0.6% | -3.7% |
| 2026-07-01 | EPCL | +3.9% | 4.6 | 68% | -1.0% | -6.9% |
| 2026-07-30 | EFERT | +1.6% | 4.1 | 54% | -1.0% | -4.0% |
| 2026-08-05 | EFERT | +1.5% | 3.4 | 51% | +1.6% | -3.4% |
| 2026-08-06 | MARI | +3.0% | 3.5 | 58% | +0.7% | -2.2% |
| 2026-08-12 | POL | +3.4% | 7.2 | 66% | -1.1% | -0.1% |
| 2026-08-17 | APL | +2.3% | 3.5 | 73% | -0.9% | +3.3% |
| 2026-08-25 | BBFL | +1.9% | 8.6 | 75% | +0.1% | -8.1% |
| 2026-08-28 | NETSOL | +3.8% | 5.2 | 95% | +2.4% | +0.6% |
| 2026-10-07 | ABL | +1.2% | 3.2 | 91% | -0.8% | -2.3% |
| 2026-10-28 | EFERT | +1.7% | 5.2 | 79% | +1.3% | +9.5% |
| 2026-10-29 | BAHL | +1.8% | 3.7 | 54% | -2.4% | +11.9% |
| 2026-11-04 | GLAXO | +3.7% | 3.9 | 59% | +3.2% | +0.1% |
| 2026-11-04 | HBL | +3.2% | 3.9 | 51% | +2.5% | +0.7% |
| 2026-11-04 | SNGP | +4.5% | 5.8 | 61% | -0.3% | -5.2% |
| 2026-11-04 | BAHL | +2.4% | 7.3 | 65% | +3.5% | +7.1% |
| 2026-11-04 | PAEL | +3.6% | 9.2 | 59% | +2.9% | -0.0% |
| 2026-11-04 | SEARL | +4.3% | 3.8 | 76% | +2.0% | +4.3% |
| 2026-11-10 | FABL | +2.8% | 4.8 | 54% | +2.3% | -2.7% |

Historical tendencies, not guarantees.
