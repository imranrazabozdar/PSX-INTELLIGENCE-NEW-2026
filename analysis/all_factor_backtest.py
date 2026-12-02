"""All-factor backtest: technical/pattern signals + every noise/context layer together (offline research).

Signals: BULL signals of the app's 12 scanners (scanner_signals.csv) + own setups (squeeze, EMA50 reclaim,
Wyckoff READY/EXTREME). Trade: entry t+1 open (skip locked upper circuit), 0.35% cost, exit close t+14
(also t+5 / t+30 reported). One trade per signal family per symbol per 14 days.

Skip-filters, all known at the signal close:
  market      kse_bear                      KSE-100 close < EMA50 < EMA200
  sector      sector_leading                stock's PSX sector beat KSE-100 by >= 3% over 20d (late)
  events      results_7d, exdate_28d, inquiry_30d (+ catalyst_5d tested as a positive)
  intraday    h1_gap_fade                   hour-1 spike > +3% closing in bottom 30% of the day range
              h1_below_vwap                 session close below the session VWAP
  leverage    mts_jump_1d (open MTS +5% d/d), mts_expensive (rate >= +300 bps over median), mfs_surge_5d (+10%)
  flows       sector_smart_selling_3d, sector_retail_buying_3d
  profile     follows_kse                   250d correlation with KSE-100 >= 0.6
  offmarket   offmarket_* (market-wide, when data/nccpl/fipi_lipi_totals exists)
Method: (1) each filter alone, TRUE vs FALSE, per period; (2) greedy stacking chosen on 2024 only (add the skip-filter
that most improves the 14d median while keeping >= 40% of trades and n >= 150; stop below +0.25 pt), then the
chosen stack is scored once on 2025-26.
"""
import argparse
import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reverse_engineer_flows_and_leverage as R  # noqa: E402

SPLIT = pd.Timestamp("2025-01-01")
H = 14


def offmarket_daily(nccpl_dir):
    fs = sorted(glob.glob(os.path.join(nccpl_dir, "fipi_lipi_totals", "*.csv")))
    if not fs:
        return None
    t = pd.concat([pd.read_csv(f) for f in fs if os.path.getsize(f) > 0], ignore_index=True)
    t["date"] = pd.to_datetime(t.date)
    t["off"] = t.market.astype(str).str.upper().str.contains("OFF|OMKT", regex=True)
    o = t[t.off].copy()
    if o.empty:
        return None
    o["grp"] = np.select([o.participant.str.contains("COMPAN", case=False), o.participant.str.contains("BROKER", case=False),
                          o.side.eq("FIPI")], ["companies", "broker", "foreign"], "other_local")
    p = o.pivot_table(index="date", columns="grp", values="net_value_pkr", aggfunc="sum").fillna(0)
    gross = o.assign(g=o.buy_value_pkr.abs() + o.sell_value_pkr.abs()).groupby("date").g.sum()
    p["gross"] = gross
    p["gross_spike"] = p.gross > 2.5 * p.gross.shift(1).rolling(20, min_periods=5).median()
    return p


