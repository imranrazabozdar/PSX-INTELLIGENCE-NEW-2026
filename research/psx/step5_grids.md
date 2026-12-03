# Step 5 (5B): grids, plateau checks, tail risk and sizing for the 4 candidates

Pre-holdout data to 2025-10-27; costs 0.15% per side; entry next open; exits on locked-down bars fill next open. Window columns = expectancy per out-of-sample window (W1..W4). 'Windows +' = number of the 4 windows with positive expectancy. Plateau check: for the chosen cell, every neighbouring cell (one step in any single dimension) is listed; a plateau means neighbours stay positive and keep most of the edge, not a lone peak.


## S2-A: grid (288 cells; 216 with >= 30 independent cases)

Cells with positive expectancy: 99%; positive in all 4 windows: 67%.

Top 8 cells by expectancy (>= 30 independent cases, positive in >= 3 windows):

| Stop | Target | Time exit | Volume | Trades / ind | Win rate | Expectancy | Profit factor | Alpha vs KSE | W1 | W2 | W3 | W4 | Windows + |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | none | 20d | rvol>=2 | 77 / 77 | 71% | +10.70% | 6.48 | +2.93% | +19.1% | +5.7% | +6.6% | +20.7% | 4 |
| 12% | none | 20d | rvol>=2 | 77 / 77 | 70% | +10.47% | 5.83 | +2.95% | +19.1% | +4.8% | +4.3% | +20.7% | 4 |
| 8% | none | 20d | rvol>=2 | 77 / 77 | 69% | +10.37% | 5.74 | +3.25% | +19.1% | +4.7% | +4.5% | +19.7% | 4 |
| 3ATR | none | 20d | rvol>=2 | 77 / 77 | 69% | +10.26% | 5.49 | +2.93% | +19.1% | +5.0% | +4.1% | +19.9% | 4 |
| 2ATR | none | 20d | rvol>=2 | 77 / 77 | 64% | +9.96% | 5.23 | +3.19% | +18.3% | +4.5% | +4.5% | +19.2% | 4 |
| none | none | 20d | any | 124 / 123 | 69% | +9.67% | 5.54 | +2.21% | +18.7% | +6.9% | +8.6% | +16.9% | 4 |
| 12% | none | 20d | any | 124 / 123 | 69% | +9.40% | 4.94 | +2.13% | +18.7% | +6.4% | +7.0% | +17.1% | 4 |
| 3ATR | none | 20d | any | 124 / 123 | 68% | +9.34% | 4.91 | +2.16% | +18.7% | +6.5% | +6.8% | +16.4% | 4 |
- By stop: 12%: +3.19% avg, 100% of cells positive, 78% all-4-windows; 2ATR: +2.85% avg, 100% of cells positive, 53% all-4-windows; 3ATR: +3.18% avg, 100% of cells positive, 81% all-4-windows; 5%: +2.01% avg, 92% of cells positive, 44% all-4-windows; 8%: +2.92% avg, 100% of cells positive, 61% all-4-windows; none: +3.35% avg, 100% of cells positive, 86% all-4-windows
- By tgt: 10%: +2.35% avg, 100% of cells positive, 76% all-4-windows; 15%: +3.70% avg, 100% of cells positive, 81% all-4-windows; 5%: +1.02% avg, 94% of cells positive, 43% all-4-windows; none: +4.60% avg, 100% of cells positive, 69% all-4-windows
- By hold: 5: +1.41% avg, 99% of cells positive, 49% all-4-windows; 10: +2.56% avg, 99% of cells positive, 72% all-4-windows; 20: +4.78% avg, 99% of cells positive, 81% all-4-windows
- By vol: any: +2.93% avg, 100% of cells positive, 88% all-4-windows; rvol 1-2: +2.69% avg, 96% of cells positive, 42% all-4-windows; rvol>=2: +3.13% avg, 100% of cells positive, 72% all-4-windows

Plateau check around the Step-3 rule (stop none, target none, 10d, volume any):

