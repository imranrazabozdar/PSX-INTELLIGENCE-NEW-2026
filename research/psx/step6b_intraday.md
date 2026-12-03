# Step 6b: addendum parts not covered in Step 6 (intraday, rollover, VWAP, do-not-trade list)

The addendum file research/psx/PSX_addendum_volume_patterns.md was not found in the repository on any branch; the four parts were run as listed in your message. Acceptance rules as Step 6 (permutation p, random-entry placebo, BH FDR 10% over all tests here, >= 30 independent in group, same sign in >= 3 windows; m5 data starts 2024-06-20 so A and C tests only have W2 (partial), W3, W4 and need 3 of 3).
Futures calendar: PSX deliverable futures rules - expiry = last Friday of the month, or the preceding trading day if it is a holiday; settlement (physical delivery) = expiry + 1 trading day; the new contract opens before the old one closes (rollover). Rule verified from PSX's derivatives product page; individual dates derived from the trading calendar (results/psx/psx_futures_expiry_calendar.csv), so holiday shifts are exact only where our price data has the holiday.

Intraday coverage: 216 stocks, 2024-06-20 .. 2026-12-02.

## Tests: 93; BH-significant: 0; PASS all checks: 0

| Rule | Version | Pattern | In group (ind) | Mean in | Mean rest | Delta | p | BH-adj p | Placebo delta | Windows same sign | PASS |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S2-A | impr | B: signal on expiry day (last Friday) | 11 (11) | +23.17% | +7.24% | +15.93% | 0.004 | 0.124 | -1.52% | 0/0 |  |
| S2-A | impr | B: entry on settlement day (expiry + 1) | 11 (11) | +23.17% | +7.24% | +15.93% | 0.004 | 0.124 | -0.49% | 0/0 |  |
| S5-Q | impr | D3: gap up >= 3% at entry | 13 (10) | +19.86% | +3.41% | +16.45% | 0.003 | 0.124 | -0.85% | 1/1 |  |
| S2-A | orig | B: signal on expiry day (last Friday) | 11 (11) | +12.00% | +2.92% | +9.08% | 0.011 | 0.139 | +1.20% | 0/0 |  |
| S2-A | orig | B: entry on settlement day (expiry + 1) | 11 (11) | +12.00% | +2.92% | +9.08% | 0.012 | 0.139 | +1.07% | 0/0 |  |
| S2-B | orig | B: signal in rollover week (5 sessions to expiry) | 26 (25) | +0.10% | +5.47% | -5.37% | 0.010 | 0.139 | +1.93% | 0/0 |  |
| S5-Q | orig | D3: gap up >= 3% at entry | 72 (45) | -0.95% | +1.59% | -2.54% | 0.009 | 0.139 | -2.39% | 4/4 |  |
| S2-B | impr | B: signal in rollover week (5 sessions to expiry) | 26 (25) | -0.08% | +9.05% | -9.13% | 0.006 | 0.139 | +0.97% | 0/0 |  |
| S5-Q | impr | C: heavy last hour (>=30%) + close in bottom 20% | 27 (23) | +13.69% | +4.29% | +9.40% | 0.014 | 0.150 | +2.23% | 2/2 |  |
| S5-Q | orig | D6: illiquid lock-prone cluster C0 | 44 (18) | -1.29% | +1.51% | -2.80% | 0.018 | 0.167 | +1.25% | 2/2 |  |
| S2-A | orig | A: enter at 10:00 (open+30m) instead of the open | 45 (45) | +0.48% | +0.00% | +0.48% | 0.027 | 0.213 | +0.06% | 2/2 |  |
| S2-A | impr | A: enter at 10:00 (open+30m) instead of the open | 45 (44) | +0.52% | +0.00% | +0.52% | 0.025 | 0.213 | +0.05% | 2/2 |  |
| S2-C | impr | D-any: any of D1..D6 | 24 (24) | +9.68% | +2.20% | +7.48% | 0.156 | 0.638 | +0.55% | 2/2 |  |
| S5-Q | impr | D-any: any of D1..D6 | 146 (114) | +5.42% | +2.20% | +3.22% | 0.278 | 0.638 | -0.86% | 4/4 |  |
| S2-C | orig | D-any: any of D1..D6 | 24 (24) | +4.89% | +1.79% | +3.10% | 0.391 | 0.721 | -0.37% | 1/2 |  |
| S2-C-G | impr | D-any: any of D1..D6 | 21 (21) | +10.52% | +5.58% | +4.94% | 0.461 | 0.794 | -0.16% | 1/1 |  |
| S2-B | impr | D-any: any of D1..D6 | 25 (25) | +6.14% | +3.75% | +2.39% | 0.516 | 0.862 | +2.13% | 0/1 |  |
| S5-Q | orig | D-any: any of D1..D6 | 456 (298) | +1.22% | +1.54% | -0.32% | 0.600 | 0.883 | -0.20% | 3/4 |  |
| S2-A | orig | D-any: any of D1..D6 | 57 (57) | +4.08% | +3.69% | +0.39% | 0.856 | 0.966 | -0.11% | 0/3 |  |
| S2-B | orig | D-any: any of D1..D6 | 25 (25) | +3.28% | +2.74% | +0.54% | 0.818 | 0.966 | +0.60% | 0/1 |  |
| S2-C-G | orig | D-any: any of D1..D6 | 21 (21) | +5.05% | +4.24% | +0.80% | 0.856 | 0.966 | -0.08% | 1/1 |  |
| S2-A | impr | D-any: any of D1..D6 | 57 (56) | +9.14% | +8.76% | +0.37% | 0.915 | 0.966 | +0.65% | 1/3 |  |

(Shown: raw p < 0.05, PASS, and the combined do-not-trade flag. All 93 tests in results/psx/step6b_tests.csv. For entry-timing rows, Delta = mean return change from entering at that time instead of the open; Mean rest = 0 by construction.)
