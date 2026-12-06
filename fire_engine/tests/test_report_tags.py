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
