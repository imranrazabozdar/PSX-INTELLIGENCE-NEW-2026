"""PSX volume intelligence study (PLAN.md). All features causal (information at close t).
DEV 2021-09-20..2024-06-30 explore; VAL 2024-07-01..2025-06-30 frozen test (NOT clean); LEG re-look only."""
import os, json, math, itertools
import numpy as np, pandas as pd
from sklearn.feature_selection import mutual_info_regression
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

D = os.environ.get("PSX_DATA", "/tmp/claude-0/-home-user-PSX-INTELLIGENCE-NEW-2026/5902a80b-3ad6-571c-8ce7-f8425445f905/scratchpad")
REPO = "/home/user/PSX-INTELLIGENCE-NEW-2026"
HERE = os.path.dirname(os.path.abspath(__file__))
DEV = (pd.Timestamp("2021-09-20"), pd.Timestamp("2024-06-30"))
VAL = (pd.Timestamp("2024-07-01"), pd.Timestamp("2025-06-30"))
LEG = (pd.Timestamp("2025-07-01"), pd.Timestamp("2026-12-01"))
HS = [1, 3, 5, 10, 20]
COST = 0.005
RNG = np.random.default_rng(20261214)
R = {}

# ================================================================ panel (wide)
p = pd.read_pickle(f"{D}/wy_panel.pkl")[["date", "symbol", "open", "high", "low", "close", "volume"]]
p["date"] = pd.to_datetime(p["date"]); p = p.drop_duplicates(["date", "symbol"])
ki = pd.read_csv(f"{D}/indices.csv", parse_dates=["date"])
ki = ki[ki.symbol == "KSE 100"].drop_duplicates("date").set_index("date").sort_index()
dates = pd.DatetimeIndex(sorted(set(p.date) | set(ki.index)))
syms = sorted(p.symbol.unique())
def wide(c): return p.pivot(index="date", columns="symbol", values=c).reindex(index=dates, columns=syms)
O, H, L, C, V = (wide(c) for c in ["open", "high", "low", "close", "volume"])
obs = C.notna() & (V > 0)
Cf = C.ffill()
ret = Cf.pct_change(fill_method=None).where(obs & obs.shift(1, fill_value=False))
ret = ret.where(ret.abs() <= 0.40)
uses = ret.notna()
names = json.load(open(f"{REPO}/backend/symbol_names.json"))["map"]
sector = pd.Series({s: names.get(s, {}).get("sector", "UNKNOWN") for s in syms})
kse = ki["close"].reindex(dates).ffill()
kse_sma = kse.rolling(200, min_periods=200).mean()
kse_reg = (kse > kse_sma).astype(float).where(kse_sma.notna())
kr = np.log(kse).diff()

