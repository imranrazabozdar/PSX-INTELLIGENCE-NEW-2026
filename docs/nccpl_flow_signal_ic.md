# Do MTS / MFS / FIPI-LIPI predict stock moves, and do they align with the engine?

## 1. Predictive power (rank IC vs forward excess return over KSE-100)

Persistent = |IC| >= 0.02 and |t| >= 2 with the same sign in 2024 AND 2025-26.

| Feature | Horizon | IC 2024 (t) | IC 2025-26 (t) | Verdict |
|---|---|---|---|---|
| mts_rate_spread_bps | 1d | -0.016 (-1.5) | -0.024 (-3.2) | weak but consistent sign |
| mts_rate_spread_bps | 5d | -0.008 (-0.7) | -0.038 (-4.9) | no reliable signal |
| mts_rate_spread_bps | 14d | +0.012 (+1.1) | -0.046 (-6.2) | no reliable signal |
| mts_fresh_ratio | 1d | -0.011 (-1.1) | -0.006 (-0.8) | no reliable signal |
| mts_fresh_ratio | 5d | -0.004 (-0.4) | +0.008 (+1.1) | no reliable signal |
| mts_fresh_ratio | 14d | -0.007 (-0.8) | +0.015 (+2.1) | no reliable signal |
| mts_net_flow_ratio | 1d | +0.004 (+0.4) | -0.000 (-0.0) | no reliable signal |
| mts_net_flow_ratio | 5d | +0.001 (+0.2) | +0.010 (+1.5) | no reliable signal |
| mts_net_flow_ratio | 14d | -0.010 (-1.0) | +0.008 (+1.2) | no reliable signal |
| mts_chg_1d | 1d | +0.004 (+0.4) | +0.000 (+0.0) | no reliable signal |
| mts_chg_1d | 5d | +0.002 (+0.2) | +0.010 (+1.5) | no reliable signal |
| mts_chg_1d | 14d | -0.009 (-1.0) | +0.008 (+1.3) | no reliable signal |
| mts_chg_3d | 1d | -0.001 (-0.1) | -0.008 (-1.2) | no reliable signal |
| mts_chg_3d | 5d | -0.011 (-1.3) | +0.008 (+1.2) | no reliable signal |
| mts_chg_3d | 14d | -0.016 (-1.8) | +0.012 (+1.7) | no reliable signal |
| mts_release_x_new | 1d | +0.001 (+0.2) | -0.002 (-0.4) | no reliable signal |
| mts_release_x_new | 5d | -0.009 (-0.9) | -0.011 (-1.8) | no reliable signal |
| mts_release_x_new | 14d | +0.006 (+0.7) | -0.012 (-1.8) | no reliable signal |
| mts_share_of_book_pct | 1d | -0.012 (-1.1) | +0.022 (+2.6) | no reliable signal |
| mts_share_of_book_pct | 5d | +0.001 (+0.1) | +0.043 (+5.4) | no reliable signal |
| mts_share_of_book_pct | 14d | +0.021 (+1.9) | +0.061 (+8.4) | weak but consistent sign |
| mfs_chg_1d | 1d | -0.012 (-2.1) | +0.006 (+1.6) | no reliable signal |
| mfs_chg_1d | 5d | -0.017 (-3.0) | +0.001 (+0.2) | no reliable signal |
| mfs_chg_1d | 14d | -0.014 (-2.7) | -0.000 (-0.1) | no reliable signal |
| mfs_chg_5d | 1d | -0.017 (-2.9) | -0.014 (-3.6) | weak but consistent sign |
| mfs_chg_5d | 5d | -0.017 (-3.0) | -0.019 (-5.0) | weak but consistent sign |
| mfs_chg_5d | 14d | -0.013 (-2.5) | -0.012 (-3.2) | weak but consistent sign |
| sector_smart_net_1d | 1d | +0.019 (+0.9) | -0.001 (-0.1) | no reliable signal |
| sector_smart_net_1d | 5d | +0.022 (+1.1) | -0.014 (-1.0) | no reliable signal |
| sector_smart_net_1d | 14d | +0.048 (+2.1) | -0.030 (-2.0) | no reliable signal |
| sector_smart_net_5d | 1d | +0.024 (+1.2) | -0.009 (-0.6) | no reliable signal |
| sector_smart_net_5d | 5d | +0.073 (+3.5) | -0.010 (-0.6) | no reliable signal |
| sector_smart_net_5d | 14d | +0.088 (+4.1) | -0.052 (-3.6) | no reliable signal |
| sector_retail_net_1d | 1d | -0.013 (-0.6) | -0.000 (-0.0) | no reliable signal |
| sector_retail_net_1d | 5d | -0.008 (-0.4) | +0.004 (+0.3) | no reliable signal |
| sector_retail_net_1d | 14d | -0.033 (-1.5) | +0.025 (+1.5) | no reliable signal |
| sector_retail_net_5d | 1d | +0.027 (+1.4) | -0.004 (-0.2) | no reliable signal |
| sector_retail_net_5d | 5d | -0.012 (-0.6) | +0.011 (+0.7) | no reliable signal |
| sector_retail_net_5d | 14d | -0.065 (-3.3) | +0.063 (+4.2) | no reliable signal |
| sector_broker_net_1d | 1d | -0.001 (-0.0) | +0.018 (+1.2) | no reliable signal |
| sector_broker_net_1d | 5d | +0.025 (+1.1) | +0.014 (+0.9) | no reliable signal |
| sector_broker_net_1d | 14d | -0.005 (-0.2) | +0.015 (+1.0) | no reliable signal |
| sector_broker_net_5d | 1d | -0.020 (-1.0) | +0.029 (+1.9) | no reliable signal |
| sector_broker_net_5d | 5d | -0.002 (-0.1) | +0.017 (+1.2) | no reliable signal |
| sector_broker_net_5d | 14d | +0.005 (+0.2) | +0.050 (+3.4) | no reliable signal |

