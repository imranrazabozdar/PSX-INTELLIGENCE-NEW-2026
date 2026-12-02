# Combination search: engine signals x leverage / off-market / flows / events / profile / confluence

10,615 signal trades; 14-day net return (entry t+1 open, 0.35% cost). A combination is ROBUST when it beats the signal family's own baseline median by >= 0.5 pt in BOTH 2024 and 2025-26 with >= 30 trades in each. 783 combinations had enough trades; 66 are robust, 69 are robustly harmful.

**Chance check:** with conditions randomly shuffled, the same search finds on average 44 'robust' combinations (runs: [41, 36, 54]). Real robust count 66 vs chance 44 -> NOT clearly above chance: treat individual combinations as hypotheses.

## Themes: how often each condition appears in robust combinations across signal families

A condition that keeps showing up across many different scanners (well above its shuffled-chance count) is far more trustworthy than any single combination.

| Condition | In robust (helpful) combos | Chance (shuffled) | In robustly harmful combos | Read |
|---|---|---|---|---|
| mts_flat_or_shrinking | 21 | 5.0 | 0 | credible HELPER |
| mts_jump_1d | 5 | 1.0 | 1 | credible HELPER |
| sector_retail_buying_3d | 7 | 4.0 | 5 | inconclusive |
| sector_smart_buying_3d | 8 | 5.0 | 11 | inconclusive |
| mts_fresh_cheap | 3 | 0.3 | 1 | credible HELPER |
| mfs_falling_5d | 6 | 3.7 | 3 | inconclusive |
| clean_events | 7 | 5.3 | 10 | inconclusive |
| second_signal_5d | 5 | 3.3 | 6 | inconclusive |
| mfs_rising_5d | 3 | 3.3 | 5 | inconclusive |
| sector_lagging | 6 | 6.7 | 8 | inconclusive |
| offmkt_broker_buying | 0 | 1.0 | 5 | credible WARNING |
| offmkt_companies_buying | 0 | 1.3 | 13 | credible WARNING |
| not_follows_kse | 7 | 8.3 | 13 | inconclusive |
| offmkt_companies_selling | 0 | 2.3 | 9 | credible WARNING |
| sector_leading | 0 | 3.3 | 6 | inconclusive |
| offmkt_broker_selling | 0 | 5.0 | 14 | credible WARNING |
| sector_smart_selling_3d | 1 | 6.0 | 6 | inconclusive |

## Robust combinations (help in both periods), best first