# ================================================================ causal features (wide)
lv = np.log(V.where(V > 0))
dlv = lv.diff()
def base_med(k):  # median of the k sessions BEFORE t
    return V.shift(1).rolling(k, min_periods=max(2, k // 2)).median()
rv = {k: V / base_med(k) for k in [5, 10, 20, 60]}
accel = np.log(V.rolling(5, min_periods=5).mean() / V.rolling(15, min_periods=15).mean().shift(5))
rv20 = rv[20]
shock = (rv20 >= 2.0)
absorb = (rv20 >= 2.0) & (ret.abs() <= 0.5 * ret.abs().rolling(20, min_periods=15).mean())
cov10 = (ret * dlv).rolling(10, min_periods=8).mean() - ret.rolling(10, min_periods=8).mean() * dlv.rolling(10, min_periods=8).mean()
pvcorr10 = cov10 / (ret.rolling(10, min_periods=8).std() * dlv.rolling(10, min_periods=8).std())
comp = (H.rolling(5).max() - L.rolling(5).min()) / (H.rolling(60, min_periods=40).max() - L.rolling(60, min_periods=40).min())
closeloc = (C - L) / (H - L)
logturn60 = np.log((C * V).rolling(60, min_periods=40).median())
amihud20 = np.log(((ret.abs() / (Cf * V)).replace([np.inf, -np.inf], np.nan)).rolling(20, min_periods=15).mean().where(lambda x: x > 0))
vol20 = ret.rolling(20, min_periods=15).std()
mabs20 = ret.abs().rolling(20, min_periods=15).mean()
sdir = np.sign(ret) * shock
# synchronisation (causal, same-day cross-section)
sync_mkt = shock.where(uses).sum(axis=1) / uses.sum(axis=1).replace(0, np.nan)
sec_sync = pd.DataFrame(index=dates, columns=syms, dtype=float)
for sec_name, cols in sector.groupby(sector).groups.items():
    cl = list(cols)
    sec_sync[cl] = shock[cl].where(uses[cl]).sum(axis=1).div(uses[cl].sum(axis=1).replace(0, np.nan), axis=0).values[:, None] * np.ones((1, len(cl)))

# ================================================================ outcomes (wide)
fwd_raw = {h: Cf.shift(-h) / Cf - 1 for h in HS}
univ_mean = {h: fwd_raw[h].where(uses).mean(axis=1) for h in HS}
fwd_ex = {h: fwd_raw[h].sub(univ_mean[h], axis=0) for h in HS}
exec_net = {h: (Cf.shift(-h) / O.shift(-1) - 1) - COST for h in HS}
same_abs = ret.abs(); same_ret = ret

# ================================================================ stack to long
FEAT = {
    "rv5": rv[5], "rv10": rv[10], "rv20": rv20, "rv60": rv[60], "accel": accel,
    "absorb": absorb.astype(float), "pvcorr10": pvcorr10, "comp_rv5": comp * rv[5], "comp": comp,
    "sdir": sdir, "logturn60": logturn60, "amihud20": amihud20, "rv20xamihud": rv20 * amihud20,
    "sync_mkt": pd.DataFrame(np.repeat(sync_mkt.values[:, None], len(syms), 1), index=dates, columns=syms),
    "sec_sync": sec_sync, "closeloc": closeloc,
}
BASE = {"ret1": ret, "ret5": Cf / Cf.shift(5) - 1, "ret20": Cf / Cf.shift(20) - 1, "vol20": vol20, "logturn60": logturn60, "amihud20": amihud20}
cols = {}
for k, v in {**FEAT, **BASE}.items():
    cols[k] = v.stack()
for h in HS:
    cols[f"fex{h}"] = fwd_ex[h].stack()
    cols[f"fraw{h}"] = fwd_raw[h].stack()
    cols[f"exec{h}"] = exec_net[h].stack()
cols["absret"] = same_abs.stack()
cols["ret_same"] = same_ret.stack()
cols["regime"] = pd.DataFrame(np.repeat(kse_reg.values[:, None], len(syms), 1), index=dates, columns=syms).stack()
cols["sector"] = pd.Series(np.tile(sector.reindex(syms).values, len(dates)), index=pd.MultiIndex.from_product([dates, syms]))
long = pd.DataFrame(cols)
long = long[uses.stack().reindex(long.index).fillna(False).astype(bool)]
long.index.names = ["date", "symbol"]
d_ = long.index.get_level_values(0)
long = long[(d_ >= DEV[0]) & (d_ <= LEG[1])]
long["split"] = np.where(d_ <= DEV[1], "DEV", np.where(d_ <= VAL[1], "VAL", "LEG"))
R["panel"] = {"rows": int(len(long)), "DEV": int((long.split == "DEV").sum()), "VAL": int((long.split == "VAL").sum()),
              "LEG": int((long.split == "LEG").sum()), "symbols": len(syms), "sectors": int(sector.nunique())}
FEATS = list(FEAT.keys())
print("panel", R["panel"], flush=True)
long.to_pickle(os.path.join(HERE, "_panel_cache.pkl"))
json.dump(R, open(os.path.join(HERE, "volume_results.json"), "w"), indent=2, default=str)
print("saved", flush=True)
