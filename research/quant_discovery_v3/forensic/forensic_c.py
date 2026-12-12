"""Forensic audit of Experiment 3 (frozen rule untouched). Exploratory unless marked CONFIRMATORY.
Frozen rule: HGB(depth3, 200 iters, lr .05, seed 1) on top3 = ret5, amihud, compress; fit on DEV; score VAL.
VAL is NOT clean (used in PASL/upper-lock development). Every VAL number here is a re-look, labelled as such."""
import json, itertools
import numpy as np, pandas as pd
from scipy.stats import spearmanr  # noqa: F401  (scipy may be absent; fallback below)
from sklearn.feature_selection import mutual_info_regression
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from common import build, split, FEATS

RNG = np.random.default_rng(7)
long, W = build()
dev, val, leg = split(long)
R = {"notes": "Exploratory re-analysis of Experiment 3. VAL inspected; not confirmatory."}

def mk():
    return HistGradientBoostingRegressor(max_depth=3, max_iter=200, learning_rate=0.05, random_state=1)

def spread(df, score, col="y", weights=None):
    out, lo = [], []
    d = df.assign(_s=np.asarray(score))
    for _, x in d.groupby(level=0):
        if len(x) < 30:
            continue
        r = x["_s"].rank(pct=True)
        out.append(x.loc[r >= 0.9, col].mean() - x.loc[r <= 0.1, col].mean())
        lo.append(x.loc[r >= 0.9, col].mean() - x[col].mean())
    return float(np.nanmean(out)), float(np.nanmean(lo)), int(len(out))

def day_ic(df, score):
    ics = []
    d = df.assign(_s=np.asarray(score))
    for _, x in d.groupby(level=0):
        if len(x) < 30: continue
        ics.append(x["_s"].rank().corr(x["y"].rank()))
    return float(np.mean(ics))

# ---------------- A. Univariate: each feature alone, DEV and VAL, plus rank IC
A = {}
for f in FEATS:
    A[f] = {"DEV_spread_raw_sign": spread(dev, dev[f])[0], "VAL_spread_raw_sign": spread(val, val[f])[0],
            "DEV_IC": day_ic(dev, dev[f]), "VAL_IC": day_ic(val, val[f])}
    # the decile spread is ranked on the feature itself (higher = long)
for f in FEATS:
    A[f]["VAL_longonly_top_decile_rawfeature"] = spread(val, val[f])[1]
    A[f]["VAL_longonly_bottom_decile_rawfeature"] = spread(val, -val[f].values)[1]
R["A_univariate"] = A

# ---------------- B. Model families (fit DEV, score VAL) for each feature set
def fit_eval(cols, kind):
    if kind == "hgb":
        m = mk().fit(dev[cols].values, dev["y"].values); s = m.predict(val[cols].values)
    elif kind == "lin":
        m = LinearRegression().fit(dev[cols].values, dev["y"].values); s = m.predict(val[cols].values)
    elif kind == "lin_pairs":  # additive + all pairwise products (explicit interactions)
        def X(df):
            Z = df[cols].values
            pr = [Z[:, i] * Z[:, j] for i, j in itertools.combinations(range(len(cols)), 2)]
            return np.column_stack([Z] + pr) if pr else Z
        m = LinearRegression().fit(X(dev), dev["y"].values); s = m.predict(X(val))
    v, lo, n = spread(val, s)
    return {"VAL_spread": v, "VAL_longonly_vs_univ": lo, "VAL_days": n, "VAL_IC": day_ic(val, s)}

B = {}
for k in [1, 2, 3]:
    for cols in itertools.combinations(FEATS, k):
        key = "+".join(cols)
        B[key] = {"hgb": fit_eval(list(cols), "hgb")}
        if k >= 2:
            B[key]["lin_additive"] = fit_eval(list(cols), "lin")
            B[key]["lin_pairs"] = fit_eval(list(cols), "lin_pairs")
B["ALL6"] = {"hgb": fit_eval(FEATS, "hgb"), "lin_additive": fit_eval(FEATS, "lin"), "lin_pairs": fit_eval(FEATS, "lin_pairs")}
R["B_models"] = B

