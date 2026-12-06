# Wyckoff 1.0 pattern mining v2: results

Plan: MINING_PLAN_v2.md (frozen before running). Events and labels as v1.

Features: 177 (incl. every window), 69 families. Development decided events 370, OOS 211.
Tests run (all windows + pairs): 766; kept after BH at the chosen windows: 122; survive OOS: 9 (of which point-in-time: 8).

## Best window per family (development)

| family | feature | bin | n | lift | p | p_BH |
|---|---|---|---|---|---|---|
| kse_sma50_gt_200 | kse_sma50_gt_200 | =1 | 304 | 1.10 | 0.00 | 0.00 |
| vol_mean_vs250 | vol_mean_vs250[250] | =1 | 305 | 1.09 | 0.00 | 0.00 |
| ready_last | ready_last[250] | =1 | 276 | 1.08 | 0.00 | 0.00 |
| month | month | =2 | 37 | 0.58 | 0.00 | 0.00 |
| tightest_window | tightest_window | =40 | 59 | 0.71 | 0.00 | 0.00 |
| overhead_supply | overhead_supply[60] | <=0 | 304 | 1.06 | 0.00 | 0.00 |
| kse_ret | kse_ret[40] | (1.67,5.36] | 74 | 0.79 | 0.00 | 0.00 |
| obv_divergence | obv_divergence | =0 | 359 | 1.02 | 0.00 | 0.00 |
| atr_contraction | atr_contraction[40] | <=0.875 | 74 | 0.81 | 0.00 | 0.00 |
| avwap_dist | avwap_dist | <=9.98 | 74 | 0.81 | 0.00 | 0.00 |
| room_to_run | room_to_run[60] | (4.25,100] | 276 | 1.05 | 0.00 | 0.00 |
| kse_vs_sma50 | kse_vs_sma50 | (1.76,4.02] | 73 | 0.82 | 0.00 | 0.00 |
| range_tight | range_tight[40] | <=21.5 | 74 | 0.83 | 0.00 | 0.00 |
| bo_touch_cat | bo_touch_cat[60] | =1 | 272 | 1.05 | 0.00 | 0.00 |
| shakeouts | shakeouts[250] | (0,1] | 102 | 1.14 | 0.00 | 0.00 |
| higher_lows | higher_lows | (1,2] | 83 | 0.85 | 0.00 | 0.01 |
| upper_half_share | upper_half_share[250] | >44.8 | 60 | 1.18 | 0.00 | 0.01 |
| lower_highs | lower_highs | >4 | 58 | 1.18 | 0.00 | 0.01 |
| breadth_above50 | breadth_above50 | <=45.2 | 76 | 0.85 | 0.00 | 0.01 |
| base_len | base_len | >118 | 74 | 1.15 | 0.00 | 0.01 |
| slope_sma200 | slope_sma200 | (-0.445,0.361] | 63 | 1.16 | 0.00 | 0.01 |
| role_reversal | role_reversal[120] | (0,1] | 78 | 1.14 | 0.00 | 0.02 |
| bo_touches | bo_touches[120] | <=0 | 149 | 1.08 | 0.00 | 0.02 |
| prior_rally | prior_rally | (16.2,27.6] | 68 | 1.14 | 0.00 | 0.02 |
| bo_level_age | bo_level_age[250] | (150,212] | 39 | 1.20 | 0.00 | 0.02 |
| rs_kse | rs_kse[120] | (-5.22,6.75] | 67 | 1.14 | 0.00 | 0.02 |
| support_below | support_below[120] | (8.73,11.9] | 67 | 1.14 | 0.00 | 0.02 |
| is_consolidating | is_consolidating | =1 | 107 | 0.90 | 0.00 | 0.02 |
| bb_contraction | bb_contraction[120] | (0.909,1.3] | 66 | 1.14 | 0.00 | 0.03 |
| share_above_avwap | share_above_avwap | (13.7,25.3] | 74 | 1.13 | 0.00 | 0.03 |
| slope_sma20 | slope_sma20 | (4.35,6.71] | 74 | 1.13 | 0.00 | 0.03 |
| dist_ath | dist_ath | (-22.7,-7.8] | 74 | 1.13 | 0.00 | 0.03 |
| hvn_pos | hvn_pos | <=0.35 | 77 | 1.12 | 0.01 | 0.05 |
| prior_decline | prior_decline | (-30.5,-26.1] | 68 | 1.13 | 0.01 | 0.05 |
| bb_compression | bb_compression | =0 | 138 | 1.08 | 0.01 | 0.06 |
| vol_after3_x50 | vol_after3_x50 | >5.37 | 72 | 1.11 | 0.02 | 0.07 |
| days_since_250d_low | days_since_250d_low | <=41.8 | 74 | 0.89 | 0.02 | 0.08 |
| new_250d_close_high | new_250d_close_high | =0 | 197 | 1.05 | 0.02 | 0.08 |
| updn_vol | updn_vol[250] | >2.02 | 61 | 1.12 | 0.02 | 0.09 |
| dow | dow | =2 | 72 | 0.90 | 0.03 | 0.11 |
| rs_sector | rs_sector[250] | (4.47,29.8] | 32 | 1.16 | 0.03 | 0.12 |
| days_since_250d_high | days_since_250d_high | <=0 | 110 | 0.93 | 0.04 | 0.13 |
| slope_sma50 | slope_sma50 | (0.721,1.9] | 69 | 1.09 | 0.05 | 0.17 |
| body_atr | body_atr | <=0.348 | 74 | 1.08 | 0.07 | 0.20 |
| bo_vol_x20 | bo_vol_x20 | <=1.54 | 74 | 1.08 | 0.07 | 0.20 |
| base_dryup_vs50 | base_dryup_vs50 | (0.305,0.421] | 72 | 1.08 | 0.08 | 0.23 |
| bo_vol_x50 | bo_vol_x50 | >7.81 | 72 | 1.08 | 0.08 | 0.23 |
| base_dryup_vs120 | base_dryup_vs120 | (0.285,0.408] | 74 | 0.92 | 0.09 | 0.24 |
| days_to_qend | days_to_qend | (12,32] | 71 | 1.08 | 0.09 | 0.25 |
| days_since_swing_low | days_since_swing_low | >18 | 63 | 1.08 | 0.10 | 0.27 |
| spring_1d | spring_1d | =1 | 232 | 1.03 | 0.13 | 0.30 |
| maxvol_day_pos | maxvol_day_pos | <=0.441 | 74 | 1.07 | 0.14 | 0.32 |
| pivot_low_slope | pivot_low_slope | (0.0281,0.193] | 72 | 0.93 | 0.14 | 0.32 |
| spring_3d | spring_3d | =1 | 234 | 1.02 | 0.18 | 0.37 |
| spring_5d | spring_5d | =1 | 234 | 1.02 | 0.18 | 0.37 |
| score | score | (20,40] | 35 | 1.09 | 0.18 | 0.37 |
| triangle | triangle | =0 | 211 | 0.98 | 0.23 | 0.44 |
| gap_pct | gap_pct | <=0 | 88 | 0.95 | 0.25 | 0.45 |
| base_updn_vol | base_updn_vol | (1.36,1.62] | 74 | 1.05 | 0.26 | 0.45 |
| dry_supply_flag | dry_supply_flag | =1 | 325 | 0.99 | 0.30 | 0.50 |

