# Combination search: engine signals x leverage / off-market / flows / events / profile / confluence

12,280 signal trades; 14-day net return (entry t+1 open, 0.35% cost). A combination is ROBUST when it beats the signal family's own baseline median by >= 0.5 pt in BOTH 2024 and 2025-26 with >= 30 trades in each. 875 combinations had enough trades; 55 are robust, 66 are robustly harmful.

**Chance check:** with conditions randomly shuffled, the same search finds on average 48 'robust' combinations (runs: [37, 60, 48]). Real robust count 55 vs chance 48 -> NOT clearly above chance: treat individual combinations as hypotheses.

## Themes: how often each condition appears in robust combinations across signal families

A condition that keeps showing up across many different scanners (well above its shuffled-chance count) is far more trustworthy than any single combination.

| Condition | In robust (helpful) combos | Chance (shuffled) | In robustly harmful combos | Read |
|---|---|---|---|---|
| mts_flat_or_shrinking | 15 | 5.3 | 2 | credible HELPER |
| mts_jump_1d | 5 | 0.3 | 1 | credible HELPER |
| sector_lagging | 10 | 6.3 | 3 | inconclusive |
| mts_fresh_cheap | 3 | 0.0 | 0 | credible HELPER |
| sector_retail_buying_3d | 6 | 4.0 | 7 | inconclusive |
| clean_events | 8 | 7.0 | 12 | inconclusive |
| mfs_falling_5d | 5 | 4.3 | 4 | inconclusive |
| not_follows_kse | 5 | 6.0 | 15 | credible WARNING |
| offmkt_broker_buying | 0 | 1.3 | 6 | credible WARNING |
| offmkt_broker_selling | 0 | 1.3 | 10 | credible WARNING |
| offmkt_gross_spike | 0 | 1.7 | 2 | inconclusive |
| sector_smart_buying_3d | 3 | 4.7 | 8 | inconclusive |
| mfs_rising_5d | 2 | 4.0 | 6 | inconclusive |
| follows_kse | 2 | 4.3 | 0 | inconclusive |
| sector_leading | 0 | 3.0 | 3 | inconclusive |
| second_signal_5d | 4 | 7.3 | 3 | inconclusive |
| offmkt_companies_selling | 0 | 3.3 | 6 | inconclusive |
| sector_smart_selling_3d | 1 | 5.3 | 11 | credible WARNING |
| offmkt_companies_buying | 0 | 6.0 | 16 | credible WARNING |

## Robust combinations (help in both periods), best first

