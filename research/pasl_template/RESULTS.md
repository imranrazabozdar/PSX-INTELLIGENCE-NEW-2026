# PASL template test: negative result (archived)

Run 2026-12-07. Purpose: does ranking base breakouts by similarity to PASL's
14 Oct 2026 pre-breakout state add edge? **No.** Kept so single-stock template
matching is not re-tested.

## Design (fixed before the run)
- Universe: 240 stored symbols, daily OHLCV from the Wyckoff replay panel
  (`wy_panel.pkl`, unadjusted prices). Dev 2022-01-01 – 2025-06-30, OOS after. PASL excluded.
- Arm 1: random liquid days, same months. Arm 2: base >= 40 days, close above
  prior 20-day high, RVOL20 >= 3, volume >= 100k, turnover >= Rs 2M, not upper-locked
  (7.5% before 22 Jul 2024, 10% after, or Re 1, whichever higher), one open trade per ticker.
  Arm 3: top 20% of Arm 2 by distance to PASL's vector (f1–f5; f6 = 4h feature, Aug 2024+),
  scaling and cut-off fitted on dev only.
- Entry next open; +20% win / -10% stop (fill at open on gaps) / 20 days; 0.5% cost.

## Result (OOS, plain labels)
| Arm | n | win | fail | avg |
|---|---|---|---|---|
| Random | 3924 | 15.3% | 37.2% | -0.47% |
| Base + RVOL breakout | 565 | 17.3% | 38.9% | -0.26% |
| PASL template top 20% (f1–f5) | 72 | 15.3% | 48.6% | -2.14% |
| PASL template top 20% (+4h) | 82 | 15.9% | 41.5% | -1.46% |

Placebo (random 20% subsets of Arm 2): p = 0.93 / 0.87. Dev showed the same
(top -1.03% vs rest +0.10%). Worse in every split (KSE up/down, <Rs10/>=Rs10).
PASL's own trade (entry 3.02 on 15 Oct) hit the -10% stop on 19 Oct.
v4 structural labels give the same conclusion (`output_v4_structural_labels.txt`).

Caveats: prices not adjusted for corporate actions; the circuit-limit step
schedule was not verified against the PSX notice (it changed no trade here).

Rerun: `PSX_DATA=<folder with wy_panel.pkl, indices.csv, m5/> python pasl_bt.py plain|struct`
