"""Combination search: every engine signal family x every context condition (and pairs), validated out-of-sample.

Input: data/backtest_results/all_factor_trades.csv (analysis/all_factor_backtest.py), one row per signal trade with
14-day net return (net_t14, also t5/t30) and the context columns known at the signal close.

Conditions (each used as "require TRUE"):
  leverage   mts_fresh_cheap (net MTS inflow >= 5% of book, rate <= +50 bps), mts_flat_or_shrinking (3d change <= 0),
             mts_jump_1d (+5% d/d), mts_expensive (>= +300 bps), mfs_rising_5d (+10%), mfs_falling_5d (< 0)
  offmarket  offmkt_companies_buying / selling, offmkt_broker_buying / selling, offmkt_gross_spike (market-wide, same day)
  flows      sector_smart_buying_3d, sector_smart_selling_3d, sector_retail_buying_3d
  events     catalyst_5d, clean_events (no results<=7d, ex-date<=28d, inquiry<=30d)
  profile    follows_kse, not_follows_kse, sector_leading, sector_lagging
  confluence second_signal_5d (another engine family fired on the same stock within 5 sessions)
Validation: a combination is kept only if, in BOTH 2024 and 2025-26, it has >= MIN_N trades and its median 14d net beats
the family's own baseline in that period by >= 0.5 pt. Ranked by the 2025-26 (unseen) edge.
"""
import argparse
import itertools
import os

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SPLIT = pd.Timestamp("2025-01-01")
Y = "net_t14"


def conditions(o):
    C = {}
    C["mts_fresh_cheap"] = (o.get("net_flow_ratio", pd.Series(np.nan, index=o.index)).fillna(0) >= 0.05) & (o.rate_spread_bps.fillna(1e9) <= 50)
    C["mts_flat_or_shrinking"] = o.mts_chg_3d.fillna(1) <= 0 if "mts_chg_3d" in o else o.mts_chg_1d.fillna(1) <= 0
    C["mts_jump_1d"] = o.mts_chg_1d.fillna(0) >= 0.05
    C["mts_expensive"] = o.rate_spread_bps.fillna(-1e9) >= 300
    C["mfs_rising_5d"] = o.mfs_chg_5d.fillna(0) >= 0.10
    C["mfs_falling_5d"] = o.mfs_chg_5d.fillna(0) < 0
    if "om_companies" in o:
        C["offmkt_companies_buying"] = o.om_companies.fillna(0) > 0
        C["offmkt_companies_selling"] = o.om_companies.fillna(0) < 0
    if "om_broker" in o:
        C["offmkt_broker_buying"] = o.om_broker.fillna(0) > 0
        C["offmkt_broker_selling"] = o.om_broker.fillna(0) < 0
    if "om_gross_spike" in o:
        C["offmkt_gross_spike"] = o.om_gross_spike.fillna(False).astype(bool)
    C["sector_smart_buying_3d"] = o.smart_net_3d.fillna(0) > 0
    C["sector_smart_selling_3d"] = o.smart_net_3d.fillna(0) < 0
    C["sector_retail_buying_3d"] = o.retail_net_3d.fillna(0) > 0
    C["catalyst_5d"] = ~o.F_no_catalyst_5d.astype(bool)
    C["clean_events"] = ~(o.F_results_7d.astype(bool) | o.F_exdate_28d.astype(bool) | o.F_inquiry_30d.astype(bool))
    C["follows_kse"] = o.F_follows_kse.astype(bool)
    C["not_follows_kse"] = ~o.F_follows_kse.astype(bool)
    C["sector_leading"] = o.F_sector_leading.astype(bool)
    C["sector_lagging"] = ~o.F_sector_leading.astype(bool)
    # confluence: another family on the same symbol within 5 sessions (~7 calendar days) before/at the signal
    o2 = o[["cohort", "symbol", "date"]].sort_values("date")
    conf = np.zeros(len(o), bool)
    by = {s: g for s, g in o2.groupby("symbol")}
    for i, (c, s, d) in enumerate(zip(o.cohort.values, o.symbol.values, o.date.values)):
        g = by[s]
        w = g[(g.date <= d) & (g.date >= d - np.timedelta64(7, "D")) & (g.cohort != c)]
        conf[i] = len(w) > 0
    C["second_signal_5d"] = pd.Series(conf, index=o.index)
    return {k: v.fillna(False).astype(bool) for k, v in C.items()}


