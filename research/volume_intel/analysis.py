"""Analysis for PLAN.md. Loads the causal panel from volume_study.py. Every number is reported, pass or fail."""
import os, json, math
import numpy as np, pandas as pd
from scipy.stats import norm
from sklearn.feature_selection import mutual_info_regression
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
long = pd.read_pickle(os.path.join(HERE, "_panel_cache.pkl")).replace([np.inf, -np.inf], np.nan)
FEATS = ["rv5", "rv10", "rv20", "rv60", "accel", "absorb", "pvcorr10", "comp_rv5", "comp", "sdir", "logturn60", "amihud20", "rv20xamihud", "sync_mkt", "sec_sync", "closeloc"]
BASE = ["ret1", "ret5", "ret20", "vol20", "logturn60", "amihud20", "regime"]
HS = [1, 3, 5, 10, 20]
RNG = np.random.default_rng(11)
R = {"notes": "Exploratory on DEV; VAL is frozen test but NOT clean (inspected by PASL/upper-lock); LEG re-look only."}
dd = long.index.get_level_values(0)
DEVm, VALm, LEGm = (long.split == "DEV").values, (long.split == "VAL").values, (long.split == "LEG").values

def ic_daily(df, x, y):
    """Daily cross-sectional Spearman IC via within-date ranks; returns Series indexed by date."""
    t = df[[x, y]].dropna()
    rx = t.groupby(level=0)[x].rank(); ry = t.groupby(level=0)[y].rank()
    zx = rx - rx.groupby(level=0).transform("mean"); zy = ry - ry.groupby(level=0).transform("mean")
    num = (zx * zy).groupby(level=0).sum()
    den = np.sqrt((zx ** 2).groupby(level=0).sum() * (zy ** 2).groupby(level=0).sum())
    ic = num / den
    return ic[t.groupby(level=0).size() >= 30]

def nonoverlap_t(ic, h):
    s = ic.sort_index().iloc[::h]
    n = len(s)
    if n < 5: return float("nan"), n, float(s.mean()) if n else float("nan")
    return float(s.mean() / (s.std(ddof=1) / math.sqrt(n))), n, float(s.mean())

def block_ci(x, block=20, n=2000):
    x = np.asarray(x); m = len(x); out = []
    for _ in range(n):
        k = int(np.ceil(m / block)); st = RNG.integers(0, max(m - block, 1), k)
        idx = np.concatenate([np.arange(s, s + block) for s in st])[:m]
        out.append(x[idx].mean())
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))

# ---------------- T1: univariate IC, DEV and VAL, every horizon (overlap-corrected t)
dev = long[DEVm]; val = long[VALm]
T1 = []
for h in HS:
    for f in FEATS:
        icd = ic_daily(dev, f, f"fex{h}"); icv = ic_daily(val, f, f"fex{h}")
        td, nd, md = nonoverlap_t(icd, h); tv, nv, mv = nonoverlap_t(icv, h)
        T1.append(dict(feature=f, h=h, DEV_IC=md, DEV_t_nonoverlap=td, DEV_n=nd, VAL_IC=mv, VAL_t_nonoverlap=tv, VAL_n=nv))
T1 = pd.DataFrame(T1)
# BH across all VAL feature x horizon tests (two-sided normal p on overlap-corrected t)
pv = 2 * (1 - norm.cdf(np.abs(T1.VAL_t_nonoverlap.fillna(0))))
order = np.argsort(pv); m = len(pv); q = np.empty(m)
q[order] = np.minimum.accumulate((pv[order] * m / np.arange(1, m + 1))[::-1])[::-1]
T1["VAL_p"] = pv; T1["VAL_BH_q"] = np.minimum(q, 1)
T1["same_sign"] = np.sign(T1.DEV_IC) == np.sign(T1.VAL_IC)
R["T1_univariate_IC"] = T1.round(5).to_dict("records")
print("T1 done", flush=True)

# ---------------- T2: contemporaneous vs predictive
T2 = []
for f in FEATS:
    c = ic_daily(dev, f, "absret"); p1 = ic_daily(dev, f, "fex1"); p5 = ic_daily(dev, f, "fex5")
    T2.append(dict(feature=f, contemp_IC_with_absret=float(c.mean()), predictive_IC_h1=float(p1.mean()), predictive_IC_h5=float(p5.mean())))
R["T2_contemporaneous_vs_predictive_DEV"] = pd.DataFrame(T2).round(5).to_dict("records")
print("T2 done", flush=True)

