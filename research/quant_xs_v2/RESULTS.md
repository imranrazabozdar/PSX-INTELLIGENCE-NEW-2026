# Cross-sectional ranking v2: results

## Verdict
**FAIL. 0 of 42 pre-registered feature x horizon x target specifications pass the pass rule** (group = all, OOS 2025-07-01..2026-12-01).
Several features show strong out-of-sample rank IC that survives BH, but none has a positive executable long-short mean after 1.0% round-trip cost per rebalance and none clears the placebo. The best executable long-short variant (VOL20, h=5, raw target) has OOS net mean -0.24% per rebalance, and its Deflated Sharpe Ratio is about 0 (see section 4). Contamination note: the OOS window was already inspected by earlier studies on this repo, so this is not a clean test. Only data dated after 2026-12-01 would be a clean forward test.

## 1. Pre-registered pass rule, group = all (every OOS specification)
| feature | h | target | OOS IC | IC t | BH pass | OOS LS gross | OOS LS net | placebo 95th | OOS LO net | status |
|---|---|---|---|---|---|---|---|---|---|---|
| REV5 | 1 | raw | +0.0534 | 7.28 | yes | -0.0023 | -0.0084 | -0.0094 | -0.0031 | FAIL |
| REV5 | 1 | exc | +0.0534 | 7.28 | yes | -0.0023 | -0.0084 | -0.0094 | -0.0041 | FAIL |
| REV5 | 3 | raw | +0.0608 | 9.15 | yes | -0.0012 | -0.0077 | -0.0083 | -0.0000 | FAIL |
| REV5 | 3 | exc | +0.0608 | 9.15 | yes | -0.0012 | -0.0077 | -0.0077 | -0.0029 | FAIL |
| REV5 | 5 | raw | +0.0650 | 9.83 | yes | -0.0005 | -0.0064 | -0.0061 | +0.0047 | FAIL |
| REV5 | 5 | exc | +0.0650 | 9.83 | yes | -0.0005 | -0.0064 | -0.0064 | -0.0000 | FAIL |
| MOM12_1 | 1 | raw | -0.0087 | -1.54 | no | -0.0002 | -0.0101 | -0.0093 | -0.0044 | FAIL |
| MOM12_1 | 1 | exc | -0.0087 | -1.54 | no | -0.0002 | -0.0101 | -0.0094 | -0.0054 | FAIL |
| MOM12_1 | 3 | raw | -0.0078 | -1.32 | no | +0.0000 | -0.0090 | -0.0077 | -0.0023 | FAIL |
| MOM12_1 | 3 | exc | -0.0078 | -1.32 | no | +0.0000 | -0.0090 | -0.0080 | -0.0051 | FAIL |
| MOM12_1 | 5 | raw | -0.0067 | -1.10 | no | +0.0011 | -0.0083 | -0.0062 | +0.0016 | FAIL |
| MOM12_1 | 5 | exc | -0.0067 | -1.10 | no | +0.0011 | -0.0083 | -0.0061 | -0.0031 | FAIL |
| RS_KSE20 | 1 | raw | -0.0372 | -5.07 | yes | +0.0010 | -0.0105 | -0.0093 | -0.0042 | FAIL |
| RS_KSE20 | 1 | exc | -0.0372 | -5.07 | yes | +0.0010 | -0.0105 | -0.0094 | -0.0052 | FAIL |
| RS_KSE20 | 3 | raw | -0.0432 | -5.88 | yes | +0.0015 | -0.0105 | -0.0080 | -0.0011 | FAIL |
| RS_KSE20 | 3 | exc | -0.0432 | -5.88 | yes | +0.0015 | -0.0105 | -0.0077 | -0.0040 | FAIL |
| RS_KSE20 | 5 | raw | -0.0513 | -7.30 | yes | +0.0025 | -0.0094 | -0.0062 | +0.0032 | FAIL |
| RS_KSE20 | 5 | exc | -0.0513 | -7.30 | yes | +0.0025 | -0.0094 | -0.0071 | -0.0016 | FAIL |
| RS_SEC20 | 1 | raw | -0.0311 | -5.04 | yes | +0.0006 | -0.0107 | -0.0094 | -0.0041 | FAIL |
| RS_SEC20 | 1 | exc | -0.0311 | -5.04 | yes | +0.0006 | -0.0107 | -0.0094 | -0.0051 | FAIL |
| RS_SEC20 | 3 | raw | -0.0372 | -5.95 | yes | -0.0002 | -0.0119 | -0.0077 | -0.0022 | FAIL |
| RS_SEC20 | 3 | exc | -0.0372 | -5.95 | yes | -0.0002 | -0.0119 | -0.0077 | -0.0051 | FAIL |
| RS_SEC20 | 5 | raw | -0.0449 | -7.28 | yes | -0.0001 | -0.0105 | -0.0067 | +0.0015 | FAIL |
| RS_SEC20 | 5 | exc | -0.0449 | -7.28 | yes | -0.0001 | -0.0105 | -0.0064 | -0.0032 | FAIL |
| TURN60 | 1 | raw | +0.0352 | 4.35 | yes | -0.0026 | -0.0114 | -0.0094 | -0.0044 | FAIL |
| TURN60 | 1 | exc | +0.0352 | 4.35 | yes | -0.0026 | -0.0114 | -0.0093 | -0.0054 | FAIL |
| TURN60 | 3 | raw | +0.0405 | 4.85 | yes | -0.0063 | -0.0157 | -0.0078 | -0.0030 | FAIL |
| TURN60 | 3 | exc | +0.0405 | 4.85 | yes | -0.0063 | -0.0157 | -0.0076 | -0.0059 | FAIL |
| TURN60 | 5 | raw | +0.0368 | 4.29 | yes | -0.0121 | -0.0214 | -0.0063 | -0.0020 | FAIL |
| TURN60 | 5 | exc | +0.0368 | 4.29 | yes | -0.0121 | -0.0214 | -0.0061 | -0.0067 | FAIL |
| VOL20 | 1 | raw | -0.0726 | -9.22 | yes | +0.0018 | -0.0093 | -0.0094 | -0.0035 | FAIL |
| VOL20 | 1 | exc | -0.0726 | -9.22 | yes | +0.0018 | -0.0093 | -0.0093 | -0.0044 | FAIL |
| VOL20 | 3 | raw | -0.0750 | -9.94 | yes | +0.0051 | -0.0058 | -0.0079 | +0.0009 | FAIL |
| VOL20 | 3 | exc | -0.0750 | -9.94 | yes | +0.0051 | -0.0058 | -0.0080 | -0.0020 | FAIL |
| VOL20 | 5 | raw | -0.0767 | -9.91 | yes | +0.0079 | -0.0024 | -0.0063 | +0.0067 | FAIL |
| VOL20 | 5 | exc | -0.0767 | -9.91 | yes | +0.0079 | -0.0024 | -0.0063 | +0.0019 | FAIL |
| VOLCHG | 1 | raw | -0.0481 | -7.76 | yes | -0.0007 | -0.0117 | -0.0094 | -0.0047 | FAIL |
| VOLCHG | 1 | exc | -0.0481 | -7.76 | yes | -0.0007 | -0.0117 | -0.0094 | -0.0057 | FAIL |
| VOLCHG | 3 | raw | -0.0511 | -8.45 | yes | -0.0020 | -0.0123 | -0.0079 | -0.0022 | FAIL |
| VOLCHG | 3 | exc | -0.0511 | -8.45 | yes | -0.0020 | -0.0123 | -0.0079 | -0.0051 | FAIL |
| VOLCHG | 5 | raw | -0.0557 | -9.34 | yes | -0.0025 | -0.0124 | -0.0063 | +0.0010 | FAIL |
| VOLCHG | 5 | exc | -0.0557 | -9.34 | yes | -0.0025 | -0.0124 | -0.0065 | -0.0038 | FAIL |

