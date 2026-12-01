"""Support zone + confirmation entries (1h / 4h / 1d), noise removed.

Uses the per-session support states dumped by support_zone_backtest.py --dump-all
(tf, tests, sup_lo, pos). A stock is "on support" for a TF on a session when
tests>=1 and pos<=0.35 (corrected v2 definition; SUPPORT_2+ = tests>=2).

Triggers on session t (entry next open):
  RECLAIM  TF close crosses back above its EMA50 on t (below on t-1), and the stock was on
           support on that TF in the prior 10 sessions; close <= support_low*1.08 (move just started)
  SQUEEZE  daily squeeze breakout (atr_contracting & brk_hi40 & big_up_day) on t, stock on
           support (any TF) in prior 10 sessions
  BREAK20  daily close > prior 20-session high on t, stock on support (any TF) in prior 10 sessions
Baselines: the same trigger with NO support in the prior 10 sessions.
Exits:  STD  = -10% stop / +20% target / 20 bars (integrated_backtest.simulate)
        SUPP = stop on a daily close below support_low*0.99, +20% target, 20 bars, 0.35% cost
"""
import argparse, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from fingerprint_miner import signs_for_symbol
from integrated_backtest import calendar_flags, inquiry_flag, simulate

COST = 0.0035


def supp_trade(g, i, slo):
    if i + 21 >= len(g): return np.nan
    o, h, pc = g.open[i + 1], g.high[i + 1], g.close[i]
    if o <= 0 or (o >= h and o >= pc * 1.095): return np.nan
    for j in range(i + 1, i + 21):
        if g.high[j] >= o * 1.20: return 0.20 - COST
        if g.close[j] < slo * 0.99: return g.close[j] / o - 1 - COST
    return g.close[i + 20] / o - 1 - COST