def st(x):
    x = x.dropna()
    return len(x), (x > 0).mean() if len(x) else np.nan, x.median() if len(x) else np.nan, x.mean() if len(x) else np.nan


def search(o, C, min_n, max_k=2):
    rows = []
    fams = ["ALL SIGNALS"] + sorted(o.cohort.unique())
    for fam in fams:
        f = o if fam == "ALL SIGNALS" else o[o.cohort == fam]
        tr, te = f.date < SPLIT, f.date >= SPLIT
        b24, b25 = st(f.loc[tr, Y])[2], st(f.loc[te, Y])[2]
        if not (b24 == b24 and b25 == b25):
            continue
        for k in range(1, max_k + 1):
            for combo in itertools.combinations(C, k):
                if k == 2 and (combo[0].split("_")[0] == combo[1].split("_")[0] and
                               {"buying", "selling"} & set("_".join(combo).split("_")) == {"buying", "selling"}):
                    continue
                m = np.ones(len(f), bool)
                for c in combo:
                    m &= C[c].loc[f.index].values
                n24, w24, m24, _ = st(f.loc[tr & m, Y]); n25, w25, m25, a25 = st(f.loc[te & m, Y])
                if n24 < min_n or n25 < min_n:
                    continue
                e24, e25 = m24 - b24, m25 - b25
                rows.append(dict(family=fam, combo=" + ".join(combo), k=k, n_2024=n24, n_2025_26=n25,
                                 win_2025_26=w25, median_2025_26=m25, mean_2025_26=a25, edge_2024=e24, edge_2025_26=e25,
                                 base_2024=b24, base_2025_26=b25,
                                 robust=(e24 >= 0.005 and e25 >= 0.005), harmful=(e24 <= -0.005 and e25 <= -0.005)))
    return pd.DataFrame(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trades", default=os.path.join(ROOT, "data", "backtest_results", "all_factor_trades.csv"))
    ap.add_argument("--min-n", type=int, default=30)
    ap.add_argument("--shuffles", type=int, default=3, help="random-permutation runs to estimate chance 'robust' hits")
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "backtest_results", "combination_search.csv"))
    ap.add_argument("--report", default=os.path.join(ROOT, "docs", "combination_search_report.md"))
    a = ap.parse_args(argv)
    o = pd.read_csv(a.trades, parse_dates=["date"])
    for c in [c for c in o.columns if c.startswith("F_")]:
        o[c] = o[c].fillna(False).astype(bool)
    C = conditions(o)
    R = search(o, C, a.min_n)
    R.to_csv(a.out, index=False)
    # chance baseline: same search with every condition randomly permuted (breaks any real link to returns)
    rng = np.random.default_rng(7); null = []; null_theme = []
    def themes(df):
        if not len(df):
            return pd.Series(dtype=float)
        x = df[df.robust & (df.family != "ALL SIGNALS")]
        return pd.Series([c for combo in x.combo for c in combo.split(" + ")]).value_counts()
    for rep in range(a.shuffles):
        Cs = {k: pd.Series(rng.permutation(v.values), index=v.index) for k, v in C.items()}
        Rs = search(o, Cs, a.min_n)
        null.append(int(Rs.robust.sum()) if len(Rs) else 0)
        null_theme.append(themes(Rs))
    exp_false = float(np.mean(null)) if null else float("nan")
    pct = lambda v: "" if v != v else f"{v*100:+.1f}%"
    win = lambda v: "" if v != v else f"{v*100:.0f}%"
    L = ["# Combination search: engine signals x leverage / off-market / flows / events / profile / confluence", "",
         f"{len(o):,} signal trades; 14-day net return (entry t+1 open, 0.35% cost). A combination is ROBUST when it beats the "
         f"signal family's own baseline median by >= 0.5 pt in BOTH 2024 and 2025-26 with >= {a.min_n} trades in each. "
         f"{len(R):,} combinations had enough trades; {int(R.robust.sum()) if len(R) else 0} are robust, "
         f"{int(R.harmful.sum()) if len(R) else 0} are robustly harmful.", "",
         f"**Chance check:** with conditions randomly shuffled, the same search finds on average {exp_false:.0f} 'robust' "
         f"combinations (runs: {null}). Real robust count {int(R.robust.sum()) if len(R) else 0} vs chance {exp_false:.0f} -> "
         f"{'well above chance' if len(R) and R.robust.sum() > 2 * max(exp_false, 1) else 'NOT clearly above chance: treat individual combinations as hypotheses'}.", ""]
    def table(df, title, n=25):
        nonlocal L
        L += [f"## {title}", "", "| Family | Combination | n 2024 / 2025-26 | Win 25-26 | Median 25-26 (base) | Mean 25-26 | Edge 2024 | Edge 2025-26 |",
              "|---|---|---|---|---|---|---|---|"]
        for r in df.head(n).itertuples():
            L.append(f"| {r.family} | {r.combo} | {r.n_2024} / {r.n_2025_26} | {win(r.win_2025_26)} | {pct(r.median_2025_26)} ({pct(r.base_2025_26)}) | "
                     f"{pct(r.mean_2025_26)} | {pct(r.edge_2024)} | {pct(r.edge_2025_26)} |")
        L += [""]
    if len(R):
        th = themes(R); nt = pd.concat(null_theme, axis=1).fillna(0).mean(axis=1) if null_theme else pd.Series(dtype=float)
        hm = R[R.harmful & (R.family != "ALL SIGNALS")]
        hth = pd.Series([c for combo in hm.combo for c in combo.split(" + ")]).value_counts() if len(hm) else pd.Series(dtype=float)
        L += ["## Themes: how often each condition appears in robust combinations across signal families", "",
              "A condition that keeps showing up across many different scanners (well above its shuffled-chance count) is far "
              "more trustworthy than any single combination.", "",
              "| Condition | In robust (helpful) combos | Chance (shuffled) | In robustly harmful combos | Read |", "|---|---|---|---|---|"]
        for c in sorted(set(th.index) | set(hth.index), key=lambda c: -(th.get(c, 0) - nt.get(c, 0))):
            hv, cv, bv = int(th.get(c, 0)), nt.get(c, 0.0), int(hth.get(c, 0))
            read = ("credible HELPER" if hv >= max(3, 2 * cv) and bv <= hv / 3 else
                    "credible WARNING" if bv >= max(3, 2 * cv) and hv <= bv / 3 else "inconclusive")
            L.append(f"| {c} | {hv} | {cv:.1f} | {bv} | {read} |")
        L += [""]
        rob = R[R.robust].sort_values(["edge_2025_26"], ascending=False)
        table(rob, "Robust combinations (help in both periods), best first", 40)
        harm = R[R.harmful].sort_values(["edge_2025_26"])
        table(harm, "Robustly harmful combinations (avoid)", 25)
        wy = R[R.family.str.startswith("Wyckoff 1.0")].sort_values("edge_2025_26", ascending=False)
        table(wy, "Wyckoff 1.0 (READY / EXTREME) with every condition - all tested, best first", 40)
    L += ["Off-market conditions are market-wide (same value for every stock that day). Historical tendencies, not guarantees."]
    open(a.report, "w").write("\n".join(L) + "\n")
    print("\n".join(L[:6]))
    print(f"report -> {a.report}")


if __name__ == "__main__":
    main()
