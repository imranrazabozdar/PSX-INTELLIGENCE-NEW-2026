# Heavy-selling event study: pre-registered plan (frozen before any result)

Central question: does unusually heavy selling predict a subsequent recovery independently of ordinary price reversal and market-wide stress?

## 1. Event definition (unchanged from volume_intel T5 / volume_v2)
- rv20 = V_t / median(V over the 20 sessions BEFORE t). Heavy day = rv20 >= 2.5 (bin 3).
- Down day = close_t < close_{t-1} (ret1 < 0).
- EVENT at date t for stock s: heavy-down on t-2, t-1 and t (label "3d|3d|3d").
- Event date = t (the third day). Entry at open t+1 (never uses day-t intraday information).
- Thresholds 0.8, 1.5, 2.5 and the 3-day window are not changed.

## 2. Periods
- DEV 2021-09-20..2024-06-30: all exploration and matching design.
- VAL 2024-07-01..2025-06-30: inspected (PASL, upper-lock, volume_v2). Re-look only.
- LEG 2025-07-01..2026-12-01: inspected. Re-look only.
- No clean confirmatory window exists. The only confirmatory test is the frozen prospective log (section 9), applied to events after 2026-12-01.

## 3. Decomposition (section 1 of the question)
Controls measured at close t (causal):
- KSE-100 log return over 1, 5, 20 sessions (market).
- Sector equal-weight return over 1, 5, 20 sessions (sector).
- Stock-specific reversal: ret_s,5 minus market ret5 (idiosyncratic); ret1, ret20.
- Volatility vol20; liquidity: log turnover (60-day median) and Amihud (20-day).
- Market regime: KSE above 200-day SMA.
- Market selloff index M_t = share of usable stocks with rv20 >= 2 AND down on day t. Threshold fixed on DEV: top 10% of dates = "market-wide selloff".

## 4. Separation (question 2)
- Stock-specific heavy selling: event and M_t below the DEV 80th percentile.
- Market-wide selloff: event and M_t at or above the DEV 80th percentile.
- Both groups reported separately; the decomposition test is whether the effect is present in the stock-specific group.

## 5. Outcomes and inference (questions 3 and 4)
- Forward excess returns over 1, 3, 5, 10, 20 sessions: close t to close t+h, minus same-day universe mean; also minus same-day sector mean.
- Executable outcome: open t+1 to close t+h, net of round-trip cost (0.5% base; 1.0% and 1.5% sensitivity).
- Inference: event-level means with standard errors clustered by DATE (simultaneous events share a date), and by stock as a robustness check. Forward windows overlap, so use date clusters and non-overlapping sampling (one event per stock per 20 sessions) as the primary check.
- Regression: pooled cross-section of all stock-days with the event dummy, controls in section 3, date-clustered standard errors.

## 6. Post-event sequences (question 5)
Descriptive, DEV-defined and then checked on VAL:
- Volume at t+1..t+5 relative to rv20 at t (contraction = mean rv over t+1..t+5 below 1).
- Price stabilisation: mean absolute return t+1..t+3 relative to vol20 at t.
- Range compression: mean (high-low)/close over t+1..t+5 relative to t.
- Whether any of these improves prediction of the 5-session outcome beyond the controls (added to the regression, date-clustered).

## 7. Heterogeneity (question 6)
- Liquidity terciles (cut points from DEV on log turnover).
- Market regime (KSE above/below 200-day SMA).
- Sector (sectors with at least 30 events in DEV).

## 8. Concentration (question 7)
- Share of total event excess return from the top 10 stocks and top 10 dates.
- Results with top-10 stocks removed and with top-5 dates removed.

## 9. Comparisons (question 9)
- Ordinary three-day reversal: bottom decile of 3-day return (within date), no volume condition.
- Same three down days at normal volume (no rv20 condition).
- Matched random events: for each event, a random stock-day on the same date with the same liquidity tercile (200 draws). Placebo distribution of the event mean.

## 10. Executable tests (question 8)
- Entry at open t+1. Skip entries at the upper circuit (gap >= +9.5%): not fillable as a buy.
- Exit at close t+h. If the exit day closes at the lower circuit (return <= -9.5%) the sale is not fillable; the position is carried to the next day, with the same rule (reported as a delay count).
- Costs 0.5/1.0/1.5%. Gap-down entries kept (fillable).
- Capacity: a liquid-tercile restriction and an event-level cap: position value no more than 2% of the stock's 60-day median daily traded value. Events exceeding the cap are reported, not silently dropped.
- Portfolio: equal-weight across same-day events; daily return series; mean, Sharpe-like ratio, and drawdown reported.

## 11. Pass rules (confirmatory, applied to VAL only, frozen here)
The stock-specific event effect is CANDIDATE only if all of:
1. Excess 5-session return (over universe) is positive in both DEV and VAL with date-clustered 95% CI above zero in VAL.
2. The effect survives the regression controls (coefficient positive with date-clustered CI above zero in VAL).
3. It exceeds ordinary three-day reversal and the same-down-days-at-normal-volume comparison in VAL.
4. It exceeds the matched-random placebo 95th percentile in VAL.
5. Executable net return (0.5% cost) is positive in VAL, and remains positive at 1.0% cost in VAL, or the report says so explicitly.
6. The result is not concentrated: positive after removing the top 10 stocks and top 5 dates.

Because VAL is inspected, passing all six is a candidate for the prospective log, not confirmation.

## 12. Interpretation
- Stock-specific selling is not evidence of insider trading or institutional behaviour. The volume condition is a descriptive state.
- Any result is conditional on current PSX microstructure, circuit rules and the assumed costs.
