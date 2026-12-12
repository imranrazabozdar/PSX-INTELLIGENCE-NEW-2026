# Announcement-event study: output

Event source: SCS board-meeting calendar (board_meetings_all.csv). The corporate-announcements database is not available.
Raw board-meeting rows in window: 4230. Events after same-stock 10-session dedup and usable-day filter: DEV=1171, OOS=1015, VAL=595 (total 2682).

## 1. Pooled OLS: post5_AR on each pre-feature (cluster-robust SE by event month, small-sample adjusted)
| feature | outcome | period | n | clusters | coef | se_cluster | t | p | bh_pass |
|---|---|---|---|---|---|---|---|---|---|
| pre5_AR | post5_AR | DEV | 1107 | 28 | -0.03968 | 0.04903 | -0.8093 | 0.4183 |  |
| pre5_AR | post5_AR | VAL | 572 | 12 | -0.08129 | 0.07612 | -1.068 | 0.2856 |  |
| pre5_AR | post5_AR | OOS | 1003 | 17 | 0.03994 | 0.03045 | 1.312 | 0.1896 | no |
| pre5_volratio | post5_AR | DEV | 1107 | 28 | -0.000862 | 0.000116 | -7.444 | 0 |  |
| pre5_volratio | post5_AR | VAL | 572 | 12 | -0.00034 | 0.000186 | -1.827 | 0.06765 |  |
| pre5_volratio | post5_AR | OOS | 1003 | 17 | 0.000112 | 4.5e-05 | 2.494 | 0.01263 | no |
| pre5_range | post5_AR | DEV | 1107 | 28 | -0.1599 | 0.1481 | -1.079 | 0.2804 |  |
| pre5_range | post5_AR | VAL | 572 | 12 | -0.4193 | 0.1784 | -2.35 | 0.01879 |  |
| pre5_range | post5_AR | OOS | 1003 | 17 | 0.1477 | 0.2089 | 0.7072 | 0.4794 | no |
| pre5_closeloc | post5_AR | DEV | 1107 | 28 | -0.01103 | 0.01886 | -0.5849 | 0.5586 |  |
| pre5_closeloc | post5_AR | VAL | 572 | 12 | 0.01421 | 0.03002 | 0.4733 | 0.636 |  |
| pre5_closeloc | post5_AR | OOS | 1003 | 17 | 0.002661 | 0.01236 | 0.2152 | 0.8296 | no |
| pre5_gap | post5_AR | DEV | 1107 | 28 | 0.05267 | 0.1402 | 0.3756 | 0.7072 |  |
| pre5_gap | post5_AR | VAL | 572 | 12 | -0.3432 | 0.2391 | -1.435 | 0.1513 |  |
| pre5_gap | post5_AR | OOS | 1003 | 17 | 0.207 | 0.2243 | 0.9227 | 0.3562 | no |

Other outcomes (post1_AR, SAR variants) are in registry.csv; BH family = all OOS coefficient tests (20).

## 2. Mutual information (DEV only, bits, 5 bins)
| feature | MI_sign_bits | MI_post5_bits |
|---|---|---|
| pre5_range | 0.00149 | 0.04076 |
| pre5_volratio | 0.00757 | 0.01688 |
| pre5_closeloc | 0.00295 | 0.01413 |
| pre5_AR | 0.00128 | 0.01399 |
| pre5_gap | 0.00086 | 0.00937 |

## 3. Decile spread of post5_AR by pre-feature (own-period deciles)
| feature | period | n | top_decile_post5 | bottom_decile_post5 | spread |
|---|---|---|---|---|---|
| pre5_AR | DEV | 1107 | -0.01005 | -0.005249 | -0.004798 |
| pre5_AR | VAL | 572 | -0.03075 | -0.01136 | -0.01938 |
| pre5_AR | OOS | 1003 | 0.002646 | -0.009854 | 0.0125 |
| pre5_volratio | DEV | 1107 | -0.01469 | -0.0155 | 0.00081 |
| pre5_volratio | VAL | 572 | -0.03878 | -0.01665 | -0.02213 |
| pre5_volratio | OOS | 1003 | -0.007727 | -0.00983 | 0.002103 |
| pre5_range | DEV | 1107 | -0.01452 | -0.005151 | -0.009365 |
| pre5_range | VAL | 572 | -0.0479 | -0.008393 | -0.0395 |
| pre5_range | OOS | 1003 | 0.003168 | -0.008824 | 0.01199 |
| pre5_closeloc | DEV | 1107 | -0.01302 | -0.004645 | -0.008372 |
| pre5_closeloc | VAL | 572 | -0.01612 | -0.02096 | 0.00484 |
| pre5_closeloc | OOS | 1003 | -0.007357 | -0.00498 | -0.002377 |
| pre5_gap | DEV | 1107 | -0.006225 | -0.009523 | 0.003298 |
| pre5_gap | VAL | 572 | -0.02829 | -0.01209 | -0.01621 |
| pre5_gap | OOS | 1003 | -0.001044 | -0.01442 | 0.01338 |

