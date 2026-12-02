# NCCPL leverage (MTS/MFS) + FIPI/LIPI reverse-engineering backtest

Offline research. Entry t+1 open, 0.35% round trip, MTS carry `(rate/100)*(h/365)*0.85` on leveraged cohorts, exit at the close of t+h. One event per symbol per cohort per 14 days. Out-of-sample split 2024 vs 2025-26.

## Data coverage

- daily: 251,243 rows, 2021-11-30..2026-12-01
- meetings: 10,453 rows
- titles: 913 rows, 2025-07-01..2026-11-27
- hourly: 768,358 rows
- signals: 23,146 rows, 2021-12-07..2026-12-01
- mts: 44,473 rows, 2024-01-01..2026-11-30
- mfs: 223,721 rows, 2024-01-01..2026-11-30
- fipi: 64,443 rows, 2024-01-01..2026-11-30

## Events per cohort (t+14)

| Cohort | Events |
|---|---|
| BASE_all_liquid_days(sample) | 8429 |
| TECH_setup_raw | 4259 |
| Broker_Retail_Crowding(proxy) | 3139 |
| MTS_book_present_any_day(sample) | 2675 |
| Release_Spike_Pressure(t-1..t+2 proxy) | 2088 |
| LowRate_Clean_Open | 1888 |
| LowRate_Clean_Open-noTECH | 1714 |
| FourKey_Confluence | 1521 |
| Forced_Release_Unwind | 1465 |
| TECH_setup_with_KillSwitch | 728 |
| H1_Institutional_Absorption | 696 |
| LowRate_Clean_Open+TECH | 508 |
| H1_Retail_Margin_Trap | 426 |
| HighRate_Aggressive_Open | 389 |
| HighRate_Aggressive_Open-noTECH | 342 |
| HighRate_Aggressive_Open+TECH | 96 |

## Median net return - ALL

| Cohort | t+3 | t+5 | t+10 | t+14 | t+20 | t+30 | t+55 |
|---|---|---|---|---|---|---|---|
| BASE_all_liquid_days(sample) | -0.9% | -1.0% | -1.3% | -0.9% | -0.8% | -0.2% | +0.4% |
| Broker_Retail_Crowding(proxy) | -1.3% | -1.4% | -1.3% | -1.1% | -1.0% | -0.7% | -0.4% |
| Forced_Release_Unwind | -0.6% | -0.7% | -0.6% | -0.3% | +0.2% | +0.9% | +3.2% |
| FourKey_Confluence | -1.1% | -1.0% | -0.8% | -0.9% | -0.4% | -0.5% | -0.4% |
| H1_Institutional_Absorption | -1.0% | -1.0% | -0.9% | -0.6% | -0.1% | +0.3% | +1.6% |
| H1_Retail_Margin_Trap | -1.1% | -1.3% | -1.2% | -1.1% | -1.3% | -1.1% | -0.8% |
| HighRate_Aggressive_Open | -1.0% | -1.2% | -1.7% | -1.7% | -1.7% | -3.0% | -4.6% |
| HighRate_Aggressive_Open+TECH | -1.1% | -1.6% | -2.7% | -2.4% | -2.9% | -4.4% | -6.4% |
| HighRate_Aggressive_Open-noTECH | -1.1% | -1.2% | -1.2% | -1.7% | -1.7% | -3.0% | -5.0% |
| LowRate_Clean_Open | -0.7% | -0.9% | -1.1% | -1.0% | -0.3% | -0.0% | +1.4% |
| LowRate_Clean_Open+TECH | -1.0% | -1.4% | -1.5% | -1.0% | -0.6% | -0.1% | +1.8% |
| LowRate_Clean_Open-noTECH | -0.8% | -0.8% | -1.1% | -1.1% | -0.4% | -0.2% | +1.1% |
| MTS_book_present_any_day(sample) | -0.7% | -0.9% | -1.0% | -0.3% | -0.2% | +0.9% | +2.2% |
| Release_Spike_Pressure(t-1..t+2 proxy) | -0.7% | -0.6% | -0.6% | -0.2% | +0.3% | +0.8% | +2.6% |
| TECH_setup_raw | -1.3% | -1.3% | -1.2% | -1.1% | -0.8% | -0.5% | +0.2% |
| TECH_setup_with_KillSwitch | -1.7% | -2.6% | -3.3% | -2.9% | -3.0% | -1.7% | +2.5% |

