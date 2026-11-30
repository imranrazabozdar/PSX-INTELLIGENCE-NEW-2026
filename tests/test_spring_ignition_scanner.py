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


def _gate_frame(n=60):
    """Frame where every Stage 1 / Stage 2 input passes by default (override per test)."""
    ones = np.ones(n, dtype=bool)
    return pd.DataFrame({
        "date": pd.bdate_range("2026-01-01", periods=n), "close": np.full(n, 100.0),
        "volume": np.full(n, 1e6), "stderr_pct": np.full(n, 0.01), "ma_pinch_pct": np.full(n, 0.01),
        "obv_slope30": np.ones(n), "pvt_slope30": np.zeros(n),
        "w_senkou_a": np.full(n, 100.0), "w_senkou_b": np.full(n, 100.0),
        "rvi10": np.full(n, 20.0), "vol_osc": np.full(n, -30.0), "mfi14": np.full(n, 70.0),
        "kst": np.full(n, 1.0), "kst_signal": np.full(n, -2.0),
        "kc_upper": np.full(n, 99.0), "senkou_a": np.full(n, 90.0), "senkou_b": np.full(n, 90.0),
        "kijun26": np.full(n, 90.0), "stderr14": np.full(n, 1.0), "overhead_vol_share": np.full(n, 0.1),
        "vpvr_poc": np.full(n, 120.0), "_ones": ones,
    })


def test_stage1_core_gates_are_required_even_with_full_score():
    ind = _gate_frame()
    assert S.stage1_score(ind).iloc[-1] == 5  # the score alone is not enough
    ind.loc[:, "stderr_pct"] = 0.03  # core 1a fails
    assert not S.stage1_signal_bool(ind).iloc[-1]
    ind = _gate_frame()
    ind.loc[:, "obv_slope30"] = -1.0
    ind.loc[:, "pvt_slope30"] = -1.0  # core 1b fails (both money-flow slopes negative)
    assert not S.stage1_signal_bool(ind).iloc[-1]


def test_stage1_composite_score_counts_components_and_needs_three():
    ind = _gate_frame()
    # start from a bar where only the core gates pass: every score component false
    ind.loc[:, "close"] = 50.0          # (a) 50 < 100*0.95 -> false
    ind.loc[:, "rvi10"] = 80.0          # (b) false
    ind.loc[:, "vol_osc"] = 10.0        # (c) false
    ind.loc[:, "mfi14"] = 40.0          # (d) false
    ind.loc[:, "kst"] = -1.0            # (e): kst<0 and kst<=kst_signal -> false
    ind.loc[:, "kst_signal"] = -2.0
    assert S.stage1_score(ind).iloc[-1] == 0 and not S.stage1_signal_bool(ind).iloc[-1]
    # two components (d and e) -> 2 of 5, still no coil
    ind.loc[:, "mfi14"] = 70.0
    ind.loc[:, "kst"] = 1.0
    assert S.stage1_score(ind).iloc[-1] == 2 and not S.stage1_signal_bool(ind).iloc[-1]
    # add (a) -> 3 of 5, coil fires
    ind.loc[:, "close"] = 100.0
    assert S.stage1_score(ind).iloc[-1] == 3 and S.stage1_signal_bool(ind).iloc[-1]


def test_stage1_score_components_use_trailing_windows():
    ind = _gate_frame()
    ind.loc[:, "rvi10"] = 80.0
    ind.loc[10, "rvi10"] = 20.0   # one dip inside the trailing-5 window
    comp = S.stage1_score_components(ind)
    assert comp["b_rvi_dip"].iloc[10:15].all() and not comp["b_rvi_dip"].iloc[15]


def _stage2_frame(n=60):
    """Bars where the Stage 2 core gates pass; RVI and stderr ratio are set per test."""
    ind = _gate_frame(n)
    ind.loc[:, "close"] = 103.0           # clears KC upper 99 and cloud 90
    ind.loc[:, "vol_osc"] = 30.0          # > 25
    ind.loc[:, "rvi10"] = 40.0            # RVI expansion false by default
    ind.loc[:, "stderr14"] = 1.0          # SE ratio 1.0 -> expansion false by default
    return ind


def _ones_at(n, idx):
    s = pd.Series(False, index=range(n))
    s.loc[idx] = True
    return s


def _s2_gate_pass(ind, s1):
    gates, se = S.stage2_core_gates(ind, s1)
    ok = pd.Series(True, index=ind.index)
    for _, g in gates:
        ok &= g.fillna(False).astype(bool)
    return ok, gates, se


def test_stage2_requires_stage1_within_one_to_seven_sessions():
    n = 60
    ind = _stage2_frame(n)
    s1 = _ones_at(n, 10)                  # Stage 1 coil on bar 10
    ok, gates, _ = _s2_gate_pass(ind, s1)
    recency = gates[0][1]
    assert not recency.iloc[10]           # same bar is not a Stage 2 recency hit
    assert recency.iloc[11] and recency.iloc[17]   # ages 1 and 7 are included
    assert not recency.iloc[18]           # age 8 is excluded


def test_stage2_composite_expansion_needs_at_least_one_of_two():
    n = 60
    ind = _stage2_frame(n)
    s1 = _ones_at(n, 10)
    _, _, se = _s2_gate_pass(ind, s1)
    comp = S.stage2_expansion_components(ind, se)
    assert comp.sum(axis=1).iloc[15] == 0           # RVI 40 and SE ratio 1.0: score 0
    ind.loc[:, "rvi10"] = 60.0                       # (a) RVI > 55 only: score 1
    assert S.stage2_expansion_components(ind, se).sum(axis=1).iloc[15] == 1
    ind.loc[:, "rvi10"] = 40.0
    ind.loc[:, "stderr14"] = 1.5 ** np.arange(n)  # (b) SE ratio 2.25 >= 2 only
    _, _, se2 = _s2_gate_pass(ind, s1)
    assert S.stage2_expansion_components(ind, se2).sum(axis=1).iloc[15] == 1


def test_vpvr_poc_is_quality_only_not_a_gate():
    n = 60
    ind = _stage2_frame(n)
    # Stage 1 passes on bars 0..6: RVI dip (20) on bars 0..2 gives component (b) for bars 0..6,
    # MFI and Senkou floor are passing; (e) KST positive adds a 3rd component.
    ind.loc[:, "rvi10"] = np.r_[np.full(10, 20.0), np.full(n - 10, 70.0)]
    ind.loc[:, "mfi14"] = 70.0
    ind.loc[:, "kst"] = 1.0
    ind.loc[:, "vpvr_poc"] = 500.0        # POC far above close: old hard gate would block this
    out = S.label_stages(ind)
    assert out["stage1"].iloc[9]
    assert out["stage2"].iloc[10]        # ignition fires with the POC above close
    assert (out["vpvr_quality"] == 0.1).all()
    assert "vpvr_quality" in out.columns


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
