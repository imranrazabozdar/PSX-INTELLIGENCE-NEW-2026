# Rotation study: small stocks on KSE down days vs large caps in Bull markets

Universe: 532 PSX symbols with SCS price history (2022-01-01 .. 2026-12-01); delisted companies are missing (survivorship bias: results flatter small stocks). Tiers by previous-120-session median turnover, recomputed monthly: Large = top 50, Mid = 51-150, Small = the rest. Event days (ex-dates, moves beyond the circuit band or +-30%) and the 5 sessions after are excluded.

## 1. Who are the day's top 15 gainers?

| Day type | Days | Small share of top 15 | Large share | Top-15 gainers locked at upper circuit | Top-15 with volume < 100k shares | Small tier mean return | Large tier mean return | Small minus Large |
|---|---|---|---|---|---|---|---|---|
| KSE down <= -1% | 145 | 91% | 1% | 9% | 70% | -1.32% | -2.46% | +1.14% |
| KSE down 0..-1% | 397 | 85% | 3% | 11% | 62% | -0.18% | -0.57% | +0.40% |
| KSE up 0..+1% | 481 | 81% | 4% | 12% | 58% | +0.35% | +0.59% | -0.24% |
| KSE up >= +1% | 191 | 74% | 7% | 10% | 49% | +1.05% | +2.20% | -1.14% |
| Bull regime (any day) | 337 | 82% | 3% | 12% | 50% | +0.32% | +0.38% | -0.05% |
| Correction/Stress regime | 375 | 83% | 4% | 10% | 61% | -0.06% | -0.07% | +0.01% |
- Base rate: share of stock-days by tier = {'Large': 13.0, 'Mid': 25.0, 'Small': 63.0}. Small stocks dominate any top-gainer list simply because there are more of them and they move more.

## 2. Discovery on half A (stocks split by size tercile x sector)

66 rule variants. Excess = net return minus the matched benchmark (same day, same tier, same liquidity quintile, entered the same way). Wilcoxon on independent cases; Mann-Whitney vs the matched pool; BH at FDR 10% across all variants. Hansen SPA over the whole family (stationary bootstrap, mean block 10 days, 1,000 draws): p = 0.890; best rule by SPA t-stat: 'BULL-tier: regime Bull, all Large stocks (any day), hold 10d' (fundamental proxy).

