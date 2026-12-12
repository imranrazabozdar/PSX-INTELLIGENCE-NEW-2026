"""Pre-breakout volume study. Definitions and decision rules are frozen in PLAN.md (committed before this ran).
Writes research/pre_breakout_volume/results.json (small) and intermediate event table to scratchpad (not in git)."""
import json, sys
import numpy as np, pandas as pd
from scipy import stats
sys.path.insert(0, "/home/user/PSX-INTELLIGENCE-NEW-2026/research/quant_discovery_v3/forensic")
from common import build, DEV, VAL, LEG
HERE = "/home/user/PSX-INTELLIGENCE-NEW-2026/research/pre_breakout_volume"
SCR = "/tmp/claude-0/-home-user-PSX-INTELLIGENCE-NEW-2026/5902a80b-3ad6-571c-8ce7-f8425445f905/scratchpad"
HS = [1, 3, 5, 10, 20]
COSTS = [0.005, 0.01, 0.02]
HYP = ["H1", "H2", "H3", "H4"]
names = json.load(open("/home/user/PSX-INTELLIGENCE-NEW-2026/backend/symbol_names.json"))["map"]

_, W = build()
O, H, L, C, V, Cf, ret, kse, dates, syms, uses = (W[k] for k in ["O", "H", "L", "C", "V", "Cf", "ret", "kse", "dates", "syms", "uses"])
sector = pd.Series({s: names.get(s, {}).get("sector", "UNKNOWN") for s in syms})
R = {}

# ---------------- 1. data audit
rawr = C / C.shift(1) - 1
aud = {
    "dates": int(len(dates)), "symbols": int(len(syms)),
    "panel_rows_with_close": int(C.notna().sum().sum()),
    "zero_or_missing_volume_rows_with_close": int(((V <= 0) | V.isna()).where(C.notna()).sum().sum()),
    "median_symbols_per_date": float(C.notna().sum(axis=1).median()),
    "dates_with_under_100_symbols": int((C.notna().sum(axis=1) < 100).sum()),
    "raw_abs_move_gt_10p5pct": int((rawr.abs() > 0.105).sum().sum()),
    "raw_abs_move_gt_40pct": int((rawr.abs() > 0.40).sum().sum()),
    "median_turnover_pkr_60d": float(np.nanmedian((C * V).rolling(60, min_periods=40).median().values)),
    "rows_per_symbol_min_median_max": [int(C.notna().sum().min()), int(C.notna().sum().median()), int(C.notna().sum().max())],
    "kse_dates_missing_from_panel_median_symbols": None,
}
R["audit"] = aud

# ---------------- 2. shared causal features (all at close t)
ret1 = Cf / Cf.shift(1) - 1
bad = (rawr.abs() > 0.40).astype(float)
bad_past = bad.rolling(25, min_periods=1).max().fillna(0) > 0
bad_fut = bad.iloc[::-1].rolling(21, min_periods=1).max().iloc[::-1].shift(-1).fillna(0) > 0
clean = ~(bad_past | bad_fut)
valid = uses & clean & ret1.notna()
R["audit"]["stock_dates_excluded_corporate_action_window"] = int((uses & ~clean).sum().sum())

base20 = V.shift(1).rolling(20, min_periods=10).median()
rv1 = V / base20
rv5 = V.rolling(5, min_periods=4).mean() / base20
ret5 = Cf / Cf.shift(5) - 1
cl = ((C - L) / (H - L)).where(H > L)
r5 = (H.rolling(5, min_periods=4).max() - L.rolling(5, min_periods=4).min()) / Cf
r5med = r5.shift(1).rolling(60, min_periods=40).median()
r10 = (H.rolling(10, min_periods=8).max() - L.rolling(10, min_periods=8).min()) / Cf
r10med = r10.shift(1).rolling(60, min_periods=40).median()
V5 = V.rolling(5, min_periods=4).mean()
turn60 = (C * V).rolling(60, min_periods=40).median()
H60 = H.rolling(60, min_periods=40).max()
sma200 = kse.rolling(200, min_periods=200).mean()
regime = (kse > sma200).astype(float).where(sma200.notna())
regime = pd.DataFrame(np.repeat(regime.values[:, None], len(syms), axis=1), index=dates, columns=syms)
vol20 = ret1.rolling(20, min_periods=15).std()