## 4. Conditional 3x3 table for top-MI pair (pre5_range x pre5_volratio; tercile cuts frozen on DEV)
| period | pair | cell_a | cell_b | n | mean_post5 |
|---|---|---|---|---|---|
| DEV | pre5_range x pre5_volratio | 0 | 0 | 175 | -0.008221 |
| DEV | pre5_range x pre5_volratio | 0 | 1 | 131 | -0.001525 |
| DEV | pre5_range x pre5_volratio | 0 | 2 | 63 | -0.000669 |
| DEV | pre5_range x pre5_volratio | 1 | 0 | 119 | -0.0107 |
| DEV | pre5_range x pre5_volratio | 1 | 1 | 146 | -0.003362 |
| DEV | pre5_range x pre5_volratio | 1 | 2 | 104 | -0.002163 |
| DEV | pre5_range x pre5_volratio | 2 | 0 | 75 | -0.0146 |
| DEV | pre5_range x pre5_volratio | 2 | 1 | 92 | -0.000952 |
| DEV | pre5_range x pre5_volratio | 2 | 2 | 202 | -0.008551 |
| VAL | pre5_range x pre5_volratio | 0 | 0 | 63 | -0.005309 |
| VAL | pre5_range x pre5_volratio | 0 | 1 | 46 | -0.01542 |
| VAL | pre5_range x pre5_volratio | 0 | 2 | 10 | -0.02895 |
| VAL | pre5_range x pre5_volratio | 1 | 0 | 64 | -0.01611 |
| VAL | pre5_range x pre5_volratio | 1 | 1 | 79 | -0.005251 |
| VAL | pre5_range x pre5_volratio | 1 | 2 | 29 | 0.009823 |
| VAL | pre5_range x pre5_volratio | 2 | 0 | 68 | -0.009127 |
| VAL | pre5_range x pre5_volratio | 2 | 1 | 83 | -0.01959 |
| VAL | pre5_range x pre5_volratio | 2 | 2 | 130 | -0.02614 |
| OOS | pre5_range x pre5_volratio | 0 | 0 | 135 | -0.01228 |
| OOS | pre5_range x pre5_volratio | 0 | 1 | 70 | -0.009491 |
| OOS | pre5_range x pre5_volratio | 0 | 2 | 11 | -0.002747 |
| OOS | pre5_range x pre5_volratio | 1 | 0 | 122 | -0.01686 |
| OOS | pre5_range x pre5_volratio | 1 | 1 | 96 | -0.002908 |
| OOS | pre5_range x pre5_volratio | 1 | 2 | 41 | -0.01842 |
| OOS | pre5_range x pre5_volratio | 2 | 0 | 152 | -0.01073 |
| OOS | pre5_range x pre5_volratio | 2 | 1 | 164 | -0.006026 |
| OOS | pre5_range x pre5_volratio | 2 | 2 | 212 | -0.004237 |