| Family | Combination | n 2024 / 2025-26 | Win 25-26 | Median 25-26 (base) | Mean 25-26 | Edge 2024 | Edge 2025-26 |
|---|---|---|---|---|---|---|---|
| Wyckoff 1.0 READY | mts_flat_or_shrinking + not_follows_kse | 93 / 63 | 59% | +2.6% (-0.1%) | +2.1% | +0.5% | +2.7% |
| Bullish Engulfing BUY | mts_jump_1d + clean_events | 42 / 66 | 55% | +0.6% (-1.5%) | +1.3% | +3.6% | +2.1% |
| Bullish Engulfing BUY | mts_jump_1d | 42 / 66 | 55% | +0.6% (-1.5%) | +1.3% | +3.6% | +2.1% |
| Phase D STANDARD | sector_retail_buying_3d + clean_events | 31 / 49 | 45% | -2.4% (-4.5%) | +2.0% | +6.0% | +2.1% |
| Phase D STANDARD | sector_retail_buying_3d | 31 / 49 | 45% | -2.4% (-4.5%) | +2.0% | +6.0% | +2.1% |
| Bullish Engulfing BUY | mts_jump_1d + not_follows_kse | 38 / 39 | 54% | +0.6% (-1.5%) | +0.6% | +4.0% | +2.1% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + sector_retail_buying_3d | 40 / 61 | 61% | +1.9% (-0.1%) | +2.4% | +0.8% | +2.1% |
| OWN setups | mts_flat_or_shrinking + second_signal_5d | 120 / 180 | 57% | +1.1% (-0.9%) | +2.1% | +1.0% | +2.0% |
| Bullish Engulfing BUY | mts_jump_1d + sector_lagging | 33 / 59 | 53% | +0.4% (-1.5%) | +1.1% | +3.0% | +1.9% |
| Bullish Engulfing BUY | mts_fresh_cheap + clean_events | 31 / 46 | 52% | +0.4% (-1.5%) | +0.5% | +3.3% | +1.8% |
| Bullish Engulfing BUY | mts_fresh_cheap | 31 / 46 | 52% | +0.4% (-1.5%) | +0.5% | +3.3% | +1.8% |
| Bullish Engulfing BUY | mts_fresh_cheap + mts_jump_1d | 31 / 46 | 52% | +0.4% (-1.5%) | +0.5% | +3.3% | +1.8% |
| Bullish Engulfing BUY | mts_flat_or_shrinking + not_follows_kse | 101 / 78 | 51% | +0.2% (-1.5%) | +0.9% | +0.7% | +1.7% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + clean_events | 97 / 139 | 57% | +1.5% (-0.1%) | +1.9% | +0.7% | +1.7% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking | 97 / 139 | 57% | +1.5% (-0.1%) | +1.9% | +0.7% | +1.7% |
| MACD+EMA200 Bullish BUY | mfs_falling_5d + sector_retail_buying_3d | 33 / 82 | 54% | +1.3% (-0.4%) | +0.4% | +1.1% | +1.6% |
| ALL SIGNALS | mts_expensive + mfs_falling_5d | 51 / 91 | 56% | +0.8% (-0.9%) | +1.4% | +1.1% | +1.6% |
| Bullish Engulfing BUY | mts_flat_or_shrinking + sector_lagging | 80 / 128 | 51% | +0.1% (-1.5%) | +0.5% | +1.6% | +1.6% |
| Bullish Engulfing BUY | mts_flat_or_shrinking + second_signal_5d | 33 / 36 | 50% | +0.1% (-1.5%) | +1.6% | +0.7% | +1.5% |
| ALL SIGNALS | mts_flat_or_shrinking + second_signal_5d | 354 / 536 | 54% | +0.7% (-0.9%) | +1.7% | +0.7% | +1.5% |
| Bullish Engulfing BUY | mts_flat_or_shrinking + sector_smart_buying_3d | 61 / 65 | 51% | +0.0% (-1.5%) | +0.5% | +2.7% | +1.5% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + sector_lagging | 84 / 126 | 57% | +1.3% (-0.1%) | +1.9% | +0.9% | +1.5% |
| ALL SIGNALS | mts_flat_or_shrinking + mts_expensive | 47 / 81 | 57% | +0.5% (-0.9%) | +0.7% | +0.9% | +1.4% |
| ALL SIGNALS | mts_flat_or_shrinking + sector_retail_buying_3d | 271 / 488 | 53% | +0.5% (-0.9%) | +1.2% | +1.0% | +1.4% |
| ALL SIGNALS | mts_expensive + sector_smart_buying_3d | 68 / 113 | 54% | +0.5% (-0.9%) | +0.8% | +1.2% | +1.4% |
| ALL SIGNALS | mts_flat_or_shrinking + offmkt_companies_selling | 354 / 41 | 54% | +0.5% (-0.9%) | +1.0% | +1.2% | +1.4% |
| ALL SIGNALS | mts_expensive + second_signal_5d | 62 / 119 | 52% | +0.5% (-0.9%) | +0.8% | +1.4% | +1.4% |
| ALL SIGNALS | mts_flat_or_shrinking + sector_lagging | 556 / 889 | 52% | +0.5% (-0.9%) | +1.2% | +0.9% | +1.4% |
| Phase D STANDARD | sector_retail_buying_3d + not_follows_kse | 31 / 48 | 44% | -3.2% (-4.5%) | +1.8% | +6.0% | +1.3% |
| ALL SIGNALS | mts_expensive + sector_lagging | 90 / 173 | 51% | +0.4% (-0.9%) | +0.9% | +1.4% | +1.3% |
| ALL SIGNALS | mts_flat_or_shrinking + clean_events | 659 / 1007 | 51% | +0.3% (-0.9%) | +1.1% | +0.7% | +1.2% |
| ALL SIGNALS | mts_flat_or_shrinking | 659 / 1007 | 51% | +0.3% (-0.9%) | +1.1% | +0.7% | +1.2% |
| ALL SIGNALS | mts_flat_or_shrinking + not_follows_kse | 624 / 451 | 52% | +0.3% (-0.9%) | +0.9% | +0.8% | +1.2% |
| ALL SIGNALS | mts_flat_or_shrinking + mfs_falling_5d | 374 / 556 | 51% | +0.3% (-0.9%) | +0.8% | +0.6% | +1.2% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + sector_smart_buying_3d | 59 / 72 | 54% | +1.0% (-0.1%) | +1.8% | +1.1% | +1.2% |
| Bullish Engulfing BUY | mts_flat_or_shrinking | 105 / 148 | 49% | -0.3% (-1.5%) | +0.1% | +0.7% | +1.2% |
| Bullish Engulfing BUY | mts_flat_or_shrinking + clean_events | 105 / 148 | 49% | -0.3% (-1.5%) | +0.1% | +0.7% | +1.2% |
| OBV+MFI BUY | mfs_falling_5d + sector_lagging | 33 / 72 | 51% | +0.4% (-0.7%) | +1.3% | +2.7% | +1.1% |
| ALL SIGNALS | mts_fresh_cheap + mfs_falling_5d | 94 / 157 | 52% | +0.2% (-0.9%) | +0.9% | +0.8% | +1.1% |
| OWN setups | mts_flat_or_shrinking + sector_lagging | 217 / 331 | 51% | +0.2% (-0.9%) | +1.3% | +1.0% | +1.1% |

