# Pre-breakout volume behaviour: results

Pre-registered plan: `PLAN.md` (committed before analysis). Code: `study.py`. Raw numbers: `results.json`.
Intermediate event table is kept outside Git (scratchpad, `pbv_table.pkl`).

## Bottom line

**No hypothesis survives.** None of H1–H4 passes the pre-registered decision rule (rule 1: positive DEV gross excess at h=5,
BH q < 0.10, placebo p < 0.05). H1, H2 and H4 have no significant positive return after controls. H3 has a significant
**negative** development effect that does not appear in either later window. None of the four is a tradable candidate, and no
prospective test is authorised.

Three claims are reported separately, as the brief requires:

| Claim | H1 | H2 | H3 | H4 |
|---|---|---|---|---|
| 1. Predicts a breakout (close above 60-session high within 10 sessions) | No. Excess probability −1.5 pp DEV (p 0.16); −2.2 pp ALL (p 0.005) | No. −1.6 pp DEV (p 0.20) | Apparent +10 pp DEV, but the signal already contains a 10-session breakout, so this is largely mechanical (see caveats) | No. −6.0 pp DEV (p < 0.001) |
| 2. Predicts a positive return (next-open entry, gross of costs, vs universe) | No in DEV: +0.11% (p 0.57). Positive in VAL/RECENT (contaminated) | No in DEV: +0.39% (p 0.15, BH q 0.27) | **Negative** in DEV: −1.27% (p < 0.001, BH q 0.001). Not present in VAL (+0.18%) or RECENT (−0.05%) | No in DEV: −0.51% (p 0.055) |
| 3. Capturable after realistic execution (net of 1.0% round trip, h=5) | No. DEV −0.89% (CI −1.26 to −0.52) | No. DEV −0.61%; VAL +0.16%; RECENT −0.99% | No. DEV −2.27% | No. DEV −1.51% |

## 1. Data audit

- Panel: 254,346 stock-date rows, 240 symbols, 1,290 trading dates (2021-09-20 to 2026-12-01). The median date has 199 symbols;
  50 dates have fewer than 100 symbols.
- Prices are **unadjusted**. There are 3,288 raw daily moves above 10.5%, which exceeds PSX's 10% daily limit, so they are corporate
  actions, data errors or bonus and rights effects. 35 moves exceed 40%. Stock-dates within 25 sessions before or 21 sessions after a
  >40% move were excluded (1,234 stock-dates). Residual corporate-action error between 10.5% and 40% is **not corrected**, so
  individual event returns may be contaminated.
- 183 rows have a close but zero or missing volume. They are excluded from volume features.
- Liquidity: median 60-session turnover is PKR 6.2 million across the panel.
- Survivorship: the panel contains 240 symbols. Delisted names may be absent. This cannot be established from the repository.
- No 1-minute or intraday data was used.
- Periods: DEV 2021-09-20 to 2024-06-30 (exploration, used in earlier studies); VAL 2024-07-01 to 2025-06-30 and RECENT 2025-07-01 to 2026-12-01
  are **contaminated** (inspected in Experiment 3, the volume study and the heavy-selling study). No clean holdout exists in the repository.

## 2. Event counts

| | Onset events (valid) | Fillable at h=5 | Dates | Symbols | Entry unfillable (upper lock) | Median 60d turnover (PKR m) | Share below PKR 5m |
|---|---|---|---|---|---|---|---|
| H1 accumulation without expansion | 1,798 | 1,756 | 808 | 229 | 0.4% | 1.5 | 65% |
| H2 selling absorption | 1,210 | 1,152 | 689 | 220 | 0.7% | 0.9 | 65% |
| H3 contraction then expansion | 747 | 723 | 405 | 213 | 2.4% | 12.5 | 37% |
| H4 improving divergence | 649 | 638 | 389 | 217 | 0.5% | 4.7 | 49% |

Events are concentrated in illiquid names. For H1 and H2, about two-thirds of events have 60-session turnover below PKR 5 million.
This is a capacity problem. A PKR 1 million order would be a large share of daily turnover for many event stocks. Capacity is
not quantified further.

## 3. Gross excess return at h=5 by period (entry at open t+1, % vs same-date universe)

| | DEV | VAL (contaminated) | RECENT (contaminated) |
|---|---|---|---|
| H1 | +0.11 (n 806; CI −0.26, +0.48; p 0.57) | +0.56 (n 392; p 0.17) | +0.79 (n 558; CI +0.17, +1.40; p 0.012) |
| H2 | +0.39 (n 628; CI −0.14, +0.93; p 0.15) | +1.16 (n 253; p 0.065) | +0.01 (n 271; p 0.98) |
| H3 | **−1.27** (n 261; CI −1.90, −0.64; p < 0.001) | +0.18 (n 181; p 0.81) | −0.05 (n 281; p 0.93) |
| H4 | −0.51 (n 316; CI −1.04, +0.01; p 0.055) | −0.34 (n 122; p 0.60) | −0.10 (n 200; p 0.84) |

