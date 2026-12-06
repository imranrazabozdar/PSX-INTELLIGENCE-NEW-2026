# Wyckoff 1.0 pattern mining v3: results

Plan: MINING_PLAN_v3.md (frozen before running): v2 features, new labels (FAIL: close < 95% of breakout level or <= -10% from entry within 20 sessions; WIN: +20% from entry first).

## 5 point-in-time pattern(s) survive out of sample (see below).

Labels: dev: {'FAIL': 320, 'WIN': 191, 'NEUTRAL': 106, 'INCOMPLETE': 1}, OOS: {'FAIL': 157, 'WIN': 103, 'NEUTRAL': 94, 'INCOMPLETE': 30}

## Win share by regime (decided events)

| period | regime | decided | win_share |
|---|---|---|---|
| dev | UP | 406 | 43.10 |
| dev | DOWN | 42 | 7.14 |
| OOS | UP | 227 | 40.97 |
| OOS | DOWN | 33 | 30.30 |

Features: 177 (incl. every window), 69 families. Development decided events 511, OOS 260.
Tests run (all windows + pairs): 741; kept after BH at the chosen windows: 69; survive OOS: 8 (of which point-in-time: 5).

## Best window per family (development)

| family | feature | bin | n | lift | p | p_BH |
|---|---|---|---|---|---|---|
| kse_sma50_gt_200 | kse_sma50_gt_200 | =1 | 406 | 1.15 | 0.00 | 0.00 |
| month | month | =11 | 73 | 1.69 | 0.00 | 0.00 |
| days_to_qend | days_to_qend | (-29,-15] | 100 | 0.56 | 0.00 | 0.01 |
| kse_ret | kse_ret[20] | (8.28,11.9] | 103 | 1.43 | 0.00 | 0.01 |
| overhead_supply | overhead_supply[250] | <=0 | 172 | 1.29 | 0.00 | 0.01 |
| kse_vs_sma50 | kse_vs_sma50 | (1.76,3.97] | 100 | 0.59 | 0.00 | 0.01 |
| room_to_run | room_to_run[120] | (43.6,100] | 187 | 1.26 | 0.00 | 0.01 |
| support_below | support_below[120] | (8.34,12.2] | 93 | 1.41 | 0.00 | 0.01 |
| range_tight | range_tight[60] | <=30.5 | 98 | 1.39 | 0.00 | 0.01 |
| prior_rally | prior_rally | (13.8,27.3] | 96 | 1.39 | 0.00 | 0.02 |
| bo_vol_x50 | bo_vol_x50 | (1.82,3.18] | 101 | 1.38 | 0.00 | 0.02 |
| days_since_250d_low | days_since_250d_low | <=35 | 105 | 0.64 | 0.00 | 0.02 |
| rs_sector | rs_sector[250] | <=-29.1 | 42 | 1.59 | 0.00 | 0.03 |
| vol_after3_x50 | vol_after3_x50 | >4.73 | 101 | 1.35 | 0.00 | 0.03 |
| bb_contraction | bb_contraction[10] | (1.73,2.72] | 102 | 0.66 | 0.00 | 0.03 |
| ready_last | ready_last[120] | =0 | 138 | 1.28 | 0.00 | 0.04 |
| vol_mean_vs250 | vol_mean_vs250[250] | =1 | 426 | 1.07 | 0.00 | 0.04 |
| hvn_pos | hvn_pos | >0.85 | 79 | 0.64 | 0.01 | 0.08 |
| prior_decline | prior_decline | <=-38 | 97 | 0.69 | 0.01 | 0.08 |
| atr_contraction | atr_contraction[120] | >1.71 | 94 | 1.31 | 0.01 | 0.09 |
| updn_vol | updn_vol[20] | (3.77,5.19] | 102 | 0.71 | 0.01 | 0.10 |
| slope_sma20 | slope_sma20 | (3.04,4.66] | 102 | 1.29 | 0.01 | 0.11 |
| base_len | base_len | >120 | 102 | 1.29 | 0.01 | 0.11 |
| upper_half_share | upper_half_share[90] | (17.8,28.9] | 92 | 0.70 | 0.01 | 0.11 |
| bo_touch_cat | bo_touch_cat[20] | =1 | 486 | 0.97 | 0.02 | 0.13 |
| days_since_swing_low | days_since_swing_low | >17 | 94 | 1.28 | 0.02 | 0.15 |
| rs_kse | rs_kse[120] | (-7.33,4.74] | 94 | 1.28 | 0.02 | 0.15 |
| gap_pct | gap_pct | >2.68 | 102 | 0.73 | 0.02 | 0.15 |
| role_reversal | role_reversal[90] | <=0 | 356 | 1.08 | 0.03 | 0.19 |
| bo_touches | bo_touches[250] | (1,2] | 79 | 1.29 | 0.03 | 0.20 |
| obv_divergence | obv_divergence | =0 | 499 | 1.02 | 0.04 | 0.21 |
| dist_ath | dist_ath | (-42.5,-25.9] | 102 | 0.76 | 0.04 | 0.21 |
| pivot_low_slope | pivot_low_slope | (0.0176,0.2] | 99 | 1.24 | 0.04 | 0.22 |
| bo_level_age | bo_level_age[90] | (23.4,44.6] | 47 | 1.37 | 0.04 | 0.22 |
| vol_top20pct_share | vol_top20pct_share | (17.8,24.1] | 102 | 1.23 | 0.04 | 0.22 |
| share_above_avwap | share_above_avwap | (37,69.1] | 102 | 1.23 | 0.04 | 0.22 |
| higher_lows | higher_lows | >4 | 66 | 1.30 | 0.05 | 0.23 |
| new_250d_close_high | new_250d_close_high | =0 | 293 | 0.90 | 0.05 | 0.25 |
| days_since_swing_high | days_since_swing_high | >21 | 97 | 0.77 | 0.05 | 0.26 |
| bo_vol_x20 | bo_vol_x20 | >8.07 | 102 | 0.79 | 0.06 | 0.28 |
| days_since_250d_high | days_since_250d_high | <=0 | 142 | 1.17 | 0.07 | 0.30 |
| bb_compression | bb_compression | =0 | 176 | 1.14 | 0.08 | 0.32 |
| slope_sma200 | slope_sma200 | (1.25,2.29] | 88 | 1.22 | 0.09 | 0.35 |
| base_dryup_vs50 | base_dryup_vs50 | (0.317,0.425] | 101 | 1.19 | 0.10 | 0.36 |
| tightest_window | tightest_window | =60 | 72 | 0.78 | 0.12 | 0.40 |
| score | score | <=20 | 156 | 1.13 | 0.13 | 0.42 |
| lower_highs | lower_highs | (2,4] | 109 | 0.83 | 0.13 | 0.43 |
| maxvol_day_pos | maxvol_day_pos | <=0.469 | 103 | 1.17 | 0.14 | 0.43 |
| breadth_above50 | breadth_above50 | (75.8,91.2] | 103 | 1.17 | 0.14 | 0.43 |
| shakeouts | shakeouts[120] | (0,1] | 196 | 1.11 | 0.15 | 0.45 |
| body_atr | body_atr | (0.317,0.693] | 102 | 0.84 | 0.16 | 0.47 |
| close_pos | close_pos | (0.721,0.846] | 101 | 0.85 | 0.19 | 0.50 |
| slope_sma50 | slope_sma50 | (-0.552,0.715] | 98 | 1.15 | 0.21 | 0.53 |
| dry_supply_flag | dry_supply_flag | =0 | 58 | 1.20 | 0.21 | 0.53 |
| absorption_active | absorption_active | =1 | 340 | 0.95 | 0.24 | 0.56 |
| avwap_dist | avwap_dist | <=10.5 | 103 | 0.88 | 0.31 | 0.63 |
| base_dryup_vs120 | base_dryup_vs120 | (0.298,0.408] | 102 | 0.89 | 0.35 | 0.65 |
| macd_confirmation | macd_confirmation | =1 | 499 | 1.01 | 0.37 | 0.67 |
| round_cross_10 | round_cross_10 | =0 | 425 | 0.98 | 0.49 | 0.77 |
| dow | dow | =2 | 101 | 0.93 | 0.53 | 0.79 |