## Win rate - ALL

| Cohort | t+3 | t+5 | t+10 | t+14 | t+20 | t+30 | t+55 |
|---|---|---|---|---|---|---|---|
| BASE_all_liquid_days(sample) | 39% | 40% | 42% | 45% | 46% | 50% | 51% |
| Broker_Retail_Crowding(proxy) | 36% | 39% | 43% | 44% | 46% | 48% | 49% |
| Forced_Release_Unwind | 41% | 43% | 46% | 48% | 51% | 54% | 59% |
| FourKey_Confluence | 39% | 41% | 46% | 46% | 49% | 48% | 49% |
| H1_Institutional_Absorption | 37% | 41% | 45% | 46% | 50% | 51% | 55% |
| H1_Retail_Margin_Trap | 35% | 37% | 40% | 43% | 44% | 46% | 49% |
| HighRate_Aggressive_Open | 39% | 38% | 41% | 40% | 41% | 38% | 37% |
| HighRate_Aggressive_Open+TECH | 33% | 30% | 32% | 38% | 32% | 35% | 33% |
| HighRate_Aggressive_Open-noTECH | 39% | 38% | 43% | 40% | 43% | 37% | 35% |
| LowRate_Clean_Open | 40% | 41% | 43% | 46% | 49% | 50% | 53% |
| LowRate_Clean_Open+TECH | 35% | 38% | 42% | 44% | 47% | 50% | 52% |
| LowRate_Clean_Open-noTECH | 40% | 41% | 43% | 45% | 48% | 49% | 52% |
| MTS_book_present_any_day(sample) | 40% | 41% | 43% | 48% | 49% | 53% | 55% |
| Release_Spike_Pressure(t-1..t+2 proxy) | 42% | 43% | 47% | 48% | 51% | 53% | 57% |
| TECH_setup_raw | 36% | 39% | 43% | 44% | 47% | 48% | 50% |
| TECH_setup_with_KillSwitch | 32% | 31% | 34% | 38% | 40% | 44% | 54% |

## Median net return - 2024

| Cohort | t+3 | t+5 | t+10 | t+14 | t+20 | t+30 | t+55 |
|---|---|---|---|---|---|---|---|
| BASE_all_liquid_days(sample) | -0.6% | -0.9% | -0.9% | -0.2% | -0.0% | +1.4% | +4.1% |
| Broker_Retail_Crowding(proxy) | -1.3% | -0.9% | -1.5% | -1.1% | -1.1% | -0.8% | +2.7% |
| Forced_Release_Unwind | -0.4% | -0.5% | -0.0% | +0.2% | +1.8% | +2.2% | +7.1% |
| FourKey_Confluence | +0.2% | +0.7% | +2.2% | +1.7% | +4.4% | +7.9% | +14.8% |
| H1_Institutional_Absorption | -1.1% | -1.0% | -0.1% | +0.2% | +1.4% | +2.1% | +7.0% |
| H1_Retail_Margin_Trap | -1.6% | -1.5% | -1.7% | -1.7% | -1.6% | -2.3% | +1.7% |
| HighRate_Aggressive_Open | -0.5% | -0.5% | -0.8% | -1.6% | -0.4% | -1.3% | -1.3% |
| HighRate_Aggressive_Open+TECH | -0.9% | -0.7% | -2.7% | -2.0% | -2.3% | -4.4% | -2.8% |
| HighRate_Aggressive_Open-noTECH | -0.3% | -0.3% | -0.3% | -1.5% | +0.4% | -1.4% | -2.3% |
| LowRate_Clean_Open | -0.5% | -0.7% | -0.9% | -0.8% | +0.0% | +0.4% | +3.4% |
| LowRate_Clean_Open+TECH | -1.1% | -1.4% | -1.4% | -1.7% | -1.3% | -0.6% | +4.8% |
| LowRate_Clean_Open-noTECH | -0.5% | -0.7% | -1.0% | -0.7% | -0.1% | +0.2% | +3.1% |
| MTS_book_present_any_day(sample) | -0.6% | -0.8% | -0.6% | +0.3% | +0.3% | +2.4% | +5.1% |
| Release_Spike_Pressure(t-1..t+2 proxy) | -0.6% | -0.5% | -0.4% | +0.0% | +1.2% | +2.1% | +6.2% |
| TECH_setup_raw | -1.2% | -1.2% | -0.7% | -0.6% | -0.1% | +0.5% | +3.3% |
| TECH_setup_with_KillSwitch | -1.0% | -2.5% | -1.1% | +0.1% | +1.2% | +2.7% | +11.0% |