# ---------------- T3: incremental value over past returns, volatility, liquidity, market (HGB, fit DEV, score VAL)
def hgb(): return HistGradientBoostingRegressor(max_depth=3, max_iter=200, learning_rate=0.05, random_state=1)
T3 = {}
for h in HS:
    y = f"fex{h}"
    tr = long[DEVm].dropna(subset=BASE + FEATS + [y]); te = long[VALm].dropna(subset=BASE + FEATS + [y])
    mb = hgb().fit(tr[BASE].values, tr[y].values)
    mf = hgb().fit(tr[BASE + FEATS].values, tr[y].values)
    pb = pd.Series(mb.predict(te[BASE].values), index=te.index)
    pf = pd.Series(mf.predict(te[BASE + FEATS].values), index=te.index)
    icb = ic_daily(te.assign(p=pb.values), "p", y); icf = ic_daily(te.assign(p=pf.values), "p", y)
    diff = (icf - icb).dropna()
    lo, hi = block_ci(diff.values)
    T3[f"h{h}"] = dict(VAL_IC_baseline=float(icb.mean()), VAL_IC_with_volume=float(icf.mean()),
                       increment=float(diff.mean()), block_CI95=[lo, hi], days=int(len(diff)))
R["T3_incremental_value_VAL"] = T3
print("T3 done", flush=True)

# ---------------- T4: nonlinear screen by mutual information (DEV), with within-date shuffle placebo
sub = dev.dropna(subset=FEATS + ["fex5"])
sub = sub.sample(min(len(sub), 60000), random_state=1)
mi = pd.Series(mutual_info_regression(sub[FEATS].values, sub["fex5"].values, n_neighbors=5, random_state=1), index=FEATS).sort_values(ascending=False)
plc = {}
for f in FEATS:
    z = sub.copy(); z[f] = z.groupby(level=0)[f].transform(lambda s: RNG.permutation(s.values))
    plc[f] = float(mutual_info_regression(z[[f]].values, z["fex5"].values, n_neighbors=5, random_state=1)[0])
R["T4_MI_DEV_fex5"] = {"observed": {k: round(float(v), 5) for k, v in mi.items()}, "within_date_shuffle_placebo": {k: round(v, 5) for k, v in plc.items()}}
print("T4 done", flush=True)

# ---------------- T5: sequential pattern mining (3-day state sequences), DEV discovery -> VAL test
rvw = long["rv20"].unstack(); retw = long["ret1"].unstack()
valid = rvw.notna() & retw.notna()
bn = pd.DataFrame(np.digitize(rvw.values, [0.8, 1.5, 2.5]).astype(str), index=rvw.index, columns=rvw.columns)
sgn = np.sign(retw.values)
sn = pd.DataFrame(np.where(sgn < 0, "d", np.where(sgn > 0, "u", "f")), index=retw.index, columns=retw.columns)
state = (bn + sn).where(valid)
seq = state + "|" + state.shift(1) + "|" + state.shift(2)
seq = seq.where(state.notna() & state.shift(1).notna() & state.shift(2).notna())
seq_s = seq.stack().reindex(long.index)
long2 = long.assign(seq=seq_s.values)
D2 = long2[DEVm].dropna(subset=["seq", "fex5"])
V2 = long2[VALm].dropna(subset=["seq", "fex5"])
def top_flag(df):
    r = df.groupby(level=0)["fex5"].rank(pct=True)
    return (r >= 2 / 3).astype(float)
D2 = D2.assign(top=top_flag(D2)); V2 = V2.assign(top=top_flag(V2))
base_dev = D2.top.mean(); base_val = V2.top.mean()
g = D2.groupby("seq")["top"].agg(["mean", "size"])
cand = g[g["size"] >= 200].assign(lift=lambda x: x["mean"] / base_dev).sort_values("lift", ascending=False).head(10)
rows = []
for s, r in cand.iterrows():
    v = V2[V2.seq == s]["top"]
    n = len(v); pv_ = v.mean() if n else float("nan")
    z = (pv_ - base_val) / math.sqrt(base_val * (1 - base_val) / n) if n else float("nan")
    rows.append(dict(pattern=s, DEV_n=int(r["size"]), DEV_p=float(r["mean"]), DEV_lift=float(r["lift"]), VAL_n=int(n), VAL_p=float(pv_), VAL_lift=float(pv_ / base_val), VAL_z=float(z)))
T5 = pd.DataFrame(rows)
if len(T5):
    pvv = 2 * (1 - norm.cdf(np.abs(T5.VAL_z.fillna(0))))
    T5["VAL_p"] = pvv
    o = np.argsort(pvv); mm = len(pvv); qq = np.empty(mm); qq[o] = np.minimum.accumulate((pvv[o] * mm / np.arange(1, mm + 1))[::-1])[::-1]
    T5["VAL_BH_q_over_selected"] = np.minimum(qq, 1)