def build(a):
    inp = R.load_inputs(a)
    panel, kret = R.build_panel(inp)
    panel = panel[panel.date >= "2024-01-01"].reset_index(drop=True)
    # sector vs KSE (20d) and index link (250d corr)
    k = inp["kse"]; k20 = k / k.shift(20) - 1
    g = panel.groupby("symbol")
    panel["r20"] = g.close.transform(lambda s: s / s.shift(20) - 1)
    sec_r = panel.groupby(["psx_sector", "date"]).r20.median().rename("sec_r20")
    panel = panel.join(sec_r, on=["psx_sector", "date"])
    panel["sector_leading"] = (panel.sec_r20 - panel.date.map(k20)) >= 0.03
    kr = k.pct_change()
    panel["kr"] = panel.date.map(kr)
    panel["follows_kse"] = (g.ret1.transform(lambda s: s) if False else panel.ret1).groupby(panel.symbol).transform(
        lambda s: s.rolling(250, min_periods=120).corr(panel.loc[s.index, "kr"])) >= 0.6
    om = offmarket_daily(a.nccpl_dir)
    if om is not None:
        for c in om.columns:
            panel[f"om_{c}"] = panel.date.map(om[c])
    # signals
    sig = []
    if inp.get("signals") is not None:
        s = inp["signals"]; s = s[s.side == "BULL"][["scanner", "symbol", "date"]]
        s["family"] = s.scanner.str.replace(r" \(daily-BB proxy\)", "", regex=True)
        sig.append(s[["family", "symbol", "date"]])
    own = panel[panel.tech_setup][["symbol", "date"]].assign(family="OWN setups")
    sig.append(own)
    S = pd.concat(sig, ignore_index=True)
    S = S[(S.date >= panel.date.min())]
    S = S.merge(panel[["symbol", "date", "turn20"]], on=["symbol", "date"], how="inner")
    S = S[S.turn20 >= 5e5].rename(columns={"family": "cohort"})
    S = R.dedupe(S, 14)
    S = R.event_flags(S, inp.get("meetings"), inp.get("titles"))
    o = R.outcomes(panel, S, kret, leveraged=False)
    cols = ["symbol", "date", "kse_regime", "sector_leading", "h1_gap_and_fade_flag", "h1_close_above_vwap",
            "mts_chg_1d", "mts_chg_3d", "net_flow_ratio", "rate_spread_bps", "mfs_chg_5d", "smart_net_3d", "retail_net_3d", "follows_kse"] + \
           [c for c in panel.columns if c.startswith("om_")]
    o = o.merge(panel[[c for c in cols if c in panel]].drop_duplicates(["symbol", "date"]), on=["symbol", "date"], how="left")
    o = o.merge(S[["cohort", "symbol", "date", "ev_results_7d", "ev_exdate_28d", "ev_inquiry_30d", "ev_catalyst_5d"]],
                on=["cohort", "symbol", "date"], how="left")
    F = {
        "kse_bear": o.kse_regime.eq("BEAR"),
        "sector_leading": o.sector_leading.fillna(False).astype(bool),
        "results_7d": o.ev_results_7d.fillna(False).astype(bool),
        "exdate_28d": o.ev_exdate_28d.fillna(False).astype(bool),
        "inquiry_30d": o.ev_inquiry_30d.fillna(False).astype(bool),
        "no_catalyst_5d": ~o.ev_catalyst_5d.fillna(False).astype(bool),
        "h1_gap_fade": o.h1_gap_and_fade_flag.fillna(False).astype(bool),
        "h1_below_vwap": o.h1_close_above_vwap.eq(False),
        "mts_jump_1d": o.mts_chg_1d.fillna(0) >= 0.05,
        "mts_expensive": o.rate_spread_bps.fillna(-1e9) >= 300,
        "mfs_surge_5d": o.mfs_chg_5d.fillna(0) >= 0.10,
        "sector_smart_selling_3d": o.smart_net_3d.fillna(0) < 0,
        "sector_retail_buying_3d": o.retail_net_3d.fillna(0) > 0,
        "follows_kse": o.follows_kse.fillna(False).astype(bool),
    }
    if "om_companies" in o:
        F["offmkt_companies_selling"] = o.om_companies.fillna(0) < 0
        F["offmkt_broker_selling"] = o.om_broker.fillna(0) < 0 if "om_broker" in o else False
        F["offmkt_gross_spike"] = o.om_gross_spike.fillna(False).astype(bool)
    for k_, v in F.items():
        o[f"F_{k_}"] = v
    return o, list(F)


def med(x):
    return x.median() if len(x) else np.nan


LEVERAGE = ("mts_jump_1d", "mts_expensive", "mfs_surge_5d")