## Win rate - 2024

| Cohort | t+3 | t+5 | t+10 | t+14 | t+20 | t+30 | t+55 |
|---|---|---|---|---|---|---|---|
| BASE_all_liquid_days(sample) | 41% | 42% | 44% | 49% | 50% | 54% | 59% |
| Broker_Retail_Crowding(proxy) | 36% | 42% | 42% | 44% | 46% | 47% | 55% |
| Forced_Release_Unwind | 44% | 46% | 50% | 52% | 57% | 57% | 67% |
| FourKey_Confluence | 52% | 54% | 63% | 59% | 69% | 69% | 69% |
| H1_Institutional_Absorption | 38% | 42% | 50% | 51% | 55% | 59% | 65% |
| H1_Retail_Margin_Trap | 32% | 37% | 40% | 39% | 42% | 43% | 53% |
| HighRate_Aggressive_Open | 45% | 45% | 45% | 41% | 49% | 40% | 44% |
| HighRate_Aggressive_Open+TECH | 37% | 29% | 29% | 43% | 31% | 37% | 46% |
| HighRate_Aggressive_Open-noTECH | 46% | 48% | 49% | 40% | 50% | 40% | 40% |
| LowRate_Clean_Open | 41% | 42% | 45% | 46% | 50% | 51% | 56% |
| LowRate_Clean_Open+TECH | 35% | 39% | 44% | 38% | 46% | 50% | 57% |
| LowRate_Clean_Open-noTECH | 43% | 42% | 45% | 47% | 50% | 50% | 55% |
| MTS_book_present_any_day(sample) | 41% | 42% | 45% | 52% | 51% | 56% | 63% |
| Release_Spike_Pressure(t-1..t+2 proxy) | 42% | 44% | 48% | 50% | 54% | 57% | 64% |
| TECH_setup_raw | 39% | 42% | 46% | 46% | 50% | 51% | 58% |
| TECH_setup_with_KillSwitch | 38% | 31% | 43% | 51% | 53% | 59% | 70% |

## Median net return - 2025-26

| Cohort | t+3 | t+5 | t+10 | t+14 | t+20 | t+30 | t+55 |
|---|---|---|---|---|---|---|---|
| BASE_all_liquid_days(sample) | -1.0% | -1.1% | -1.5% | -1.2% | -1.3% | -0.7% | -1.1% |
| Broker_Retail_Crowding(proxy) | -1.4% | -1.4% | -1.2% | -1.1% | -1.0% | -0.6% | -1.7% |
| Forced_Release_Unwind | -0.7% | -0.8% | -0.8% | -0.9% | -0.4% | +0.5% | +1.1% |
| FourKey_Confluence | -1.2% | -1.2% | -1.1% | -1.2% | -1.0% | -1.4% | -1.7% |
| H1_Institutional_Absorption | -1.0% | -1.0% | -1.1% | -1.0% | -0.9% | -1.4% | -1.3% |
| H1_Retail_Margin_Trap | -0.9% | -1.2% | -1.1% | -0.8% | -1.1% | -0.6% | -1.6% |
| HighRate_Aggressive_Open | -1.4% | -1.3% | -1.7% | -2.0% | -2.8% | -3.7% | -6.6% |
| HighRate_Aggressive_Open+TECH | -1.1% | -2.1% | -2.7% | -2.7% | -2.9% | -4.4% | -7.7% |
| HighRate_Aggressive_Open-noTECH | -1.6% | -1.4% | -1.6% | -1.8% | -2.8% | -3.7% | -7.0% |
| LowRate_Clean_Open | -0.8% | -0.9% | -1.1% | -1.1% | -0.5% | -0.2% | +0.3% |
| LowRate_Clean_Open+TECH | -1.0% | -1.4% | -1.5% | -0.7% | -0.4% | -0.1% | -0.5% |
| LowRate_Clean_Open-noTECH | -0.9% | -0.9% | -1.1% | -1.3% | -0.6% | -0.3% | -0.1% |
| MTS_book_present_any_day(sample) | -0.8% | -0.9% | -1.2% | -0.7% | -0.4% | +0.2% | -0.2% |
| Release_Spike_Pressure(t-1..t+2 proxy) | -0.7% | -0.7% | -0.7% | -0.4% | -0.3% | +0.1% | +0.4% |
| TECH_setup_raw | -1.3% | -1.3% | -1.4% | -1.3% | -1.1% | -0.9% | -1.3% |
| TECH_setup_with_KillSwitch | -2.2% | -2.6% | -4.2% | -4.2% | -4.2% | -4.9% | -2.8% |

