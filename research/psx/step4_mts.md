# Step 4 (reduced): S3 margin trading (MTS) study

MTS open positions (NCCPL), 2024-01-01 .. 2025-10-24, 93 MTS-eligible stocks, pre-holdout only. MTS share = mts_open_pct (MTS position as % of the stock's free float, as reported by NCCPL). Independent cases = one observation per stock every 20 sessions. Shock events (S6) skipped by your decision; the events list stays an informational tag only. data/manual/ not present, so the MPC study stays off.


### 1a. Crowding level: cross-sectional rank of MTS share (Q5 = most margin-financed)

| Group | Obs / independent | Fwd 20d vs KSE | Fwd 20d up | Max drawdown within 20d (mean) | P(drawdown <= -15%) | Note |
|---|---|---|---|---|---|---|
| Q1 low | 4715 / 248 | -2.21% | 54% | -6.9% | 10% |  |
| Q2 | 4714 / 245 | -0.46% | 59% | -6.4% | 7% |  |
| Q3 | 4715 / 241 | -0.91% | 57% | -6.9% | 8% |  |
| Q4 | 4714 / 243 | -1.08% | 58% | -7.2% | 11% |  |
| Q5 high | 4715 / 242 | +0.14% | 62% | -7.0% | 11% |  |

### 1b. Crowding build-up: 10-day change in MTS amount

| Group | Obs / independent | Fwd 20d vs KSE | Fwd 20d up | Max drawdown within 20d (mean) | P(drawdown <= -15%) | Note |
|---|---|---|---|---|---|---|
| MTS +50% in 10d | 3815 / 209 | -1.81% | 56% | -7.0% | 9% |  |
| MTS +15..50% | 3415 / 157 | -0.56% | 58% | -7.0% | 10% |  |
| flat (-30..+15%) | 12065 / 648 | -0.63% | 58% | -7.0% | 10% |  |
| MTS -30% or more | 4278 / 205 | -1.13% | 61% | -6.3% | 9% |  |

### 1c. Crowded rallies

| Group | Obs / independent | Fwd 20d vs KSE | Fwd 20d up | Max drawdown within 20d (mean) | P(drawdown <= -15%) | Note |
|---|---|---|---|---|---|---|
| Top-quintile MTS + price +15% in 10d | 465 / 21 | +0.98% | 57% | -7.9% | 12% | insufficient (n<30 independent) |
| Price +15% in 10d, MTS not top | 1079 / 44 | -3.06% | 49% | -9.4% | 19% |  |
| other | 22029 / 1154 | -0.84% | 59% | -6.8% | 9% |  |

### 2a. Stock-level unwinding after a fall

| Group | Obs / independent | Fwd 20d vs KSE | Fwd 20d up | Max drawdown within 20d (mean) | P(drawdown <= -15%) | Note |
|---|---|---|---|---|---|---|
| MTS -30% and price -10% in 10d (forced unwind) | 309 / 18 | +1.29% | 75% | -7.3% | 18% | insufficient (n<30 independent) |
| Price -10% in 10d, no unwind | 681 / 54 | -0.44% | 65% | -8.4% | 19% |  |
| other | 22583 / 1147 | -0.95% | 58% | -6.9% | 9% |  |

### 2b. Market-level MTS book (sum over stocks): 5-day change vs KSE forward

| MTS book 5d change | Days | Episodes | KSE +5d | KSE +20d | +20d up | Note |
|---|---|---|---|---|---|---|
| down > 5% (unwind) | 92 | 19 | +1.60% | +5.47% | 85% | insufficient (<30 episodes) |
| down 0..5% | 89 | 27 | +0.64% | +4.54% | 79% | insufficient (<30 episodes) |
| up 0..5% | 107 | 32 | +1.19% | +4.10% | 79% |  |
| up > 5% (build) | 156 | 22 | +0.93% | +3.92% | 76% | insufficient (<30 episodes) |

## 3. MTS as a filter on the 4 candidates (signals from Jan-2024 in MTS-eligible stocks)

| Candidate | MTS state at signal | Trades / independent | Win rate | Expectancy | Profit factor | W3 | W4 | Note |
|---|---|---|---|---|---|---|---|---|
| S2-A Bull + YoY >+25% | not MTS-eligible | 39 / 39 | 56% | +5.12% | 3.12 | +4.7% (4) | +3.1% (10) |  |
| S2-A Bull + YoY >+25% | MTS top 40% (crowded) | 16 / 16 | 56% | +2.22% | 1.96 | +1.1% (3) | +10.1% (4) | insufficient (n<30 independent) |
| S2-A Bull + YoY >+25% | MTS bottom 60% | 20 / 20 | 35% | +0.58% | 1.22 |  | +2.4% (6) | insufficient (n<30 independent) |
| S2-A Bull + YoY >+25% | MTS building (+15% in 10d) | 17 / 17 | 35% | +0.56% | 1.15 | -1.2% (2) | +8.1% (3) | insufficient (n<30 independent) |
| S2-A Bull + YoY >+25% | MTS unwinding (-30% in 10d) | 10 / 10 | 50% | +1.99% | 2.44 | +5.5% (1) | +0.9% (2) | insufficient (n<30 independent) |
| S2-B Follower + YoY >+25% | not MTS-eligible | 3 / 3 | 33% | +3.80% | 2.25 |  | -2.5% (1) | insufficient (n<30 independent) |
| S2-B Follower + YoY >+25% | MTS top 40% (crowded) | 18 / 17 | 78% | +4.73% | 6.30 | +5.7% (2) | +8.3% (5) | insufficient (n<30 independent) |
| S2-B Follower + YoY >+25% | MTS bottom 60% | 5 / 5 | 80% | +2.28% | 2.49 |  | +6.3% (3) | insufficient (n<30 independent) |
| S2-B Follower + YoY >+25% | MTS building (+15% in 10d) | 8 / 8 | 50% | +4.68% | 2.97 | +8.7% (1) | +7.9% (3) | insufficient (n<30 independent) |
| S2-B Follower + YoY >+25% | MTS unwinding (-30% in 10d) | 4 / 4 | 100% | +5.25% | inf |  | +14.7% (1) | insufficient (n<30 independent) |
| S2-C QoQ turn to profit | not MTS-eligible | 39 / 39 | 46% | +3.72% | 1.89 | +3.6% (15) | +0.1% (14) |  |
| S2-C QoQ turn to profit | MTS top 40% (crowded) | 8 / 8 | 50% | +2.77% | 1.75 | +9.2% (3) |  | insufficient (n<30 independent) |
| S2-C QoQ turn to profit | MTS bottom 60% | 9 / 9 | 44% | +1.77% | 2.25 | -0.1% (5) | +4.3% (1) | insufficient (n<30 independent) |
| S2-C QoQ turn to profit | MTS building (+15% in 10d) | 3 / 3 | 67% | +4.61% | 14.74 |  | +4.3% (1) | insufficient (n<30 independent) |
| S2-C QoQ turn to profit | MTS unwinding (-30% in 10d) | 1 / 1 | 0% | -6.29% | 0.00 |  |  | insufficient (n<30 independent) |
| S5-Q quiet drop | not MTS-eligible | 603 / 334 | 64% | +1.34% | 1.50 | +1.6% (192) | +1.6% (149) |  |
| S5-Q quiet drop | MTS top 40% (crowded) | 24 / 19 | 58% | +0.77% | 1.54 | +0.4% (9) |  | insufficient (n<30 independent) |
| S5-Q quiet drop | MTS bottom 60% | 40 / 31 | 68% | +2.32% | 3.90 | +3.7% (14) | +4.9% (3) |  |
| S5-Q quiet drop | MTS building (+15% in 10d) | 25 / 18 | 64% | +1.87% | 3.08 | +1.1% (5) | +9.6% (1) | insufficient (n<30 independent) |
| S5-Q quiet drop | MTS unwinding (-30% in 10d) | 15 / 10 | 60% | +1.93% | 2.68 | +3.8% (8) |  | insufficient (n<30 independent) |
