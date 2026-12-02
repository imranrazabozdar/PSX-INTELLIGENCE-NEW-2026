"""💎 Premium Setups tab - research-validated strategies (analysis/premium_setups.py).

Read-only: SELECTs from daily_ohlc through backend/turso_db.get_connection() (the app's own
connection). KSE-100 falls back to SCS daily history; board meetings (results / ex-dates) come
from SCS only for the symbols shown; 1h/4h support needs SCS hourly bars and is opt-in.
Existing tabs, indicators and setups are not changed.
"""
import os
import sys
import time

import pandas as pd
import requests

ROOT = os.path.dirname(os.path.abspath(__file__))
for _p in (ROOT, os.path.join(ROOT, "backend"), os.path.join(ROOT, "analysis")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

UA = {"User-Agent": "Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)"}
KSE_NAMES = ("KSE100", "KSE 100", "KSE-100")
REPORT = "docs/PSX_Research_Report_2026-12-01.pdf"


def load_daily(conn, sessions=420):
    rows = conn.execute("SELECT MAX(trade_date) FROM daily_ohlc").fetchall()
    last = str(rows[0][0])[:10]
    start = (pd.Timestamp(last) - pd.Timedelta(days=int(sessions * 1.5))).strftime("%Y-%m-%d")
    got = conn.execute("SELECT symbol, trade_date, open, high, low, close, volume FROM daily_ohlc "
                       "WHERE trade_date >= ?", (start,)).fetchall()
    df = pd.DataFrame([tuple(r) for r in got], columns=["symbol", "date", "open", "high", "low", "close", "volume"])
    df["date"] = pd.to_datetime(df["date"].astype(str).str[:10])
    return df


def split_kse(df):
    m = df.symbol.astype(str).str.upper().isin(KSE_NAMES)
    kse = df[m].sort_values("date").set_index("date").close.astype(float) if m.any() else None
    return df[~m], kse


def fetch_kse():
    try:
        now = int(time.time())
        r = requests.get("https://chart.scstrade.com/history", headers=UA, timeout=30,
                         params={"symbol": "KSE 100", "resolution": "D", "from": now - 86400 * 600, "to": now}).json()
        if r.get("s") == "ok":
            return pd.Series(r["c"], index=pd.to_datetime(r["t"], unit="s").normalize(), dtype=float)
    except Exception:
        pass
    return None


def apply_flags(out, meetings):
    """Re-flag BUY rows with board meetings fetched after the first pass (pure, testable)."""
    import premium_setups as PS
    b = out["buy"]
    if b is None or not len(b) or meetings is None or not len(meetings):
        return out
    m = meetings.copy()
    for c in ("meeting_date", "ex_date"):
        m[c] = pd.to_datetime(m[c], errors="coerce")
    sess = pd.Timestamp(out["session"])
    b = b.copy()
    newf = [PS._flags(s, sess, m, None, out["regime"]) for s in b.symbol]
    b["flags"] = ["; ".join(x for x in (old or "", nf) if x) for old, nf in zip(b.get("flags", [""] * len(b)), newf)]
    b["action"] = ["WAIT (filter)" if (nf and str(a).startswith("BUY")) else a for a, nf in zip(b["action"], newf)]
    out = dict(out); out["buy"] = b
    return out


def _ctx_raw(last_date):
    """ONE read of daily_ohlc per trading day (shared by the Premium tab and the Index Link column)."""
    import turso_db as tdb
    df = load_daily(tdb.get_connection())
    df, kse = split_kse(df)
    if kse is None:
        kse = fetch_kse()
    return df, kse


def _ctx(last_date):
    import streamlit as st
    if "ctx" not in _CACHED:
        _CACHED["ctx"] = st.cache_data(ttl=36 * 3600, max_entries=2, show_spinner=False)(_ctx_raw)
    return _CACHED["ctx"](last_date)


def index_links_raw(df, kse):
    """{SYMBOL: 'FOLLOWS KSE' | 'AGAINST KSE' | 'INDEPENDENT' | 'PARTIAL'} for liquid symbols (pure, testable)."""
    import premium_setups as PS
    d = df.copy(); d["date"] = pd.to_datetime(d["date"])
    by = {}
    for s, g in d.sort_values(["symbol", "date"]).groupby("symbol"):
        if len(g) >= 80:
            by[s] = g.reset_index(drop=True)
    rets = pd.DataFrame({s: g.set_index("date").close.pct_change() for s, g in by.items()}) if by else None
    prof = PS.profiles(by, kse, rets)
    return {s: (v["index_link"], v["kse_corr"]) for s, v in prof.items()}


def index_links(last_date):
    import streamlit as st
    if "links" not in _CACHED:
        def _raw(ld):
            df, kse = _ctx(ld)
            return index_links_raw(df, kse)
        _CACHED["links"] = st.cache_data(ttl=36 * 3600, max_entries=2, show_spinner=False)(_raw)
    return _CACHED["links"](last_date)


def add_index_link(df, links=None):
    """Insert an 'Index Link' column right after the symbol column of any table. Never raises."""
    try:
        if df is None or not len(df):
            return df
        col = next((c for c in df.columns if str(c).lower() in ("symbol", "ticker", "stock")), None)
        if col is None or "Index Link" in df.columns:
            return df
        if links is None:
            links = index_links(_latest_date())
        lab = df[col].astype(str).str.upper().map(lambda s: f"{links[s][0]} ({links[s][1]:+.2f})" if s in links else "")
        out = df.copy()
        out.insert(list(out.columns).index(col) + 1, "Index Link", lab.values)
        return out
    except Exception:
        return df


def _compute_raw(last_date, with_hourly):
    import premium_setups as PS
    from scs_announcements import fetch_board_meetings
    df, kse = _ctx(last_date)
    hourly = None
    if with_hourly:
        from support_setups import fetch_hourly
        liq = df.assign(t=df.close * df.volume).groupby("symbol").t.median()
        hourly = fetch_hourly(sorted(liq[liq >= 5e5].index))
    out = PS.compute(df, kse, None, None, hourly)
    syms = sorted(set(out["buy"].symbol) if len(out["buy"]) else set())
    mt = [fetch_board_meetings(s) for s in syms]
    mt = pd.concat([m for m in mt if len(m)]) if any(len(m) for m in mt) else None
    return apply_flags(out, mt)


_CACHED = {}


def _compute(last_date, with_hourly):
    import streamlit as st
    if "fn" not in _CACHED:
        _CACHED["fn"] = st.cache_data(ttl=36 * 3600, max_entries=4, show_spinner=False)(_compute_raw)
    return _CACHED["fn"](last_date, with_hourly)


_LD = {"t": 0.0, "v": None}


def _mts(day):
    """Latest NCCPL MTS rows (KHistocks), fetched at most once per trading day and cached."""
    import streamlit as st
    if "mts" not in _CACHED:
        def _raw(d):
            from mts_leverage import fetch_recent
            return fetch_recent()
        _CACHED["mts"] = st.cache_data(ttl=6 * 3600, max_entries=2, show_spinner=False)(_raw)
    return _CACHED["mts"](day)


def add_mts_state(df, mts):
    """Insert an 'MTS state' column after the symbol column (pure; never raises)."""
    try:
        from mts_leverage import states
        if df is None or not len(df) or "symbol" not in df:
            return df
        st_ = states(mts, df.symbol.tolist())
        out = df.copy()
        out.insert(list(out.columns).index("symbol") + 1, "mts_state", [st_.get(s.upper(), {}).get("state", "") for s in out.symbol])
        return out
    except Exception:
        return df


def _latest_date():
    if _LD["v"] and time.time() - _LD["t"] < 900:
        return _LD["v"]
    _LD["v"] = _latest_date_raw(); _LD["t"] = time.time()
    return _LD["v"]


def _latest_date_raw():
    import turso_db as tdb
    r = tdb.get_connection().execute("SELECT MAX(trade_date) FROM daily_ohlc").fetchall()
    return str(r[0][0])[:10]


def render_tab(company_names=None):
    import streamlit as st
    import premium_setups as PS
    st.markdown('<div class="psx-section-eyebrow">PREMIUM SETUPS</div>', unsafe_allow_html=True)
    st.caption("Research-validated strategies only. Existing scanners are unchanged; this tab combines them "
               f"with the filters that worked in the 5-year backtest (full write-up: {REPORT}).")
    c1, c2 = st.columns([3, 1])
    with_hourly = c1.checkbox("Include 1h/4h support (slower, ~4 min first load)", value=False)
    if c2.button("Refresh"):
        for _k in ("fn", "ctx", "links", "mts"):
            if _k in _CACHED:
                _CACHED[_k].clear()
    try:
        last = _latest_date()
    except Exception as e:
        st.warning(f"daily_ohlc unavailable: {type(e).__name__}: {e}"); return
    with st.spinner("Running premium scans (once per trading day, then cached)..."):
        out = _compute(last, with_hourly)
    reg = out["regime"]
    color = {"BULL": "green", "CHOP": "orange", "BEAR": "red"}.get(reg, "gray")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Session", out["session"])
    m2.markdown(f"**KSE-100 regime**<br><span style='color:{color};font-size:1.4em'>{reg}</span>", unsafe_allow_html=True)
    m3.metric("Breadth (liquid stocks up)", f"{out['breadth']:.0%}" if out["breadth"] == out["breadth"] else "-")
    m4.metric("Relief day", "YES" if out["relief"] else "no")
    if reg == "BEAR":
        st.error("KSE-100 is in a BEAR regime: no new longs - every BUY row is WAIT (all 10 bear-regime trades lost in the backtest).")
    with st.expander("How these were validated (success rates, filters, trade plan)"):
        st.markdown("\n".join(f"- **{k}**: {v}" for k, v in PS.STATS.items()))
        st.markdown(
            "- **Mandatory filters** (row becomes WAIT): KSE-100 BEAR; results meeting within 7 days; announced "
            "ex-date within 28 days; PSX unusual-movement inquiry within 30 days.\n"
            "- **Trade plan**: entry next session's open (skip if it opens locked at the upper circuit); stop -10% "
            "(P4: support low -1%); target +20%; exit after 20 sessions.\n"
            "- **Exit alerts**: Bearish Engulfing, Bearish Expansion Breakdown, MACD+EMA200 Bearish, Evening Star - the stock "
            "lagged the KSE-100 in 58-72% of cases over 20 days.\n"
            "- Figures are historical tendencies (noise removed, after 0.35% costs), not guarantees.")

    def named(df):
        if company_names and len(df) and "symbol" in df:
            df = df.copy(); df.insert(1, "company", df.symbol.map(company_names).fillna(""))
        return df

    st.subheader("Buy candidates")
    st.caption("Profile columns (last 250 sessions): **index_link** - FOLLOWS KSE (corr >= 0.6), AGAINST KSE (closed up on "
               ">= 35% of KSE-100 -1% days), INDEPENDENT (corr < 0.25) or PARTIAL; kse_corr, beta, up_on_kse_down %. "
               "Index link is a stable trait (persisted across periods). **tech_follow** = share of the stock's own "
               "20-day breakouts that beat the KSE-100 over 10 days - shown for reference only: it did NOT persist "
               "between periods in the backtest, so do not pick stocks on it.")
    b = out["buy"]
    if len(b):
        pick = st.multiselect("Strategy", sorted(b.strategy.unique()), default=sorted(b.strategy.unique()))
        b = b[b.strategy.isin(pick)]
        try:
            b = add_mts_state(b, _mts(last))
        except Exception:
            pass
        st.dataframe(named(b).style.apply(lambda r: ["background-color:#dcfce7" if r.action == "BUY candidate"
                                                     else "background-color:#fef9c3"] * len(r), axis=1),
                     use_container_width=True, hide_index=True)
    else:
        st.info("No premium buy setup today.")
    st.subheader("MTS leverage check - your favourites")
    st.caption("NCCPL MTS state for any symbols you type (and today's buy candidates). FLAT/SHRINKING ✓ = validated helper "
               "(noise-removed 2024-26); FRESH CHEAP ✓ = small helper; JUMP ⚠ / EXPENSIVE ⚠ = caution; NO MTS BOOK = not "
               "MTS-financed. Information only - check announcements, results and ex-dates before entering.")
    favs = st.text_input("Symbols (comma separated)", value=", ".join(sorted(set(out["buy"].symbol))) if len(out["buy"]) else "")
    syms = [s.strip().upper() for s in favs.split(",") if s.strip()]
    if syms:
        try:
            from mts_leverage import states
            stt = states(_mts(last), syms)
            st.dataframe(pd.DataFrame([dict(symbol=s, mts_state=v.get("state"), detail=v.get("detail", ""),
                                            as_of=v.get("as_of", "")) for s, v in stt.items()]),
                         use_container_width=True, hide_index=True)
        except Exception as e:
            st.warning(f"MTS check unavailable: {type(e).__name__}: {e}")
    st.subheader("Day-footprint alerts")
    f = out.get("footprint")
    if f is not None and len(f):
        st.dataframe(f, use_container_width=True, hide_index=True)
        st.caption("QUIET ABSORPTION: tight base + 3x volume + close near high (14d win 58-67%). HOT RUN: +20% in 5d and "
                   "day >= +7.5% (14d median ~-5%, avoid chasing). CIRCUIT DAY: don't buy the next open/10:00 - a big "
                   "morning volume surge after a circuit is usually sellers exiting.")
    else:
        st.info("No footprint alerts this session.")
    st.subheader("Exit / avoid alerts")
    e = out["exit"]
    st.dataframe(named(e), use_container_width=True, hide_index=True) if len(e) else st.info("No exit alerts in the last 3 sessions.")
    st.subheader("Support watchlist (not buys)")
    w = out["watch"]
    if len(w):
        tf = st.multiselect("Timeframe", sorted(w.timeframe.unique()), default=sorted(w.timeframe.unique()))
        st.dataframe(named(w[w.timeframe.isin(tf)].drop(columns=["turnover_60d"], errors="ignore")),
                     use_container_width=True, hide_index=True)
        st.caption("Buying directly at support lost -0.2 to -1.1%/trade in the backtest. Wait for a daily close back above "
                   "EMA50 (it then appears above as P4). A daily close below break_level = support broken.")
    else:
        st.info("No stock is on a tested support today" + ("" if with_hourly else " (daily timeframe only).") )