| Cell | Trades / ind | Win rate | Expectancy | Profit factor | W1 | W2 | W3 | W4 | Windows + |
|---|---|---|---|---|---|---|---|---|---|
| BASE | 124 / 124 | 57% | +4.35% | 2.99 | +9.3% | +5.2% | +3.1% | +4.3% | 4 |
| stop -> 5% | 124 / 124 | 48% | +2.82% | 2.17 | +8.5% | +1.3% | +2.1% | +3.9% | 4 |
| tgt -> 5% | 124 / 124 | 65% | +1.03% | 1.53 | +3.7% | +0.8% | +1.6% | +1.8% | 4 |
| hold -> 5 | 124 / 124 | 58% | +1.54% | 1.93 | +4.0% | +1.4% | +1.8% | +2.8% | 4 |
| hold -> 20 | 124 / 123 | 69% | +9.67% | 5.54 | +18.7% | +6.9% | +8.6% | +16.9% | 4 |
- Neighbours positive: 4 of 4.

## S2-B: grid (288 cells; 144 with >= 30 independent cases)

Cells with positive expectancy: 99%; positive in all 4 windows: 65%.

Top 8 cells by expectancy (>= 30 independent cases, positive in >= 3 windows):

| Stop | Target | Time exit | Volume | Trades / ind | Win rate | Expectancy | Profit factor | Alpha vs KSE | W1 | W2 | W3 | W4 | Windows + |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3ATR | none | 20d | any | 60 / 59 | 60% | +5.29% | 3.21 | +1.38% | +13.1% | +1.0% | +16.9% | +12.7% | 4 |
| 2ATR | none | 20d | any | 60 / 59 | 57% | +5.20% | 3.51 | +1.33% | +12.6% | +2.1% | +16.9% | +9.4% | 4 |
| none | none | 20d | any | 60 / 59 | 62% | +5.18% | 3.03 | +1.08% | +13.1% | +1.9% | +16.9% | +13.8% | 4 |
| 12% | none | 20d | any | 60 / 59 | 62% | +5.14% | 2.98 | +1.06% | +13.1% | +0.9% | +16.9% | +13.8% | 4 |
| 8% | none | 20d | any | 60 / 59 | 58% | +4.57% | 2.78 | +0.82% | +13.1% | +2.0% | +16.9% | +10.3% | 4 |
| 2ATR | none | 20d | rvol>=2 | 32 / 31 | 56% | +4.44% | 3.05 | +0.80% | +12.1% | +1.5% | +16.9% | +6.0% | 4 |
| 8% | none | 20d | rvol>=2 | 32 / 31 | 62% | +4.40% | 2.91 | +0.55% | +13.4% | +1.3% | +16.9% | +8.8% | 4 |
| none | none | 20d | rvol>=2 | 32 / 31 | 62% | +4.36% | 2.86 | +0.51% | +13.4% | +1.2% | +16.9% | +8.8% | 4 |
- By stop: 12%: +2.62% avg, 100% of cells positive, 71% all-4-windows; 2ATR: +2.66% avg, 100% of cells positive, 75% all-4-windows; 3ATR: +2.58% avg, 100% of cells positive, 71% all-4-windows; 5%: +1.64% avg, 96% of cells positive, 21% all-4-windows; 8%: +2.51% avg, 100% of cells positive, 75% all-4-windows; none: +2.69% avg, 100% of cells positive, 75% all-4-windows
- By tgt: 10%: +2.35% avg, 100% of cells positive, 67% all-4-windows; 15%: +2.90% avg, 100% of cells positive, 75% all-4-windows; 5%: +1.37% avg, 97% of cells positive, 42% all-4-windows; none: +3.17% avg, 100% of cells positive, 75% all-4-windows
- By hold: 5: +1.57% avg, 98% of cells positive, 46% all-4-windows; 10: +2.66% avg, 100% of cells positive, 83% all-4-windows; 20: +3.11% avg, 100% of cells positive, 65% all-4-windows
- By vol: any: +2.68% avg, 100% of cells positive, 83% all-4-windows; rvol>=2: +2.21% avg, 99% of cells positive, 46% all-4-windows