## Kept patterns and out-of-sample check

| feature | bin | n | hit | lift | p_BH | lift_vs_random | oos_n | oos_hit | oos_lift | oos_p | after_event | survives |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| kse_sma50_gt_200 & month | =1 & =11 | 70 | 65.71 | 1.76 | 0.00 | 2.93 | 10 | 50.00 | 1.26 | 0.25 | False | False |
| month & vol_mean_vs250[250] | =11 & =1 | 68 | 66.18 | 1.77 | 0.00 | 2.86 | 10 | 50.00 | 1.26 | 0.25 | False | False |
| kse_sma50_gt_200 | =1 | 406 | 43.10 | 1.15 | 0.00 | 1.21 | 227 | 40.97 | 1.03 | 0.12 | False | False |
| month | =11 | 73 | 63.01 | 1.69 | 0.00 | 2.33 | 10 | 50.00 | 1.26 | 0.25 | False | False |
| kse_ret[20] & overhead_supply[250] | (8.28,11.9] & <=0 | 41 | 70.73 | 1.89 | 0.00 | 12.18 | 24 | 37.50 | 0.95 | 0.59 | False | False |
| overhead_supply[250] & range_tight[60] | <=0 & <=30.5 | 49 | 67.35 | 1.80 | 0.00 | 14.99 | 21 | 52.38 | 1.32 | 0.11 | False | False |
| kse_sma50_gt_200 & prior_rally | =1 & (13.8,27.3] | 80 | 60.00 | 1.61 | 0.00 | 1.42 | 53 | 49.06 | 1.24 | 0.06 | False | False |
| kse_sma50_gt_200 & vol_mean_vs250[250] | =1 & =1 | 394 | 42.64 | 1.14 | 0.00 | 1.21 | 222 | 40.09 | 1.01 | 0.35 | False | False |
| kse_sma50_gt_200 & range_tight[60] | =1 & <=30.5 | 79 | 59.49 | 1.59 | 0.00 | 0.63 | 49 | 42.86 | 1.08 | 0.30 | False | False |
| month & overhead_supply[250] | =11 & <=0 | 31 | 74.19 | 1.98 | 0.00 | 10.83 | 7 | 57.14 | 1.44 | 0.17 | False | False |
| kse_sma50_gt_200 & bo_vol_x50 | =1 & (1.82,3.18] | 82 | 58.54 | 1.57 | 0.00 | 2.75 | 48 | 33.33 | 0.84 | 0.84 | False | False |
| overhead_supply[250] & bo_vol_x50 | <=0 & (1.82,3.18] | 37 | 70.27 | 1.88 | 0.00 | 11.41 | 13 | 53.85 | 1.36 | 0.14 | False | False |
| overhead_supply[250] & prior_rally | <=0 & (13.8,27.3] | 39 | 69.23 | 1.85 | 0.00 | 13.21 | 15 | 66.67 | 1.68 | 0.01 | False | True |
| room_to_run[120] & bo_vol_x50 | (43.6,100] & (1.82,3.18] | 41 | 68.29 | 1.83 | 0.00 | 6.68 | 11 | 27.27 | 0.69 | 0.80 | False | False |
| kse_sma50_gt_200 | =0 | 42 | 7.14 | 0.19 | 0.00 | 0.45 | 33 | 30.30 | 0.76 | 0.12 | False | False |
| room_to_run[120] & range_tight[60] | (43.6,100] & <=30.5 | 42 | 66.67 | 1.78 | 0.00 | 7.08 | 12 | 50.00 | 1.26 | 0.23 | False | False |
| kse_sma50_gt_200 & room_to_run[120] | =1 & (43.6,100] | 171 | 49.71 | 1.33 | 0.00 | 4.67 | 79 | 44.30 | 1.12 | 0.15 | False | False |
| kse_ret[20] & vol_mean_vs250[250] | (8.28,11.9] & =1 | 100 | 55.00 | 1.47 | 0.00 | 2.19 | 59 | 32.20 | 0.81 | 0.91 | False | False |
| kse_sma50_gt_200 & overhead_supply[250] | =1 & <=0 | 167 | 49.70 | 1.33 | 0.00 | 9.75 | 94 | 48.94 | 1.24 | 0.01 | False | True |
| range_tight[60] & vol_mean_vs250[250] | <=30.5 & =1 | 83 | 56.63 | 1.51 | 0.00 | 0.52 | 47 | 42.55 | 1.07 | 0.32 | False | False |
| kse_sma50_gt_200 & kse_ret[20] | =1 & (8.28,11.9] | 102 | 53.92 | 1.44 | 0.00 | 2.14 | 58 | 34.48 | 0.87 | 0.82 | False | False |
| days_to_qend | (-29,-15] | 100 | 21.00 | 0.56 | 0.01 | 1.07 | 39 | 43.59 | 1.10 | 0.71 | False | False |
| kse_ret[20] | (8.28,11.9] | 103 | 53.40 | 1.43 | 0.01 | 2.13 | 61 | 34.43 | 0.87 | 0.83 | False | False |
| prior_rally & vol_mean_vs250[250] | (13.8,27.3] & =1 | 85 | 55.29 | 1.48 | 0.01 | 1.29 | 58 | 44.83 | 1.13 | 0.18 | False | False |
| kse_sma50_gt_200 & support_below[120] | =1 & (8.34,12.2] | 83 | 55.42 | 1.48 | 0.01 | 2.06 | 36 | 33.33 | 0.84 | 0.80 | False | False |
| days_to_qend & vol_mean_vs250[250] | (-29,-15] & =1 | 92 | 20.65 | 0.55 | 0.01 | 1.33 | 37 | 43.24 | 1.09 | 0.69 | False | False |
| overhead_supply[250] | <=0 | 172 | 48.26 | 1.29 | 0.01 | 9.71 | 94 | 48.94 | 1.24 | 0.01 | False | True |
| overhead_supply[250] & vol_mean_vs250[250] | <=0 & =1 | 172 | 48.26 | 1.29 | 0.01 | 9.71 | 94 | 48.94 | 1.24 | 0.01 | False | True |
| month | =10 | 43 | 62.79 | 1.68 | 0.01 | 1.08 | 18 | 22.22 | 0.56 | 0.94 | False | False |
| kse_vs_sma50 | (1.76,3.97] | 100 | 22.00 | 0.59 | 0.01 | 1.05 | 29 | 37.93 | 0.96 | 0.42 | False | False |
| bo_vol_x50 & vol_mean_vs250[250] | (1.82,3.18] & =1 | 87 | 54.02 | 1.45 | 0.01 | 2.54 | 51 | 31.37 | 0.79 | 0.91 | False | False |
| kse_sma50_gt_200 & ready_last[120] | =1 & =0 | 120 | 50.83 | 1.36 | 0.01 | 1.17 | 20 | 30.00 | 0.76 | 0.82 | False | False |
| room_to_run[120] & vol_mean_vs250[250] | (43.6,100] & =1 | 179 | 47.49 | 1.27 | 0.01 | 4.70 | 79 | 44.30 | 1.12 | 0.15 | False | False |
| room_to_run[120] | (43.6,100] | 187 | 47.06 | 1.26 | 0.01 | 4.68 | 79 | 44.30 | 1.12 | 0.15 | False | False |
| support_below[120] | (8.34,12.2] | 93 | 52.69 | 1.41 | 0.01 | 1.78 | 40 | 30.00 | 0.76 | 0.91 | False | False |
| support_below[120] & vol_mean_vs250[250] | (8.34,12.2] & =1 | 84 | 53.57 | 1.43 | 0.01 | 1.88 | 39 | 28.21 | 0.71 | 0.94 | False | False |
| room_to_run[120] & atr_contraction[120] | (43.6,100] & >1.71 | 53 | 58.49 | 1.56 | 0.01 | 2.59 | 17 | 29.41 | 0.74 | 0.81 | False | False |
| range_tight[60] | <=30.5 | 98 | 52.04 | 1.39 | 0.01 | 0.43 | 49 | 42.86 | 1.08 | 0.30 | False | False |
| room_to_run[120] | (5.9,43.6] | 94 | 22.34 | 0.60 | 0.01 | 0.38 | 67 | 35.82 | 0.90 | 0.23 | False | False |
| prior_rally | (13.8,27.3] | 96 | 52.08 | 1.39 | 0.02 | 1.21 | 58 | 44.83 | 1.13 | 0.18 | False | False |
| bo_vol_x50 | (1.82,3.18] | 101 | 51.49 | 1.38 | 0.02 | 2.33 | 52 | 30.77 | 0.78 | 0.93 | False | False |
| bo_vol_x50 & ready_last[120] | (1.82,3.18] & =0 | 37 | 62.16 | 1.66 | 0.02 | 3.46 | 5 | 20.00 | 0.50 | 0.82 | False | False |
| days_since_250d_low | <=35 | 105 | 23.81 | 0.64 | 0.02 | 0.85 | 8 | 12.50 | 0.32 | 0.06 | False | False |
| kse_sma50_gt_200 & vol_after3_x50 | =1 & >4.73 | 83 | 53.01 | 1.42 | 0.02 | 6.29 | 60 | 51.67 | 1.30 | 0.01 | True | True |
| kse_sma50_gt_200 & rs_sector[250] | =1 & <=-29.1 | 42 | 59.52 | 1.59 | 0.03 | 1.14 | 15 | 40.00 | 1.01 | 0.49 | False | False |
| rs_sector[250] & vol_mean_vs250[250] | <=-29.1 & =1 | 42 | 59.52 | 1.59 | 0.03 | 1.06 | 16 | 37.50 | 0.95 | 0.57 | False | False |
| rs_sector[250] | <=-29.1 | 42 | 59.52 | 1.59 | 0.03 | 1.06 | 16 | 37.50 | 0.95 | 0.57 | False | False |
| vol_after3_x50 | >4.73 | 101 | 50.50 | 1.35 | 0.03 | 5.79 | 72 | 50.00 | 1.26 | 0.02 | True | True |
| kse_ret[20] & room_to_run[120] | (8.28,11.9] & (43.6,100] | 51 | 56.86 | 1.52 | 0.03 | 6.20 | 22 | 36.36 | 0.92 | 0.63 | False | False |
| bb_contraction[10] | (1.73,2.72] | 102 | 24.51 | 0.66 | 0.03 | 1.93 | 79 | 36.71 | 0.93 | 0.26 | False | False |
| kse_sma50_gt_200 & days_to_qend | =1 & (-29,-15] | 83 | 22.89 | 0.61 | 0.04 | 1.38 | 29 | 44.83 | 1.13 | 0.73 | False | False |
| overhead_supply[250] & atr_contraction[120] | <=0 & >1.71 | 58 | 55.17 | 1.48 | 0.04 | 6.21 | 26 | 30.77 | 0.78 | 0.83 | False | False |
| ready_last[120] | =0 | 138 | 47.83 | 1.28 | 0.04 | 0.99 | 20 | 30.00 | 0.76 | 0.82 | False | False |
| ready_last[120] & vol_mean_vs250[250] | =0 & =1 | 126 | 48.41 | 1.30 | 0.04 | 1.07 | 20 | 30.00 | 0.76 | 0.82 | False | False |
| kse_vs_sma50 | (7.55,11.8] | 102 | 50.00 | 1.34 | 0.04 | 1.69 | 100 | 43.00 | 1.09 | 0.19 | False | False |
| overhead_supply[250] & room_to_run[120] | <=0 & (43.6,100] | 119 | 48.74 | 1.30 | 0.04 | 8.47 | 58 | 48.28 | 1.22 | 0.06 | False | False |
| vol_mean_vs250[250] | =1 | 426 | 40.14 | 1.07 | 0.04 | 1.08 | 253 | 38.74 | 0.98 | 0.96 | False | False |
| month & room_to_run[120] | =11 & (43.6,100] | 37 | 59.46 | 1.59 | 0.04 | 6.80 | 2 | 50.00 | 1.26 | 0.38 | False | False |
| overhead_supply[250] & support_below[120] | <=0 & (8.34,12.2] | 35 | 60.00 | 1.61 | 0.05 | 27.68 | 15 | 46.67 | 1.18 | 0.28 | False | False |
| kse_ret[20] & ready_last[120] | (8.28,11.9] & =0 | 31 | 61.29 | 1.64 | 0.05 | 2.56 | 5 | 20.00 | 0.50 | 0.82 | False | False |
| hvn_pos | >0.85 | 79 | 24.05 | 0.64 | 0.08 | 1.81 | 58 | 43.10 | 1.09 | 0.73 | False | False |
| prior_rally & ready_last[120] | (13.8,27.3] & =0 | 30 | 60.00 | 1.61 | 0.08 | 1.08 | 2 | 0.00 | 0.00 | 0.87 | False | False |
| room_to_run[120] & ready_last[120] | (43.6,100] & =0 | 63 | 52.38 | 1.40 | 0.08 | 3.80 | 7 | 57.14 | 1.44 | 0.17 | False | False |
| prior_decline | <=-38 | 97 | 25.77 | 0.69 | 0.08 | 1.78 | 70 | 27.14 | 0.69 | 0.01 | False | True |
| prior_decline | >-10.9 | 96 | 48.96 | 1.31 | 0.09 | 1.14 | 69 | 47.83 | 1.21 | 0.05 | False | False |
| room_to_run[120] & prior_rally | (43.6,100] & (13.8,27.3] | 41 | 56.10 | 1.50 | 0.09 | 8.99 | 17 | 41.18 | 1.04 | 0.45 | False | False |
| atr_contraction[120] | >1.71 | 94 | 48.94 | 1.31 | 0.09 | 1.10 | 38 | 31.58 | 0.80 | 0.86 | False | False |
| updn_vol[20] | (3.77,5.19] | 102 | 26.47 | 0.71 | 0.10 | 4.77 | 45 | 37.78 | 0.95 | 0.39 | False | False |
| vol_after3_x50 & vol_mean_vs250[250] | >4.73 & =1 | 80 | 50.00 | 1.34 | 0.10 | 5.73 | 69 | 49.28 | 1.24 | 0.03 | True | True |

