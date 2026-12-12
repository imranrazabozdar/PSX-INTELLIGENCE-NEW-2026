"""Volume study corrections (v2). Recomputes everything from raw OHLCV via the shared research loader.
Items: (2) sequence-pattern output fixed, rate and p-value in separate fields, independent recount;
(3) strictly volume-derived incremental test vs price/volatility/liquidity baseline; (4) three-down-heavy-volume pattern
vs ordinary reversal; (5) synchronisation tested as time series (market level and within sector).
Frozen HGB settings as in the original study. DEV is used for all choices (with an internal 2/3-1/3 split); VAL is a
previously inspected window and is reported as a re-look, not as confirmation."""
import json, math, sys
import numpy as np, pandas as pd
from scipy.stats import norm
from sklearn.ensemble import HistGradientBoostingRegressor
sys.path.insert(0, "/home/user/PSX-INTELLIGENCE-NEW-2026/research/quant_discovery_v3/forensic")
from common import build, DEV, VAL, LEG
long, W = build()
ret, Cf, V, C, O, kse, dates, syms, uses = (W[k] for k in ["ret", "Cf", "V", "C", "O", "kse", "dates", "syms", "uses"])
R = {"status": "v2 corrections. DEV = development; VAL inspected (re-look); LEG inspected."}
HS = [1, 3, 5, 10, 20]
dmask = lambda idx: (idx >= DEV[0]) & (idx <= DEV[1])
vmask = lambda idx: (idx >= VAL[0]) & (idx <= VAL[1])

