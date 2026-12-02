# Next-morning volume surge after a signal (5-minute bars)

Question: the engine flagged a stock yesterday (day t). Today (t+1) volume surges in the first 30 minutes.
What are the chances it goes up over the next 14 sessions if we buy at 10:00?

surge = first-30-min volume on t+1 / median first-30-min volume of the prior 20 sessions.
Morning direction = 10:00 price vs day-t close. Entry = 10:00 price on t+1 (n_m30_close), exit = close t+14, 0.35% cost.
Baseline = every signal bought at 10:00 (same entry time), split by half (H1 to Jun-25, H2 Jul-25+).

8,571 noise-removed signals with next-morning 5-minute data.

## 1. By morning volume surge

| Group | Half | n | Up (win) | Median | Hit +10% | Hit -8% or worse |
|---|---|---|---|---|---|---|
| ALL signals (baseline) | H1 to Jun-25 | 3059 | 48% | -0.4% | 19% | 18% |
| ALL signals (baseline) | H2 Jul-25+ | 5512 | 45% | -1.1% | 15% | 18% |
| normal <1.5x | H1 to Jun-25 | 1327 | 48% | -0.4% | 17% | 16% |
| normal <1.5x | H2 Jul-25+ | 2414 | 46% | -0.7% | 14% | 15% |
| 1.5-3x | H1 to Jun-25 | 451 | 50% | +0.0% | 20% | 18% |
| 1.5-3x | H2 Jul-25+ | 924 | 46% | -0.6% | 15% | 16% |
| 3-5x | H1 to Jun-25 | 312 | 47% | -0.4% | 22% | 17% |
| 3-5x | H2 Jul-25+ | 572 | 46% | -0.8% | 14% | 18% |
| surge >=5x | H1 to Jun-25 | 969 | 48% | -0.9% | 22% | 23% |
| surge >=5x | H2 Jul-25+ | 1602 | 41% | -2.5% | 16% | 25% |

## 2. Surge x morning direction (10:00 price vs yesterday close)

| Group | Half | n | Up (win) | Median | Hit +10% | Hit -8% or worse |
|---|---|---|---|---|---|---|
| normal <1.5x, down >0.5% | H1 to Jun-25 | 326 | 51% | +0.5% | 21% | 14% |
| normal <1.5x, down >0.5% | H2 Jul-25+ | 678 | 49% | -0.3% | 17% | 14% |
| normal <1.5x, flat | H1 to Jun-25 | 591 | 49% | -0.2% | 16% | 15% |
| normal <1.5x, flat | H2 Jul-25+ | 1063 | 47% | -0.5% | 13% | 14% |
| normal <1.5x, up >0.5% | H1 to Jun-25 | 410 | 45% | -1.2% | 15% | 19% |
| normal <1.5x, up >0.5% | H2 Jul-25+ | 673 | 42% | -1.4% | 12% | 18% |
| 1.5-3x, down >0.5% | H1 to Jun-25 | 105 | 50% | +0.4% | 17% | 18% |
| 1.5-3x, down >0.5% | H2 Jul-25+ | 263 | 51% | +0.2% | 21% | 18% |
| 1.5-3x, flat | H1 to Jun-25 | 152 | 55% | +0.3% | 18% | 14% |
| 1.5-3x, flat | H2 Jul-25+ | 358 | 47% | -0.4% | 11% | 13% |
| 1.5-3x, up >0.5% | H1 to Jun-25 | 194 | 46% | -1.4% | 22% | 20% |
| 1.5-3x, up >0.5% | H2 Jul-25+ | 303 | 41% | -1.3% | 15% | 17% |
| 3-5x, down >0.5% | H1 to Jun-25 | 96 | 38% | -1.8% | 16% | 20% |
| 3-5x, down >0.5% | H2 Jul-25+ | 158 | 43% | -1.4% | 16% | 23% |
| 3-5x, flat | H1 to Jun-25 | 76 | 46% | -1.6% | 16% | 16% |
| 3-5x, flat | H2 Jul-25+ | 146 | 47% | -0.5% | 13% | 15% |
| 3-5x, up >0.5% | H1 to Jun-25 | 140 | 54% | +1.1% | 29% | 16% |
| 3-5x, up >0.5% | H2 Jul-25+ | 268 | 47% | -0.5% | 14% | 17% |
| surge >=5x, down >0.5% | H1 to Jun-25 | 170 | 56% | +1.5% | 26% | 15% |
| surge >=5x, down >0.5% | H2 Jul-25+ | 306 | 40% | -2.7% | 16% | 21% |
| surge >=5x, flat | H1 to Jun-25 | 144 | 49% | -0.0% | 21% | 22% |
| surge >=5x, flat | H2 Jul-25+ | 247 | 39% | -2.2% | 9% | 17% |
| surge >=5x, up >0.5% | H1 to Jun-25 | 655 | 46% | -1.1% | 21% | 25% |
| surge >=5x, up >0.5% | H2 Jul-25+ | 1049 | 42% | -2.6% | 17% | 29% |

## 3. Strong surge (>=3x) AND price up, by signal family (both halves pooled, n>=15)

| Family | n | Up | Median | Baseline up / median (family, all) |
|---|---|---|---|---|
| Bullish Engulfing BUY | 248 | 46% | -0.9% | 44% / -1.1% |
| Bullish Expansion Confirmed Breakout | 159 | 47% | -1.5% | 47% / -0.4% |
| MACD+EMA200 Bullish BUY | 111 | 41% | -1.9% | 46% / -0.9% |
| Morning Star | 62 | 37% | -3.4% | 46% / -1.3% |
| OBV+MFI BUY | 46 | 46% | -2.0% | 48% / -0.3% |
| OWN setups | 736 | 43% | -1.6% | 45% / -1.0% |
| Phase D A+ PRIME | 124 | 38% | -4.8% | 41% / -2.2% |
| Phase D STANDARD | 75 | 45% | -1.9% | 40% / -1.9% |
| Wyckoff 1.0 EXTREME | 63 | 52% | +0.3% | 47% / -0.9% |
| Wyckoff 1.0 READY | 297 | 48% | -0.4% | 49% / -0.2% |
| Wyckoff 2.0 ADVANCED ACCUMULATION | 24 | 50% | +1.8% | 50% / +0.0% |
| Wyckoff 2.0 POTENTIAL BREAKOUT | 21 | 71% | +5.0% | 51% / +0.4% |
| Wyckoff 2.0 STRONG ACCUMULATION | 107 | 44% | -1.3% | 46% / -0.9% |

Historical tendencies, not guarantees.
