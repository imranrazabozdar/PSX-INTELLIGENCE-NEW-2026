## WINNER_DNA: bottom-up PSX multibagger event study (run 46541702202, success)

### What changed in this pass
- `analysis/psx_winner_events.py` (new, read-only): Tier 1 (+80%/45 sessions) and Tier 2 (+50%/30 sessions) winners, failed-breakout controls, 45-bar cooldown, 12 causal pattern flags, indicator features reused from `backend/spring_ignition_scanner.py`, `fire_engine/phase_d_badges._rsi` and `pattern_scanner/bulkowski_detector.py`. Discovery search on pre-2023 events only; the top 10 combinations are frozen before validation on 2023-01-01 to 2026-11-27.
- `docs/psx_multibagger_anatomy.md` (new): pattern frequency and lift, PASL comparison, the 10 frozen combinations with discovery and validation side by side, method and limits.
- `.github/workflows/multiyear_backtest.yml`: audit mode `WINNER_DNA` (only its step runs for it).
- `.gitignore`: `*.parquet` added (`out/` was already ignored).
- Spring Ignition scanner files are unchanged in this pass.

### Result (honest read)
- Pre-2023 has only 4 Tier 1 winners; 2023-2026 has 202. Discovery lifts rest on 4 events.
- 7 of 10 frozen combinations pass the pre-declared validation rule; 3 fail (combos 3, 4, 10).
- No combination has a positive median clean-exit return in either period (validation medians -2.8% to -6.4%). Validation means are positive, carried by a few large winners.
- Survivors are mostly low-price, low-turnover and wide-Keltner profiles that coincided with the 2023-26 rally. This is not a tradable signal.
- PASL 2026-10-14 was an ignition candidate and matched frozen combos 2, 5, 7 and 10.
- Turso: 239 statements, all SELECT, 0 rows written.

---

## Spring Ignition scanner v2: core gates + composite scores (status: backtest run, PASL calibration not reproduced)

### What changed
- `backend/spring_ignition_scanner.py`: Stage 1 = 2 core gates + composite coil score >= 3 of 5; Stage 2 = 1-7 session coil recency + 2 core gates + composite expansion score >= 1 of 2. VPVR POC is now the `vpvr_quality` column, not a gate. Indicators unchanged. Stage 3 unchanged.
- `tests/test_spring_ignition_scanner.py`: no-lookahead and indicator tests kept; new tests for core-gate requirements, composite score counting, trailing windows, the 1-7 session recency window, expansion scoring, and VPVR as quality-only.
- `analysis/spring_funnel.py` (new): cumulative Stage 1/2 attrition over all symbols, total and by year. Audit mode `SPRING_FUNNEL`.
- `analysis/spring_diag.py` (new): PASL day-by-day table 2026-09-25..2026-11-30. Audit mode `SPRING_DIAG`.
- `.github/workflows/multiyear_backtest.yml`: the two new gated modes (same read path and secrets as `SPRING_BACKTEST`).
- `streamlit_app.py`: Spring rules text updated to v2 (no logic change).
- `docs/spring_ignition_backtest.md`: old vs new rules, funnel, PASL diagnostic, calibration result and backtest numbers.

### Results (runs on 8ab0906, all read-only, 0 Turso rows written)
- SPRING_DIAG run 46539141902: success.
- SPRING_FUNNEL run 46539259740: success. 253,536 stock-days. Stage 1 gates leave 26,149 stock-days; S2 recency leaves 22,943; S2 core gates leave 418 after expansion.
- SPRING_BACKTEST run 46539462068: success. 791 Stage 2 triggers (764 exited by Stage 3, 27 open). Win rate 39.3%. Median max return +3.93% at +10d, +7.11% at +20d, +10.82% at +40d, +7.00% to Stage 3 exit. 10-day spring-low failure rate 10.4%.
- By year (realized): 2022 win 22%, 2023 53%, 2024 47%, 2025 46%, 2026 21%. The median realized return is negative and the mean is positive, carried by a few large winners.

### PASL calibration: not reproduced
- Stage 2 expected ~2026-10-14: not found. The date passes the S2 core gates but fails recency, because S1 never fires for PASL in the window (1a stderr < 0.020 holds only 2026-10-06..13, when the score is 1-2).
- Stage 3 expected 2026-11-24..11-30: not found.
- Reported as-is. Thresholds were not loosened after seeing it.

### Threshold policy
Thresholds were chosen on the cross-sectional distribution of the 228-symbol universe, not tuned until PASL fires. PASL is one example, not the training set. Judge out-of-sample by trigger counts, hit rates, failure rates and by-year splits across the universe.

### Baseline (v1, earlier run)
0 Stage 1 signals, 0 Stage 2 triggers across 228 symbols.

### PASL data path
PASL is in `stocks.universe` and the watchlist. The exclusion list is empty. No symbol-variant mapping. Read through the Turso path. The local `psx_v2.db` has no `daily_ohlc`.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
