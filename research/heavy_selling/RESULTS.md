# Heavy-selling event study: results

Plan: PLAN.md (committed before analysis, 8906c00). Code: heavy_selling.py, analysis.py, extra_checks.py, plus the gap check inline (see gap_check.json). Raw: heavy_selling_results.json, extra_checks_results.json, event_sd_power.json, gap_check.json.

Definition unchanged: rv20 >= 2.5 and a down close on each of t-2, t-1, t (rv20 = V_t / median of the 20 prior sessions). Event dates are the third day.

Periods: DEV 2021-09-20..2024-06-30 (exploration). VAL 2024-07..2025-06 and LEG 2025-07..2026-12-01 were inspected by earlier studies. VAL and LEG are re-looks, not confirmation.

## Answer to the central question
Heavy selling predicts a recovery on DEV and on the inspected VAL window, and the effect survives ordinary reversal and market-wide controls there. It is not established. It is concentrated in a few illiquid names and repeated events, about half of the excess occurs before a tradable entry, and the most recent inspected window (LEG) shows no event-level effect.

## 1. Event-level excess return (5 sessions, over the same-day universe; date-clustered 95% CI)
| period | events | mean excess | 95% CI (date-clustered) | sector-excess | three down days, normal volume |
|---|---|---|---|---|---|
| DEV | 320 | +1.21% | [−0.10, +2.51] | +0.88% | +0.17% |
| VAL (inspected) | 194 | +2.21% | see JSON | | −0.06% |
| LEG (inspected) | 286 | +0.43% | see JSON | | 0.00% |

Horizons (DEV): +0.27% (1 day), +0.78% (3), +1.21% (5), +1.45% (10), +1.34% (20). The effect builds over the first week and then stops growing. The 20-day CI is very wide.

## 2. Controlled regression (pooled stock-days, date-clustered SE; outcome 5-session excess)
| specification | DEV coef (t) | VAL coef (t) | LEG coef (t) |
|---|---|---|---|
| no controls | +1.21 (1.82) | +2.21 (2.59) | +0.43 (0.51) |
| reversal controls (ret1, ret20, idiosyncratic 5-day) | +0.91 (1.38) | +2.57 (3.02) | +1.10 (1.33) |
| all controls (KSE 5/20-day, sector 5/20-day, idio, ret1, ret20, vol20, liquidity, Amihud, regime, selloff index) | **+1.49 (2.28)** | **+2.57 (2.83)** | +0.75 (0.89) |
| all controls, sector-excess outcome | +1.40 (2.46) | +1.76 (2.22) | +0.95 (1.28) |
| all controls, 1-day outcome | +0.28 (1.02) | +0.56 (1.31) | +0.25 (0.95) |
| all controls, 20-day outcome | +1.97 (0.90) | +1.49 (0.94) | +0.20 (0.08) |
| events vs same-down-days at normal volume | +1.04 (1.55) | +2.27 (2.69) | +0.42 (0.51) |

Controls do not remove the DEV or VAL effect. The 1-day effect is small. Stock-specific events (not market selloffs), DEV: coefficient +0.49% (t 0.61), so the controlled stock-specific effect is not significant in DEV. VAL: +2.18% (t 2.17).

## 3. Stock-specific versus market-wide selloffs
Market-wide selloff = selloff index at or above the DEV 80th percentile (0.139).
- DEV: stock-specific +0.91% (n=189); market-wide +1.64% (n=131).
- VAL: stock-specific +1.80% (n=147); market-wide +3.47% (n=47).
- LEG: stock-specific +0.30% (n=231); market-wide +0.92% (n=60).
Market-wide selloffs show the larger rebound, but the stock-specific group is positive in DEV and VAL. The stock-specific controlled result (section 2) is weak in DEV and therefore not robust.

## 4. Inference
- Date-clustered SE (primary): DEV CI includes zero at the event level; the controlled regression is significant (t 2.28). VAL significant. LEG not.
- Stock-clustered SE: DEV event mean SE 0.67% (t about 1.8); VAL 1.05% (t about 2.1); LEG 1.36% (t about 0.3).
- Non-overlapping events (keep one event per stock per 20 sessions): DEV +1.49% (n=227), VAL +1.88% (n=127), LEG +1.35% (n=213). The LEG non-overlapping mean is positive, which conflicts with the event-level LEG result (+0.43%). Repeated events in one stock appear to carry lower returns in LEG. Not resolved.
- Simultaneous events: up to 7 events per day (DEV) and 9 (VAL). Date clustering handles this; effective independent observations are about 225 (DEV) and 121 (VAL).

## 5. Post-event sequences (descriptive only; these variables are observed after t and are NOT tradable)
- DEV: 1–5 day volume after the event above the pre-event level predicts higher excess return (correlation 0.27); when volume contracts (post-event volume below rv20 base) the mean is −0.15% (n with contraction ~17); when volume expands it is +1.15%.
- DEV: stabilisation (post-event absolute return at or below normal) gives +0.03%; no stabilisation gives +4.30%. VAL: −0.06% against +5.97%.
- Range: compression gives +0.22% (DEV) and +2.25% (VAL); expansion +2.49% (DEV) and +1.68% (VAL). No stable direction.
- Interpretation: the strongest DEV and VAL differences are in post-event data, which is not available at entry. They identify the reversal days, not a predictor. Contraction, stabilisation and range compression were NOT added as predictors because they are not observable at t. No tradable post-event rule is claimed.

