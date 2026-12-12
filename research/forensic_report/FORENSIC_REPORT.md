# Forensic report: Experiment 3 candidate, volume-study corrections, and remaining methods

Scope: audit of the Experiment 3 candidate (quant_discovery_v3), correction of the volume-study implementation, and the remaining methods (Matrix Profile, cross-stock networks, stress-state clustering, time-series synchronisation).
Frozen model, thresholds and original results were not changed. Original result files are preserved; corrected outputs live in new files.

## 0. Ground rules and contamination
- DEV = 2021-09-20..2024-06-30. All development choices use DEV only (with an internal 2/3 : 1/3 split where useful).
- VAL = 2024-07-01..2025-06-30. **Inspected** by earlier PASL and upper-lock studies. Every VAL result here is a re-look, not confirmation.
- LEG = 2025-07-01..2026-12-01. Inspected by several earlier studies. Not used.
- No clean out-of-sample window exists in this repository. Forward data after 2026-12-01 is needed (see section 8).

## 1. Corrections log (all implementation defects found and fixed)
Original files were kept. Each fix is in a new or re-run output.

| # | Where | Defect | Effect | Fix |
|---|---|---|---|---|
| C1 | volume_intel/analysis.py, T5 | `VAL_p` column overwritten by p-value, so the validation rate was not stored separately | The printed `VAL_p = 0.0000` was a p-value, not a rate. Our note briefly described it wrongly | volume_v2.py stores `DEV_rate`, `VAL_rate`, `VAL_z`, `VAL_p_two_sided` as separate fields; independent recount matches (DEV n=320 rate 0.397; VAL n=194 rate 0.474) |
| C2 | volume_intel/analysis.py, T5 | `pd.cut` applied to a DataFrame crashed (first attempt); state encoding then rebuilt | None on results (crash, not wrong output) | state built with `np.digitize` on wide arrays |
| C3 | volume_intel/analysis.py | infinite values from zero-volume baselines crashed T4 | None (crash) | `replace(inf, nan)` at load |
| C4 | volume_intel/volume_v2.py | run-length feature used grouping on a DataFrame (crash) | None (crash) | per-column loop |
| C5 | volume_intel/volume_v2.py | train/test splits built before pattern columns were added (KeyError) | None (crash) | splits rebuilt after columns added |
| C6 | forensic/other_methods.py, Matrix Profile | returned 0 rows (first run); second run gave NaN distances because windows containing missing returns produced NaN minima | MP result in the first output file is void | corrected in remaining_v2.py: windows with missing returns excluded; assertion on row count |
| C7 | forensic/other_methods.py, stress clusters | stale hard-coded note said cluster 1 is absent in validation; this came from an earlier 3-feature run | The note is wrong. The rerun has all 3 clusters present (DEV 161/165/290, VAL 80/102/65) | corrected output in remaining_v2_results.json; the old note is retained in the old file only |
| C8 | forensic/forensic_c.py, long-only measure | "top decile minus universe" cancels the cost term, so every cost scenario printed the same number | Cost sensitivity was invisible | absolute net top-decile returns added (forensic_exec.py) |
| C9 | forensic/forensic_c.py, locked-trade filter | excluded |entry gap| >= 9.5% in both directions and |exit return| >= 9.5% in both directions. Upper-locked exits are fillable; lower-locked buys are fillable. Removing them removed the strongest winners | The "collapse to +0.06%" from the first forensic run was an artefact of this filter | forensic_exec.py tests fillability directionally (unfillable = upper-locked buy, lower-locked sell) |
| C10 | forensic/forensic_c.py, ties | NaN spreads when predictions tie | Spreads reported NaN for some rows | nanmean with coverage counts |
| C11 | forensic/forensic_c.py, placebo | scalar note written before the dictionary existed (KeyError) | Battery stopped after placebo | removed; re-run complete |
| C12 | volume_intel analysis, T4/T5 synchronisation | date-constant features (sync_mkt, sec_sync) used in cross-sectional IC and within-date shuffle placebos: undefined | Synchronisation was never tested properly in the first study | replaced by time-series tests (section 5) |

## 2. Experiment 3 forensic audit (frozen candidate: HGB on ret5, amihud, compress; fit DEV, score VAL)
Reproduced exactly: VAL top-minus-bottom decile +0.586%.

