"""Remaining unexplored areas. Each test is causal (uses data up to t only) and split DEV (2021-09..2024-06) / VAL.
Nothing here is forced: each method reports its own result, positive or not."""
import json
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from common import build, DEV, VAL, LEG

long, W = build()
ret, Cf, V, C, kse, dates = W["ret"], W["Cf"], W["V"], W["C"], W["kse"], W["dates"]
R = {}

def dsplit(idx_dates):
    return ((idx_dates >= DEV[0]) & (idx_dates <= DEV[1])), ((idx_dates >= VAL[0]) & (idx_dates <= VAL[1]))

def decile_lo(df, score_col):
    out = []
    for _, x in df.groupby(level=0):
        if len(x) < 30: continue
        r = x[score_col].rank(pct=True)
        out.append(x.loc[r >= 0.9, "fwd"].mean() - x["fwd"].mean())
    return float(np.mean(out)), int(len(out))

# ---------------- 1. Matrix Profile motifs (causal: neighbours only from windows ending >= 5 sessions before t)
m = 20
mp_rows = []
for sym in W["syms"]:
    r = ret[sym].values
    ok = ~np.isnan(r)
    n = len(r)
    if ok.sum() < 300: continue
    rs = pd.Series(r).ffill().values
    fwd5 = (Cf[sym].shift(-5) / Cf[sym] - 1).values
    for t in range(m + 5 + 60, n):
        if np.isnan(rs[t - m + 1: t + 1]).any(): continue
        q = rs[t - m + 1: t + 1]
        qz = (q - q.mean()) / (q.std() + 1e-12)
        last_end = t - 5 - m  # neighbour windows must end at or before this index: no overlap with t's forward window
        if last_end < m: continue
        starts = np.arange(0, last_end - m + 2)
        Wn = np.lib.stride_tricks.sliding_window_view(rs, m)[starts]
        mu = Wn.mean(1, keepdims=True); sd = Wn.std(1, keepdims=True) + 1e-12
        Zn = (Wn - mu) / sd
        dist = np.sqrt(np.maximum(((Zn - qz) ** 2).sum(1), 0))
        mp_rows.append((dates[t], sym, float(dist.min()), float(fwd5[t])))
mp = pd.DataFrame(mp_rows, columns=["date", "symbol", "mp", "fwd"]).dropna()
mp = mp.set_index(["date", "symbol"])
d_ = mp.index.get_level_values(0)
mp_dev = mp[(d_ >= DEV[0]) & (d_ <= DEV[1])]; mp_val = mp[(d_ >= VAL[0]) & (d_ <= VAL[1])]
def mp_spread(df):
    out = []
    for _, x in df.groupby(level=0):
        if len(x) < 30: continue
        r = x["mp"].rank(pct=True)  # low MP = closer match to a past motif
        out.append(x.loc[r <= 0.1, "fwd"].mean() - x["fwd"].mean())
    return float(np.mean(out)), int(len(out))
R["1_matrix_profile"] = {
    "window": m, "neighbour_rule": "only windows ending >= 5 sessions before t (causal, no overlap with the forward window)",
    "rows": int(len(mp)), "DEV_lowMP_decile_minus_universe_fwd5": mp_spread(mp_dev),
    "VAL_lowMP_decile_minus_universe_fwd5": mp_spread(mp_val),
    "VAL_highMP_decile_minus_universe": (lambda df: float(np.mean([x.loc[x["mp"].rank(pct=True) >= 0.9, "fwd"].mean() - x["fwd"].mean() for _, x in df.groupby(level=0) if len(x) >= 30])))(mp_val),
}
# placebo: shuffle MP within date
rng = np.random.default_rng(3)
plc = []
for _ in range(50):
    z = mp_val.copy()
    z["mp"] = z.groupby(level=0)["mp"].transform(lambda s: rng.permutation(s.values))
    plc.append(mp_spread(z)[0])
R["1_matrix_profile"]["VAL_placebo_p95"] = float(np.percentile(plc, 95))

# ---------------- 2. Cross-stock network (rolling 60d correlation). Causal.
rets60 = ret.rolling(60, min_periods=50)
ncent_rows = []
idx = list(range(60, len(dates)))
for t in idx:
    win = ret.iloc[t - 59: t + 1]
    ok = win.columns[win.notna().sum() >= 50]
    if len(ok) < 30: continue
    cm = win[ok].corr(min_periods=50)
    cm = cm.mask(np.eye(len(cm), dtype=bool))
    cent = cm.mean()                  # mean correlation with the rest of the market (centrality)
    nb_last = ret.iloc[t][ok]         # neighbours' day-t returns
    # neighbour-weighted day-t return (top 5 correlated peers), a lead-lag style signal
    top5 = cm.apply(lambda s: s.nlargest(5).index.tolist(), axis=0)
    fw = (Cf.iloc[t + 5] / Cf.iloc[t] - 1) if t + 5 < len(dates) else None
    if fw is None: continue
    for s in ok:
        peers = top5[s]
        pr = float(np.nanmean(nb_last.reindex(peers).values))
        ncent_rows.append((dates[t], s, float(cent[s]), pr, float(fw.get(s, np.nan))))