## 5. Splits (top-decile events by DEV cut): KSE regime and liquidity
| feature | period | split | group | n_top | top_exec_net |
|---|---|---|---|---|---|
| pre5_AR | DEV | KSE regime | above | 68 | -0.003795 |
| pre5_AR | DEV | KSE regime | below | 23 | -0.02214 |
| pre5_AR | DEV | liquidity | low | 47 | -0.008233 |
| pre5_AR | DEV | liquidity | mid | 33 | -0.03541 |
| pre5_AR | DEV | liquidity | high | 31 | -0.003701 |
| pre5_AR | VAL | KSE regime | above | 79 | -0.02521 |
| pre5_AR | VAL | KSE regime | below | 0 |  |
| pre5_AR | VAL | liquidity | low | 29 | -0.05313 |
| pre5_AR | VAL | liquidity | mid | 21 | -0.01461 |
| pre5_AR | VAL | liquidity | high | 29 | -0.004977 |
| pre5_AR | OOS | KSE regime | above | 109 | -0.007648 |
| pre5_AR | OOS | KSE regime | below | 27 | -0.006641 |
| pre5_AR | OOS | liquidity | low | 34 | 0.01085 |
| pre5_AR | OOS | liquidity | mid | 44 | -0.02078 |
| pre5_AR | OOS | liquidity | high | 58 | -0.00806 |
| pre5_volratio | DEV | KSE regime | above | 68 | -0.01756 |
| pre5_volratio | DEV | KSE regime | below | 19 | -0.004412 |
| pre5_volratio | DEV | liquidity | low | 62 | -0.0189 |
| pre5_volratio | DEV | liquidity | mid | 39 | -0.01839 |
| pre5_volratio | DEV | liquidity | high | 10 | -0.02964 |
| pre5_volratio | VAL | KSE regime | above | 66 | -0.04292 |
| pre5_volratio | VAL | KSE regime | below | 0 |  |
| pre5_volratio | VAL | liquidity | low | 39 | -0.06406 |
| pre5_volratio | VAL | liquidity | mid | 14 | -0.01005 |
| pre5_volratio | VAL | liquidity | high | 13 | -0.01491 |
| pre5_volratio | OOS | KSE regime | above | 70 | -0.02054 |
| pre5_volratio | OOS | KSE regime | below | 16 | 0.03615 |
| pre5_volratio | OOS | liquidity | low | 40 | 0.02338 |
| pre5_volratio | OOS | liquidity | mid | 31 | -0.04396 |
| pre5_volratio | OOS | liquidity | high | 15 | -0.02879 |
| pre5_range | DEV | KSE regime | above | 57 | -0.0216 |
| pre5_range | DEV | KSE regime | below | 26 | 0.01094 |
| pre5_range | DEV | liquidity | low | 67 | -0.02127 |
| pre5_range | DEV | liquidity | mid | 27 | -0.006393 |
| pre5_range | DEV | liquidity | high | 17 | -0.03345 |
| pre5_range | VAL | KSE regime | above | 123 | -0.03616 |
| pre5_range | VAL | KSE regime | below | 0 |  |
| pre5_range | VAL | liquidity | low | 72 | -0.04436 |
| pre5_range | VAL | liquidity | mid | 27 | -0.03901 |
| pre5_range | VAL | liquidity | high | 24 | -0.008374 |
| pre5_range | OOS | KSE regime | above | 221 | -0.01144 |
| pre5_range | OOS | KSE regime | below | 51 | 0.004773 |
| pre5_range | OOS | liquidity | low | 91 | 0.008403 |
| pre5_range | OOS | liquidity | mid | 99 | -0.01927 |
| pre5_range | OOS | liquidity | high | 82 | -0.01393 |
| pre5_closeloc | DEV | KSE regime | above | 57 | -0.02004 |
| pre5_closeloc | DEV | KSE regime | below | 29 | -0.02059 |
| pre5_closeloc | DEV | liquidity | low | 61 | -0.01717 |
| pre5_closeloc | DEV | liquidity | mid | 23 | -0.02412 |
| pre5_closeloc | DEV | liquidity | high | 27 | -0.01474 |
| pre5_closeloc | VAL | KSE regime | above | 44 | -0.02178 |
| pre5_closeloc | VAL | KSE regime | below | 0 |  |
| pre5_closeloc | VAL | liquidity | low | 17 | -0.06483 |
| pre5_closeloc | VAL | liquidity | mid | 17 | -0.002847 |
| pre5_closeloc | VAL | liquidity | high | 10 | 0.01922 |
| pre5_closeloc | OOS | KSE regime | above | 43 | -0.01111 |
| pre5_closeloc | OOS | KSE regime | below | 17 | -0.02904 |
| pre5_closeloc | OOS | liquidity | low | 14 | -0.01584 |
| pre5_closeloc | OOS | liquidity | mid | 24 | -0.03722 |
| pre5_closeloc | OOS | liquidity | high | 22 | 0.006527 |
| pre5_gap | DEV | KSE regime | above | 49 | -0.01346 |
| pre5_gap | DEV | KSE regime | below | 25 | 0.00042 |
| pre5_gap | DEV | liquidity | low | 71 | -0.01132 |
| pre5_gap | DEV | liquidity | mid | 30 | -0.005137 |
| pre5_gap | DEV | liquidity | high | 10 | -0.0288 |
| pre5_gap | VAL | KSE regime | above | 76 | -0.03427 |
| pre5_gap | VAL | KSE regime | below | 0 |  |
| pre5_gap | VAL | liquidity | low | 50 | -0.03553 |
| pre5_gap | VAL | liquidity | mid | 15 | -0.04986 |
| pre5_gap | VAL | liquidity | high | 11 | -0.007264 |
| pre5_gap | OOS | KSE regime | above | 80 | 0.000738 |
| pre5_gap | OOS | KSE regime | below | 21 | -0.03188 |
| pre5_gap | OOS | liquidity | low | 39 | -0.008976 |
| pre5_gap | OOS | liquidity | mid | 35 | -0.001596 |
| pre5_gap | OOS | liquidity | high | 27 | -0.007573 |

