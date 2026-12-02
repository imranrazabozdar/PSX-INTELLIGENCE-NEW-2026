# Intraday footprint of the signal day (hourly bars) vs the next 14 days

8,296 noise-removed engine signals with hourly coverage (Sep-2024..Nov-2026). Entry t+1 open, 0.35% cost, 14-day hold.

## A. Reverse engineering: big winners (>= +15%) vs clear losers (<= -8%)

Winners 818, losers 1,391.

| Feature (signal day) | Winners median | Losers median | Read |
|---|---|---|---|
| first_hour_share | 0.07 | 0.06 | higher in winners |
| last2h_share | 0.30 | 0.31 | similar |
| close_loc | 0.65 | 0.68 | similar |
| ret | 0.02 | 0.03 | higher in losers |
| rvol | 2.38 | 2.37 | similar |
| prior_peak_rvol | 2.72 | 2.28 | higher in winners |

| Flag | Share of winners | Share of losers | Ratio |
|---|---|---|---|
| late_accum | 10.5% | 10.1% | 1.04 |
| exhaustion | 1.1% | 1.9% | 0.59 |
| locked_open | 0.1% | 0.3% | 0.43 |
| chase | 37.4% | 43.8% | 0.85 |

## B. Forward: 14-day net by footprint (both halves must agree)

### Late accumulation (last 2h >= 40% of volume, close near high, day < +5%)

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| False | H1 Sep24-Jun25 | 2223 | 51% | +0.4% | +2.7% |
| False | H2 Jul25-Nov26 | 4860 | 45% | -1.0% | +0.9% |
| True | H1 Sep24-Jun25 | 338 | 47% | -0.4% | +1.4% |
| True | H2 Jul25-Nov26 | 660 | 49% | -0.1% | +1.3% |

### Exhaustion (first hour >= 50% of volume, day >= +7%)

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| False | H1 Sep24-Jun25 | 2532 | 51% | +0.2% | +2.5% |
| False | H2 Jul25-Nov26 | 5470 | 46% | -0.9% | +1.0% |
| True | H1 Sep24-Jun25 | 29 | 45% | -0.8% | +5.2% |
| True | H2 Jul25-Nov26 | 50 | 34% | -6.1% | -0.7% |

### Locked upper circuit from the open

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| False | H1 Sep24-Jun25 | 2559 | 51% | +0.2% | +2.5% |
| False | H2 Jul25-Nov26 | 5510 | 45% | -0.9% | +1.0% |
| True | H1 Sep24-Jun25 | 2 | 50% | +5.5% | +5.5% |
| True | H2 Jul25-Nov26 | 10 | 20% | -3.9% | -7.0% |

### Chase (day >= +5% / locked / 2nd circuit / volume >= 5x)

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| False | H1 Sep24-Jun25 | 1709 | 51% | +0.3% | +2.3% |
| False | H2 Jul25-Nov26 | 3738 | 49% | -0.3% | +1.3% |
| True | H1 Sep24-Jun25 | 852 | 50% | -0.0% | +2.9% |
| True | H2 Jul25-Nov26 | 1782 | 39% | -2.7% | +0.2% |

### Share of volume in the last 2 hours

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| low <25% | H1 Sep24-Jun25 | 1023 | 50% | +0.2% | +3.1% |
| low <25% | H2 Jul25-Nov26 | 2165 | 44% | -1.2% | +1.0% |
| mid 25-40% | H1 Sep24-Jun25 | 606 | 54% | +0.9% | +2.1% |
| mid 25-40% | H2 Jul25-Nov26 | 1373 | 49% | -0.4% | +0.9% |
| high >=40% | H1 Sep24-Jun25 | 927 | 49% | -0.1% | +2.1% |
| high >=40% | H2 Jul25-Nov26 | 1979 | 44% | -1.0% | +1.0% |

### Share of volume in the first hour

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| low <25% | H1 Sep24-Jun25 | 2211 | 51% | +0.2% | +2.5% |
| low <25% | H2 Jul25-Nov26 | 4804 | 46% | -0.8% | +1.0% |
| mid 25-50% | H1 Sep24-Jun25 | 256 | 51% | +0.4% | +2.7% |
| mid 25-50% | H2 Jul25-Nov26 | 580 | 44% | -1.3% | +0.7% |
| high >=50% | H1 Sep24-Jun25 | 82 | 51% | +0.2% | +2.3% |
| high >=50% | H2 Jul25-Nov26 | 123 | 41% | -2.2% | -0.3% |

### Close location in the day range

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| low <0.4 | H1 Sep24-Jun25 | 603 | 51% | +0.4% | +2.5% |
| low <0.4 | H2 Jul25-Nov26 | 1490 | 46% | -0.8% | +0.9% |
| mid | H1 Sep24-Jun25 | 769 | 49% | -0.1% | +2.5% |
| mid | H2 Jul25-Nov26 | 1736 | 47% | -0.7% | +1.5% |
| near high >=0.7 | H1 Sep24-Jun25 | 1189 | 51% | +0.3% | +2.6% |
| near high >=0.7 | H2 Jul25-Nov26 | 2294 | 44% | -1.3% | +0.6% |

### Combined: late accumulation AND not chase vs everything else

| Group | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| late accumulation, no chase | H1 Sep24-Jun25 | 311 | 48% | -0.4% | +1.4% |
| late accumulation, no chase | H2 Jul25-Nov26 | 588 | 51% | +0.0% | +1.7% |
| chase or exhaustion | H1 Sep24-Jun25 | 852 | 50% | -0.0% | +2.9% |
| chase or exhaustion | H2 Jul25-Nov26 | 1782 | 39% | -2.7% | +0.2% |
| all | H1 Sep24-Jun25 | 2561 | 51% | +0.2% | +2.5% |
| all | H2 Jul25-Nov26 | 5520 | 45% | -0.9% | +1.0% |

## C. By signal family: chase vs no chase (both halves pooled)

| Family | No chase n / win / median | Chase n / win / median |
|---|---|---|
| Bullish Engulfing BUY | 869 / 48% / -0.4% | 301 / 39% / -3.0% |
| Bullish Expansion Confirmed Breakout | 328 / 48% / -0.4% | 192 / 48% / -0.6% |
| MACD+EMA200 Bullish BUY | 339 / 48% / -0.4% | 97 / 47% / -1.1% |
| Morning Star | 84 / 51% / +0.2% | 102 / 41% / -1.2% |
| OBV+MFI BUY | 176 / 52% / +0.8% | 32 / 38% / -4.0% |
| OWN setups | 1850 / 49% / -0.2% | 1019 / 41% / -1.7% |
| Phase D A+ PRIME | 13 / 54% / +1.2% | 202 / 43% / -2.1% |
| Phase D STANDARD | 8 / 38% / -6.8% | 109 / 43% / -3.9% |
| Wyckoff 1.0 EXTREME | 176 / 46% / -0.6% | 55 / 44% / -1.4% |
| Wyckoff 1.0 READY | 872 / 51% / +0.4% | 313 / 46% / -0.6% |
| Wyckoff 2.0 ADVANCED ACCUMULATION | 139 / 54% / +0.4% | 26 / 46% / -1.8% |
| Wyckoff 2.0 POTENTIAL BREAKOUT | 53 / 60% / +1.9% | 23 / 39% / -2.8% |
| Wyckoff 2.0 STRONG ACCUMULATION | 497 / 47% / -0.7% | 116 / 41% / -2.5% |

Historical tendencies, not guarantees. Hourly data covers Sep-2024 onward only.