| Rule | Fundamentals | Trades / ind | Win rate | Net expectancy | Excess vs matched | vs EW universe | vs KSE | Wilcoxon p (BH adj) | MW p (BH adj) | Trapped exits | Median signal-day volume | Discovered? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DOWN: KSE <= -1.0%, Small, day +5%, hold 10d | no fundamental filter | 1135 / 951 | 40% | +0.75% | -0.69% | -0.16% | -0.92% | 0.000 (0.000) | 0.000 (0.000) | 16 | 22,158 |  |
| DOWN: KSE <= -1.0%, Small, day +5%, hold 5d | no fundamental filter | 1135 / 1019 | 39% | -0.68% | -0.57% | -0.34% | -1.29% | 0.000 (0.001) | 0.000 (0.000) | 14 | 22,158 |  |
| DOWN: KSE <= -1.5%, Small, day +5%, hold 10d | no fundamental filter | 511 / 459 | 41% | +0.82% | -1.79% | -1.23% | -1.80% | 0.000 (0.001) | 0.000 (0.004) | 5 | 22,000 |  |
| BULL-tier: regime Bull, all Large stocks (any day), hold 5d | no fundamental filter | 8307 / 1685 | 38% | -0.72% | -0.10% | -0.26% | -1.56% | 0.000 (0.002) | nan (nan) | 0 | 4,933,716 |  |
| DOWN: KSE <= -1.5%, Small, day +5%, hold 5d | no fundamental filter | 511 / 479 | 41% | -0.62% | -1.42% | -1.21% | -2.15% | 0.000 (0.003) | 0.001 (0.004) | 5 | 22,000 |  |
| DOWN: KSE <= -1.0%, Small, day +5%, hold 3d | no fundamental filter | 1136 / 1058 | 40% | -1.04% | -0.56% | -0.50% | -1.74% | 0.000 (0.005) | 0.000 (0.001) | 17 | 22,337 |  |
| BULL: regime Bull, KSE up day, Large, day +3%, hold 10d | no fundamental filter | 613 / 362 | 44% | -0.10% | -0.49% | -1.60% | -2.44% | 0.001 (0.005) | 0.113 (0.240) | 0 | 8,441,208 |  |
| DOWN: KSE <= -1.0%, Small, day +7.5%, hold 10d | no fundamental filter | 605 / 501 | 41% | +2.06% | +0.32% | +0.82% | +0.12% | 0.001 (0.006) | 0.000 (0.004) | 3 | 54,890 | **yes** |
| BULL: regime Bull, KSE up day, Large, day +3%, hold 5d | no fundamental filter | 613 / 437 | 38% | -0.83% | -0.43% | -0.87% | -1.97% | 0.001 (0.006) | 0.124 (0.240) | 0 | 8,441,208 |  |
| BULL: regime Bull, KSE up day, Large, day +5%, hold 10d | no fundamental filter | 270 / 192 | 44% | +0.09% | -0.72% | -1.96% | -2.57% | 0.002 (0.012) | 0.520 (0.623) | 0 | 10,551,613 |  |
| DOWN: KSE <= -1.5%, Small, day +5%, hold 3d | no fundamental filter | 512 / 487 | 43% | -1.01% | -1.24% | -1.25% | -2.53% | 0.003 (0.015) | 0.002 (0.009) | 9 | 22,079 |  |
| DOWN: KSE <= -1.0%, Small, day upper lock, hold 1d | no fundamental filter | 65 / 65 | 17% | -3.19% | -1.91% | -1.58% | -2.74% | 0.009 (0.045) | 0.018 (0.070) | 3 | 1,500 |  |
| BULL: regime Bull, KSE up day, Large, day +5%, hold 20d | no fundamental filter | 270 / 168 | 48% | +2.15% | -0.13% | -2.32% | -2.30% | 0.013 (0.059) | 0.866 (0.916) | 0 | 10,551,613 |  |
| DOWN: KSE <= -1.0%, Small, day +7.5%, hold 5d | no fundamental filter | 605 / 539 | 42% | -0.07% | -0.07% | +0.18% | -0.76% | 0.017 (0.071) | 0.002 (0.009) | 6 | 54,890 |  |
| BULL-tier: regime Bull, all Large stocks (any day), hold 10d | no fundamental filter | 8307 / 972 | 47% | +0.15% | -0.18% | -0.63% | -1.89% | 0.021 (0.073) | nan (nan) | 0 | 4,933,716 |  |
| DOWN: KSE <= -1.5%, Small, day upper lock, hold 10d | no fundamental filter | 28 / 28 | 25% | -5.68% | -7.74% | -6.56% | -7.32% | 0.019 (0.073) | 0.001 (0.009) | 0 | 5,485 |  |
| BULL: regime Bull, KSE up day, Large, day +5%, hold 5d | no fundamental filter | 270 / 215 | 39% | -0.61% | -0.39% | -0.90% | -1.90% | 0.020 (0.073) | 0.327 (0.473) | 0 | 10,551,613 |  |
| BULL: regime Bull, KSE up day, Large, day +3%, hold 20d | no fundamental filter | 613 / 291 | 48% | +1.93% | +0.07% | -1.88% | -2.25% | 0.024 (0.078) | 0.521 (0.623) | 0 | 8,441,208 | **yes** |
| DOWN: KSE <= -1.5%, Small, day +5%, hold 1d | no fundamental filter | 512 / 500 | 33% | -1.65% | -0.46% | -0.39% | -1.66% | 0.033 (0.101) | 0.126 (0.240) | 8 | 22,079 |  |
| DOWN: KSE <= -1.0%, Small, day +5%, hold 1d | no fundamental filter | 1136 / 1100 | 31% | -1.66% | -0.31% | -0.24% | -1.51% | 0.035 (0.103) | 0.233 (0.376) | 11 | 22,337 |  |
| DOWN: KSE <= -1.5%, Small, day +5%, hold 3d | fundamental proxy | 63 / 62 | 41% | -1.64% | -2.27% | -2.03% | -3.14% | 0.048 (0.126) | 0.081 (0.212) | 1 | 68,206 |  |
| DOWN: KSE <= -1.5%, Small, day +7.5%, hold 1d | no fundamental filter | 282 / 276 | 30% | -1.98% | -0.73% | -0.70% | -2.04% | 0.048 (0.126) | 0.125 (0.240) | 1 | 47,024 |  |
| BULL: regime Bull, KSE up day, Large, day +5%, hold 20d | fundamental proxy | 133 / 77 | 46% | +2.80% | +0.72% | -1.28% | -1.73% | 0.057 (0.140) | 0.772 (0.884) | 0 | 8,039,216 |  |
| DOWN: KSE <= -1.0%, Small, day +7.5%, hold 1d | no fundamental filter | 606 / 585 | 31% | -1.94% | -0.50% | -0.49% | -1.81% | 0.058 (0.140) | 0.126 (0.240) | 1 | 56,594 |  |
| DOWN: KSE <= -1.0%, Small, day +7.5%, hold 3d | no fundamental filter | 606 / 562 | 42% | -0.84% | -0.32% | -0.37% | -1.72% | 0.065 (0.151) | 0.005 (0.027) | 3 | 56,594 |  |
| BULL-tier: regime Bull, all Large stocks (any day), hold 20d | no fundamental filter | 8307 / 572 | 52% | +1.82% | -0.28% | -1.10% | -2.24% | 0.072 (0.161) | nan (nan) | 0 | 4,933,716 |  |
| DOWN: KSE <= -1.0%, Small, day upper lock, hold 10d | no fundamental filter | 65 / 64 | 38% | -2.00% | -2.86% | -1.80% | -2.66% | 0.079 (0.169) | 0.015 (0.062) | 3 | 1,500 |  |
| DOWN: KSE <= -1.5%, Small, day +5%, hold 1d | fundamental proxy | 63 / 62 | 24% | -1.05% | -0.12% | +0.02% | -1.23% | 0.084 (0.174) | 0.131 (0.240) | 0 | 68,206 |  |
| DOWN: KSE <= -1.5%, Small, day upper lock, hold 5d | no fundamental filter | 28 / 28 | 39% | -3.65% | -3.98% | -3.94% | -4.65% | 0.096 (0.193) | 0.043 (0.158) | 2 | 5,485 |  |
| DOWN: KSE <= -1.5%, Small, day +7.5%, hold 5d | no fundamental filter | 281 / 264 | 44% | +0.12% | -0.77% | -0.64% | -1.58% | 0.101 (0.196) | 0.060 (0.185) | 3 | 46,957 |  |
| DOWN: KSE <= -1.5%, Small, day +7.5%, hold 1d | fundamental proxy | 31 / 31 | 19% | -0.89% | -0.13% | -0.03% | -1.33% | 0.122 (0.227) | 0.149 (0.257) | 0 | 133,352 |  |
| DOWN: KSE <= -1.5%, Small, day +7.5%, hold 3d | no fundamental filter | 282 / 268 | 46% | -0.90% | -1.07% | -1.31% | -2.76% | 0.141 (0.255) | 0.079 (0.212) | 0 | 47,024 |  |
| DOWN: KSE <= -1.5%, Small, day +7.5%, hold 10d | no fundamental filter | 281 / 250 | 46% | +2.98% | +0.13% | +0.52% | -0.01% | 0.153 (0.263) | 0.358 (0.500) | 2 | 46,957 |  |
| BULL: regime Bull, KSE up day, Large, day +5%, hold 10d | fundamental proxy | 133 / 89 | 47% | +0.68% | -0.17% | -1.27% | -2.14% | 0.154 (0.263) | 0.445 (0.557) | 0 | 8,039,216 |  |
| DOWN: KSE <= -1.0%, Small, day +5%, hold 1d | fundamental proxy | 137 / 132 | 28% | -1.32% | -0.06% | +0.05% | -1.21% | 0.205 (0.330) | 0.303 (0.464) | 0 | 68,206 |  |
| DOWN: KSE <= -1.5%, Small, day upper lock, hold 1d | no fundamental filter | 28 / 28 | 25% | -2.81% | -1.69% | -1.41% | -2.67% | 0.202 (0.330) | 0.272 (0.428) | 2 | 5,485 |  |
| DOWN: KSE <= -1.5%, Small, day +5%, hold 5d | fundamental proxy | 63 / 62 | 43% | +0.26% | -0.65% | -0.26% | -1.15% | 0.216 (0.338) | 0.393 (0.514) | 0 | 68,206 |  |
| DOWN: KSE <= -1.0%, Small, day +5%, hold 10d | fundamental proxy | 137 / 120 | 40% | +7.26% | +6.08% | +6.55% | +5.65% | 0.238 (0.363) | 0.079 (0.212) | 1 | 68,206 |  |
| BULL: regime Bull, KSE up day, Large, day +3%, hold 5d | fundamental proxy | 290 / 192 | 40% | -0.59% | -0.19% | -0.67% | -1.79% | 0.278 (0.406) | 0.811 (0.892) | 0 | 6,774,433 |  |
| DOWN: KSE <= -1.5%, Small, day +5%, hold 10d | fundamental proxy | 63 / 61 | 38% | +5.33% | +2.80% | +3.50% | +2.69% | 0.283 (0.406) | 0.097 (0.240) | 0 | 68,206 |  |
| DOWN: KSE <= -1.0%, Small, day +5%, hold 3d | fundamental proxy | 137 / 129 | 43% | -0.46% | -0.12% | +0.04% | -1.19% | 0.290 (0.406) | 0.426 (0.544) | 1 | 68,206 |  |
| DOWN: KSE <= -1.0%, Small, day upper lock, hold 5d | no fundamental filter | 65 / 64 | 40% | -1.86% | -1.16% | -0.89% | -1.82% | 0.294 (0.406) | 0.103 (0.240) | 5 | 1,500 |  |
| DOWN: KSE <= -1.0%, Small, day +7.5%, hold 1d | fundamental proxy | 74 / 71 | 27% | -1.41% | -0.13% | -0.07% | -1.36% | 0.333 (0.449) | 0.325 (0.473) | 0 | 154,787 |  |
| DOWN: KSE <= -1.5%, Small, day upper lock, hold 3d | no fundamental filter | 28 / 28 | 39% | -2.57% | -2.42% | -2.49% | -3.72% | 0.374 (0.494) | 0.056 (0.181) | 0 | 5,485 |  |
| DOWN: KSE <= -1.0%, Small, day +5%, hold 5d | fundamental proxy | 137 / 123 | 46% | +1.38% | +1.51% | +1.75% | +0.73% | 0.427 (0.538) | 0.896 (0.920) | 0 | 68,206 |  |
| DOWN: KSE <= -1.5%, Small, day +7.5%, hold 3d | fundamental proxy | 31 / 31 | 45% | -0.24% | -1.06% | -1.20% | -2.44% | 0.422 (0.538) | 0.381 (0.511) | 0 | 133,352 |  |
| DOWN: KSE <= -1.0%, Small, day +7.5%, hold 10d | fundamental proxy | 74 / 65 | 43% | +12.34% | +10.56% | +10.94% | +10.05% | 0.439 (0.541) | 0.111 (0.240) | 1 | 154,787 |  |
| BULL-tier: regime Bull, all Large stocks (any day), hold 5d | fundamental proxy | 2817 / 577 | 39% | -0.49% | +0.14% | -0.12% | -1.37% | 0.465 (0.562) | 0.049 (0.170) | 0 | 2,698,878 |  |
| BULL: regime Bull, KSE up day, Large, day +5%, hold 5d | fundamental proxy | 133 / 101 | 38% | -0.54% | -0.16% | -0.73% | -1.82% | 0.484 (0.573) | 0.966 (0.966) | 0 | 8,039,216 |  |
| BULL-tier: regime Bull, all Large stocks (any day), hold 10d | fundamental proxy | 2817 / 338 | 47% | +0.59% | +0.27% | -0.35% | -1.55% | 0.555 (0.644) | 0.000 (0.004) | 0 | 2,698,878 |  |
| DOWN: KSE <= -1.0%, Small, day upper lock, hold 3d | no fundamental filter | 65 / 64 | 43% | -1.39% | -0.71% | -0.53% | -1.73% | 0.602 (0.685) | 0.190 (0.317) | 4 | 1,500 |  |
| BULL-tier: regime Bull, all Large stocks (any day), hold 20d | fundamental proxy | 2817 / 207 | 53% | +2.43% | +0.48% | -0.66% | -1.73% | 0.616 (0.687) | 0.011 (0.052) | 0 | 2,698,878 |  |
| DOWN: KSE <= -1.5%, Small, day +7.5%, hold 10d | fundamental proxy | 31 / 30 | 52% | +14.29% | +10.43% | +11.17% | +10.43% | 0.688 (0.750) | 0.831 (0.896) | 0 | 133,352 |  |
| DOWN: KSE <= -1.0%, Small, day +7.5%, hold 5d | fundamental proxy | 74 / 67 | 50% | +4.01% | +3.85% | +3.95% | +2.95% | 0.699 (0.750) | 0.904 (0.920) | 0 | 154,787 |  |
| BULL: regime Bull, KSE up day, Large, day +3%, hold 10d | fundamental proxy | 290 / 151 | 46% | +0.39% | -0.11% | -1.09% | -2.02% | 0.717 (0.756) | 0.364 (0.500) | 0 | 6,774,433 |  |
| BULL: regime Bull, KSE up day, Large, day +3%, hold 20d | fundamental proxy | 290 / 117 | 49% | +2.64% | +0.77% | -1.08% | -1.63% | 0.764 (0.791) | 0.147 (0.257) | 0 | 6,774,433 |  |
| DOWN: KSE <= -1.0%, Small, day +7.5%, hold 3d | fundamental proxy | 74 / 70 | 46% | +0.75% | +1.16% | +0.97% | -0.38% | 0.956 (0.972) | 0.806 (0.892) | 0 | 154,787 |  |
| DOWN: KSE <= -1.5%, Small, day +7.5%, hold 5d | fundamental proxy | 31 / 31 | 55% | +4.14% | +2.24% | +2.68% | +1.91% | 0.984 (0.984) | 0.771 (0.884) | 0 | 133,352 |  |
| DOWN: KSE <= -1.0%, Small, day upper lock, hold 1d | fundamental proxy | 3 / 3 | 0% | -7.42% | -6.17% | -6.35% | -7.55% | nan (nan) | nan (nan) | 0 | 128,951 |  |
| DOWN: KSE <= -1.0%, Small, day upper lock, hold 3d | fundamental proxy | 3 / 3 | 0% | -8.57% | -9.25% | -9.34% | -10.05% | nan (nan) | nan (nan) | 0 | 128,951 |  |
| DOWN: KSE <= -1.0%, Small, day upper lock, hold 5d | fundamental proxy | 3 / 3 | 33% | -5.49% | -6.91% | -6.42% | -5.69% | nan (nan) | nan (nan) | 0 | 128,951 |  |
| DOWN: KSE <= -1.0%, Small, day upper lock, hold 10d | fundamental proxy | 3 / 3 | 33% | +4.47% | -0.79% | -0.09% | -0.11% | nan (nan) | nan (nan) | 0 | 128,951 |  |
| DOWN: KSE <= -1.5%, Small, day upper lock, hold 1d | fundamental proxy | 3 / 3 | 0% | -7.42% | -6.17% | -6.35% | -7.55% | nan (nan) | nan (nan) | 0 | 128,951 |  |
| DOWN: KSE <= -1.5%, Small, day upper lock, hold 3d | fundamental proxy | 3 / 3 | 0% | -8.57% | -9.25% | -9.34% | -10.05% | nan (nan) | nan (nan) | 0 | 128,951 |  |
| DOWN: KSE <= -1.5%, Small, day upper lock, hold 5d | fundamental proxy | 3 / 3 | 33% | -5.49% | -6.91% | -6.42% | -5.69% | nan (nan) | nan (nan) | 0 | 128,951 |  |
| DOWN: KSE <= -1.5%, Small, day upper lock, hold 10d | fundamental proxy | 3 / 3 | 33% | +4.47% | -0.79% | -0.09% | -0.11% | nan (nan) | nan (nan) | 0 | 128,951 |  |