## 6. Heterogeneity
Liquidity terciles (cut points from DEV):
- DEV: low +2.72% (n=151), mid +0.31% (n=104), high −0.86% (n=65).
- VAL: low +2.33% (n=124), mid +0.16% (n=34), high +3.70% (n=36).
- LEG: low +1.14%, mid +0.42%, high −0.89%.
The effect is concentrated in the least liquid tercile, where entry, exit and capacity are hardest.

Regime (KSE above or below 200-day SMA):
- DEV: above +3.20% (n=139), below +0.11% (n=86).
- VAL: above +2.21% (n=194; all events).
- LEG: above +1.21% (n=228), below −2.64% (n=58).
The effect is stronger in rising-market regimes in DEV.

Sector: 12 largest sectors show mixed signs (DEV: Power −2.26%, Engineering −2.27%, Investment banks +3.14%; VAL: Investment banks +4.81%, Engineering +7.36%; LEG: Technology −6.11%, Sugar +6.03%). No sector is stable across periods. Small counts (5–38 events) make sector estimates unreliable.

## 7. Concentration
- Repeated events in the same few names: DEV top 10 stocks (CWHC, HWQS, WASL, WAFI, LOADS, ...) account for more than the entire event-level excess. Excluding them: −0.31%. VAL top 10 (IMS, DFSM, ASC, LPL, TBL, ...) also exceed the total; excluding them −0.34%. Several are non-compliant or defaulter-listed names (DFSM, ASC, HWQS) in the report.
- Top 5 dates: excluding them, DEV +0.09%, VAL +1.17%. DEV is date-concentrated; VAL much less so.
- Non-overlapping sampling (one event per stock per 20 sessions) removes most of the name concentration: excluding the top 10 names the non-overlapping mean is still +2.34% (DEV) and +2.08% (VAL). So the effect is partly driven by repeat triggers in a few names, but a positive mean remains after de-duplication in DEV and VAL.

## 8. Executable tests (entry open t+1, exit close t+5, delayed one session if the exit closes at the lower circuit; upper-circuit entries skipped)
| period | events fillable | event net, cost 0.5% | universe net, 0.5% | event minus universe | event net, 1.0% | event net, 1.5% |
|---|---|---|---|---|---|---|
| DEV | 312 | −0.02% | −0.23% | +0.21% | −0.52% | −1.02% |
| VAL | 182 | +1.82% | +0.08% | +1.73% | +1.32% | +0.82% |
| LEG | 286 | +0.57% | −0.40% | +0.97% | +0.07% | −0.43% |
- Overnight gap: event entries gap up on average (DEV +0.58% vs universe +0.27%; VAL +1.32% vs +0.77%; LEG +0.13% vs +0.57%). Roughly half of the DEV and VAL excess (48% and 60%) occurs between the event close and the next open, before a tradable entry. The executable test cannot capture that part.
- Circuit limits: upper-circuit entries are skipped; lower-circuit exits are delayed a session. The number of skipped or delayed trades is not separately reported here.
- Capacity: the least liquid tercile holds about half of the events and is the main source of the effect. The most liquid tercile is negative in DEV and LEG, so a capacity-limited liquid-only version does not show the effect.
- Costs: the net result is around zero at 0.5% in DEV, positive in VAL at 0.5% and 1.0%, and near zero in LEG at 1.0%. Real PSX round-trip costs have not been verified.

## 9. Comparisons
- Matched random placebo (same date and liquidity tercile, 200 draws):
  - DEV: events +1.21%, placebo mean +0.10%, 95th percentile +0.66%, one-sided p = 0.005.
  - VAL: events +2.21%, placebo mean +0.57%, 95th percentile +1.80%, p = 0.01.
  - LEG: events +0.43%, placebo mean +0.26%, 95th percentile +1.17%, p = 0.38.
- Ordinary reversal (bottom decile of 5-day return within date, no volume condition): DEV +0.99%, VAL +0.82%, LEG +0.48%. The heavy-selling excess exceeds this by about 0.2 pp in DEV and 1.4 pp in VAL, and by nothing in LEG.
- Three down days at normal volume: DEV +0.17%, VAL −0.06%, LEG 0.00%. The heavy-volume condition separates from it in DEV and VAL, but not in LEG.

## 10. Verdict
- **DEV (exploration):** a volume-conditioned reversal of roughly +1% over five sessions. It survives sector and reversal controls, placebo, and the normal-volume comparison. Most of the excess is before a tradable entry, and it is concentrated in illiquid names.
- **VAL (inspected):** larger effect (+2.2%), survives controls and placebo, and exceeds ordinary reversal. Still inspected.
- **LEG (inspected, most recent):** no event-level effect (placebo p = 0.38; controlled t 0.89). Non-overlapping events still show +1.35%, so the window does not settle the question.
- **Overall: not established.** The effect appears in DEV and VAL and disappears in the most recent window at the event level. It is not an executable edge at realistic costs, and its excess is largely unavailable at entry.
- **Status: candidate for a prospective test only.** The pass rules in PLAN.md (section 11) are not all met on an unbiased basis: rule 1 holds on VAL, rule 5 fails on LEG (1.0% cost), rule 6 fails in DEV (top-10 names). Under the frozen rules this is recorded as FAIL on the confirmatory criteria, and CANDIDATE only for prospective logging.

## 11. Power for a prospective test
Event return standard deviation is 11–13%. Detecting a 1% mean at 80% power needs about 1,000–1,350 events. At the observed rate (about 120 events per year), that is roughly 8–11 years of logging. A prospective test can therefore reject a large effect quickly but cannot establish a 1% effect in a practical time frame.