## Robustly harmful combinations (avoid)

| Family | Combination | n 2024 / 2025-26 | Win 25-26 | Median 25-26 (base) | Mean 25-26 | Edge 2024 | Edge 2025-26 |
|---|---|---|---|---|---|---|---|
| MACD+EMA200 Bullish BUY | offmkt_broker_selling + sector_smart_buying_3d | 40 / 32 | 25% | -5.8% (-0.4%) | -3.9% | -0.8% | -5.4% |
| Wyckoff 1.0 READY | offmkt_broker_selling + sector_retail_buying_3d | 90 / 34 | 29% | -5.0% (-0.1%) | -2.9% | -1.4% | -4.9% |
| Wyckoff 1.0 READY | offmkt_broker_selling + sector_smart_selling_3d | 97 / 36 | 33% | -4.7% (-0.1%) | -2.6% | -1.4% | -4.6% |
| Bullish Engulfing BUY | offmkt_companies_buying + sector_smart_buying_3d | 92 / 37 | 19% | -5.6% (-1.5%) | -5.4% | -1.4% | -4.1% |
| ALL SIGNALS | offmkt_broker_selling + sector_retail_buying_3d | 669 / 227 | 33% | -4.7% (-0.9%) | -3.0% | -0.6% | -3.8% |
| Wyckoff 1.0 READY | offmkt_broker_selling + sector_lagging | 155 / 81 | 33% | -3.9% (-0.1%) | -2.3% | -1.0% | -3.8% |
| Wyckoff 1.0 READY | mfs_falling_5d + offmkt_broker_selling | 75 / 31 | 26% | -3.9% (-0.1%) | -2.4% | -1.4% | -3.8% |
| OWN setups | offmkt_companies_buying + sector_smart_selling_3d | 168 / 57 | 37% | -4.7% (-0.9%) | -3.2% | -1.4% | -3.8% |
| Wyckoff 1.0 READY | offmkt_companies_buying + sector_lagging | 120 / 67 | 25% | -3.8% (-0.1%) | -2.8% | -0.8% | -3.7% |
| Wyckoff 1.0 READY | offmkt_companies_buying + not_follows_kse | 139 / 71 | 25% | -3.8% (-0.1%) | -3.3% | -1.0% | -3.7% |
| Wyckoff 1.0 READY | offmkt_companies_buying | 142 / 73 | 26% | -3.8% (-0.1%) | -3.0% | -0.8% | -3.7% |
| Wyckoff 1.0 READY | offmkt_companies_buying + clean_events | 142 / 73 | 26% | -3.8% (-0.1%) | -3.0% | -0.8% | -3.7% |
| Wyckoff 1.0 READY | offmkt_broker_selling + not_follows_kse | 168 / 87 | 32% | -3.8% (-0.1%) | -2.8% | -1.0% | -3.7% |
| Wyckoff 1.0 READY | offmkt_broker_selling | 175 / 90 | 33% | -3.8% (-0.1%) | -2.5% | -1.0% | -3.6% |
| Wyckoff 1.0 READY | offmkt_broker_selling + clean_events | 175 / 90 | 33% | -3.8% (-0.1%) | -2.5% | -1.0% | -3.6% |
| Wyckoff 1.0 READY | offmkt_broker_selling + second_signal_5d | 167 / 89 | 34% | -3.8% (-0.1%) | -2.4% | -1.0% | -3.6% |
| Bullish Engulfing BUY | offmkt_broker_buying + sector_smart_buying_3d | 152 / 36 | 25% | -4.9% (-1.5%) | -3.7% | -1.0% | -3.4% |
| Bullish Engulfing BUY | offmkt_companies_buying + clean_events | 168 / 61 | 25% | -4.7% (-1.5%) | -4.4% | -1.0% | -3.2% |
| Bullish Engulfing BUY | offmkt_companies_buying | 168 / 61 | 25% | -4.7% (-1.5%) | -4.4% | -1.0% | -3.2% |
| Bullish Engulfing BUY | offmkt_companies_buying + not_follows_kse | 164 / 59 | 24% | -4.7% (-1.5%) | -4.7% | -0.9% | -3.2% |
| Bullish Engulfing BUY | offmkt_broker_buying + sector_lagging | 213 / 54 | 28% | -4.6% (-1.5%) | -3.0% | -0.6% | -3.2% |
| Bullish Engulfing BUY | sector_smart_buying_3d + sector_leading | 43 / 75 | 37% | -4.5% (-1.5%) | -1.4% | -0.8% | -3.0% |
| Wyckoff 2.0 STRONG ACCUMULATION | offmkt_companies_buying + not_follows_kse | 62 / 46 | 26% | -4.1% (-1.3%) | -2.2% | -0.6% | -2.8% |
| OWN setups | offmkt_broker_selling + sector_lagging | 451 / 190 | 31% | -3.6% (-0.9%) | -2.6% | -0.5% | -2.6% |
| Bullish Engulfing BUY | offmkt_companies_buying + sector_lagging | 130 / 56 | 27% | -4.1% (-1.5%) | -3.9% | -1.0% | -2.6% |