## 3. Frozen test on half B, by year, at 2x costs, and with a 100,000 shares/day floor

| Rule | Fundamentals | Half B trades / ind | Excess vs matched (95% block-bootstrap CI) | One-sided Wilcoxon p | Years positive (>= 10 cases) | Excess at 2x costs | With 100k floor: ind / excess / p | PASS |
|---|---|---|---|---|---|---|---|---|
| DOWN: KSE <= -1.0%, Small, day +7.5%, hold 10d | no fundamental filter | 480 / 415 | +0.54% (-1.23%, +2.60% per signal day) | 1.000 | 3/4 | +0.54% | 97 / -0.39% / 0.999 | no |
| BULL: regime Bull, KSE up day, Large, day +3%, hold 20d | no fundamental filter | 563 / 251 | +0.48% (-0.86%, +2.10% per signal day) | 0.970 | 3/4 | +0.48% | 251 / +0.48% / 0.970 | no |

## 4. Hypothesis by year (all stocks, no split): Small minus Large mean same-day return

| Year | KSE down days (<= -1%): Small - Large | n | Bull-regime days: Large - Small (next 10d, entry next open) | n |
|---|---|---|---|---|
| 2022 | +1.13% | 30 | +nan% | 0 |
| 2023 | +0.88% | 26 | -1.41% | 73 |
| 2024 | +1.17% | 22 | -0.37% | 93 |
| 2025 | +1.18% | 30 | -0.44% | 116 |
| 2026 | +1.30% | 37 | -1.81% | 52 |

## 5. 3-Dec-2026 gainers you listed

Of the 14, only FPRM and TSPL were in the earlier 242-stock research universe; all 14 are in this full universe. On 3 Dec, 13 of 14 closed at or near +10% (the upper band) and BELA and SEL were fully locked; 5 traded under 100,000 shares (SUHJ 13k, NSRM 6k, SANSM 3k, ASIC 2k, BELA 82k), so a 100k floor removes most of them before any test.

## Frozen rules

None passed; PREREGISTERED_RULES_ROTATION.md records 'none'.
