"""Intraday footprint of the SIGNAL DAY vs what happens next (offline research, hourly bars Sep-2024+).

Signal-day features from hourly bars (PKT session):
  first_hour_share   share of the day's volume in the first hourly bar
  last2h_share       share of the day's volume in the last two hourly bars
  close_loc          (close - low) / (high - low) of the day
  locked_open        open == high == low within 0.3% and day return >= +9% (locked from the open)
  late_accum         last2h_share >= 0.40 and close_loc >= 0.70 and day return < +5%   (BGL 1-Dec type)
  exhaustion         first_hour_share >= 0.50 and day return >= +7%                      (QUICE 1-Dec type)
Plus the daily chase features: day return, signal-day relative volume (vs 20-day median), prior-5-day peak volume.

Part A (reverse engineering): among noise-removed signals, compare feature medians / shares between big winners
(14d net >= +15%) and clear losers (14d net <= -8%).
Part B (forward): 14d net by footprint bucket, split H1 (Sep-2024..Jun-2025) vs H2 (Jul-2025..Nov-2026).
Part C: the proposed Premium filters (chase, volume, wide stop, support type) evaluated on the same signals.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
MID = pd.Timestamp("2025-07-01")


def footprints(hourly):
    h = hourly.copy(); h["ts"] = pd.to_datetime(h.ts); h["d"] = h.ts.dt.normalize()
    h = h.sort_values(["symbol", "ts"])
    g = h.groupby(["symbol", "d"])
    day = g.agg(o=("o", "first"), hi=("h", "max"), lo=("l", "min"), c=("c", "last"), v=("v", "sum"),
                v_first=("v", "first"), n=("v", "size")).reset_index()
    last2 = g.v.apply(lambda s: s.iloc[-2:].sum()).reset_index(name="v_last2")
    day = day.merge(last2, on=["symbol", "d"])
    day = day[day.n >= 4]
    day["first_hour_share"] = day.v_first / day.v.replace(0, np.nan)
    day["last2h_share"] = day.v_last2 / day.v.replace(0, np.nan)
    rng = (day.hi - day.lo)
    day["close_loc"] = np.where(rng > 0, (day.c - day.lo) / rng.replace(0, np.nan), 1.0)
    return day.rename(columns={"d": "date"})[["symbol", "date", "first_hour_share", "last2h_share", "close_loc", "hi", "lo", "o"]]


def daily_feats(px):
    px = px.sort_values(["symbol", "date"]).copy(); g = px.groupby("symbol")
    px["ret"] = g.close.pct_change()
    px["rvol"] = px.volume / g.volume.transform(lambda v: v.shift(1).rolling(20, min_periods=10).median())
    px["prior_peak_rvol"] = g.volume.transform(lambda v: v.shift(1).rolling(5).max()) / \
        g.volume.transform(lambda v: v.shift(6).rolling(20, min_periods=10).median())
    px["prev_ret"] = g.ret.shift(1)
    return px[["symbol", "date", "ret", "rvol", "prior_peak_rvol", "prev_ret", "open", "high", "low", "close"]]


def stats(x):
    x = x.dropna()
    return pd.Series({"n": len(x), "win": (x > 0).mean() if len(x) else np.nan,
                      "median%": x.median() * 100 if len(x) else np.nan, "mean%": x.mean() * 100 if len(x) else np.nan})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trades", default=os.path.join(ROOT, "data", "backtest_results", "all_factor_trades.csv"))
    ap.add_argument("--prices", required=True); ap.add_argument("--hourly", required=True)
    ap.add_argument("--report", default=os.path.join(ROOT, "docs", "intraday_footprint_report.md"))
    a = ap.parse_args(argv)
    T = pd.read_csv(a.trades, parse_dates=["date"])
    for c in ("F_results_7d", "F_exdate_28d", "F_inquiry_30d"):
        T[c] = T[c].fillna(False).astype(bool)
    T = T[~(T.F_results_7d | T.F_exdate_28d | T.F_inquiry_30d)]
    H = pd.read_pickle(a.hourly) if a.hourly.endswith(".pkl") else pd.read_csv(a.hourly)
    FP = footprints(H)
    px = pd.read_csv(a.prices, parse_dates=["date"])
    D = daily_feats(px)
    T = T.merge(FP, on=["symbol", "date"], how="inner").merge(D, on=["symbol", "date"], how="left")
    T["locked_open"] = (T.ret >= 0.09) & ((T.high - T.low) / T.close < 0.003)
    T["late_accum"] = (T.last2h_share >= 0.40) & (T.close_loc >= 0.70) & (T.ret < 0.05)
    T["exhaustion"] = (T.first_hour_share >= 0.50) & (T.ret >= 0.07)
    T["chase"] = (T.ret >= 0.05) | T.locked_open | ((T.ret >= 0.09) & (T.prev_ret >= 0.075)) | (T.rvol >= 5)
    T["half"] = np.where(T.date < MID, "H1 Sep24-Jun25", "H2 Jul25-Nov26")
    y = "net_t14"
    L = ["# Intraday footprint of the signal day (hourly bars) vs the next 14 days", "",
         f"{len(T):,} noise-removed engine signals with hourly coverage (Sep-2024..Nov-2026). Entry t+1 open, 0.35% cost, 14-day hold.", ""]
    # Part A
    win, lose = T[T[y] >= 0.15], T[T[y] <= -0.08]
    feats = ["first_hour_share", "last2h_share", "close_loc", "ret", "rvol", "prior_peak_rvol"]
    flags = ["late_accum", "exhaustion", "locked_open", "chase"]
    L += ["## A. Reverse engineering: big winners (>= +15%) vs clear losers (<= -8%)", "",
          f"Winners {len(win):,}, losers {len(lose):,}.", "", "| Feature (signal day) | Winners median | Losers median | Read |", "|---|---|---|---|"]
    for f in feats:
        a1, b1 = win[f].median(), lose[f].median()
        L.append(f"| {f} | {a1:.2f} | {b1:.2f} | {'higher in winners' if a1 > b1 * 1.05 else 'higher in losers' if b1 > a1 * 1.05 else 'similar'} |")
    L += ["", "| Flag | Share of winners | Share of losers | Ratio |", "|---|---|---|---|"]
    for f in flags:
        a1, b1 = win[f].mean(), lose[f].mean()
        L.append(f"| {f} | {a1*100:.1f}% | {b1*100:.1f}% | {a1/b1 if b1 else float('nan'):.2f} |")
    # Part B
    T["last2h_bucket"] = pd.cut(T.last2h_share, [0, 0.25, 0.40, 1.01], labels=["low <25%", "mid 25-40%", "high >=40%"])
    T["first_bucket"] = pd.cut(T.first_hour_share, [0, 0.25, 0.50, 1.01], labels=["low <25%", "mid 25-50%", "high >=50%"])
    T["closeloc_bucket"] = pd.cut(T.close_loc, [-0.01, 0.4, 0.7, 1.01], labels=["low <0.4", "mid", "near high >=0.7"])
    L += ["", "## B. Forward: 14-day net by footprint (both halves must agree)", ""]
    for col, title in (("late_accum", "Late accumulation (last 2h >= 40% of volume, close near high, day < +5%)"),
                       ("exhaustion", "Exhaustion (first hour >= 50% of volume, day >= +7%)"),
                       ("locked_open", "Locked upper circuit from the open"), ("chase", "Chase (day >= +5% / locked / 2nd circuit / volume >= 5x)"),
                       ("last2h_bucket", "Share of volume in the last 2 hours"), ("first_bucket", "Share of volume in the first hour"),
                       ("closeloc_bucket", "Close location in the day range")):
        tb = T.groupby([col, "half"], observed=True)[y].apply(stats).unstack()
        L += [f"### {title}", "", "| Value | Half | n | Win | Median | Mean |", "|---|---|---|---|---|---|"]
        for (v, hf), r in tb.iterrows():
            L.append(f"| {v} | {hf} | {int(r['n'])} | {r['win']*100:.0f}% | {r['median%']:+.1f}% | {r['mean%']:+.1f}% |")
        L += [""]
    # combined best/worst
    good = T.late_accum & ~T.chase
    L += ["### Combined: late accumulation AND not chase vs everything else", "", "| Group | Half | n | Win | Median | Mean |", "|---|---|---|---|---|---|"]
    for lab, m in (("late accumulation, no chase", good), ("chase or exhaustion", T.chase | T.exhaustion), ("all", T[y].notna())):
        for hf, g in T[m].groupby("half"):
            r = stats(g[y]); L.append(f"| {lab} | {hf} | {int(r['n'])} | {r['win']*100:.0f}% | {r['median%']:+.1f}% | {r['mean%']:+.1f}% |")
    # Part C: P4-like and family view
    L += ["", "## C. By signal family: chase vs no chase (both halves pooled)", "", "| Family | No chase n / win / median | Chase n / win / median |", "|---|---|---|"]
    for fam, g in T.groupby("cohort"):
        a1, b1 = stats(g.loc[~g.chase, y]), stats(g.loc[g.chase, y])
        if a1["n"] + b1["n"] < 40:
            continue
        L.append(f"| {fam} | {int(a1['n'])} / {a1['win']*100:.0f}% / {a1['median%']:+.1f}% | {int(b1['n'])} / "
                 f"{b1['win']*100 if b1['n'] else float('nan'):.0f}% / {b1['median%'] if b1['n'] else float('nan'):+.1f}% |")
    L += ["", "Historical tendencies, not guarantees. Hourly data covers Sep-2024 onward only."]
    open(a.report, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
