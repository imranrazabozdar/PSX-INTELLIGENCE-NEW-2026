# PSX volume intelligence study: results

Plan: PLAN.md (committed before results). Code: volume_study.py, analysis.py. Raw: volume_results.json.
Caveat: VAL (2024-07..2025-06) was already inspected by PASL and upper-lock studies. Nothing here is confirmatory evidence. LEG was not used.

## Verdict
**No feature passes the full pre-registered rule.** Volume carries modest short-horizon predictive information beyond the baseline, but it is mostly tied to reversal and price-position effects.

## T1 Univariate rank IC (overlap-corrected t, BH over 80 VAL tests)
11 of 80 VAL tests pass BH q<0.10, all with the same sign in DEV and VAL:
- rv5, h1: IC 0.022 (DEV) / 0.023 (VAL), t 3.96, q 0.001
- rv10, h1: 0.018 / 0.021, q 0.005
- rv20, h1: 0.015 / 0.016, q 0.070 (fails BH)
- closeloc, h1/3/5/10: about -0.04 to -0.05 in both periods, q <= 0.0001 at h1, 3, 5
- pvcorr10, h1/3: about -0.03 to -0.05, q <= 0.005
- absorb, comp_rv5 (h1): significant but small

Sign pattern: high relative volume predicts next-day gains; high close location and positive price-volume correlation predict next-day losses. Both look like short-term reversal.

## T2 Contemporaneous vs predictive (DEV)
Volume-shock features correlate strongly with same-day absolute return (IC 0.21–0.29 for rv5–rv60, comp_rv5 0.29). Predictive IC at h1 is 0.02 and falls to about 0 by h5. Most volume information is contemporaneous and is not predictive.

## T3 Incremental value over baseline (ret1, ret5, ret20, vol20, turnover, Amihud, regime), HGB, VAL
| h | baseline IC | with volume IC | increment | block 95% CI |
|---|---|---|---|---|
| 1 | 0.076 | 0.093 | +0.017 | [+0.011, +0.024] |
| 3 | 0.070 | 0.074 | +0.004 | [-0.004, +0.016] |
| 5 | 0.050 | 0.061 | +0.011 | [+0.001, +0.020] |
| 10 | 0.023 | 0.037 | +0.014 | [-0.002, +0.030] |
| 20 | 0.004 | -0.006 | -0.010 | [-0.029, +0.011] |

Caveat: the volume set includes price-based features (closeloc, pvcorr, absorb, comp), so the increment may be price-structure information rather than volume itself. The correct control (baseline plus those price features) is not run yet.

## T4 Mutual information with 5-day excess return (DEV)
rv60 0.021 vs placebo 0.007 (above). logturn60 0.014 vs 0.001 (above). rv5 and rv10 are at or below placebo. sync_mkt 0.016 vs 0.015 placebo, but sync_mkt is constant within each date, so the within-date shuffle is meaningless for it. Synchronisation was therefore not tested cross-sectionally (see limitations).

## T5 Sequence mining (3-day state: volume bin x return sign)
Base rate of top-tercile 5-day excess return: 0.338 (DEV), 0.337 (VAL).
The top DEV pattern by lift that also survives in VAL is **3d|3d|3d** (three consecutive days with rv20 >= 2.5 and down moves):
- DEV: 320 events, p=0.394, lift 1.17
- VAL: 194 events, top-tercile rate about 0.47 (lift 1.41 over the 0.337 base), z = 4.06, p < 0.0001. The printed VAL_p column is overwritten by the p-value in analysis.py, so the rate is recovered as lift x base rate.
Among the 10 DEV-selected patterns, it has BH q 0.0005. Interpretation: heavy-volume selloff runs are followed by above-average returns over the next 5 days. This is a capitulation-reversal pattern, close to the rejected 5-day reversal factor R7. Not tested executably.

## T6 Volume-profile clustering (k=4, DEV fit)
The VAL spread of cluster means (0.54%) exceeds the placebo 95th percentile (0.28%), but the cluster signs are not stable: cluster 1 is -0.10% in DEV and +0.26% in VAL, and cluster 3 is +0.05% in DEV and -0.06% in VAL. Labels are arbitrary, so only same-cluster sign consistency counts. **FAIL.**

## T7 Executable top decile (direction fixed by DEV IC sign), placebo = random within-date picks
Positive VAL top-decile versus its 95th-percentile placebo, at h=20 only:
- rv5: 4.78% vs placebo p95 4.76%
- rv10: 5.44% vs 4.81%
- rv20: 5.10% vs 4.80%
- absorb, accel, comp, rv60, rv20xamihud: similar small margins
The 20-day returns sit around 4–5% in both DEV and VAL. VAL was a strong market (KSE-100 +56%), so the placebo mean is already about 4.3%. The margin over placebo is about 0.3–0.6% over 20 overlapping days, which is within noise and unadjusted for capacity or circuit limits. DEV top-decile returns are not comparable (accel is negative in DEV). No h=1 or h=5 feature passes this gate (comp at h=5 passes by 0.1%).

## Pass rule summary
- IC gate (same sign, BH q<0.10): passes for rv5, rv10, pvcorr10 and closeloc at several horizons.
- Incremental gate: passes at h=1 and h=5 (full volume set, not per feature).
- Executable gate: fails at h=1 and h=5. Passes at h=20 only, by a margin within noise.
- Clustering: FAIL. Sequence pattern 3d|3d|3d: statistically strong on VAL but not executed and reversal-like.
**Overall: no candidate. The volume signal is real but mostly short-horizon reversal, and it does not survive executable testing.**

## Limitations and bugs found
1. sync_mkt and sec_sync are constant within each date, so cross-sectional IC and within-date placebos are undefined for them. Synchronisation was not tested properly. A time-series test would need a separate plan.
2. The volume set contains price-based features (closeloc, pvcorr10, absorb, comp), so "volume beyond price" is not cleanly separated yet.
3. VAL is inspected. Only a forward window would be clean.
4. analysis.py overwrites the VAL_p column (rate) with the p-value in T5. Fix the column name before reuse.
5. Survivorship bias (current symbol list) inflates long-only results.
6. No change-point detection was run (stated in the plan).
