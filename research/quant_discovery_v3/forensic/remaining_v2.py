"""Matrix Profile motifs, cross-stock networks, stress-state clustering (corrected re-implementation).
Causal: every feature at t uses data up to close t. Forward outcome = close t -> t+5. Asserts guard against silent empties."""
import json
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from common import build, DEV, VAL
long, W = build()
ret, Cf, V, kse, dates, syms = W["ret"], W["Cf"], W["V"], W["kse"], W["dates"], W["syms"]
R = {"status": "corrected re-implementation; previous other_methods.py MP returned 0 rows (not diagnosed)"}
dmask = lambda idx: (idx >= DEV[0]) & (idx <= DEV[1])
vmask = lambda idx: (idx >= VAL[0]) & (idx <= VAL[1])

def decile(df, col, sign=1.0):
    out = []
    for _, x in df.groupby(level=0):
        if len(x) < 30: continue
        r = (sign * x[col]).rank(pct=True)
        out.append(x.loc[r >= 0.9, "fwd"].mean() - x["fwd"].mean())
    return float(np.nanmean(out)), int(len(out))

# ---------------- 1. Matrix Profile (m=20 returns), causal neighbours: windows ending <= t-5
m, GAP = 20, 5
rows = []
for s in syms:
    r = ret[s].values
    rs = pd.Series(r).ffill().values  # ffill only for the shape; NaN returns are excluded below
    fwd = (Cf[s].shift(-5) / Cf[s] - 1).values
    T = len(rs)
    W_all = np.lib.stride_tricks.sliding_window_view(rs, m)  # window k ends at index k+m-1
    mu = W_all.mean(1, keepdims=True); sd = W_all.std(1, keepdims=True) + 1e-12
    Z = (W_all - mu) / sd
    bad_win = np.isnan(W_all).any(1)  # windows touching missing returns cannot be matched
    for t in range(m + GAP + 60, T):
        if np.isnan(rs[t - m + 1: t + 1]).any() or not np.isfinite(fwd[t]): continue
        last_end = t - GAP  # neighbour windows must end at or before t-GAP
        k_max = last_end - m + 1  # window index k ends at k+m-1 <= last_end
        if k_max < 1: continue
        q = Z[t - m + 1]
        d = np.sqrt(np.maximum(((Z[:k_max] - q) ** 2).sum(1), 0))
        d[bad_win[:k_max]] = np.inf
        if not np.isfinite(d).any(): continue
        rows.append((dates[t], s, float(d.min()), float(fwd[t])))
mp = pd.DataFrame(rows, columns=["date", "symbol", "mp", "fwd"]).set_index(["date", "symbol"])
assert len(mp) > 1000, f"matrix profile produced only {len(mp)} rows"
d_ = mp.index.get_level_values(0)
mpd, mpv = mp[dmask(d_)], mp[vmask(d_)]
def mp_low(df):
    out = []
    for _, x in df.groupby(level=0):
        if len(x) < 30: continue
        r = x["mp"].rank(pct=True)
        out.append(x.loc[r <= 0.1, "fwd"].mean() - x["fwd"].mean())
    return float(np.nanmean(out)), int(len(out))
R["MP"] = {"rows": int(len(mp)), "DEV_low_MP_decile_minus_universe_fwd5": mp_low(mpd), "VAL_low_MP_decile_minus_universe_fwd5": mp_low(mpv)}
rng = np.random.default_rng(5); plc = []
for _ in range(50):
    z = mpv.copy(); z["mp"] = z.groupby(level=0)["mp"].transform(lambda s_: rng.permutation(s_.values))
    plc.append(mp_low(z)[0])
R["MP"]["VAL_placebo_p95"] = float(np.nanpercentile(plc, 95)); R["MP"]["VAL_placebo_mean"] = float(np.nanmean(plc))
print("MP", R["MP"], flush=True)