# ---------------- C. Ablation (retrain on remaining) and permutation importance on frozen top3
TOP3 = ["ret5", "amihud", "compress"]
C = {"frozen_top3": fit_eval(TOP3, "hgb")}
C["ablation_ALL6_vs_top3_lin_additive_note"] = "see B_models for ALL6 linear-additive"
C["drop_one_retrain"] = {f: fit_eval([c for c in TOP3 if c != f], "hgb") for f in TOP3}
frozen = mk().fit(dev[TOP3].values, dev["y"].values)
base = spread(val, frozen.predict(val[TOP3].values))[0]
perm = {}
for f in TOP3:
    drops = []
    for s in range(5):
        vv = val.copy()
        vv[f] = RNG.permutation(vv[f].values)
        drops.append(base - spread(vv, frozen.predict(vv[TOP3].values))[0])
    perm[f] = {"mean_drop_in_spread": float(np.mean(drops)), "sd": float(np.std(drops))}
C["perm_importance_VAL"] = perm
R["C_ablation"] = C

# ---------------- D. Subgroups (frozen model, VAL): liquidity, volatility, regime
score = frozen.predict(val[TOP3].values)
vv = val.assign(_s=score)
liq_q = pd.qcut(vv.turn60.rank(method="first"), 3, labels=["illiquid", "mid", "liquid"])
vol_q = pd.qcut(vv.vol20.rank(method="first"), 3, labels=["lowvol", "midvol", "highvol"])
D = {}
for name, g in [("liquidity", liq_q), ("volatility", vol_q), ("kse_regime", vv.regime.map({1.0: "above_sma200", 0.0: "below_sma200"}))]:
    D[name] = {}
    for lv in pd.Series(g).dropna().unique():
        m = (g == lv).values
        if m.sum() < 500: continue
        sub = val[m]
        v, lo, n = spread(sub, score[m])
        D[name][str(lv)] = {"spread": v, "longonly_vs_univ": lo, "rows": int(m.sum()), "days": n}
R["D_subgroups_VAL"] = D

# ---------------- E. Concentration by stock and day (frozen model, VAL)
rows = []
for d, x in vv.groupby(level=0):
    if len(x) < 30: continue
    r = x["_s"].rank(pct=True)
    top = x[r >= 0.9]
    rows.append({"date": d, "top_y": top["y"].mean(), "top_n": len(top), "spread": top["y"].mean() - x.loc[r <= 0.1, "y"].mean(),
                 "lo": top["y"].mean() - x["y"].mean()})
dd = pd.DataFrame(rows).set_index("date")
# per-stock contribution to long-only top-decile PnL
pick = []
for d, x in vv.groupby(level=0):
    if len(x) < 30: continue
    r = x["_s"].rank(pct=True)
    t = x[r >= 0.9].reset_index()
    t["excess"] = t["y"] - x["y"].mean()
    pick.append(t[["symbol", "excess"]])
pk = pd.concat(pick)
contrib = pk.groupby("symbol")["excess"].sum().sort_values(ascending=False)
share_top10 = float(contrib.head(10).sum() / contrib.sum())
top_syms = list(contrib.head(10).index)
v_ex10, lo_ex10, _ = spread(val[~val.index.get_level_values(1).isin(top_syms)], frozen.predict(val.loc[~val.index.get_level_values(1).isin(top_syms), TOP3].values))
# day concentration: drop 5 best and 5 worst days
srt = dd.lo.sort_values()
lo_drop_best5 = float(srt.iloc[:-5].mean())
lo_drop_worst5 = float(srt.iloc[5:].mean())
R["E_concentration"] = {
    "distinct_symbols_in_top_decile": int(contrib.shape[0]),
    "top10_symbols_share_of_excess_pnl": share_top10,
    "top10_symbols": top_syms,
    "longonly_excl_top10_symbols": lo_ex10, "spread_excl_top10_symbols": v_ex10,
    "longonly_mean": float(dd.lo.mean()), "longonly_median_day": float(dd.lo.median()),
    "longonly_drop_best5_days": lo_drop_best5, "longonly_drop_worst5_days": lo_drop_worst5,
    "frac_days_positive_longonly": float((dd.lo > 0).mean()), "days": int(len(dd)),
    "days_top10_share_of_total": float(dd.lo.sort_values().iloc[-10:].sum() / dd.lo.sum()),
}