Pass rule criteria: DEV and VAL IC same sign; OOS IC passes BH q=0.10; OOS executable L/S net mean > 0 and > placebo 95th; DEV executable L/S net mean > 0. Every group-all row has a negative OOS and DEV net-of-cost L/S mean. OOS IC passes BH for every feature except MOM12_1. The DEV executable L/S net mean is negative for all 21 group-all raw-target specifications (range -0.46% to -1.42% per rebalance),  All 42 rows FAIL.

## 2. Other failed or non-passing results
- Conditioning splits (liquidity terciles, KSE above/below 200-day SMA; the pass rule is not applied to these): of 210 OOS split rows (both targets), only 6 have a positive executable L/S net mean, and all are at most +0.08% per rebalance (VOL20 h=5 kse_below +0.08%, VOL20 h=5 liq_low +0.03%, MOM12_1 h=5 liq_low 0.00%). The remaining 204 are negative. No placebo was run on the splits. See registry.csv (status "n/a (conditioning split)").
- Long-only top-quintile net means on OOS are positive in only 8 of 42 group-all rows (both targets). No placebo was run on long-only means.
- MOM12_1 OOS IC does not pass BH at any horizon.

## 3. Screens (DEV only, informational)
- MI ranking (mean across h, bits): VOL20 0.026, REV5 0.015, RS_KSE20 0.014, RS_SEC20 0.012, TURN60 0.010, VOLCHG 0.009, MOM12_1 0.002. Top-3 frozen for interaction screen: VOL20, REV5, RS_KSE20.
- Interaction screen: only REV5 x RS_KSE20 at h=1 is noted (shuffle p=0.005). The pair is not used in the pass rule. Other pairs, all horizons, are not noted (see output.md section 2).