# ---------------- 3. frozen signal definitions
E = {}
E["H1"] = (rv5 >= 2.0) & (ret5.abs() <= 0.03) & (r5 / r5med <= 0.7)
E["H2"] = (ret1 >= -0.02) & (ret1 < 0) & (L < L.shift(1)) & (rv1 >= 2.0) & (cl >= 0.6)
contr = (r10.shift(1) <= 0.7 * r10med.shift(1))
volshrink = (V5.shift(1) / V5.shift(6) <= 0.8)
support = (Cf.rolling(10, min_periods=8).min().shift(1) >= 0.97 * Cf.rolling(20, min_periods=15).min().shift(11))
brk = (Cf > H.rolling(10, min_periods=8).max().shift(1))
E["H3"] = contr & volshrink & support & brk & (rv1 >= 1.5) & (ret1 > 0)
Lmin10 = L.rolling(10, min_periods=8).min().shift(1)
lowtol = (L <= 1.01 * Lmin10) & (L >= 0.98 * Lmin10)
Vd = V.where(ret1 < 0)
dvr = Vd.rolling(5, min_periods=1).mean() / Vd.shift(5).rolling(10, min_periods=2).mean()
cl3 = cl.rolling(3, min_periods=2).mean()
E["H4"] = lowtol & (dvr <= 0.7) & (cl3 >= cl3.shift(3) + 0.2) & (ret5 > ret5.shift(5)) & ((Cf / Cf.shift(10) - 1) <= -0.05)
sig = {}
onset = {}
for k in HYP:
    s = (E[k].fillna(False).astype(bool) & valid)
    sig[k] = s
    onset[k] = s & ~(s.shift(1, fill_value=False) | s.shift(2, fill_value=False))

# ---------------- 4. executable and close-to-close outcomes
entry_gap = (O.shift(-1) / Cf - 1).where(O.shift(-1) > 0).replace([np.inf, -np.inf], np.nan)
entry_ok = entry_gap < 0.095
gross, cc, fmax_unused = {}, {}, None
for h in HS:
    lock = ret1.shift(-h) <= -0.095
    ex_px = Cf.shift(-h).where(~lock, Cf.shift(-h - 1))
    gross[h] = (ex_px / O.shift(-1) - 1).where(entry_ok & (O.shift(-1) > 0) & (ex_px > 0)).replace([np.inf, -np.inf], np.nan)
    cc[h] = Cf.shift(-h) / Cf - 1
univ_g = {h: gross[h].where(valid).mean(axis=1) for h in HS}
univ_c = {h: cc[h].where(valid).mean(axis=1) for h in HS}
exg = {h: gross[h].sub(univ_g[h], axis=0) for h in HS}
exc = {h: cc[h].sub(univ_c[h], axis=0) for h in HS}
fwdmax10 = Cf.iloc[::-1].rolling(10, min_periods=1).max().iloc[::-1].shift(-1)
brk10 = (fwdmax10 > H60).astype(float).where(fwdmax10.notna() & H60.notna())
ordbrk = (Cf > H.rolling(60, min_periods=40).max().shift(1))
rk5 = ret5.where(valid).rank(axis=1, pct=True)
rv_small = (rv5 < 1.2)

# ---------------- 5. flatten to a row table (dates x syms, row-major)
nd, ns = len(dates), len(syms)
Di = np.repeat(np.arange(nd), ns); Si = np.tile(np.arange(ns), nd)
def f(df):
    return np.asarray(df, dtype=float).ravel()
def fb(df):
    return np.asarray(df.fillna(False).astype(bool), dtype=bool).ravel()