## 6. Executable top-decile long (DEV cut; entry close E+1, exit close E+5; net of 0.5%) with OOS placebo
| kind | feature | outcome | adj | period | n | exec_net_mean | theo_gross_mean | placebo95_exec | status |
|---|---|---|---|---|---|---|---|---|---|
| EXEC_TOP_DECILE | pre5_AR | post5_AR | AR | DEV | 111 | -0.01505 | -0.02724 |  | FAIL |
| EXEC_TOP_DECILE | pre5_AR | post5_AR | AR | VAL | 79 | -0.02521 | -0.03593 |  | FAIL |
| EXEC_TOP_DECILE | pre5_AR | post5_AR | AR | OOS | 136 | -0.007448 | -0.005007 | 0.01645 | FAIL |
| EXEC_TOP_DECILE | pre5_volratio | post5_AR | AR | DEV | 111 | -0.01969 | -0.03198 |  | FAIL |
| EXEC_TOP_DECILE | pre5_volratio | post5_AR | AR | VAL | 66 | -0.04292 | -0.04966 |  | FAIL |
| EXEC_TOP_DECILE | pre5_volratio | post5_AR | AR | OOS | 86 | -0.009994 | -0.002012 | 0.0216 | FAIL |
| EXEC_TOP_DECILE | pre5_range | post5_AR | AR | DEV | 111 | -0.01952 | -0.02541 |  | FAIL |
| EXEC_TOP_DECILE | pre5_range | post5_AR | AR | VAL | 123 | -0.03616 | -0.0381 |  | FAIL |
| EXEC_TOP_DECILE | pre5_range | post5_AR | AR | OOS | 272 | -0.008401 | -0.001367 | 0.02739 | FAIL |
| EXEC_TOP_DECILE | pre5_closeloc | post5_AR | AR | DEV | 111 | -0.01802 | -0.01946 |  | FAIL |
| EXEC_TOP_DECILE | pre5_closeloc | post5_AR | AR | VAL | 44 | -0.02178 | -0.02033 |  | FAIL |
| EXEC_TOP_DECILE | pre5_closeloc | post5_AR | AR | OOS | 60 | -0.01619 | -0.01214 | 0.02369 | FAIL |
| EXEC_TOP_DECILE | pre5_gap | post5_AR | AR | DEV | 111 | -0.01123 | -0.01453 |  | FAIL |
| EXEC_TOP_DECILE | pre5_gap | post5_AR | AR | VAL | 76 | -0.03427 | -0.03117 |  | FAIL |
| EXEC_TOP_DECILE | pre5_gap | post5_AR | AR | OOS | 101 | -0.006044 | 0.000416 | 0.0402 | FAIL |

## 7. Placebo 95th percentiles (OOS, 200 draws, one random valid date per event stock)
| feature | placebo95_exec | placebo95_coef |
|---|---|---|
| pre5_AR | 0.01645 | 0.123 |
| pre5_volratio | 0.0216 | 0.001297 |
| pre5_range | 0.02739 | 0.5809 |
| pre5_closeloc | 0.02369 | 0.07279 |
| pre5_gap | 0.0402 | 0.9391 |

