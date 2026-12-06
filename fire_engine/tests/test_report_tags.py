"""Tests for fire_engine/report_tags.py (display-only tags; synthetic data)."""
import math
from fire_engine import report_tags as rt


def flat_then(last, n=300, level=100.0):
    return [level] * (n - 1) + [last]


def test_one_year_high_at_and_below():
    assert rt.one_year_high_tag(flat_then(99.0)) == "✅ At 1Y high"      # 1% below -> within 3%
    assert rt.one_year_high_tag(flat_then(101.0)) == "✅ At 1Y high"     # above
    assert rt.one_year_high_tag(flat_then(90.0)) == "❌ 10% below"
    assert rt.one_year_high_tag([100.0] * 100) == "n/a"                 # < 250 sessions


def test_one_year_high_uses_last_250_only():
    c = [200.0] * 10 + [100.0] * 260                                    # old high is outside the window
    assert rt.one_year_high_tag(c) == "✅ At 1Y high"


def test_base_low_and_crash():
    # peak 100, crash to 50, then a 60-day base between 50 and 60 -> 50% crash
    c = [100.0] * 150 + [80.0, 70.0, 60.0] + [50.0 + (i % 10) for i in range(97)]
    assert rt.base_low(c) == 50.0
    assert rt.prior_crash_tag(c) == "⚠️ 50% crash"
    # shallow: peak 100, base 75-85 -> 25%
    c2 = [100.0] * 150 + [75.0 + (i % 10) for i in range(100)]
    assert rt.prior_crash_tag(c2) == "— 25%"


def test_crash_threshold_38_inclusive():
    c = [100.0] * 150 + [62.0] * 100
    assert rt.prior_crash_tag(c) == "⚠️ 38% crash"


def test_no_base_is_na():
    c = [10 * 1.02 ** i for i in range(260)]                            # 2%/day trend: no 40-day stretch within 35%
    assert rt.base_low(c) is None and rt.prior_crash_tag(c) == "n/a"


def test_kse_trend():
    assert rt.kse_trend_tag([float(i) for i in range(1, 260)]) == "📈 Up"
    assert rt.kse_trend_tag([float(300 - i) for i in range(260)]) == "📉 Down"
    assert rt.kse_trend_tag([1.0] * 50) == "n/a"


def test_bad_data_never_raises():
    bad = [None, "x", float("nan"), -5, 0] * 100
    assert rt.one_year_high_tag(bad) == "n/a" and rt.prior_crash_tag(bad) == "n/a" and rt.kse_trend_tag(bad) == "n/a"
    assert rt.one_year_high_tag(None) == "n/a"
    t = rt.tags_for({"A": flat_then(99.0), "B": None}, None)
    assert t["A"]["high_1y"] == "✅ At 1Y high" and t["A"]["kse_trend"] == "n/a" and t["B"]["prior_crash"] == "n/a"


def test_fetch_kse_offline_returns_empty(monkeypatch):
    monkeypatch.delenv("SUPPORT_SETUPS_NETWORK", raising=False)
    assert rt.fetch_kse_closes("2026-12-04") == []


def test_green_row_only_when_all_three_tags_confirm():
    import importlib.util, os
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sp = importlib.util.spec_from_file_location("rpt_tags_t", os.path.join(root, "analysis", "daily_report_pdf.py"))
    rpt = importlib.util.module_from_spec(sp); sp.loader.exec_module(rpt)
    cols = ["Symbol", "Signal", "1Y High", "Prior Crash", "KSE Trend"]
    ok = {"Signal": "READY", "1Y High": "✅ At 1Y high", "Prior Crash": "— 20%", "KSE Trend": "📈 Up"}
    rows = [ok, dict(ok, **{"Prior Crash": "⚠️ 40% crash"}), dict(ok, **{"KSE Trend": "📉 Down"}),
            dict(ok, **{"1Y High": "❌ 10% below"}), dict(ok, **{"Prior Crash": "n/a"})]
    t = rpt._row_tints(cols, rows)
    assert t[0] == rpt.GREEN_CONFIRM_HEX and all(x != rpt.GREEN_CONFIRM_HEX for x in t[1:])