def main():
    ap = argparse.ArgumentParser()
    for k in ("states", "hourly", "prices", "indices", "meetings"): ap.add_argument("--" + k, required=True)
    ap.add_argument("--titles"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    St = pd.read_csv(a.states, parse_dates=["date"])
    St = St[(St.tests >= 1) & (St.pos <= 0.35)]
    px = pd.read_csv(a.prices, parse_dates=["date"]).sort_values(["symbol", "date"])
    H = pd.read_pickle(a.hourly).sort_values(["symbol", "ts"]); H["d"] = H.ts.dt.normalize()
    I = pd.read_csv(a.indices, parse_dates=["date"]); I["symbol"] = I.symbol.str.strip()
    k = I[I.symbol == "KSE 100"].set_index("date").close
    e50, e200 = k.ewm(span=50).mean(), k.ewm(span=200).mean(); kbear = (k < e50) & (e50 < e200)
    bm = pd.read_csv(a.meetings, parse_dates=["meeting_date", "ex_date"])
    tit = pd.read_csv(a.titles, parse_dates=["date"]) if a.titles and os.path.exists(a.titles) else None
    Hs = {s: g for s, g in H.groupby("symbol")}
    Ss = {s: g for s, g in St.groupby("symbol")}
    rows = []
    for s, d in px.groupby("symbol"):
        d = d.reset_index(drop=True)
        if len(d) < 150: continue
        f = signs_for_symbol(d)
        t60 = (d.close * d.volume).shift(1).rolling(60, min_periods=20).median()
        above = {"1d": (d.close > d.close.ewm(span=50, adjust=False).mean()).values}
        g = Hs.get(s)
        if g is not None and len(g) > 400:
            g = g.reset_index(drop=True); g["e"] = g.c.ewm(span=50, adjust=False).mean()
            g["half"] = np.where(g.ts.dt.hour < 13, 0, 1)
            h4 = g.groupby(["d", "half"]).agg(c=("c", "last")).reset_index(); h4["e"] = h4.c.ewm(span=50, adjust=False).mean()
            a1 = g.groupby("d").apply(lambda x: x.c.iloc[-1] > x.e.iloc[-1])
            a4 = h4.groupby("d").apply(lambda x: x.c.iloc[-1] > x.e.iloc[-1])
            above["1h"] = d.date.map(a1).values; above["4h"] = d.date.map(a4).values
        st = Ss.get(s, pd.DataFrame(columns=St.columns))
        dates = d.date.values
        sq = (f.atr_contracting & f.brk_hi40 & f.big_up_day).values
        b20 = f.brk_hi20.values
        for i in range(70, len(d) - 21):
            if not (t60.iloc[i] >= 5e5): continue
            w0, w1 = dates[i - 10], dates[i - 1]
            prior = st[(st.date >= w0) & (st.date <= w1)]
            c = d.close.iloc[i]
            for tf, ab in above.items():
                x0, x1 = ab[i - 1], ab[i]
                if x0 is None or x1 is None or (isinstance(x0, float) and np.isnan(x0)) or (isinstance(x1, float) and np.isnan(x1)):
                    continue
                if bool(x1) and not bool(x0):
                    p = prior[prior.tf == tf]
                    if len(p):
                        slo = p.sup_lo.iloc[-1]
                        if c <= slo * 1.08:
                            rows.append((s, dates[i], f"RECLAIM_{tf}", "SUPPORT", int(p.tests.max() >= 2), slo))
                    else:
                        rows.append((s, dates[i], f"RECLAIM_{tf}", "NO_SUPPORT", 0, d.low.iloc[i - 10:i + 1].min()))
            for name, m in (("SQUEEZE", sq), ("BREAK20", b20)):
                if m[i]:
                    if len(prior):
                        rows.append((s, dates[i], name, "SUPPORT", int(prior.tests.max() >= 2), prior.sup_lo.iloc[-1]))
                    else:
                        rows.append((s, dates[i], name, "NO_SUPPORT", 0, d.low.iloc[i - 10:i + 1].min()))
    E = pd.DataFrame(rows, columns=["symbol", "date", "trigger", "ctx", "tests2", "sup_lo"])
    E["date"] = pd.to_datetime(E.date)
    E = E.sort_values(["symbol", "trigger", "ctx", "date"])
    E = E[E.groupby(["symbol", "trigger", "ctx"]).date.diff().dt.days.fillna(999) > 14].reset_index(drop=True)
    E["std"], _ = simulate(E, px, bm)
    P = {s: g.reset_index(drop=True) for s, g in px.groupby("symbol")}
    E["supp"] = [supp_trade(P[r.symbol], P[r.symbol].date.searchsorted(r.date), r.sup_lo) for r in E.itertuples()]
    E["kse_ok"] = ~E.date.map(kbear).fillna(False).astype(bool)
    E["no_exdate"], E["no_results"] = calendar_flags(E, bm)
    E["no_inquiry"], _ = inquiry_flag(E, tit)
    E["clean"] = E.kse_ok & E.no_exdate & E.no_results & E.no_inquiry
    E.to_csv(a.out, index=False)
    C = E[E.clean].dropna(subset=["std"])
    f = lambda x: pd.Series({"trades": len(x), "STD_win": (x["std"] > 0).mean(), "STD_avg%": x["std"].mean() * 100,
                             "SUPPSTOP_win": (x.supp > 0).mean(), "SUPPSTOP_avg%": x.supp.mean() * 100})
    pd.set_option("display.width", 220)
    print("=== NOISE REMOVED: trigger x context ===")
    print(C.groupby(["trigger", "ctx"]).apply(f).round(3).to_string())
    print("\n=== SUPPORT tested 2+ times only ===")
    print(C[(C.ctx == "SUPPORT") & (C.tests2 == 1)].groupby("trigger").apply(f).round(3).to_string())
    C = C.assign(period=np.where(C.date < "2025-07-01", "A: to Jun-2025", "B: Jul-2025 on"))
    print("\n=== by period (SUPPORT context) ===")
    print(C[C.ctx == "SUPPORT"].groupby(["trigger", "period"]).apply(f).round(3).to_string())


if __name__ == "__main__":
    main()