## Placebo: plain label shuffles (20): kept [0, 4, 0, 1, 0, 0, 1, 0, 0, 2, 0, 2, 0, 0, 1, 4, 0, 7, 0, 1] (mean 1.15); monthly block bootstrap (20): kept [28, 4, 64, 78, 4, 36, 0, 112, 13, 16, 34, 12, 5, 7, 21, 13, 0, 8, 20, 36] (mean 25.55)

## Kept patterns by regime (lift within each regime)

| pattern | dev_UP_n | dev_UP_lift | dev_DOWN_n | dev_DOWN_lift | OOS_UP_n | OOS_UP_lift | OOS_DOWN_n | OOS_DOWN_lift |
|---|---|---|---|---|---|---|---|---|
| range_tight[60] <=30.5 | 79 | 1.38 | 7 | 2.00 | 49 | 1.05 | 0 | nan |
| days_since_250d_low <=35 | 63 | 0.74 | 18 | 0.78 | 4 | 0.61 | 4 | 0.00 |
| month =10 | 36 | 1.74 | 7 | 0.00 | 18 | 0.54 | 0 | nan |
| month =11 | 70 | 1.52 | 3 | 0.00 | 10 | 1.22 | 0 | nan |
| days_to_qend (-29,-15] | 83 | 0.53 | 13 | 1.08 | 29 | 1.09 | 10 | 1.32 |
| room_to_run[120] (43.6,100] | 171 | 1.15 | 13 | 1.08 | 79 | 1.08 | 0 | nan |
| room_to_run[120] (5.9,43.6] | 65 | 0.64 | 18 | 0.78 | 50 | 0.78 | 17 | 1.55 |
| support_below[120] (8.34,12.2] | 83 | 1.29 | 6 | 0.00 | 36 | 0.81 | 4 | 0.00 |
| overhead_supply[250] <=0 | 167 | 1.15 | 5 | 0.00 | 94 | 1.19 | 0 | nan |
| updn_vol[20] (3.77,5.19] | 83 | 0.73 | 12 | 1.17 | 40 | 0.98 | 5 | 0.66 |
| vol_mean_vs250[250] =1 | 394 | 0.99 | 32 | 1.31 | 222 | 0.98 | 31 | 0.96 |
| hvn_pos >0.85 | 54 | 0.77 | 10 | 1.40 | 44 | 1.16 | 14 | 0.94 |
| bo_vol_x50 (1.82,3.18] | 82 | 1.36 | 7 | 0.00 | 48 | 0.81 | 4 | 0.00 |
| vol_after3_x50 >4.73 | 83 | 1.23 | 5 | 2.80 | 60 | 1.26 | 12 | 1.38 |
| prior_rally (13.8,27.3] | 80 | 1.39 | 6 | 0.00 | 53 | 1.20 | 5 | 0.00 |
| prior_decline <=-38 | 62 | 0.75 | 24 | 0.58 | 47 | 0.57 | 23 | 1.15 |
| prior_decline >-10.9 | 89 | 1.17 | 2 | 0.00 | 69 | 1.17 | 0 | nan |
| bb_contraction[10] (1.73,2.72] | 79 | 0.70 | 11 | 0.00 | 74 | 0.96 | 5 | 0.00 |
| kse_ret[20] (8.28,11.9] | 102 | 1.25 | 0 | nan | 58 | 0.84 | 3 | 1.10 |
| atr_contraction[120] >1.71 | 90 | 1.11 | 1 | 0.00 | 37 | 0.79 | 1 | 0.00 |
| ready_last[120] =0 | 120 | 1.18 | 9 | 1.56 | 20 | 0.73 | 0 | nan |
| kse_vs_sma50 (1.76,3.97] | 58 | 0.72 | 15 | 0.00 | 19 | 0.90 | 10 | 1.32 |
| kse_vs_sma50 (7.55,11.8] | 102 | 1.16 | 0 | nan | 98 | 1.05 | 2 | 1.65 |
| kse_sma50_gt_200 =1 | 406 | 1.00 | 0 | nan | 227 | 1.00 | 0 | nan |
| kse_sma50_gt_200 =0 | 0 | nan | 42 | 1.00 | 0 | nan | 33 | 1.00 |
| rs_sector[250] <=-29.1 | 42 | 1.38 | 0 | nan | 15 | 0.98 | 1 | 0.00 |
| kse_sma50_gt_200 & month =1 & =11 | 70 | 1.52 | 0 | nan | 10 | 1.22 | 0 | nan |
| kse_sma50_gt_200 & days_to_qend =1 & (-29,-15] | 83 | 0.53 | 0 | nan | 29 | 1.09 | 0 | nan |
| kse_sma50_gt_200 & kse_ret[20] =1 & (8.28,11.9] | 102 | 1.25 | 0 | nan | 58 | 0.84 | 0 | nan |
| kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | 167 | 1.15 | 0 | nan | 94 | 1.19 | 0 | nan |
| kse_sma50_gt_200 & room_to_run[120] =1 & (43.6,100] | 171 | 1.15 | 0 | nan | 79 | 1.08 | 0 | nan |
| kse_sma50_gt_200 & support_below[120] =1 & (8.34,12.2] | 83 | 1.29 | 0 | nan | 36 | 0.81 | 0 | nan |
| kse_sma50_gt_200 & range_tight[60] =1 & <=30.5 | 79 | 1.38 | 0 | nan | 49 | 1.05 | 0 | nan |
| kse_sma50_gt_200 & prior_rally =1 & (13.8,27.3] | 80 | 1.39 | 0 | nan | 53 | 1.20 | 0 | nan |
| kse_sma50_gt_200 & bo_vol_x50 =1 & (1.82,3.18] | 82 | 1.36 | 0 | nan | 48 | 0.81 | 0 | nan |
| kse_sma50_gt_200 & rs_sector[250] =1 & <=-29.1 | 42 | 1.38 | 0 | nan | 15 | 0.98 | 0 | nan |
| kse_sma50_gt_200 & vol_after3_x50 =1 & >4.73 | 83 | 1.23 | 0 | nan | 60 | 1.26 | 0 | nan |
| kse_sma50_gt_200 & ready_last[120] =1 & =0 | 120 | 1.18 | 0 | nan | 20 | 0.73 | 0 | nan |
| kse_sma50_gt_200 & vol_mean_vs250[250] =1 & =1 | 394 | 0.99 | 0 | nan | 222 | 0.98 | 0 | nan |
| month & overhead_supply[250] =11 & <=0 | 31 | 1.72 | 0 | nan | 7 | 1.39 | 0 | nan |
| month & room_to_run[120] =11 & (43.6,100] | 36 | 1.42 | 1 | 0.00 | 2 | 1.22 | 0 | nan |
| month & vol_mean_vs250[250] =11 & =1 | 68 | 1.54 | 0 | nan | 10 | 1.22 | 0 | nan |
| days_to_qend & vol_mean_vs250[250] (-29,-15] & =1 | 79 | 0.53 | 13 | 1.08 | 28 | 1.05 | 9 | 1.47 |
| kse_ret[20] & overhead_supply[250] (8.28,11.9] & <=0 | 41 | 1.64 | 0 | nan | 24 | 0.92 | 0 | nan |
| kse_ret[20] & room_to_run[120] (8.28,11.9] & (43.6,100] | 51 | 1.32 | 0 | nan | 22 | 0.89 | 0 | nan |
| kse_ret[20] & ready_last[120] (8.28,11.9] & =0 | 30 | 1.47 | 0 | nan | 5 | 0.49 | 0 | nan |
| kse_ret[20] & vol_mean_vs250[250] (8.28,11.9] & =1 | 100 | 1.28 | 0 | nan | 56 | 0.78 | 3 | 1.10 |
| overhead_supply[250] & room_to_run[120] <=0 & (43.6,100] | 114 | 1.18 | 5 | 0.00 | 58 | 1.18 | 0 | nan |
| overhead_supply[250] & support_below[120] <=0 & (8.34,12.2] | 35 | 1.39 | 0 | nan | 15 | 1.14 | 0 | nan |
| overhead_supply[250] & range_tight[60] <=0 & <=30.5 | 49 | 1.56 | 0 | nan | 21 | 1.28 | 0 | nan |
| overhead_supply[250] & prior_rally <=0 & (13.8,27.3] | 36 | 1.74 | 3 | 0.00 | 15 | 1.63 | 0 | nan |
| overhead_supply[250] & bo_vol_x50 <=0 & (1.82,3.18] | 36 | 1.68 | 1 | 0.00 | 13 | 1.31 | 0 | nan |
| overhead_supply[250] & vol_mean_vs250[250] <=0 & =1 | 167 | 1.15 | 5 | 0.00 | 94 | 1.19 | 0 | nan |
| overhead_supply[250] & atr_contraction[120] <=0 & >1.71 | 57 | 1.30 | 1 | 0.00 | 26 | 0.75 | 0 | nan |
| room_to_run[120] & range_tight[60] (43.6,100] & <=30.5 | 40 | 1.57 | 2 | 7.00 | 12 | 1.22 | 0 | nan |
| room_to_run[120] & prior_rally (43.6,100] & (13.8,27.3] | 36 | 1.48 | 4 | 0.00 | 17 | 1.01 | 0 | nan |
| room_to_run[120] & bo_vol_x50 (43.6,100] & (1.82,3.18] | 37 | 1.63 | 2 | 0.00 | 11 | 0.67 | 0 | nan |
| room_to_run[120] & ready_last[120] (43.6,100] & =0 | 58 | 1.28 | 5 | 2.80 | 7 | 1.39 | 0 | nan |
| room_to_run[120] & vol_mean_vs250[250] (43.6,100] & =1 | 169 | 1.15 | 10 | 1.40 | 79 | 1.08 | 0 | nan |
| room_to_run[120] & atr_contraction[120] (43.6,100] & >1.71 | 50 | 1.35 | 1 | 0.00 | 17 | 0.72 | 0 | nan |
| support_below[120] & vol_mean_vs250[250] (8.34,12.2] & =1 | 81 | 1.29 | 3 | 0.00 | 35 | 0.77 | 4 | 0.00 |
| range_tight[60] & vol_mean_vs250[250] <=30.5 & =1 | 77 | 1.39 | 6 | 2.33 | 47 | 1.04 | 0 | nan |
| prior_rally & ready_last[120] (13.8,27.3] & =0 | 25 | 1.67 | 3 | 0.00 | 2 | 0.00 | 0 | nan |
| prior_rally & vol_mean_vs250[250] (13.8,27.3] & =1 | 79 | 1.38 | 6 | 0.00 | 53 | 1.20 | 5 | 0.00 |
| bo_vol_x50 & ready_last[120] (1.82,3.18] & =0 | 29 | 1.68 | 3 | 0.00 | 5 | 0.49 | 0 | nan |
| bo_vol_x50 & vol_mean_vs250[250] (1.82,3.18] & =1 | 81 | 1.35 | 6 | 0.00 | 47 | 0.83 | 4 | 0.00 |
| rs_sector[250] & vol_mean_vs250[250] <=-29.1 & =1 | 42 | 1.38 | 0 | nan | 15 | 0.98 | 1 | 0.00 |
| vol_after3_x50 & vol_mean_vs250[250] >4.73 & =1 | 76 | 1.19 | 4 | 3.50 | 59 | 1.24 | 10 | 1.32 |
| ready_last[120] & vol_mean_vs250[250] =0 & =1 | 119 | 1.17 | 7 | 2.00 | 20 | 0.73 | 0 | nan |