def single(o, filters, y):
    rows = []
    elig = o.mts_chg_1d.notna() | o.rate_spread_bps.notna()
    for f in filters:
        m = o[f"F_{f}"]
        uni = elig if f in LEVERAGE else o.date.notna()        # leverage: compare like with like (stocks with an MTS/MFS book)
        if f == "mfs_surge_5d":
            uni = o.mfs_chg_5d.notna()
        for per, pm in (("ALL", uni), ("2024", uni & (o.date < SPLIT)), ("2025-26", uni & (o.date >= SPLIT))):
            a, b = o.loc[pm & m, y].dropna(), o.loc[pm & ~m, y].dropna()
            rows.append(dict(filter=f, period=per, n_true=len(a), n_false=len(b), win_true=(a > 0).mean() if len(a) else np.nan,
                             win_false=(b > 0).mean() if len(b) else np.nan, med_true=med(a), med_false=med(b)))
    return pd.DataFrame(rows)


def greedy(train, filters, y, min_keep=0.40, min_n=150, min_gain=0.0025):
    chosen, keep = [], np.ones(len(train), bool)
    base = med(train.loc[keep, y].dropna())
    path = [("(none)", int(keep.sum()), base)]
    while True:
        best = None
        for f in filters:
            if f in chosen:
                continue
            k2 = keep & ~train[f"F_{f}"].values
            x = train.loc[k2, y].dropna()
            if len(x) < min_n or k2.sum() < min_keep * len(train):
                continue
            g = med(x) - base
            if best is None or g > best[1]:
                best = (f, g, k2, med(x))
        if best is None or best[1] < min_gain:
            break
        chosen.append(best[0]); keep = best[2]; base = best[3]
        path.append(("+skip " + best[0], int(keep.sum()), base))
    return chosen, path