## Kept patterns and out-of-sample check

| feature | bin | n | hit | lift | p_BH | lift_vs_random | oos_n | oos_hit | oos_lift | oos_p | after_event | survives |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| kse_sma50_gt_200 & obv_divergence | =1 & =0 | 295 | 92.88 | 1.11 | 0.00 | 1.37 | 181 | 81.77 | 0.97 | 0.99 | False | False |
| vol_mean_vs250[250] & obv_divergence | =1 & =0 | 296 | 92.23 | 1.10 | 0.00 | 1.24 | 198 | 83.84 | 0.99 | 0.79 | False | False |
| kse_sma50_gt_200 | =1 | 304 | 91.45 | 1.10 | 0.00 | 1.21 | 184 | 82.07 | 0.97 | 0.99 | False | False |
| kse_sma50_gt_200 & vol_mean_vs250[250] | =1 & =1 | 295 | 91.53 | 1.10 | 0.00 | 1.21 | 179 | 82.12 | 0.97 | 0.98 | False | False |
| vol_mean_vs250[250] | =1 | 305 | 90.82 | 1.09 | 0.00 | 1.08 | 204 | 84.31 | 1.00 | 0.54 | False | False |
| kse_sma50_gt_200 & overhead_supply[60] | =1 & <=0 | 265 | 93.21 | 1.12 | 0.00 | 12.71 | 159 | 82.39 | 0.98 | 0.92 | False | False |
| vol_mean_vs250[250] & overhead_supply[60] | =1 & <=0 | 268 | 92.16 | 1.10 | 0.00 | 12.55 | 166 | 83.73 | 0.99 | 0.68 | False | False |
| ready_last[250] & obv_divergence | =1 & =0 | 267 | 92.13 | 1.10 | 0.00 | 1.25 | 194 | 84.54 | 1.00 | 0.41 | False | False |
| kse_sma50_gt_200 & ready_last[250] | =1 & =1 | 268 | 91.42 | 1.09 | 0.00 | 1.23 | 175 | 82.86 | 0.98 | 0.91 | False | False |
| overhead_supply[60] & obv_divergence | <=0 & =0 | 294 | 89.80 | 1.08 | 0.00 | 12.78 | 169 | 83.43 | 0.99 | 0.77 | False | False |
| ready_last[250] | =1 | 276 | 90.58 | 1.08 | 0.00 | 1.08 | 200 | 85.00 | 1.01 | 0.14 | False | False |
| vol_mean_vs250[250] & ready_last[250] | =1 & =1 | 276 | 90.58 | 1.08 | 0.00 | 1.08 | 200 | 85.00 | 1.01 | 0.14 | False | False |
| month & obv_divergence | =2 & =0 | 37 | 48.65 | 0.58 | 0.00 | 1.23 | 2 | 50.00 | 0.59 | 0.09 | False | False |
| month | =2 | 37 | 48.65 | 0.58 | 0.00 | 1.08 | 2 | 50.00 | 0.59 | 0.09 | False | False |
| tightest_window & atr_contraction[40] | =40 & <=0.875 | 31 | 45.16 | 0.54 | 0.00 | 1.57 | 28 | 96.43 | 1.14 | 0.97 | False | False |
| kse_sma50_gt_200 & room_to_run[60] | =1 & (4.25,100] | 244 | 91.80 | 1.10 | 0.00 | 1.27 | 134 | 81.34 | 0.96 | 0.94 | False | False |
| kse_sma50_gt_200 & bo_touch_cat[60] | =1 & =1 | 237 | 91.98 | 1.10 | 0.00 | 1.51 | 142 | 79.58 | 0.94 | 1.00 | False | False |
| ready_last[250] & overhead_supply[60] | =1 & <=0 | 242 | 91.74 | 1.10 | 0.00 | 11.92 | 163 | 84.05 | 1.00 | 0.59 | False | False |
| vol_mean_vs250[250] & room_to_run[60] | =1 & (4.25,100] | 246 | 91.06 | 1.09 | 0.00 | 1.14 | 147 | 83.67 | 0.99 | 0.66 | False | False |
| avwap_dist & range_tight[40] | <=9.98 & <=21.5 | 41 | 53.66 | 0.64 | 0.00 | 0.22 | 12 | 91.67 | 1.09 | 0.76 | False | False |
| tightest_window | =40 | 59 | 59.32 | 0.71 | 0.00 | 1.32 | 58 | 89.66 | 1.06 | 0.90 | False | False |
| vol_mean_vs250[250] & bo_touch_cat[60] | =1 & =1 | 238 | 91.18 | 1.09 | 0.00 | 1.26 | 156 | 82.05 | 0.97 | 0.94 | False | False |
| overhead_supply[60] | <=0 | 304 | 88.16 | 1.06 | 0.00 | 13.02 | 172 | 83.72 | 0.99 | 0.70 | False | False |
| obv_divergence & room_to_run[60] | =0 & (4.25,100] | 270 | 89.26 | 1.07 | 0.00 | 1.17 | 151 | 83.44 | 0.99 | 0.72 | False | False |
| tightest_window & obv_divergence | =40 & =0 | 57 | 61.40 | 0.74 | 0.00 | 1.56 | 58 | 89.66 | 1.06 | 0.90 | False | False |
| ready_last[250] & bo_touch_cat[60] | =1 & =1 | 218 | 91.28 | 1.09 | 0.00 | 1.27 | 152 | 82.89 | 0.98 | 0.83 | False | False |
| obv_divergence & bo_touch_cat[60] | =0 & =1 | 264 | 89.39 | 1.07 | 0.00 | 1.27 | 156 | 81.41 | 0.97 | 0.98 | False | False |
| atr_contraction[40] & range_tight[40] | <=0.875 & <=21.5 | 36 | 55.56 | 0.67 | 0.00 | 0.39 | 19 | 89.47 | 1.06 | 0.74 | False | False |
| ready_last[250] & room_to_run[60] | =1 & (4.25,100] | 221 | 90.95 | 1.09 | 0.00 | 1.15 | 144 | 84.72 | 1.00 | 0.42 | False | False |
| kse_ret[40] | (1.67,5.36] | 74 | 66.22 | 0.79 | 0.00 | 0.91 | 31 | 77.42 | 0.92 | 0.12 | False | False |
| overhead_supply[60] & room_to_run[60] | <=0 & (4.25,100] | 247 | 89.47 | 1.07 | 0.00 | 13.19 | 127 | 82.68 | 0.98 | 0.80 | False | False |
| obv_divergence | =0 | 359 | 84.96 | 1.02 | 0.00 | 1.16 | 205 | 83.90 | 0.99 | 0.86 | False | False |
| atr_contraction[40] | <=0.875 | 74 | 67.57 | 0.81 | 0.00 | 0.51 | 92 | 88.04 | 1.04 | 0.90 | False | False |
| avwap_dist | <=9.98 | 74 | 67.57 | 0.81 | 0.00 | 0.26 | 29 | 89.66 | 1.06 | 0.80 | False | False |
| room_to_run[60] | (4.25,100] | 276 | 88.04 | 1.05 | 0.00 | 1.00 | 151 | 83.44 | 0.99 | 0.72 | False | False |
| kse_ret[40] | (9.89,18.1] | 75 | 98.67 | 1.18 | 0.00 | 1.53 | 116 | 84.48 | 1.00 | 0.48 | False | False |
| overhead_supply[60] & shakeouts[250] | <=0 & (0,1] | 91 | 96.70 | 1.16 | 0.00 | 12.00 | 51 | 84.31 | 1.00 | 0.50 | False | False |
| overhead_supply[60] & bo_touch_cat[60] | <=0 & =1 | 238 | 89.08 | 1.07 | 0.00 | 20.02 | 128 | 81.25 | 0.96 | 0.94 | False | False |
| obv_divergence & atr_contraction[40] | =0 & <=0.875 | 73 | 68.49 | 0.82 | 0.00 | 0.61 | 87 | 87.36 | 1.04 | 0.84 | False | False |
| kse_vs_sma50 | (1.76,4.02] | 73 | 68.49 | 0.82 | 0.00 | 1.06 | 22 | 81.82 | 0.97 | 0.36 | False | False |
| range_tight[40] | <=21.5 | 74 | 68.92 | 0.83 | 0.00 | 0.43 | 31 | 83.87 | 0.99 | 0.47 | False | False |
| bo_touch_cat[60] | =1 | 272 | 87.87 | 1.05 | 0.00 | 1.08 | 162 | 82.10 | 0.97 | 0.95 | False | False |
| shakeouts[250] | (0,1] | 102 | 95.10 | 1.14 | 0.00 | 1.10 | 65 | 87.69 | 1.04 | 0.19 | False | False |
| vol_mean_vs250[250] & shakeouts[250] | =1 & (0,1] | 102 | 95.10 | 1.14 | 0.00 | 1.10 | 65 | 87.69 | 1.04 | 0.19 | False | False |
| kse_sma50_gt_200 & base_len | =1 & >118 | 68 | 98.53 | 1.18 | 0.00 | 1.68 | 16 | 75.00 | 0.89 | 0.86 | False | False |
| kse_ret[40] & obv_divergence | (1.67,5.36] & =0 | 71 | 69.01 | 0.83 | 0.00 | 1.04 | 31 | 77.42 | 0.92 | 0.12 | False | False |
| ready_last[250] & shakeouts[250] | =1 & (0,1] | 93 | 95.70 | 1.15 | 0.00 | 1.11 | 65 | 87.69 | 1.04 | 0.19 | False | False |
| obv_divergence & shakeouts[250] | =0 & (0,1] | 100 | 95.00 | 1.14 | 0.00 | 1.26 | 64 | 87.50 | 1.04 | 0.20 | False | False |
| kse_sma50_gt_200 & upper_half_share[250] | =1 & >44.8 | 56 | 100.00 | 1.20 | 0.00 | 1.05 | 64 | 90.62 | 1.07 | 0.05 | False | True |
| obv_divergence & range_tight[40] | =0 & <=21.5 | 72 | 69.44 | 0.83 | 0.00 | 0.52 | 31 | 83.87 | 0.99 | 0.47 | False | False |
| vol_mean_vs250[250] & lower_highs | =1 & >4 | 54 | 100.00 | 1.20 | 0.01 | 1.29 | 11 | 63.64 | 0.75 | 0.97 | False | False |
| kse_sma50_gt_200 & lower_highs | =1 & >4 | 53 | 100.00 | 1.20 | 0.01 | 1.69 | 11 | 63.64 | 0.75 | 0.97 | False | False |
| bo_touch_cat[60] & lower_highs | =1 & >4 | 53 | 100.00 | 1.20 | 0.01 | 1.03 | 10 | 70.00 | 0.83 | 0.90 | False | False |
| obv_divergence & base_len | =0 & >118 | 72 | 97.22 | 1.16 | 0.01 | 1.25 | 15 | 73.33 | 0.87 | 0.89 | False | False |
| higher_lows | (1,2] | 83 | 71.08 | 0.85 | 0.01 | 1.42 | 58 | 82.76 | 0.98 | 0.35 | False | False |
| kse_ret[40] & kse_vs_sma50 | (1.67,5.36] & (1.76,4.02] | 35 | 62.86 | 0.75 | 0.01 | 0.97 | 9 | 77.78 | 0.92 | 0.29 | False | False |
| kse_sma50_gt_200 & shakeouts[250] | =1 & (0,1] | 96 | 94.79 | 1.14 | 0.01 | 1.26 | 56 | 85.71 | 1.02 | 0.37 | False | False |
| vol_mean_vs250[250] & base_len | =1 & >118 | 71 | 97.18 | 1.16 | 0.01 | 1.29 | 16 | 75.00 | 0.89 | 0.86 | False | False |
| obv_divergence & upper_half_share[250] | =0 & >44.8 | 60 | 98.33 | 1.18 | 0.01 | 1.06 | 69 | 91.30 | 1.08 | 0.03 | False | True |
| vol_mean_vs250[250] & upper_half_share[250] | =1 & >44.8 | 60 | 98.33 | 1.18 | 0.01 | 0.91 | 72 | 91.67 | 1.09 | 0.02 | False | True |
| upper_half_share[250] | >44.8 | 60 | 98.33 | 1.18 | 0.01 | 0.91 | 72 | 91.67 | 1.09 | 0.02 | False | True |
| ready_last[250] & lower_highs | =1 & >4 | 50 | 100.00 | 1.20 | 0.01 | 1.33 | 11 | 63.64 | 0.75 | 0.97 | False | False |
| lower_highs & base_len | >4 & >118 | 48 | 100.00 | 1.20 | 0.01 | 1.10 | 8 | 75.00 | 0.89 | 0.77 | False | False |
| lower_highs | >4 | 58 | 98.28 | 1.18 | 0.01 | 1.12 | 11 | 63.64 | 0.75 | 0.97 | False | False |
| overhead_supply[60] & lower_highs | <=0 & >4 | 58 | 98.28 | 1.18 | 0.01 | 15.07 | 11 | 63.64 | 0.75 | 0.97 | False | False |
| obv_divergence & lower_highs | =0 & >4 | 58 | 98.28 | 1.18 | 0.01 | 1.30 | 10 | 60.00 | 0.71 | 0.99 | False | False |
| breadth_above50 | <=45.2 | 76 | 71.05 | 0.85 | 0.01 | 0.38 | 21 | 90.48 | 1.07 | 0.79 | False | False |
| ready_last[250] & base_len | =1 & >118 | 66 | 96.97 | 1.16 | 0.01 | 1.29 | 16 | 75.00 | 0.89 | 0.86 | False | False |
| room_to_run[60] & bo_touch_cat[60] | (4.25,100] & =1 | 209 | 89.00 | 1.07 | 0.01 | 1.15 | 111 | 80.18 | 0.95 | 0.96 | False | False |
| overhead_supply[60] & base_len | <=0 & >118 | 74 | 95.95 | 1.15 | 0.01 | 15.21 | 16 | 75.00 | 0.89 | 0.86 | False | False |
| base_len | >118 | 74 | 95.95 | 1.15 | 0.01 | 1.06 | 16 | 75.00 | 0.89 | 0.86 | False | False |
| bo_touch_cat[60] & base_len | =1 & >118 | 65 | 96.92 | 1.16 | 0.01 | 0.95 | 15 | 73.33 | 0.87 | 0.89 | False | False |
| ready_last[250] & upper_half_share[250] | =1 & >44.8 | 55 | 98.18 | 1.18 | 0.01 | 0.87 | 72 | 91.67 | 1.09 | 0.02 | False | True |
| overhead_supply[60] & upper_half_share[250] | <=0 & >44.8 | 54 | 98.15 | 1.18 | 0.01 | 12.84 | 57 | 91.23 | 1.08 | 0.05 | False | True |
| bo_touch_cat[60] & shakeouts[250] | =1 & (0,1] | 80 | 95.00 | 1.14 | 0.01 | 1.27 | 53 | 84.91 | 1.01 | 0.45 | False | False |
| slope_sma200 | (-0.445,0.361] | 63 | 96.83 | 1.16 | 0.01 | 1.33 | 25 | 92.00 | 1.09 | 0.13 | False | False |
| bo_touch_cat[60] & upper_half_share[250] | =1 & >44.8 | 43 | 100.00 | 1.20 | 0.02 | 0.87 | 61 | 90.16 | 1.07 | 0.07 | False | False |
| room_to_run[60] & lower_highs | (4.25,100] & >4 | 52 | 98.08 | 1.17 | 0.02 | 1.49 | 9 | 66.67 | 0.79 | 0.93 | False | False |
| role_reversal[120] | (0,1] | 78 | 94.87 | 1.14 | 0.02 | 1.16 | 41 | 68.29 | 0.81 | 1.00 | False | False |
| tightest_window | =120 | 61 | 96.72 | 1.16 | 0.02 | 3.12 | 29 | 79.31 | 0.94 | 0.79 | False | False |
| room_to_run[60] & base_len | (4.25,100] & >118 | 61 | 96.72 | 1.16 | 0.02 | 1.34 | 12 | 75.00 | 0.89 | 0.82 | False | False |
| obv_divergence & avwap_dist | =0 & <=9.98 | 70 | 71.43 | 0.86 | 0.02 | 0.31 | 27 | 88.89 | 1.05 | 0.76 | False | False |
| obv_divergence & kse_vs_sma50 | =0 & (1.76,4.02] | 70 | 71.43 | 0.86 | 0.02 | 1.22 | 22 | 81.82 | 0.97 | 0.36 | False | False |
| bo_touches[120] | <=0 | 149 | 90.60 | 1.08 | 0.02 | 0.67 | 91 | 79.12 | 0.94 | 0.97 | False | False |
| kse_vs_sma50 | <=1.76 | 75 | 72.00 | 0.86 | 0.02 | 0.42 | 23 | 91.30 | 1.08 | 0.83 | False | False |
| room_to_run[60] & shakeouts[250] | (4.25,100] & (0,1] | 85 | 94.12 | 1.13 | 0.02 | 1.27 | 54 | 85.19 | 1.01 | 0.42 | False | False |
| prior_rally | (16.2,27.6] | 68 | 95.59 | 1.14 | 0.02 | 1.31 | 36 | 91.67 | 1.09 | 0.09 | False | False |
| kse_vs_sma50 | (7.28,10.6] | 76 | 94.74 | 1.13 | 0.02 | 1.71 | 68 | 77.94 | 0.92 | 0.96 | False | False |
| bo_level_age[250] | (150,212] | 39 | 100.00 | 1.20 | 0.02 | 44.29 | 23 | 91.30 | 1.08 | 0.17 | False | False |
| rs_kse[120] | (-5.22,6.75] | 67 | 95.52 | 1.14 | 0.02 | 1.39 | 30 | 76.67 | 0.91 | 0.89 | False | False |
| support_below[120] | (8.73,11.9] | 67 | 95.52 | 1.14 | 0.02 | 1.85 | 33 | 78.79 | 0.93 | 0.83 | False | False |
| room_to_run[60] & upper_half_share[250] | (4.25,100] & >44.8 | 49 | 97.96 | 1.17 | 0.02 | 1.06 | 48 | 91.67 | 1.09 | 0.06 | False | False |
| is_consolidating | =0 | 263 | 87.07 | 1.04 | 0.02 | 1.49 | 114 | 80.70 | 0.96 | 0.94 | False | False |
| is_consolidating | =1 | 107 | 74.77 | 0.90 | 0.02 | 0.52 | 97 | 88.66 | 1.05 | 0.94 | False | False |
| bb_contraction[120] | (0.909,1.3] | 66 | 95.45 | 1.14 | 0.03 | 1.18 | 44 | 84.09 | 1.00 | 0.52 | False | False |
| dist_ath | (-22.7,-7.8] | 74 | 94.59 | 1.13 | 0.03 | 0.69 | 46 | 82.61 | 0.98 | 0.64 | False | False |
| slope_sma20 | (4.35,6.71] | 74 | 94.59 | 1.13 | 0.03 | 2.67 | 52 | 78.85 | 0.93 | 0.90 | False | False |
| share_above_avwap | (13.7,25.3] | 74 | 94.59 | 1.13 | 0.03 | 1.95 | 24 | 91.67 | 1.09 | 0.15 | False | False |
| slope_sma20 | <=1 | 74 | 72.97 | 0.87 | 0.04 | 0.30 | 55 | 90.91 | 1.08 | 0.94 | False | False |
| dist_ath | (-7.8,-1.8] | 74 | 72.97 | 0.87 | 0.04 | 2.18 | 48 | 79.17 | 0.94 | 0.13 | False | False |
| share_above_avwap | (25.3,42.1] | 74 | 72.97 | 0.87 | 0.04 | 1.55 | 44 | 84.09 | 1.00 | 0.48 | False | False |
| obv_divergence & higher_lows | =0 & (1,2] | 80 | 73.75 | 0.88 | 0.05 | 1.64 | 58 | 82.76 | 0.98 | 0.35 | False | False |
| hvn_pos | <=0.35 | 77 | 93.51 | 1.12 | 0.05 | 0.97 | 41 | 73.17 | 0.87 | 0.99 | False | False |
| prior_rally | (27.6,46.2] | 68 | 94.12 | 1.13 | 0.05 | 1.67 | 40 | 82.50 | 0.98 | 0.64 | False | False |
| prior_decline | (-30.5,-26.1] | 68 | 94.12 | 1.13 | 0.05 | 1.44 | 23 | 82.61 | 0.98 | 0.60 | False | False |
| month | =4 | 30 | 66.67 | 0.80 | 0.05 | 0.84 | 13 | 92.31 | 1.09 | 0.79 | False | False |
| higher_lows | >4 | 50 | 96.00 | 1.15 | 0.06 | 1.28 | 9 | 55.56 | 0.66 | 0.99 | False | False |
| bb_compression | =0 | 138 | 89.86 | 1.08 | 0.06 | 1.66 | 171 | 84.80 | 1.01 | 0.36 | False | False |
| avwap_dist | >17.6 | 74 | 93.24 | 1.12 | 0.06 | 35.81 | 47 | 80.85 | 0.96 | 0.77 | False | False |
| base_len | <=49 | 77 | 74.03 | 0.89 | 0.06 | 2.32 | 87 | 87.36 | 1.04 | 0.84 | False | False |
| tightest_window | =250 | 66 | 93.94 | 1.12 | 0.06 | 2.77 | 5 | 40.00 | 0.47 | 1.00 | False | False |
| bo_level_age[250] | >212 | 39 | 97.44 | 1.17 | 0.07 | 93.49 | 14 | 78.57 | 0.93 | 0.73 | False | False |
| vol_after3_x50 | >5.37 | 72 | 93.06 | 1.11 | 0.07 | 5.84 | 58 | 93.10 | 1.10 | 0.02 | True | True |
| days_since_250d_low | <=41.8 | 74 | 74.32 | 0.89 | 0.08 | 0.88 | 8 | 100.00 | 1.19 | 0.89 | False | False |
| new_250d_close_high | =1 | 173 | 78.61 | 0.94 | 0.08 | 11.54 | 95 | 78.95 | 0.94 | 0.03 | False | True |
| new_250d_close_high | =0 | 197 | 87.82 | 1.05 | 0.08 | 0.57 | 116 | 88.79 | 1.05 | 0.03 | False | True |
| month | =11 | 70 | 92.86 | 1.11 | 0.09 | 2.33 | 8 | 87.50 | 1.04 | 0.40 | False | False |
| room_to_run[60] & breadth_above50 | (4.25,100] & <=45.2 | 55 | 72.73 | 0.87 | 0.09 | 0.36 | 10 | 100.00 | 1.19 | 0.92 | False | False |
| role_reversal[120] | <=0 | 196 | 87.76 | 1.05 | 0.09 | 0.94 | 121 | 87.60 | 1.04 | 0.07 | False | False |
| days_since_250d_low | (41.8,103] | 75 | 74.67 | 0.89 | 0.09 | 1.02 | 41 | 90.24 | 1.07 | 0.88 | False | False |
| hvn_pos | (0.55,0.75] | 101 | 76.24 | 0.91 | 0.09 | 1.65 | 51 | 82.35 | 0.98 | 0.33 | False | False |
| updn_vol[250] | >2.02 | 61 | 93.44 | 1.12 | 0.09 | 1.60 | 45 | 73.33 | 0.87 | 0.99 | False | False |

