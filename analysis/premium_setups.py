"""Premium Setups - the research-validated strategies (docs/PSX_Research_Report_2026-12-01.pdf).

Existing scanners are untouched; this module only RE-USES them to build the top recommendations:

  P1 SQUEEZE BREAKOUT     ATR(14) < 0.8 x ATR 10 bars ago, close > prior 40-day high, day >= +5%.
                          2025-26 (noise removed): 67% win, +7.0%/trade, PF 3.41.
  P2 SCANNER PAIR         Wyckoff 1.0 READY + Phase D A+ PRIME on the same stock within 5 sessions.
                          57% win, +4.6-5.6%/trade; 2025-26 +3.6-4.1%.
  P3 RELIEF DAY           >=90% of liquid stocks up after a >=10% 10-day market fall; liquid stocks
                          up >=5% and above EMA50. 73% win, +8.1% (5y); 2025-26 57% win, +4.8%.
  P4 SUPPORT -> RECLAIM   support (v2) in prior 10 sessions, daily close back above EMA50 / 20d breakout,
                          stop = support low -1%. 54% win, +2.4% (+3.9-4.4% if tested 2+). Regime-dependent.
  P5 INSIDE-DAY CONT.     higher low + 5% day + inside day, sector lagging. 2025-26 47% win, +3.6%.
  WATCH  On support below EMA50 (not a buy).
  EXIT   Bearish Engulfing, Bearish Expansion Breakdown, MACD+EMA200 Bearish, Evening Star (last 3 sessions):
         stock lagged KSE-100 in 58-72% of cases by -1.4..-3.6% over 20 days.
Mandatory filters on every BUY: KSE-100 not BEAR; no results meeting in next 7 days; no announced ex-date
in next 28 days; no PSX unusual-movement inquiry in prior 30 days -> otherwise action = WAIT.
Trade plan: entry next open (skip if locked at upper circuit), stop -10% (P4: support -1%), target +20%,
max 20 sessions.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fingerprint_miner import signs_for_symbol  # noqa: E402
import support_setups as SUP  # noqa: E402

STATS = {
    "P1 Squeeze breakout": "67% win, +7.0%/trade (2025-26)",
    "P2 Wyckoff READY + Phase D PRIME": "57% win, +3.6-4.1%/trade out-of-sample",
    "P3 Relief day": "73% win, +8.1%/trade (5y)",
    "P4 Support -> EMA50 reclaim": "daily-chart support: 59% win, +3.5%/trade; 1h/4h-only support: ~40% win (WATCH)",
    "P4 Support -> 20d breakout": "52% win, +2.2%/trade with support stop (calm day only)",
    "P5 Inside-day continuation": "47% win, +3.6%/trade (2025-26)",
}
MIN_TURNOVER = 5e5
SCAN_BARS = 400


def _regime(kse):
    if kse is None or len(kse) < 200:
        return "UNKNOWN"
    k = kse.sort_index(); e50, e200 = k.ewm(span=50).mean(), k.ewm(span=200).mean()
    if k.iloc[-1] < e50.iloc[-1] < e200.iloc[-1]:
        return "BEAR"
    if k.iloc[-1] > e50.iloc[-1] > e200.iloc[-1]:
        return "BULL"
    return "CHOP"


def _flags(sym, session, meetings, titles, regime):
    out = []
    if meetings is not None and len(meetings):
        b = meetings[meetings.symbol == sym]
        up = b[(b.meeting_date > session) & (b.meeting_date <= session + pd.Timedelta(days=7))]
        if len(up): out.append(f"results meeting {up.meeting_date.min().date()}")
        ex = b[(b.meeting_date <= session) & (b.ex_date > session) & (b.ex_date <= session + pd.Timedelta(days=28)) &
               ((b.dividend.fillna(0) > 0) | (b.bonus.fillna(0) > 0) | (b.right.fillna(0) > 0))]
        if len(ex): out.append(f"ex-date {ex.ex_date.min().date()}")
    if titles is not None and len(titles):
        q = titles[(titles.symbol == sym) & (titles.date > session - pd.Timedelta(days=30)) & (titles.date <= session) &
                   titles.title.str.contains("unusual|movement", case=False, na=False)]
        if len(q): out.append("PSX inquiry <30d")
    if regime == "BEAR": out.append("KSE-100 BEAR")
    return "; ".join(out)


def chase_features(g):
    """Signal-day chase check (analysis/intraday_footprint_test.py, 2026-12-02): day >= +5%, locked upper circuit,
    2nd circuit in a row, or signal-day volume >= 5x its 20-day median. In Jul-2025..Nov-2026 such signals won 39%
    (median -2.7%) vs 49% (-0.3%) otherwise, across almost every scanner family."""
    c, o, h, l, v = g.close.values, g.open.values, g.high.values, g.low.values, g.volume.values
    ret = c[-1] / c[-2] - 1 if len(c) > 1 else 0.0
    prev = c[-2] / c[-3] - 1 if len(c) > 2 else 0.0
    med = np.median(v[-21:-1]) if len(v) > 21 else np.nan
    rvol = v[-1] / med if med and med == med and med > 0 else np.nan
    pre_med = np.median(v[-26:-6]) if len(v) > 26 else np.nan
    prior_peak = v[-6:-1].max() / pre_med if pre_med and pre_med == pre_med and pre_med > 0 else np.nan
    locked = ret >= 0.09 and (h[-1] - l[-1]) / c[-1] < 0.003
    second = ret >= 0.09 and prev >= 0.075
    ret5 = c[-1] / c[-6] - 1 if len(c) > 5 else 0.0
    hot = ret5 >= 0.20 and ret >= 0.075          # QUICE-type hot run: 14d win 41-44%, median ~-5% (bgl_quice_forensic.py)
    why = []
    if hot: why.append(f"hot run +{ret5*100:.0f}% in 5d")
    if locked: why.append("locked upper circuit")
    elif second: why.append("2nd circuit in a row")
    elif ret >= 0.05: why.append(f"day +{ret*100:.1f}%")
    if rvol == rvol and rvol >= 5: why.append(f"volume {rvol:.1f}x")
    return dict(ret=float(ret), rvol=float(rvol), prior_peak=float(prior_peak) if prior_peak == prior_peak else float("nan"),
                hot=bool(hot), ret5=float(ret5), chase=bool(why), why=("chase: " + ", ".join(why)) if why else "")


def footprint_alerts(by):
    """Day-footprint alerts over the liquid universe (research 2026-12-02: bgl_quice_forensic.py, 5-min bars 2024-26).
    QUIET ABSORPTION  tight 20d base (<=10%), day +1..+5%, volume >= 3x, close in top 20% of range -> 14d win 58-67%.
    HOT RUN / EXHAUSTION  +20% in 5d and day >= +7.5% -> next day often up, but 14d win 41-44%, median ~-5%.
    CIRCUIT DAY  day >= +9.5% -> next morning: buying at 10:00 closed higher only ~30%; a 8x+ morning surge was the
    worst case (14d win 37-48%). Do not chase the open."""
    rows = []
    for s, g in by.items():
        if len(g) < 30: continue
        c, h, l, v = g.close.values, g.high.values, g.low.values, g.volume.values
        ret = c[-1] / c[-2] - 1; ret5 = c[-1] / c[-6] - 1
        med = np.median(v[-21:-1]); rv = v[-1] / med if med > 0 else np.nan
        base = h[-21:-1].max() / l[-21:-1].min() - 1
        cl = (c[-1] - l[-1]) / (h[-1] - l[-1]) if h[-1] > l[-1] else 1.0
        common = dict(symbol=s, close=float(c[-1]), day_pct=round(ret * 100, 1), ret5_pct=round(ret5 * 100, 1),
                      rvol=round(float(rv), 1) if rv == rv else np.nan)
        if base <= 0.10 and 0.01 <= ret <= 0.05 and rv >= 3 and cl >= 0.8:
            rows.append(dict(common, alert="QUIET ABSORPTION", action="WATCH / BUY idea (14d win 58-67%)",
                             detail=f"base {base*100:.0f}%, close in top {100-cl*100:.0f}% of range"))
        if ret5 >= 0.20 and ret >= 0.075:
            rows.append(dict(common, alert="HOT RUN / EXHAUSTION", action="AVOID chasing (14d median ~-5%)",
                             detail="next day often up, then fades (QUICE 2-Dec-2026)"))
        elif ret >= 0.095:
            rows.append(dict(common, alert="CIRCUIT DAY", action="Do not buy next open / 10:00",
                             detail="big next-morning volume = sellers exiting (trap)"))
    F = pd.DataFrame(rows, columns=["symbol", "close", "day_pct", "ret5_pct", "rvol", "alert", "action", "detail"])
    order = {"QUIET ABSORPTION": 0, "HOT RUN / EXHAUSTION": 1, "CIRCUIT DAY": 2}
    return F.sort_values(["alert", "rvol"], key=lambda x: x.map(order) if x.name == "alert" else -x).reset_index(drop=True)


def _scanner_hits(daily_by_sym, kse, sessions):
    """Run the repo's own scanners (via scanner_signals adapters) on the last SCAN_BARS bars; keep hits dated in `sessions`."""
    import scanner_signals as SS
    SS.KSE = kse
    want = set(pd.to_datetime(list(sessions)).strftime("%Y-%m-%d"))
    fns = [SS.sc_wyckoff1, SS.sc_phase_d, SS.sc_engulfing, SS.sc_macd_ema, SS.sc_stars, SS.sc_vol_expansion]
    hits = []
    for sym, d in daily_by_sym.items():
        df = d.tail(SCAN_BARS).copy(); df["date"] = df["date"].dt.strftime("%Y-%m-%d")
        df = df[["date", "open", "high", "low", "close", "volume"]].reset_index(drop=True)
        for fn in fns:
            try:
                hits += [h for h in fn(sym, df) if h["date"] in want]
            except Exception:
                continue
    return pd.DataFrame(hits, columns=["scanner", "side", "symbol", "date", "detail"])