Date-clustered inference. BH across the 20 DEV primary tests (4 hypotheses x 5 horizons): only H3 is significant (q ≤ 0.043 at every horizon, all negative), plus H1 at h=20 (q 0.084, negative). No positive DEV effect has q < 0.10.

Horizons (DEV, % gross excess): H1 +0.02 (h1), −0.11 (h3), +0.11 (h5), +0.18 (h10), −0.79 (h20). H2 +0.29, +0.35, +0.39, +0.60, −0.01. H3 −0.42, −0.79, −1.27, −1.53, −2.50. H4 +0.06, −0.26, −0.51, −0.08, +0.49.

Close-to-close excess (not tradable, for comparison): H1 DEV h5 +0.07% (n 824).

## 4. Execution-realistic net return (h=5, % after round-trip cost)

| | Cost 0.5% DEV / VAL / RECENT (ALL) | Cost 1.0% DEV / VAL / RECENT (ALL) | Cost 2.0% DEV / VAL / RECENT (ALL) |
|---|---|---|---|
| H1 | −0.39 / +0.06 / +0.29 (−0.08) | **−0.89** / −0.44 / −0.21 (−0.58) | −1.89 / −1.44 / −1.21 (−1.58) |
| H2 | −0.11 / +0.66 / −0.49 (−0.03) | −0.61 / +0.16 / −0.99 (−0.53) | −1.61 / −0.84 / −1.99 (−1.53) |
| H3 | −1.77 / −0.32 / −0.55 (−0.93) | −2.27 / −0.82 / −1.05 (−1.43) | −3.27 / −1.82 / −2.05 (−2.43) |
| H4 | −1.01 / −0.84 / −0.60 (−0.85) | −1.51 / −1.34 / −1.10 (−1.35) | −2.51 / −2.34 / −2.10 (−2.35) |

These are net means over fillable onset events at h=5. No hypothesis is net-positive in DEV at any cost level. H1's VAL and RECENT net values are positive only at 0.5%, and not significantly so.

Gap: the mean entry gap excess (open t+1 vs close t, against the universe) is −0.09 pp for H1, −0.66 pp for H2, +0.39 pp for H3 and −0.22 pp for H4. Round-trip costs of 0.5%, 1% and 2% are applied to all events. Circuit rules: upper-locked entries are dropped (0.2–2.4% of events) and lower-locked exits are delayed one session, as in the heavy-selling study.

## 5. Controls (DEV, h=5)

| | Gross mean | Same price move, no volume (matched date x return quintile x liquidity) | Ordinary bottom-decile reversal (all days) | Random placebo, one-sided p (DEV / ALL) | Controlled regression coefficient (t) |
|---|---|---|---|---|---|
| H1 | +0.11 | −0.27 (p 0.25) | +0.57 | 0.39 / 0.025 | +0.26 pp (t 1.48) |
| H2 | +0.39 | +0.27 (p 0.40) | +0.57 | 0.16 / 0.11 | +0.18 pp (t 0.72) |
| H3 | −1.27 | **−0.92** (p 0.03) | +0.57 | 1.00 / 0.95 | −0.13 pp (t −0.39) |
| H4 | −0.51 | −0.34 (p 0.24) | +0.57 | 0.94 / 0.90 | −0.30 pp (t −1.07) |

The reversal row is the same benchmark for all four hypotheses. Ordinary breakouts (close above prior 60-session high, DEV onset) return −0.57% (n 2,421, p 0.007), so the fade in H3 is shared with breakouts in general during DEV.

Key comparison: in DEV, none of H1, H2 or H4 beats the ordinary reversal benchmark (+0.57%). The volume conditions add no return above reversal. The controlled regression coefficients (all periods) are small and insignificant.

## 6. Concentration and robustness (DEV, h=5)

| | Mean | Excluding top-10 contributing stocks | Excluding top-5 dates | One event per stock per 20 sessions | All signal days |
|---|---|---|---|---|---|
| H1 | +0.11 | −0.34 | −0.06 | +0.14 (n 661) | +0.24 |
| H2 | +0.39 | −0.12 | +0.07 | +0.32 (n 545) | +0.44 |
| H3 | −1.27 | −1.99 | −1.67 | −1.17 (n 250) | −1.32 |
| H4 | −0.51 | −1.01 | −0.79 | −0.52 (n 301) | −0.33 |

Top contributing stocks (DEV): H1 BNL, AHCL, ENGROH, HMB, FECM, ZUMA, LEUL, PIL, BOK, SCBPL. H2 BIPL, SAIF, CWHC, DWSM, SKRS, FPJM, PIL, AHCL, DEL, LOADS. H3 DSL, KEL, HWQS, CSIL, KOHC, ANL, HIFA, SAZEW, LPL, JSCL. H4 IMAGE, AGP, FNEL, PMPK, PNSC, GWLC, MIRKS, GAL, SNGP, FDPL.

