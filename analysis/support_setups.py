"""Support-zone setups for the daily report (definitions validated in
analysis/support_zone_backtest.py and analysis/support_confirmation_test.py, 2026-12-01).

SETUP 1  "On support, below EMA50" (WATCHLIST, not a buy signal by itself)
  per timeframe (1h, 4h, 1d):
    close < EMA50(TF)
    close in the bottom 35% of the 3-month (90 calendar days) daily low-high range
    close inside accumulation zones on TF: runs of >=10 consecutive TF closes within a 2%
    band, ended >=3 sessions ago and within 90 days; tested >= MIN_TESTS[TF] times
    (zones whose end dates are >=5 days apart). Support band = median low/high of those zones.
  Backtest: buying here directly lost -0.2..-1.1%/trade -> watch only.

SETUP 2  "Support confirmed, back above EMA50" (BUY candidates)
    the stock was in SETUP 1 (any TF; tests>=1) in the prior 10 sessions, and today:
      RECLAIM_1D : daily close crosses back above the daily EMA50, close <= support_low*1.08
      BREAK20    : daily close above the prior 20-session high
    stop = support_low * 0.99 (daily close), target +20%, max 20 sessions.
  Backtest 2022-26 (noise removed): RECLAIM_1D +2.4%/trade (+3.9..4.4% if support tested 2+),
  BREAK20 with support stop +2.2%/trade. Weak since Jul-2025 -> regime dependent.

Inputs are plain DataFrames so the report can feed them from daily_ohlc / SCS:
  daily : symbol, date, open, high, low, close, volume   (>= ~120 sessions per symbol)
  hourly: symbol, ts (PKT), o, h, l, c, v                 (optional; 1h/4h skipped if absent)
"""
import numpy as np
import pandas as pd

BAND, MIN_RUN, LOOKBACK_DAYS, GAP_SESSIONS, RANGE_POS_MAX = 0.02, 10, 90, 3, 0.35
MIN_TESTS = {"1h": 2, "4h": 2, "1d": 1}
PRIOR_SESSIONS = 10
MIN_TURNOVER = 5e5


def boxes(close, ts, min_run=MIN_RUN, band=BAND):
    c = np.asarray(close, dtype=float); out = []; start = 0; n = len(c)
    while start < n:
        lo = hi = c[start]; end = start
        while end + 1 < n:
            l2, h2 = min(lo, c[end + 1]), max(hi, c[end + 1])
            if h2 / l2 - 1 > band: break
            lo, hi, end = l2, h2, end + 1
        if end - start + 1 >= min_run:
            out.append((ts[end], lo, hi)); start = end + 1
        else:
            start += 1
    b = pd.DataFrame(out, columns=["end", "lo", "hi"])
    b["end"] = pd.to_datetime(b["end"]).dt.normalize()
    return b


def _tests(ends):
    n, last = 0, None
    for x in sorted(pd.to_datetime(ends)):
        if last is None or (x - last) >= pd.Timedelta(days=5):
            n += 1; last = x
    return n


def _tf_series(d, h):
    """{tf: (close array, timestamps, per-session DataFrame[c, e])}"""
    d = d.reset_index(drop=True)
    e = d.close.ewm(span=50, adjust=False).mean()
    out = {"1d": (d.close.values, d.date.values, pd.DataFrame({"c": d.close.values, "e": e.values}, index=d.date))}
    if h is not None and len(h) > 400:
        h = h.sort_values("ts").reset_index(drop=True)
        h["d"] = h.ts.dt.normalize(); h["e"] = h.c.ewm(span=50, adjust=False).mean()
        out["1h"] = (h.c.values, h.ts.values, h.groupby("d").agg(c=("c", "last"), e=("e", "last")))
        h["half"] = np.where(h.ts.dt.hour < 13, 0, 1)
        h4 = h.groupby(["d", "half"]).agg(ts=("ts", "last"), c=("c", "last")).reset_index()
        h4["e"] = h4.c.ewm(span=50, adjust=False).mean()
        out["4h"] = (h4.c.values, h4.ts.values, h4.groupby("d").agg(c=("c", "last"), e=("e", "last")))
    return out


def support_state(d, tfs, B, i):
    """SETUP 1 state for daily row i -> {tf: (tests, sup_lo, sup_hi)} for TFs that qualify."""
    D = d.date.iloc[i]; c = d.close.iloc[i]
    w = d[(d.date > D - pd.Timedelta(days=LOOKBACK_DAYS)) & (d.date <= D)]
    lo3, hi3 = w.low.min(), w.high.max()
    pos = (c - lo3) / (hi3 - lo3) if hi3 > lo3 else 1.0
    res = {}
    if pos > RANGE_POS_MAX or i < GAP_SESSIONS + 1:
        return res, pos
    for tf, (_, _, per) in tfs.items():
        if D not in per.index or not (per.at[D, "c"] < per.at[D, "e"]):
            continue
        b = B[tf]
        z = b[(b.end >= D - pd.Timedelta(days=LOOKBACK_DAYS)) & (b.end <= d.date.iloc[i - GAP_SESSIONS]) &
              (b.lo * 0.995 <= c) & (c <= b.hi * 1.005)]
        n = _tests(z.end) if len(z) else 0
        if n >= MIN_TESTS[tf]:
            res[tf] = (n, float(z.lo.median()), float(z.hi.median()))
    return res, pos