def compute(daily, kse=None, meetings=None, titles=None, hourly=None, run_scanners=True):
    """daily: symbol,date,open,high,low,close,volume. kse: Series(close, DatetimeIndex) of KSE-100.
    meetings: SCS board meetings (symbol, meeting_date, ex_date, dividend, bonus, right). titles: symbol,date,title.
    Returns dict with 'session','regime','breadth','relief','buy','watch','exit','footprint' (DataFrames)."""
    d = daily.copy(); d["date"] = pd.to_datetime(d["date"])
    for c in ("open", "high", "low", "close", "volume"): d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.dropna(subset=["close"]).sort_values(["symbol", "date"])
    if meetings is not None:
        meetings = meetings.copy()
        for c in ("meeting_date", "ex_date"): meetings[c] = pd.to_datetime(meetings[c], errors="coerce")
    if titles is not None:
        titles = titles.copy(); titles["date"] = pd.to_datetime(titles["date"], errors="coerce")
    session = d.date.max(); regime = _regime(kse)
    by = {}
    for s, g in d.groupby("symbol"):
        g = g.reset_index(drop=True)
        if len(g) < 120 or g.date.iloc[-1] != session: continue
        if not ((g.close * g.volume).iloc[-61:-1].median() >= MIN_TURNOVER): continue
        by[s] = g
    sig = {s: signs_for_symbol(g).iloc[-1] for s, g in by.items()}
    # breadth / relief from the liquid universe
    rets = pd.DataFrame({s: g.set_index("date").close.pct_change() for s, g in by.items()})
    adv = (rets > 0).mean(axis=1); idx = (1 + rets.median(axis=1).fillna(0)).cumprod()
    dd10 = idx / idx.rolling(10).max() - 1
    relief = bool(len(adv) > 11 and adv.iloc[-1] >= 0.9 and dd10.iloc[-2] <= -0.10)
    # sector lag (PSX sector from meetings; vs KSE 20d)
    sec_lag = {}
    if meetings is not None and "sector" in meetings and kse is not None and len(kse) > 21:
        sec = meetings.dropna(subset=["sector"]).groupby("symbol").sector.agg(lambda x: x.mode()[0])
        k20 = kse.sort_index().iloc[-1] / kse.sort_index().iloc[-21] - 1
        r20 = {s: g.close.iloc[-1] / g.close.iloc[-21] - 1 for s, g in by.items()}
        sec_r = pd.Series(r20).groupby(pd.Series({s: sec.get(s) for s in r20})).median()
        sec_lag = {s: bool(sec.get(s) in sec_r and sec_r[sec.get(s)] - k20 <= -0.03) for s in r20}
    buy = []
    def add(strategy, s, extra=None, stop=None, support_tfs=None):
        g = by[s]; c = float(g.close.iloc[-1])
        fl = _flags(s, session, meetings, titles, regime)
        stp = stop if stop is not None else round(c * 0.90, 2)
        risk = (stp / c - 1) * 100
        cf = chase_features(g)
        # action priority (research 2026-12-02): SKIP wide stop > WAIT chase > WATCH weak support > WAIT filters > BUY
        if risk < -10.5:                         # default -10% stop (rounded) must not trigger
            action = "SKIP (stop >10% away)"
        elif cf["chase"] and (cf["hot"] or not strategy.startswith("P1")):   # P1 exempt unless a hot run
            action = "WAIT (chase risk)"
        elif strategy.startswith("P4") and support_tfs is not None and "1d" not in str(support_tfs):
            action = "WATCH (1h/4h support: ~40% win)"
        elif fl:
            action = "WAIT (filter)"
        else:
            action = "BUY candidate"
        buy.append(dict(strategy=strategy, symbol=s, close=c, day_pct=round(cf["ret"] * 100, 1),
                        stop=stp, risk_pct=round(risk, 1), target=round(c * 1.20, 2),
                        vol=f"{cf['rvol']:.1f}x / {cf['prior_peak']:.1f}x" if cf["rvol"] == cf["rvol"] else "-",
                        evidence=STATS.get(strategy, ""), flags="; ".join(x for x in (fl, cf["why"]) if x),
                        action=action, detail=extra or ""))
    for s, r in sig.items():
        if r.atr_contracting and r.brk_hi40 and r.big_up_day: add("P1 Squeeze breakout", s)
        if r.higher_low and r.big_up_day and r.inside_day and sec_lag.get(s, False): add("P5 Inside-day continuation", s, "sector lagging KSE")
        if relief and r.big_up_day and r.above_ema50 and (by[s].close * by[s].volume).iloc[-21:-1].median() >= 5e7:
            add("P3 Relief day", s)
    exit_rows = []
    if run_scanners and by:
        sessions = sorted(d.date.unique())[-5:]
        H = _scanner_hits(by, kse, sessions)
        if len(H):
            for s, g in H.groupby("symbol"):
                names = set(g.scanner)
                if any(n.startswith("Wyckoff 1.0 READY") for n in names) and "Phase D A+ PRIME" in names:
                    add("P2 Wyckoff READY + Phase D PRIME", s, ", ".join(sorted(g.date.unique())))
            last3 = set(pd.to_datetime(sessions[-3:]).strftime("%Y-%m-%d"))
            E = H[H.date.isin(last3) & H.scanner.isin(["Bearish Engulfing SHORT", "Bearish Expansion Confirmed Breakdown",
                                                       "MACD+EMA200 Bearish SHORT", "Evening Star"])]
            for s, g in E.groupby("symbol"):
                exit_rows.append(dict(symbol=s, close=float(by[s].close.iloc[-1]), alerts=", ".join(sorted(set(g.scanner))),
                                      last_date=g.date.max(), evidence="lagged KSE-100 in 58-72% of cases (-1.4..-3.6% / 20d)",
                                      action="EXIT / AVOID"))
    # P4 + watchlist from the support module
    s1, s2 = SUP.scan(d[d.symbol.isin(by)], hourly)
    for r in s2:
        add("P4 Support -> EMA50 reclaim" if r["trigger"] == "RECLAIM_1D" else "P4 Support -> 20d breakout", r["symbol"],
            f"support {r['support_low']} ({r['support_tfs']}, tests {r['support_tests']}) {r.get('note', '')}".strip(),
            stop=r["stop"], support_tfs=r.get("support_tfs"))
    watch = pd.DataFrame(s1)
    if len(watch):
        watch["action"] = "WATCH - buy only on daily close above EMA50"
    order = list(STATS)
    B = pd.DataFrame(buy)
    if len(B):
        B["rank"] = B.strategy.map({k: i for i, k in enumerate(order)})
        B["arank"] = B.action.map(lambda a: 0 if a.startswith("BUY") else 1 if a.startswith("WATCH") else 2 if a.startswith("WAIT") else 3)
        B = B.sort_values(["arank", "rank", "risk_pct"], ascending=[True, True, False]).drop(columns=["rank", "arank"])
        B = B.drop_duplicates(["strategy", "symbol"]).reset_index(drop=True)
    X = pd.DataFrame(exit_rows)
    prof = profiles({s: by[s] for s in set(B.get("symbol", [])) | set(watch.get("symbol", [])) | set(X.get("symbol", []))},
                    kse, rets)
    B, watch, X = (attach_profile(t, prof) for t in (B, watch, X))
    return dict(session=session.date().isoformat(), regime=regime, breadth=float(adv.iloc[-1]) if len(adv) else np.nan,
                relief=relief, buy=B, watch=watch, exit=X, footprint=footprint_alerts(by))


