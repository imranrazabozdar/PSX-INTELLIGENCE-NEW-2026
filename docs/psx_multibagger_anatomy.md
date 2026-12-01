# PSX multibagger anatomy (WINNER_DNA)

Run: [46541702202](https://github.com/imranrazabozdar/PSX-INTELLIGENCE-NEW-2026/actions/runs/46541702202), conclusion success, code commit f56218d on `feat/spring-ignition-scanner`. Data: production daily_ohlc via the read-only path. Turso usage report: 239 statements, all SELECT, 0 rows written. Script: `analysis/psx_winner_events.py`. Frozen combinations: `out/winner_dna_frozen.json` (CI artifact).

## What this study says (read this first)

* **The discovery window is too thin to rank anything.** Before 2023-01-01 there are only 4 Tier 1 winners (10 Tier 2). Every discovery lift below rests on 4 events. Treat the combination search as a weak screen, not evidence.
* **Seven of the ten frozen combinations pass the pre-declared validation rule** (n >= 10, validation median +20d > 0, validation win+20% >= ignition baseline). Three fail (combos 3, 4, 10). The rule looks only at 2023-2026, so it does not test profitability.
* **No combination shows a positive median clean-exit return in either period.** Validation clean-exit medians run -2.8% to -6.4% across all ten. Validation means are positive (+8% to +19% at 40 sessions), carried by a minority of large winners. In validation, 48-61% of signals exit within 10 sessions (stop or Kijun); before 2023 it was 61-75%.
* **The survivors are mostly one effect.** Every survivor contains either a low-price or low-turnover condition (close <= PKR 8.87 or turnover <= PKR 15M per bar: combos 1, 2, 6, 7, 9) or a wide-Keltner condition (width >= P75: combos 2, 5, 8). That is a cheap, thinly traded, volatile-name profile. It coincides with the 2023-2026 rally: validation has 202 Tier 1 winners against 4 before 2023. That is a regime change in the sample, not a stable pattern.
* **Pattern flags carry little signal.** The pattern lift tables rest on small counts. The only notable validation lifts are WYCKOFF_SPRING (1.93, 14 winners), HIGH_TIGHT_FLAG (1.83, 3 winners) and FALLING_WEDGE (1.23, 42 winners). The detectors for Wyckoff, VCP, triangles, wedge and bottoms are approximate rule sets written for this study.
* **PASL at 2026-10-14** was an ignition candidate. It showed WYCKOFF_SPRING, TRADING_RANGE, VCP and FALLING_WEDGE at t-1. It matched frozen combos 2, 5, 7 and 10, all price/Keltner/VPVR based. It did not match the turnover-based combos (1, 6, 9): its turnover was PKR 108.9M per bar against a Tier 1 median of 2.1M.

## Anti-overfitting method and its limits

* Discovery = t0 before 2023-01-01; validation = 2023-01-01 to 2026-11-27. Thresholds are the discovery pool's P25/P75 only. The combination search, lift ranking (min n = 30) and the Jaccard distinctness filter (>= 0.7 overlap rejected) read discovery events only.
* The frozen list is written to `winner_dna_frozen.json` before any validation statistic is computed, in the same run. The brief asked for one dispatch, so the freeze is enforced by code order, not by a hand-written list reviewed after seeing discovery results. Nothing was re-tuned after seeing 2023+ output.
* Rule set was not fitted to PASL, SSGC, BOP or FFC. Those names are reported as "caught or not", not used as labels.
* Limits: 4 discovery winners; approximate pattern detectors; today's symbol list (delisted names are absent, so survivorship bias inflates winner counts); close-to-close fills with no circuit-breaker or liquidity haircut; overlapping events across symbols and time; "caught" means the rule fired on that stock at least once, not that it captured the move.

## Report

## Full CI report (verbatim)

Symbols scanned: 233 of 237 (skipped 4 with < 120 bars). Bars read: 254418. Discovery t0 < 2023-01-01; validation 2023-01-01 to 2026-11-27.

Event counts (after 45-bar cooldown): discovery Tier1=4, Tier2=10, failed=262, ignition universe=606; validation Tier1=202, failed=863, ignition universe=2852.

## 1. Pattern frequency and lift

Share of each event class showing the pattern at t-1. Lift = Tier1 share / failed share (discovery). Validation columns are descriptive only.

| Pattern | T1 disc | T2 disc | Failed disc | Lift T1/F | Lift T2/F | T1 val | Failed val | Lift val |
|---|---|---|---|---|---|---|---|---|
| WYCKOFF_SPRING | 0.0% | 0.0% | 3.4% | 0.00 | 0.00 | 6.9% | 3.6% | 1.93 |
| TRADING_RANGE | 0.0% | 40.0% | 53.4% | 0.00 | 0.75 | 25.2% | 55.5% | 0.45 |
| FLAT_BASE | 0.0% | 10.0% | 20.2% | 0.00 | 0.49 | 8.9% | 18.3% | 0.49 |
| VCP | 0.0% | 10.0% | 2.7% | 0.00 | 3.74 | 8.9% | 8.6% | 1.04 |
| DOUBLE_BOTTOM | 0.0% | 20.0% | 35.5% | 0.00 | 0.56 | 39.1% | 61.1% | 0.64 |
| TRIPLE_BOTTOM | 0.0% | 10.0% | 21.0% | 0.00 | 0.48 | 14.4% | 34.0% | 0.42 |
| CUP_WITH_HANDLE | 0.0% | 0.0% | 0.4% | 0.00 | 0.00 | 0.0% | 0.8% | 0.00 |
| ASCENDING_TRIANGLE | 0.0% | 0.0% | 14.9% | 0.00 | 0.00 | 9.9% | 25.8% | 0.38 |
| SYMMETRICAL_TRIANGLE | 0.0% | 10.0% | 1.9% | 0.00 | 5.24 | 4.0% | 4.9% | 0.81 |
| FALLING_WEDGE | 25.0% | 20.0% | 15.6% | 1.60 | 1.28 | 20.8% | 16.9% | 1.23 |
| BROADENING_BOTTOM | 0.0% | 0.0% | 0.0% | - | - | 0.0% | 0.0% | - |
| HIGH_TIGHT_FLAG | 0.0% | 0.0% | 0.0% | - | - | 1.5% | 0.8% | 1.83 |

## 2. PASL at 2026-10-14 vs cohort medians

| Feature (t-1 or t0) | PASL | Tier1 median (disc) | Failed median (disc) |
|---|---|---|---|
| rsi14_p | 48.99 | 51.92 | 56.62 |
| stderr_pct_p | 0.01951 | 0.03121 | 0.01923 |
| ma_pinch_p | 0.003725 | 0.02171 | 0.0331 |
| obv_slope_n_p | 0.3401 | -0.02104 | 0.1438 |
| pvt_slope_n_p | 0.01505 | 0.0001121 | 0.004991 |
| kst_p | -26.18 | -41.64 | -5.343 |
| rvi_min5_p | 40.93 | 34.94 | 42.09 |
| rvi_t0 | 59.59 | 52.99 | 57.27 |
| kc_width_p | 0.1237 | 0.1519 | 0.0743 |
| volosc_min5_p | -29.61 | -11.68 | -17.36 |
| volosc_t0 | 74.02 | 63.39 | 30.47 |
| vpvr_dist_p | -0.1259 | -0.1289 | -0.002693 |
| mfi14_t0 | 86.07 | 91.93 | 79.82 |
| mfi50max_t0 | 90.23 | 94.9 | 87.47 |
| volratio_t0 | 40.54 | 24.07 | 3.806 |
| turnover_t0_m | 108.9 | 2.1 | 47.12 |
| close_t0 | 3 | 5.07 | 24.22 |

PASL pattern flags at t-1 = 1: WYCKOFF_SPRING, TRADING_RANGE, VCP, FALLING_WEDGE.

| Flag | PASL | Tier1 share (disc) | Failed share (disc) |
|---|---|---|---|
| WYCKOFF_SPRING | 1 | 0.0% | 3.4% |
| TRADING_RANGE | 1 | 0.0% | 53.4% |
| FLAT_BASE | 0 | 0.0% | 20.2% |
| VCP | 1 | 0.0% | 2.7% |
| DOUBLE_BOTTOM | 0 | 0.0% | 35.5% |
| TRIPLE_BOTTOM | 0 | 0.0% | 21.0% |
| CUP_WITH_HANDLE | 0 | 0.0% | 0.4% |
| ASCENDING_TRIANGLE | 0 | 0.0% | 14.9% |
| SYMMETRICAL_TRIANGLE | 0 | 0.0% | 1.9% |
| FALLING_WEDGE | 1 | 25.0% | 15.6% |
| BROADENING_BOTTOM | 0 | 0.0% | 0.0% |
| HIGH_TIGHT_FLAG | 0 | 0.0% | 0.0% |
| obv_high60_p | 0 | 25.0% | 18.7% |
| kst_above_p | 0 | 50.0% | 78.9% |
| kst_cross_up_p | 0 | 0.0% | 4.7% |
| kc_breakout_t0 | 1 | 75.0% | 89.3% |
| kumo_d_above_p | 0 | 0.0% | 38.6% |
| kumo_w_above_p | 0 | 50.0% | 15.8% |

PASL 2026-10-14 row flagged as an event stream member: True.

## 3. Discovery search (pre-2023 events only)

Discovery pool: 4 Tier1 winners, 262 failed breakouts. Conditions: 52 (feature >= P75 / <= P25 of the pool, and pattern/indicator flags). Combinations scored (n >= 30): 115. Ranking: discovery lift = winner share / failed share.

## 4. Frozen top 10: discovery vs validation (side by side)

Backtest population = every ignition candidate (close > prior 20-day high, Volume >= 1.5 x SMA20, 45-bar cooldown), with no outcome label used to select it. Entry = close of t0. Win = max close within 20 sessions >= +10% (or >= +20%). Clean exit = first close below 1D Kijun-26 or close <= entry x 0.92; time stop at 40 sessions. Baseline ignition universe: discovery n=606, win+20% = 6.3%, median +20d = -5.6%; validation n=2852, win+20% = 22.0%, median +20d = 0.9%.

### Combo 1: turnover_t0_m <= 15.05 AND close_t0 <= 8.872

Discovery lift 9.70 (winners 4, failed 27). Validation lift 6.05 (descriptive). Verdict: **SURVIVES**.

| Metric | Discovery (pre-2023) | Validation (2023-01-01 to 2026-11-27) |
|---|---|---|
| Signals n | 145 | 449 |
| Win +10% (20d) | 29.7% | 55.8% |
| Win +20% (20d) | 11.0% | 30.5% |
| Ret +10d med/mean | -4.1% / -2.6% | -0.7% / 4.6% |
| Ret +20d med/mean | -7.8% / -6.6% | 2.3% / 11.4% |
| Ret +40d med/mean | -11.3% / -6.9% | 4.0% / 19.0% |
| Clean exit median | -6.2% | -4.5% |
| Exit within 10d (stop/Kijun) | 67.6% | 60.6% |
| Censored exits | 0 | 3 |

Top 5 caught (Discovery), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| WAVESAPP | 1 | 154.5% | 118.3% |
| TSPL | 4 | 135.4% | -7.4% |
| DFSM | 3 | 97.8% | -2.6% |
| UCAPM | 3 | 78.3% | -9.2% |
| FDPL | 4 | 65.3% | -4.2% |

Named stocks caught (Discovery): PASL=yes (4), SSGC=no, BOP=no, FFC=no

Top 5 caught (Validation), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| QTECH | 3 | 882.2% | -8.5% |
| ZUMA | 4 | 471.2% | 2.0% |
| FTMM | 4 | 395.6% | 29.6% |
| TSBL | 3 | 318.5% | -8.8% |
| LSEFSL | 2 | 311.3% | 80.6% |

Named stocks caught (Validation): PASL=yes (6), SSGC=no, BOP=yes (1), FFC=no

### Combo 2: kc_width_p >= 0.09915 AND close_t0 <= 8.872

Discovery lift 7.49 (winners 4, failed 35). Validation lift 3.84 (descriptive). Verdict: **SURVIVES**.

| Metric | Discovery (pre-2023) | Validation (2023-01-01 to 2026-11-27) |
|---|---|---|
| Signals n | 127 | 525 |
| Win +10% (20d) | 36.2% | 56.2% |
| Win +20% (20d) | 14.2% | 33.4% |
| Ret +10d med/mean | -5.0% / -1.9% | -0.7% / 5.9% |
| Ret +20d med/mean | -8.8% / -6.1% | 1.9% / 11.8% |
| Ret +40d med/mean | -12.5% / -6.3% | 1.9% / 16.7% |
| Clean exit median | -7.6% | -5.2% |
| Exit within 10d (stop/Kijun) | 70.1% | 59.2% |
| Censored exits | 0 | 5 |

Top 5 caught (Discovery), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| DFML | 5 | 174.8% | -8.5% |
| WAVESAPP | 1 | 154.5% | 118.3% |
| TSPL | 4 | 135.4% | -7.4% |
| DFSM | 3 | 97.8% | -2.6% |
| UCAPM | 3 | 78.3% | -9.2% |

Named stocks caught (Discovery): PASL=yes (4), SSGC=no, BOP=no, FFC=no

Top 5 caught (Validation), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| QTECH | 3 | 882.2% | -8.5% |
| ZUMA | 5 | 471.2% | -10.3% |
| FTMM | 4 | 395.6% | 29.6% |
| TSBL | 6 | 318.5% | -2.0% |
| PASL | 13 | 318.2% | -8.4% |

Named stocks caught (Validation): PASL=yes (13), SSGC=no, BOP=no, FFC=no

### Combo 3: stderr_pct_p >= 0.02743 AND kc_width_p >= 0.09915 AND kc_breakout_t0=1

Discovery lift 5.78 (winners 3, failed 34). Validation lift 2.96 (descriptive). Verdict: **FAILS (median +20d <= 0)**.

| Metric | Discovery (pre-2023) | Validation (2023-01-01 to 2026-11-27) |
|---|---|---|
| Signals n | 119 | 647 |
| Win +10% (20d) | 36.1% | 53.7% |
| Win +20% (20d) | 11.8% | 33.7% |
| Ret +10d med/mean | -5.4% / -2.7% | -1.6% / 4.1% |
| Ret +20d med/mean | -9.6% / -7.9% | -0.1% / 9.1% |
| Ret +40d med/mean | -13.6% / -8.6% | 1.0% / 12.4% |
| Clean exit median | -8.1% | -6.4% |
| Exit within 10d (stop/Kijun) | 66.4% | 54.7% |
| Censored exits | 0 | 9 |

Top 5 caught (Discovery), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| WAVESAPP | 1 | 154.5% | 118.3% |
| TSPL | 2 | 135.4% | 63.6% |
| DFSM | 2 | 97.8% | -5.1% |
| UCAPM | 2 | 78.3% | 0.3% |
| DADX | 1 | 62.3% | -6.1% |

Named stocks caught (Discovery): PASL=yes (4), SSGC=no, BOP=no, FFC=no

Top 5 caught (Validation), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| ZUMA | 12 | 471.2% | -6.8% |
| 786 | 5 | 365.2% | -8.3% |
| CWHC | 11 | 339.2% | -8.4% |
| TSBL | 4 | 318.5% | -4.1% |
| PASL | 5 | 318.2% | -12.8% |

Named stocks caught (Validation): PASL=yes (5), SSGC=yes (3), BOP=no, FFC=no

### Combo 4: rvi_min5_p <= 36.8 AND kst_above_p=1 AND kc_breakout_t0=1

Discovery lift 4.52 (winners 2, failed 29). Validation lift 1.63 (descriptive). Verdict: **FAILS (win+20% below ignition baseline)**.

| Metric | Discovery (pre-2023) | Validation (2023-01-01 to 2026-11-27) |
|---|---|---|
| Signals n | 75 | 476 |
| Win +10% (20d) | 18.7% | 44.0% |
| Win +20% (20d) | 8.0% | 20.5% |
| Ret +10d med/mean | -4.1% / -1.2% | -0.5% / 2.5% |
| Ret +20d med/mean | -6.8% / -6.0% | 1.4% / 6.8% |
| Ret +40d med/mean | -9.4% / -4.0% | 0.2% / 8.3% |
| Clean exit median | -5.2% | -3.1% |
| Exit within 10d (stop/Kijun) | 74.7% | 48.3% |
| Censored exits | 0 | 24 |

Top 5 caught (Discovery), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| WAVESAPP | 1 | 154.5% | 118.3% |
| DFSM | 2 | 97.8% | -5.1% |
| KML | 1 | 63.5% | 55.7% |
| DADX | 1 | 62.3% | -6.1% |
| NCPL | 1 | 61.6% | -6.7% |

Named stocks caught (Discovery): PASL=yes (2), SSGC=yes (1), BOP=no, FFC=no

Top 5 caught (Validation), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| OML | 1 | 377.3% | -5.2% |
| TSBL | 4 | 318.5% | -1.3% |
| PASL | 4 | 318.2% | 46.2% |
| LSEFSL | 2 | 311.3% | 78.3% |
| FTSM | 2 | 261.5% | 0.0% |

Named stocks caught (Validation): PASL=yes (4), SSGC=yes (3), BOP=yes (3), FFC=yes (4)

### Combo 5: kc_width_p >= 0.09915

Discovery lift 4.16 (winners 4, failed 63). Validation lift 2.89 (descriptive). Verdict: **SURVIVES**.

| Metric | Discovery (pre-2023) | Validation (2023-01-01 to 2026-11-27) |
|---|---|---|
| Signals n | 195 | 1171 |
| Win +10% (20d) | 33.8% | 54.1% |
| Win +20% (20d) | 10.8% | 32.1% |
| Ret +10d med/mean | -4.6% / -2.0% | -0.6% / 4.9% |
| Ret +20d med/mean | -8.0% / -6.4% | 0.8% / 9.5% |
| Ret +40d med/mean | -12.2% / -7.7% | 2.0% / 13.1% |
| Clean exit median | -7.1% | -4.7% |
| Exit within 10d (stop/Kijun) | 64.6% | 56.9% |
| Censored exits | 0 | 20 |

Top 5 caught (Discovery), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| DFML | 5 | 174.8% | -8.5% |
| WAVESAPP | 2 | 154.5% | 55.3% |
| TSPL | 4 | 135.4% | -7.4% |
| DFSM | 3 | 97.8% | -2.6% |
| UCAPM | 3 | 78.3% | -9.2% |

Named stocks caught (Discovery): PASL=yes (4), SSGC=no, BOP=no, FFC=no

Top 5 caught (Validation), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| QTECH | 11 | 882.2% | -8.5% |
| ZUMA | 14 | 471.2% | -4.4% |
| FTMM | 7 | 395.6% | 7.6% |
| OML | 7 | 377.3% | -5.2% |
| 786 | 10 | 365.2% | -6.5% |

Named stocks caught (Validation): PASL=yes (13), SSGC=yes (5), BOP=yes (1), FFC=no

### Combo 6: turnover_t0_m <= 15.05

Discovery lift 4.16 (winners 4, failed 63). Validation lift 3.96 (descriptive). Verdict: **SURVIVES**.

| Metric | Discovery (pre-2023) | Validation (2023-01-01 to 2026-11-27) |
|---|---|---|
| Signals n | 277 | 1023 |
| Win +10% (20d) | 27.1% | 50.9% |
| Win +20% (20d) | 9.0% | 28.4% |
| Ret +10d med/mean | -2.8% / -1.7% | -0.5% / 3.5% |
| Ret +20d med/mean | -5.3% / -5.1% | 1.6% / 8.3% |
| Ret +40d med/mean | -8.3% / -5.9% | 3.0% / 13.3% |
| Clean exit median | -4.4% | -3.4% |
| Exit within 10d (stop/Kijun) | 61.7% | 59.5% |
| Censored exits | 0 | 14 |

Top 5 caught (Discovery), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| WAVESAPP | 2 | 154.5% | 55.3% |
| TSPL | 4 | 135.4% | -7.4% |
| DFSM | 3 | 97.8% | -2.6% |
| UCAPM | 3 | 78.3% | -9.2% |
| FDPL | 4 | 65.3% | -4.2% |

Named stocks caught (Discovery): PASL=yes (4), SSGC=yes (3), BOP=no, FFC=no

Top 5 caught (Validation), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| QTECH | 3 | 882.2% | -8.5% |
| ZUMA | 8 | 471.2% | -0.6% |
| FTMM | 8 | 395.6% | 2.7% |
| OML | 7 | 377.3% | -5.2% |
| TSBL | 3 | 318.5% | -8.8% |

Named stocks caught (Validation): PASL=yes (6), SSGC=no, BOP=yes (1), FFC=no

### Combo 7: close_t0 <= 8.872

Discovery lift 4.16 (winners 4, failed 63). Validation lift 2.86 (descriptive). Verdict: **SURVIVES**.

| Metric | Discovery (pre-2023) | Validation (2023-01-01 to 2026-11-27) |
|---|---|---|
| Signals n | 196 | 724 |
| Win +10% (20d) | 27.6% | 54.0% |
| Win +20% (20d) | 10.7% | 30.1% |
| Ret +10d med/mean | -4.2% / -2.4% | -0.4% / 5.2% |
| Ret +20d med/mean | -7.8% / -6.6% | 2.0% / 10.7% |
| Ret +40d med/mean | -11.7% / -7.1% | 1.7% / 15.4% |
| Clean exit median | -6.2% | -4.0% |
| Exit within 10d (stop/Kijun) | 68.4% | 58.3% |
| Censored exits | 0 | 14 |

Top 5 caught (Discovery), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| DFML | 5 | 174.8% | -8.5% |
| WAVESAPP | 1 | 154.5% | 118.3% |
| TSPL | 4 | 135.4% | -7.4% |
| DFSM | 3 | 97.8% | -2.6% |
| UCAPM | 3 | 78.3% | -9.2% |

Named stocks caught (Discovery): PASL=yes (4), SSGC=no, BOP=yes (4), FFC=no

Top 5 caught (Validation), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| QTECH | 3 | 882.2% | -8.5% |
| ZUMA | 5 | 471.2% | -10.3% |
| FTMM | 4 | 395.6% | 29.6% |
| TSBL | 6 | 318.5% | -2.0% |
| PASL | 13 | 318.2% | -8.4% |

Named stocks caught (Validation): PASL=yes (13), SSGC=no, BOP=yes (6), FFC=no

### Combo 8: kc_width_p >= 0.09915 AND kst_above_p=1 AND kc_breakout_t0=1

Discovery lift 3.97 (winners 2, failed 33). Validation lift 2.56 (descriptive). Verdict: **SURVIVES**.

| Metric | Discovery (pre-2023) | Validation (2023-01-01 to 2026-11-27) |
|---|---|---|
| Signals n | 104 | 614 |
| Win +10% (20d) | 37.5% | 55.3% |
| Win +20% (20d) | 12.5% | 30.6% |
| Ret +10d med/mean | -4.2% / -1.2% | -0.9% / 4.0% |
| Ret +20d med/mean | -8.4% / -6.2% | 0.9% / 9.3% |
| Ret +40d med/mean | -11.9% / -5.7% | 1.1% / 13.0% |
| Clean exit median | -7.4% | -5.1% |
| Exit within 10d (stop/Kijun) | 66.3% | 52.3% |
| Censored exits | 0 | 14 |

Top 5 caught (Discovery), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| DFML | 4 | 174.8% | -3.0% |
| WAVESAPP | 2 | 154.5% | 55.3% |
| TSPL | 3 | 135.4% | -8.3% |
| DFSM | 2 | 97.8% | -5.1% |
| UCAPM | 1 | 78.3% | 14.9% |

Named stocks caught (Discovery): PASL=yes (4), SSGC=no, BOP=no, FFC=no

Top 5 caught (Validation), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| ZUMA | 8 | 471.2% | -0.6% |
| FTMM | 3 | 395.6% | 51.6% |
| OML | 3 | 377.3% | -12.1% |
| CWHC | 6 | 339.2% | -10.0% |
| TSBL | 5 | 318.5% | -3.1% |

Named stocks caught (Validation): PASL=yes (7), SSGC=yes (5), BOP=no, FFC=no

### Combo 9: turnover_t0_m <= 15.05 AND kst_above_p=1 AND kc_breakout_t0=1

Discovery lift 3.97 (winners 2, failed 33). Validation lift 4.34 (descriptive). Verdict: **SURVIVES**.

| Metric | Discovery (pre-2023) | Validation (2023-01-01 to 2026-11-27) |
|---|---|---|
| Signals n | 143 | 506 |
| Win +10% (20d) | 25.2% | 52.3% |
| Win +20% (20d) | 7.0% | 26.2% |
| Ret +10d med/mean | -3.0% / -1.7% | -0.9% / 2.6% |
| Ret +20d med/mean | -6.7% / -6.1% | 1.4% / 8.6% |
| Ret +40d med/mean | -9.6% / -5.6% | 1.9% / 14.2% |
| Clean exit median | -4.7% | -4.0% |
| Exit within 10d (stop/Kijun) | 63.6% | 56.1% |
| Censored exits | 0 | 9 |

Top 5 caught (Discovery), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| WAVESAPP | 2 | 154.5% | 55.3% |
| TSPL | 3 | 135.4% | -8.3% |
| DFSM | 2 | 97.8% | -5.1% |
| UCAPM | 1 | 78.3% | 14.9% |
| KML | 1 | 63.5% | 55.7% |

Named stocks caught (Discovery): PASL=yes (4), SSGC=yes (1), BOP=no, FFC=no

Top 5 caught (Validation), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| ZUMA | 5 | 471.2% | 1.7% |
| FTMM | 4 | 395.6% | 29.6% |
| OML | 3 | 377.3% | -12.1% |
| TSBL | 3 | 318.5% | -8.8% |
| LSEFSL | 4 | 311.3% | -11.7% |

Named stocks caught (Validation): PASL=yes (2), SSGC=no, BOP=yes (1), FFC=no

### Combo 10: vpvr_dist_p <= -0.07251

Discovery lift 3.93 (winners 3, failed 50). Validation lift 1.97 (descriptive). Verdict: **FAILS (win+20% below ignition baseline)**.

| Metric | Discovery (pre-2023) | Validation (2023-01-01 to 2026-11-27) |
|---|---|---|
| Signals n | 146 | 890 |
| Win +10% (20d) | 21.2% | 43.6% |
| Win +20% (20d) | 6.8% | 20.6% |
| Ret +10d med/mean | -2.7% / -1.3% | -0.4% / 2.5% |
| Ret +20d med/mean | -6.4% / -6.0% | 1.0% / 5.6% |
| Ret +40d med/mean | -9.9% / -7.0% | 1.7% / 10.2% |
| Clean exit median | -4.5% | -2.8% |
| Exit within 10d (stop/Kijun) | 64.4% | 55.3% |
| Censored exits | 0 | 30 |

Top 5 caught (Discovery), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| WAVESAPP | 2 | 154.5% | 55.3% |
| TSPL | 2 | 135.4% | 61.2% |
| ZUMA | 3 | 50.2% | -4.0% |
| PRL | 2 | 42.0% | 3.9% |
| YOUW | 3 | 39.5% | -4.7% |

Named stocks caught (Discovery): PASL=yes (3), SSGC=yes (1), BOP=yes (1), FFC=no

Top 5 caught (Validation), ranked by best close gain within 40 sessions:

| Symbol | Signals | Best gain within 40d | Median clean exit |
|---|---|---|---|
| ZUMA | 4 | 471.2% | -8.1% |
| 786 | 3 | 365.2% | -6.9% |
| CWHC | 3 | 339.2% | -5.9% |
| PASL | 11 | 318.2% | -8.4% |
| QTECH | 1 | 313.5% | -9.4% |

Named stocks caught (Validation): PASL=yes (11), SSGC=yes (6), BOP=yes (3), FFC=yes (2)

## 5. Verdict summary

| Rank | Combination | Verdict |
|---|---|---|
| 1 | turnover_t0_m <= 15.05 AND close_t0 <= 8.872 | SURVIVES |
| 2 | kc_width_p >= 0.09915 AND close_t0 <= 8.872 | SURVIVES |
| 3 | stderr_pct_p >= 0.02743 AND kc_width_p >= 0.09915 AND kc_breakout_t0=1 | FAILS (median +20d <= 0) |
| 4 | rvi_min5_p <= 36.8 AND kst_above_p=1 AND kc_breakout_t0=1 | FAILS (win+20% below ignition baseline) |
| 5 | kc_width_p >= 0.09915 | SURVIVES |
| 6 | turnover_t0_m <= 15.05 | SURVIVES |
| 7 | close_t0 <= 8.872 | SURVIVES |
| 8 | kc_width_p >= 0.09915 AND kst_above_p=1 AND kc_breakout_t0=1 | SURVIVES |
| 9 | turnover_t0_m <= 15.05 AND kst_above_p=1 AND kc_breakout_t0=1 | SURVIVES |
| 10 | vpvr_dist_p <= -0.07251 | FAILS (win+20% below ignition baseline) |

PASL 2026-10-14 matches frozen combos: [2, 5, 7, 10] (its row is evaluated on the same features).

## 6. Method and limits

* Discovery/validation split is by t0 date. Selection (thresholds from the pool's P25/P75, the combination search, the lift ranking and the distinctness filter) reads discovery events only. The frozen list is written to winner_dna_frozen.json before any validation statistic is computed. The freeze is enforced by code order in a single run, not by a second hand-edit after seeing discovery results.
* Pattern detectors other than CUP_WITH_HANDLE, HIGH_TIGHT_FLAG and BROADENING_BOTTOM are approximate rule sets written for this study, not calibrated detectors. Their flags may be noisy.
* Small sample: Tier1 winners are a few dozen PSX names; n >= 30 in discovery is a weak floor.
* Universe survivorship: the symbol list is today's daily_ohlc, so delisted names are absent.
* Win rates use close-to-close bars; PSX circuit breakers and thin liquidity can make fills worse than the close used here.
* A failed validation is reported as a failure. Nothing was re-tuned after seeing 2023+ results.

## ABNORMAL_VOLUME check: Abnormal Volume Surge vs WINNER_DNA population

Run 46542996544 (workflow dispatch, feat/spring-ignition-scanner @ 2f01d3c), read-only, 0 Turso writes. Verdict NO-GO under the gate: no tier A-D reaches n >= 30 with a positive 2023-2026 t+1-Open clean-exit median.


Events: 4288 (population = ignition candidates, Tier-1/Tier-2 winners and failed breakouts, 45-bar cooldown per stream). Pre-2023 = t0 < 2023-01-01; 2023-2026 = t0 >= 2023-01-01. Friction 0.45% round trip subtracted from clean exits.

### 1. Tier outcomes (t0 Close basis, gross)

| Tier | Rule | Period | n | PASL | SSGC | BOP | FFC | +20d>0 | Tier-1 label | +10d med / mean | +20d med / mean | +40d med / mean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | RVOL_20>=5.0 & Vol_ZScore_60>=3.5 | pre-2023 | 125 | yes (2) | yes (3) | no (0) | no (0) | 18.4% | 1.6% | -4.77% / -3.26% | -9.21% / -6.91% | -12.45% / -7.62% |
| A | RVOL_20>=5.0 & Vol_ZScore_60>=3.5 | 2023-2026 | 711 | yes (5) | yes (2) | yes (2) | yes (2) | 42.0% | 6.9% | -2.92% / +0.51% | -3.19% / +2.34% | -2.55% / +5.14% |
| B | RVOL_20>=8.0 & Vol_ZScore_60>=4.0 | pre-2023 | 77 | yes (1) | yes (2) | no (0) | no (0) | 23.4% | 2.6% | -4.77% / -1.35% | -8.47% / -5.52% | -11.90% / -4.43% |
| B | RVOL_20>=8.0 & Vol_ZScore_60>=4.0 | 2023-2026 | 423 | yes (5) | no (0) | no (0) | yes (1) | 41.3% | 7.8% | -2.95% / +1.06% | -3.75% / +3.55% | -2.12% / +7.17% |
| C | RVOL_20>=10.0 & Vacuum_to_Surge_Ratio>=15.0 | pre-2023 | 90 | yes (1) | yes (2) | no (0) | no (0) | 26.7% | 3.3% | -4.55% / -1.30% | -8.01% / -4.78% | -11.09% / -3.43% |
| C | RVOL_20>=10.0 & Vacuum_to_Surge_Ratio>=15.0 | 2023-2026 | 489 | yes (7) | no (0) | no (0) | yes (1) | 45.1% | 10.0% | -2.65% / +3.69% | -2.39% / +7.34% | +0.17% / +11.53% |
| D | RVOL_20>=5.0 & Close*Volume>=20M PKR | pre-2023 | 114 | no (0) | yes (3) | no (0) | no (0) | 20.2% | 0.0% | -4.09% / -3.20% | -8.43% / -6.92% | -8.75% / -7.32% |
| D | RVOL_20>=5.0 & Close*Volume>=20M PKR | 2023-2026 | 765 | yes (7) | yes (3) | yes (3) | yes (2) | 41.9% | 4.6% | -2.05% / +0.59% | -2.52% / +1.90% | -1.91% / +3.57% |
| ALL | no filter (population baseline) | pre-2023 | 738 | yes (4) | yes (6) | yes (6) | yes (5) | 24.7% | 0.5% | -3.18% / -2.19% | -6.97% / -5.91% | -9.03% / -6.88% |
| ALL | no filter (population baseline) | 2023-2026 | 3550 | yes (16) | yes (22) | yes (19) | yes (19) | 47.3% | 5.7% | -1.15% / +1.71% | -0.80% / +4.35% | +0.07% / +8.09% |

### 2. Clean exits after 0.45% friction (both entries)

| Tier | Period | n | t0 Close: n | t0 med | t0 mean | t+1 Open: fillable | locked skipped | no t+1 bar | t+1 Open med | t+1 Open mean |
|---|---|---|---|---|---|---|---|---|---|---|
| A | pre-2023 | 125 | 125 | -6.18% | -2.21% | 125 | 0 | 0 | -6.32% | -2.59% |
| A | 2023-2026 | 711 | 710 | -5.11% | +0.82% | 699 | 11 | 1 | -6.47% | -1.04% |
| B | pre-2023 | 77 | 77 | -5.94% | -0.12% | 77 | 0 | 0 | -6.15% | -0.40% |
| B | 2023-2026 | 423 | 422 | -5.25% | +0.78% | 413 | 9 | 1 | -6.61% | -1.47% |
| C | pre-2023 | 90 | 90 | -5.84% | +0.10% | 89 | 1 | 0 | -6.07% | -0.85% |
| C | 2023-2026 | 489 | 488 | -5.01% | +5.47% | 480 | 8 | 1 | -6.60% | +2.68% |
| D | pre-2023 | 114 | 114 | -5.08% | -2.62% | 114 | 0 | 0 | -5.82% | -3.18% |
| D | 2023-2026 | 765 | 764 | -4.16% | +1.11% | 757 | 7 | 1 | -5.13% | -0.78% |
| ALL | pre-2023 | 738 | 738 | -5.19% | -3.33% | 737 | 1 | 0 | -5.23% | -3.37% |
| ALL | 2023-2026 | 3550 | 3548 | -3.98% | +2.98% | 3513 | 35 | 2 | -4.62% | +1.60% |

### 3. Decision gate

Rule: a tier passes if 2023-2026 n >= 30 AND the t+1-Open clean-exit median (net of friction) > 0.
Passing tiers: none.
VERDICT: NO-GO

PASL 2026-10-14: RVOL_20=40.54, Vol_ZScore_60=11.78, Vacuum_to_Surge=301.87, turnover=108.9M PKR; is_t1=True, is_fail=False.

## 2025-2026 regime-isolated results

Source: workflow run 46545014715 (audit REGIME_2025_2026, read-only, success). Signals = ignition-scanner stream (is_ign), t0 in [2025-01-01, 2026-11-30], total 1511. Friction 0.45% round trip on every return. Swing = High >= +10% vs entry within 20 sessions. Win = clean-exit net > 0. Fail10 = share with net +10d return <= 0. t+1 Open excludes locked t+1 bars. Clean exit = first close below 1D Kijun-26 or -8% stop, within 40 sessions.

| Bucket | Entry | Period | n | Win | Swing20 | +10d med / mean | +20d med / mean | +40d med / mean | Clean exit med / mean | Fail10 |
|---|---|---|---|---|---|---|---|---|---|---|
| ALL | t0 | 2025 | 814 | 36.2% | 59.8% | -0.32% / +3.45% | +1.93% / +8.45% | +3.62% / +11.62% | -2.70% / +5.59% | 50.9% |
| ALL | t0 | 2026 | 697 | 29.5% | 48.3% | -0.67% / +1.77% | -1.54% / +2.72% | -2.57% / +2.42% | -3.23% / +0.44% | 54.4% |
| ALL | t0 | 2025-2026 | 1511 | 33.1% | 55.1% | -0.60% / +2.70% | +0.25% / +6.09% | +0.95% / +8.00% | -3.04% / +3.22% | 52.5% |
| ALL | t1 | 2025 | 802 | 32.9% | 54.9% | -0.32% / +2.27% | +0.85% / +6.64% | +1.84% / +9.65% | -3.61% / +3.35% | 51.7% |
| ALL | t1 | 2026 | 687 | 25.6% | 46.7% | -1.39% / +0.60% | -2.64% / +1.67% | -2.89% / +0.95% | -3.85% / -0.87% | 56.1% |
| ALL | t1 | 2025-2026 | 1489 | 29.6% | 51.5% | -0.83% / +1.52% | -0.67% / +4.58% | -0.05% / +6.23% | -3.74% / +1.41% | 53.7% |
| TL | t0 | 2025 | 541 | 34.9% | 54.0% | -0.33% / +2.20% | +1.43% / +5.66% | +2.33% / +7.76% | -2.62% / +3.53% | 51.0% |
| TL | t0 | 2026 | 467 | 27.1% | 41.3% | -0.95% / +0.98% | -2.16% / +1.01% | -3.99% / -1.33% | -3.20% / -0.16% | 54.7% |
| TL | t0 | 2025-2026 | 1008 | 31.3% | 48.8% | -0.67% / +1.65% | -0.45% / +3.74% | -0.36% / +4.18% | -2.97% / +1.82% | 52.7% |
| TL | t1 | 2025 | 541 | 31.6% | 49.9% | -0.66% / +1.39% | +0.27% / +4.52% | +1.44% / +6.67% | -3.55% / +2.21% | 53.0% |
| TL | t1 | 2026 | 465 | 24.7% | 41.8% | -1.20% / +0.35% | -3.24% / -0.12% | -4.91% / -2.36% | -3.55% / -0.86% | 55.0% |
| TL | t1 | 2025-2026 | 1006 | 28.4% | 46.6% | -0.93% / +0.92% | -1.27% / +2.61% | -1.08% / +3.12% | -3.55% / +0.79% | 53.9% |
| AV | t0 | 2025 | 168 | 32.1% | 60.7% | -1.88% / +3.18% | +0.46% / +6.80% | +4.42% / +13.34% | -4.34% / +4.49% | 57.1% |
| AV | t0 | 2026 | 120 | 26.9% | 48.4% | -2.14% / +1.31% | -4.83% / +1.69% | -5.21% / -2.26% | -3.96% / +0.28% | 60.9% |
| AV | t0 | 2025-2026 | 288 | 30.0% | 56.3% | -1.97% / +2.44% | -1.53% / +4.98% | +0.46% / +8.10% | -4.11% / +2.74% | 58.6% |
| AV | t1 | 2025 | 166 | 28.3% | 52.4% | -2.20% / +1.56% | -1.25% / +4.70% | +2.79% / +10.96% | -5.60% / +1.89% | 59.0% |
| AV | t1 | 2026 | 115 | 20.0% | 40.4% | -3.00% / -0.60% | -6.01% / +0.06% | -8.51% / -5.53% | -4.88% / -1.44% | 64.7% |
| AV | t1 | 2025-2026 | 281 | 24.9% | 48.2% | -2.44% / +0.73% | -2.78% / +3.08% | -1.64% / +5.64% | -5.26% / +0.53% | 61.2% |

Top 10 winners caught in 2025-2026 (ranked by best 40-session High vs t0 Close): FTMM 2025-06-13, OML 2026-06-18, 786 2026-02-11, CWHC 2026-03-31, TSBL 2025-10-27, QUICE 2025-12-08, TRSM 2025-07-21, PACE 2025-08-26, FTSM 2025-12-15, CHBL 2025-06-27. PASL, SSGC, BOP and FFC do not appear in the top 10.

Gate: no bucket passes (combined n >= 30 on both entries AND positive clean-exit median on both entries). Sub-rule to port: none. The 2025-2026 result is negative-median on the clean exit in every bucket and both entries; the mean is carried by a small number of large winners.
