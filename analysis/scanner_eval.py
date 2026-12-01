"""Evaluate the repo's automated scanners (replayed by scanner_signals.py) with
noise removed, realistic execution, out-of-sample split, within-stock consistency
and scanner COMBINATIONS (2+ scanners firing on the same stock within 5 days).

BULL signals -> long trade (next open, -10%/+20%/20 bars, 0.35% cost, dividends added,
                locked upper-circuit entries skipped)   [same simulator as integrated_backtest]
BEAR signals -> "avoid/exit" quality: 20-day return vs KSE-100 after the signal
                (success = stock under-performs the index)

Noise filters (known at signal time): kse_ok, no_results (7d), no_exdate (28d), no_inquiry (30d, Jul-2025+)
"""
import argparse, itertools, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from integrated_backtest import calendar_flags, inquiry_flag, simulate, stats, SPLIT


def main():
    ap = argparse.ArgumentParser()
    for k in ("signals", "prices", "indices", "meetings"): ap.add_argument("--" + k, required=True)
    ap.add_argument("--titles"); ap.add_argument("--watchlist"); ap.add_argument("--out", required=True)
    ap.add_argument("--min-turnover", type=float, default=2e6, help="median daily PKR turnover over the 60 days before the signal")
    a = ap.parse_args()
    px = pd.read_csv(a.prices, parse_dates=["date"]).sort_values(["symbol", "date"])
    I = pd.read_csv(a.indices, parse_dates=["date"]); I["symbol"] = I.symbol.str.strip()
    k = I[I.symbol == "KSE 100"].set_index("date").close
    e50, e200 = k.ewm(span=50).mean(), k.ewm(span=200).mean(); bear = (k < e50) & (e50 < e200)
    bm = pd.read_csv(a.meetings, parse_dates=["meeting_date", "ex_date"])
    tit = pd.read_csv(a.titles, parse_dates=["date"]) if a.titles and os.path.exists(a.titles) else None
    S = pd.read_csv(a.signals, parse_dates=["date"])
    S = S[S.symbol.isin(set(px.symbol))].sort_values(["scanner", "side", "symbol", "date"])
    # one signal per scanner/side/symbol per 28 days
    S = S[S.groupby(["scanner", "side", "symbol"]).date.diff().dt.days.fillna(999) > 28].reset_index(drop=True)
    # liquidity judged AT SIGNAL TIME (60-day median turnover before the signal), not over 5 years
    px["t60"] = (px.close * px.volume).groupby(px.symbol).transform(lambda s: s.shift(1).rolling(60, min_periods=20).median())
    S = S.merge(px[["symbol", "date", "t60"]], on=["symbol", "date"], how="left")
    S = S[S.t60 >= a.min_turnover].reset_index(drop=True)
    S["kse_ok"] = ~S.date.map(bear).fillna(False).astype(bool)
    S["no_exdate"], S["no_results"] = calendar_flags(S, bm)
    S["no_inquiry"], _ = inquiry_flag(S, tit)
    S["clean"] = S.kse_ok & S.no_exdate & S.no_results & S.no_inquiry
    # BULL trades
    B = S[S.side == "BULL"].copy(); B["net"], B["held"] = simulate(B, px, bm)
    # BEAR quality: 20d excess vs KSE
    k20 = k.shift(-20) / k - 1
    close = px.set_index(["symbol", "date"]).close
    def fwd(s, d):
        g = px[px.symbol == s]; i = g.date.searchsorted(d)
        return g.close.iloc[i + 20] / g.close.iloc[i] - 1 - k20.get(d, np.nan) if i + 20 < len(g) else np.nan
    R = S[S.side == "BEAR"].copy(); R["ex20"] = [fwd(s, d) for s, d in zip(R.symbol, R.date)]
    wl = set(open(a.watchlist).read().split()) if a.watchlist else set()
    pd.set_option("display.width", 230)
    f = lambda x: pd.Series(stats(x))

    print("=== BULL scanners: realistic long trades (net of costs) ===")
    rows = []
    for sc, g in B.groupby("scanner"):
        g = g.dropna(subset=["net"])
        for lab, m in [("raw", np.ones(len(g), bool)), ("clean", g.clean.values)]:
            for per, pm in [("2022-24", g.date < SPLIT), ("2025-26", g.date >= SPLIT), ("all", np.ones(len(g), bool))]:
                st = stats(g.net[m & np.asarray(pm)])
                rows.append(dict(scanner=sc, noise=lab, period=per, **st))
    T = pd.DataFrame(rows)
    piv = T[T.period != "all"].pivot_table(index="scanner", columns=["noise", "period"], values=["n", "win", "avg"]).round(2)
    print(piv.to_string())
    T.to_csv(a.out, index=False)

    print("\n=== BEAR scanners: does the stock lag KSE-100 over the next 20 days? ===")
    print(R.dropna(subset=["ex20"]).groupby(["scanner", "clean"]).ex20.agg(
        n="count", lag_rate=lambda x: (x < 0).mean(), avg_vs_kse=lambda x: x.mean() * 100).round(2).to_string())

    print("\n=== Noise effect, all BULL scanners pooled ===")
    for c in ("kse_ok", "no_results", "no_exdate", "no_inquiry"):
        x1, x0 = stats(B.net[B[c]]), stats(B.net[~B[c]])
        print(f"  {c:11} pass n={x1['n']:5} win {x1['win']:.0%} avg {x1['avg']:+.2f}% | fail n={x0['n']:4} "
              f"win {x0['win'] if x0['n'] else np.nan:.0%} avg {x0['avg'] if x0['n'] else np.nan:+.2f}%")

    print("\n=== COMBINATIONS: 2 different BULL scanners on the same stock within 5 days (clean) ===")
    C = B[B.clean].dropna(subset=["net"])[["scanner", "symbol", "date", "net"]]
    pairs = []
    for s, g in C.groupby("symbol"):
        g = g.sort_values("date").values
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                if (g[j][2] - g[i][2]).days > 7: break
                if g[i][0] != g[j][0]:
                    pairs.append((" + ".join(sorted([g[i][0], g[j][0]])), s, g[j][2], g[j][3]))
    P = pd.DataFrame(pairs, columns=["combo", "symbol", "date", "net"]).drop_duplicates(["combo", "symbol", "date"])
    if len(P):
        pc = P.groupby("combo").net.agg(n="count", win=lambda x: (x > 0).mean(), avg=lambda x: x.mean() * 100)
        pc["test_n"] = P[P.date >= SPLIT].groupby("combo").net.count()
        pc["test_avg"] = P[P.date >= SPLIT].groupby("combo").net.mean() * 100
        print(pc[pc.n >= 5].sort_values("avg", ascending=False).round(2).to_string())
        single = stats(C.net); print(f"  (single-scanner clean baseline: n={single['n']} win {single['win']:.0%} avg {single['avg']:+.2f}%)")

    print("\n=== WITHIN-STOCK consistency (clean BULL trades): same stock+scanner, 2022-24 vs 2025-26 ===")
    W = B[B.clean].dropna(subset=["net"]).assign(per=lambda d: np.where(d.date < SPLIT, "A", "B"))
    w = W.groupby(["symbol", "scanner", "per"]).net.mean().unstack("per").dropna()
    if len(w):
        print(f"  pairs in both periods: {len(w)} | corr A vs B: {w.A.corr(w.B):+.2f} | "
              f"profitable A -> still profitable B: {((w.A>0)&(w.B>0)).sum()}/{(w.A>0).sum()}")
    stock = W.groupby(["symbol", "per"]).net.mean().unstack("per").dropna()
    if len(stock):
        print(f"  per STOCK (all scanners): stocks {len(stock)} | corr A vs B: {stock.A.corr(stock.B):+.2f}")
        cnt = W.groupby("symbol").net.agg(n="count", win=lambda x: (x > 0).mean(), avg=lambda x: x.mean() * 100)
        cnt = cnt.join(stock.rename(columns={"A": "avgA", "B": "avgB"}) * 100)
        cnt["watchlist"] = cnt.index.isin(wl)
        print("\n  stocks where scanners worked in BOTH periods (>=6 trades):")
        print(cnt[(cnt.n >= 6) & (cnt.avgA > 0) & (cnt.avgB > 0)].sort_values("avg", ascending=False).round(2).head(20).to_string())
        print("\n  stocks where scanners failed in BOTH periods (>=6 trades):")
        print(cnt[(cnt.n >= 6) & (cnt.avgA <= 0) & (cnt.avgB <= 0)].sort_values("avg").round(2).head(20).to_string())
        cnt.to_csv(a.out.replace(".csv", "_by_stock.csv"))


if __name__ == "__main__":
    main()
