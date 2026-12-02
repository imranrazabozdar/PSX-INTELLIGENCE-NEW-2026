"""5-minute intraday footprint of engine signals + next-morning confirmation entry (offline research, Jun-2024+).

Signal day t (5-minute bars, PKT session):
  gap           open / previous close - 1
  first30_share share of the day's volume in the first 30 minutes
  last60_share  share in the last 60 minutes
  vwap_close    close / session VWAP - 1;  above_vwap_time = share of bars closing above the running VWAP
  close_loc     (close - low) / (high - low);  fade = (high - close) / high
  late_drift    return over the last 60 minutes
  waves         number of 5-min bars with volume >= 3x the day's median bar volume AND close > open (buying waves)
  sell_waves    same with close < open
  lock_minutes  minutes traded at the day's high when the day closed >= +9% (circuit lock); lock_early = locked before 10:30
Next morning t+1, first 30 minutes (09:30-10:00):
  held_prior_high  lowest price of the first 30 min >= signal-day high (BGL 2-Dec: dipped to 9.31, held above 9.28)
  held_prior_close lowest price >= signal-day close
  go               close at 10:00 >= t+1 open (gap-and-go, not gap-and-fade)
Entries compared (exit = daily close of t+14, 0.35% cost):
  OPEN   current rule, t+1 open (skip if locked at the upper circuit)
  CONF   buy at the t+1 10:00 price ONLY if held_prior_close and go; otherwise no trade
  CONF+  same but requires held_prior_high
Method: (A) winners (>= +15%) vs losers (<= -8%) feature comparison; (B) forward buckets split H1 (to Jun-2025) vs
H2 (Jul-2025+); (C) entry comparison per half and per family; (D) chance check: random 'confirmation' with the same
take-rate, 200 draws.
"""
import argparse
import glob
import os

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MID = pd.Timestamp("2025-07-01")
COST = 0.0035


def day_features(b):
    """b: 5-min bars of one symbol (ts,o,h,l,c,v). Returns one row per session."""
    b = b.sort_values("ts").copy()
    b["d"] = b.ts.dt.normalize()
    b["tp"] = (b.h + b.l + b.c) / 3
    rows = []
    prev_close = np.nan
    for d, g in b.groupby("d", sort=True):
        g = g[g.v.notna()]
        if len(g) < 12:
            prev_close = g.c.iloc[-1] if len(g) else prev_close
            continue
        v = g.v.values; tot = v.sum()
        if tot <= 0:
            prev_close = g.c.iloc[-1]; continue
        t0 = g.ts.iloc[0]
        first30 = g[g.ts < t0 + pd.Timedelta(minutes=30)]
        last60 = g[g.ts >= g.ts.iloc[-1] - pd.Timedelta(minutes=55)]
        cumv = np.cumsum(v); vwap_run = np.cumsum(g.tp.values * v) / np.where(cumv > 0, cumv, np.nan)
        hi, lo, cl, op = g.h.max(), g.l.min(), g.c.iloc[-1], g.o.iloc[0]
        med = np.median(v[v > 0]) if (v > 0).any() else 0
        big = v >= 3 * med if med > 0 else np.zeros(len(v), bool)
        dret = cl / prev_close - 1 if prev_close == prev_close and prev_close > 0 else np.nan
        at_high = (g.h >= hi * 0.9995) & (g.l >= hi * 0.9995)
        lock_min = int(at_high.sum()) * 5 if (dret == dret and dret >= 0.09) else 0
        first_lock = g.ts[at_high].min() if lock_min else pd.NaT
        rows.append(dict(date=d, open_=op, high_=hi, low_=lo, close_=cl, gap=op / prev_close - 1 if prev_close == prev_close and prev_close > 0 else np.nan,
                         dret=dret, first30_share=first30.v.sum() / tot, last60_share=last60.v.sum() / tot,
                         vwap_close=cl / vwap_run[-1] - 1 if vwap_run[-1] == vwap_run[-1] else np.nan,
                         above_vwap_time=float(np.nanmean(g.c.values > vwap_run)),
                         close_loc=(cl - lo) / (hi - lo) if hi > lo else 1.0, fade=(hi - cl) / hi,
                         late_drift=cl / last60.o.iloc[0] - 1, waves=int((big & (g.c.values > g.o.values)).sum()),
                         sell_waves=int((big & (g.c.values < g.o.values)).sum()), lock_minutes=lock_min,
                         lock_early=bool(lock_min and first_lock < t0 + pd.Timedelta(minutes=60)),
                         m30_low=first30.l.min(), m30_close=first30.c.iloc[-1], m30_open=first30.o.iloc[0]))
        prev_close = cl
    return pd.DataFrame(rows)


