# Prospective log specification: pre-breakout volume (observation only)

Status: **no hypothesis survived** the pre-registered rules in `RESULTS.md`, so **no decision rule or trading rule is authorised**.
This spec defines an observation log so the four frozen signals can be recorded cleanly after 2026-12-01 if the owner chooses.
It does not confirm any effect, and it must not be used to choose a rule after the fact.

## Frozen signal definitions (unchanged from `PLAN.md`)
Computed at the close of signal date t using data up to and including t only:
- **H1** rv5 >= 2.0; |ret5| <= 3%; range5 / median(range5 over prior 60 sessions) <= 0.7.
- **H2** ret1 in [-2%, 0); L_t < L_{t-1}; rv1 >= 2.0; close location (C-L)/(H-L) >= 0.6.
- **H3** at t-1: range10 <= 0.7 x median(range10 over prior 60); mean V(t-5..t-1) / mean V(t-10..t-6) <= 0.8; min close(t-10..t-1) >= 0.97 x min close(t-30..t-11). At t: C_t > max H(t-10..t-1); rv1 >= 1.5; ret1 > 0.
- **H4** L_t in [0.98, 1.01] x min L(t-10..t-1); down-day volume ratio (t-4..t vs t-14..t-5) <= 0.7; mean CL(t-2..t) >= mean CL(t-5..t-3) + 0.2; ret5_t > ret5_{t-5}; 10-session return <= -5%.
- **Onset:** signal on t and not on t-1 or t-2. Log onset events only.
- rv1 = V_t / median(V over t-20..t-1). rv5 = mean(V over t-4..t) / same baseline.

## What to log, per onset event
One row per onset event, using `prospective_log_template.csv`. The row is written on the signal date, before the next open, and never edited afterwards. Outcome columns are filled only after the observation date has passed.

## Execution (to record, not to optimise)
- Entry: open of t+1. Mark `upper_lock_entry` if the open is >= +9.5% over close t. Such events are logged as unfillable.
- Exits: close of t+1, t+3, t+5, t+10, t+20. Mark `lower_lock_exit` if the exit day is <= -9.5%; the exit then moves to the next session.
- Net returns are computed afterwards at 0.5%, 1.0% and 2.0% round-trip cost.

## Analysis rules (fixed now)
1. Report all events, not a selected subset. No event may be removed except for missing data, with the reason recorded.
2. Report the four hypotheses separately, with the same tables as `RESULTS.md` sections 3–7.
3. Any future claim needs a **new** pre-registration naming one hypothesis, one horizon, one cost level and a minimum event count. The minimum is chosen from the sample-size estimates below, not from the observed data.
4. Evaluate breakout prediction, positive gross return and executable net return separately.

## Sample-size reference (from the 2021–2026 panel, h=5, gross excess SD)
| Hypothesis | Onset events per year (approx.) | SD of h=5 excess | Events for 80% power at 1% | Years at 1% | Events for 80% power at 0.5% |
|---|---|---|---|---|---|
| H1 | 338 | 6.9% | 376 | ~1.1 | 1,502 |
| H2 | 222 | 7.7% | 464 | ~2.1 | 1,856 |
| H3 | 139 | 8.6% | 584 | ~4.2 | 2,335 |
| H4 | 123 | 5.9% | 273 | ~2.2 | 1,089 |

These are power estimates for a two-sided test at 5% with the SD from the 2021–2026 panel. They are not results.

## Stop conditions
- The log stops if the data source changes, if a corporate action affects a logged stock, or if the owner withdraws approval.
- No trading, orders, or changes to the production engine, APK or database.
- No institutional-activity claims. Volume patterns are not evidence of who is buying or selling.

## Owner decision
No candidate exists, so the owner does not need to approve a rule. Approval is needed only to start logging, and to name any future candidate.