### 2a. Independence and interaction
- Single features, long-only excess over universe (VAL): ret5 +0.05%, amihud +0.31%, compress +0.38%. None alone reproduces the candidate's excess.
- Pairs and triple, HGB vs additive linear vs linear with pairwise products (VAL excess over universe):
  - ret5+amihud+compress: HGB 0.59%, additive linear 0.21%, linear with pairs −0.06%.
  - Interaction gain (HGB minus additive linear) on the same three features: about +0.38 pp. Some nonlinear structure is present.
  - **All six features, linear additive: 0.61%.** Linear with all six matches the nonlinear top-3 model. The frozen top-3 selection is not the best feature set; the nonlinearity is not needed to produce the excess.
- Caveat: the top-3 set was chosen by DEV mutual information, but the linear result on all six features shows the excess comes from several features together.

### 2b. Ablation and permutation importance (VAL)
- Drop-one retrain: drop ret5 → spread falls to 0.28% (ret5 is essential). Drop compress → 0.35%. Drop amihud → 0.91% (rises).
- Permutation importance: ret5 0.41 pp (largest), amihud 0.13 pp, compress 0.07 pp.
- Interpretation: the candidate's dominant input is the 5-day reversal factor (rejected as R7 in v2 as a linear factor). Amihud is not needed; compress contributes little.

### 2c. Concentration
- Excess is spread over 223 distinct stocks in the top decile, but **10 stocks account for more than the whole excess** (ZUMA, QTECH, KOSM, FPJM, PREMA, KML, BECO, BNL, LPL, AIRLINK). Excluding those 10 names, the long-only excess falls from 0.54% to 0.05%.
- Days: dropping the 5 best days leaves 0.38%; dropping the 5 worst days leaves 0.64%. Day-level concentration is not extreme; name-level concentration is.

### 2d. Liquidity and volatility dependence (VAL)
- Liquidity tercile: illiquid −0.05%, mid +0.35%, liquid +0.69%. The effect is concentrated in liquid names.
- Volatility tercile: all positive (low 0.22%, mid 0.45%, high 0.85%).
- Equal-weight 0.54% vs liquidity-weighted 0.51%: weighting does not change the conclusion.

### 2e. Non-overlapping 5-session returns (VAL, five phase offsets)
Long-only excess by phase: 0.57%, 0.38%, 1.08%, 0.25%, 0.41%. All positive. Overlap inflates t-statistics but does not create the sign.

### 2f. Execution and fillability
- Fillability split (VAL): excluding unfillable upper-locked buys and lower-locked sells leaves the excess at 0.59%.
- Gap-down entries (≥9.5% gap at open) are about 0.7% of the top decile in VAL. Excluding them: 0.54%. They are not the source.
- Absolute net return of the top decile (VAL): +0.52% at 0.5% round-trip cost, +0.02% at 1.0%, −0.98% at 2.0%. Universe average is about 0% at 0.5%.
- **Conclusion: the excess over the universe survives fillability, but the absolute net return is essentially zero above roughly 1% round-trip cost.** Transaction cost assumptions for PSX must be verified before any reliance.
- Capacity: liquid-tercile restriction (turnover ≥ Rs 10M) gives 0.93% excess; this is a subset result and was not tuned.

### 2g. Placebos and leakage checks
- Cross-section-preserving placebo (scores shuffled within date × liquidity tercile): observed 0.54% vs placebo 95th percentile 0.28%. Passes.
- Time-shift placebo (scores lagged 20–120 sessions within stock): placebo p95 0.08%; observed exceeds it.
- Feature lag test (features lagged one session): excess 0.49%. The signal does not decay much with a one-day lag, so timing is not an obvious artefact. No leakage found: features use close t; outcome starts at open t+1.
- Survivorship: symbol list is current; delisted names absent. Long-only results are biased upward.

### 2h. Verdict on Experiment 3
- **Duplicated price/reversal information.** The main driver is the 5-day reversal factor. Liquidity and compression add little. Nonlinear structure exists but is not required.
- The excess over the universe is real on the inspected window and survives overlap, fillability and placebo tests, but it is concentrated in ~10 names and disappears in absolute terms at ~1% round-trip costs.
- Status: **not established.** Remains a candidate only on inspected data.

## 3. Volume-only incremental information (volume features vs price, volatility and liquidity baseline)
Volume-only features: rv5, rv10, rv20, rv60, accel (5 vs 15-day volume), run20 (consecutive days with rv20 ≥ 1.5). Baseline: ret1, ret5, ret20, closeloc, comp, vol20, logturn60 (liquidity), regime. HGB, frozen settings. Increment = daily rank IC difference, block bootstrap (20-day blocks).