# ---------------- F. Equal-weight vs liquidity-weighted top decile (long-only, VAL)
eq, lw = [], []
for d, x in vv.groupby(level=0):
    if len(x) < 30: continue
    r = x["_s"].rank(pct=True)
    t = x[r >= 0.9]
    eq.append(t["y"].mean() - x["y"].mean())
    w = t["turn60"] / t["turn60"].sum()
    lw.append((w * t["y"]).sum() - x["y"].mean())
R["F_weighting"] = {"equal_weight_longonly": float(np.mean(eq)), "liquidity_weighted_longonly": float(np.mean(lw))}

# ---------------- G. Non-overlapping 5-session sampling (phases 0..4 of trading days)
dates_val = sorted(val.index.get_level_values(0).unique())
phase = {}
for k in range(5):
    keep = set(dates_val[k::5])
    m = vv.index.get_level_values(0).isin(keep)
    v, lo, n = spread(vv[m], vv["_s"].values[m])
    phase[f"phase{k}"] = {"spread": v, "longonly": lo, "days": n}
R["G_nonoverlap_phases_VAL"] = {"per_phase": phase,
                                "mean_longonly": float(np.mean([p["longonly"] for p in phase.values()]))}

# ---------------- H. Conservative execution, circuit limits, costs, capacity (frozen model, VAL)
def abs_top(df, sc, extra_cost=0.0, mask=None):
    d2 = df if mask is None else df[mask]
    s2 = np.asarray(sc) if mask is None else np.asarray(sc)[mask]
    dd_ = d2.assign(_s=s2, y_adj=d2["y"] - extra_cost)
    out = []
    for _, x in dd_.groupby(level=0):
        if len(x) < 30: continue
        r = x["_s"].rank(pct=True)
        out.append(x.loc[r >= 0.9, "y_adj"].mean())
    return float(np.nanmean(out))

def lo_with(df, sc, extra_cost=0.0, mask=None):
    dfx = df.copy()
    dfx["y_adj"] = dfx["y"] - extra_cost  # y already has 0.5% cost; adjust to scenario cost
    if mask is not None:
        dfx, sc = dfx[mask], sc[mask]
    out = []
    dd_ = dfx.assign(_s=np.asarray(sc))
    for _, x in dd_.groupby(level=0):
        if len(x) < 30: continue
        r = x["_s"].rank(pct=True)
        out.append(x.loc[r >= 0.9, "y_adj"].mean() - x["y_adj"].mean())
    return float(np.mean(out)) if out else float("nan"), len(out)

lock_entry = vv.entry_gap.abs() >= 0.095
lock_exit = vv.exit_day_ret.abs() >= 0.095
H = {}
H["base_cost0.5"] = lo_with(vv, vv["_s"].values)
H["cost1.0"] = lo_with(vv, vv["_s"].values, extra_cost=0.005)
H["cost1.5"] = lo_with(vv, vv["_s"].values, extra_cost=0.010)
H["cost2.0"] = lo_with(vv, vv["_s"].values, extra_cost=0.015)
H["excl_limit_locked_entry_or_exit"] = lo_with(vv, vv["_s"].values, mask=~(lock_entry | lock_exit).values)
H["excl_gap_over_3pct"] = lo_with(vv, vv["_s"].values, mask=(vv.entry_gap.abs() < 0.03).values)
for thr in [10e6, 50e6]:
    H[f"liquidity_turn60_ge_{int(thr/1e6)}M"] = lo_with(vv, vv["_s"].values, mask=(vv.turn60 >= thr).values)