| Family | Combination | n 2024 / 2025-26 | Win 25-26 | Median 25-26 (base) | Mean 25-26 | Edge 2024 | Edge 2025-26 |
|---|---|---|---|---|---|---|---|
| Bullish Expansion Confirmed Breakout | mts_flat_or_shrinking | 42 / 65 | 55% | +1.8% (-0.8%) | +3.2% | +0.5% | +2.6% |
| Bullish Engulfing BUY | mts_jump_1d + clean_events | 42 / 66 | 55% | +0.6% (-1.8%) | +1.3% | +3.6% | +2.5% |
| Bullish Expansion Confirmed Breakout | mts_flat_or_shrinking + sector_lagging | 35 / 54 | 56% | +1.6% (-0.8%) | +3.1% | +0.7% | +2.4% |
| Phase D STANDARD | sector_retail_buying_3d | 34 / 52 | 44% | -2.3% (-4.6%) | +1.8% | +4.4% | +2.2% |
| Bullish Engulfing BUY | mts_fresh_cheap + clean_events | 31 / 46 | 52% | +0.4% (-1.8%) | +0.5% | +3.2% | +2.2% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + sector_retail_buying_3d | 47 / 77 | 56% | +1.7% (-0.5%) | +1.6% | +0.7% | +2.2% |
| Phase D STANDARD | sector_retail_buying_3d + clean_events | 31 / 49 | 45% | -2.4% (-4.6%) | +2.0% | +6.0% | +2.2% |
| Phase D STANDARD | sector_retail_buying_3d + not_follows_kse | 33 / 51 | 43% | -2.4% (-4.6%) | +1.7% | +5.5% | +2.2% |
| OWN setups | mts_flat_or_shrinking + second_signal_5d | 151 / 228 | 54% | +0.7% (-1.3%) | +1.3% | +0.9% | +2.0% |
| OBV+MFI BUY | mfs_falling_5d + clean_events | 37 / 80 | 52% | +0.8% (-0.9%) | +1.5% | +0.5% | +1.8% |
| Bullish Engulfing BUY | mts_flat_or_shrinking + not_follows_kse | 115 / 98 | 50% | -0.1% (-1.8%) | +0.6% | +0.7% | +1.7% |
| ALL SIGNALS | mts_flat_or_shrinking + mts_expensive | 54 / 90 | 54% | +0.5% (-1.2%) | +0.7% | +2.0% | +1.7% |
| Wyckoff 2.0 ADVANCED ACCUMULATION | clean_events | 32 / 153 | 53% | +0.4% (-1.3%) | +1.1% | +2.0% | +1.7% |
| Bullish Engulfing BUY | mts_jump_1d | 47 / 80 | 49% | -0.1% (-1.8%) | +0.2% | +3.9% | +1.7% |
| ALL SIGNALS | mts_expensive + mfs_falling_5d | 60 / 104 | 52% | +0.5% (-1.2%) | +0.9% | +1.1% | +1.6% |
| Bullish Engulfing BUY | mts_flat_or_shrinking + sector_lagging | 94 / 169 | 49% | -0.3% (-1.8%) | +0.3% | +1.6% | +1.5% |
| Bullish Engulfing BUY | mts_fresh_cheap + mts_jump_1d | 35 / 55 | 47% | -0.3% (-1.8%) | -0.2% | +3.9% | +1.5% |
| Bullish Engulfing BUY | mts_fresh_cheap | 35 / 55 | 47% | -0.3% (-1.8%) | -0.2% | +3.9% | +1.5% |
| Bullish Engulfing BUY | mts_jump_1d + sector_lagging | 36 / 71 | 48% | -0.3% (-1.8%) | -0.1% | +3.4% | +1.5% |
| ALL SIGNALS | mts_flat_or_shrinking + clean_events | 659 / 1007 | 51% | +0.3% (-1.2%) | +1.1% | +0.6% | +1.5% |
| Bullish Engulfing BUY | mts_flat_or_shrinking + clean_events | 105 / 148 | 49% | -0.3% (-1.8%) | +0.1% | +0.7% | +1.5% |
| Wyckoff 2.0 ADVANCED ACCUMULATION | clean_events + not_follows_kse | 32 / 101 | 51% | +0.2% (-1.3%) | +1.6% | +2.0% | +1.5% |
| Phase D A+ PRIME | mfs_rising_5d + sector_smart_buying_3d | 30 / 63 | 44% | -1.6% (-3.1%) | +0.0% | +2.7% | +1.5% |
| Bullish Engulfing BUY | mts_flat_or_shrinking + second_signal_5d | 44 / 55 | 45% | -0.4% (-1.8%) | +0.7% | +0.8% | +1.5% |
| ALL SIGNALS | mts_expensive + clean_events | 106 / 197 | 51% | +0.2% (-1.2%) | +0.6% | +1.0% | +1.4% |
| ALL SIGNALS | mts_flat_or_shrinking + second_signal_5d | 454 / 684 | 51% | +0.2% (-1.2%) | +1.0% | +0.8% | +1.4% |
| OWN setups | follows_kse + sector_lagging | 30 / 715 | 50% | +0.0% (-1.3%) | +1.1% | +0.6% | +1.3% |
| Bullish Engulfing BUY | mts_jump_1d + not_follows_kse | 43 / 46 | 48% | -0.5% (-1.8%) | -0.4% | +3.9% | +1.3% |
| OWN setups | mts_flat_or_shrinking + sector_retail_buying_3d | 116 / 209 | 50% | -0.0% (-1.3%) | +1.0% | +1.0% | +1.3% |
| ALL SIGNALS | mts_expensive + sector_smart_buying_3d | 78 / 127 | 50% | +0.1% (-1.2%) | +0.5% | +1.2% | +1.3% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + mfs_falling_5d | 58 / 88 | 53% | +0.7% (-0.5%) | +1.1% | +0.7% | +1.2% |
| Bullish Engulfing BUY | mts_flat_or_shrinking | 121 / 194 | 46% | -0.6% (-1.8%) | +0.0% | +0.7% | +1.2% |
| OWN setups | mts_flat_or_shrinking + sector_lagging | 249 / 394 | 49% | -0.1% (-1.3%) | +0.8% | +0.8% | +1.2% |
| ALL SIGNALS | mts_flat_or_shrinking + sector_retail_buying_3d | 325 / 617 | 50% | +0.0% (-1.2%) | +0.8% | +0.8% | +1.2% |
| ALL SIGNALS | mts_flat_or_shrinking + sector_lagging | 666 / 1091 | 50% | -0.0% (-1.2%) | +0.7% | +0.9% | +1.2% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + sector_lagging | 101 / 155 | 53% | +0.7% (-0.5%) | +1.1% | +0.9% | +1.2% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking | 115 / 170 | 52% | +0.6% (-0.5%) | +1.0% | +0.7% | +1.1% |
| ALL SIGNALS | mts_flat_or_shrinking + offmkt_gross_spike | 188 / 38 | 45% | -0.1% (-1.2%) | -0.0% | +1.2% | +1.1% |
| Bullish Engulfing BUY | mts_flat_or_shrinking + sector_smart_buying_3d | 72 / 91 | 46% | -0.7% (-1.8%) | -0.2% | +2.0% | +1.1% |
| OWN setups | follows_kse | 39 / 787 | 49% | -0.2% (-1.3%) | +1.1% | +0.6% | +1.1% |