## 2. Alignment with the technical / pattern engine (bullish scanner signals + own setups, 14d net)

Signals split by the feature's tercile on the signal day. Aligns = HIGH tercile beats LOW in both periods by >= 0.5 pt; Conflicts = LOW beats HIGH in both periods by >= 0.5 pt.

| Feature | n | Low / Mid / High median (ALL) | Low / High win | High-Low 2024 | High-Low 2025-26 | Verdict |
|---|---|---|---|---|---|---|
| mts_rate_spread_bps | 3818 | +0.4% / -0.3% / -0.4% | 52% / 48% | -0.0% | -1.2% | neutral / unstable |
| mts_fresh_ratio | 4199 | +0.2% / -0.2% / -0.5% | 51% / 48% | -0.2% | -0.9% | neutral / unstable |
| mts_net_flow_ratio | 4199 | +0.2% / -0.1% / -0.4% | 51% / 48% | -0.4% | -0.5% | neutral / unstable |
| mts_chg_1d | 4199 | +0.2% / -0.1% / -0.4% | 51% / 48% | -0.5% | -0.5% | neutral / unstable |
| mts_chg_3d | 4205 | +0.1% / -0.0% / -0.4% | 51% / 48% | -0.8% | -0.1% | neutral / unstable |
| mts_release_x_new | 4071 | -0.1% / -0.4% / +0.1% | 50% / 51% | +0.3% | +0.0% | neutral / unstable |
| mts_share_of_book_pct | 4235 | -0.4% / -0.2% / +0.4% | 47% / 52% | +0.4% | +1.2% | neutral / unstable |
| mfs_chg_1d | 12328 | -0.7% / -0.4% / -1.2% | 47% / 44% | -0.5% | -0.5% | neutral / unstable |
| mfs_chg_5d | 12344 | -0.7% / -0.5% / -1.1% | 46% / 45% | -0.1% | -0.3% | neutral / unstable |
| sector_smart_net_1d | 14772 | -0.8% / -0.8% / -0.8% | 47% / 46% | +1.2% | -0.4% | neutral / unstable |
| sector_smart_net_5d | 14772 | -0.2% / -0.9% / -1.2% | 49% / 45% | +1.8% | -2.0% | neutral / unstable |
| sector_retail_net_1d | 14772 | -0.8% / -0.9% / -0.5% | 46% / 48% | -0.6% | +0.6% | neutral / unstable |
| sector_retail_net_5d | 14772 | -1.0% / -0.9% / -0.4% | 45% / 48% | -0.2% | +1.2% | neutral / unstable |
| sector_broker_net_1d | 14772 | -0.8% / -0.6% / -0.9% | 46% / 46% | -0.5% | +0.1% | neutral / unstable |
| sector_broker_net_5d | 14772 | -1.4% / -0.5% / -0.4% | 44% / 48% | -0.8% | +1.5% | neutral / unstable |