Plateau check around the Step-3 rule (stop none, target none, 10d, volume any):

| Cell | Trades / ind | Win rate | Expectancy | Profit factor | W1 | W2 | W3 | W4 | Windows + |
|---|---|---|---|---|---|---|---|---|---|
| BASE | 60 / 59 | 67% | +3.82% | 3.49 | +9.0% | +6.5% | +5.7% | +6.5% | 4 |
| stop -> 5% | 60 / 59 | 55% | +2.26% | 2.12 | +8.0% | +1.1% | -1.3% | +4.1% | 3 |
| tgt -> 5% | 60 / 59 | 73% | +1.78% | 2.34 | +4.0% | +2.6% | +4.7% | +3.4% | 4 |
| hold -> 5 | 60 / 59 | 65% | +2.25% | 3.50 | +5.3% | +1.7% | +4.0% | +2.7% | 4 |
| hold -> 20 | 60 / 59 | 62% | +5.18% | 3.03 | +13.1% | +1.9% | +16.9% | +13.8% | 4 |
- Neighbours positive: 4 of 4.

## S2-C: grid (288 cells; 216 with >= 30 independent cases)

Cells with positive expectancy: 69%; positive in all 4 windows: 9%.

Top 8 cells by expectancy (>= 30 independent cases, positive in >= 3 windows):

| Stop | Target | Time exit | Volume | Trades / ind | Win rate | Expectancy | Profit factor | Alpha vs KSE | W1 | W2 | W3 | W4 | Windows + |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | none | 20d | rvol>=2 | 43 / 43 | 53% | +6.18% | 2.54 | +1.61% | +13.8% | +5.5% | +10.9% | +11.2% | 4 |
| none | none | 20d | any | 104 / 104 | 52% | +5.29% | 2.26 | +0.81% | +22.1% | +6.6% | +2.3% | +7.8% | 4 |
| 3ATR | none | 20d | rvol>=2 | 43 / 43 | 49% | +5.21% | 2.10 | +1.57% | +13.8% | +5.8% | +10.0% | +5.6% | 4 |
| 12% | none | 20d | rvol>=2 | 43 / 43 | 49% | +4.83% | 1.95 | +1.07% | +13.8% | +5.5% | +9.8% | +6.7% | 4 |
| 2ATR | none | 20d | rvol>=2 | 43 / 43 | 44% | +4.76% | 2.11 | +1.26% | +13.5% | -3.4% | +10.2% | +5.4% | 3 |
| 8% | none | 20d | rvol>=2 | 43 / 43 | 42% | +4.55% | 1.96 | +1.28% | +10.0% | +6.5% | +10.1% | +4.0% | 4 |
| none | none | 20d | rvol<1 | 38 / 38 | 55% | +4.32% | 1.90 | -0.29% | +25.6% | +16.2% | -12.6% | +6.4% | 3 |
| 3ATR | none | 20d | any | 104 / 104 | 48% | +4.24% | 1.86 | +0.66% | +21.8% | +6.7% | +1.7% | +1.2% | 4 |
- By stop: 12%: +0.97% avg, 86% of cells positive, 6% all-4-windows; 2ATR: +0.57% avg, 64% of cells positive, 3% all-4-windows; 3ATR: +0.85% avg, 75% of cells positive, 8% all-4-windows; 5%: +0.19% avg, 53% of cells positive, 0% all-4-windows; 8%: +0.28% avg, 53% of cells positive, 3% all-4-windows; none: +1.54% avg, 86% of cells positive, 33% all-4-windows
- By tgt: 10%: +0.28% avg, 67% of cells positive, 11% all-4-windows; 15%: +1.10% avg, 89% of cells positive, 6% all-4-windows; 5%: -0.22% avg, 37% of cells positive, 4% all-4-windows; none: +1.78% avg, 85% of cells positive, 15% all-4-windows
- By hold: 5: -0.34% avg, 47% of cells positive, 0% all-4-windows; 10: +0.90% avg, 79% of cells positive, 7% all-4-windows; 20: +1.65% avg, 82% of cells positive, 19% all-4-windows
- By vol: any: +0.97% avg, 79% of cells positive, 11% all-4-windows; rvol<1: -0.00% avg, 43% of cells positive, 0% all-4-windows; rvol>=2: +1.24% avg, 86% of cells positive, 15% all-4-windows