# ---------------- wide volume and state features (independent recomputation)
base = lambda k: V.shift(1).rolling(k, min_periods=max(2, k // 2)).median()
rv20 = V / base(20)
rv5 = V / base(5); rv10 = V / base(10); rv60 = V / base(60)
accel = np.log(V.rolling(5, min_periods=5).mean() / V.rolling(15, min_periods=15).mean().shift(5))
hi = (rv20 >= 1.5).astype(float).where(rv20.notna())
def _run(col):
    out = np.zeros(len(col)); c = 0
    for i, v_ in enumerate(col):
        c = c + 1 if (v_ == 1.0) else 0
        out[i] = c if not np.isnan(v_) else np.nan
    return out
run20 = pd.DataFrame({c_: _run(hi[c_].values) for c_ in hi.columns}, index=hi.index)  # consecutive days with rv20 >= 1.5
ret_ = ret
sg = pd.DataFrame(np.where(ret.values < 0, "d", np.where(ret.values > 0, "u", "f")), index=ret.index, columns=ret.columns)
bn = pd.DataFrame(np.digitize(rv20.values, [0.8, 1.5, 2.5]).astype(str), index=rv20.index, columns=rv20.columns)
state = (bn + sg).where(rv20.notna() & ret.notna())

# ---------------- (2) sequence-pattern output: rate and p-value separate; independent recount of 3d|3d|3d
seq3 = state + "|" + state.shift(1) + "|" + state.shift(2)
seq3 = seq3.where(state.notna() & state.shift(1).notna() & state.shift(2).notna())
fwd5_raw = Cf.shift(-5) / Cf - 1
univ5 = fwd5_raw.where(uses).mean(axis=1)
fex5 = fwd5_raw.sub(univ5, axis=0)
# top-tercile flag by date (cross-sectional), on the fex5 outcome
rk = fex5.rank(axis=1, pct=True)
top = (rk >= 2 / 3).astype(float).where(fex5.notna())

# independent, explicit recount for the reported pattern (loop over stocks, no vectorisation)
pat = "3d|3d|3d"
counts = {"DEV": [0, 0.0], "VAL": [0, 0.0]}
for s in syms:
    sv = seq3[s]; tv = top[s]
    for d, val_ in sv.items():
        if val_ != pat: continue
        t_ = tv.get(d)
        if t_ is None or np.isnan(t_): continue
        key = "DEV" if DEV[0] <= d <= DEV[1] else ("VAL" if VAL[0] <= d <= VAL[1] else None)
        if key: counts[key][0] += 1; counts[key][1] += float(t_)
R["recount_3d_3d_3d"] = {k: {"n": v[0], "top_tercile_rate": (v[1] / v[0]) if v[0] else None} for k, v in counts.items()}

# DEV-selected pattern search (n >= 200 DEV), then VAL test with rate and p-value in SEPARATE fields
flat = pd.DataFrame({"seq": seq3.stack(), "top": top.stack()}).dropna()
d_ = flat.index.get_level_values(0)
fdev, fval = flat[dmask(d_)], flat[vmask(d_)]
base_dev, base_val = fdev.top.mean(), fval.top.mean()
g = fdev.groupby("seq")["top"].agg(["mean", "size"])
cand = g[g["size"] >= 200].assign(lift=lambda x: x["mean"] / base_dev).sort_values("lift", ascending=False).head(10)
rows = []
for s_, r_ in cand.iterrows():
    v_ = fval[fval.seq == s_]["top"]; n = len(v_); rate = float(v_.mean()) if n else np.nan
    se = math.sqrt(base_val * (1 - base_val) / n) if n else np.nan
    z = (rate - base_val) / se if n else np.nan
    rows.append(dict(pattern=s_, DEV_n=int(r_["size"]), DEV_rate=float(r_["mean"]), DEV_lift=float(r_["lift"]),
                     VAL_n=int(n), VAL_rate=rate, VAL_lift=rate / base_val, VAL_z=float(z), VAL_p_two_sided=float(2 * (1 - norm.cdf(abs(z))))))
T5 = pd.DataFrame(rows)
if len(T5):
    p = T5.VAL_p_two_sided.values; o = np.argsort(p); mm = len(p); q = np.empty(mm)
    q[o] = np.minimum.accumulate((p[o] * mm / np.arange(1, mm + 1))[::-1])[::-1]
    T5["VAL_BH_q_within_selected"] = np.minimum(q, 1)
R["T5_sequence_patterns_fixed"] = {"DEV_base_rate": float(base_dev), "VAL_base_rate": float(base_val), "table": T5.round(5).to_dict("records")}
print("T5 ok", R["recount_3d_3d_3d"], flush=True)

# ---------------- (3) strictly volume-derived features vs price/vol/liquidity baseline (HGB; DEV internal and frozen VAL)
vol_feats = {"rv5": rv5, "rv10": rv10, "rv20": rv20, "rv60": rv60, "accel": accel, "run20": run20}
base_feats = {"ret1": ret, "ret5": Cf / Cf.shift(5) - 1, "ret20": Cf / Cf.shift(20) - 1,
              "closeloc": (C - W["L"]) / (W["H"] - W["L"]),
              "comp": (W["H"].rolling(5).max() - W["L"].rolling(5).min()) / (W["H"].rolling(60, min_periods=40).max() - W["L"].rolling(60, min_periods=40).min()),
              "vol20": ret.rolling(20, min_periods=15).std(),
              "logturn60": np.log((C * V).rolling(60, min_periods=40).median())}
allw = {**vol_feats, **base_feats}
frame = pd.DataFrame({k: v.stack() for k, v in allw.items()})
# outcomes for each horizon: excess over same-day universe
for h in HS:
    fr = (Cf.shift(-h) / Cf - 1)
    frame[f"fex{h}"] = fr.sub(fr.where(uses).mean(axis=1), axis=0).stack()
_sma = kse.rolling(200, min_periods=200).mean()
_reg = (kse > _sma).astype(float).where(_sma.notna())
frame["regime"] = pd.DataFrame(np.repeat(_reg.values[:, None], len(syms), 1), index=dates, columns=syms).stack()
frame = frame[uses.stack().reindex(frame.index).fillna(False).astype(bool)]
frame = frame.replace([np.inf, -np.inf], np.nan)
frame.index.names = ["date", "symbol"]
BASE = list(base_feats) + ["regime"]
VOL = list(vol_feats)
d_ = frame.index.get_level_values(0)
trainA = frame[(d_ >= DEV[0]) & (d_ < pd.Timestamp("2023-02-15"))]   # DEV internal: first ~2/3
testB = frame[(d_ >= pd.Timestamp("2023-02-15")) & (d_ <= DEV[1])]  # DEV internal: last ~1/3
trainD = frame[dmask(d_)]; testV = frame[vmask(d_)]

def ic_daily(df, score, y):
    t = pd.DataFrame({"s": score, "y": df[y]}, index=df.index).dropna()
    rs_ = t.groupby(level=0)["s"].rank(); ry = t.groupby(level=0)["y"].rank()
    zs = rs_ - rs_.groupby(level=0).transform("mean"); zy = ry - ry.groupby(level=0).transform("mean")
    ic = (zs * zy).groupby(level=0).sum() / np.sqrt((zs ** 2).groupby(level=0).sum() * (zy ** 2).groupby(level=0).sum())
    return ic[t.groupby(level=0).size() >= 30].dropna()

rng = np.random.default_rng(9)
def block_ci(x, block=20, n=2000):
    x = np.asarray(x); m = len(x); out = []
    for _ in range(n):
        k = int(np.ceil(m / block)); st = rng.integers(0, max(m - block, 1), k)
        idx = np.concatenate([np.arange(s_, s_ + block) for s_ in st])[:m]
        out.append(x[idx].mean())
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]

def hgb(): return HistGradientBoostingRegressor(max_depth=3, max_iter=200, learning_rate=0.05, random_state=1)
def increment(train, test, h, feats_extra, base_list):
    y = f"fex{h}"
    tr = train.dropna(subset=base_list + feats_extra + [y]); te = test.dropna(subset=base_list + feats_extra + [y])
    mb = hgb().fit(tr[base_list].values, tr[y].values); mf = hgb().fit(tr[base_list + feats_extra].values, tr[y].values)
    pb = pd.Series(mb.predict(te[base_list].values), index=te.index); pf = pd.Series(mf.predict(te[base_list + feats_extra].values), index=te.index)
    icb = ic_daily(te, pb, y); icf = ic_daily(te, pf, y)
    diff = (icf.reindex(icb.index) - icb).dropna()
    return dict(IC_base=float(icb.mean()), IC_with_volume=float(icf.mean()), increment=float(diff.mean()), CI95=block_ci(diff.values), days=int(len(diff)))

T3 = {}
for h in HS:
    T3[f"h{h}"] = {"DEV_internal": increment(trainA, testB, h, VOL, BASE), "VAL_frozen_re_look": increment(trainD, testV, h, VOL, BASE)}
R["T3_volume_only_incremental"] = T3
print("T3 ok", flush=True)

# ---------------- (4) three-down-heavy-volume pattern vs ordinary short-term reversal
frame["pat"] = (seq3.stack().reindex(frame.index) == pat).astype(float)
frame["ret5_dec"] = frame.groupby(level=0)["ret5"].rank(pct=True)
frame["revers_bot"] = (frame["ret5_dec"] <= 0.1).astype(float)
_dn = lambda z: z.stack().reindex(frame.index).astype(str).str.endswith("d")
frame["down3_normal"] = ((_dn(state) & _dn(state.shift(1)) & _dn(state.shift(2))) & (frame["pat"] == 0)).astype(float)
T4 = {}
for name, sub in [("DEV", frame[dmask(frame.index.get_level_values(0))]), ("VAL", frame[vmask(frame.index.get_level_values(0))])]:
    s_p = sub[sub.pat == 1]["fex5"]; s_n = sub[sub.pat == 0]["fex5"]
    s_rb = sub[(sub.revers_bot == 1) & (sub.pat == 0)]["fex5"]; s_rbp = sub[(sub.revers_bot == 1) & (sub.pat == 1)]["fex5"]
    s_d3 = sub[sub.down3_normal == 1]["fex5"]
    T4[name] = dict(pattern_n=int(len(s_p)), pattern_mean_fex5=float(s_p.mean()), nonpattern_mean_fex5=float(s_n.mean()),
                    bottom_ret5_decile_no_pattern=float(s_rb.mean()), bottom_ret5_decile_with_pattern=float(s_rbp.mean()) if len(s_rbp) else None,
                    bottom_ret5_with_pattern_n=int(len(s_rbp)), three_down_normal_volume_mean=float(s_d3.mean()) if len(s_d3) else None)
R["T4_pattern_vs_reversal"] = T4
trainA = frame[(frame.index.get_level_values(0) >= DEV[0]) & (frame.index.get_level_values(0) < pd.Timestamp("2023-02-15"))]
testB = frame[(frame.index.get_level_values(0) >= pd.Timestamp("2023-02-15")) & (frame.index.get_level_values(0) <= DEV[1])]
trainD = frame[dmask(frame.index.get_level_values(0))]; testV = frame[vmask(frame.index.get_level_values(0))]
# incremental over reversal baseline (ret1, ret5, ret20, closeloc, vol20, comp, liquidity, regime): does the pattern add?
REV = ["ret1", "ret5", "ret20", "closeloc", "vol20", "comp", "logturn60", "regime"]
inc = {}
for h in [1, 5, 10]:
    inc[f"h{h}"] = {"DEV_internal": increment(trainA, testB, h, ["pat", "down3_normal"], REV),
                    "VAL_frozen_re_look": increment(trainD, testV, h, ["pat", "down3_normal"], REV)}
R["T4_increment_over_reversal_baseline"] = inc
print("T4 ok", flush=True)

# ---------------- (5) synchronisation as TIME SERIES (market level and within sector)
sync_mkt = rv20.where(ret.notna() & (rv20 >= 2.0)).notna().sum(axis=1) / uses.sum(axis=1).replace(0, np.nan)
kse_f5 = np.log(kse).shift(-5) - np.log(kse)
ew_f5 = fwd5_raw.where(uses).mean(axis=1)
ts = pd.DataFrame({"sync": sync_mkt, "kse_f5": kse_f5, "ew_f5": ew_f5}).dropna()
def nw_ols(y, x, lag=5):
    X = np.column_stack([np.ones(len(x)), x]); b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b; n = len(y)
    S = (X * e[:, None]).T @ (X * e[:, None]) / n
    for k in range(1, lag + 1):
        w = 1 - k / (lag + 1); G = (X[k:] * e[k:, None]).T @ (X[:-k] * e[:-k, None]) / n
        S += w * (G + G.T)
    V_ = np.linalg.inv(X.T @ X / n) @ S @ np.linalg.inv(X.T @ X / n) / n
    return float(b[1]), float(b[1] / math.sqrt(V_[1, 1]))
T5s = {}
for nm, mask in [("DEV", dmask(ts.index)), ("VAL", vmask(ts.index))]:
    sub = ts[mask]
    b_kse, t_kse = nw_ols(sub.kse_f5.values, sub.sync.values)
    b_ew, t_ew = nw_ols(sub.ew_f5.values, sub.sync.values)
    q = pd.qcut(sub.sync.rank(method="first"), 5, labels=False)
    T5s[nm] = dict(n_days=int(len(sub)), slope_kse_f5_on_sync=b_kse, t_NW=t_kse, slope_ew_f5_on_sync=b_ew, t_NW_ew=t_ew,
                   kse_f5_by_quintile=sub.kse_f5.groupby(q).mean().round(5).to_dict(), ew_f5_by_quintile=sub.ew_f5.groupby(q).mean().round(5).to_dict())
# placebo: circular time shift of the sync series (preserves its autocorrelation)
pl = []
dv = ts[dmask(ts.index)]
for _ in range(300):
    sh = int(rng.integers(20, len(dv) - 20))
    x = np.roll(dv.sync.values, sh)
    pl.append(nw_ols(dv.ew_f5.values, x)[1])
T5s["DEV_placebo_t_95pct_abs"] = float(np.percentile(np.abs(pl), 95))
T5s["note"] = "market-level series; within-date tests are undefined for date-constant features"
R["T5_sync_time_series"] = T5s
print("T5s ok", flush=True)

# sector time series: sector synchronisation vs its own forward EW return (pooled slope)
import json as _j
names = _j.load(open("/home/user/PSX-INTELLIGENCE-NEW-2026/backend/symbol_names.json"))["map"]
sector = pd.Series({s: names.get(s, {}).get("sector", "UNKNOWN") for s in syms})
pooled = {"DEV": [], "VAL": []}
for sec, cols in sector.groupby(sector).groups.items():
    cl = list(cols)
    if len(cl) < 4: continue
    sy = rv20[cl].where(uses[cl]).ge(2.0).sum(axis=1) / uses[cl].sum(axis=1).replace(0, np.nan)
    fr = fwd5_raw[cl].where(uses[cl]).mean(axis=1)
    dfp = pd.DataFrame({"sy": sy, "fr": fr}).dropna()
    for nm, mask in [("DEV", dmask(dfp.index)), ("VAL", vmask(dfp.index))]:
        sub = dfp[mask]
        if len(sub) > 100: pooled[nm].append(nw_ols(sub.fr.values, sub.sy.values)[0])
R["T5_sector_time_series_pooled_mean_slope"] = {k: {"mean_slope": float(np.mean(v)), "n_sectors": len(v), "share_positive": float(np.mean(np.array(v) > 0))} for k, v in pooled.items() if v}
print("ALL DONE", flush=True)
json.dump(R, open("volume_v2_results.json", "w"), indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(json.dumps({k: R[k] for k in ["recount_3d_3d_3d", "T3_volume_only_incremental", "T4_pattern_vs_reversal", "T5_sync_time_series"]}, indent=1, default=str)[:5000])