## 4. Multiple testing and DSR
- Total variants tried (N): 504 portfolio specs (7 features x 3 horizons x 2 targets x 6 groups x 2 portfolio types). Total IC tests on OOS: 252 (BH family). Of these, 202 pass BH at q=0.10 on OOS, mostly because the daily IC series are long and strongly autocorrelated for h>1, and the features are highly correlated with each other. The IC t-stats overstate significance for overlapping horizons (as the plan warns).
- Best OOS executable L/S variant by mean (among 42 group-all LS variants): VOL20, h=5, raw target. OOS net mean -0.24% per rebalance, SR per rebalance -0.071, T=70 rebalances, skew -0.02, kurtosis 2.57. Expected max SR under the null (N=504, trial variance 0.079) is 0.86. DSR = 5e-15, far from significance.

## 5. Caveats and deviations from PLAN.md
1. **Forward window (deviation).** PLAN.md defined forward returns from close_{t+1} to close_{t+h}, which is zero for h=1. Used instead: theoretical = close_t to close_{t+h}; executable = close_{t+1} to close_{t+1+h} (entry at the next close, exit h sessions later). IC and executable portfolios use the executable window.
2. **Costs.** Applied as 0.5% per leg per rebalance: long-only 0.5%, long-short 1.0%. Gross means are reported without cost.
3. **Targets.** The KSE-relative target gives identical daily rank IC and identical L/S spreads to the raw target, because subtracting a single same-day market return does not change cross-sectional ranks. Only long-only means differ. The raw/excess rows are therefore not independent tests.
4. **Quintile cut-offs** were not searched: they are fixed at 20/80 percentiles, so there was no DEV choice to make. The walk-forward feature choice is informational (DEV MI ranking), not a separate portfolio.
5. **Liquidity and regime groups** are intersected with the usable universe, and the KSE regime uses the KSE close vs its 200-day SMA on day t. Liquidity terciles are cross-sectional tercile cuts of the TURN60 percentile.
6. **Price adjustment.** Daily |return| > 40% is set to NaN and treated as zero in an adjusted index. This removes real crashes above 40% (42 cases, e.g. one -91% move); it is the plan rule but can bias tails.
7. **Placebo.** 200 within-day permutations of the feature percentile over the OOS usable set (group all, raw and excess targets). Placebo 95th percentile ranges from -0.0094 to -0.0061 on the raw target.
8. **Sample size.** Only about 350 OOS sessions; OOS rebalances are 355/118/70 for h=1/3/5.
9. **Variant count.** The DSR variance uses the 42 group-all LS variants; N=504 is used in the expected-max formula.

## Files
- PLAN.md (pre-registered), xs_v2.py (study code), output.md (all tables), registry.csv (every test row), RESULTS.md (this file).