Plateau check around the Step-3 rule (stop none, target none, 10d, volume any):

| Cell | Trades / ind | Win rate | Expectancy | Profit factor | W1 | W2 | W3 | W4 | Windows + |
|---|---|---|---|---|---|---|---|---|---|
| BASE | 104 / 104 | 50% | +3.19% | 1.99 | +12.5% | +6.4% | +3.5% | +0.4% | 4 |
| stop -> 5% | 104 / 104 | 38% | +1.16% | 1.35 | +11.0% | +0.2% | +2.2% | -2.7% | 3 |
| tgt -> 5% | 104 / 104 | 64% | +0.58% | 1.25 | +3.8% | +1.6% | -0.5% | +0.4% | 3 |
| hold -> 5 | 104 / 104 | 49% | +0.41% | 1.15 | +5.5% | +2.8% | -0.7% | -0.4% | 2 |
| hold -> 20 | 104 / 104 | 52% | +5.29% | 2.26 | +22.1% | +6.6% | +2.3% | +7.8% | 4 |
- Neighbours positive: 4 of 4.

## S5-Q: grid (225 cells; 225 with >= 30 independent cases)

Cells with positive expectancy: 87%; positive in all 4 windows: 40%.

Top 8 cells by expectancy (>= 30 independent cases, positive in >= 3 windows):

| Stop | Target | Time exit | Volume | Trades / ind | Win rate | Expectancy | Profit factor | Alpha vs KSE | W1 | W2 | W3 | W4 | Windows + |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | none | 10d | rvol 1-2 | 222 / 169 | 61% | +6.68% | 2.91 | +3.60% | +3.5% | +1.4% | +11.9% | +8.2% | 4 |
| 3ATR | none | 10d | rvol 1-2 | 222 / 169 | 61% | +6.35% | 2.66 | +3.38% | +3.4% | +0.8% | +11.9% | +8.1% | 4 |
| 2ATR | none | 10d | rvol 1-2 | 222 / 169 | 57% | +5.85% | 2.44 | +3.06% | +1.5% | +1.3% | +10.4% | +7.7% | 4 |
| none | 100% | 10d | rvol 1-2 | 222 / 169 | 67% | +4.44% | 2.56 | +2.45% | +4.4% | +2.5% | +6.6% | +4.6% | 4 |
| 15% | none | 10d | rvol 1-2 | 222 / 169 | 55% | +4.33% | 1.94 | +1.68% | +0.5% | -0.0% | +9.9% | +3.7% | 3 |
| 3ATR | 100% | 10d | rvol 1-2 | 222 / 169 | 66% | +4.16% | 2.33 | +2.24% | +4.4% | +2.0% | +6.6% | +4.6% | 4 |
| 2ATR | 100% | 10d | rvol 1-2 | 222 / 169 | 63% | +3.59% | 2.06 | +1.87% | +2.3% | +2.4% | +5.1% | +4.1% | 4 |
| none | 75% | 10d | rvol 1-2 | 222 / 169 | 70% | +3.26% | 2.17 | +1.48% | +3.1% | +1.1% | +5.3% | +3.2% | 4 |
- By stop: 10%: +0.21% avg, 51% of cells positive, 2% all-4-windows; 15%: +0.87% avg, 93% of cells positive, 36% all-4-windows; 2ATR: +1.13% avg, 96% of cells positive, 49% all-4-windows; 3ATR: +1.31% avg, 98% of cells positive, 53% all-4-windows; none: +1.45% avg, 98% of cells positive, 58% all-4-windows
- By tgt: 100%: +1.25% avg, 87% of cells positive, 51% all-4-windows; 25%: +0.48% avg, 84% of cells positive, 53% all-4-windows; 50%: +0.81% avg, 91% of cells positive, 40% all-4-windows; 75%: +1.02% avg, 91% of cells positive, 44% all-4-windows; none: +1.40% avg, 82% of cells positive, 9% all-4-windows
- By hold: 3: +0.38% avg, 76% of cells positive, 13% all-4-windows; 5: +0.97% avg, 92% of cells positive, 48% all-4-windows; 10: +1.63% avg, 93% of cells positive, 57% all-4-windows
- By vol: any: +0.81% avg, 89% of cells positive, 48% all-4-windows; rvol 1-2: +1.68% avg, 97% of cells positive, 27% all-4-windows; rvol<1: +0.48% avg, 75% of cells positive, 44% all-4-windows

