# Bear-market stress check: Nov-2021 .. Dec-2022 (frozen rules, both versions)

In-sample for training; the only bear-ish stretch available. Regime = frozen definition (no event leg), causal. Sizes per PREREGISTERED_RULES.md, 100% exposure cap, one position per stock.

KSE-100 45072 -> 40420 (-10.3%), max drawdown 15.7%.

Regime days: NA 199, Correction 39, Neutral 32, Stress 1. 'NA' = MA200 not yet available (data starts Sep-2021).
S2-B cannot be tested here: the rolling FOLLOWER labels start Jan-2023 (need 250 days of history).

## Regime gate: S2-A signals

Board-meeting signals with YoY EPS > +25% and turnover >= PKR 10m in the period: see S2-C/S2-A counts below. S2-A fired on 0 signals; YoY >+25% announcements by regime at signal: 

- Correction: 34, NA: 103, Neutral: 17

## Results by rule and version

| Rule | Version | Trades | Win rate | Expectancy | Profit factor | Alpha vs KSE | Worst trade | Worst 5 in a row | MC DD 5/50/95 at rule size |
|---|---|---|---|---|---|---|---|---|---|
| S2-A | orig | 0 | | | | | | | |
| S2-B | orig | 0 | | | | | | | |
| S2-C | orig | 8 | 12% | -6.70% | 0.00 | -4.38% | -16.9% | -48.9% | 1.3% / 3.3% / 5.6% |
| S5-Q | orig | 9 | 56% | -0.21% | 0.88 | -0.03% | -7.8% | -16.1% | 0.3% / 0.5% / 1.0% |
| S2-A | impr | 0 | | | | | | | |
| S2-B | impr | 0 | | | | | | | |
| S2-C | impr | 8 | 0% | -9.74% | 0.00 | -6.70% | -22.0% | -67.2% | 1.7% / 4.4% / 7.4% |
| S5-Q | impr | 5 | 60% | +1.28% | 1.31 | +1.18% | -15.3% | 6.4% | nan% / nan% / nan% |

## S5-Q when drops did not bounce

- orig: 1 of 9 trades lost more than 5% (mean -7.8%); 0 exits trapped by a lower lock. Worst months: 2022-10 -2.1% (6), 2022-11 +3.7% (3)
  By regime at signal: Neutral -0.21% (9)
- impr: 2 of 5 trades lost more than 5% (mean -10.5%); 0 exits trapped by a lower lock. Worst months: 2022-10 +0.1% (3), 2022-11 +3.0% (2)
  By regime at signal: Neutral +1.28% (5)

## Combined portfolio (all rules, sizes 2%/5%, 100% cap): realized-equity drawdown

| Version | Trades taken / signals | Return over period | Max drawdown (realized) | KSE-100 same period |
|---|---|---|---|---|
| orig | 15 / 17 | -2.7% | 2.8% | -10.3% |
  - orig S5-Q MC 95th-pct DD at 2.0%/trade: 1.0%
  - orig S5-Q MC 95th-pct DD at 1.5%/trade: 0.8%
  - orig S5-Q MC 95th-pct DD at 1.0%/trade: 0.5%
| impr | 12 / 13 | -4.0% | 4.0% | -10.3% |
  - impr S5-Q MC 95th-pct DD at 2.0%/trade: nan%
  - impr S5-Q MC 95th-pct DD at 1.5%/trade: nan%
  - impr S5-Q MC 95th-pct DD at 1.0%/trade: nan%

## Sensitivity A: NA regime days filled with an MA50-only proxy (Bull not possible, so S2-A still cannot fire)

Regime days with proxy: Neutral 136, Correction 129, Stress 6

| Run | Rule | Version | Trades | Win rate | Expectancy | Profit factor | Alpha vs KSE | Worst trade | Worst 5 in a row | MC DD 95th at rule size | MC DD 95th at 1% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A: proxy-filled gate | S2-A | orig | 0 |||||||||
| A: proxy-filled gate | S2-C | orig | 8 | 12% | -6.70% | 0.00 | -4.38% | -16.9% | -48.9% | 5.6% | 1.1% |
| A: proxy-filled gate | S5-Q | orig | 57 | 56% | -0.71% | 0.78 | -0.47% | -17.5% | -54.0% | 3.1% | 1.5% |
| A: proxy-filled gate | S2-A | impr | 0 |||||||||
| A: proxy-filled gate | S2-C | impr | 8 | 0% | -9.74% | 0.00 | -6.70% | -22.0% | -67.2% | 7.4% | 1.5% |
| A: proxy-filled gate | S5-Q | impr | 26 | 50% | -0.88% | 0.80 | -1.54% | -15.4% | -37.3% | 2.0% | 1.0% |
| B: no gate (regime ignored) | S2-A | orig | 48 | 19% | -3.74% | 0.19 | -1.44% | -20.6% | -45.9% | 8.7% | 4.4% |
| B: no gate (regime ignored) | S2-C | orig | 8 | 12% | -6.70% | 0.00 | -4.38% | -16.9% | -48.9% | 5.6% | 1.1% |
| B: no gate (regime ignored) | S5-Q | orig | 323 | 64% | +1.04% | 1.50 | +0.79% | -27.8% | -61.8% | 3.9% | 2.0% |
| B: no gate (regime ignored) | portfolio | orig | 253 | | | | | | max realized DD 6.5% | return -3.7% | |
| B: no gate (regime ignored) | S2-A | impr | 48 | 17% | -5.96% | 0.10 | -3.18% | -17.9% | -70.2% | 11.1% | 5.7% |
| B: no gate (regime ignored) | S2-C | impr | 8 | 0% | -9.74% | 0.00 | -6.70% | -22.0% | -67.2% | 7.4% | 1.5% |
| B: no gate (regime ignored) | S5-Q | impr | 149 | 52% | +0.87% | 1.27 | +0.34% | -20.2% | -62.8% | 5.8% | 2.9% |
| B: no gate (regime ignored) | portfolio | impr | 155 | | | | | | max realized DD 10.3% | return -7.0% | |