## Logistic regression (best windows, point-in-time features, 64): AUC dev 0.788, OOS 0.497; p vs shuffled 0.537; by regime: UP: OOS AUC 0.470 (n=227); DOWN: OOS AUC 0.478 (n=33)

Largest coefficients: bo_vol_x50 -0.92, kse_sma50_gt_200 +0.59, hvn_pos -0.41, new_250d_close_high +0.38, upper_half_share[90] +0.37, role_reversal[90] -0.36, kse_ret[20] +0.36, days_since_250d_high +0.35, room_to_run[120] +0.32, days_since_250d_low +0.31, updn_vol[20] +0.30, bo_level_age[90] -0.29

## V3 vs V3 + surviving point-in-time pattern

| pattern | period | trades | win | avgR |
|---|---|---|---|---|
| V3 (all) | dev | 411 | 52.07 | 0.15 |
| V3 regime UP | dev | 379 | 54.62 | 0.18 |
| V3 regime DOWN | dev | 23 | 26.09 | -0.21 |
| V3 + prior_decline <=-38 | dev | 24 | 41.67 | -0.05 |
| V3 + prior_decline <=-38 | UP | dev | 22 | 40.91 | -0.05 |
| V3 + prior_decline <=-38 | DOWN | dev | 2 | 50.00 | -0.10 |
| V3 + overhead_supply[250] <=0 | dev | 230 | 54.35 | 0.17 |
| V3 + overhead_supply[250] <=0 | UP | dev | 224 | 55.36 | 0.18 |
| V3 + overhead_supply[250] <=0 | DOWN | dev | 6 | 16.67 | -0.09 |
| V3 + kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | dev | 224 | 55.36 | 0.18 |
| V3 + kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | UP | dev | 224 | 55.36 | 0.18 |
| V3 + kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | DOWN | dev | 0 | nan | nan |
| V3 + overhead_supply[250] & vol_mean_vs250[250] <=0 & =1 | dev | 230 | 54.35 | 0.17 |
| V3 + overhead_supply[250] & vol_mean_vs250[250] <=0 & =1 | UP | dev | 224 | 55.36 | 0.18 |
| V3 + overhead_supply[250] & vol_mean_vs250[250] <=0 & =1 | DOWN | dev | 6 | 16.67 | -0.09 |
| V3 + overhead_supply[250] & prior_rally <=0 & (13.8,27.3] | dev | 41 | 65.85 | 0.24 |
| V3 + overhead_supply[250] & prior_rally <=0 & (13.8,27.3] | UP | dev | 40 | 67.50 | 0.24 |
| V3 + overhead_supply[250] & prior_rally <=0 & (13.8,27.3] | DOWN | dev | 1 | 0.00 | -0.00 |
| V3 (all) | OOS | 357 | 46.50 | 0.10 |
| V3 regime UP | OOS | 343 | 46.06 | 0.09 |
| V3 regime DOWN | OOS | 14 | 57.14 | 0.40 |
| V3 + prior_decline <=-38 | OOS | 11 | 27.27 | -0.15 |
| V3 + prior_decline <=-38 | UP | OOS | 9 | 22.22 | -0.17 |
| V3 + prior_decline <=-38 | DOWN | OOS | 2 | 50.00 | -0.08 |
| V3 + overhead_supply[250] <=0 | OOS | 233 | 48.93 | 0.10 |
| V3 + overhead_supply[250] <=0 | UP | OOS | 229 | 48.47 | 0.10 |
| V3 + overhead_supply[250] <=0 | DOWN | OOS | 4 | 75.00 | 0.27 |
| V3 + kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | OOS | 229 | 48.47 | 0.10 |
| V3 + kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | UP | OOS | 229 | 48.47 | 0.10 |
| V3 + kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | DOWN | OOS | 0 | nan | nan |
| V3 + overhead_supply[250] & vol_mean_vs250[250] <=0 & =1 | OOS | 233 | 48.93 | 0.10 |
| V3 + overhead_supply[250] & vol_mean_vs250[250] <=0 & =1 | UP | OOS | 229 | 48.47 | 0.10 |
| V3 + overhead_supply[250] & vol_mean_vs250[250] <=0 & =1 | DOWN | OOS | 4 | 75.00 | 0.27 |
| V3 + overhead_supply[250] & prior_rally <=0 & (13.8,27.3] | OOS | 42 | 50.00 | 0.18 |
| V3 + overhead_supply[250] & prior_rally <=0 & (13.8,27.3] | UP | OOS | 42 | 50.00 | 0.18 |
| V3 + overhead_supply[250] & prior_rally <=0 & (13.8,27.3] | DOWN | OOS | 0 | nan | nan |

