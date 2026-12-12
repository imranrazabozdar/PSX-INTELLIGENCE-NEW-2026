# Rejection registry (hypotheses already tested and failed on this repo)

Do not re-test these in v3 or later. Sources: branches claude/pasl-template, claude/upper-lock-study,
claude/quant-discovery (lead-lag), claude/quant-discovery-xs (v1), claude/quant-research-v2 (v2 and announcements).

| # | Hypothesis | Study | Result | Note |
|---|---|---|---|---|
| R1 | Base breakouts ranked by similarity to PASL's pre-breakout state add edge | pasl_template | FAIL | OOS top-20%: -2.14% avg; placebo p=0.93 |
| R2 | Candle tags (engulfing, hammer, inside bar, dry-up) precede first upper lock | upper_lock | FAIL | lift <1.5 with CI; bullish engulfing unstable |
| R3 | Retest entry after an upper lock beats random | upper_lock | NOT CONFIRMED | OOS +0.71% p=0.041 fails BH; dev -0.30% |
| R4 | Lead-lag from KSE-100 day-t return to followers | lead-lag | FAIL | 0 of 12 pass; OOS slopes negative |
| R5 | Lead-lag from top-20 turnover peers | lead-lag | FAIL | same pattern |
| R6 | Lead-lag from sector peers | lead-lag | FAIL | weakest; OOS slopes negative |
| R7 | 5-day reversal (REV5) cross-sectional factor | xs v1, v2 | FAIL | OOS IC significant, net LS negative, below placebo |
| R8 | 12-1 momentum (MOM12_1) | xs v1, v2 | FAIL | OOS IC not significant |
| R9 | Low volatility (LOWVOL20) | xs v1, v2 | FAIL | net LS negative |
| R10 | Illiquidity (ILLIQ60) | xs v1 | FAIL | net LS negative |
| R11 | VOL20, h=5 long-short (best of v2) | xs v2 | FAIL | OOS net -0.24%, DSR ~0 |
| R12 | Announcement-calendar pre-event features (pre5 AR, volratio, range, closeloc, gap) | announcements | FAIL | 0 of 5 pass; all executable spreads negative |
| R13 | Wyckoff READY + bullish engulfing forward rule | pre-v3 (Wyckoff checks) | NOT TESTED as confirmatory | only an optional idea, not a result |

Contamination: all of R1–R12 used the 2025-07-01..2026-12-01 window for OOS checks, so that window is inspected.
