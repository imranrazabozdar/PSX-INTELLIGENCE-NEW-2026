# Frozen event-prediction log specification: heavy selling (prospective)

Frozen before any event after 2026-12-01 is observed. No rule below may be changed for the events it covers. Any change creates a new spec version with a new start date and events are logged under the version that was in force when they occurred.

## 1. Scope
- Universe: PSX stocks in the daily OHLCV feed used by the research loader (240 symbols at freeze; any change in universe is recorded as a dated event).
- Start: first trading day after 2026-12-01 for which all required fields are available.
- Benchmark: same-day universe mean and same-day sector equal-weight mean (sector map: backend/symbol_names.json at freeze).

## 2. Event rule (frozen)
An EVENT for stock s on date t exists iff, for each of t-2, t-1, t:
- rv20 = V_d / median(V over the 20 sessions before d) >= 2.5, and
- close_d < close_{d-1}.
Only the third day is logged as the event date t. Duplicate events for the same stock within 20 sessions are logged, and flagged, but the non-overlapping primary tally keeps the first event only.

Also logged for every event, for comparison (not used in the decision):
- Same three down days at normal volume (rv20 < 2.5 on t).
- Bottom decile of 5-day return within date (ordinary reversal), without volume condition.

## 3. Fields recorded at the event date t (known at close t)
event_id, spec_version, date_t, symbol, sector, close_t, volume_t, rv20_t, ret1_t, ret5_t, ret20_t, idio5_t (ret5 minus universe mean ret5), vol20_t, log_turnover_60, amihud_20, kse_close_t, kse_ret5, kse_ret20, kse_above_sma200, market_selloff_index_t (share of usable stocks with rv20 >= 2 and down close), liquidity_tercile (DEV cut points, fixed: log turnover 13.97 and 16.40), regime_flag, market_selloff_flag (index >= 0.139).

## 4. Fields recorded after the event (for outcomes only; not used before the outcome window closes)
open_{t+1}, close_{t+h} for h in {1, 3, 5, 10, 20}; raw return, universe-excess return, sector-excess return; gap_{t+1} = open_{t+1}/close_t - 1; upper_circuit_entry flag (gap >= +9.5%); lower_circuit_exit flag (return on exit day <= -9.5%); exit_delay_days; executable net return at costs 0.5%, 1.0% and 1.5% (round trip).

## 5. Executable definition (frozen)
- Entry at open of t+1. If gap_{t+1} >= +9.5% the trade is recorded as "not fillable" and excluded from the executable tally, but kept in the event tally.
- Exit at close of t+h (h = 5 is primary). If the exit day closes at the lower circuit (return <= -9.5%), the sale is delayed one session. A second delay is not allowed; the position is then marked at the exit close of the second session and flagged.
- Costs: primary 0.5% round trip; sensitivity 1.0% and 1.5%.
- Equal weight across same-day events; daily portfolio returns recorded.

## 6. Primary confirmatory test (frozen)
- Primary outcome: 5-session excess return over the same-day universe mean, measured at close t+5 from close t, for all events.
- Primary estimator: mean across events, with date-clustered 95% confidence interval (clusters = event dates).
- Primary decision rule: the event mean is positive AND its date-clustered 95% CI lower bound is greater than zero, at the close of the test window.
- Secondary (must also hold for a "pass"):
  1. The executable mean net return at 1.0% cost is positive.
  2. The matched random placebo (same date and liquidity tercile, 200 draws) is exceeded at the 95th percentile.
  3. The excess is greater than ordinary bottom-decile 5-day reversal over the same events' dates (same-date comparison).
  4. Excluding the top 10 stocks by event count, the event mean remains positive.
  5. Excluding the top 5 dates by event count, the event mean remains positive.
- Any failing condition is recorded as FAIL for that test window. No re-tuning is allowed.

## 7. Sample size and stopping
- Minimum for a decision: 1,000 events (about 80% power for a 1% mean with SD 12%, 5% two-sided test). Interim looks are reported but not used for a decision.
- Expected accrual at the observed rate: about 120 events per year. A decision at 1,000 events would take roughly 8 years. Tests with fewer events may be reported as descriptive only.

## 8. Reporting rules
- Every event is logged, including non-fillable ones.
- The log is append-only. Corrections are added as new rows referencing the original event_id. No row is deleted.
- Each period report states the number of events, the outcome window closing, all primary and secondary results, and every FAIL.

## 9. Data requirements and limits
- Price and volume data must be recorded daily by the owner's pipeline and written to the log without retrospective adjustment. The repository's wy_panel.pkl ends on 2026-12-01 and is not a forward data source.
- Corporate actions: adjust only through an audited file recorded at the time.
- Circuit-limit history: record the day's limit band at the time, not from a later table.
- Announcements: not used by this spec (not in the repository).
- Survivorship: the universe at freeze is recorded. Suspended or delisted names are logged as events, not silently dropped.

## 10. Log file format
CSV, one row per event, columns as in sections 3 and 4, plus `spec_version`, `logged_at`, `fillable_flag`, `dup_within_20_flag`, `matched_placebo_draws_file`.

## 11. Interpretation
- A pass would be a prospective candidate, not a trading recommendation.
- No insider or institutional intent may be inferred from volume.
- Costs are assumptions until verified against PSX charges; treat the 1.0% and 1.5% sensitivity results as the realistic range until then.