## Win rate - 2025-26

| Cohort | t+3 | t+5 | t+10 | t+14 | t+20 | t+30 | t+55 |
|---|---|---|---|---|---|---|---|
| BASE_all_liquid_days(sample) | 38% | 40% | 41% | 44% | 45% | 48% | 48% |
| Broker_Retail_Crowding(proxy) | 35% | 37% | 43% | 44% | 46% | 48% | 46% |
| Forced_Release_Unwind | 40% | 41% | 44% | 45% | 48% | 53% | 54% |
| FourKey_Confluence | 37% | 39% | 43% | 44% | 46% | 45% | 46% |
| H1_Institutional_Absorption | 37% | 40% | 42% | 43% | 46% | 45% | 47% |
| H1_Retail_Margin_Trap | 36% | 38% | 40% | 46% | 45% | 48% | 46% |
| HighRate_Aggressive_Open | 36% | 34% | 39% | 40% | 37% | 36% | 33% |
| HighRate_Aggressive_Open+TECH | 31% | 31% | 34% | 34% | 32% | 34% | 26% |
| HighRate_Aggressive_Open-noTECH | 37% | 34% | 40% | 40% | 39% | 36% | 33% |
| LowRate_Clean_Open | 39% | 41% | 42% | 46% | 48% | 49% | 51% |
| LowRate_Clean_Open+TECH | 36% | 37% | 41% | 46% | 48% | 50% | 49% |
| LowRate_Clean_Open-noTECH | 38% | 41% | 42% | 44% | 47% | 49% | 50% |
| MTS_book_present_any_day(sample) | 40% | 41% | 42% | 45% | 48% | 51% | 50% |
| Release_Spike_Pressure(t-1..t+2 proxy) | 41% | 42% | 46% | 47% | 49% | 50% | 52% |
| TECH_setup_raw | 35% | 38% | 41% | 43% | 46% | 47% | 47% |
| TECH_setup_with_KillSwitch | 28% | 30% | 28% | 31% | 34% | 36% | 43% |

## Median net return - KSE BULL