## Wyckoff 1.0 (READY / EXTREME) with every condition - all tested, best first

| Family | Combination | n 2024 / 2025-26 | Win 25-26 | Median 25-26 (base) | Mean 25-26 | Edge 2024 | Edge 2025-26 |
|---|---|---|---|---|---|---|---|
| Wyckoff 1.0 READY | mts_jump_1d + not_follows_kse | 38 / 39 | 69% | +2.8% (-0.1%) | +4.1% | -1.4% | +3.0% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + not_follows_kse | 93 / 63 | 59% | +2.6% (-0.1%) | +2.1% | +0.5% | +2.7% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + sector_retail_buying_3d | 40 / 61 | 61% | +1.9% (-0.1%) | +2.4% | +0.8% | +2.1% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + sector_smart_selling_3d | 38 / 67 | 60% | +1.8% (-0.1%) | +2.0% | -0.1% | +1.9% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + clean_events | 97 / 139 | 57% | +1.5% (-0.1%) | +1.9% | +0.7% | +1.7% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking | 97 / 139 | 57% | +1.5% (-0.1%) | +1.9% | +0.7% | +1.7% |
| Wyckoff 1.0 READY | mts_jump_1d | 44 / 91 | 63% | +1.5% (-0.1%) | +2.8% | -1.8% | +1.6% |
| Wyckoff 1.0 READY | mts_jump_1d + clean_events | 44 / 91 | 63% | +1.5% (-0.1%) | +2.8% | -1.8% | +1.6% |
| Wyckoff 1.0 READY | mts_jump_1d + second_signal_5d | 41 / 85 | 62% | +1.4% (-0.1%) | +2.9% | -2.0% | +1.5% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + sector_lagging | 84 / 126 | 57% | +1.3% (-0.1%) | +1.9% | +0.9% | +1.5% |
| Wyckoff 1.0 READY | mts_fresh_cheap + clean_events | 30 / 66 | 62% | +1.3% (-0.1%) | +2.6% | -2.9% | +1.5% |
| Wyckoff 1.0 READY | mts_fresh_cheap + mts_jump_1d | 30 / 66 | 62% | +1.3% (-0.1%) | +2.6% | -2.9% | +1.5% |
| Wyckoff 1.0 READY | mts_fresh_cheap | 30 / 66 | 62% | +1.3% (-0.1%) | +2.6% | -2.9% | +1.5% |
| Wyckoff 1.0 READY | mts_jump_1d + sector_lagging | 39 / 83 | 60% | +1.2% (-0.1%) | +2.2% | -2.0% | +1.3% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + sector_smart_buying_3d | 59 / 72 | 54% | +1.0% (-0.1%) | +1.8% | +1.1% | +1.2% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + mfs_falling_5d | 49 / 79 | 56% | +1.0% (-0.1%) | +1.5% | +0.2% | +1.1% |
| Wyckoff 1.0 READY | mfs_rising_5d + sector_smart_selling_3d | 57 / 170 | 55% | +0.9% (-0.1%) | +1.9% | -1.0% | +1.0% |
| Wyckoff 1.0 READY | mfs_falling_5d + sector_retail_buying_3d | 72 / 226 | 53% | +0.9% (-0.1%) | +1.6% | -0.4% | +1.0% |
| Wyckoff 1.0 READY | mts_flat_or_shrinking + second_signal_5d | 88 / 128 | 55% | +0.7% (-0.1%) | +1.6% | +0.6% | +0.9% |
| Wyckoff 1.0 EXTREME | mfs_falling_5d + not_follows_kse | 47 / 55 | 45% | -0.3% (-1.1%) | +0.7% | +0.0% | +0.9% |
| Wyckoff 1.0 READY | not_follows_kse + sector_leading | 45 / 104 | 52% | +0.6% (-0.1%) | +3.1% | -1.0% | +0.7% |
| Wyckoff 1.0 READY | sector_smart_selling_3d + sector_leading | 31 / 69 | 51% | +0.6% (-0.1%) | +2.0% | -1.0% | +0.7% |
| Wyckoff 1.0 READY | mfs_falling_5d + sector_smart_selling_3d | 81 / 222 | 51% | +0.5% (-0.1%) | +1.1% | -0.3% | +0.6% |
| Wyckoff 1.0 READY | sector_smart_selling_3d + clean_events | 187 / 593 | 52% | +0.4% (-0.1%) | +1.6% | -0.6% | +0.5% |
| Wyckoff 1.0 READY | sector_smart_selling_3d | 187 / 593 | 52% | +0.4% (-0.1%) | +1.6% | -0.6% | +0.5% |
| Wyckoff 1.0 READY | mfs_falling_5d | 178 / 436 | 51% | +0.4% (-0.1%) | +2.3% | -0.2% | +0.5% |
| Wyckoff 1.0 READY | mfs_falling_5d + clean_events | 178 / 436 | 51% | +0.4% (-0.1%) | +2.3% | -0.2% | +0.5% |
| Wyckoff 1.0 READY | sector_smart_selling_3d + sector_lagging | 156 / 524 | 52% | +0.4% (-0.1%) | +1.5% | -0.4% | +0.5% |
| Wyckoff 1.0 READY | sector_smart_selling_3d + second_signal_5d | 176 / 556 | 52% | +0.4% (-0.1%) | +1.5% | -0.5% | +0.5% |
| Wyckoff 1.0 READY | mfs_falling_5d + sector_lagging | 158 / 392 | 51% | +0.3% (-0.1%) | +2.1% | -0.5% | +0.4% |
| Wyckoff 1.0 READY | mfs_falling_5d + sector_smart_buying_3d | 97 / 214 | 51% | +0.3% (-0.1%) | +3.5% | +0.2% | +0.4% |
| Wyckoff 1.0 EXTREME | sector_smart_buying_3d + sector_lagging | 41 / 99 | 46% | -0.8% (-1.1%) | +1.6% | +1.9% | +0.3% |
| Wyckoff 1.0 READY | sector_smart_selling_3d + not_follows_kse | 179 / 452 | 50% | +0.2% (-0.1%) | +1.4% | -0.4% | +0.3% |
| Wyckoff 1.0 EXTREME | sector_smart_buying_3d + second_signal_5d | 39 / 96 | 46% | -0.8% (-1.1%) | +1.9% | +1.5% | +0.3% |
| Wyckoff 1.0 EXTREME | sector_retail_buying_3d + not_follows_kse | 37 / 79 | 48% | -0.8% (-1.1%) | +1.0% | -1.9% | +0.3% |
| Wyckoff 1.0 READY | sector_retail_buying_3d + sector_lagging | 158 / 539 | 51% | +0.1% (-0.1%) | +1.2% | -0.4% | +0.3% |
| Wyckoff 1.0 READY | sector_retail_buying_3d + second_signal_5d | 175 / 565 | 51% | +0.1% (-0.1%) | +1.3% | -0.3% | +0.3% |
| Wyckoff 1.0 READY | sector_retail_buying_3d | 187 / 603 | 51% | +0.1% (-0.1%) | +1.4% | -0.4% | +0.3% |
| Wyckoff 1.0 READY | sector_retail_buying_3d + clean_events | 187 / 603 | 51% | +0.1% (-0.1%) | +1.4% | -0.4% | +0.3% |
| Wyckoff 1.0 EXTREME | mfs_falling_5d + clean_events | 48 / 76 | 43% | -0.9% (-1.1%) | +0.3% | +0.1% | +0.2% |

Off-market conditions are market-wide (same value for every stock that day). Historical tendencies, not guarantees.