H["ABS_top_decile_net_mean_cost0.5"] = abs_top(vv, vv["_s"].values)
H["ABS_top_decile_net_mean_cost1.0"] = abs_top(vv, vv["_s"].values, extra_cost=0.005)
H["ABS_top_decile_net_mean_cost2.0"] = abs_top(vv, vv["_s"].values, extra_cost=0.015)
H["ABS_top_decile_excl_locked"] = abs_top(vv, vv["_s"].values, mask=(~(lock_entry | lock_exit)).values)
H["ABS_universe_mean_net"] = float(vv["y"].mean())
ent = vv.loc[(vv["_s"].rank(pct=True) >= 0.9).values]
H["top_decile_locked_entry_share"] = float(lock_entry[(vv["_s"].rank(pct=True) >= 0.9).values].mean())
H["top_decile_mean_y_locked_entry"] = float(ent.loc[lock_entry[(vv["_s"].rank(pct=True) >= 0.9).values].values, "y"].mean())
H["top_decile_mean_y_unlocked_entry"] = float(ent.loc[~lock_entry[(vv["_s"].rank(pct=True) >= 0.9).values].values, "y"].mean())
H["frac_entries_limit_locked"] = float(lock_entry.mean())
H["frac_exits_limit_locked"] = float(lock_exit.mean())
R["H_execution_costs_capacity"] = H

# ---------------- I. Placebos (frozen model, VAL)
plc_cs, plc_ts = [], []
tiers = liq_q.astype(str).values
dates_arr = vv.index.get_level_values(0).values
for _ in range(100):
    # cross-section-preserving: shuffle score among stocks within the same date AND liquidity tercile
    s2 = pd.Series(vv["_s"].values).groupby([dates_arr, tiers]).transform(lambda s: RNG.permutation(s.values)).values
    plc_cs.append(spread(vv, s2)[1])
# time-structure placebo: give each stock's score sequence a random lag of 20-120 sessions
for _ in range(100):
    s2 = np.empty(len(vv))
    idx = vv.reset_index()
    tmp = idx.assign(_s=vv["_s"].values)
    out = []
    for sym, g in tmp.groupby("symbol"):
        lag = int(RNG.integers(20, 121))
        g = g.sort_values("date")
        out.append(pd.Series(g["_s"].shift(lag).values, index=g.index))
    s2 = pd.concat(out).reindex(tmp.index).fillna(-9).values + RNG.normal(0, 1e-9, len(tmp))
    plc_ts.append(spread(vv, s2)[1])
R["I_placebos_VAL_longonly"]["_note"] = "time-shift placebo: scores lagged 20-120 sessions within stock"
R["I_placebos_VAL_longonly"] = {
    "observed": float(dd.lo.mean()),
    "cross_section_preserving_mean": float(np.mean(plc_cs)), "cross_section_preserving_p95": float(np.percentile(plc_cs, 95)),
    "time_shift_mean": float(np.mean(plc_ts)), "time_shift_p95": float(np.percentile(plc_ts, 95)),
    "p_value_time_shift": float(np.nanmean(np.array(plc_ts) >= dd.lo.mean())),
}

# ---------------- J. Leakage / feature timing checks
lag1 = val.copy()
lag1_features = val.groupby(level=1)[TOP3].shift(1).fillna(method=None) if False else None
# recompute the frozen score from features lagged one session within stock: if the signal is timely, spread should fall
lagged = val.groupby(level=1)[TOP3].shift(1)
ok = lagged.notna().all(axis=1)
sc_lag = frozen.predict(lagged[ok].values)
v_lag, lo_lag, n_lag = spread(val[ok.values], sc_lag)
R["J_leakage_timing"] = {"longonly_features_lagged_1_session": lo_lag, "days": n_lag,
                         "note": "features computed from data up to close t (verified in common.py); lagging by 1 session should weaken a genuinely timely signal"}
R["J_leakage_timing"]["outcome_definition"] = "open t+1 to close t+5, net of 0.5% cost; entry uses only information at close t"

json.dump(R, open("forensic_c_results.json", "w"), indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(json.dumps(R, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))[:20000])