R["T5_sequence_mining_fex5_top_tercile"] = {"DEV_base_rate": float(base_dev), "VAL_base_rate": float(base_val), "patterns": T5.round(5).to_dict("records")}
print("T5 done", flush=True)

# ---------------- T6: volume-profile clustering (DEV fit, VAL test)
lrv = np.log(long["rv20"].where(long["rv20"] > 0))
lagged = pd.DataFrame({f"l{k}": long["rv20"].unstack().shift(k).stack().reindex(long.index) for k in range(10)})
prof = lagged.dropna().join(long[["fex5", "split"]], how="inner")
pdev = prof[prof.split == "DEV"]; pval = prof[prof.split == "VAL"]
X = [c for c in lagged.columns]
sc = StandardScaler().fit(np.log(pdev[X].clip(lower=1e-3)))
samp = pdev.sample(min(len(pdev), 40000), random_state=2)
km = KMeans(n_clusters=4, n_init=10, random_state=2).fit(sc.transform(np.log(samp[X].clip(lower=1e-3))))
lab_v = km.predict(sc.transform(np.log(pval[X].clip(lower=1e-3))))
cm_v = pd.Series(pval.fex5.values).groupby(lab_v).mean()
cm_dev = pd.Series(samp.fex5.values).groupby(km.predict(sc.transform(np.log(samp[X].clip(lower=1e-3))))).mean()
obs_rng = float(cm_v.max() - cm_v.min())
plc_rng = []
yv = pval.fex5.values.copy()
for _ in range(200):
    RNG.shuffle(yv)
    s_ = pd.Series(yv).groupby(lab_v).mean(); plc_rng.append(s_.max() - s_.min())
R["T6_clusters"] = {"k": 4, "DEV_cluster_mean_fex5": {int(k): float(v) for k, v in cm_dev.items()},
                    "VAL_cluster_mean_fex5": {int(k): float(v) for k, v in cm_v.items()},
                    "VAL_range": obs_rng, "placebo_p95_range": float(np.percentile(plc_rng, 95))}
print("T6 done", flush=True)

# ---------------- T7: executable top-decile tests (direction fixed by DEV IC sign), placebo, costs
T7 = []
for f in FEATS:
    for h in [1, 5, 20]:
        sgn = float(np.sign(T1[(T1.feature == f) & (T1.h == h)].DEV_IC.values[0]) or 1.0)
        def topdec(df):
            out = []
            for _, x in df.dropna(subset=[f"exec{h}", f]).groupby(level=0):
                if len(x) < 30: continue
                s = sgn * x[f]
                r = s.rank(pct=True)
                out.append(x.loc[r >= 0.9, f"exec{h}"].mean())
            return float(np.nanmean(out)), int(len(out))
        dv, ndv = topdec(long[DEVm]); vv, nvv = topdec(long[VALm])
        # within-date shuffle placebo on VAL
        pl = []
        base_v = long[VALm].dropna(subset=[f"exec{h}", f]).copy()
        for _ in range(50):
            zz = base_v.copy(); zz[f] = zz.groupby(level=0)[f].transform(lambda s: RNG.permutation(s.values))
            pl.append(topdec(zz)[0])
        T7.append(dict(feature=f, h=h, DEV_sign=sgn, DEV_top_decile_exec_net=dv, VAL_top_decile_exec_net=vv, VAL_days=nvv,
                       VAL_placebo_p95=float(np.nanpercentile(pl, 95)), VAL_placebo_mean=float(np.nanmean(pl))))
R["T7_executable_top_decile"] = pd.DataFrame(T7).round(5).to_dict("records")
print("T7 done", flush=True)

# ---------------- pass rule summary (frozen in PLAN section 5)
t1 = T1.set_index(["feature", "h"])
rows = []
for f in FEATS:
    for h in HS:
        r = t1.loc[(f, h)]
        inc = T3.get(f"h{h}", {})
        ex = next((x for x in T7 if x["feature"] == f and x["h"] == h), None) if h in [1, 5, 20] else None
        c1 = bool(r.same_sign) and bool(r.VAL_BH_q < 0.10)
        c2 = None  # incremental is measured per horizon, not per feature (see T3)
        c3 = bool(ex and ex["VAL_top_decile_exec_net"] > ex["VAL_placebo_p95"] and ex["VAL_top_decile_exec_net"] > 0 and ex["DEV_top_decile_exec_net"] > 0) if ex else None
        rows.append(dict(feature=f, h=h, IC_gate=c1, exec_gate=c3))
R["pass_rule_gates"] = rows
R["T3_note"] = "Incremental value is measured for the full volume feature set vs baseline per horizon (T3); not per feature."
json.dump(R, open(os.path.join(HERE, "volume_results.json"), "w"), indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print("saved")
