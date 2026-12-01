"""Backtest of the corrected support-zone setup (v2) on 1h, 4h and 1d, noise removed.

Setup on timeframe TF, evaluated at each session close:
  - close < EMA50(TF)
  - close in the bottom 35% of its 3-month (90 calendar days) daily low-high range
  - close inside accumulation zones on TF: runs of >=10 consecutive TF closes within a
    2% band, ended 3+ sessions ago and within 90 days; zone tested >= MIN_TESTS times
    (zones whose end-times are >=5 days apart). Support band = median zone low/high.
Outcomes (entry = next session open):
  success  : +5% reached before a daily close below support_low*0.99, within 20 sessions
  trade    : realistic -10%/+20%/20-bar trade (integrated_backtest.simulate, costs, circuits, dividends)
  ex10/ex20: return vs KSE-100
Noise: KSE-100 not bear, no results meeting next 7d, no ex-date next 28d, no PSX inquiry prior 30d.
Combos: same stock had a BULL scanner signal (scanner_signals.csv) in the prior 5 sessions,
and cross-timeframe confluence (e.g. 1h+4h).
Baselines: (a) below-EMA50 & bottom-35% but NOT on support, (b) all stock-sessions.
"""
import argparse, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from zone_ema_test import boxes
from integrated_backtest import calendar_flags, inquiry_flag, simulate, stats


def visits(ends):
    n, last = 0, None
    for x in sorted(ends):
        if last is None or (x - last) >= np.timedelta64(5, "D"):
            n += 1; last = x
    return n


