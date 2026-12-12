# Step 6: pattern mining + addendum on the 4 frozen candidates

Trades = frozen rules (PREREGISTERED_RULES.md), both versions, signals 2021-11-01 .. 2025-10-27 (pre-holdout). Each pattern splits a candidate's trades into 'in group' vs 'rest'. Delta = mean net return in group minus rest. p = two-sided permutation test (2,000 shuffles). Placebo delta = the same split on 2,500 random-entry trades in the same stocks with the same exit rule. BH = Benjamini-Hochberg at FDR 10% across all tests in this file. A pattern PASSES only if: BH-significant, >= 30 independent cases in the group, same-sign delta in >= 3 of the 4 OOS windows (windows with >= 5 trades on both sides), and the placebo delta is not as large with the same sign (|placebo| < |delta|/2 or opposite sign).
The addendum file itself was not available in this session; its topics were taken from your message (volume confirmation, failure conditions, calendar and rollover, absorption/distribution, sector and stock playbooks).

## Stock profiles and clusters (built once, pre-holdout)

230 stocks; features: annualised volatility, beta and correlation to KSE-100, log median turnover, lag-1 autocorrelation, frequency of locked days. k-means (k=5) on standardised features. Saved to results/psx/stock_profiles.csv.

| Cluster | Stocks | Median vol | Median beta | Median corr | Median turnover (PKR m) |
|---|---|---|---|---|---|
| C0 (high lockfreq, low logto) | 38 | 83% | 0.49 | 0.12 | 0.0 |
| C1 (low beta, low corr) | 23 | 63% | 0.54 | 0.16 | 0.2 |
| C2 (low vol, low lockfreq) | 74 | 38% | 0.96 | 0.47 | 8.1 |
| C3 (high vol, low logto) | 35 | 77% | 1.11 | 0.27 | 0.2 |
| C4 (high beta, high corr) | 60 | 46% | 1.44 | 0.55 | 35.9 |

## Pattern tests: 116 tests, 1 BH-significant, 0 pass all checks

| Rule | Version | Pattern | In group (ind) | Mean in | Mean rest | Delta | p | BH-adj p | Placebo delta | Windows same sign | PASS |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S5-Q | orig | Failure: gap down <= -3% at entry | 66 (46) | +5.44% | +0.90% | +4.54% | 0.000 | 0.058 | +5.09% | 4/4 |  |
| S2-A | orig | Sector: COMMERCIAL BANKS | 26 (26) | -1.66% | +5.84% | -7.50% | 0.002 | 0.116 | +0.37% | 2/2 |  |
| S5-Q | orig | Absorption: close in top 20% of day range | 23 (6) | -3.51% | +1.50% | -5.01% | 0.003 | 0.135 | +0.25% | 1/2 |  |
| S5-Q | orig | Calendar: Dec-Jan | 84 (63) | -0.77% | +1.62% | -2.39% | 0.005 | 0.145 | -0.43% | 2/2 |  |
| S2-C | orig | Cluster: C2 (low vol, low lockfreq) | 17 (17) | -4.19% | +5.18% | -9.36% | 0.012 | 0.174 | -0.21% | 2/2 |  |
| S5-Q | orig | Failure: gap up >= 3% at entry | 72 (45) | -0.95% | +1.59% | -2.54% | 0.010 | 0.174 | -2.42% | 4/4 |  |
| S5-Q | orig | Sector: TECHNOLOGY & COMMUNICATION | 115 (70) | +3.08% | +0.98% | +2.10% | 0.010 | 0.174 | -0.41% | 3/4 |  |
| S5-Q | impr | Failure: gap up >= 3% at entry | 13 (10) | +19.86% | +3.41% | +16.45% | 0.007 | 0.174 | -1.16% | 1/1 |  |
| S2-A | impr | Calendar: entry Monday | 17 (17) | +18.00% | +7.15% | +10.85% | 0.015 | 0.200 | -0.54% | 2/2 |  |
| S2-A | orig | Calendar: entry Monday | 17 (17) | +9.92% | +2.69% | +7.23% | 0.019 | 0.220 | -0.58% | 2/2 |  |
| S5-Q | orig | Cluster: C0 (high lockfreq, low logto) | 44 (18) | -1.29% | +1.51% | -2.80% | 0.021 | 0.227 | +1.10% | 2/2 |  |
| S5-Q | orig | Sector: INV. BANKS / INV. COS. / SECURITIES COS. | 86 (41) | -0.33% | +1.56% | -1.89% | 0.034 | 0.326 | +0.36% | 3/4 |  |
| S5-Q | orig | Cluster: C1 (low beta, low corr) | 51 (25) | +3.65% | +1.15% | +2.50% | 0.036 | 0.326 | +0.53% | 1/3 |  |
| S5-Q | orig | Calendar: entry Friday | 139 (73) | +0.17% | +1.62% | -1.45% | 0.044 | 0.337 | -0.29% | 3/4 |  |
| S2-A | impr | Sector: COMMERCIAL BANKS | 26 (26) | +3.27% | +10.95% | -7.68% | 0.042 | 0.337 | +0.59% | 2/2 |  |
| S2-C | impr | Cluster: C2 (low vol, low lockfreq) | 17 (17) | -3.39% | +7.48% | -10.87% | 0.046 | 0.337 | -0.80% | 2/2 |  |

(Only tests with raw p < 0.05 or PASS are shown; all 116 are in results/psx/step6_pattern_tests.csv.)
