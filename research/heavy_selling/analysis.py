"""Heavy-selling analysis (PLAN.md). Reads _heavy_long.pkl from heavy_selling.py. DEV is exploration; VAL/LEG re-looks."""
import json, math
import numpy as np, pandas as pd
R = json.load(open("heavy_selling_results.json"))
X = pd.read_pickle("_heavy_long.pkl")
rng = np.random.default_rng(7)
HS = [1, 3, 5, 10, 20]
CONTROLS = ["kse5", "kse20", "sec5", "sec20", "idio5", "ret1", "ret20", "vol20", "logturn60", "amihud20", "regime", "Msel"]
dates = X.index.get_level_values(0)

def cluster_ols(df, y, xcols):
    d = df.dropna(subset=[y] + xcols)
    Xm = np.column_stack([np.ones(len(d))] + [d[c].values.astype(float) for c in xcols])
    yv = d[y].values.astype(float)
    XtX_inv = np.linalg.pinv(Xm.T @ Xm)
    b = XtX_inv @ Xm.T @ yv
    e = yv - Xm @ b
    g = d.index.get_level_values(0).values
    meat = np.zeros((Xm.shape[1], Xm.shape[1]))
    ug = np.unique(g)
    for u in ug:
        idx = g == u
        s = Xm[idx].T @ e[idx]
        meat += np.outer(s, s)
    n, k, G = len(d), Xm.shape[1], len(ug)
    adj = (G / (G - 1)) * ((n - 1) / (n - k))
    V = adj * XtX_inv @ meat @ XtX_inv
    se = np.sqrt(np.diag(V))
    return {c: dict(coef=float(b[i + 1]), se=float(se[i + 1]), t=float(b[i + 1] / se[i + 1]), ci=[float(b[i + 1] - 1.96 * se[i + 1]), float(b[i + 1] + 1.96 * se[i + 1])]) for i, c in enumerate(xcols)} | {"n": int(n), "dates": int(G)}

def date_clustered_mean(s):
    s = s.dropna()
    if len(s) < 5: return dict(n=len(s), mean=float(s.mean()) if len(s) else None)
    d = s.index.get_level_values(0)
    g = s.groupby(d).agg(["sum", "size"])
    # cluster by date: each date contributes its sum; mean of event returns with date-cluster SE
    mean = s.mean()
    resid = s - mean
    r_by_date = resid.groupby(d).sum()
    G = len(r_by_date)
    se = math.sqrt((r_by_date ** 2).sum() * G / (G - 1)) / len(s)
    return dict(n=int(len(s)), dates=int(G), mean=float(mean), se_date_cluster=float(se), ci95=[float(mean - 1.96 * se), float(mean + 1.96 * se)])

# ---------------- 1 & 3: event means with date-clustered inference, by period, all horizons, stock vs market
T = {}
for sp in ["DEV", "VAL", "LEG"]:
    m = X[X.split == sp]
    ev = m[m.ev3]
    dn = m[m.dn3]
    T[sp] = {"events": {f"fex{h}": date_clustered_mean(ev[f"fex{h}"]) for h in HS},
             "events_sector_excess_h5": date_clustered_mean(ev["fsec5"]),
             "three_down_normal_volume_fex5": date_clustered_mean(dn["fex5"]),
             "all_stock_days_fex5": date_clustered_mean(m["fex5"]),
             "exec_net_h5_cost0.5": date_clustered_mean(ev["exec5"]),
             "exec_net_h5_cost1.0": date_clustered_mean(ev["exec5"] - 0.005),
             "exec_net_h5_cost1.5": date_clustered_mean(ev["exec5"] - 0.010),
             "exec_net_h20_cost0.5": date_clustered_mean(ev["exec20"]),
             "exec_net_h10_cost0.5": date_clustered_mean(ev["exec10"]),
             "exec_net_h1_cost0.5": date_clustered_mean(ev["exec1"]),
             "exec_net_h3_cost0.5": date_clustered_mean(ev["exec3"])}
R["T1_T3_event_means"] = T