| Cohort | t+3 | t+5 | t+10 | t+14 | t+20 | t+30 | t+55 |
|---|---|---|---|---|---|---|---|
| BASE_all_liquid_days(sample) | -0.7% | -0.9% | -1.2% | -0.7% | -0.8% | -0.4% | -0.4% |
| Broker_Retail_Crowding(proxy) | -1.3% | -1.3% | -1.4% | -1.3% | -1.4% | -1.2% | -1.1% |
| Forced_Release_Unwind | -0.6% | -0.7% | -0.6% | -0.5% | -0.0% | +0.3% | +1.8% |
| FourKey_Confluence | -1.0% | -0.9% | -0.7% | -0.9% | -0.4% | -0.6% | -0.8% |
| H1_Institutional_Absorption | -1.0% | -1.0% | -0.8% | -0.5% | +0.0% | +0.4% | +1.5% |
| H1_Retail_Margin_Trap | -1.2% | -1.3% | -1.1% | -1.2% | -1.4% | -1.3% | -1.2% |
| HighRate_Aggressive_Open | -1.0% | -1.0% | -1.6% | -1.7% | -1.6% | -2.9% | -4.4% |
| HighRate_Aggressive_Open+TECH | -1.1% | -1.4% | -2.7% | -2.4% | -2.6% | -3.8% | -6.0% |
| HighRate_Aggressive_Open-noTECH | -1.0% | -1.1% | -1.0% | -1.7% | -1.6% | -3.0% | -4.6% |
| LowRate_Clean_Open | -0.8% | -0.9% | -1.2% | -1.2% | -0.4% | -0.4% | +0.3% |
| LowRate_Clean_Open+TECH | -1.1% | -1.4% | -1.5% | -1.2% | -0.6% | +0.1% | +0.6% |
| LowRate_Clean_Open-noTECH | -0.8% | -0.9% | -1.3% | -1.3% | -0.6% | -0.7% | +0.0% |
| MTS_book_present_any_day(sample) | -0.6% | -0.8% | -0.9% | -0.2% | -0.2% | +0.7% | +1.5% |
| Release_Spike_Pressure(t-1..t+2 proxy) | -0.7% | -0.7% | -0.6% | -0.4% | -0.0% | +0.5% | +1.9% |
| TECH_setup_raw | -1.3% | -1.2% | -1.2% | -1.1% | -0.9% | -0.6% | -0.4% |
| TECH_setup_with_KillSwitch | -1.5% | -2.5% | -3.4% | -3.2% | -3.2% | -1.4% | +2.3% |

## Win rate - KSE BULL

| Cohort | t+3 | t+5 | t+10 | t+14 | t+20 | t+30 | t+55 |
|---|---|---|---|---|---|---|---|
| BASE_all_liquid_days(sample) | 41% | 41% | 42% | 46% | 46% | 49% | 49% |
| Broker_Retail_Crowding(proxy) | 36% | 38% | 42% | 43% | 45% | 46% | 48% |
| Forced_Release_Unwind | 39% | 43% | 45% | 46% | 50% | 52% | 56% |
| FourKey_Confluence | 40% | 42% | 46% | 46% | 48% | 49% | 48% |
| H1_Institutional_Absorption | 38% | 41% | 45% | 47% | 50% | 51% | 54% |
| H1_Retail_Margin_Trap | 34% | 37% | 40% | 43% | 44% | 46% | 48% |
| HighRate_Aggressive_Open | 39% | 37% | 41% | 41% | 42% | 38% | 37% |
| HighRate_Aggressive_Open+TECH | 33% | 30% | 32% | 38% | 32% | 35% | 33% |
| HighRate_Aggressive_Open-noTECH | 39% | 38% | 44% | 41% | 43% | 38% | 36% |
| LowRate_Clean_Open | 39% | 40% | 42% | 44% | 48% | 49% | 51% |
| LowRate_Clean_Open+TECH | 35% | 38% | 42% | 42% | 48% | 50% | 51% |
| LowRate_Clean_Open-noTECH | 39% | 41% | 42% | 44% | 47% | 48% | 50% |
| MTS_book_present_any_day(sample) | 42% | 42% | 44% | 48% | 49% | 52% | 54% |
| Release_Spike_Pressure(t-1..t+2 proxy) | 41% | 42% | 46% | 47% | 50% | 52% | 55% |
| TECH_setup_raw | 37% | 39% | 43% | 44% | 47% | 48% | 49% |
| TECH_setup_with_KillSwitch | 34% | 30% | 33% | 38% | 41% | 46% | 53% |

## Leverage & flows as NOISE on technical setups (t+14, net)

Each row: technical-setup trades taken while the condition was TRUE vs FALSE. Verdict needs a median gap of at least 0.5 percentage points in the same direction in BOTH 2024 and 2025-26. MTS/MFS conditions are compared only among stocks with an open MTS book (like with like); flow conditions use all liquid stocks.