| h | DEV internal increment [95% CI] | VAL re-look increment [95% CI] |
|---|---|---|
| 1 | −0.80 pp [−1.19, −0.34] | +0.02 pp [−0.54, +0.82] |
| 3 | +0.67 pp [−0.09, +1.59] | +0.36 pp [−0.26, +1.08] |
| 5 | +0.52 pp [−0.73, +2.10] | +1.29 pp [+0.52, +2.38] |
| 10 | +0.41 pp [−0.86, +1.46] | +0.89 pp [+0.18, +1.67] |
| 20 | −0.08 pp [−0.91, +0.78] | −0.08 pp [−0.82, +0.51] |

- DEV internal: no horizon shows a positive increment with a CI above zero. h1 is negative (volume features hurt at one day).
- VAL re-look: h5 and h10 are positive with CI above zero. VAL is inspected, so this is not confirmation.
- **Verdict: inconclusive.** Volume-only features do not show an established incremental effect on DEV; the h5/h10 effect appears only on inspected data.

## 4. Three-consecutive-heavy-volume-down-days pattern ("3d|3d|3d"), versus ordinary reversal
Definition: rv20 ≥ 2.5 and a down close on each of days t−2, t−1, t (pre-specified bin encoding, no tuning). Outcome: 5-session excess return.

### 4a. Recount (independent loop, not vectorised)
- DEV: n = 320, top-tercile rate 0.397 (base 0.327).
- VAL: n = 194, top-tercile rate 0.474 (base 0.336).
- Matches the earlier lift and z; the earlier output bug (C1) affected only the storage of the rate.

### 4b. Volume intensity versus the same price path (key test)
| period | pattern mean 5d excess | same three down days, normal volume | bottom-decile ret5, no pattern | bottom-decile ret5, with pattern |
|---|---|---|---|---|
| DEV | +1.21% (n=320) | +0.17% | +0.99% | +2.42% (n=138) |
| VAL (re-look) | +2.21% (n=194) | +0.02% | +0.82% | +2.70% (n=99) |

- The same three-down price path with normal volume shows almost no excess return in either period. The heavy-volume condition carries the effect.
- The effect is not just the bottom ret5 decile: within that decile the pattern still separates by about 1.4 pp (DEV) and 1.9 pp (VAL re-look).

### 4c. Rank-IC increment over a reversal baseline
- HGB increments over {ret1, ret5, ret20, closeloc, vol20, comp, liquidity, regime}: DEV internal exactly 0 (the model did not use the indicator), VAL re-look −0.26 pp (h5) and −0.69 pp (h10).
- Rank IC is the wrong metric for a 0.3%-frequency indicator: the indicator is almost never in the top of a cross-section, so it barely moves IC. The 4b conditional comparison is the appropriate test, and it favours the volume condition.

### 4d. Caveats
- Events are rare (about 320 DEV events over 2.7 years, about 0.5 per week) and cluster in market-wide selloffs. Effective sample size is much smaller than the event count. No clustered standard errors were computed; treat the t-values with caution.
- The pattern was selected in DEV from the top-10 sequence list. Its VAL replication is on inspected data.
- No executable test: the pattern's excess is cross-sectional. Net of 0.5% cost it would still be positive on paper, but liquidity, fillability (locked days) and capacity were not tested for this pattern.

### 4e. Verdict
- **Genuine volume information beyond a price path, in DEV; direction and size replicated on inspected VAL.** It is not explained by an ordinary 5-day reversal decile.
- **Not confirmed**: no clean window, clustering not handled, no executable test. Status: candidate for a forward test.

## 5. Synchronisation, tested as time series (replaces the invalid cross-sectional tests)
- Market level: daily share of stocks with rv20 ≥ 2 regressed on forward 5-day KSE-100 return (Newey–West, lag 5):
  - DEV slope 0.010 (t 0.95); VAL slope 0.036 (t 1.05). Equal-weight forward return: DEV t 1.40, VAL t 1.14.
  - Circular time-shift placebo (DEV): 95% of |t| below 1.99. Observed DEV t values are below this.
  - Quintile sorts: DEV and VAL show a rising pattern with synchronisation, but the spread is inside the noise.
- Sector level: 23 sectors, pooled mean slope positive in DEV (0.57%, 61% of sectors positive) and VAL (1.23%, 65% positive). No significance test was run on the pooled slope.
- **Verdict: inconclusive, leaning null.** No market-level synchronisation effect passes its placebo. Sector pattern is directionally consistent but untested for significance.

## 6. Remaining methods (corrected)
### 6a. Matrix Profile motifs (m = 20 returns; causal neighbours ending at least 5 sessions before t)
- Rows: 266,029 stock-days (assertion passed).
- Low-profile decile minus universe, 5-day forward: DEV +0.06% (601 days); VAL +0.47% (247 days).
- VAL placebo (within-date shuffle, 50 draws): 95th percentile 0.19%, mean 0.01%. VAL passes.
- DEV is barely positive and was not tested for significance. **Verdict: inconclusive.** The VAL result is on inspected data and the DEV effect is too small to support it.

