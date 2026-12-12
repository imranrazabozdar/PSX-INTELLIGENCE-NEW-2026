"""Quant discovery v3 (PLAN.md): A hidden regimes, B breadth/synchronisation, C nonlinear microstructure.
DEV 2021-09-20..2024-06-30 (explore), VAL 2024-07-01..2025-06-30 (confirm once), legacy 2025-07-01..2026-12-01 (report only)."""
import os, json
import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM
from sklearn.feature_selection import mutual_info_regression
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression

RNG = np.random.default_rng(20261213)
D = os.environ.get("PSX_DATA", "/tmp/claude-0/-home-user-PSX-INTELLIGENCE-NEW-2026/5902a80b-3ad6-571c-8ce7-f8425445f905/scratchpad")
HERE = os.path.dirname(os.path.abspath(__file__))
DEV = (pd.Timestamp("2021-09-20"), pd.Timestamp("2024-06-30"))
VAL = (pd.Timestamp("2024-07-01"), pd.Timestamp("2025-06-30"))
LEG = (pd.Timestamp("2025-07-01"), pd.Timestamp("2026-12-01"))
COST = 0.005
R = {}  # all numeric results, written to results.json

# ---------------------------------------------------------------- data
p = pd.read_pickle(f"{D}/wy_panel.pkl")[["date", "symbol", "open", "high", "low", "close", "volume"]]
p["date"] = pd.to_datetime(p["date"])
p = p.drop_duplicates(["date", "symbol"])
ki = pd.read_csv(f"{D}/indices.csv", parse_dates=["date"])
ki = ki[ki.symbol == "KSE 100"].drop_duplicates("date").set_index("date").sort_index()
dates = pd.DatetimeIndex(sorted(set(p.date) | set(ki.index)))
syms = sorted(p.symbol.unique())

def wide(c):
    return p.pivot(index="date", columns="symbol", values=c).reindex(index=dates, columns=syms)

O, H, L, C, V = (wide(c) for c in ["open", "high", "low", "close", "volume"])
obs = C.notna() & (V > 0)  # observed, traded day
Cf = C.ffill()
ret = Cf.pct_change(fill_method=None).where(obs & obs.shift(1, fill_value=False))
ret = ret.where(ret.abs() <= 0.40)  # corporate-action / data-error guard (as in v2)
kse = ki["close"].reindex(dates).ffill()
kr = np.log(kse).diff()
R["data"] = {"dates": [str(dates[0].date()), str(dates[-1].date())], "symbols": len(syms),
             "stock_days_obs": int(obs.values.sum()), "ret_masked_40pct": int(((Cf.pct_change(fill_method=None)).abs() > 0.4).values.sum())}

# ================================================================ A: HMM regimes on KSE-100
rv10 = np.log(kr.rolling(10, min_periods=10).std())
X = pd.DataFrame({"r": kr, "lrv": rv10}).dropna()
tr = X[(X.index >= DEV[0]) & (X.index <= DEV[1])]
va = X[(X.index >= VAL[0]) & (X.index <= VAL[1])]
hmm = GaussianHMM(n_components=2, covariance_type="full", n_iter=500, random_state=7).fit(tr.values)
A_mat, pi = hmm.transmat_, hmm.startprob_
ll = hmm._compute_log_likelihood(va.values)  # log p(x_t | state) for VAL

def forward_filter(ll, A, pi):
    """Causal filtered state probabilities (uses observations up to t only)."""
    out = np.zeros_like(ll)
    alpha = pi * np.exp(ll[0] - ll[0].max())
    alpha /= alpha.sum()
    out[0] = alpha
    for t in range(1, len(ll)):
        pred = alpha @ A
        a = pred * np.exp(ll[t] - ll[t].max())
        alpha = a / a.sum()
        out[t] = alpha
    return out