## Placebo (20 label shuffles): kept counts [14, 13, 0, 0, 0, 0, 3, 0, 0, 8, 0, 0, 0, 10, 0, 0, 1, 0, 0, 1] (mean 2.50)

## Logistic regression (best windows, point-in-time features, 64): AUC dev 0.945, OOS 0.427; p vs shuffled 0.915

Largest coefficients: base_len +1.39, upper_half_share[250] +0.94, days_since_250d_low +0.91, hvn_pos -0.85, prior_rally -0.76, new_250d_close_high -0.75, vol_top20pct_share +0.69, obv_divergence -0.68, kse_sma50_gt_200 +0.63, atr_contraction[40] +0.57, triangle -0.56, range_tight[40] +0.43

## V3 vs V3 + surviving point-in-time pattern

| pattern | period | trades | win | avgR |
|---|---|---|---|---|
| V3 (all) | dev | 411 | 52.07 | 0.15 |
| V3 + upper_half_share[250] >44.8 | dev | 89 | 57.30 | 0.14 |
| V3 + vol_mean_vs250[250] & upper_half_share[250] =1 & >44.8 | dev | 89 | 57.30 | 0.14 |
| V3 + ready_last[250] & upper_half_share[250] =1 & >44.8 | dev | 89 | 57.30 | 0.14 |
| V3 + new_250d_close_high =0 | dev | 166 | 51.20 | 0.15 |
| V3 + new_250d_close_high =1 | dev | 245 | 52.65 | 0.14 |
| V3 + obv_divergence & upper_half_share[250] =0 & >44.8 | dev | 86 | 58.14 | 0.15 |
| V3 + overhead_supply[60] & upper_half_share[250] <=0 & >44.8 | dev | 89 | 57.30 | 0.14 |
| V3 + kse_sma50_gt_200 & upper_half_share[250] =1 & >44.8 | dev | 83 | 61.45 | 0.17 |
| V3 (all) | OOS | 357 | 46.50 | 0.10 |
| V3 + upper_half_share[250] >44.8 | OOS | 135 | 51.11 | 0.15 |
| V3 + vol_mean_vs250[250] & upper_half_share[250] =1 & >44.8 | OOS | 135 | 51.11 | 0.15 |
| V3 + ready_last[250] & upper_half_share[250] =1 & >44.8 | OOS | 135 | 51.11 | 0.15 |
| V3 + new_250d_close_high =0 | OOS | 119 | 41.18 | 0.09 |
| V3 + new_250d_close_high =1 | OOS | 238 | 49.16 | 0.10 |
| V3 + obv_divergence & upper_half_share[250] =0 & >44.8 | OOS | 133 | 51.13 | 0.15 |
| V3 + overhead_supply[60] & upper_half_share[250] <=0 & >44.8 | OOS | 135 | 51.11 | 0.15 |
| V3 + kse_sma50_gt_200 & upper_half_share[250] =1 & >44.8 | OOS | 131 | 51.91 | 0.15 |

