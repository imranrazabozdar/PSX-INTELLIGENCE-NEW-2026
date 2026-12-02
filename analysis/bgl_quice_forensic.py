"""BGL vs QUICE forensic: turn each stock's pre-move footprint into a rule and test it on every stock (5-min bars Jun-2024+).

BGL-type "quiet absorption" (day t, BGL 1-Dec-2026): tight 20-day base (high/low range <= 10%), day up only +1..+5%,
  volume >= 3x the 20-day median, close in the top 20% of the day range, >= 50% of the day's volume after 13:00 PKT.
QUICE-type "exhaustion" (day t, QUICE 1-Dec-2026): already >= +20% in 5 sessions, day >= +7.5%,
  >= 50% of the day's volume in the first hour.
Outcome: buy t+1 open (skip if t+1 opens locked +9.5% or more... counted separately), next-day move, 14-day net (0.35% cost).
Baseline for BGL-type: same tight base and +1..+5% day WITHOUT the volume/late-buying footprint.
"""
import argparse, os, glob
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MID = pd.Timestamp("2025-07-01"); COST = 0.0035


def daily_from_m5(path):
    b = pd.read_pickle(path).sort_values("ts"); b = b[b.v.notna()]
    b["d"] = b.ts.dt.normalize(); b["late"] = b.ts.dt.hour >= 13; b["early"] = b.ts.dt.hour < 10 + (b.ts.dt.minute < 30) * 0
    g = b.groupby("d")
    d = pd.DataFrame({"n": g.size(), "v": g.v.sum(),
                      "v_late": b[b.late].groupby("d").v.sum(), "v_first": b[b.ts.dt.hour < 10].groupby("d").v.sum() +
                      b[(b.ts.dt.hour == 10) & (b.ts.dt.minute < 30)].groupby("d").v.sum().reindex(g.size().index, fill_value=0)})
    return d.fillna(0)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--m5-dir", required=True); ap.add_argument("--prices", required=True)
    ap.add_argument("--report", default=os.path.join(ROOT, "docs", "bgl_quice_forensic_report.md"))
    a = ap.parse_args(argv)
    px = pd.read_csv(a.prices, parse_dates=["date"]).sort_values(["symbol", "date"])
    out = []
    for f in glob.glob(os.path.join(a.m5_dir, "*.pkl")):
        s = os.path.basename(f)[:-4]; x = px[px.symbol == s].reset_index(drop=True)
        if len(x) < 60: continue
        m = daily_from_m5(f)
        x["ret"] = x.close.pct_change(); x["rv"] = x.volume / x.volume.shift(1).rolling(20, min_periods=10).median()
        x["base"] = x.high.shift(1).rolling(20).max() / x.low.shift(1).rolling(20).min() - 1
        x["prev5"] = x.close / x.close.shift(5) - 1
        x["cl"] = np.where(x.high > x.low, (x.close - x.low) / (x.high - x.low), 1.0)
        x["n_open"] = x.open.shift(-1); x["n_close"] = x.close.shift(-1)
        x["nd"] = x.n_close / x.close - 1; x["gap"] = x.n_open / x.close - 1
        x["f14"] = x.close.shift(-14) / x.n_open - 1 - COST
        x["liq"] = (x.close * x.volume).rolling(20).median()
        x = x.merge(m[["v", "v_late", "v_first"]].rename_axis("date").reset_index(), on="date", how="inner")
        x["late_sh"] = x.v_late / x.v.replace(0, np.nan); x["first_sh"] = x.v_first / x.v.replace(0, np.nan)
        x["symbol"] = s; out.append(x)
    X = pd.concat(out); X = X[(X.liq >= 5e5) & X.f14.notna()]
    X["half"] = np.where(X.date < MID, "H1 to Jun-25", "H2 Jul-25+")
    quiet = (X.base <= 0.10) & X.ret.between(0.01, 0.05)
    X["BGL_type"] = quiet & (X.rv >= 3) & (X.cl >= 0.8) & (X.late_sh >= 0.5)
    X["BGL_base_only"] = quiet & ~X.BGL_type
    X["BGL_vol_noLate"] = quiet & (X.rv >= 3) & (X.cl >= 0.8) & (X.late_sh < 0.5)
    X["QUICE_type"] = (X.prev5 >= 0.20) & (X.ret >= 0.075) & (X.first_sh >= 0.5)
    X["hot_run_lateLock"] = (X.prev5 >= 0.20) & (X.ret >= 0.075) & (X.first_sh < 0.5)
    X["ALL"] = True
    hdr = "| Group | Half | n | Next day up | Next-day median | Gap>=+5% next open | 14d win | 14d median | 14d mean |\n|---|---|---|---|---|---|---|---|---|"
    L = ["# BGL vs QUICE forensic: footprints tested on all stocks", "", __doc__.split("\n\n", 1)[1].strip(), "",
         f"{len(X):,} stock-days, {X.symbol.nunique()} stocks (liquidity >= Rs 0.5M/day).", "", hdr]
    for col, lab in [("ALL", "All stock-days"), ("BGL_type", "BGL-type quiet absorption"), ("BGL_vol_noLate", "Tight base + volume, but buying early"),
                     ("BGL_base_only", "Tight base + small up day, no footprint"), ("QUICE_type", "QUICE-type exhaustion (morning-heavy)"),
                     ("hot_run_lateLock", "Hot run, volume later in day")]:
        for hf, g in X[X[col]].groupby("half"):
            L.append(f"| {lab} | {hf} | {len(g)} | {(g.nd>0).mean()*100:.0f}% | {g.nd.median()*100:+.1f}% | {(g.gap>=0.05).mean()*100:.0f}% | "
                     f"{(g.f14>0).mean()*100:.0f}% | {g.f14.median()*100:+.1f}% | {g.f14.mean()*100:+.1f}% |")
    L += ["", "## Recent BGL-type hits (last 40)", "", "| Date | Stock | Day | Vol x | Late share | Next day | 14d |", "|---|---|---|---|---|---|---|"]
    for r in X[X.BGL_type].sort_values("date").tail(40).itertuples():
        L.append(f"| {r.date.date()} | {r.symbol} | {r.ret*100:+.1f}% | {r.rv:.1f} | {r.late_sh*100:.0f}% | {r.nd*100:+.1f}% | {r.f14*100:+.1f}% |")
    L += ["", "Historical tendencies, not guarantees."]
    open(a.report, "w").write("\n".join(L) + "\n"); print("\n".join(L[:20]))
    X.to_pickle(os.path.join(ROOT, "data", "backtest_results", "bgl_quice_days.pkl"))


if __name__ == "__main__":
    main()