filt = forward_filter(ll, A_mat, pi)
stress = int(np.argmax(hmm.covars_.reshape(2, -1)[:, 0]))  # state with larger return variance (DEV)
calm = 1 - stress
pstress = pd.Series(filt[:, stress], index=va.index)
regime = (pstress > 0.5).astype(int)  # 1 = stress
# forward outcomes (20 sessions after t; t's info only at close t)
fwd20 = np.log(kse).shift(-20) - np.log(kse)
fvol20 = kr[::-1].rolling(20, min_periods=20).std()[::-1].shift(-1)
rv_fwd = np.log(fvol20)
oc = pd.DataFrame({"regime": regime, "fwd20": fwd20.reindex(va.index), "fvol20": fvol20.reindex(va.index)}).dropna()

def block_boot_diff(a, b, block=20, n=2000):
    a, b = np.asarray(a), np.asarray(b)
    diffs = []
    for _ in range(n):
        ia = _blocks(len(a), block); ib = _blocks(len(b), block)
        diffs.append(a[ia].mean() - b[ib].mean())
    return float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))

def _blocks(n, block):
    k = int(np.ceil(n / block))
    starts = RNG.integers(0, max(n - block, 1), size=k)
    idx = np.concatenate([np.arange(s, s + block) for s in starts])[:n]
    return idx

s_hi = oc.loc[oc.regime == 1, "fwd20"]; s_lo = oc.loc[oc.regime == 0, "fwd20"]
ci = block_boot_diff(s_hi.values, s_lo.values)
# trailing-vol quintile benchmark on VAL
tv = rv10.reindex(oc.index)
q = pd.qcut(tv, 5, labels=False, duplicates="drop")
bench = oc.loc[q == 4, "fwd20"].mean() - oc.loc[q == 0, "fwd20"].mean()
# DEV fit spread (in-sample, reported for sign check only)
dfilt = forward_filter(hmm._compute_log_likelihood(tr.values), A_mat, pi)
dd = pd.DataFrame({"regime": (dfilt[:, stress] > 0.5).astype(int), "fwd20": fwd20.reindex(tr.index).values}, index=tr.index).dropna()
dev_spread = dd.loc[dd.regime == 1, "fwd20"].mean() - dd.loc[dd.regime == 0, "fwd20"].mean()
# transition behaviour in VAL
chg = (regime.diff().fillna(0) != 0)
p_change_5 = float(((chg.rolling(5).sum().shift(-5) > 0)).mean())
# executable: long KSE-100 proxy only in calm regime; cost 0.5% per switch in/out
pos = (regime == 0).astype(int)
trade = pos.diff().abs().fillna(pos.iloc[0]).astype(int)
ret_next = kr.reindex(va.index).shift(-1)  # return earned next day
strat = (pos * ret_next.fillna(0) - trade * COST / 2).reindex(va.index).dropna()
bh = ret_next.reindex(strat.index).fillna(0)
R["A"] = {
    "states_stress": stress, "DEV_loglik_hmm": float(hmm.score(tr.values)),
    "stress_var_daily": float(np.sqrt(hmm.covars_.reshape(2, -1)[stress, 0])),
    "VAL_mean_fwd20_stress": float(s_hi.mean()), "VAL_mean_fwd20_calm": float(s_lo.mean()),
    "VAL_n_stress": int(len(s_hi)), "VAL_n_calm": int(len(s_lo)),
    "VAL_spread_hmm_stress_minus_calm": float(s_hi.mean() - s_lo.mean()),
    "VAL_spread_block_CI95": ci,
    "VAL_spread_trailing_vol_quintile_top_minus_bottom": float(bench),
    "DEV_insample_spread": float(dev_spread),
    "VAL_prob_regime_change_within_5": p_change_5,
    "VAL_exec_calm_long_KSE_net_total_return": float(np.expm1(np.log1p(strat).sum())),
    "VAL_buy_hold_KSE_total_return": float(np.expm1(np.log1p(kr.reindex(va.index).dropna()).sum())),
    "VAL_n_switches": int(trade.sum()),
}
R["A"]["pass"] = bool(np.sign(R["A"]["DEV_insample_spread"]) == np.sign(R["A"]["VAL_spread_hmm_stress_minus_calm"])
                       and ci[0] > 0 or ci[1] < 0) and abs(R["A"]["VAL_spread_hmm_stress_minus_calm"]) > abs(bench)