## Examples (top 3 surviving point-in-time patterns)

| pattern | symbol | event_date | period | label |
|---|---|---|---|---|
| upper_half_share[250] >44.8 | BAPL | 2026-09-02 | OOS | WIN |
| upper_half_share[250] >44.8 | FPJM | 2026-07-07 | OOS | BIG_WIN |
| upper_half_share[250] >44.8 | FATIMA | 2024-10-29 | dev | WIN |
| upper_half_share[250] >44.8 | MFL | 2025-11-13 | OOS | BIG_WIN |
| upper_half_share[250] >44.8 | HUBC | 2025-08-06 | OOS | BIG_WIN |
| upper_half_share[250] >44.8 | ASTL | 2025-09-15 | OOS | FAIL |
| upper_half_share[250] >44.8 | HGFA | 2026-06-16 | OOS | FAIL |
| upper_half_share[250] >44.8 | SKRS | 2026-07-23 | OOS | FAIL |
| upper_half_share[250] >44.8 | KAPCO | 2025-12-16 | OOS | FAIL |
| upper_half_share[250] >44.8 | RPL | 2023-04-27 | dev | FAIL |
| vol_mean_vs250[250] & upper_half_share[250] =1 & >44.8 | BAPL | 2026-09-02 | OOS | WIN |
| vol_mean_vs250[250] & upper_half_share[250] =1 & >44.8 | FPJM | 2026-07-07 | OOS | BIG_WIN |
| vol_mean_vs250[250] & upper_half_share[250] =1 & >44.8 | FATIMA | 2024-10-29 | dev | WIN |
| vol_mean_vs250[250] & upper_half_share[250] =1 & >44.8 | MFL | 2025-11-13 | OOS | BIG_WIN |
| vol_mean_vs250[250] & upper_half_share[250] =1 & >44.8 | HUBC | 2025-08-06 | OOS | BIG_WIN |
| vol_mean_vs250[250] & upper_half_share[250] =1 & >44.8 | ASTL | 2025-09-15 | OOS | FAIL |
| vol_mean_vs250[250] & upper_half_share[250] =1 & >44.8 | HGFA | 2026-06-16 | OOS | FAIL |
| vol_mean_vs250[250] & upper_half_share[250] =1 & >44.8 | SKRS | 2026-07-23 | OOS | FAIL |
| vol_mean_vs250[250] & upper_half_share[250] =1 & >44.8 | KAPCO | 2025-12-16 | OOS | FAIL |
| vol_mean_vs250[250] & upper_half_share[250] =1 & >44.8 | RPL | 2023-04-27 | dev | FAIL |
| ready_last[250] & upper_half_share[250] =1 & >44.8 | HBL | 2025-06-25 | dev | BIG_WIN |
| ready_last[250] & upper_half_share[250] =1 & >44.8 | HIFA | 2025-07-22 | OOS | BIG_WIN |
| ready_last[250] & upper_half_share[250] =1 & >44.8 | AKBL | 2026-05-06 | OOS | WIN |
| ready_last[250] & upper_half_share[250] =1 & >44.8 | IMS | 2026-04-22 | OOS | WIN |
| ready_last[250] & upper_half_share[250] =1 & >44.8 | CSIL | 2025-05-19 | dev | BIG_WIN |
| ready_last[250] & upper_half_share[250] =1 & >44.8 | ASTL | 2025-09-15 | OOS | FAIL |
| ready_last[250] & upper_half_share[250] =1 & >44.8 | HGFA | 2026-06-16 | OOS | FAIL |
| ready_last[250] & upper_half_share[250] =1 & >44.8 | SKRS | 2026-07-23 | OOS | FAIL |
| ready_last[250] & upper_half_share[250] =1 & >44.8 | KAPCO | 2025-12-16 | OOS | FAIL |
| ready_last[250] & upper_half_share[250] =1 & >44.8 | RPL | 2023-04-27 | dev | FAIL |
