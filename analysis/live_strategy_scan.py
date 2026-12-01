"""Apply the validated strategies to the latest session.

Strategies (from the 2022-26 research, see analysis/*_05M_2026-12-01.csv):
  A  SQUEEZE breakout today (atr_contracting & brk_hi40 & big_up_day)            core
  B  Scanner pair within 5 sessions: Wyckoff 1.0 READY + Phase D A+ PRIME,
     or MACD+EMA200 Bullish + Morning Star
  C  RELIEF day (>=90% liquid stocks up after >=10% 10-day market fall)
  D  INSIDE-day continuation / IGNITION (secondary)
Filters: KSE-100 not bear; no results meeting in next 7 days; no ex-date in next
28 days (only already-announced); no PSX inquiry in last 30 days (titles file);
60-day median turnover >= --min-turnover.
Bearish alerts: Bearish Engulfing, Bearish Expansion Breakdown, MACD Bearish,
Evening Star in the last 3 sessions.
"""
import argparse, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from fingerprint_miner import signs_for_symbol


def main():
    ap = argparse.ArgumentParser()
    for k in ("prices", "indices", "meetings", "signals"): ap.add_argument("--" + k, required=True)
    ap.add_argument("--titles"); ap.add_argument("--min-turnover", type=float, default=5e5)
    a = ap.parse_args()
    px = pd.read_csv(a.prices, parse_dates=["date"]).sort_values(["symbol", "date"])
    today = px.date.max()
    I = pd.read_csv(a.indices, parse_dates=["date"]); I["symbol"] = I.symbol.str.strip()
    k = I[I.symbol == "KSE 100"].set_index("date").close
    e50, e200 = k.ewm(span=50).mean(), k.ewm(span=200).mean()
    regime = "BEAR" if (k.iloc[-1] < e50.iloc[-1] < e200.iloc[-1]) else ("BULL" if k.iloc[-1] > e50.iloc[-1] > e200.iloc[-1] else "CHOP")
    print(f"Session {today.date()} | KSE-100 {k.iloc[-1]:,.0f} | regime {regime} | 20d {k.iloc[-1]/k.iloc[-21]-1:+.1%}")
    bm = pd.read_csv(a.meetings, parse_dates=["meeting_date", "ex_date"])
    tit = pd.read_csv(a.titles, parse_dates=["date"]) if a.titles and os.path.exists(a.titles) else None

    f = pd.concat([signs_for_symbol(g) for _, g in px.groupby("symbol")], ignore_index=True)
    f["t60"] = (f._c * px.set_index(["symbol", "date"]).volume.reindex(pd.MultiIndex.from_frame(f[["symbol", "date"]])).values)
    f["t60"] = f.groupby("symbol").t60.transform(lambda s: s.shift(1).rolling(60, min_periods=20).median())
    liq = f[f.turn20 >= 5e7].groupby("date").agg(med=("ret1", "median"), adv=("ret1", lambda x: (x > 0).mean()))
    liq["idx"] = (1 + liq.med.fillna(0)).cumprod(); liq["dd10"] = liq.idx / liq.idx.rolling(10).max() - 1
    relief_today = bool(liq.adv.iloc[-1] >= 0.9 and liq.dd10.iloc[-2] <= -0.10)
    print(f"Breadth today {liq.adv.iloc[-1]:.0%} of liquid stocks up | relief day: {relief_today}")

    L = f[f.date == today].copy()
    L = L[L.t60 >= a.min_turnover]

    def flags(sym):
        b = bm[bm.symbol == sym]
        nxt = b[(b.meeting_date > today) & (b.meeting_date <= today + pd.Timedelta(days=7))]
        ex = b[(b.meeting_date <= today) & (b.ex_date > today) & (b.ex_date <= today + pd.Timedelta(days=28))]
        inq = 0
        if tit is not None:
            q = tit[(tit.symbol == sym) & (tit.category == "INQUIRY") & (tit.date > today - pd.Timedelta(days=30))]
            inq = len(q)
        last_res = b[(b.meeting_date <= today) & (b.meeting_date > today - pd.Timedelta(days=30))]
        notes = []
        if len(nxt): notes.append(f"RESULTS MEETING {nxt.meeting_date.min().date()}")
        if len(ex): notes.append(f"EX-DATE {ex.ex_date.min().date()}")
        if inq: notes.append("PSX INQUIRY <30d")
        if len(last_res): notes.append(f"results out {last_res.meeting_date.max().date()} (+)")
        blocked = bool(len(nxt) or len(ex) or inq or regime == "BEAR")
        return blocked, "; ".join(notes)

    rows = []
    for name, m in {"A SQUEEZE": L.atr_contracting & L.brk_hi40 & L.big_up_day,
                    "D INSIDE": L.higher_low & L.big_up_day & L.inside_day,
                    "D IGNITION": L.gap_up & L.ema_stack_bull & L.circuit_up}.items():
        for _, r in L[m].iterrows():
            bl, nt = flags(r.symbol)
            rows.append(dict(strategy=name, symbol=r.symbol, close=r._c, chg=r.ret1 * 100, blocked=bl, notes=nt))
    if relief_today:
        for _, r in L[L.big_up_day & L.above_ema50 & (L.turn20 >= 5e7)].iterrows():
            bl, nt = flags(r.symbol); rows.append(dict(strategy="C RELIEF", symbol=r.symbol, close=r._c, chg=r.ret1 * 100, blocked=bl, notes=nt))

    S = pd.read_csv(a.signals, parse_dates=["date"])
    days = np.sort(px.date.unique()); recent5 = set(days[-5:]); recent3 = set(days[-3:])
    R = S[S.date.isin(recent5)]
    pairs = [("Wyckoff 1.0 READY", "Phase D A+ PRIME"), ("MACD+EMA200 Bullish BUY", "Morning Star")]
    for s, g in R.groupby("symbol"):
        names = set(g.scanner)
        for p, q in pairs:
            if any(n.startswith(p) for n in names) and q in names:
                c = px[(px.symbol == s)].iloc[-1]
                t60 = L.set_index("symbol").t60.get(s, np.nan)
                if pd.notna(t60) and t60 < a.min_turnover: continue
                bl, nt = flags(s)
                rows.append(dict(strategy=f"B {p.split()[0]}+{q.split()[0]}", symbol=s, close=c.close,
                                 chg=np.nan, blocked=bl, notes=nt))
    out = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    if len(out):
        out = out.sort_values(["blocked", "strategy"])
        print("\n=== BUY candidates (blocked=True means a filter says wait) ===")
        print(out.round(2).to_string(index=False))
    else:
        print("\nNo strategy signals today.")
    B = S[S.date.isin(recent3) & S.scanner.isin(["Bearish Engulfing SHORT", "Bearish Expansion Confirmed Breakdown",
                                                  "MACD+EMA200 Bearish SHORT", "Evening Star"])]
    print("\n=== EXIT / AVOID alerts (last 3 sessions) ===")
    print(B.groupby("symbol").scanner.agg(lambda x: ", ".join(sorted(set(x)))).to_string() if len(B) else "none")


if __name__ == "__main__":
    main()
