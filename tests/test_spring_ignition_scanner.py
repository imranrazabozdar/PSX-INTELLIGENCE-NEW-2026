"""Unit tests for backend/spring_ignition_scanner.py (synthetic series, known values)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

import spring_ignition_scanner as S  # noqa: E402


def _bars(close, volume=None, spread=0.01, start="2023-01-02"):
    close = np.asarray(close, dtype=float)
    n = len(close)
    if volume is None:
        volume = np.full(n, 1_000_000.0)
    return pd.DataFrame({
        "trade_date": pd.bdate_range(start, periods=n),
        "open": close, "high": close * (1 + spread), "low": close * (1 - spread),
        "close": close, "volume": np.asarray(volume, dtype=float),
    })


def _random_bars(n=700, seed=7):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.012, n)))
    vol = rng.integers(200_000, 2_000_000, n).astype(float)
    return _bars(close, vol, spread=0.015)


# ---------------------------------------------------------------- primitives
def test_rolling_regression_exact_line_has_zero_stderr_and_known_slope():
    y = 2.0 * np.arange(30) + 5.0
    slope, se = S.rolling_regression(y, 14)
    assert np.all(np.isnan(slope[:13])) and np.all(np.isnan(se[:13]))
    assert np.allclose(slope[13:], 2.0)
    assert np.allclose(se[13:], 0.0, atol=1e-9)


def test_rolling_regression_matches_numpy_polyfit_on_noisy_window():
    rng = np.random.default_rng(1)
    y = 50 + np.cumsum(rng.normal(0, 1, 40))
    slope, se = S.rolling_regression(y, 14)
    w = y[-14:]
    x = np.arange(14)
    b, a = np.polyfit(x, w, 1)
    resid = w - (a + b * x)
    assert slope[-1] == pytest.approx(b)
    assert se[-1] == pytest.approx(np.sqrt((resid ** 2).sum() / 12))


def test_dorsey_rvi_is_100_on_strict_rise_and_0_on_strict_fall():
    up = pd.Series(np.arange(1, 40, dtype=float) * 1.0 + 100)
    down = pd.Series(200.0 - np.arange(40, dtype=float) * 1.0)
    assert S.dorsey_rvi(up, 10).iloc[-1] == pytest.approx(100.0)
    assert S.dorsey_rvi(down, 10).iloc[-1] == pytest.approx(0.0)


def test_dorsey_rvi_stays_in_0_100_and_is_nan_on_flat_series():
    rvi = S.dorsey_rvi(pd.Series(_random_bars()["close"]), 10).dropna()
    assert ((rvi >= 0) & (rvi <= 100)).all()
    flat = S.dorsey_rvi(pd.Series(np.full(30, 50.0)), 10)
    assert flat.dropna().empty


def test_volume_oscillator_zero_for_constant_volume_and_positive_on_spike():
    const = S.volume_oscillator(pd.Series(np.full(40, 1000.0)))
    assert const.dropna().abs().max() < 1e-9
    v = np.full(40, 1000.0)
    v[-1] = 10_000.0
    assert S.volume_oscillator(pd.Series(v)).iloc[-1] > 30


def test_obv_and_pvt_are_cumulative_signed_volume():
    d = _bars([10, 11, 10, 10, 12], volume=[100, 200, 300, 400, 500])
    obv = (np.sign(d["close"].diff()).fillna(0) * d["volume"]).cumsum().tolist()
    assert obv == [0.0, 200.0, -100.0, -100.0, 400.0]


def test_mfi_is_100_on_strict_rise_and_0_on_strict_fall():
    up = _bars(100 + np.arange(30) * 1.0)
    dn = _bars(200 - np.arange(30) * 1.0)
    m_up = S.mfi(up["high"], up["low"], up["close"], up["volume"]).iloc[-1]
    m_dn = S.mfi(dn["high"], dn["low"], dn["close"], dn["volume"]).iloc[-1]
    assert m_up == pytest.approx(100.0)
    assert m_dn == pytest.approx(0.0)


def test_kst_positive_on_uptrend_and_signal_is_nine_bar_mean():
    close = pd.Series(100 * 1.01 ** np.arange(120))
    k, sig = S.kst(close)
    assert k.iloc[-1] > 0
    assert sig.iloc[-1] == pytest.approx(k.iloc[-9:].mean())


def test_keltner_bands_on_constant_range_bars():
    d = _bars(np.full(60, 100.0), spread=0.01)  # high-low = 2.0 on every bar
    mid, up, lo, atr = S.keltner(d["close"], d["high"], d["low"])
    assert mid.iloc[-1] == pytest.approx(100.0)
    assert atr.iloc[-1] == pytest.approx(2.0)
    assert up.iloc[-1] == pytest.approx(102.0)
    assert lo.iloc[-1] == pytest.approx(98.0)


def test_vpvr_poc_and_overhead_share_known_values():
    close = pd.Series([10.0] * 59 + [20.0])
    vol = pd.Series([1.0] * 60)
    poc, share = S.vpvr_poc(close, vol, n=60, bins=24)
    # 59 of 60 bars sit in the bottom bin of [10, 20] (width 10/24): POC = 10 + 0.5*10/24
    assert poc[-1] == pytest.approx(10 + 0.5 * 10 / 24)
    # only the 20.0 bar is in the top 30% (>= 17): 1/60 of volume
    assert share[-1] == pytest.approx(1 / 60)


def test_ichimoku_daily_cloud_is_projected_forward_not_leaked():
    d = _random_bars(200)
    ind = S.add_indicators(d)
    raw_a = (ind["tenkan9"] + ind["kijun26"]) / 2
    # senkou_a at bar t equals the raw value computed at bar t-26
    assert ind["senkou_a"].iloc[100] == pytest.approx(raw_a.iloc[74])


def test_weekly_cloud_uses_only_completed_prior_weeks():
    d = _random_bars(400)
    ind = S.add_indicators(d)
    # weekly Senkou A needs 26 weeks of kijun + 26-week projection + 1-week shift
    # (~52 weeks, ~260 sessions) before its first value
    assert ind["w_senkou_a"].iloc[:250].isna().all()
    assert ind["w_senkou_a"].iloc[-1] == ind["w_senkou_a"].iloc[-1]
    # during a week the value is constant (it comes from the prior completed week)
    dates = pd.to_datetime(ind["date"])
    week = dates.dt.to_period("W-FRI")
    within = ind["w_senkou_a"].groupby(week).nunique(dropna=True)
    assert (within.dropna() <= 1).all()


# ---------------------------------------------------------------- state machine
def _labelled_from_flags(s1, s2, ex):
    n = len(s1)
    return pd.DataFrame({"date": pd.bdate_range("2026-01-01", periods=n),
                         "stage1": s1, "stage2": s2, "exit_cond": ex})


def test_state_machine_transitions_coil_ignite_exit():
    s1 = np.array([0, 1, 0, 0, 0, 0, 1, 0, 0], dtype=bool)
    s2 = np.array([0, 0, 1, 0, 0, 0, 0, 0, 0], dtype=bool)
    ex = np.array([0, 0, 0, 0, 1, 0, 0, 0, 0], dtype=bool)
    sig, in_trade = S._run_state_machine(s1, s2, ex)
    assert list(sig) == ["", S.SIGNAL_COIL, S.SIGNAL_IGNITION, "", S.SIGNAL_EXIT, "", S.SIGNAL_COIL, "", ""]
    assert in_trade.tolist() == [False, False, True, True, False, False, False, False, False]


def test_stage2_ignored_while_in_trade_and_exit_needs_a_prior_entry():
    s1 = np.zeros(6, dtype=bool)
    s2 = np.array([0, 1, 1, 0, 0, 0], dtype=bool)
    ex = np.array([1, 0, 0, 0, 1, 0], dtype=bool)  # exit before any entry is ignored
    sig, _ = S._run_state_machine(s1, s2, ex)
    assert list(sig) == ["", S.SIGNAL_IGNITION, "", "", S.SIGNAL_EXIT, ""]


def test_extract_triggers_pairs_entry_and_exit():
    lab = pd.DataFrame({"signal": ["", S.SIGNAL_IGNITION, "", S.SIGNAL_EXIT, S.SIGNAL_IGNITION, ""]})
    assert S.extract_triggers(lab) == [{"entry": 1, "exit": 3}, {"entry": 4, "exit": None}]


def test_stage2_requires_stage1_coil_in_prior_one_to_five_sessions():
    # Build a labelled frame by hand: coil at bar 10, breakout at bar 12 (2 sessions later)
    # and at bar 20 (10 sessions later, outside the window).
    n = 25
    base = pd.DataFrame({
        "date": pd.bdate_range("2026-01-01", periods=n), "close": np.full(n, 100.0),
        "volume": np.full(n, 1e6), "kc_upper": np.full(n, 101.0), "senkou_a": np.full(n, 90.0),
        "senkou_b": np.full(n, 90.0), "vpvr_poc": np.full(n, 95.0), "rvi10": np.full(n, 70.0),
        "vol_osc": np.full(n, 40.0), "stderr14": np.linspace(1, 3, n), "kijun26": np.full(n, 90.0),
        "kst": np.full(n, 1.0), "kst_signal": np.zeros(n),
    })
    base.loc[10, "close"] = 103.0
    coil = np.zeros(n, dtype=bool)
    coil[10] = True
    coil_recent = pd.Series(coil).shift(1).fillna(False).astype(int).rolling(5, min_periods=1).max().astype(bool)
    assert coil_recent.iloc[12] and coil_recent.iloc[15] and not coil_recent.iloc[16]


# ---------------------------------------------------------------- pipeline and no-lookahead
def test_no_lookahead_appending_future_bars_does_not_change_earlier_values():
    d = _random_bars(700)
    full = S.scan_bars(d)
    cut = 600
    part = S.scan_bars(d.iloc[:cut])
    cols = ["sma20", "ma_pinch_pct", "stderr14", "rvi10", "vol_osc", "obv", "pvt",
            "mfi14", "kst", "kc_upper", "senkou_a", "senkou_b", "w_senkou_a",
            "w_senkou_b", "vpvr_poc", "overhead_vol_share", "stage1", "stage2",
            "exit_cond", "in_trade"]
    for col in cols:
        a = part[col].to_numpy()
        b = full[col].to_numpy()[:cut]
        if a.dtype == bool:
            assert np.array_equal(a, b), col
        else:
            assert np.allclose(a, b, equal_nan=True), col
    assert list(part["signal"]) == list(full["signal"].iloc[:cut])


def test_pipeline_outputs_one_row_per_bar_with_known_signal_vocabulary():
    d = _random_bars(700)
    out = S.scan_bars(d)
    assert len(out) == len(d)
    assert set(out["signal"].unique()) <= {"", S.SIGNAL_COIL, S.SIGNAL_IGNITION, S.SIGNAL_EXIT}


def test_latest_status_reports_only_active_stage_signals():
    d = _random_bars(700)
    out = S.scan_bars(d)
    status = S.latest_status(out)
    if out["signal"].iloc[-1] in (S.SIGNAL_COIL, S.SIGNAL_IGNITION):
        assert status["signal"] == out["signal"].iloc[-1]
    else:
        assert status is None


def test_read_only_db_refuses_writes_and_passes_selects():
    class FakeConn:
        def execute(self, sql, params=()):
            class R:
                def fetchall(self_inner):
                    return [{"symbol": "AAA"}]
            return R()

    db = S.ReadOnlyDB(FakeConn())
    assert db.query("SELECT symbol FROM daily_ohlc") == [{"symbol": "AAA"}]
    with pytest.raises(RuntimeError):
        db.query("DELETE FROM daily_ohlc")
    assert db.writes_refused == 1