| Condition | n TRUE / FALSE | Win TRUE / FALSE | Median TRUE / FALSE | 2024 gap | 2025-26 gap | Verdict |
|---|---|---|---|---|---|---|
| mts_crowded (>= 2% of market-wide MTS book) | 355 / 1049 | 52% / 44% | +0.3% / -0.9% | +0.4% | +1.4% | no clear effect |
| mts_release_spike (release > 3x 20d median) | 319 / 1085 | 48% / 46% | -0.6% / -0.6% | +1.6% | -0.8% | no clear effect |
| mts_forced_unwind (release > 2x new MTS) | 326 / 1078 | 49% / 45% | -0.2% / -0.8% | +0.8% | +0.3% | no clear effect |
| mts_expensive (rate >= +300bps over median) | 130 / 1274 | 43% / 47% | -1.4% / -0.5% | -0.3% | -1.5% | no clear effect |
| mts_surge_1d (open MTS +5% d/d) | 387 / 1017 | 42% / 48% | -1.2% / -0.4% | -1.2% | -0.8% | SKIP when TRUE (noise) |
| mts_shrinking_3d (open MTS -5% in 3d) | 446 / 958 | 48% / 45% | -0.3% / -0.8% | +0.8% | +0.1% | no clear effect |
| mfs_surge_5d (+10%) | 420 / 984 | 46% / 46% | -0.5% / -0.6% | -0.3% | +0.2% | no clear effect |
| sector_smart_money_selling_3d | 2164 / 2095 | 46% / 43% | -0.8% / -1.3% | -0.8% | +1.0% | no clear effect |
| sector_retail_buying_3d (retail net > 0) | 2286 / 1973 | 46% / 42% | -0.8% / -1.4% | +0.5% | +0.7% | no clear effect |
| sector_broker_prop_buying_3d | 2146 / 2113 | 44% / 45% | -1.2% / -1.1% | -0.6% | +0.1% | no clear effect |
| sector_smart_selling_and_retail_buying | 1792 / 2467 | 46% / 43% | -0.7% / -1.3% | -0.2% | +0.9% | no clear effect |

## Mean net return - ALL

| Cohort | t+3 | t+5 | t+10 | t+14 | t+20 | t+30 | t+55 |
|---|---|---|---|---|---|---|---|
| BASE_all_liquid_days(sample) | -0.4% | -0.2% | +0.1% | +0.8% | +1.7% | +3.3% | +6.6% |
| Broker_Retail_Crowding(proxy) | -0.8% | -0.4% | +0.3% | +0.9% | +1.3% | +2.5% | +4.7% |
| Forced_Release_Unwind | -0.3% | -0.2% | +0.4% | +0.8% | +1.5% | +2.7% | +6.2% |
| FourKey_Confluence | -0.5% | +0.0% | +1.0% | +1.6% | +2.3% | +3.8% | +6.6% |
| H1_Institutional_Absorption | -0.5% | -0.1% | +0.3% | +0.9% | +1.9% | +2.7% | +6.3% |
| H1_Retail_Margin_Trap | -0.6% | -0.5% | -0.5% | +0.1% | +0.1% | +1.4% | +3.8% |
| HighRate_Aggressive_Open | -0.7% | -0.6% | -1.1% | -1.1% | -1.6% | -2.4% | -2.5% |
| HighRate_Aggressive_Open+TECH | -0.8% | -1.3% | -1.4% | -1.8% | -2.5% | -2.4% | -2.1% |
| HighRate_Aggressive_Open-noTECH | -0.9% | -0.7% | -1.0% | -1.0% | -1.6% | -2.7% | -3.0% |
| LowRate_Clean_Open | -0.4% | -0.2% | -0.0% | +0.4% | +0.7% | +1.8% | +4.2% |
| LowRate_Clean_Open+TECH | -0.6% | -0.4% | -0.2% | +0.4% | +0.7% | +2.0% | +5.0% |
| LowRate_Clean_Open-noTECH | -0.4% | -0.3% | -0.1% | +0.2% | +0.7% | +1.8% | +4.0% |
| MTS_book_present_any_day(sample) | -0.4% | -0.2% | -0.0% | +0.5% | +1.3% | +2.6% | +5.3% |
| Release_Spike_Pressure(t-1..t+2 proxy) | -0.2% | -0.0% | +0.6% | +1.1% | +1.7% | +2.8% | +6.2% |
| TECH_setup_raw | -0.8% | -0.3% | +0.4% | +1.2% | +2.1% | +3.3% | +6.8% |
| TECH_setup_with_KillSwitch | -1.6% | -2.2% | -2.5% | -1.6% | -0.3% | +1.8% | +9.7% |

