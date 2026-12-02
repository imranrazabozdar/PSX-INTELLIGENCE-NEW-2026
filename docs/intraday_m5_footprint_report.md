# 5-minute intraday footprint of engine signals + next-morning confirmation entry

8,891 noise-removed engine signals with 5-minute coverage (Jun-2024..Nov-2026). Exit = daily close t+14, 0.35% cost.

## A. Reverse engineering: big winners (>= +15%) vs clear losers (<= -8%)

Winners 879, losers 1,492.

| Signal-day feature | Winners median | Losers median |
|---|---|---|
| gap | 0.003 | 0.003 |
| dret | 0.025 | 0.027 |
| first30_share | 0.065 | 0.057 |
| last60_share | 0.187 | 0.179 |
| vwap_close | 0.003 | 0.003 |
| above_vwap_time | 0.594 | 0.586 |
| close_loc | 0.647 | 0.680 |
| fade | 0.015 | 0.016 |
| late_drift | 0.000 | 0.000 |
| waves | 6.000 | 7.000 |
| sell_waves | 4.000 | 5.000 |
| lock_minutes | 0.000 | 0.000 |

| Next-morning (t+1, first 30 min) | Winners | Losers |
|---|---|---|
| held_prior_high | 15% | 14% |
| held_prior_close | 41% | 38% |
| go | 60% | 41% |

## B. Forward: 14-day net (OPEN entry) by signal-day footprint, both halves

### First-30-min volume share

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| <15% | H1 to Jun-25 | 2406 | 48% | -0.4% | +2.4% |
| <15% | H2 Jul-25+ | 4230 | 45% | -0.9% | +1.0% |
| 15-30% | H1 to Jun-25 | 484 | 52% | +0.5% | +4.0% |
| 15-30% | H2 Jul-25+ | 858 | 48% | -0.5% | +0.8% |
| >=30% (front-loaded) | H1 to Jun-25 | 265 | 45% | -0.8% | +1.5% |
| >=30% (front-loaded) | H2 Jul-25+ | 433 | 41% | -2.0% | +0.8% |

### Last-60-min volume share

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| <15% | H1 to Jun-25 | 1135 | 46% | -0.6% | +2.5% |
| <15% | H2 Jul-25+ | 2244 | 44% | -1.2% | +0.8% |
| 15-30% | H1 to Jun-25 | 995 | 50% | +0.1% | +2.4% |
| 15-30% | H2 Jul-25+ | 1755 | 47% | -0.5% | +1.1% |
| >=30% (late) | H1 to Jun-25 | 1025 | 49% | -0.1% | +2.8% |
| >=30% (late) | H2 Jul-25+ | 1522 | 46% | -0.9% | +1.0% |

### Close vs VWAP

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| below VWAP | H1 to Jun-25 | 723 | 46% | -0.7% | +2.8% |
| below VWAP | H2 Jul-25+ | 1310 | 42% | -1.4% | -0.0% |
| at VWAP | H1 to Jun-25 | 1098 | 51% | +0.4% | +2.6% |
| at VWAP | H2 Jul-25+ | 2095 | 51% | +0.2% | +1.9% |
| above VWAP | H1 to Jun-25 | 1334 | 48% | -0.6% | +2.3% |
| above VWAP | H2 Jul-25+ | 2116 | 42% | -1.7% | +0.6% |

### Fade from the day high

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| closed near high (<1%) | H1 to Jun-25 | 1258 | 51% | +0.2% | +3.2% |
| closed near high (<1%) | H2 Jul-25+ | 2135 | 47% | -0.5% | +0.9% |
| 1-3% | H1 to Jun-25 | 1318 | 46% | -0.9% | +1.2% |
| 1-3% | H2 Jul-25+ | 2367 | 46% | -0.8% | +1.3% |
| faded >3% | H1 to Jun-25 | 579 | 50% | +0.2% | +4.0% |
| faded >3% | H2 Jul-25+ | 1019 | 39% | -2.5% | +0.3% |

### Buying waves (3x volume up-bars)

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| 0 | H1 to Jun-25 | 87 | 45% | -1.0% | +0.5% |
| 0 | H2 Jul-25+ | 91 | 35% | -2.2% | -1.0% |
| 1-2 | H1 to Jun-25 | 350 | 45% | -0.6% | +2.0% |
| 1-2 | H2 Jul-25+ | 488 | 44% | -1.4% | +1.8% |
| >=3 | H1 to Jun-25 | 2718 | 49% | -0.2% | +2.7% |
| >=3 | H2 Jul-25+ | 4942 | 46% | -0.9% | +0.9% |