## Robustly harmful combinations (avoid)

| Family | Combination | n 2024 / 2025-26 | Win 25-26 | Median 25-26 (base) | Mean 25-26 | Edge 2024 | Edge 2025-26 |
|---|---|---|---|---|---|---|---|
| Wyckoff 2.0 STRONG ACCUMULATION | offmkt_companies_buying + sector_retail_buying_3d | 34 / 30 | 17% | -7.4% (-1.6%) | -5.8% | -3.4% | -5.7% |
| Wyckoff 1.0 READY | offmkt_broker_selling + sector_retail_buying_3d | 117 / 45 | 24% | -4.9% (-0.5%) | -3.2% | -1.2% | -4.4% |
| Bullish Engulfing BUY | offmkt_gross_spike + not_follows_kse | 115 / 32 | 22% | -6.0% (-1.8%) | -5.2% | -1.5% | -4.2% |
| Bullish Engulfing BUY | offmkt_gross_spike | 121 / 33 | 24% | -5.9% (-1.8%) | -4.4% | -1.4% | -4.1% |
| Wyckoff 2.0 STRONG ACCUMULATION | offmkt_companies_buying + sector_smart_selling_3d | 35 / 30 | 23% | -5.5% (-1.6%) | -4.4% | -0.8% | -3.9% |
| Wyckoff 1.0 READY | offmkt_broker_selling + sector_smart_selling_3d | 121 / 46 | 30% | -4.3% (-0.5%) | -2.5% | -1.2% | -3.8% |
| Wyckoff 1.0 READY | offmkt_companies_buying + clean_events | 142 / 73 | 26% | -3.8% (-0.5%) | -3.0% | -1.0% | -3.3% |
| Wyckoff 1.0 READY | offmkt_broker_selling + clean_events | 175 / 90 | 33% | -3.8% (-0.5%) | -2.5% | -1.3% | -3.3% |
| Wyckoff 1.0 READY | offmkt_broker_selling | 225 / 119 | 34% | -3.8% (-0.5%) | -2.2% | -0.5% | -3.3% |
| Bullish Engulfing BUY | offmkt_companies_buying + sector_smart_buying_3d | 101 / 44 | 25% | -4.9% (-1.8%) | -4.5% | -1.1% | -3.1% |
| Wyckoff 1.0 READY | mfs_rising_5d + offmkt_broker_selling | 64 / 37 | 38% | -3.4% (-0.5%) | -2.3% | -2.6% | -2.9% |
| Bullish Engulfing BUY | offmkt_companies_buying + clean_events | 168 / 61 | 25% | -4.7% (-1.8%) | -4.4% | -1.0% | -2.9% |
| Bullish Engulfing BUY | offmkt_companies_buying | 182 / 74 | 27% | -4.6% (-1.8%) | -4.0% | -0.8% | -2.8% |
| Bullish Engulfing BUY | offmkt_companies_buying + not_follows_kse | 177 / 72 | 26% | -4.6% (-1.8%) | -4.3% | -0.7% | -2.8% |
| Bullish Engulfing BUY | offmkt_broker_buying + sector_smart_buying_3d | 175 / 39 | 28% | -4.6% (-1.8%) | -3.0% | -0.6% | -2.8% |
| Wyckoff 2.0 STRONG ACCUMULATION | offmkt_companies_buying + second_signal_5d | 39 / 33 | 33% | -4.3% (-1.6%) | -2.2% | -2.2% | -2.7% |
| Wyckoff 2.0 STRONG ACCUMULATION | offmkt_companies_buying + not_follows_kse | 76 / 61 | 26% | -4.3% (-1.6%) | -3.1% | -0.6% | -2.7% |
| Wyckoff 2.0 STRONG ACCUMULATION | offmkt_broker_buying + not_follows_kse | 130 / 36 | 31% | -4.3% (-1.6%) | -1.7% | -0.7% | -2.6% |
| Bullish Engulfing BUY | offmkt_broker_buying + sector_lagging | 240 / 62 | 27% | -4.4% (-1.8%) | -2.9% | -0.6% | -2.6% |
| Wyckoff 2.0 STRONG ACCUMULATION | offmkt_companies_buying | 80 / 63 | 29% | -4.2% (-1.6%) | -2.8% | -0.6% | -2.6% |
| OWN setups | offmkt_broker_selling + sector_smart_buying_3d | 282 / 157 | 29% | -3.7% (-1.3%) | -3.3% | -1.2% | -2.5% |
| Morning Star | sector_smart_selling_3d + not_follows_kse | 38 / 71 | 41% | -2.8% (-0.4%) | -0.7% | -0.7% | -2.4% |
| OWN setups | offmkt_companies_selling + sector_smart_selling_3d | 293 / 76 | 33% | -3.7% (-1.3%) | -1.4% | -0.7% | -2.4% |
| Wyckoff 2.0 STRONG ACCUMULATION | offmkt_broker_buying | 137 / 38 | 32% | -4.0% (-1.6%) | -1.6% | -0.7% | -2.4% |
| Wyckoff 1.0 READY | offmkt_companies_buying + sector_smart_selling_3d | 81 / 37 | 35% | -2.8% (-0.5%) | -2.1% | -0.5% | -2.3% |