def main():
    ap = argparse.ArgumentParser()
    for k in ("hourly", "prices", "indices", "meetings", "signals"): ap.add_argument("--" + k, required=True)
    ap.add_argument("--titles"); ap.add_argument("--out", required=True)
    ap.add_argument("--min-turnover", type=float, default=5e5)
    ap.add_argument("--dump-all", help="write every stock-session support state (no outcomes) and exit")
    a = ap.parse_args()
    H = pd.read_pickle(a.hourly).sort_values(["symbol", "ts"]); H["d"] = H.ts.dt.normalize()
    px = pd.read_csv(a.prices, parse_dates=["date"]).sort_values(["symbol", "date"])
    I = pd.read_csv(a.indices, parse_dates=["date"]); I["symbol"] = I.symbol.str.strip()
    k = I[I.symbol == "KSE 100"].set_index("date").close
    e50, e200 = k.ewm(span=50).mean(), k.ewm(span=200).mean(); kbear = (k < e50) & (e50 < e200)
    bm = pd.read_csv(a.meetings, parse_dates=["meeting_date", "ex_date"])
    tit = pd.read_csv(a.titles, parse_dates=["date"]) if a.titles and os.path.exists(a.titles) else None
    Hs = {s: g.reset_index(drop=True) for s, g in H.groupby("symbol")}
    rows = []
    for s, d in px.groupby("symbol"):
        d = d.reset_index(drop=True)
        if len(d) < 150: continue
        d["t60"] = (d.close * d.volume).shift(1).rolling(60, min_periods=20).median()
        d["ema1d"] = d.close.ewm(span=50, adjust=False).mean()
        tf = {"1d": (d.close.values, d.date.values, d.ema1d.values, d.date.values)}
        g = Hs.get(s)
        if g is not None and len(g) > 400:
            g["e"] = g.c.ewm(span=50, adjust=False).mean()
            g["half"] = np.where(g.ts.dt.hour < 13, 0, 1)
            h4 = g.groupby(["d", "half"]).agg(ts=("ts", "last"), c=("c", "last")).reset_index()
            h4["e"] = h4.c.ewm(span=50, adjust=False).mean()
            # value of TF series at each session's last bar
            last1 = g.groupby("d").agg(c=("c", "last"), e=("e", "last"))
            last4 = h4.groupby("d").agg(c=("c", "last"), e=("e", "last"))
            tf["1h"] = (g.c.values, g.ts.values, last1, None)
            tf["4h"] = (h4.c.values, h4.ts.values, last4, None)
        B = {name: boxes(pd.Series(v[0]), v[1]) for name, v in tf.items()}
        for name in B: B[name]["end"] = pd.to_datetime(B[name]["end"]).dt.normalize()
        dates = d.date.values
        for i in range(70, len(d) - 21):
            if not (d.t60.iloc[i] >= a.min_turnover): continue
            D = dates[i]; c = d.close.iloc[i]
            w = d.iloc[max(0, i - 63):i + 1]; lo3, hi3 = w.low.min(), w.high.max()
            pos = (c - lo3) / (hi3 - lo3) if hi3 > lo3 else 1.0
            for name in tf:
                if name == "1d":
                    below = c < d.ema1d.iloc[i]
                else:
                    lastv = tf[name][2]
                    if D not in lastv.index: continue
                    below = lastv.at[D, "c"] < lastv.at[D, "e"]
                if not below or pos > 0.35:
                    if below:
                        rows.append((s, D, name, 0, np.nan, pos))
                    continue
                bb = B[name]
                z = bb[(bb.end >= D - np.timedelta64(90, "D")) & (bb.end <= dates[i - 3]) &
                       (bb.lo * 0.995 <= c) & (c <= bb.hi * 1.005)]
                n = visits(z.end.values) if len(z) else 0
                rows.append((s, D, name, n, z.lo.median() if n else np.nan, pos))
    E = pd.DataFrame(rows, columns=["symbol", "date", "tf", "tests", "sup_lo", "pos"])
    E["date"] = pd.to_datetime(E.date)
    E["setup"] = np.select([(E.pos <= 0.35) & (E.tests >= 2), (E.pos <= 0.35) & (E.tests == 1), (E.pos <= 0.35)],
                           ["SUPPORT_2+", "SUPPORT_1", "BOTTOM_NO_ZONE"], "BELOW_EMA_MIDRANGE")
    if a.dump_all:
        E.to_csv(a.dump_all, index=False); print("dumped", len(E), "stock-session states"); return
    E = E.sort_values(["symbol", "tf", "setup", "date"])
    E = E[E.groupby(["symbol", "tf", "setup"]).date.diff().dt.days.fillna(999) > 14].reset_index(drop=True)
    # outcomes on daily bars
    P = {s: g.reset_index(drop=True) for s, g in px.groupby("symbol")}
    succ, ex10, ex20 = [], [], []
    for r in E.itertuples():
        g = P[r.symbol]; i = g.date.searchsorted(r.date)
        if i + 21 >= len(g): succ.append(np.nan); ex10.append(np.nan); ex20.append(np.nan); continue
        e = g.open[i + 1]; slo = r.sup_lo if r.sup_lo == r.sup_lo else g.close[i] * 0.95
        ok = 0
        for j in range(i + 1, i + 21):
            if g.high[j] >= e * 1.05: ok = 1; break
            if g.close[j] < slo * 0.99: break
        kx = lambda n: k.asof(g.date[i + n]) / k.asof(g.date[i]) - 1
        succ.append(ok); ex10.append(g.close[i + 10] / e - 1 - kx(10)); ex20.append(g.close[i + 20] / e - 1 - kx(20))
    E["success"], E["ex10"], E["ex20"] = succ, ex10, ex20
    E = E.dropna(subset=["success"]).reset_index(drop=True)
    E["net"], _ = simulate(E, px, bm)
    E["kse_ok"] = ~E.date.map(kbear).fillna(False).astype(bool)
    E["no_exdate"], E["no_results"] = calendar_flags(E, bm)
    E["no_inquiry"], _ = inquiry_flag(E, tit)
    E["clean"] = E.kse_ok & E.no_exdate & E.no_results & E.no_inquiry
    # combos with scanners (prior 5 sessions incl. today)
    S = pd.read_csv(a.signals, parse_dates=["date"]); S = S[S.side == "BULL"]
    Sg = {s: g for s, g in S.groupby("symbol")}
    def scn(r):
        g = Sg.get(r.symbol)
        if g is None: return ""
        x = g[(g.date <= r.date) & (g.date > r.date - pd.Timedelta(days=8))]
        return "|".join(sorted(set(x.scanner)))
    E["scanners"] = E.apply(scn, axis=1)
    E.to_csv(a.out, index=False)

    f = lambda x: pd.Series({"events": len(x), "success_5pct_before_break": x.success.mean(),
                             "trade_win": (x.net > 0).mean(), "trade_avg%": x.net.mean() * 100,
                             "vs_KSE_10d%": x.ex10.mean() * 100, "vs_KSE_20d%": x.ex20.mean() * 100})
    pd.set_option("display.width", 230)
    for lab, X in [("RAW", E), ("NOISE REMOVED", E[E.clean])]:
        print(f"\n######## {lab} ########")
        print(X.groupby(["tf", "setup"]).apply(f).round(3).to_string())
    C = E[E.clean]
    sup = C[C.setup == "SUPPORT_2+"]
    print("\n######## CROSS-TIMEFRAME (noise removed, SUPPORT_2+ on several TFs same stock within 3 days) ########")
    key = sup.groupby(["symbol"]).apply(lambda g: g).reset_index(drop=True)
    multi = []
    for s, g in sup.groupby("symbol"):
        g = g.sort_values("date").values
        for idx, row in enumerate(g):
            tfs = {row[2]} | {o[2] for o in g if abs((o[1] - row[1]).days) <= 3}
            multi.append((s, row[1], row[2], "+".join(sorted(tfs))))
    M = pd.DataFrame(multi, columns=["symbol", "date", "tf", "tfs"])
    sup = sup.merge(M, on=["symbol", "date", "tf"], how="left")
    print(sup.drop_duplicates(["symbol", "date"]).groupby("tfs").apply(f).round(3).to_string())
    print("\n######## COMBINED WITH SCANNERS (noise removed, SUPPORT_2+ any TF, scanner in prior ~5 sessions) ########")
    sup1 = sup.drop_duplicates(["symbol", "date"])
    sup1["any_scanner"] = sup1.scanners != ""
    print(sup1.groupby("any_scanner").apply(f).round(3).to_string())
    rows = []
    for sc in sorted({x for v in sup1.scanners for x in v.split("|") if x}):
        x = sup1[sup1.scanners.str.contains(sc, regex=False)]
        if len(x) >= 8: rows.append(pd.concat([pd.Series({"scanner": sc}), f(x)]))
    if rows: print(pd.DataFrame(rows).sort_values("trade_avg%", ascending=False).round(3).to_string(index=False))
    print("\n######## by period (noise removed, SUPPORT_2+) ########")
    sup1["period"] = np.where(sup1.date < "2025-07-01", "to Jun-2025", "Jul-2025 on")
    print(sup1.groupby(["tf", "period"]).apply(f).round(3).to_string())


if __name__ == "__main__":
    main()