### Selling waves (3x volume down-bars)

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| 0 | H1 to Jun-25 | 155 | 49% | -0.1% | +3.9% |
| 0 | H2 Jul-25+ | 172 | 40% | -2.3% | +0.6% |
| 1-2 | H1 to Jun-25 | 558 | 54% | +0.9% | +3.9% |
| 1-2 | H2 Jul-25+ | 820 | 44% | -1.4% | +1.0% |
| >=3 | H1 to Jun-25 | 2442 | 47% | -0.5% | +2.1% |
| >=3 | H2 Jul-25+ | 4529 | 46% | -0.8% | +1.0% |

### Upper-circuit lock

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| locked early (<1h) | H1 to Jun-25 | 48 | 46% | -0.9% | +3.5% |
| locked early (<1h) | H2 Jul-25+ | 83 | 39% | -4.6% | -0.2% |
| locked late | H1 to Jun-25 | 171 | 48% | -0.6% | +3.3% |
| locked late | H2 Jul-25+ | 347 | 33% | -4.2% | -1.6% |
| no lock | H1 to Jun-25 | 2936 | 49% | -0.3% | +2.5% |
| no lock | H2 Jul-25+ | 5091 | 46% | -0.7% | +1.1% |

### Opening gap

| Value | Half | n | Win | Median | Mean |
|---|---|---|---|---|---|
| gap down | H1 to Jun-25 | 603 | 50% | -0.0% | +2.9% |
| gap down | H2 Jul-25+ | 1087 | 44% | -1.3% | +1.5% |
| flat (-0.5..2%) | H1 to Jun-25 | 2096 | 47% | -0.5% | +1.9% |
| flat (-0.5..2%) | H2 Jul-25+ | 3742 | 46% | -0.8% | +0.7% |
| gap up >2% | H1 to Jun-25 | 456 | 54% | +1.4% | +4.9% |
| gap up >2% | H2 Jul-25+ | 692 | 43% | -1.4% | +1.7% |

## C. Entry rule comparison (same signals, same exit)

| Entry | Half | Trades | Take-rate | Win | Median | Mean |
|---|---|---|---|---|---|---|
| OPEN (current) | H1 to Jun-25 | 3155 | 100% | 49% | -0.3% | +2.5% |
| CONF: held prior close + go | H1 to Jun-25 | 775 | 25% | 49% | -0.1% | +11.8% |
| CONF+: held prior HIGH + go | H1 to Jun-25 | 268 | 8% | 47% | -1.0% | +14.8% |
| (trades CONF skips, at OPEN) | H1 to Jun-25 | 2380 | 75% | 47% | -0.6% | +1.9% |
| random same-size subset (chance, 10:00 entry) | H1 to Jun-25 | 775 | - | - | -0.4% (95% up to +0.0%) | - |
| OPEN (current) | H2 Jul-25+ | 5521 | 100% | 45% | -0.9% | +1.0% |
| CONF: held prior close + go | H2 Jul-25+ | 1239 | 22% | 46% | -1.0% | +6.0% |
| CONF+: held prior HIGH + go | H2 Jul-25+ | 402 | 7% | 44% | -2.6% | -1.7% |
| (trades CONF skips, at OPEN) | H2 Jul-25+ | 4282 | 78% | 44% | -1.2% | +0.5% |
| random same-size subset (chance, 10:00 entry) | H2 Jul-25+ | 1239 | - | - | -1.1% (95% up to -0.7%) | - |

## D. Confirmation entry by signal family (both halves pooled)

| Family | OPEN n / win / median | CONF n / win / median |
|---|---|---|
| Bullish Engulfing BUY | 1270 / 46% / -0.9% | 291 / 47% / -0.3% |
| Bullish Expansion Confirmed Breakout | 548 / 48% / -0.5% | 117 / 47% / -1.1% |
| MACD+EMA200 Bullish BUY | 474 / 47% / -0.6% | 105 / 52% / +0.4% |
| Morning Star | 206 / 46% / -0.8% | 48 / 46% / -1.3% |
| OBV+MFI BUY | 219 / 48% / -0.3% | 52 / 54% / +1.0% |
| OWN setups | 3084 / 46% / -0.8% | 716 / 44% / -1.2% |
| Phase D A+ PRIME | 233 / 42% / -2.0% | 77 / 42% / -2.9% |
| Phase D STANDARD | 129 / 43% / -2.6% | 48 / 48% / -1.0% |
| Wyckoff 1.0 EXTREME | 250 / 44% / -0.9% | 54 / 50% / -0.0% |
| Wyckoff 1.0 READY | 1270 / 49% / -0.1% | 292 / 51% / +0.2% |
| Wyckoff 2.0 ADVANCED ACCUMULATION | 165 / 53% / +0.4% | 34 / 59% / +2.0% |
| Wyckoff 2.0 POTENTIAL BREAKOUT | 76 / 54% / +0.6% | 18 / 61% / +1.6% |
| Wyckoff 2.0 STRONG ACCUMULATION | 651 / 46% / -0.9% | 135 / 45% / -1.1% |

Historical tendencies, not guarantees. 5-minute data from SCS covers Jun-2024 onward.