R["A"]["pass"] = bool(R["A"]["pass"] and np.sign(dev_spread) == np.sign(R["A"]["VAL_spread_hmm_stress_minus_calm"]) and (ci[0] > 0 or ci[1] < 0))
R["A"]["exec_pass"] = bool(R["A"]["VAL_exec_calm_long_KSE_net_total_return"] > R["A"]["VAL_buy_hold_KSE_total_return"])

# ================================================================ B: breadth and synchronisation extremes
uses = ret.notna()
breadth = (ret > 0).where(uses).sum(axis=1) / uses.sum(axis=1).replace(0, np.nan)
sync = pd.Series(index=dates, dtype=float)
W = 20
Rv = ret.values
for i in range(W, len(dates)):
    win = Rv[i - W + 1: i + 1]
    m = ~np.isnan(win).any(axis=0)
    w = win[:, m]
    if w.shape[1] < 30:
        continue
    z = (w - w.mean(0)) / (w.std(0, ddof=1) + 1e-12)
    S = z.sum(axis=1)
    n = z.shape[1]
    sync.iloc[i] = (S.var(ddof=1) - n) / (n * (n - 1))
ew = ret.mean(axis=1)  # equal-weight daily return
ew_f5 = ((1 + ew).rolling(5).apply(np.prod, raw=True)).shift(-5) - 1
# cross-sectional reversal long-short forward 5 sessions
r5 = (Cf / Cf.shift(5) - 1).where(uses)
fwd5 = (Cf.shift(-5) / Cf - 1).where(uses)
def ls_fwd(day):
    x = r5.loc[day].dropna()
    y = fwd5.loc[day].reindex(x.index).dropna()
    x = x.reindex(y.index)
    if len(x) < 50:
        return np.nan
    q = pd.qcut(x.rank(method="first"), 5, labels=False)
    return y[q == 0].mean() - y[q == 4].mean()  # buy losers, sell winners (reversal)
ls_series = pd.Series({d: ls_fwd(d) for d in dates if (d >= DEV[0]) and (d <= VAL[1]) and d in r5.index}, dtype=float)
B = pd.DataFrame({"breadth": breadth, "sync": sync, "ew_f5": ew_f5}).dropna(subset=["breadth", "sync"])
Bdev = B[(B.index >= DEV[0]) & (B.index <= DEV[1])]
Bval = B[(B.index >= VAL[0]) & (B.index <= VAL[1])]
b_hi, b_lo = Bdev.breadth.quantile(0.95), Bdev.breadth.quantile(0.05)
s_hi_t = Bdev.sync.quantile(0.90)