net = pd.DataFrame(ncent_rows, columns=["date", "symbol", "cent", "peer_ret", "fwd"]).dropna().set_index(["date", "symbol"])
nd = net.index.get_level_values(0)
net_dev = net[(nd >= DEV[0]) & (nd <= DEV[1])]; net_val = net[(nd >= VAL[0]) & (nd <= VAL[1])]
def cent_spread(df, col, top=True):
    out = []
    for _, x in df.groupby(level=0):
        if len(x) < 30: continue
        r = x[col].rank(pct=True)
        out.append((x.loc[r >= 0.9, "fwd"].mean() - x["fwd"].mean()) if top else (x.loc[r <= 0.1, "fwd"].mean() - x["fwd"].mean()))
    return float(np.mean(out)), int(len(out))
R["2_network"] = {
    "DEV_high_centrality_minus_universe": cent_spread(net_dev, "cent"), "VAL_high_centrality_minus_universe": cent_spread(net_val, "cent"),
    "DEV_peer_return_top_decile": cent_spread(net_dev, "peer_ret"), "VAL_peer_return_top_decile": cent_spread(net_val, "peer_ret"),
    "VAL_peer_return_bottom_decile": cent_spread(net_val, "peer_ret", top=False),
    "rule": "centrality = mean 60d correlation with the market; peer_ret = mean day-t return of the 5 most correlated stocks (causal)",
    "relation": "peer_ret overlaps the rejected lead-lag family (R4-R6); reported for completeness",
}

# ---------------- 3. Stress-state clustering (KMeans on causal market-state features, fitted DEV)
st = pd.DataFrame(index=dates)
st["breadth"] = (ret > 0).where(ret.notna()).sum(axis=1) / ret.notna().sum(axis=1).replace(0, np.nan)
st["dispersion"] = ret.std(axis=1)
st["kse_vol10"] = np.log(np.log(kse).diff().rolling(10, min_periods=10).std())
st["kse_ret20"] = np.log(kse).diff(20)
st["ew_ret1"] = ret.mean(axis=1)
st["turn_ratio"] = np.log(V.rolling(5, min_periods=5).mean().sum(axis=1) / V.rolling(60, min_periods=40).mean().sum(axis=1))
st = st.dropna()
dm, vm = dsplit(st.index)
sc = StandardScaler().fit(st[dm])
km = KMeans(n_clusters=3, n_init=20, random_state=0).fit(sc.transform(st[dm]))
st["cluster"] = km.predict(sc.transform(st))
ew_f5 = ((1 + st.ew_ret1).rolling(5).apply(np.prod, raw=True)).shift(-5) - 1
kse_f20 = np.log(kse).shift(-20) - np.log(kse)
st["ew_f5"] = ew_f5; st["kse_f20"] = kse_f20.reindex(st.index)
def cl_table(mask):
    g = st[mask].groupby("cluster")
    return {int(k): {"n": int(len(x)), "mean_ew_fwd5": float(x.ew_f5.mean()), "mean_kse_fwd20": float(x.kse_f20.mean())} for k, x in g}
cen = {int(k): {"breadth": float(v), "dispersion": float(d), "kse_vol10": float(s)} for k, (v, d, s) in
       enumerate(zip(sc.inverse_transform(km.cluster_centers_)[:, 0], sc.inverse_transform(km.cluster_centers_)[:, 1], sc.inverse_transform(km.cluster_centers_)[:, 2]))}
R["3_stress_clusters"] = {"centers_breadth_disp_vol": cen,
                           "DEV": cl_table(dm.values if False else st.index.isin(st[dm].index)),
                           "VAL": cl_table(st.index.isin(st[vm].index))}
# placebo: shuffle cluster labels within VAL (same frequencies)
rs = []
lab = st.loc[vm, "cluster"].values.copy()
for _ in range(200):
    rng.shuffle(lab)
    rs.append(pd.Series(st.loc[vm, "ew_f5"].values).groupby(lab).mean().max() - pd.Series(st.loc[vm, "ew_f5"].values).groupby(lab).mean().min())
obs = pd.Series(st.loc[vm, "ew_f5"].values).groupby(st.loc[vm, "cluster"].values).mean()
R["3_stress_clusters"]["VAL_range_of_cluster_means_ew_fwd5"] = float(obs.max() - obs.min())
R["3_stress_clusters"]["VAL_placebo_p95_range"] = float(np.percentile(rs, 95))

json.dump(R, open("other_methods_results.json", "w"), indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(json.dumps(R, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))[:8000])