def profiles(by, kse, rets=None, window=250):
    """Per-stock behaviour over the last `window` sessions.
    index_link: FOLLOWS KSE (corr>=0.6) / AGAINST KSE (closed up on >=35% of KSE -1% days) /
                INDEPENDENT (corr<0.25) / PARTIAL.  Persistent trait (0.60 rank-corr across periods).
    tech_follow: share of 20-day-high breakouts followed by a positive 10-day return vs KSE.
                 Shown for information only: it did NOT persist across periods (0.01).
    Market series = KSE-100 if given, else the median return of the liquid universe."""
    if not by:
        return {}
    if kse is not None and len(kse) > 60:
        m = kse.sort_index().pct_change()
    elif rets is not None:
        m = rets.median(axis=1)
    else:
        return {}
    out = {}
    for s, g in by.items():
        g = g.tail(window + 11).reset_index(drop=True)
        r = g.set_index("date").close.pct_change().clip(-.15, .15)
        x = pd.concat([r, m.reindex(r.index)], axis=1).dropna()
        if len(x) < 60:
            continue
        rho = x.iloc[:, 0].corr(x.iloc[:, 1])
        beta = np.cov(x.iloc[:, 0], x.iloc[:, 1])[0, 1] / x.iloc[:, 1].var()
        dn = x[x.iloc[:, 1] <= -0.01]
        up_dn = float((dn.iloc[:, 0] > 0).mean()) if len(dn) >= 8 else np.nan
        if up_dn == up_dn and up_dn >= 0.35:
            link = "AGAINST KSE"
        elif rho >= 0.6:
            link = "FOLLOWS KSE"
        elif rho < 0.25:
            link = "INDEPENDENT"
        else:
            link = "PARTIAL"
        mi = (1 + m.reindex(g.date).fillna(0)).cumprod().values
        c = g.close.values; hi20 = g.high.shift(1).rolling(20).max().values
        hits = [(c[i + 10] / c[i] - 1) - (mi[i + 10] / mi[i] - 1) > 0
                for i in range(20, len(g) - 10) if c[i] > hi20[i]]
        tf = float(np.mean(hits)) if len(hits) >= 5 else np.nan
        out[s] = dict(index_link=link, kse_corr=round(float(rho), 2), beta=round(float(beta), 2),
                      up_on_kse_down=None if up_dn != up_dn else round(up_dn * 100),
                      tech_follow=("n/a" if tf != tf else
                                   f"{'HIGH' if tf >= 0.6 else 'LOW' if tf < 0.4 else 'MEDIUM'} ({tf:.0%} of {len(hits)} breakouts) - not predictive"))
    return out