def nw_t(x, lag=5):
    x = np.asarray(x); x = x[~np.isnan(x)]; n = len(x); m = x.mean(); e = x - m
    g0 = (e @ e) / n
    v = g0 + 2 * sum((1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n for k in range(1, lag + 1))
    return (m / np.sqrt(v / n) if v > 0 else np.nan), m

def event_days(df, mask):
    return df.index[mask.values]

tests = []
def run_event(name, df_sub, mask, outcome_col, series_for_ls=None):
    ev = df_sub.loc[mask, outcome_col].dropna()
    base = df_sub[outcome_col].dropna()
    t, m = nw_t(ev.values)
    placebo = []
    for _ in range(200):
        idx = RNG.choice(base.index, size=len(ev), replace=False)
        placebo.append(base.loc[idx].mean())
    p95 = float(np.percentile(placebo, 95))
    p_emp = float(np.mean(np.array(placebo) >= m))
    return {"name": name, "n": int(len(ev)), "mean_event": float(m), "NW_t_lag5": float(t),
            "base_mean": float(base.mean()), "placebo95": p95, "placebo_p": p_emp}

Rb = {}
Bval = Bval.copy()
mB_hi = Bval.breadth >= b_hi; mB_lo = Bval.breadth <= b_lo
mS = Bval.sync >= s_hi_t
EVENTS = {
    "breadth_top5_sync_top10_mkt5d": run_event("breadth top5% & sync top10%, VAL, EW next-5d", Bval, mB_hi & mS, "ew_f5"),
    "breadth_bot5_sync_top10_mkt5d": run_event("breadth bottom5% & sync top10%, VAL, EW next-5d", Bval, mB_lo & mS, "ew_f5"),
}
# DEV versions for sign check
Bdev2 = Bdev.copy()
mD_hi = (Bdev2.breadth >= b_hi) & (Bdev2.sync >= s_hi_t)
mD_lo = (Bdev2.breadth <= b_lo) & (Bdev2.sync >= s_hi_t)
DEVEVT = {"breadth_top5_sync_top10_mkt5d": run_event("DEV", Bdev2, mD_hi, "ew_f5"),
          "breadth_bot5_sync_top10_mkt5d": run_event("DEV", Bdev2, mD_lo, "ew_f5")}
for k in EVENTS:
    EVENTS[k]["dev_mean_event"] = DEVEVT[k]["mean_event"]
    EVENTS[k]["dev_n"] = DEVEVT[k]["n"]
# BH across the two market tests
pv = np.array([2 * (1 - __import__("math").erf(abs(EVENTS[k]["NW_t_lag5"]) / np.sqrt(2))) for k in EVENTS])
order = np.argsort(pv); m_ = len(pv); bh = np.empty(m_)
ranks = np.empty(m_, int); ranks[order] = np.arange(1, m_ + 1)
bh = np.minimum.accumulate((pv[order] * m_ / np.arange(1, m_ + 1))[::-1])[::-1]
for k, pp, ok in zip(EVENTS, pv, [False] * m_):
    EVENTS[k]["p_two_sided"] = float(pp)
R["B"] = EVENTS
R["B"]["thresholds"] = {"breadth_top5": float(b_hi), "breadth_bottom5": float(b_lo), "sync_top10": float(s_hi_t)}
R["B"]["LS_reversal_VAL_mean_fwd5"] = float(ls_series.loc[(ls_series.index >= VAL[0]) & (ls_series.index <= VAL[1])].mean())

# ================================================================ C: nonlinear microstructure interactions
lr5 = np.log(Cf / Cf.shift(5))
vz = np.log(V.rolling(5, min_periods=5).mean() / V.rolling(20, min_periods=20).mean())
F = {}
F["vshock"] = np.log(V / V.rolling(60, min_periods=40).median())
F["compress"] = (H.rolling(5).max() - L.rolling(5).min()) / (H.rolling(60, min_periods=40).max() - L.rolling(60, min_periods=40).min())
F["pvdiv"] = np.sign(Cf / Cf.shift(5) - 1) * np.sign(vz)
F["amihud"] = np.log(((ret.abs() / (Cf * V)).replace([np.inf, -np.inf], np.nan)).rolling(20, min_periods=15).mean().where(lambda x: x > 0))
F["clos"] = ((C - L) / (H - L)).rolling(3, min_periods=3).mean()
F["ret5"] = Cf / Cf.shift(5) - 1
# outcome: open t+1 to close t+5 (executable), net of cost
outc = (Cf.shift(-5) / O.shift(-1) - 1) - COST
# stack to long
long = pd.DataFrame({k: v.stack() for k, v in F.items()})
long["y"] = outc.stack()
long["mask"] = uses.stack()
long = long[long["mask"].fillna(False).astype(bool)].drop(columns="mask")
long["fwd_raw"] = (Cf.shift(-5) / Cf - 1).stack()
long = long.dropna()
long = long[(long.index.get_level_values(0) >= DEV[0]) & (long.index.get_level_values(0) <= VAL[1])]
dev_m = (long.index.get_level_values(0) <= DEV[1])
dev = long[dev_m]; val = long[~dev_m]
feats = list(F.keys())
# step 1 (DEV only): MI with next-5d executable return
sub = dev.sample(min(len(dev), 60000), random_state=1)
mi = mutual_info_regression(sub[feats].values, sub["y"].values, n_neighbors=5, random_state=1)
mi_rank = pd.Series(mi, index=feats).sort_values(ascending=False)
top3 = list(mi_rank.index[:3])
# pairwise interaction MI among top-3 (product terms), DEV
pairs = {}
for a in range(3):
    for b in range(a + 1, 3):
        ia, ib = top3[a], top3[b]
        z = sub[ia] * sub[ib]
        pairs[f"{ia}*{ib}"] = float(mutual_info_regression(z.values.reshape(-1, 1), sub["y"].values, n_neighbors=5, random_state=1)[0])
# step 2: HGB and linear on top3, fit on DEV, predict VAL
hgb = HistGradientBoostingRegressor(max_depth=3, max_iter=200, learning_rate=0.05, random_state=1)
hgb.fit(dev[top3].values, dev["y"].values)
lin = LinearRegression().fit(dev[top3].values, dev["y"].values)

def decile_spread(df, score_col):
    g = df.groupby(level=0)
    res = []
    for d, x in g:
        if len(x) < 30:
            continue
        r_ = x[score_col].rank(pct=True)
        top = x.loc[r_ >= 0.9, "y"].mean(); bot = x.loc[r_ <= 0.1, "y"].mean()
        res.append(top - bot)
    s = np.array(res)
    return float(s.mean()), float(s.std(ddof=1) / np.sqrt(len(s)) * 0 + s.mean() / (s.std(ddof=1) / np.sqrt(len(s)) + 1e-12))

dev = dev.assign(score=hgb.predict(dev[top3].values))
val = val.assign(score=hgb.predict(val[top3].values), lscore=lin.predict(val[top3].values))
dev_hgb_mean, _ = decile_spread(dev, "score")
val_hgb_mean, val_hgb_t = decile_spread(val, "score")
val_lin_mean, _ = decile_spread(val.assign(score=val.lscore), "score")
# placebo: shuffle scores within day (random deciles), 200 draws
plc = []
for _ in range(200):
    sh = val.copy()
    sh["score"] = sh.groupby(level=0)["score"].transform(lambda s: RNG.permutation(s.values))
    m_, _ = decile_spread(sh, "score"); plc.append(m_)
plc = np.array(plc)
R["C"] = {
    "features": feats,
    "MI_DEV_next5_exec": {k: float(v) for k, v in mi_rank.items()},
    "top3": top3,
    "pair_MI_DEV": pairs,
    "DEV_insample_HGB_decile_spread": dev_hgb_mean,
    "VAL_HGB_top_minus_bottom_decile_mean_exec_net": val_hgb_mean,
    "VAL_HGB_decile_spread_ratio": val_hgb_t,
    "VAL_linear_benchmark_spread": val_lin_mean,
    "VAL_placebo_95": float(np.percentile(plc, 95)),
    "VAL_placebo_mean": float(plc.mean()),
    "n_DEV": int(len(dev)), "n_VAL": int(len(val)),
}
R["C"]["pass"] = bool(val_hgb_mean > 0 and val_hgb_mean > np.percentile(plc, 95) and dev_hgb_mean > 0 and val_hgb_mean > val_lin_mean)


# long-only executable check: mean net return of top-decile by score minus equal-weight universe, per day, VAL
lo = []
for d, x in val.groupby(level=0):
    if len(x) < 30: continue
    r_ = x["score"].rank(pct=True)
    lo.append(x.loc[r_ >= 0.9, "y"].mean() - x["y"].mean())
lo = np.array(lo)
R["C"]["VAL_long_only_top_decile_minus_universe_mean_net"] = float(lo.mean())
R["C"]["VAL_long_only_days"] = int(len(lo))
R["C"]["VAL_long_only_t_naive"] = float(lo.mean() / (lo.std(ddof=1) / np.sqrt(len(lo))))
R["C"]["VAL_long_only_frac_positive_days"] = float((lo > 0).mean())

# ---------------------------------------------------------------- legacy window (report only)
leg = long[(long.index.get_level_values(0) >= LEG[0])]
R["legacy_note"] = "2025-07..2026-12 is previously inspected and is not used for any decision above."

json.dump(R, open(os.path.join(HERE, "results.json"), "w"), indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(json.dumps(R, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