## Examples (top 3 surviving point-in-time patterns)

| pattern | symbol | event_date | period | label |
|---|---|---|---|---|
| prior_decline <=-38 | TSBL | 2026-07-20 | OOS | WIN |
| prior_decline <=-38 | MIRKS | 2026-04-21 | OOS | WIN |
| prior_decline <=-38 | NPL | 2023-07-12 | dev | WIN |
| prior_decline <=-38 | TRG | 2022-07-29 | dev | WIN |
| prior_decline <=-38 | SSML | 2023-07-03 | dev | WIN |
| prior_decline <=-38 | DCL | 2023-07-11 | dev | FAIL |
| prior_decline <=-38 | IMS | 2026-04-22 | OOS | FAIL |
| prior_decline <=-38 | ISL | 2025-06-03 | dev | FAIL |
| prior_decline <=-38 | RPL | 2026-04-28 | OOS | FAIL |
| prior_decline <=-38 | AKBL | 2026-05-06 | OOS | FAIL |
| overhead_supply[250] <=0 | HIFA | 2025-07-22 | OOS | WIN |
| overhead_supply[250] <=0 | FATIMA | 2025-07-18 | OOS | WIN |
| overhead_supply[250] <=0 | BAFL | 2025-07-11 | OOS | WIN |
| overhead_supply[250] <=0 | DGKC | 2023-11-02 | dev | WIN |
| overhead_supply[250] <=0 | SPEL | 2024-07-11 | dev | WIN |
| overhead_supply[250] <=0 | PSX | 2023-12-05 | dev | FAIL |
| overhead_supply[250] <=0 | POWER | 2025-04-22 | dev | FAIL |
| overhead_supply[250] <=0 | BAFL | 2024-11-27 | dev | FAIL |
| overhead_supply[250] <=0 | DEL | 2025-10-24 | OOS | FAIL |
| overhead_supply[250] <=0 | TCORP | 2025-12-03 | OOS | FAIL |
| kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | HIFA | 2025-07-22 | OOS | WIN |
| kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | FATIMA | 2025-07-18 | OOS | WIN |
| kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | BAFL | 2025-07-11 | OOS | WIN |
| kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | DGKC | 2023-11-02 | dev | WIN |
| kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | SPEL | 2024-07-11 | dev | WIN |
| kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | HMB | 2024-07-08 | dev | FAIL |
| kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | NCL | 2026-01-19 | OOS | FAIL |
| kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | CLOV | 2024-12-06 | dev | FAIL |
| kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | DSIL | 2025-11-24 | OOS | FAIL |
| kse_sma50_gt_200 & overhead_supply[250] =1 & <=0 | MLCF | 2025-05-05 | dev | FAIL |

## Reading of the result
- 5 point-in-time patterns pass the out-of-sample rule, but they are 2 ideas: (1) breakout at a 1-year closing high (no volume traded above
  the price in the last 250 days; win share ~48-49% vs ~38% overall, both periods; only in the UP regime, almost no DOWN cases);
  (2) avoid bases after a decline of 38% or more (win share ~26-27% in both periods; out of sample it held in the UP regime only).
- The monthly block-bootstrap placebo kept 25.6 patterns on average (0-112) against 69 in the real run, so month-level clustering
  produces many false "kept" patterns; the survivors should be treated as hypotheses, not rules.
- Neither improves V3 out of sample: V3 + 1-year-high OOS avg R +0.10 (= V3); the deep-decline subset is small (11 OOS trades, -0.15R),
  so excluding it changes V3 very little.
- Regime matters more than any pattern: win share UP 43% / 41% vs DOWN 7% / 30% (dev / OOS). The model is at chance out of sample (AUC 0.50).
