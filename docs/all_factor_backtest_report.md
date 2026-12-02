# All-factor backtest: signals + announcements + market + sector + intraday + leverage + flows

Signals: app scanners (BULL) + own setups; 12,280 trades (2024: 3,574, 2025-26: 8,706). Entry t+1 open, 0.35% cost, 14-day hold. Filters are 'skip when TRUE' and use only information known at the signal close.

## 1. Each factor alone (14-day net, TRUE vs FALSE)

| Factor (skip if TRUE) | n TRUE | Win TRUE / FALSE | Median TRUE / FALSE (ALL) | Gap 2024 | Gap 2025-26 | Verdict |
|---|---|---|---|---|---|---|
| kse_bear | 0 |  / 46% |  / -0.8% |  |  | insufficient |
| sector_leading | 1836 | 46% / 46% | -1.0% / -0.8% | -0.0% | -0.2% | no stable effect |
| results_7d | 1013 | 45% / 46% | -1.4% / -0.8% | +2.4% | -2.6% | no stable effect |
| exdate_28d | 611 | 36% / 46% | -2.4% / -0.7% | -0.9% | -1.8% | SKIP helps (both periods) |
| inquiry_30d | 49 | 29% / 46% | -8.5% / -0.8% |  | -7.3% | no stable effect |
| no_catalyst_5d | 12027 | 46% / 50% | -0.8% / +3.2% |  | -4.4% | no stable effect |
| h1_gap_fade | 155 | 42% / 46% | -2.4% / -0.8% | +3.9% | -1.3% | no stable effect |
| h1_below_vwap | 3642 | 46% / 46% | -0.8% / -0.8% | +3.7% | -0.1% | no stable effect |
| mts_jump_1d | 1097 | 48% / 50% | -0.4% / -0.0% | -0.5% | -0.2% | no stable effect |
| mts_expensive | 348 | 51% / 49% | +0.2% / -0.2% | +0.9% | -0.2% | no stable effect |
| mfs_surge_5d | 3617 | 45% / 47% | -1.1% / -0.6% | -0.1% | -0.6% | no stable effect |
| sector_smart_selling_3d | 6076 | 47% / 45% | -0.7% / -1.0% | -0.5% | +0.6% | no stable effect |
| sector_retail_buying_3d | 6375 | 47% / 45% | -0.7% / -0.9% | -0.4% | +0.5% | no stable effect |
| follows_kse | 2286 | 49% / 45% | -0.1% / -1.0% | -0.1% | +1.6% | no stable effect |
| offmkt_companies_selling | 2205 | 47% / 46% | -0.6% / -0.9% | -0.2% | -2.1% | no stable effect |
| offmkt_broker_selling | 2423 | 43% / 46% | -1.4% / -0.7% | -0.4% | -2.5% | no stable effect |
| offmkt_gross_spike | 1114 | 50% / 45% | -0.1% / -0.9% | +1.5% | -2.3% | no stable effect |

## 2. Filter stack chosen on 2024 only (greedy), then scored once on 2025-26

| Step (2024 training) | Trades kept | 14d median |
|---|---|---|
| (none) | 3574 | +0.0% |
| +skip offmkt_broker_selling | 1938 | +0.3% |

**Chosen stack:** skip offmkt_broker_selling

| 2025-26 (unseen) | Trades | Win | Median | Mean |
|---|---|---|---|---|
| All signals | 8481 | 44% | -1.2% | +0.5% |
| With chosen stack | 7694 | 45% | -1.0% | +0.9% |

## 3. Per signal family, 2025-26 raw vs with the stack

| Family | Raw n / win / median | Filtered n / win / median | 2024 raw median |
|---|---|---|---|
| Engulfing+Star Reversal Bullish | 20 / 60% / +3.1% | 20 / 60% / +3.1% | -1.0% |
| Wyckoff 2.0 POTENTIAL BREAKOUT | 89 / 56% / +0.6% | 74 / 59% / +1.4% | +0.6% |
| Wyckoff 1.0 READY | 1280 / 48% / -0.5% | 1161 / 49% / -0.1% | +0.4% |
| Wyckoff 2.0 ADVANCED ACCUMULATION | 204 / 48% / -1.3% | 175 / 50% / -0.2% | +0.3% |
| MACD+EMA200 Bullish BUY | 460 / 46% / -0.9% | 389 / 49% / -0.3% | -0.0% |
| Morning Star | 192 / 47% / -0.4% | 182 / 48% / -0.3% | +1.2% |
| Bullish Expansion Confirmed Breakout | 509 / 45% / -0.8% | 469 / 46% / -0.7% | +0.5% |
| OBV+MFI BUY | 206 / 45% / -0.9% | 197 / 46% / -0.7% | -0.9% |
| Wyckoff 1.0 EXTREME | 245 / 43% / -1.2% | 215 / 45% / -1.0% | +3.4% |
| OWN setups | 2998 / 43% / -1.3% | 2747 / 45% / -1.0% | -0.6% |
| Bulkowski HIGH_TIGHT_FLAG_PSX | 32 / 38% / -1.9% | 26 / 38% / -1.2% | +3.4% |
| Wyckoff 2.0 STRONG ACCUMULATION | 661 / 42% / -1.6% | 591 / 43% / -1.3% | +1.8% |
| Bullish Engulfing BUY | 1239 / 41% / -1.8% | 1127 / 42% / -1.8% | -0.2% |
| Phase D A+ PRIME | 205 / 41% / -3.1% | 187 / 42% / -3.0% | -0.5% |
| Phase D STANDARD | 104 / 38% / -4.6% | 99 / 38% / -4.6% | -1.6% |

## 4. Pre-registered stack (rules validated BEFORE this test, not mined here)

Skip: exdate_28d, results_7d, inquiry_30d, mts_jump_1d. Prefer: catalyst within 5 days (reported separately).

| Period | All signals n / win / median / mean | With pre-registered stack | Stack + catalyst only |
|---|---|---|---|
| 2024 | 3574 / 50% / +0.0% / +2.8% | 2700 / 49% / -0.2% / +3.0% | 0 /  /  /  |
| 2025-26 | 8481 / 44% / -1.2% / +0.5% | 6757 / 45% / -0.9% / +1.0% | 21 / 57% / +7.8% / +13.0% |
| ALL | 12055 / 46% / -0.8% / +1.2% | 9457 / 46% / -0.7% / +1.6% | 21 / 57% / +7.8% / +13.0% |

Off-market factors are market-wide (participant x market totals), not per stock; included only when the totals data has been downloaded. Historical tendencies, not guarantees.