def stats(x):
    x = x.dropna()
    return dict(n=len(x), win=(x > 0).mean() if len(x) else np.nan, median=med(x), mean=x.mean() if len(x) else np.nan)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nccpl-dir", default=os.path.join(R.ROOT, "data", "nccpl"))
    for k in ("prices", "hourly", "indices", "meetings", "titles", "signals"):
        ap.add_argument("--" + k)
    ap.add_argument("--out-dir", default=os.path.join(R.ROOT, "data", "backtest_results"))
    ap.add_argument("--report", default=os.path.join(R.ROOT, "docs", "all_factor_backtest_report.md"))
    a = ap.parse_args(argv)
    o, filters = build(a)
    y = f"net_t{H}"
    o.to_csv(os.path.join(a.out_dir, "all_factor_trades.csv"), index=False)
    SG = single(o, filters, y)
    tr, te = o[o.date < SPLIT], o[o.date >= SPLIT]
    chosen, path = greedy(tr, filters, y)
    keep_te = np.ones(len(te), bool)
    for f in chosen:
        keep_te &= ~te[f"F_{f}"].values
    fam = []
    for c, g in o.groupby("cohort"):
        gt, gs = g[g.date < SPLIT], g[g.date >= SPLIT]
        kk = np.ones(len(gs), bool)
        for f in chosen:
            kk &= ~gs[f"F_{f}"].values
        fam.append(dict(family=c, raw_2025_26=stats(gs[y]), filtered_2025_26=stats(gs.loc[kk, y]), raw_2024=stats(gt[y])))
    pct = lambda v: "" if v != v else f"{v*100:+.1f}%"
    win = lambda v: "" if v != v else f"{v*100:.0f}%"
    L = ["# All-factor backtest: signals + announcements + market + sector + intraday + leverage + flows", "",
         f"Signals: app scanners (BULL) + own setups; {len(o):,} trades (2024: {len(tr):,}, 2025-26: {len(te):,}). "
         f"Entry t+1 open, 0.35% cost, {H}-day hold. Filters are 'skip when TRUE' and use only information known at the signal close.", "",
         "## 1. Each factor alone (14-day net, TRUE vs FALSE)", "",
         "| Factor (skip if TRUE) | n TRUE | Win TRUE / FALSE | Median TRUE / FALSE (ALL) | Gap 2024 | Gap 2025-26 | Verdict |",
         "|---|---|---|---|---|---|---|"]
    for f, g in SG.groupby("filter", sort=False):
        g = g.set_index("period"); al = g.loc["ALL"]
        g24 = g.loc["2024", "med_true"] - g.loc["2024", "med_false"]; g25 = g.loc["2025-26", "med_true"] - g.loc["2025-26", "med_false"]
        v = ("insufficient" if al.n_true < 40 else "SKIP helps (both periods)" if g24 <= -.005 and g25 <= -.005 else
             "TRUE is better (both periods)" if g24 >= .005 and g25 >= .005 else "no stable effect")
        L.append(f"| {f} | {int(al.n_true)} | {win(al.win_true)} / {win(al.win_false)} | {pct(al.med_true)} / {pct(al.med_false)} | "
                 f"{pct(g24)} | {pct(g25)} | {v} |")
    L += ["", "## 2. Filter stack chosen on 2024 only (greedy), then scored once on 2025-26", "",
          "| Step (2024 training) | Trades kept | 14d median |", "|---|---|---|"]
    L += [f"| {s} | {n} | {pct(m)} |" for s, n, m in path]
    r, f_ = stats(te[y]), stats(te.loc[keep_te, y])
    L += ["", f"**Chosen stack:** {', '.join('skip ' + c for c in chosen) or '(none)'}", "",
          "| 2025-26 (unseen) | Trades | Win | Median | Mean |", "|---|---|---|---|---|",
          f"| All signals | {r['n']} | {win(r['win'])} | {pct(r['median'])} | {pct(r['mean'])} |",
          f"| With chosen stack | {f_['n']} | {win(f_['win'])} | {pct(f_['median'])} | {pct(f_['mean'])} |", "",
          "## 3. Per signal family, 2025-26 raw vs with the stack", "",
          "| Family | Raw n / win / median | Filtered n / win / median | 2024 raw median |", "|---|---|---|---|"]
    for d in sorted(fam, key=lambda d: -(d["filtered_2025_26"]["median"] if d["filtered_2025_26"]["median"] == d["filtered_2025_26"]["median"] else -9)):
        rr, ff, r4 = d["raw_2025_26"], d["filtered_2025_26"], d["raw_2024"]
        if rr["n"] < 20:
            continue
        L.append(f"| {d['family']} | {rr['n']} / {win(rr['win'])} / {pct(rr['median'])} | {ff['n']} / {win(ff['win'])} / {pct(ff['median'])} | {pct(r4['median'])} |")
    pre = ["exdate_28d", "results_7d", "inquiry_30d", "mts_jump_1d"]
    L += ["", "## 4. Pre-registered stack (rules validated BEFORE this test, not mined here)", "",
          "Skip: " + ", ".join(pre) + ". Prefer: catalyst within 5 days (reported separately).", "",
          "| Period | All signals n / win / median / mean | With pre-registered stack | Stack + catalyst only |", "|---|---|---|---|"]
    for per, g in (("2024", tr), ("2025-26", te), ("ALL", o)):
        kk = np.ones(len(g), bool)
        for f in pre:
            kk &= ~g[f"F_{f}"].values
        cat = kk & ~g["F_no_catalyst_5d"].values
        s0, s1, s2 = stats(g[y]), stats(g.loc[kk, y]), stats(g.loc[cat, y])
        fmt = lambda s: f"{s['n']} / {win(s['win'])} / {pct(s['median'])} / {pct(s['mean'])}"
        L.append(f"| {per} | {fmt(s0)} | {fmt(s1)} | {fmt(s2)} |")
    L += ["", "Off-market factors are market-wide (participant x market totals), not per stock; included only when the "
          "totals data has been downloaded. Historical tendencies, not guarantees."]
    open(a.report, "w").write("\n".join(L) + "\n")
    SG.to_csv(os.path.join(a.out_dir, "all_factor_single_filters.csv"), index=False)
    print("\n".join(L))


if __name__ == "__main__":
    main()
