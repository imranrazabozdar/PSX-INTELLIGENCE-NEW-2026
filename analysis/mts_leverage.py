"""MTS leverage state for shortlisted stocks (hot / favourite / premium candidates).

Data: NCCPL MTS open positions republished by KHistocks (POST https://www.khistocks.com/ajax/mts_rates, one request
for the last ~2-3 weeks, honest research UA, owner-approved 2026-12-02; see docs/SOURCE_PERMISSION_LOG.md).

States (research: analysis/combination_search.py on noise-removed signals, 2024-26):
  FLAT/SHRINKING  open MTS 3-day change <= 0       -> credible HELPER (21 robust combos vs 5 by chance, 0 harmful)
                                                      e.g. Wyckoff 1.0 READY: 57% win, +1.5% median vs -0.1%
  FRESH CHEAP     net MTS inflow >= 5% of book at a rate <= +50 bps over the market median -> helper (small)
  JUMP            open MTS +5% or more in one day   -> caution: hurt our own setups (42% vs 48% win); mixed on scanners
  EXPENSIVE       today's MTS rate >= +300 bps over the daily market median -> caution (high-rate borrowers lagged)
  RISING          open MTS growing, none of the above -> neutral
  NO MTS BOOK     stock not in the MTS book -> n/a
Information only: announcements, results and ex-dates must still be checked before any entry.
"""
from datetime import date, timedelta

import numpy as np
import pandas as pd
import requests

URL = "https://www.khistocks.com/ajax/mts_rates"
UA = "Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)"


def _num(v):
    s = str(v if v is not None else "").replace(",", "").strip()
    if s in ("", "-"):
        return 0.0
    neg = s.startswith("(") and s.endswith(")")
    try:
        x = float(s.strip("()"))
    except ValueError:
        return np.nan
    return -x if neg else x


def fetch_recent(end=None, days=21, timeout=40):
    """Last `days` calendar days of MTS rows for all symbols. Never raises: empty DataFrame on failure."""
    end = end or date.today()
    try:
        r = requests.post(URL, headers={"User-Agent": UA}, timeout=timeout, allow_redirects=False,
                          data={"draw": 1, "start": 0, "length": 50000, "kseid": "",
                                "from": (end - timedelta(days=days)).isoformat(), "to": end.isoformat()})
        if r.status_code != 200:
            return pd.DataFrame()
        rows = r.json().get("data") or []
    except Exception:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["symbol"] = df["ksecode"].astype(str).str.replace(r"<[^>]+>", "", regex=True).str.strip().str.upper()
    df["date"] = pd.to_datetime(df["d_date"], format="%b %d, %Y", errors="coerce")
    for src, dst in (("net_open_mts_vol", "net_open"), ("cur_day_mts_vol", "new_vol"), ("cur_day_rel_vol", "release_vol"),
                     ("weighted_avg", "rate")):
        df[dst] = df[src].map(_num)
    return df.dropna(subset=["date"])[["symbol", "date", "net_open", "new_vol", "release_vol", "rate"]]


def drop_stale_days(m):
    """Drop dates the publisher re-posted unchanged (>80% of rows identical to the previous day, e.g. not yet updated)."""
    if m.empty:
        return m
    m = m.sort_values(["symbol", "date"])
    cols = ["net_open", "new_vol", "release_vol", "rate"]
    same = (m.groupby("symbol")[cols].shift(1) == m[cols]).all(axis=1)
    share = same.groupby(m.date).mean()
    stale = set(share[share > 0.8].index)
    return m[~m.date.isin(stale)]


def states(mts, symbols):
    """{SYMBOL: dict(state, detail, net_open, chg_1d_pct, chg_3d_pct, rate, spread_bps, as_of)} for the requested symbols."""
    out = {}
    syms = [str(s).upper() for s in symbols if s]
    if mts is None or mts.empty:
        return {s: dict(state="n/a (MTS data unavailable)", detail="") for s in syms}
    m = drop_stale_days(mts.sort_values(["symbol", "date"]))
    last_day = m.date.max()
    med = m[m.new_vol > 0].groupby("date").rate.median()
    for s in syms:
        g = m[m.symbol == s]
        if g.empty or g.net_open.iloc[-1] <= 0:
            out[s] = dict(state="NO MTS BOOK", detail="not MTS-financed", as_of=str(last_day.date()))
            continue
        g = g.reset_index(drop=True)
        cur = g.iloc[-1]
        prev1 = g.net_open.iloc[-2] if len(g) >= 2 else np.nan
        prev3 = g.net_open.iloc[-4] if len(g) >= 4 else np.nan
        c1 = cur.net_open / prev1 - 1 if prev1 and prev1 == prev1 and prev1 > 0 else np.nan
        c3 = cur.net_open / prev3 - 1 if prev3 and prev3 == prev3 and prev3 > 0 else np.nan
        spread = (cur.rate - med.get(cur.date, np.nan)) * 100 if cur.new_vol > 0 else np.nan
        flow = (cur.new_vol - cur.release_vol) / prev1 if prev1 and prev1 == prev1 and prev1 > 0 else np.nan
        tags = []
        if c1 == c1 and c1 >= 0.05:
            tags.append("JUMP ⚠")
        if spread == spread and spread >= 300:
            tags.append("EXPENSIVE ⚠")
        if c3 == c3 and c3 <= 0:
            tags.append("FLAT/SHRINKING ✓")
        if flow == flow and flow >= 0.05 and (spread != spread or spread <= 50):
            tags.append("FRESH CHEAP ✓")
        if not tags:
            tags.append("RISING (neutral)")
        f = lambda v: "-" if v != v else f"{v*100:+.1f}%"
        out[s] = dict(state=" | ".join(tags), net_open=float(cur.net_open), chg_1d_pct=f(c1), chg_3d_pct=f(c3),
                      rate=round(float(cur.rate), 2) if cur.rate else None,
                      spread_bps=None if spread != spread else round(float(spread)),
                      detail=f"open {cur.net_open:,.0f} sh; 1d {f(c1)}, 3d {f(c3)}; rate {cur.rate:.2f}%"
                             + ("" if spread != spread else f" ({spread:+.0f} bps vs median)"),
                      as_of=str(cur.date.date()))
    return out


if __name__ == "__main__":
    import sys
    syms = sys.argv[1:] or ["SNGP", "KOHE", "SLGL", "FEM", "PSO", "LUCK"]
    for k, v in states(fetch_recent(), syms).items():
        print(f"{k:8} {v['state']:40} {v.get('detail', '')}  (as of {v.get('as_of', '-')})")
