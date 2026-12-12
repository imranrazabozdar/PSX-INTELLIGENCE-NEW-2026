# Quant discovery v3: results

Plan and rejection registry: PLAN.md, REJECTED.md (committed before this run). Code: discovery_v3.py. Raw numbers: results.json.

## Important correction to the plan
PLAN.md assumed VAL (2024-07-01..2025-06-30) was clean. It is not. The PASL template study used 2022-01-01..2025-06-30 as its development window, and the upper-lock study used the same span. So VAL has been inspected. The only window not used by earlier studies is after 2026-12-01, and the data here stops at 2026-12-01. No clean test exists in this repository today. Every result below is therefore a candidate, not a confirmed finding.

## Data audit (summary)
- 240 symbols, 254,163 observed stock-days, 2021-09-20..2026-12-01, unadjusted prices.
- 42 daily returns above 40% masked. These are most likely corporate actions (e.g. the STL split), not trades.
- Survivorship: the symbol list is today's, so delisted names are absent. This biases long-only results upward.
- Corporate-action adjustment, circuit-limit history per day, the announcements database and 1-minute data are not available.

## A. Hidden market regimes (KSE-100, 2-state Gaussian HMM) -- FAIL
- Model fitted on DEV only. Stress state = larger return variance (daily sd 1.46%).
- Causal filtering on VAL (forward filter, no look-ahead).
- Next-20-session return: stress minus calm = -1.19% in VAL. Block-bootstrap 95% CI [-5.97%, +2.06%] includes zero.
- The in-sample DEV spread is -1.78%, same sign, but the CI fails the pass rule.
- Trailing-vol-quintile benchmark spread in VAL: -0.87%. The HMM does not beat it.
- Regime transitions: P(change within 5 sessions) = 19% in VAL, 10 switches.
- Executable test (long KSE proxy in calm regime, 0.5% cost per switch): VAL total return +18.8% against buy-and-hold +56.1%. Fails.
- Verdict: **FAIL**. Regimes show no predictive content beyond trailing volatility in this sample.

## B. Breadth and synchronisation extremes -- INCONCLUSIVE (too few events)
- Thresholds frozen from DEV: breadth top 5% >= 0.776, bottom 5% <= 0.137, mean pairwise correlation (20-day) top 10% >= 0.452.
- Events: 6 in DEV, 1 in VAL for each extreme. A single event cannot support a test (NW t undefined).
- Verdict: **INCONCLUSIVE**. The pre-registered design cannot be tested on this sample. Any relaxed thresholds would be a new experiment and must be pre-registered as one.
- Side result, not a finding: VAL long-short reversal (5-day losers minus winners, forward 5 sessions) averaged +0.46% gross, which overlaps the rejected REV5 (R7).

## C. Nonlinear microstructure interactions (stock-day, daily bars) -- CANDIDATE, NOT CONFIRMED
- DEV mutual information with the executable 5-session return (6 features): ret5 0.0222, amihud 0.0197, compress 0.0077, vshock 0.0073, pvdiv 0.0032, clos 0.0011 bits.
- Top 3 by DEV MI: ret5, amihud, compress. Pair MI: ret5 x amihud 0.0186, ret5 x compress 0.0182, amihud x compress 0.0.
- Gradient-boosted model fitted on DEV (80,208 rows), predicted on VAL (47,413 rows).
- VAL top-minus-bottom decile spread, executable (open t+1 to close t+5, net of 0.5%): **+0.59%**. Placebo (scores shuffled within each day, 200 draws) 95th percentile +0.32%. Passes the mechanical rule.
- Linear benchmark on the same three features: +0.21%. The nonlinear model beats it.
- **Long-only (executable in cash market): top decile minus equal-weight universe, net: +0.54% per 5-session period, positive on 59% of 247 VAL days.** Naive t = 3.6, but 5-session returns overlap, so the true t is roughly 1.6–2 and must not be reported as 3.6.

Why this is only a candidate:
1. **The features are not new.** ret5 is the reversal factor (R7) and amihud is illiquidity (R10). Both were rejected as linear factors. The nonlinear model finds the same two inputs, so this is a rediscovery of rejected hypotheses in a different functional form. It should be counted as a new hypothesis only if the rejected factors are excluded from the mandate, which they are not here.
2. **VAL is inspected** (see correction above).
3. **Overlapping returns** inflate the decile t-statistics.
4. **Not modelled:** circuit limits on limit days, capacity in illiquid names, price impact, and whether a top-decile name can be filled at the open.
5. **Survivorship:** long-only results are biased upward by the current symbol list.

Verdict: **CANDIDATE, NOT CONFIRMED.** Freeze this exact rule (features, top-3 set, model settings, decile cut) and test it on the first clean forward window, meaning any sessions after 2026-12-01 that the data source records. Do not tune it on those sessions.

## Summary ranking
1. C long-only nonlinear top decile (ret5, amihud, compress): candidate. Positive net on VAL, beats its linear benchmark and placebo, but built from rejected factors on an inspected window.
2. A HMM regimes: FAIL.
3. B breadth synchronisation: INCONCLUSIVE (event count).

## Interpretation
Nothing here is a trading recommendation or evidence about who is trading. Abnormal activity around a stock's features is not evidence of insider or institutional behaviour.