syms = np.asarray(syms, dtype=object)
T = pd.DataFrame({"di": Di, "si": Si, "date": dates[Di], "sym": syms[Si]})
T["valid"] = fb(valid)
T["q5"] = np.floor(np.nan_to_num(f(rk5 * 5 - 1e-9), nan=-1)).astype(int).clip(-1, 4)
liq = turn60.where(valid).rank(axis=1, pct=True)
T["liq3"] = np.floor(np.nan_to_num(f(liq * 3 - 1e-9), nan=-1)).astype(int).clip(-1, 2)
T["rev_bottom10"] = fb(rk5 <= 0.10)
T["rv5_small"] = fb(rv_small)
T["ret5"] = f(ret5); T["rv5"] = f(rv5); T["rv1"] = f(rv1)
T["turn60"] = f(turn60); T["regime"] = f(regime); T["vol20"] = f(vol20)
T["entry_gap"] = f(entry_gap)
T["entry_gap_excess"] = f(entry_gap.sub(entry_gap.where(valid).mean(axis=1), axis=0))
T["brk10"] = f(brk10); T["ordbrk"] = fb(ordbrk & valid)
T["per"] = np.where(T.date <= DEV[1], "DEV", np.where(T.date <= VAL[1], "VAL", "RECENT"))
kse5 = np.log(kse).diff(5)
T["kse5"] = f(pd.DataFrame(np.repeat(kse5.values[:, None], ns, axis=1), index=dates, columns=syms))
secr = pd.DataFrame(index=dates, columns=syms, dtype=float)
for sn, cols in sector.groupby(sector).groups.items():
    cl_ = list(cols)
    secr[cl_] = ret5[cl_].mean(axis=1).values[:, None] * np.ones((1, len(cl_)))
T["sec5"] = f(secr)
for h in HS:
    T[f"g{h}"] = f(gross[h]); T[f"x{h}"] = f(exg[h]); T[f"c{h}"] = f(exc[h])
for k in HYP:
    T[f"sig_{k}"] = fb(sig[k]); T[f"on_{k}"] = fb(onset[k])
T["any_sig"] = T[[f"sig_{k}" for k in HYP]].any(axis=1)
T["cell"] = T.di * 100 + T.q5.clip(0) * 10 + T.liq3.clip(0)
T.to_pickle(f"{SCR}/pbv_table.pkl")

# ---------------- 6. statistics
def cl_stat(x, g):
    x = np.asarray(x, float); g = np.asarray(g)
    m = np.isfinite(x); x, g = x[m], g[m]
    n = len(x); G = len(np.unique(g))
    if n < 10 or G < 2:
        return {"n": n, "dates": G}
    mu = x.mean()
    u = pd.Series(x - mu).groupby(g).sum().values
    se = np.sqrt(G / (G - 1) * np.sum(u ** 2) / n ** 2)
    t = mu / se
    return {"n": int(n), "dates": int(G), "mean": float(mu), "se": float(se), "ci95": [float(mu - stats.t.ppf(.975, G - 1) * se), float(mu + stats.t.ppf(.975, G - 1) * se)], "t": float(t), "p": float(2 * stats.t.sf(abs(t), G - 1)), "hit": float((x > 0).mean())}

def bh(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p)
    adj = np.minimum.accumulate((p[o] * m / np.arange(1, m + 1))[::-1])[::-1]
    q = np.empty(m); q[o] = np.minimum(adj, 1); return q

def placebo(ex, is_evt, cell, B=200, seed=20261212):
    rng = np.random.default_rng(seed)
    _, cc_ = np.unique(cell, return_inverse=True)
    kc = np.bincount(cc_[is_evt], minlength=cc_.max() + 1)
    obs = ex[is_evt].mean(); N = len(ex); means = np.empty(B)
    for b in range(B):
        o = np.lexsort((rng.random(N), cc_)); sc = cc_[o]
        bnd = np.r_[True, sc[1:] != sc[:-1]]
        start = np.maximum.accumulate(np.where(bnd, np.arange(N), 0))
        pick = o[(np.arange(N) - start) < kc[sc]]
        means[b] = ex[pick].mean()
    return {"obs": float(obs), "placebo_mean": float(means.mean()), "placebo_p95": float(np.percentile(means, 95)), "p_one_sided": float((1 + (means >= obs).sum()) / (B + 1))}

def ols_cl(y, X, g):
    XtX = np.linalg.pinv(X.T @ X); b = XtX @ X.T @ y; e = y - X @ b
    Sg = pd.DataFrame(X * e[:, None]).groupby(g).sum().values
    G = Sg.shape[0]; N, k = X.shape
    Vc = XtX @ (Sg.T @ Sg) @ XtX * G / (G - 1) * (N - 1) / (N - k)
    se = np.sqrt(np.diag(Vc)); return float(b[1]), float(se[1]), float(b[1] / se[1])