def test_adjusted_closes_bonus_applied_only_when_gap_shows_drop():
    bars = [("2026-01-0%d" % i, 100.0, 100.0) for i in range(1, 6)] + [("2026-01-06", 50.0, 50.0), ("2026-01-07", 51.0, 51.0)]
    m = [{"ex_date": "2026-01-06", "bonus": 100, "right": None}]
    a = rt.adjusted_closes(bars, m)
    assert a[:5] == [50.0] * 5 and a[5:] == [50.0, 51.0]            # 100% bonus, unadjusted drop -> back-adjusted
    pre_adj = [(d, 50.0, 50.0) for d, _, _ in bars[:5]] + bars[5:]  # feed already adjusted: no gap -> unchanged
    assert rt.adjusted_closes(pre_adj, m) == [50.0] * 6 + [51.0]
    assert rt.adjusted_closes(bars, []) == [b[2] for b in bars]     # calendar known, no actions -> actual closes


def test_no_calendar_means_na_not_unadjusted():
    assert rt.adjusted_closes([("2026-01-01", 1.0, 1.0)], None) is None
    t = rt.tags_for({"A": None}, [1.0] * 300)
    assert t["A"]["high_1y"] == "n/a" and t["A"]["prior_crash"] == "n/a" and t["A"]["kse_trend"] == "📉 Down"


def test_fetch_meetings_offline_is_none(monkeypatch):
    monkeypatch.delenv("SUPPORT_SETUPS_NETWORK", raising=False)
    assert rt.fetch_meetings("EPQL") is None


def _bars(prices):
    return [(f"2026-01-{i+1:02d}" if i < 31 else f"2026-02-{i-30:02d}", p, p) for i, p in enumerate(prices)]


def test_confirmed_split_adjusts_and_is_not_double_counted_with_calendar_bonus():
    b = _bars([1200.0] * 5 + [100.0] * 3)
    conf = [{"symbol": "X", "ex_date": b[5][0], "action": "split", "ratio": "12"}]
    cal = [{"ex_date": b[5][0], "bonus": 1100, "right": None}]          # same event listed as a bonus too
    c, st = rt.adjust_with_status(b, cal, conf)
    assert st == "ok" and c[:5] == [100.0] * 5                          # applied once (1/12), not 1/12 x 1/12


def test_unrecorded_split_is_check_data():
    b = _bars([1200.0] * 5 + [100.0] * 3)
    c, st = rt.adjust_with_status(b, [], None, "X")
    assert c is None and st == "check_data"
    assert rt.tags_for({"X": (c, st)}, None)["X"]["high_1y"] == "n/a (check data)"


def test_rights_needs_confirmed_price():
    b = _bars([40.0] * 5 + [29.0] * 3)
    cal = [{"ex_date": b[5][0], "bonus": None, "right": 85}]
    assert rt.adjust_with_status(b, cal, None)[1] == "rights_price_missing"
    conf = [{"ex_date": b[5][0], "action": "rights", "rights_pct": "85", "rights_price": "10"}]
    c, st = rt.adjust_with_status(b, cal, conf)
    f = (40 + 8.5) / (40 * 1.85)
    assert st == "ok" and abs(c[0] - 40 * f) < 1e-9 and c[5] == 29.0


def test_non_split_factor_outside_half_to_two_is_check_data():
    b = _bars([100.0] * 5 + [30.0] * 3)
    conf = [{"ex_date": b[5][0], "action": "bonus", "ratio": "200"}]     # factor 1/3 < 0.5 without a split
    assert rt.adjust_with_status(b, [], conf)[1] == "check_data"


def test_tag_above_90_percent_is_check_data():
    c = [1000.0] * 100 + [50.0 * (1 + 0.001 * i) for i in range(200)]
    t = rt.tags_for({"X": c}, None)["X"]
    assert t["high_1y"] == "n/a (check data)" and t["prior_crash"] == "n/a (check data)"


def test_confirmed_actions_file_loads_stl():
    a = rt.load_confirmed_actions()
    assert any(r["action"] == "split" and r["ratio"] == "12" for r in a.get("STL", []))