## Wyckoff 1.0 (READY / EXTREME) with every condition - all tested, best first

| Family | Combination | n 2024 / 2025-26 | Win 25-26 | Median 25-26 (base) | Mean 25-26 | Edge 2024 | Edge 2025-26 |
|---|---|---|---|---|---|---|---|
| Wyckoff 1.0 READY | mts_jump_1d + not_follows_kse | 46 / 45 | 62% | +2.3% (-0.5%) | +3.2% | -1.8% | +2.8% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + sector_smart_selling_3d | 46 / 82 | 57% | +1.7% (-0.5%) | +1.9% | -0.4% | +2.2% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + sector_retail_buying_3d | 47 / 77 | 56% | +1.7% (-0.5%) | +1.6% | +0.7% | +2.2% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + clean_events | 97 / 139 | 57% | +1.5% (-0.5%) | +1.9% | +0.4% | +2.0% |
| Wyckoff 1.0 READY | mts_jump_1d + clean_events | 44 / 91 | 63% | +1.5% (-0.5%) | +2.8% | -2.1% | +2.0% |
| Wyckoff 1.0 READY | mts_fresh_cheap + clean_events | 30 / 66 | 62% | +1.3% (-0.5%) | +2.6% | -3.1% | +1.8% |
| Wyckoff 1.0 READY | mts_jump_1d + second_signal_5d | 50 / 97 | 60% | +1.2% (-0.5%) | +2.5% | -2.4% | +1.7% |
| Wyckoff 1.0 READY | mts_jump_1d | 54 / 105 | 59% | +1.2% (-0.5%) | +2.4% | -2.4% | +1.7% |
| Wyckoff 1.0 READY | mts_fresh_cheap + second_signal_5d | 38 / 72 | 60% | +1.1% (-0.5%) | +2.3% | -3.1% | +1.6% |
| Wyckoff 1.0 READY | mts_fresh_cheap | 39 / 77 | 58% | +1.1% (-0.5%) | +2.2% | -2.8% | +1.6% |
| Wyckoff 1.0 READY | mts_fresh_cheap + mts_jump_1d | 39 / 77 | 58% | +1.1% (-0.5%) | +2.2% | -2.8% | +1.6% |
| Wyckoff 1.0 READY | mts_jump_1d + sector_lagging | 47 / 94 | 56% | +1.0% (-0.5%) | +1.8% | -2.8% | +1.5% |
| Wyckoff 1.0 READY | mts_fresh_cheap + not_follows_kse | 33 / 30 | 60% | +1.0% (-0.5%) | +2.6% | -2.2% | +1.5% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + not_follows_kse | 108 / 76 | 53% | +0.8% (-0.5%) | +1.0% | +0.4% | +1.3% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + mfs_falling_5d | 58 / 88 | 53% | +0.7% (-0.5%) | +1.1% | +0.7% | +1.2% |
| Wyckoff 1.0 READY | mfs_rising_5d + sector_smart_selling_3d | 70 / 201 | 54% | +0.7% (-0.5%) | +1.9% | -1.0% | +1.2% |
| Wyckoff 1.0 READY | mts_fresh_cheap + sector_lagging | 35 / 67 | 55% | +0.7% (-0.5%) | +1.3% | -3.7% | +1.2% |
| Wyckoff 1.0 EXTREME | mfs_falling_5d + sector_smart_buying_3d | 34 / 43 | 49% | -0.0% (-1.2%) | +1.9% | +0.4% | +1.2% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + sector_lagging | 101 / 155 | 53% | +0.7% (-0.5%) | +1.1% | +0.9% | +1.2% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking | 115 / 170 | 52% | +0.6% (-0.5%) | +1.0% | +0.7% | +1.1% |
| Wyckoff 1.0 READY | mts_jump_1d + sector_smart_buying_3d | 31 / 57 | 53% | +0.6% (-0.5%) | +2.2% | -0.4% | +1.1% |
| Wyckoff 1.0 READY | sector_smart_selling_3d + sector_leading | 36 / 75 | 51% | +0.6% (-0.5%) | +2.3% | -1.1% | +1.1% |
| Wyckoff 1.0 READY | sector_smart_selling_3d + clean_events | 187 / 593 | 52% | +0.4% (-0.5%) | +1.6% | -0.8% | +0.9% |
| Wyckoff 1.0 READY | mfs_falling_5d + clean_events | 178 / 436 | 51% | +0.4% (-0.5%) | +2.3% | -0.5% | +0.9% |
| Wyckoff 1.0 READY | mfs_falling_5d + sector_retail_buying_3d | 99 / 254 | 51% | +0.4% (-0.5%) | +1.2% | -0.2% | +0.9% |
| Wyckoff 1.0 READY | sector_smart_selling_3d | 237 / 676 | 51% | +0.2% (-0.5%) | +1.3% | -0.5% | +0.7% |
| Wyckoff 1.0 READY | sector_smart_selling_3d + sector_lagging | 201 / 601 | 51% | +0.2% (-0.5%) | +1.2% | -0.4% | +0.7% |
| Wyckoff 1.0 READY | sector_retail_buying_3d + clean_events | 187 / 603 | 51% | +0.1% (-0.5%) | +1.4% | -0.7% | +0.6% |
| Wyckoff 1.0 READY | sector_smart_selling_3d + second_signal_5d | 223 / 636 | 50% | +0.1% (-0.5%) | +1.2% | -0.3% | +0.6% |
| Wyckoff 1.0 READY | mfs_falling_5d + sector_smart_buying_3d | 115 / 245 | 50% | +0.1% (-0.5%) | +2.9% | +0.5% | +0.6% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + second_signal_5d | 105 / 158 | 50% | -0.0% (-0.5%) | +0.7% | +0.7% | +0.5% |
| Wyckoff 1.0 READY | mfs_falling_5d | 226 / 497 | 50% | -0.1% (-0.5%) | +1.8% | +0.2% | +0.4% |
| Wyckoff 1.0 READY | mfs_falling_5d + sector_lagging | 199 / 448 | 50% | -0.1% (-0.5%) | +1.6% | -0.0% | +0.4% |
| Wyckoff 1.0 READY | mfs_falling_5d + sector_smart_selling_3d | 111 / 252 | 50% | -0.1% (-0.5%) | +0.6% | +0.0% | +0.4% |
| Wyckoff 1.0 READY | sector_retail_buying_3d + second_signal_5d | 226 / 641 | 50% | -0.1% (-0.5%) | +1.0% | -0.1% | +0.4% |
| Wyckoff 1.0 READY | sector_retail_buying_3d + sector_lagging | 209 / 609 | 50% | -0.1% (-0.5%) | +0.8% | -0.3% | +0.4% |
| Wyckoff 1.0 READY | sector_retail_buying_3d | 240 / 681 | 50% | -0.1% (-0.5%) | +1.1% | -0.3% | +0.4% |
| Wyckoff 1.0 READY | clean_events + sector_lagging | 357 / 996 | 49% | -0.1% (-0.5%) | +1.7% | -0.2% | +0.4% |
| Wyckoff 1.0 READY | clean_events | 405 / 1121 | 49% | -0.1% (-0.5%) | +1.8% | -0.3% | +0.4% |
| Wyckoff 1.0 READY | clean_events + second_signal_5d | 381 / 1052 | 49% | -0.1% (-0.5%) | +1.7% | -0.1% | +0.4% |

Off-market conditions are market-wide (same value for every stock that day). Historical tendencies, not guarantees.