PER = ["DEV", "VAL", "RECENT"]
out = {}
for k in HYP:
    o = {}
    on = T[f"on_{k}"] & T.valid
    o["events_onset_valid"] = int(on.sum()); o["events_all_days_valid"] = int((T[f"sig_{k}"]).sum())
    o["unfillable_entry_share"] = float((on & T.entry_gap.gt(0.095)).sum() / max(on.sum(), 1))
    ok = on & T.x5.notna()
    o["events_fillable_h5"] = int(ok.sum()); o["event_dates_h5"] = int(T.date[ok].nunique()); o["event_symbols_h5"] = int(T.sym[ok].nunique())
    o["entry_gap_excess_mean"] = float(T.entry_gap_excess[ok].mean())
    o["median_turnover_pkr_events"] = float(T.turn60[on].median())
    o["share_events_turnover_below_5m_pkr"] = float((T.turn60[on] < 5e6).mean())
    o["periods_h5_gross_excess"] = {p: cl_stat(T.x5[ok & (T.per == p)], T.date[ok & (T.per == p)]) for p in PER}
    o["horizons_gross_excess_DEV"] = {f"h{h}": cl_stat(T[f"x{h}"][on & (T.per == "DEV")], T.date[on & (T.per == "DEV")]) for h in HS}
    o["horizons_gross_excess_ALL"] = {f"h{h}": cl_stat(T[f"x{h}"][on], T.date[on]) for h in HS}
    o["close_to_close_excess_h5_DEV"] = cl_stat(T.c5[on & (T.per == "DEV")], T.date[on & (T.per == "DEV")])
    o["net_h5_by_cost"] = {}
    for c in COSTS:
        nt = T.x5[ok] - c
        o["net_h5_by_cost"][f"{c}"] = {p: cl_stat(nt[T.per[ok] == p], T.date[ok][T.per[ok] == p]) for p in PER}
        o["net_h5_by_cost"][f"{c}"]["ALL"] = cl_stat(nt, T.date[ok])
    # control 2: same price move, no volume condition (date x ret5 quintile x liquidity)
    pop = T.valid & T.x5.notna() & ~T.any_sig & T.rv5_small
    ctrl = T[pop].groupby("cell").x5.mean()
    ev = ok.copy()
    mt = T.cell[ev].map(ctrl)
    diff = (T.x5[ev] - mt)
    o["matched_no_volume_excess_h5"] = {p: cl_stat(diff[T.per[ev] == p], T.date[ev][T.per[ev] == p]) for p in PER}
    # control 3: placebo within date x liquidity (one-sided)
    popp = T.valid & T.x5.notna()
    pl = {}
    for p in ["DEV", "ALL"]:
        msk = popp if p == "ALL" else (popp & (T.per == "DEV"))
        sub = T[msk]
        pl[p] = placebo(sub.x5.values, sub.index.isin(T.index[ok]), (sub.di.values * 10 + sub.liq3.values), B=200)
    o["placebo_h5"] = pl
    # control 4: ordinary reversal (bottom decile ret5, all days) and ordinary breakout (onset)
    o["ordinary_reversal_h5_DEV"] = cl_stat(T.x5[T.valid & T.rev_bottom10 & (T.per == "DEV")], T.date[T.valid & T.rev_bottom10 & (T.per == "DEV")])
    o["ordinary_reversal_h5_ALL"] = cl_stat(T.x5[T.valid & T.rev_bottom10], T.date[T.valid & T.rev_bottom10])
    ob = T.ordbrk & T.valid & T.x5.notna()
    o["ordinary_breakout_onset_like_h5_DEV"] = cl_stat(T.x5[ob & (T.per == "DEV")], T.date[ob & (T.per == "DEV")])
    # claim 1: breakout probability within 10 sessions vs same-date average
    dm = T[T.valid & T.brk10.notna()].groupby("date").brk10.mean()
    evb = on & T.brk10.notna()
    bex = T.brk10[evb] - T.date[evb].map(dm)
    o["breakout10_excess_prob_ALL"] = cl_stat(bex, T.date[evb])
    o["breakout10_excess_prob_DEV"] = cl_stat(bex[T.per[evb] == "DEV"], T.date[evb][T.per[evb] == "DEV"])
    o["breakout10_event_rate_DEV"] = float(T.brk10[evb & (T.per == "DEV")].mean())
    # controlled regression (all valid fillable rows, h=5): signal coefficient with controls
    Xdf = pd.DataFrame({"on": T[f"on_{k}"].astype(float), "ret5": T.ret5, "vol20": T.vol20, "lturn": np.log(T.turn60.clip(lower=1)), "kse5": T.kse5, "sec5": T.sec5, "regime": T.regime})
    rr = (T.valid & T.x5.notna() & np.isfinite(Xdf).all(axis=1))
    Xs = np.column_stack([np.ones(rr.sum()), Xdf[rr].values])
    b, se, t = ols_cl(T.x5[rr].values, Xs, T.date[rr].values)
    o["regression_h5_controlled"] = {"coef": b, "se": se, "t": t}
    # concentration (DEV, onset, fillable h5)
    dv = ok & (T.per == "DEV")
    d = T[dv][["sym", "date", "x5"]].copy()
    o["DEV_mean_h5"] = float(d.x5.mean()) if len(d) else None
    top = d.groupby("sym").x5.sum().sort_values(ascending=False).head(10).index
    o["DEV_top10_contributor_stocks"] = list(top)
    o["DEV_ex_top10_stocks_mean_h5"] = float(d[~d.sym.isin(top)].x5.mean())
    tdates = d.groupby("date").x5.sum().sort_values(ascending=False).head(5).index
    o["DEV_ex_top5_dates_mean_h5"] = float(d[~d.date.isin(tdates)].x5.mean())
    # one event per stock per 20 sessions (earliest kept)
    keep = []
    dd = d.sort_values(["sym", "date"])
    di_pos = {dt: i for i, dt in enumerate(dates)}
    for s_, grp in dd.groupby("sym"):
        last = -10**9
        for idx_, row in grp.iterrows():
            p_ = di_pos[row.date]
            if p_ - last >= 20:
                keep.append(idx_); last = p_
    o["DEV_one_per_20_mean_h5"] = float(d.loc[keep].x5.mean()) if keep else None
    o["DEV_one_per_20_n"] = len(keep)
    o["DEV_all_signal_days_mean_h5"] = float(T.x5[T.valid & T[f"sig_{k}"] & T.x5.notna() & (T.per == "DEV")].mean())
    # net at 1% for DEV with top-10 removed
    o["DEV_ex_top10_net1pct_h5"] = float(d[~d.sym.isin(top)].x5.mean() - 0.01)
    out[k] = o

