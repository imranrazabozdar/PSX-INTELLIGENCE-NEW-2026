"""Do MTS / MFS / FIPI-LIPI measures predict which stocks go up or down, and do they align with the
technical/pattern engine?  (offline research)

1. Predictive power (information coefficient, IC): every trading day, rank stocks by a feature and by their
   forward excess return vs KSE-100 (close t -> close t+h, h = 1, 5, 14); IC = daily rank correlation.
   Reported: mean IC, t-stat (mean / std * sqrt(days)), share of days IC > 0, per period (2024, 2025-26).
   |IC| >= 0.02 with |t| >= 2 in BOTH periods = a persistent, usable signal (rule of thumb).
   Sector FIPI/LIPI features are identical for all stocks of a sector, so they are also tested as a
   time-series: sector flow today vs the sector's median forward excess return.
2. Alignment with the engine: bullish signals of the app's 12 scanners (scanner_signals.csv) plus our own
   setups, split by the feature's tercile on the signal day (low / mid / high), 14-day net return
   (entry t+1 open, 0.35% cost). Aligns = high tercile beats low tercile in both periods.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reverse_engineer_flows_and_leverage as R  # noqa: E402

FEATURES = {
    "mts_rate_spread_bps": "rate_spread_bps", "mts_fresh_ratio": "fresh_ratio", "mts_net_flow_ratio": "net_flow_ratio",
    "mts_chg_1d": "mts_chg_1d", "mts_chg_3d": "mts_chg_3d", "mts_release_x_new": "release_x_new",
    "mts_share_of_book_pct": "mts_open_pct", "mfs_chg_1d": "mfs_chg_1d", "mfs_chg_5d": "mfs_chg_5d",
    "sector_smart_net_1d": "smart_net_1d", "sector_smart_net_5d": "smart_net_5d",
    "sector_retail_net_1d": "retail_net_1d", "sector_retail_net_5d": "retail_net_5d",
    "sector_broker_net_1d": "broker_net_1d", "sector_broker_net_5d": "broker_net_5d",
}
SECTOR_FEATS = {k for k in FEATURES if k.startswith("sector_")}
SPLIT = pd.Timestamp("2025-01-01")


def rank_ic(df, f, y):
    out = []
    for d, g in df[["date", f, y]].dropna().groupby("date"):
        if len(g) >= 15 and g[f].nunique() > 3:
            out.append((d, g[f].rank().corr(g[y].rank())))
    return pd.DataFrame(out, columns=["date", "ic"])


def ic_table(panel, kse):
    p = panel.copy()
    g = p.groupby("symbol")
    for h in (1, 5, 14):
        k = kse.shift(-h) / kse - 1
        p[f"fx{h}"] = g.close.shift(-h) / p.close - 1 - p.date.map(k)
    p["release_x_new"] = p["release_x_new"].replace(np.inf, 10).clip(upper=10)
    rows = []
    for name, col in FEATURES.items():
        if col not in p:
            continue
        uni = p[p[col].notna()]
        for h in (1, 5, 14):
            if name in SECTOR_FEATS:          # time-series per sector: sector flow vs sector median fwd excess
                s = uni.groupby(["fipi_sector", "date"]).agg(f=(col, "first"), y=(f"fx{h}", "median")).reset_index()
                ics = []
                for d, gg in s.dropna().groupby("date"):
                    if len(gg) >= 6:
                        ics.append((d, gg.f.rank().corr(gg.y.rank())))
                ic = pd.DataFrame(ics, columns=["date", "ic"])
            else:
                ic = rank_ic(uni, col, f"fx{h}")
            for per, m in (("ALL", ic.date.notna()), ("2024", ic.date < SPLIT), ("2025-26", ic.date >= SPLIT)):
                x = ic.loc[m, "ic"].dropna()
                if len(x) < 30:
                    continue
                rows.append(dict(feature=name, horizon=f"{h}d", period=per, days=len(x), mean_ic=x.mean(),
                                 t_stat=x.mean() / x.std() * np.sqrt(len(x)), pos_days=(x > 0).mean()))
    return pd.DataFrame(rows)


def alignment(panel, signals, kret):
    sig = signals[signals.side == "BULL"][["scanner", "symbol", "date"]].copy()
    own = panel[(panel.turn20 >= 5e5) & panel.tech_setup][["symbol", "date"]].assign(scanner="OWN tech setups (squeeze/EMA50/Wyckoff)")
    sig = pd.concat([sig, own], ignore_index=True)
    sig = sig[sig.date >= panel.date.min()]
    sig = sig.rename(columns={"scanner": "cohort"})
    sig = R.dedupe(sig, 14)
    o = R.outcomes(panel, sig, kret, leveraged=False)
    keep = ["symbol", "date"] + [c for c in FEATURES.values() if c in panel]
    o = o.merge(panel[keep].drop_duplicates(["symbol", "date"]), on=["symbol", "date"], how="left")
    rows = []
    for name, col in FEATURES.items():
        if col not in o:
            continue
        x = o.dropna(subset=[col, "net_t14"]).copy()
        if len(x) < 90:
            continue
        x["terc"] = pd.qcut(x[col].rank(method="first"), 3, labels=["low", "mid", "high"])
        for per, m in (("ALL", x.date.notna()), ("2024", x.date < SPLIT), ("2025-26", x.date >= SPLIT)):
            g = x[m].groupby("terc", observed=True).net_t14.agg(["count", "median", lambda s: (s > 0).mean()])
            if len(g) < 3:
                continue
            rows.append(dict(feature=name, period=per, n=int(g["count"].sum()),
                             low_med=g.loc["low", "median"], mid_med=g.loc["mid", "median"], high_med=g.loc["high", "median"],
                             low_win=g.loc["low", "<lambda_0>"], high_win=g.loc["high", "<lambda_0>"]))
    return pd.DataFrame(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nccpl-dir", default=os.path.join(R.ROOT, "data", "nccpl"))
    for k in ("prices", "hourly", "indices", "meetings", "titles", "signals"):
        ap.add_argument("--" + k)
    ap.add_argument("--out-dir", default=os.path.join(R.ROOT, "data", "backtest_results"))
    ap.add_argument("--report", default=os.path.join(R.ROOT, "docs", "nccpl_flow_signal_ic.md"))
    a = ap.parse_args(argv)
    inp = R.load_inputs(a)
    inp["hourly"] = None
    panel, kret = R.build_panel(inp)
    panel = panel[panel.date >= "2024-01-01"].reset_index(drop=True)
    IC = ic_table(panel, inp["kse"])
    AL = alignment(panel, inp["signals"], kret) if inp.get("signals") is not None else pd.DataFrame()
    os.makedirs(a.out_dir, exist_ok=True)
    IC.to_csv(os.path.join(a.out_dir, "nccpl_feature_ic.csv"), index=False)
    AL.to_csv(os.path.join(a.out_dir, "nccpl_engine_alignment.csv"), index=False)
    pd.set_option("display.width", 220)
    piv = IC[IC.horizon.isin(["5d", "14d"])].pivot_table(index="feature", columns=["horizon", "period"], values=["mean_ic", "t_stat"])
    print(piv.round(3).to_string())
    if len(AL):
        print(AL.round(3).to_string(index=False))
    # markdown
    L = ["# Do MTS / MFS / FIPI-LIPI predict stock moves, and do they align with the engine?", "",
         "## 1. Predictive power (rank IC vs forward excess return over KSE-100)", "",
         "Persistent = |IC| >= 0.02 and |t| >= 2 with the same sign in 2024 AND 2025-26.", "",
         "| Feature | Horizon | IC 2024 (t) | IC 2025-26 (t) | Verdict |", "|---|---|---|---|---|"]
    for (f, h), g in IC[IC.period != "ALL"].groupby(["feature", "horizon"], sort=False):
        g = g.set_index("period")
        if not {"2024", "2025-26"} <= set(g.index):
            continue
        a24, a25 = g.loc["2024"], g.loc["2025-26"]
        same = np.sign(a24.mean_ic) == np.sign(a25.mean_ic)
        ok = same and min(abs(a24.mean_ic), abs(a25.mean_ic)) >= 0.02 and min(abs(a24.t_stat), abs(a25.t_stat)) >= 2
        v = ("PERSISTENT " + ("(higher -> outperform)" if a25.mean_ic > 0 else "(higher -> underperform)")) if ok else \
            ("weak but consistent sign" if same and min(abs(a24.t_stat), abs(a25.t_stat)) >= 1.5 else "no reliable signal")
        L.append(f"| {f} | {h} | {a24.mean_ic:+.3f} ({a24.t_stat:+.1f}) | {a25.mean_ic:+.3f} ({a25.t_stat:+.1f}) | {v} |")
    if len(AL):
        L += ["", "## 2. Alignment with the technical / pattern engine (bullish scanner signals + own setups, 14d net)", "",
              "Signals split by the feature's tercile on the signal day. Aligns = HIGH tercile beats LOW in both periods "
              "by >= 0.5 pt; Conflicts = LOW beats HIGH in both periods by >= 0.5 pt.", "",
              "| Feature | n | Low / Mid / High median (ALL) | Low / High win | High-Low 2024 | High-Low 2025-26 | Verdict |",
              "|---|---|---|---|---|---|---|"]
        for f, g in AL.groupby("feature", sort=False):
            g = g.set_index("period")
            if not {"ALL", "2024", "2025-26"} <= set(g.index):
                continue
            al = g.loc["ALL"]; d24 = g.loc["2024", "high_med"] - g.loc["2024", "low_med"]; d25 = g.loc["2025-26", "high_med"] - g.loc["2025-26", "low_med"]
            v = "ALIGNS (high helps)" if d24 >= .005 and d25 >= .005 else "CONFLICTS (high hurts)" if d24 <= -.005 and d25 <= -.005 else "neutral / unstable"
            pc = lambda z: f"{z*100:+.1f}%"
            L.append(f"| {f} | {int(al.n)} | {pc(al.low_med)} / {pc(al.mid_med)} / {pc(al.high_med)} | "
                     f"{al.low_win*100:.0f}% / {al.high_win*100:.0f}% | {pc(d24)} | {pc(d25)} | {v} |")
    open(a.report, "w").write("\n".join(L) + "\n")
    print("report ->", a.report)


if __name__ == "__main__":
    main()