# ---------------- 1: controlled regression (pooled all stock-days, date-clustered)
Reg = {}
for sp in ["DEV", "VAL", "LEG"]:
    m = X[X.split == sp].copy()
    m["ev"] = m.ev3.astype(float)
    m["dn"] = m.dn3.astype(float)
    Reg[sp] = {"no_controls": cluster_ols(m, "fex5", ["ev"])["ev"],
               "reversal_controls_only": cluster_ols(m, "fex5", ["ev", "ret1", "ret20", "idio5"])["ev"],
               "all_controls": cluster_ols(m, "fex5", ["ev"] + CONTROLS)["ev"],
               "all_controls_sector_excess": cluster_ols(m, "fsec5", ["ev"] + CONTROLS)["ev"],
               "all_controls_h1": cluster_ols(m, "fex1", ["ev"] + CONTROLS)["ev"],
               "all_controls_h20": cluster_ols(m, "fex20", ["ev"] + CONTROLS)["ev"],
               "three_down_normal_vs_ordinary": cluster_ols(m[m.ev3 | m.dn3], "fex5", ["ev"])["ev"]}
R["T1_regression_ev_coefficient"] = Reg
# stock-specific vs market-wide split
G = {}
for sp in ["DEV", "VAL", "LEG"]:
    m = X[(X.split == sp) & X.ev3]
    G[sp] = {reg: {"n": int((m.mkt_regime == reg).sum()), "fex5": date_clustered_mean(m[m.mkt_regime == reg]["fex5"])} for reg in ["stock_specific", "market_selloff"]}
R["T2_stock_vs_market_split"] = G
print("T1-T3 ok", flush=True)

# ---------------- 2b: stock-specific events only, controlled regression
Rs = {}
for sp in ["DEV", "VAL"]:
    m = X[(X.split == sp) & ((X.mkt_regime == "stock_specific") | (X.ev3 == False))].copy()
    m["ev"] = m.ev3.astype(float)
    Rs[sp] = cluster_ols(m, "fex5", ["ev"] + CONTROLS)["ev"]
R["T2b_stock_specific_controlled"] = Rs

# ---------------- 4: post-event sequences (descriptive; regression within events, DEV then VAL)
seq = {}
for sp in ["DEV", "VAL"]:
    ev = X[(X.split == sp) & X.ev3].dropna(subset=["post_vol", "post_absret", "post_range", "fex5"]).copy()
    ev = ev.assign(post_vol_c=ev.post_vol, post_absret_c=ev.post_absret, post_range_c=ev.post_range)
    seq[sp] = {"n": int(len(ev)),
               "corr_post_vol_fex5": float(ev[["post_vol", "fex5"]].corr().iloc[0, 1]),
               "corr_post_absret_fex5": float(ev[["post_absret", "fex5"]].corr().iloc[0, 1]),
               "corr_post_range_fex5": float(ev[["post_range", "fex5"]].corr().iloc[0, 1]),
               "contraction_share_post_vol_lt1": float((ev.post_vol < 1).mean()),
               "fex5_when_contraction": float(ev[ev.post_vol < 1].fex5.mean()),
               "fex5_when_expansion": float(ev[ev.post_vol >= 1].fex5.mean()),
               "fex5_when_stabilised": float(ev[ev.post_absret <= 1].fex5.mean()),
               "fex5_when_not_stabilised": float(ev[ev.post_absret > 1].fex5.mean()),
               "fex5_when_range_compressed": float(ev[ev.post_range < 1].fex5.mean()),
               "fex5_when_range_expanded": float(ev[ev.post_range >= 1].fex5.mean())}
R["T4_post_event_sequences_descriptive"] = seq
# does post-event information improve prediction beyond the pre-event event dummy? (uses post-event data: NOT tradable; shown only as a diagnostic)
R["T4_diagnostic_note"] = "post-event variables are observed after t and are not tradable predictors; used only to show whether the pattern's dispersion is explained by post-event state."