# BH over the 20 DEV primary tests (gross excess vs universe, onset, h x hypothesis)
pv, labels = [], []
for k in HYP:
    for h in HS:
        on = T[f"on_{k}"] & T.valid & (T.per == "DEV") & T[f"x{h}"].notna()
        s = cl_stat(T[f"x{h}"][on], T.date[on])
        pv.append(s.get("p", 1.0)); labels.append(f"{k}_h{h}")
q = bh(pv)
out["BH_DEV_primary"] = {l: {"p": float(p), "q_BH": float(qq)} for l, p, qq in zip(labels, pv, q)}
R["hypotheses"] = out
json.dump(R, open(f"{HERE}/results.json", "w"), indent=1, default=lambda x: float(x) if isinstance(x, (np.floating, np.integer)) else str(x))
print(json.dumps({"audit": R["audit"]}, indent=1, default=str))
for k in HYP:
    o = out[k]
    print(k, "onset", o["events_onset_valid"], "fillable h5", o["events_fillable_h5"], "gap excess", round(o["entry_gap_excess_mean"]*100, 2))
    print("  gross h5 by period", {p: (v.get("n"), round(v.get("mean", np.nan)*100, 2), round(v.get("p", np.nan), 3)) for p, v in o["periods_h5_gross_excess"].items()})
    print("  net1% h5", {p: (v.get("n"), round(v.get("mean", np.nan)*100, 2)) for p, v in o["net_h5_by_cost"]["0.01"].items()})
    print("  placebo DEV", o["placebo_h5"]["DEV"], "matched DEV", o["matched_no_volume_excess_h5"]["DEV"].get("mean"))
    print("  reversal DEV", o["ordinary_reversal_h5_DEV"].get("mean"), "breakout excess DEV", o["breakout10_excess_prob_DEV"].get("mean"), "reg", o["regression_h5_controlled"])
    print("  DEV ex-top10", round(o["DEV_ex_top10_stocks_mean_h5"]*100,2), "one/20", o["DEV_one_per_20_n"], round((o["DEV_one_per_20_mean_h5"] or 0)*100,2), "allday", round(o["DEV_all_signal_days_mean_h5"]*100,2))
print(out["BH_DEV_primary"])