### 6b. Cross-stock networks (60-day correlation; causal)
- Centrality (mean correlation with the market): DEV −0.10%, VAL −0.25%. No effect; sign consistent but negative.
- Peer-return (day-t return of the five most-correlated stocks), top decile: DEV −0.08%, VAL +0.59%. **Sign flips between DEV and VAL.**
- Peer-return is the lead-lag family already rejected (R4–R6).
- **Verdict: failed.** Centrality shows no positive effect; the peer signal changes sign and overlaps rejected hypotheses.

### 6c. Stress-state clustering (k = 3, DEV-fitted on breadth, dispersion, KSE 10-day volatility, KSE 20-day return)
- All three clusters present in both periods (DEV 161/165/290; VAL 80/102/65). The earlier note that cluster 1 was absent is wrong (C7).
- Forward 5-day equal-weight return by cluster: DEV 0.98% / 1.06% / −0.05%; VAL 2.34% / 0.96% / 0.22%.
- Cluster 2 (low breadth) is the weakest in both periods. Its lower return is consistent in sign.
- Placebo (label shuffle, 500 draws): VAL range of cluster means 2.12% vs 95th percentile 1.24%.
- Cluster ordering of the top two swaps between DEV and VAL. Outcomes are overlapping 5-day returns and not adjusted for autocorrelation.
- **Verdict: inconclusive.** Cluster 2 is consistently weak, but the top-cluster ordering is unstable and the VAL result is on inspected data.

## 7. Classification of all findings
**Genuine independent volume information (candidate, not confirmed)**
- Heavy-volume three-down-day pattern: contrasts with normal-volume three-down days in the same price path (DEV +1.21% vs +0.17%; VAL re-look +2.21% vs +0.02%). Needs clustered inference and a forward test.

**Duplicated price / reversal information**
- Volume shocks at 1–5 days: their rank IC is mostly contemporaneous with same-day absolute return (IC 0.2–0.3) and predictive IC decays to about zero by 5 days.
- Experiment 3 candidate: reversal (ret5) is the dominant input; compress and liquidity add little.

**Inconclusive**
- Volume-only incremental information at h5/h10: DEV CIs include zero; VAL (inspected) positive.
- Matrix Profile low-profile motifs: VAL passes placebo; DEV too small to support.
- Stress-state clusters: cluster 2 consistently weak; top-cluster ordering unstable.
- Sector synchronisation: directionally positive; no significance test.
- Experiment 3 excess: real over universe on inspected data; absolute net edge disappears at ~1% cost; concentrated in ~10 names.

**Failed hypotheses**
- Cross-stock networks: centrality, and peer-return (sign flips; overlaps R4–R6).
- Market-level volume synchronisation: no effect beyond placebo.
- Volume-only increment at 1 day: negative in DEV (CI below zero).
- Other sequence patterns: none survive BH within the selected set except 3d|3d|3d.
- Experiment 3 nonlinearity: not required; linear on all six features matches it.

## 8. What is needed for a genuinely independent test
1. **Forward data after 2026-12-01.** The repository ends there. Any evaluation must use data recorded after the frozen rules were written, and only once. The production database is not reachable from this session; the data source would need to be provided.
2. **Corporate-action-adjusted prices** (bonus, rights, split factors) and a verified corporate-action file (PR #83 is unmerged).
3. **Daily circuit-limit history** for each stock; the current schedule is taken as given.
4. **Delisted and suspended names** to remove survivorship bias.
5. **Trade-level or depth data** for execution and capacity: fills at the open, locked-day behaviour, spread and market impact.
6. **Verified PSX transaction costs** (commission, taxes, CVT) to replace the assumed 0.5%/1.0%/2.0% scenarios.
7. **Clustered inference** for event studies (events cluster in market-wide selloffs), and HAC errors for overlapping returns.
8. **The announcements database** for corporate-event tests (not in the repository).

## 9. Reproducibility
- Forensic code: research/quant_discovery_v3/forensic/ (forensic_c.py, forensic_exec.py, remaining_v2.py, common.py).
- Volume code: research/volume_intel/ (volume_study.py, analysis.py for the original run; volume_v2.py for corrections).
- Outputs: forensic_c_results.json, forensic_exec_results.json, remaining_v2_results.json, volume_v2_results.json. Originals preserved: forensic_c_results (first run), other_methods_results.json, volume_results.json.
- Frozen model and thresholds were not changed. No parameter was tuned against VAL or LEG.
