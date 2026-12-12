# Pre-breakout volume behaviour: frozen plan (pre-registered before any result)

Status: FROZEN. Definitions, periods, controls and decision rules below were written before the
analysis script (`study.py`) was run. Do not edit after results are seen; deviations are logged in RESULTS.md.

## Central question
Can volume and price-volume behaviour identify stocks that move up BEFORE the move is obvious, with
the return capturable from the next session? Three claims are kept separate throughout:
1. **Breakout prediction**: does the signal raise the probability of a close above the 60-session high within 10 sessions?
2. **Return prediction**: is the forward return after the signal, measured from the next-session open, above matched controls?
3. **Capture**: is the return still positive after realistic execution (open t+1 entry, circuit handling, round-trip costs)?

A pass on 1 does not imply 2, and a pass on 2 does not imply 3.

## Data and periods
- Source: `wy_panel.pkl` (unadjusted OHLCV, 240 symbols, 2021-09-20..2026-12-01), with KSE-100 from `indices.csv`.
  Loader: `research/quant_discovery_v3/forensic/common.py` (`build()`), the same loader used by earlier studies.
- Periods (chronological):
  - **DEV** 2021-09-20..2024-06-30: exploration. These definitions are new, but DEV has been used for exploration in earlier
    studies, so it is not a clean confirmation sample.
  - **VAL** 2024-07-01..2025-06-30: **CONTAMINATED** (inspected in Experiment 3, volume study, heavy-selling study).
  - **RECENT** 2025-07-01..2026-12-01: **CONTAMINATED** (inspected in the same studies).
  - No clean holdout exists in the repository. The panel ends 2026-12-01. The only clean test is the prospective log after 2026-12-01.

## Frozen definitions (all causal at close t; `Cf` = forward-filled close; `rv1 = V_t / median(V over t-20..t-1)`)
Shared: `clean` excludes any stock-date with a raw close-to-close move above 40% (likely split or bonus) within 25 sessions
before or 21 sessions after t. Residual corporate-action error is reported, not corrected.

- **H1, accumulation without price expansion** (`E1`):
  `rv5 >= 2.0` (mean V over t-4..t vs 20-session median baseline), AND `|ret5| <= 3%`, AND
  `range5 / median(range5, prior 60) <= 0.7`, where `range5 = (max H - min L over 5 sessions)/Cf`.
- **H2, selling-pressure absorption** (`E2`):
  `ret1 in [-2%, 0)`, AND `L_t < L_{t-1}` (range extends lower), AND `rv1 >= 2.0`, AND close location `(C-L)/(H-L) >= 0.6`.
  The stock is down but does not make meaningful downward progress. This does not establish institutional absorption.
- **H3, contraction then expansion** (`E3`):
  at t-1: `range10 <= 0.7 * median(range10, prior 60)`; `mean V(t-5..t-1) / mean V(t-10..t-6) <= 0.8`;
  `min close(t-10..t-1) >= 0.97 * min close(t-30..t-11)` (support holds);
  at t: `C_t > max H(t-10..t-1)` (10-session breakout), `rv1 >= 1.5`, `ret1 > 0`.
- **H4, improving price-volume divergence / selling exhaustion** (`E4`):
  `L_t` within [0.98, 1.01] x `min L(t-10..t-1)` (equal or marginally lower low), AND
  down-day volume: `mean V on down days (t-4..t) / mean V on down days (t-14..t-5) <= 0.7`, AND
  `mean CL(t-2..t) >= mean CL(t-5..t-3) + 0.2`, AND `ret5_t > ret5_{t-5}`, AND `10-session return <= -5%` (a real prior decline).

**Event = onset.** The primary event is the first session of a signal episode, i.e. signal on t and not on t-1 or t-2.
Repeated triggers are an explicit robustness check (all signal days; one event per stock per 20 sessions).

## Execution (frozen)
- Entry: open of t+1. Entry is **unfillable** if the open is locked up (`O_{t+1}/C_t - 1 >= +9.5%`). Such events are dropped and counted.
- Exit: close of t+h, h in {1,3,5,10,20}. If the exit-day return is locked down (`<= -9.5%`), the exit moves to the next session.
- Gross executable return: `exit / O_{t+1} - 1`. Net: minus round-trip cost of 0.5%, 1.0% or 2.0%.
- Reported separately: entry gap (`O_{t+1}/C_t - 1`), which is not capturable by a close-based signal, and close-to-close forward return (not tradable, reported for comparison only).
- Capacity: median 60-session traded value (PKR) of events. The share below PKR 5 million is reported as an illiquidity flag, not a filter.

## Controls
For each event at horizon h, against:
1. **Universe**: all clean, fillable stock-dates on the same date (excess return).
2. **Same price move, no volume condition**: matched on date x cross-sectional 5-quantile of `ret5` x liquidity tercile, using rows with `rv5 < 1.2` and no signal.
3. **Random matched placebo**: 200 within-(date x liquidity tercile) shuffles of the event labels; one-sided p = share of placebo means >= event mean.
4. **Ordinary reversal**: bottom decile of `ret5` on each date (all days, not onset).
5. **Ordinary breakout**: stock-dates with `C_t > max H over prior 60 sessions`, onset.

Regime, KSE-100 return, sector and volatility are controlled by same-date matching and by the regression in T-REG (OLS of event-level excess on controls, date-clustered).

## Inference
- Date-clustered standard errors: cluster by event date, with small-sample correction G/(G-1).
- Benjamini-Hochberg across the 20 primary tests (4 hypotheses x 5 horizons, gross excess vs universe) and separately across the 20 placebo tests.
- Effect sizes, 95% CIs, counts (events, dates, symbols), adjusted p-values, placebo results.

## Concentration and robustness (frozen)
- Repeat with (a) one event per stock per 20 sessions, (b) top-10 contributing stocks removed, (c) top-5 dates removed, (d) all signal days (not onset).
- Split by period (DEV, VAL, RECENT), liquidity tercile and KSE regime (above/below 200-session SMA).

## Decision rules (pre-registered)
A hypothesis is a **candidate for prospective testing** only if ALL of the following hold:
1. DEV gross excess at h=5 is positive with BH-adjusted p < 0.10, AND one-sided placebo p < 0.05.
2. DEV net excess at h=5 at 1.0% round-trip cost is positive.
3. Gross excess at h=5 is positive in VAL and in RECENT (sign consistency only; both are contaminated, so this is not confirmation).
4. Net excess at h=5 at 1.0% remains positive after removing the top-10 contributing stocks, in DEV.
5. The one-per-20-sessions version has the same sign as the onset version in DEV.

**Passing all five does not confirm an edge.** VAL and RECENT are contaminated, so a pass only authorises a frozen prospective test
on data after 2026-12-01. A hypothesis that fails rule 1 or 2 is recorded as FAILED on DEV, and no further tuning is done on it.
Breakout-prediction results (claim 1) are reported with their own pass/fail, separate from the return claims.

## Prohibited
- No threshold changes after results. No new definitions added after results. No tuning on VAL or RECENT.
- No institutional-activity claims. No insider-trading inference.
- No production, APK or app changes. No external data or paid sources. No automatic trading.