Plateau check around the Step-3 rule (stop none, target 50%, 5d, volume any):

| Cell | Trades / ind | Win rate | Expectancy | Profit factor | W1 | W2 | W3 | W4 | Windows + |
|---|---|---|---|---|---|---|---|---|---|
| BASE | 805 / 480 | 62% | +1.16% | 1.46 | +1.2% | +0.9% | +1.7% | +1.7% | 4 |
| stop -> 10% | 805 / 480 | 56% | +0.01% | 1.00 | -0.5% | -0.0% | +0.5% | +0.2% | 2 |
| tgt -> 25% | 805 / 480 | 72% | +0.77% | 1.46 | +1.1% | +0.5% | +0.7% | +1.5% | 4 |
| tgt -> 75% | 805 / 480 | 56% | +1.25% | 1.41 | +1.0% | +1.1% | +2.2% | +1.6% | 4 |
| hold -> 3 | 805 / 535 | 57% | +0.55% | 1.21 | -1.0% | +0.6% | +1.3% | +1.2% | 3 |
| hold -> 10 | 805 / 429 | 71% | +1.92% | 1.73 | +3.4% | +1.3% | +1.9% | +2.7% | 4 |
- Neighbours positive: 5 of 5.

## S2-A split: margin-eligible vs not, and by liquidity (10-day hold, no stop)

MTS eligibility = the symbol appears in any NCCPL MTS open-position file (2024-2026); applied to the whole period as a static label.

| Group | Trades / ind | Win rate | Expectancy | Profit factor | Alpha vs KSE | Median daily turnover (PKR m) | W1 | W2 | W3 | W4 |
|---|---|---|---|---|---|---|---|---|---|---|
| MTS-eligible | 92 / 92 | 55% | +3.91% | 2.77 | +0.31% | 59 | +8.3% | +6.1% | +4.1% | +4.8% |
| not MTS-eligible | 32 / 32 | 62% | +5.61% | 3.67 | +1.64% | 12 | +13.8% | +2.6% | +0.7% | +3.5% |
| High >50m | 58 / 58 | 53% | +3.11% | 2.20 | -0.45% | 199 | +7.6% | +2.9% | +4.1% | +5.9% |
| Low <10m (insufficient, <30) | 26 / 26 | 62% | +5.84% | 5.12 | +1.55% | 5 | +10.6% | +4.7% |  | -0.3% |
| Mid 10-50m | 40 / 40 | 60% | +5.18% | 3.47 | +1.68% | 25 | +10.3% | +7.4% | +0.7% | +2.6% |
| MTS-eligible · High >50m | 52 / 52 | 52% | +2.47% | 1.93 | -1.19% | 209 | +7.6% | +2.9% | +4.1% | +5.9% |
| MTS-eligible · Low <10m (insufficient, <30) | 10 / 10 | 60% | +5.66% | 6.68 | +1.44% | 7 | +6.5% | +7.2% |  |  |
| MTS-eligible · Mid 10-50m | 30 / 30 | 60% | +5.85% | 4.17 | +2.54% | 28 | +10.1% | +8.6% |  | -0.5% |
| not MTS-eligible · High >50m (insufficient, <30) | 6 / 6 | 67% | +8.74% | 5.44 | +5.90% | 83 |  |  |  | +5.9% |
| not MTS-eligible · Low <10m (insufficient, <30) | 16 / 16 | 62% | +5.96% | 4.54 | +1.62% | 4 | +13.9% | +3.0% |  | -0.3% |
| not MTS-eligible · Mid 10-50m (insufficient, <30) | 10 / 10 | 60% | +3.18% | 2.11 | -0.89% | 23 | +12.8% | +1.4% | +0.7% | +4.2% |

