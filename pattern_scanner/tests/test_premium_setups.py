import os
import sqlite3
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for p in (ROOT, os.path.join(ROOT, "analysis"), os.path.join(ROOT, "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

import premium_setups as PS  # noqa: E402
import premium_ui as PU  # noqa: E402


def _synthetic(n=260, squeeze_last=True):
    dates = pd.bdate_range("2025-01-01", periods=n)
    rows = []
    rng = np.random.default_rng(0)
    for s in ("AAA", "BBB", "CCC"):
        px = 50 + np.cumsum(rng.normal(0, 0.3, n))
        if s == "AAA" and squeeze_last:
            px[-60:-1] = 50 + rng.normal(0, 0.05, 59)      # tight base -> ATR contracts
            px[-1] = px[-60:-1].max() * 1.08                 # +8% breakout above 40d high
        rg = np.full(n, 0.01)
        if s == "AAA" and squeeze_last:
            rg[-16:-1] = 0.002                                 # ranges shrink into the breakout
        for d, c, r in zip(dates, px, rg):
            rows.append((s, d, c * (1 - r / 2), c * (1 + r), c * (1 - r), c, 2e6))
    return pd.DataFrame(rows, columns=["symbol", "date", "open", "high", "low", "close", "volume"])


def test_compute_keys_and_squeeze():
    out = PS.compute(_synthetic(), kse=None, run_scanners=False)
    assert {"session", "regime", "breadth", "relief", "buy", "watch", "exit"} <= set(out)
    assert out["regime"] == "UNKNOWN"
    assert "AAA" in set(out["buy"].symbol)
    p1 = out["buy"][(out["buy"].symbol == "AAA") & (out["buy"].strategy == "P1 Squeeze breakout")]
    assert len(p1) == 1
    row = p1.iloc[0]
    assert row.action == "BUY candidate"
    assert abs(row.risk_pct + 10.0) < 0.2 and row.target > row.close


def test_bear_regime_forces_wait():
    k = pd.Series(np.linspace(200, 100, 260), index=pd.bdate_range("2025-01-01", periods=260))
    out = PS.compute(_synthetic(), kse=k, run_scanners=False)
    assert out["regime"] == "BEAR"
    assert not out["buy"].action.str.startswith("BUY").any()     # bear regime: nothing is a BUY


def test_apply_flags_results_meeting():
    out = PS.compute(_synthetic(), kse=None, run_scanners=False)
    sess = pd.Timestamp(out["session"])
    mt = pd.DataFrame([dict(symbol="AAA", meeting_date=sess + pd.Timedelta(days=3), ex_date=None,
                            dividend=None, bonus=None, right=None)])
    got = PU.apply_flags(out, mt)
    r = got["buy"][(got["buy"].symbol == "AAA") & got["buy"].strategy.str.startswith("P1")].iloc[0]
    assert "results meeting" in r["flags"] and r["action"] == "WAIT (filter)"


def test_load_daily_and_split_kse():
    df = _synthetic(60, squeeze_last=False)
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE daily_ohlc(symbol TEXT, trade_date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL)")
    recs = [(r.symbol, r.date.strftime("%Y-%m-%d"), r.open, r.high, r.low, r.close, r.volume) for r in df.itertuples()]
    recs += [("KSE100", d.strftime("%Y-%m-%d"), 1, 1, 1, 100 + i, 0) for i, d in enumerate(df.date.unique())]
    conn.executemany("INSERT INTO daily_ohlc VALUES (?,?,?,?,?,?,?)", recs)
    got = PU.load_daily(conn)
    rest, kse = PU.split_kse(got)
    assert kse is not None and len(kse) == 60 and "KSE100" not in set(rest.symbol)
    assert set(rest.symbol) == {"AAA", "BBB", "CCC"}


def test_index_links_and_column():
    df = _synthetic(260, squeeze_last=False)
    # make BBB a copy of the market: index follower
    mkt = df[df.symbol == "AAA"].set_index("date").close
    links = PU.index_links_raw(df, kse=pd.Series(mkt.values, index=mkt.index))
    assert set(links) == {"AAA", "BBB", "CCC"}
    assert links["AAA"][0] == "FOLLOWS KSE" and links["AAA"][1] > 0.9
    assert all(v[0] in ("FOLLOWS KSE", "AGAINST KSE", "INDEPENDENT", "PARTIAL") for v in links.values())
    t = pd.DataFrame({"Symbol": ["AAA", "ZZZ"], "Pattern": ["x", "y"]})
    out = PU.add_index_link(t, links)
    assert list(out.columns) == ["Symbol", "Index Link", "Pattern"]
    assert out["Index Link"].iloc[0].startswith("FOLLOWS KSE") and out["Index Link"].iloc[1] == ""
    assert PU.add_index_link(pd.DataFrame({"x": [1]}), links).columns.tolist() == ["x"]   # no symbol col: unchanged


def test_add_mts_state_column():
    d = pd.DataFrame({"symbol": ["X", "Y"], "close": [1, 2]})
    m = pd.DataFrame({"symbol": ["X"] * 5, "date": pd.bdate_range("2026-11-02", periods=5),
                      "net_open": [100, 101, 102, 103, 98], "new_vol": [5] * 5, "release_vol": [5] * 5, "rate": [13.0] * 5})
    out = PU.add_mts_state(d, m)
    assert list(out.columns) == ["symbol", "mts_state", "close"]
    assert "FLAT/SHRINKING" in out.mts_state.iloc[0] and out.mts_state.iloc[1] == "NO MTS BOOK"


def test_chase_and_wide_stop_rules():
    out = PS.compute(_synthetic(), kse=None, run_scanners=False)
    b = out["buy"]
    p4 = b[b.strategy.str.startswith("P4")]
    assert len(p4) and not p4.action.str.startswith("BUY").any()      # +8% signal day / wide stop -> not BUY
    assert b[b.strategy.str.startswith("P1")].action.iloc[0] == "BUY candidate"   # squeeze exempt from chase
    g = _synthetic(); g = g[g.symbol == "AAA"].reset_index(drop=True)
    cf = PS.chase_features(g)
    assert cf["chase"] and "day +" in cf["why"]


def _bars(closes, vols, rng=0.01):
    d = pd.bdate_range("2025-01-01", periods=len(closes))
    return pd.DataFrame({"date": d, "open": closes, "high": [c * (1 + rng) for c in closes],
                         "low": [c * (1 - rng) for c in closes], "close": closes, "volume": vols})


def test_hot_run_removes_p1_exemption_and_flags():
    c = [10.0] * 40 + [10.5, 11.0, 11.5, 12.0, 13.2]       # +32% in 5d, last day +10%
    g = _bars(c, [1e6] * 45)
    cf = PS.chase_features(g)
    assert cf["hot"] and "hot run" in cf["why"]
    F = PS.footprint_alerts({"HOT": g})
    assert F.alert.iloc[0] == "HOT RUN / EXHAUSTION"


def test_quiet_absorption_and_circuit_alerts():
    c = [10.0 + 0.05 * (i % 3) for i in range(40)] + [10.3]  # tight base, +3% day
    g = _bars(c, [1e5] * 40 + [5e5], rng=0.002)
    g.loc[g.index[-1], ["high", "low"]] = [10.31, 10.0]       # close near the high
    c2 = [10.0] * 40 + [11.0]                                 # +10% circuit day, no hot run
    F = PS.footprint_alerts({"QA": g, "CIR": _bars(c2, [1e6] * 41)})
    assert set(F.alert) == {"QUIET ABSORPTION", "CIRCUIT DAY"}
    assert F.alert.iloc[0] == "QUIET ABSORPTION"