# ---------------- 5: heterogeneity: liquidity, regime, sector (DEV-defined groups applied to VAL/LEG)
H = {}
for sp in ["DEV", "VAL", "LEG"]:
    m = X[(X.split == sp) & X.ev3]
    H[sp] = {"liquidity": {lv: date_clustered_mean(m[m.liq == lv]["fex5"]) for lv in ["low", "mid", "high"]},
             "regime": {"above_sma200": date_clustered_mean(m[m.regime == 1]["fex5"]), "below_sma200": date_clustered_mean(m[m.regime == 0]["fex5"])}}
R["T5_heterogeneity"] = H
dev_sec = X[(X.split == "DEV") & X.ev3].groupby("sector").size()
sec_ok = dev_sec[dev_sec >= 30].index.tolist()
SEC = {}
for sp in ["DEV", "VAL", "LEG"]:
    m = X[(X.split == sp) & X.ev3 & X.sector.isin(sec_ok)]
    SEC[sp] = {s: {"n": int((m.sector == s).sum()), "fex5_mean": float(m[m.sector == s].fex5.mean())} for s in sec_ok}
R["T5_sector_groups_selected_on_DEV_counts"] = {"sectors": sec_ok, "by_period": SEC}

# ---------------- 6: concentration
CON = {}
for sp in ["DEV", "VAL", "LEG"]:
    ev = X[(X.split == sp) & X.ev3].reset_index()
    st = ev.groupby("symbol").fex5.agg(["sum", "size"]).sort_values("sum", ascending=False)
    dt = ev.groupby("date").fex5.agg(["sum", "size"]).sort_values("sum", ascending=False)
    total = ev.fex5.sum()
    keep_s = ev[~ev.symbol.isin(st.head(10).index)]
    keep_d = ev[~ev.date.isin(dt.head(5).index)]
    CON[sp] = {"events": int(len(ev)), "distinct_stocks": int(ev.symbol.nunique()), "distinct_dates": int(ev.date.nunique()),
               "max_events_per_date": int(ev.groupby("date").size().max()),
               "top10_stock_share_of_event_excess_sum": float(st.head(10)["sum"].sum() / total) if total else None,
               "top10_date_share_of_event_excess_sum": float(dt.head(10)["sum"].sum() / total) if total else None,
               "mean_fex5_excl_top10_stocks": float(keep_s.fex5.mean()) if len(keep_s) else None,
               "mean_fex5_excl_top5_dates": float(keep_d.fex5.mean()) if len(keep_d) else None,
               "top10_stocks": st.head(10).index.tolist(), "top5_dates": [str(d.date()) for d in dt.head(5).index]}
R["T6_concentration"] = CON

# ---------------- 7: matched random placebo and ordinary three-day reversal
PL = {}
for sp in ["DEV", "VAL", "LEG"]:
    m = X[X.split == sp].dropna(subset=["fex5", "liq"]).reset_index()  # columns: date, symbol
    ev = m[m.ev3]
    real = ev.fex5.mean()
    pool = m[~m.ev3]
    grp = {k: v.fex5.values for k, v in pool.groupby(["date", "liq"])}
    draws = []
    for _ in range(200):
        vals = []
        for k, e in ev.groupby(["date", "liq"]):
            if k in grp:
                vals.extend(rng.choice(grp[k], size=len(e), replace=True))
        if vals: draws.append(float(np.mean(vals)))
    # ordinary reversal: stocks in the bottom decile of their 5-day return within date (no volume condition)
    m["r5_dec"] = m.groupby("date")["ret5"].rank(pct=True)
    rev = m[(m.r5_dec <= 0.10) & (~m.ev3)]
    PL[sp] = {"events_mean_fex5": float(real), "matched_random_mean": float(np.mean(draws)), "matched_random_p95": float(np.percentile(draws, 95)),
              "matched_random_p_value_one_sided": float(np.mean(np.array(draws) >= real)), "draws": len(draws),
              "ordinary_bottom_ret5_decile_fex5": float(rev.fex5.mean()), "ordinary_bottom_ret5_decile_n": int(len(rev)),
              "three_down_normal_volume_fex5": float(m[m.dn3].fex5.mean()) if m.dn3.any() else None}
R["T7_matched_placebo"] = PL
json.dump(R, open("heavy_selling_results.json", "w"), indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print("T4-T7 ok", flush=True)