def attach_profile(df, prof):
    if df is None or not len(df):
        return df
    df = df.copy()
    for k in ("index_link", "kse_corr", "beta", "up_on_kse_down", "tech_follow"):
        df[k] = [prof.get(s, {}).get(k) for s in df.symbol]
    return df


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--daily", required=True); ap.add_argument("--indices"); ap.add_argument("--meetings")
    ap.add_argument("--titles"); ap.add_argument("--hourly"); ap.add_argument("--no-scanners", action="store_true")
    a = ap.parse_args()
    daily = pd.read_csv(a.daily)
    kse = None
    if a.indices:
        I = pd.read_csv(a.indices, parse_dates=["date"]); I["symbol"] = I.symbol.str.strip()
        kse = I[I.symbol == "KSE 100"].set_index("date").close
    mt = pd.read_csv(a.meetings) if a.meetings else None
    ti = pd.read_csv(a.titles) if a.titles else None
    hh = pd.read_pickle(a.hourly) if a.hourly else None
    out = compute(daily, kse, mt, ti, hh, run_scanners=not a.no_scanners)
    pd.set_option("display.width", 240); pd.set_option("display.max_colwidth", 60)
    print(f"Session {out['session']} | KSE-100 {out['regime']} | breadth {out['breadth']:.0%} | relief day {out['relief']}")
    for k in ("buy", "watch", "exit"):
        print(f"\n=== {k.upper()} ==="); print(out[k].to_string(index=False) if len(out[k]) else "none")


def index_links(daily, kse=None):
    """{SYMBOL: (index_link, kse_corr)} for every symbol with >= 80 sessions (used by the app and the PDF)."""
    d = daily.copy(); d["date"] = pd.to_datetime(d["date"])
    for c in ("close", "volume"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    by = {s: g.reset_index(drop=True) for s, g in d.dropna(subset=["close"]).sort_values(["symbol", "date"]).groupby("symbol")
          if len(g) >= 80}
    rets = pd.DataFrame({s: g.set_index("date").close.pct_change() for s, g in by.items()}) if by else None
    return {s: (v["index_link"], v["kse_corr"]) for s, v in profiles(by, kse, rets).items()}