## S5-Q tail risk: disaster stops (target 50% retrace, 5-day time exit, all quiet drops)

| Disaster stop | Trades | Win rate | Expectancy | Profit factor | Worst trade | Worst 5 consecutive trades (sum) | W1 | W2 | W3 | W4 |
|---|---|---|---|---|---|---|---|---|---|---|
| none | 805 | 62% | +1.16% | 1.46 | -39.8% (HWQS 2025-07-25) | -88.3% | +1.2% | +0.9% | +1.7% | +1.7% |
| 10% | 805 | 56% | +0.01% | 1.00 | -27.4% (HWQS 2025-07-25) | -54.2% | -0.5% | -0.0% | +0.5% | +0.2% |
| 15% | 805 | 61% | +0.76% | 1.26 | -27.4% (HWQS 2025-07-25) | -64.0% | +0.4% | +0.6% | +1.4% | +1.2% |
| 2ATR | 805 | 62% | +0.96% | 1.35 | -35.8% (PASL 2024-07-12) | -69.6% | +0.6% | +0.8% | +1.3% | +1.7% |
| 3ATR | 805 | 62% | +1.09% | 1.41 | -53.6% (PASL 2024-07-12) | -97.2% | +1.3% | +0.6% | +1.7% | +1.7% |

## Monte Carlo drawdowns and position size

Method: trades grouped into calendar weeks (all trades entered that week added together, so same-week losses cluster), weeks resampled in 4-week blocks to keep streaks, 4,000 one-year paths. Position size f = fraction of equity per trade; concurrent trades each take f. Suggested size = largest f (0.5% steps) with the 95th-percentile one-year drawdown under 15%.

| Candidate (exit rule) | Trades per year | Max concurrent (observed) | Suggested size per trade | DD 5th / 50th / 95th pct at that size | Median 1-year return at that size |
|---|---|---|---|---|---|
| S2-A | 56 | 35 | 13.5% | 0.3% / 2.6% / 15.6% | +29.6% |
| S2-B | 22 | 10 | 20.0% | 0.5% / 2.7% / 11.3% | +15.8% |
| S2-C | 28 | 12 | 17.5% | 1.8% / 6.5% / 14.8% | +12.6% |
| S5-Q | 265 | 69 | 12.5% | 3.7% / 8.1% / 14.9% | +42.4% |
| S5-Q + 15% disaster stop | 265 | 69 | 7.0% | 2.1% / 4.7% / 14.7% | +14.7% |
| S5-Q + 3ATR disaster stop | 265 | 69 | 10.5% | 3.2% / 7.9% / 14.4% | +31.6% |

### Sizing correction: capital, not drawdown, is the binding limit
The table above sizes each trade independently, so it allows total exposure far above 100% when many trades overlap (S5-Q had up to 69 open at once). Capped so that the 95th-percentile number of open trades fits in 100% of capital:

| Candidate | Open trades (median / 95th pct) | Size per trade (100% / 95th-pct concurrency) | MC drawdown 5th / 50th / 95th | Median 1-year return |
|---|---|---|---|---|
| S2-A | 9 / 34 | 2.9% | 0.1% / 0.6% / 3.3% | +6.2% |
| S2-B | 3 / 7 | 14.1% | 0.4% / 1.8% / 8.1% | +10.7% |
| S2-C | 4 / 11 | 9.1% | 0.9% / 3.3% / 7.7% | +6.7% |
| S5-Q | 11 / 54 | 1.9% | 0.6% / 1.2% / 2.2% | +5.7% |

Suggested starting size (all 95th-pct drawdowns well under 15%): 2% per trade for S2-A and S5-Q, 5% for S2-B and S2-C, with a 100% total-exposure cap; final sizing is set in Step 7 once the rules share one portfolio.