## Average max drawdown - ALL

| Cohort | t+3 | t+5 | t+10 | t+14 | t+20 | t+30 | t+55 |
|---|---|---|---|---|---|---|---|
| BASE_all_liquid_days(sample) | -4.2% | -5.3% | -7.4% | -8.6% | -10.0% | -11.8% | -15.0% |
| Broker_Retail_Crowding(proxy) | -4.3% | -5.4% | -7.1% | -8.2% | -9.5% | -11.1% | -14.5% |
| Forced_Release_Unwind | -3.2% | -4.2% | -5.8% | -6.8% | -7.9% | -9.4% | -11.6% |
| FourKey_Confluence | -3.9% | -4.8% | -6.4% | -7.5% | -9.1% | -11.1% | -15.1% |
| H1_Institutional_Absorption | -3.1% | -3.8% | -5.2% | -6.1% | -7.2% | -8.6% | -11.3% |
| H1_Retail_Margin_Trap | -3.0% | -3.8% | -5.5% | -6.2% | -7.3% | -8.7% | -11.4% |
| HighRate_Aggressive_Open | -3.6% | -4.5% | -6.5% | -7.7% | -9.1% | -10.7% | -14.1% |
| HighRate_Aggressive_Open+TECH | -3.1% | -4.0% | -5.6% | -6.7% | -8.0% | -9.6% | -13.3% |
| HighRate_Aggressive_Open-noTECH | -3.7% | -4.6% | -6.7% | -7.9% | -9.3% | -11.1% | -14.5% |
| LowRate_Clean_Open | -3.1% | -4.0% | -5.5% | -6.3% | -7.4% | -8.8% | -11.1% |
| LowRate_Clean_Open+TECH | -3.1% | -3.8% | -5.2% | -6.0% | -7.0% | -8.3% | -10.8% |
| LowRate_Clean_Open-noTECH | -3.1% | -4.1% | -5.6% | -6.5% | -7.5% | -9.0% | -11.2% |
| MTS_book_present_any_day(sample) | -3.2% | -4.1% | -5.9% | -6.8% | -8.0% | -9.5% | -11.9% |
| Release_Spike_Pressure(t-1..t+2 proxy) | -3.1% | -3.9% | -5.5% | -6.3% | -7.3% | -8.8% | -11.2% |
| TECH_setup_raw | -4.1% | -5.0% | -6.7% | -7.8% | -9.1% | -10.9% | -14.2% |
| TECH_setup_with_KillSwitch | -4.6% | -6.2% | -8.8% | -10.0% | -11.2% | -13.0% | -15.1% |

## Mean return vs KSE-100 (gross) - ALL