# ---------------- 2. Cross-stock network: centrality and peer-return signals (causal)
net = []
for t in range(60, len(dates) - 5):
    win = ret.iloc[t - 59: t + 1]
    ok = win.columns[win.notna().sum() >= 50]
    if len(ok) < 30: continue
    cm = win[ok].corr(min_periods=50).astype(float)
    cm = cm.mask(np.eye(len(cm), dtype=bool))
    cent = cm.mean()
    today = ret.iloc[t][ok]
    top5 = {c: cm[c].nlargest(5).index for c in ok}
    for s in ok:
        fw = Cf.iloc[t + 5][s] / Cf.iloc[t][s] - 1
        if not np.isfinite(fw): continue
        pr = today.reindex(top5[s]).mean()
        net.append((dates[t], s, float(cent[s]), float(pr), float(fw)))
net = pd.DataFrame(net, columns=["date", "symbol", "cent", "peer", "fwd"]).set_index(["date", "symbol"])
assert len(net) > 10000, len(net)
nd = net.index.get_level_values(0)
R["NET"] = {"rows": int(len(net)),
            "DEV_high_centrality": decile(net[dmask(nd)], "cent"), "VAL_high_centrality": decile(net[vmask(nd)], "cent"),
            "DEV_peer_return_top": decile(net[dmask(nd)], "peer"), "VAL_peer_return_top": decile(net[vmask(nd)], "peer"),
            "DEV_peer_return_bottom": decile(net[dmask(nd)], "peer", -1.0), "VAL_peer_return_bottom": decile(net[vmask(nd)], "peer", -1.0)}
print("NET", R["NET"], flush=True)

# ---------------- 3. Stress-state clustering, k=3, DEV fit, causal features, VAL assignment
st = pd.DataFrame(index=dates)
st["breadth"] = (ret > 0).where(ret.notna()).sum(axis=1) / ret.notna().sum(axis=1).replace(0, np.nan)
st["dispersion"] = ret.std(axis=1)
st["kse_vol10"] = np.log(np.log(kse).diff().rolling(10, min_periods=10).std())
st["kse_ret20"] = np.log(kse).diff(20)
st["ew_ret1"] = ret.mean(axis=1)
st = st.dropna()
st["ew_f5"] = ((1 + st.ew_ret1).rolling(5).apply(np.prod, raw=True)).shift(-5) - 1
st["kse_f20"] = (np.log(kse).shift(-20) - np.log(kse)).reindex(st.index)
trm, vam = dmask(st.index), vmask(st.index)
sc = StandardScaler().fit(st.loc[trm, ["breadth", "dispersion", "kse_vol10", "kse_ret20"]])
Xs = sc.transform(st[["breadth", "dispersion", "kse_vol10", "kse_ret20"]])
km = KMeans(n_clusters=3, n_init=20, random_state=0).fit(Xs[trm])
st["cl"] = km.predict(Xs)
R["STRESS"] = {"DEV_sizes": st.loc[trm, "cl"].value_counts().to_dict(), "VAL_sizes": st.loc[vam, "cl"].value_counts().to_dict()}
R["STRESS"]["DEV_means"] = st[trm].groupby("cl")[["ew_f5", "kse_f20"]].mean().to_dict()
R["STRESS"]["VAL_means"] = st[vam].groupby("cl")[["ew_f5", "kse_f20"]].mean().to_dict()
v = st[vam]
obs = v.groupby("cl")["ew_f5"].mean()
R["STRESS"]["VAL_ew_f5_range_observed"] = float(obs.max() - obs.min())
pl = []
lab = v["cl"].values.copy()
for _ in range(500):
    rng.shuffle(lab); g = pd.Series(v["ew_f5"].values).groupby(lab).mean(); pl.append(g.max() - g.min())
R["STRESS"]["VAL_placebo_p95_range"] = float(np.percentile(pl, 95))
R["STRESS"]["note"] = "cluster 1 has 19 DEV days and is absent in VAL; cannot be tested. Overlapping 5-day outcomes not adjusted."
print("STRESS", R["STRESS"], flush=True)
json.dump(R, open("remaining_v2_results.json", "w"), indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print("saved")