H1 and H2 are not concentrated in a few names, but their DEV mean is close to zero and changes sign when the top 10 names are removed. The H3 effect is negative under every robustness check.

## 7. Pre-registered decision rules

| Rule | H1 | H2 | H3 | H4 |
|---|---|---|---|---|
| 1. DEV gross h=5 > 0, BH q < 0.10, placebo p < 0.05 | **Fail** | **Fail** | **Fail** (negative) | **Fail** |
| 2. DEV net h=5 at 1.0% > 0 | Fail | Fail | Fail | Fail |
| 3. VAL and RECENT gross h=5 > 0 | Pass (both > 0) | Pass (both ≥ 0, RECENT ≈ 0) | Fail | Fail |
| 4. DEV net at 1.0% > 0 after top-10 removal | Fail | Fail | Fail | Fail |
| 5. One-per-20 same sign as onset (DEV) | Pass | Pass | Pass (negative) | Pass (negative) |

Rules 2 and 4 are only checked after rule 1. Rule 1 fails for all four, so no hypothesis is a candidate. Rules 3 and 5 are reported for completeness only: they are not decision-eligible without rule 1, and VAL and RECENT are contaminated.

## 8. Comparison of H1–H4

- **H1 (accumulation without price expansion): fails.** The DEV excess is null and below ordinary reversal (+0.57%) and below the matched no-volume control. It does not survive the 1% cost. Its gross excess in VAL and RECENT is positive (+0.56%, +0.79%), but those windows are contaminated and the DEV test failed, so this is a note for a future pre-registration, not a candidate.
- **H2 (selling absorption): fails.** DEV +0.39% (p 0.15) is not significant after multiple-testing correction and is below the reversal benchmark. Net of 1% it is negative in DEV and RECENT. VAL is positive (+1.16%, p 0.065) but contaminated.
- **H3 (contraction then expansion): fails, in the negative direction.** A significant DEV underperformance (−1.27% at h=5, BH q 0.001, negative at every horizon, still negative after removing top-10 names and with one-per-20 spacing, and below matched no-volume controls at −0.92%, p 0.03). The placebo test was run one-sided for positive excess, so it cannot show this negative effect directly. The placebo distribution for DEV has mean −0.06% and a 95th percentile of +0.43%, so the observed −1.27% lies well outside it, but no formal two-sided placebo p-value was computed. It does not appear in VAL or RECENT. The DEV pattern is consistent with breakouts fading in DEV generally. Its breakout-prediction result is mechanically inflated by construction.
- **H4 (improving divergence / exhaustion): fails.** DEV −0.51% (p 0.055); no breakout lift; placebo null; net negative. The data do not support the exhaustion interpretation over ordinary reversal.

## 9. Caveats

- **Contamination.** VAL and RECENT were inspected in earlier studies. Even DEV is exploration. Nothing here is a clean confirmation.
- **Breakout claim for H3.** The signal requires a close above the prior 10-session high. The claim-1 outcome is a close above the 60-session high within the next 10 sessions. These overlap, so the +10 pp excess probability is partly built in. I did not run an ordinary 10-session-breakout control (no volume condition) for this claim, so that comparison is missing.
- **Corporate actions.** Unadjusted prices and residual bonus or rights effects below the 40% filter. This is a likely source of error in individual events, not corrected.
- **Survivorship.** 240 symbols; delisted names may be missing.
- **Capacity.** Event stocks are mostly illiquid. Capacity was not modelled beyond the turnover flag.
- **Multiple testing.** 4 hypotheses x 5 horizons are corrected by BH; the placebo and matched controls are unadjusted per hypothesis.
- **Heavy-selling overlap.** H2 and H4 share a sell-off component with the heavy-selling study. They are not independent.

## 10. What this does and does not show

- It shows that, on this data, the four frozen volume-behaviour definitions do not beat ordinary short-term reversal or matched no-volume controls in development, and none is capturable after 1% costs.
- It does **not** show that volume carries no information. It does not identify institutional buying or selling, and it does not test any intraday mechanism.
- No prospective test is authorised. Any follow-up needs a new pre-registration with one named definition, a decision rule and a sample size. The `PROSPECTIVE_LOG_SPEC.md` file provides a log for observation only.

## 11. Deviations from the plan

- None to the frozen definitions or decision rules.
- Implementation fixes made before the final run: zero or missing opening prices produced infinite returns, now set to NaN at source; regression rows with missing controls are dropped. Earlier runs with these bugs were not reported.
- Two items in the plan are abbreviated: the decision table and the cost table show only the cells that matter, with full values in `results.json`.