| Cohort | t+3 | t+5 | t+10 | t+14 | t+20 | t+30 | t+55 |
|---|---|---|---|---|---|---|---|
| BASE_all_liquid_days(sample) | -0.6% | -0.7% | -0.7% | -0.8% | -0.9% | -0.9% | -1.0% |
| Broker_Retail_Crowding(proxy) | -0.7% | -0.7% | -0.8% | -0.8% | -1.3% | -1.3% | -2.3% |
| Forced_Release_Unwind | -0.5% | -0.6% | -0.7% | -0.9% | -1.2% | -1.6% | -2.9% |
| FourKey_Confluence | -0.4% | -0.4% | -0.2% | -0.1% | -0.1% | +0.3% | +0.3% |
| H1_Institutional_Absorption | -0.6% | -0.7% | -0.9% | -1.2% | -1.3% | -2.0% | -2.7% |
| H1_Retail_Margin_Trap | -0.7% | -0.9% | -1.3% | -1.4% | -2.0% | -2.2% | -2.8% |
| HighRate_Aggressive_Open | -0.7% | -0.9% | -1.6% | -1.9% | -2.9% | -4.5% | -7.4% |
| HighRate_Aggressive_Open+TECH | -0.7% | -1.3% | -1.6% | -2.5% | -3.3% | -4.2% | -6.9% |
| HighRate_Aggressive_Open-noTECH | -0.7% | -0.8% | -1.5% | -1.8% | -2.7% | -4.4% | -7.3% |
| LowRate_Clean_Open | -0.4% | -0.4% | -0.7% | -0.9% | -1.0% | -1.3% | -2.3% |
| LowRate_Clean_Open+TECH | -0.6% | -0.6% | -1.1% | -1.1% | -1.5% | -1.7% | -2.1% |
| LowRate_Clean_Open-noTECH | -0.4% | -0.4% | -0.7% | -0.9% | -0.9% | -1.3% | -2.3% |
| MTS_book_present_any_day(sample) | -0.5% | -0.7% | -0.9% | -1.2% | -1.4% | -1.8% | -3.0% |
| Release_Spike_Pressure(t-1..t+2 proxy) | -0.4% | -0.5% | -0.7% | -1.0% | -1.4% | -1.9% | -3.0% |
| TECH_setup_raw | -0.8% | -0.8% | -0.7% | -0.7% | -0.5% | -0.8% | -1.2% |
| TECH_setup_with_KillSwitch | -1.3% | -2.0% | -2.8% | -2.7% | -2.4% | -2.2% | -2.1% |

## Filter verdicts at t+14 (median net vs baseline, both periods)

Baseline = weekly sample of MTS-eligible stocks for MTS cohorts, of all liquid stocks otherwise.

| Cohort | n | Win | Median net | Edge 2024 | Edge 2025-26 | Verdict |
|---|---|---|---|---|---|---|
| FourKey_Confluence | 1521 | 46% | -0.9% | +1.9% | -0.0% | MIXED / not stable |
| H1_Institutional_Absorption | 696 | 46% | -0.6% | +0.3% | +0.1% | MIXED / not stable |
| Release_Spike_Pressure(t-1..t+2 proxy) | 2088 | 48% | -0.2% | -0.3% | +0.3% | MIXED / not stable |
| Forced_Release_Unwind | 1465 | 48% | -0.3% | -0.1% | -0.2% | MIXED / not stable |
| TECH_setup_raw | 4259 | 44% | -1.1% | -0.4% | -0.1% | MIXED / not stable |
| Broker_Retail_Crowding(proxy) | 3139 | 44% | -1.1% | -0.9% | +0.0% | MIXED / not stable |
| H1_Retail_Margin_Trap | 426 | 43% | -1.1% | -1.5% | +0.4% | MIXED / not stable |
| LowRate_Clean_Open | 1888 | 46% | -1.0% | -1.1% | -0.3% | MIXED / not stable |
| LowRate_Clean_Open-noTECH | 1714 | 45% | -1.1% | -1.1% | -0.6% | UNFAVOURABLE (trails baseline by >=0.5pt in both periods) |
| LowRate_Clean_Open+TECH | 508 | 44% | -1.0% | -2.0% | -0.0% | MIXED / not stable |
| TECH_setup_with_KillSwitch | 728 | 38% | -2.9% | +0.3% | -3.0% | MIXED / not stable |
| HighRate_Aggressive_Open-noTECH | 342 | 40% | -1.7% | -1.9% | -1.1% | UNFAVOURABLE (trails baseline by >=0.5pt in both periods) |
| HighRate_Aggressive_Open | 389 | 40% | -1.7% | -1.9% | -1.3% | UNFAVOURABLE (trails baseline by >=0.5pt in both periods) |
| HighRate_Aggressive_Open+TECH | 96 | 38% | -2.4% | -2.3% | -2.0% | UNFAVOURABLE (trails baseline by >=0.5pt in both periods) |

Notes: VAR margins, Top-15 financees and NCCPL's separate Force Release report are not available (NCCPL site blocked); 'Release_Spike_Pressure' uses MTS release volume > 3x its 20-day median as a proxy, and 'Broker_Retail_Crowding' uses sector broker-prop + retail net buying with a 10% 5-day MFS surge as a proxy. FIPI/LIPI is sector-level (USD mn). Results are historical tendencies, not guarantees.