def stats(x):
    x = x.dropna()
    return pd.Series({"n": len(x), "win": (x > 0).mean() if len(x) else np.nan,
                      "median%": x.median() * 100 if len(x) else np.nan, "mean%": x.mean() * 100 if len(x) else np.nan})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--m5-dir", required=True)
    ap.add_argument("--trades", default=os.path.join(ROOT, "data", "backtest_results", "all_factor_trades.csv"))
    ap.add_argument("--prices", required=True)
    ap.add_argument("--report", default=os.path.join(ROOT, "docs", "intraday_m5_footprint_report.md"))
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "backtest_results", "intraday_m5_signals.csv"))
    a = ap.parse_args(argv)
    T = pd.read_csv(a.trades, parse_dates=["date"])
    for c in ("F_results_7d", "F_exdate_28d", "F_inquiry_30d"):
        T[c] = T[c].fillna(False).astype(bool)
    T = T[~(T.F_results_7d | T.F_exdate_28d | T.F_inquiry_30d) & (T.date >= "2024-06-25")]
    px = pd.read_csv(a.prices, parse_dates=["date"]).sort_values(["symbol", "date"])
    P = {s: g.reset_index(drop=True) for s, g in px.groupby("symbol")}
    feats, nxt = [], []
    for f in sorted(glob.glob(os.path.join(a.m5_dir, "*.pkl"))):
        s = os.path.basename(f)[:-4]
        if s not in set(T.symbol):
            continue
        df = day_features(pd.read_pickle(f))
        if df.empty:
            continue
        df["symbol"] = s
        # next-morning fields shifted back onto the signal day
        df["n_open"] = df.open_.shift(-1); df["n_m30_low"] = df.m30_low.shift(-1); df["n_m30_close"] = df.m30_close.shift(-1)
        df["n_date"] = df.date.shift(-1)
        feats.append(df)
    F = pd.concat(feats, ignore_index=True)
    X = T.merge(F, on=["symbol", "date"], how="inner")
    X["held_prior_high"] = X.n_m30_low >= X.high_ * 0.999
    X["held_prior_close"] = X.n_m30_low >= X.close_ * 0.999
    X["go"] = X.n_m30_close >= X.n_open
    # exits at daily close t+14 (same as net_t14) for the CONF entries
    def exit_close(r):
        g = P.get(r.symbol)
        if g is None:
            return np.nan
        i = g.date.searchsorted(r.date)
        return g.close[i + 14] if i + 14 < len(g) else np.nan
    X["exit14"] = [exit_close(r) for r in X.itertuples()]
    X["conf_ret"] = X.exit14 / X.n_m30_close - 1 - COST
    X["half"] = np.where(X.date < MID, "H1 to Jun-25", "H2 Jul-25+")
    y = "net_t14"
    X.to_csv(a.out, index=False)
    L = ["# 5-minute intraday footprint of engine signals + next-morning confirmation entry", "",
         f"{len(X):,} noise-removed engine signals with 5-minute coverage (Jun-2024..Nov-2026). Exit = daily close t+14, 0.35% cost.", ""]
    win, lose = X[X[y] >= 0.15], X[X[y] <= -0.08]
    L += ["## A. Reverse engineering: big winners (>= +15%) vs clear losers (<= -8%)", "", f"Winners {len(win):,}, losers {len(lose):,}.", "",
          "| Signal-day feature | Winners median | Losers median |", "|---|---|---|"]
    for f in ("gap", "dret", "first30_share", "last60_share", "vwap_close", "above_vwap_time", "close_loc", "fade", "late_drift", "waves", "sell_waves", "lock_minutes"):
        L.append(f"| {f} | {win[f].median():.3f} | {lose[f].median():.3f} |")
    L += ["", "| Next-morning (t+1, first 30 min) | Winners | Losers |", "|---|---|---|"]
    for f in ("held_prior_high", "held_prior_close", "go"):
        L.append(f"| {f} | {win[f].mean()*100:.0f}% | {lose[f].mean()*100:.0f}% |")
    # B: forward buckets
    def bucket(col, cuts, labels):
        return pd.cut(X[col], cuts, labels=labels)
    X["B_first30"] = bucket("first30_share", [-1, .15, .30, 2], ["<15%", "15-30%", ">=30% (front-loaded)"])
    X["B_last60"] = bucket("last60_share", [-1, .15, .30, 2], ["<15%", "15-30%", ">=30% (late)"])
    X["B_vwap"] = bucket("vwap_close", [-1, -0.005, 0.005, 1], ["below VWAP", "at VWAP", "above VWAP"])
    X["B_fade"] = bucket("fade", [-1, 0.01, 0.03, 1], ["closed near high (<1%)", "1-3%", "faded >3%"])
    X["B_waves"] = bucket("waves", [-1, 0, 2, 999], ["0", "1-2", ">=3"])
    X["B_sellw"] = bucket("sell_waves", [-1, 0, 2, 999], ["0", "1-2", ">=3"])
    X["B_lock"] = np.select([X.lock_minutes == 0, X.lock_early], ["no lock", "locked early (<1h)"], "locked late")
    X["B_gap"] = bucket("gap", [-1, -0.005, 0.02, 1], ["gap down", "flat (-0.5..2%)", "gap up >2%"])
    L += ["", "## B. Forward: 14-day net (OPEN entry) by signal-day footprint, both halves", ""]
    for col, title in (("B_first30", "First-30-min volume share"), ("B_last60", "Last-60-min volume share"), ("B_vwap", "Close vs VWAP"),
                       ("B_fade", "Fade from the day high"), ("B_waves", "Buying waves (3x volume up-bars)"),
                       ("B_sellw", "Selling waves (3x volume down-bars)"), ("B_lock", "Upper-circuit lock"), ("B_gap", "Opening gap")):
        tb = X.groupby([col, "half"], observed=True)[y].apply(stats).unstack()
        L += [f"### {title}", "", "| Value | Half | n | Win | Median | Mean |", "|---|---|---|---|---|---|"]
        for (v, hf), r in tb.iterrows():
            L.append(f"| {v} | {hf} | {int(r['n'])} | {r['win']*100:.0f}% | {r['median%']:+.1f}% | {r['mean%']:+.1f}% |")
        L += [""]
    # C: entry rules
    L += ["## C. Entry rule comparison (same signals, same exit)", "",
          "| Entry | Half | Trades | Take-rate | Win | Median | Mean |", "|---|---|---|---|---|---|---|"]
    rng = np.random.default_rng(3)
    for hf, g in X.groupby("half"):
        base = g[y].dropna()
        conf = g.loc[g.held_prior_close & g.go, "conf_ret"].dropna()
        confp = g.loc[g.held_prior_high & g.go, "conf_ret"].dropna()
        skipped = g.loc[~(g.held_prior_close & g.go), y].dropna()
        for lab, x in (("OPEN (current)", base), ("CONF: held prior close + go", conf), ("CONF+: held prior HIGH + go", confp),
                       ("(trades CONF skips, at OPEN)", skipped)):
            r = stats(x)
            L.append(f"| {lab} | {hf} | {int(r['n'])} | {len(x)/max(len(base),1)*100:.0f}% | {r['win']*100:.0f}% | {r['median%']:+.1f}% | {r['mean%']:+.1f}% |")
        # chance: random subsets of the same size at the 10:00 price
        pool = g["conf_ret"].dropna().values
        k = len(conf)
        if k and len(pool) > k:
            meds = [np.median(rng.choice(pool, k, replace=False)) for _ in range(200)]
            L.append(f"| random same-size subset (chance, 10:00 entry) | {hf} | {k} | - | - | {np.mean(meds)*100:+.1f}% (95% up to {np.percentile(meds,95)*100:+.1f}%) | - |")
    L += ["", "## D. Confirmation entry by signal family (both halves pooled)", "",
          "| Family | OPEN n / win / median | CONF n / win / median |", "|---|---|---|"]
    for fam, g in X.groupby("cohort"):
        a1 = stats(g[y]); c1 = stats(g.loc[g.held_prior_close & g.go, "conf_ret"])
        if a1["n"] < 40:
            continue
        L.append(f"| {fam} | {int(a1['n'])} / {a1['win']*100:.0f}% / {a1['median%']:+.1f}% | {int(c1['n'])} / "
                 f"{c1['win']*100 if c1['n'] else float('nan'):.0f}% / {c1['median%'] if c1['n'] else float('nan'):+.1f}% |")
    L += ["", "Historical tendencies, not guarantees. 5-minute data from SCS covers Jun-2024 onward."]
    open(a.report, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
