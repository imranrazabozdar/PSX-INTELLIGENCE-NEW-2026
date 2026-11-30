## Spring Ignition scanner v2: core gates + composite scores (status: code done, backtest pending)

### What changed
- `backend/spring_ignition_scanner.py`: Stage 1 = 2 core gates + composite coil score >= 3 of 5; Stage 2 = 1-7 session coil recency + 2 core gates + composite expansion score >= 1 of 2. VPVR POC is now the `vpvr_quality` column, not a gate. Indicators unchanged. Stage 3 unchanged.
- `tests/test_spring_ignition_scanner.py`: no-lookahead and indicator tests kept; new tests for core-gate requirements, composite score counting, trailing windows, the 1-7 session recency window, expansion scoring, and VPVR as quality-only (25 passing).
- `analysis/spring_funnel.py` (new): cumulative Stage 1/2 attrition over all symbols, total and by year, using the scanner's own gate lists. Audit mode `SPRING_FUNNEL`.
- `analysis/spring_diag.py` (new): PASL day-by-day table 2026-09-25..2026-11-30 with every indicator and True/False per condition. Audit mode `SPRING_DIAG`.
- `.github/workflows/multiyear_backtest.yml`: the two new gated modes (same read path and secrets as `SPRING_BACKTEST`).
- `streamlit_app.py`: Spring rules text updated to v2 (no logic change).
- `docs/spring_ignition_backtest.md`: old vs new rules, PASL data-path finding, and explicit "pending" cells.

### Threshold policy
Thresholds were chosen on the cross-sectional distribution of the 228-symbol universe, not tuned until PASL fires. PASL is one example, not the training set. Judge out-of-sample by trigger counts, hit rates, failure rates and by-year splits across the universe.

### Not yet done (this PR body is not a results claim)
- The v2 `SPRING_FUNNEL`, `SPRING_DIAG` and `SPRING_BACKTEST` runs have not been dispatched. The session's `gh` CLI was not authenticated. The funnel, PASL table, stage counts, win rate, return medians/means, failure rate, top winners and PASL calibration are all pending. The docs say so.
- Baseline (v1, earlier run): 0 Stage 1 signals, 0 Stage 2 triggers across 228 symbols. PASL calibration dates not reproduced.

### PASL data path
PASL is in `stocks.universe` and the watchlist. The exclusion list is empty. No symbol-variant mapping. Readable through the Turso path (prior run logged 106 sessions Jul-Nov 2026). The local `psx_v2.db` has no `daily_ohlc`.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