def scan(daily, hourly=None, symbols=None, min_turnover=MIN_TURNOVER):
    """Return (setup1_rows, setup2_rows) for the latest session in `daily`."""
    daily = daily.copy(); daily["date"] = pd.to_datetime(daily["date"])
    if hourly is not None:
        hourly = hourly.copy(); hourly["ts"] = pd.to_datetime(hourly["ts"])
        H = {s: g for s, g in hourly.groupby("symbol")}
    else:
        H = {}
    s1, s2 = [], []
    for s, d in daily.sort_values(["symbol", "date"]).groupby("symbol"):
        if symbols is not None and s not in symbols:
            continue
        d = d.reset_index(drop=True)
        if len(d) < 120:
            continue
        turn = (d.close * d.volume).iloc[-61:-1].median()
        if not turn >= min_turnover:
            continue
        tfs = _tf_series(d, H.get(s))
        B = {tf: boxes(v[0], v[1]) for tf, v in tfs.items()}
        i = len(d) - 1
        st, pos = support_state(d, tfs, B, i)
        c = float(d.close.iloc[i]); e1d = tfs["1d"][2].e.iloc[-1]
        for tf, (n, lo, hi) in st.items():
            s1.append(dict(symbol=s, timeframe=tf, close=c, support_low=round(lo, 2), support_high=round(hi, 2),
                           tests=n, range_pos=round(pos * 100), pct_above_support=round((c / lo - 1) * 100, 1),
                           break_level=round(lo * 0.99, 2), turnover_60d=float(turn)))
        # SETUP 2: support in prior sessions, confirmation today
        prior = {}
        for j in range(max(GAP_SESSIONS + 1, i - PRIOR_SESSIONS), i):
            pst, _ = support_state(d, tfs, B, j)
            for tf, v in pst.items():
                prior[tf] = v
        if not prior:
            continue
        lo = min(v[1] for v in prior.values()); n2 = max(v[0] for v in prior.values())
        per = tfs["1d"][2]
        reclaim = per.c.iloc[-1] > per.e.iloc[-1] and per.c.iloc[-2] <= per.e.iloc[-2] and c <= lo * 1.08
        brk20 = c > d.high.iloc[i - 20:i].max()
        for trig, ok in (("RECLAIM_1D", reclaim), ("BREAK20", brk20)):
            if ok:
                s2.append(dict(symbol=s, trigger=trig, close=c, support_low=round(lo, 2), support_tfs="+".join(sorted(prior)),
                               support_tests=n2, stop=round(lo * 0.99, 2), risk_pct=round((lo * 0.99 / c - 1) * 100, 1),
                               target=round(c * 1.20, 2), ema50_1d=round(float(e1d), 2), turnover_60d=float(turn),
                               note="stop >10% away: use -10% stop or skip" if lo * 0.99 < c * 0.90 else ""))
    s1 = sorted(s1, key=lambda r: (-r["tests"], r["range_pos"]))
    s2 = sorted(s2, key=lambda r: (r["trigger"] != "RECLAIM_1D", -r["support_tests"]))
    return s1, s2


def fetch_hourly(symbols, days=150, pause=1.0, timeout=20, session=None):
    """Hourly bars from SCS (TradingView UDF) for `symbols` -> DataFrame[symbol, ts (PKT), o, h, l, c, v].
    Never raises: a failing symbol is skipped; total failure returns an empty frame."""
    import time
    cols = ["symbol", "ts", "o", "h", "l", "c", "v"]
    frames = []
    try:
        import requests
        http = session or requests
        headers = {"User-Agent": "Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)"}
        now = int(time.time())
        for k, sym in enumerate(symbols):
            if k:
                time.sleep(pause)
            try:
                r = http.get("https://chart.scstrade.com/history", headers=headers, timeout=timeout,
                             params={"symbol": sym, "resolution": "60", "from": now - days * 86400, "to": now})
                j = r.json()
                if r.status_code != 200 or j.get("s") != "ok" or not j.get("t"):
                    continue
                f = pd.DataFrame({"symbol": sym, "ts": pd.to_datetime(j["t"], unit="s") + pd.Timedelta(hours=5),
                                  "o": j["o"], "h": j["h"], "l": j["l"], "c": j["c"], "v": j["v"]})
                frames.append(f)
            except Exception:
                continue
    except Exception:
        pass
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=cols)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--daily", required=True); ap.add_argument("--hourly")
    a = ap.parse_args()
    dd = pd.read_csv(a.daily)
    hh = pd.read_pickle(a.hourly) if a.hourly and a.hourly.endswith(".pkl") else (pd.read_csv(a.hourly) if a.hourly else None)
    if hh is not None and "ts" not in hh:
        hh["ts"] = pd.to_datetime(hh["t"], unit="s") + pd.Timedelta(hours=5)
    r1, r2 = scan(dd, hh)
    pd.set_option("display.width", 220)
    print("SETUP 1 - on support, below EMA50 (watchlist):"); print(pd.DataFrame(r1).to_string(index=False) if r1 else "none")
    print("\nSETUP 2 - support confirmed (buy candidates):"); print(pd.DataFrame(r2).to_string(index=False) if r2 else "none")
