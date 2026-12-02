"""Next-morning volume surge after an engine signal (offline research, 5-minute bars Jun-2024+).

Question: the engine flagged a stock yesterday (day t). Today (t+1) volume surges in the first 30 minutes.
What are the chances it goes up over the next 14 sessions if we buy at 10:00?

surge = first-30-min volume on t+1 / median first-30-min volume of the prior 20 sessions.
Morning direction = 10:00 price vs day-t close. Entry = 10:00 price on t+1 (n_m30_close), exit = close t+14, 0.35% cost.
Baseline = every signal bought at 10:00 (same entry time), split by half (H1 to Jun-25, H2 Jul-25+).
"""
import argparse, os
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
COST = 0.0035


def morning_vol(path):
    b = pd.read_pickle(path).sort_values("ts")
    b = b[b.v.notna()]; b["d"] = b.ts.dt.normalize()
    g = b.groupby("d")
    m = pd.DataFrame({"m30v": g.v.apply(lambda s: s.iloc[:6].sum()), "dayv": g.v.sum(), "n": g.size()})
    m = m[m.n >= 12]
    m["base30"] = m.m30v.shift(1).rolling(20, min_periods=10).median()
    m["basedv"] = m.dayv.shift(1).rolling(20, min_periods=10).median()
    m["surge"] = m.m30v / m.base30.replace(0, np.nan)
    m["m30_of_day"] = m.m30v / m.basedv.replace(0, np.nan)   # morning vol as share of a normal full day
    return m.reset_index().rename(columns={"d": "n_date"})[["n_date", "surge", "m30_of_day"]]


def st(x):
    x = x.dropna()
    return (len(x), (x > 0).mean() * 100 if len(x) else np.nan, x.median() * 100 if len(x) else np.nan,
            (x >= 0.10).mean() * 100 if len(x) else np.nan, (x <= -0.08).mean() * 100 if len(x) else np.nan)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--signals", default=os.path.join(ROOT, "data", "backtest_results", "intraday_m5_signals.csv"))
    ap.add_argument("--m5-dir", required=True)
    ap.add_argument("--report", default=os.path.join(ROOT, "docs", "morning_volume_surge_report.md"))
    a = ap.parse_args(argv)
    T = pd.read_csv(a.signals, parse_dates=["date", "n_date"])
    parts = []
    for s in T.symbol.unique():
        p = os.path.join(a.m5_dir, f"{s}.pkl")
        if os.path.exists(p):
            parts.append(morning_vol(p).assign(symbol=s))
    T = T.merge(pd.concat(parts), on=["symbol", "n_date"], how="inner")
    T["r10"] = T.exit14 / T.n_m30_close - 1 - COST
    T["mdir"] = np.where(T.n_m30_close > T.close_ * 1.005, "up >0.5%", np.where(T.n_m30_close < T.close_ * 0.995, "down >0.5%", "flat"))
    T["sb"] = pd.cut(T.surge, [0, 1.5, 3, 5, 1e9], labels=["normal <1.5x", "1.5-3x", "3-5x", "surge >=5x"])
    T = T[T.r10.notna() & T.sb.notna()]
    hdr = "| Group | Half | n | Up (win) | Median | Hit +10% | Hit -8% or worse |\n|---|---|---|---|---|---|---|"
    L = ["# Next-morning volume surge after a signal (5-minute bars)", "", __doc__.split("\n\n", 1)[1].strip(), "",
         f"{len(T):,} noise-removed signals with next-morning 5-minute data.", "", "## 1. By morning volume surge", "", hdr]
    def row(lab, g):
        for hf, x in g.groupby("half"):
            n, w, md, h10, l8 = st(x.r10); L.append(f"| {lab} | {hf} | {n} | {w:.0f}% | {md:+.1f}% | {h10:.0f}% | {l8:.0f}% |")
    row("ALL signals (baseline)", T)
    for b, g in T.groupby("sb", observed=True): row(b, g)
    L += ["", "## 2. Surge x morning direction (10:00 price vs yesterday close)", "", hdr]
    for (b, d), g in T.groupby(["sb", "mdir"], observed=True):
        row(f"{b}, {d}", g)
    L += ["", "## 3. Strong surge (>=3x) AND price up, by signal family (both halves pooled, n>=15)", "",
          "| Family | n | Up | Median | Baseline up / median (family, all) |", "|---|---|---|---|---|"]
    k = T[(T.surge >= 3) & (T.mdir == "up >0.5%")]
    for fam, g in k.groupby("cohort"):
        if len(g) < 15: continue
        n, w, md, _, _ = st(g.r10); n2, w2, md2, _, _ = st(T[T.cohort == fam].r10)
        L.append(f"| {fam} | {n} | {w:.0f}% | {md:+.1f}% | {w2:.0f}% / {md2:+.1f}% |")
    L += ["", "Historical tendencies, not guarantees."]
    open(a.report, "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
