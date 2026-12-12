"""Heavy-selling event study (PLAN.md). Definition frozen: rv20>=2.5 AND down day on t-2, t-1, t.
DEV = exploration + all design choices. VAL and LEG are inspected re-looks."""
import json, sys, math
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/PSX-INTELLIGENCE-NEW-2026/research/quant_discovery_v3/forensic")
from common import build, DEV, VAL, LEG
HS = [1, 3, 5, 10, 20]
COST = 0.005
rng = np.random.default_rng(20261216)
long, W = build()
ret, Cf, V, O, H, L, C, kse, dates, syms, uses = (W[k] for k in ["ret", "Cf", "V", "O", "H", "L", "C", "kse", "dates", "syms", "uses"])
names = json.load(open("/home/user/PSX-INTELLIGENCE-NEW-2026/backend/symbol_names.json"))["map"]
sector = pd.Series({s: names.get(s, {}).get("sector", "UNKNOWN") for s in syms})
R = {"status": "DEV exploration; VAL/LEG inspected re-looks; no confirmatory claim from repository data"}
def per(idx):
    return np.where(idx <= DEV[1], "DEV", np.where(idx <= VAL[1], "VAL", "LEG"))

# ---------------- definitions (frozen)
base20 = V.shift(1).rolling(20, min_periods=10).median()
rv20 = V / base20
heavy = (rv20 >= 2.5)
down = (ret < 0)
f = (heavy & down).where(rv20.notna() & ret.notna())
ev3 = (f & f.shift(1).fillna(False).astype(bool) & f.shift(2).fillna(False).astype(bool)) & uses
ev3 = ev3.fillna(False).astype(bool)
dn3 = (down & down.shift(1).fillna(False).astype(bool) & down.shift(2).fillna(False).astype(bool)) & uses & ~heavy.fillna(False)  # 3 down days, normal volume on t
# ---------------- controls (causal at t)
kr1, kr5, kr20 = (np.log(kse).diff(k) for k in [1, 5, 20])
sec_ew = pd.DataFrame(index=dates, columns=syms, dtype=float)
for sn, cols in sector.groupby(sector).groups.items():
    cl = list(cols)
    sec_ew[cl] = ret[cl].mean(axis=1).values[:, None] * np.ones((1, len(cl)))
ret5 = Cf / Cf.shift(5) - 1
ret20 = Cf / Cf.shift(20) - 1
mkt5 = ret5.where(uses).mean(axis=1)
sec5 = (Cf.shift(0) * 0).copy()
for sn, cols in sector.groupby(sector).groups.items():
    cl = list(cols)
    sec5[cl] = ((1 + sec_ew[cl]).rolling(5).apply(np.prod, raw=True) - 1).values
sec20 = pd.DataFrame(index=dates, columns=syms, dtype=float)
for sn, cols in sector.groupby(sector).groups.items():
    cl = list(cols)
    sec20[cl] = ((1 + sec_ew[cl]).rolling(20).apply(np.prod, raw=True) - 1).values
idio5 = ret5.sub(mkt5, axis=0)
vol20 = ret.rolling(20, min_periods=15).std()
logturn60 = np.log((C * V).rolling(60, min_periods=40).median())
amihud20 = np.log(((ret.abs() / (Cf * V)).replace([np.inf, -np.inf], np.nan)).rolling(20, min_periods=15).mean().where(lambda x: x > 0))
sma200 = kse.rolling(200, min_periods=200).mean()
regime = (kse > sma200).astype(float).where(sma200.notna())
M = (f.where(uses).fillna(0).astype(float) * 0)  # placeholder shape
Msel = ((rv20 >= 2.0) & (ret < 0) & uses).sum(axis=1) / uses.sum(axis=1).replace(0, np.nan)  # market selloff index
range_t = (H - L) / C
# ---------------- outcomes
fwd_raw = {h: Cf.shift(-h) / Cf - 1 for h in HS}
univ = {h: fwd_raw[h].where(uses).mean(axis=1) for h in HS}
fex = {h: fwd_raw[h].sub(univ[h], axis=0) for h in HS}
sec_fwd = {}
for h in HS:
    sf = pd.DataFrame(index=dates, columns=syms, dtype=float)
    for sn, cols in sector.groupby(sector).groups.items():
        cl = list(cols)
        sf[cl] = fwd_raw[h][cl].where(uses[cl]).mean(axis=1).values[:, None] * np.ones((1, len(cl)))
    sec_fwd[h] = sf
fsec = {h: fwd_raw[h] - sec_fwd[h] for h in HS}
# executable: entry open t+1, exit close t+h, delayed one day if exit close is locked down; upper-locked entry unfillable
gap1 = O.shift(-1) / Cf - 1
ret_next = {h: Cf.shift(-h) / Cf.shift(-h + 1) - 1 for h in HS}
exec_net = {}
for h in HS:
    ex = Cf.shift(-h)
    lock_exit = ret_next[h] <= -0.095
    ex_delayed = Cf.shift(-h - 1)
    px = ex.where(~lock_exit, ex_delayed)
    exec_net[h] = (px / O.shift(-1) - 1) - COST
    exec_net[h] = exec_net[h].where(~(gap1 >= 0.095))  # unfillable upper-locked entry
# post-event sequences (descriptive, causal to the outcome window only)
post_vol = pd.DataFrame(index=dates, columns=syms, dtype=float)
vmean5 = V.shift(-1).rolling(5, min_periods=5).mean().shift(-4)  # mean V over t+1..t+5
post_vol = vmean5 / base20
post_absret = ret.abs().shift(-1).rolling(3, min_periods=3).mean().shift(-2) / vol20
post_range = ((H - L) / C).shift(-1).rolling(5, min_periods=5).mean().shift(-4) / range_t
# ---------------- long frame
cols = {"ev3": ev3.stack(), "dn3": dn3.stack(), "heavy": heavy.stack(), "down": down.stack(),
        "ret1": ret.stack(), "ret5": ret5.stack(), "ret20": ret20.stack(), "idio5": idio5.stack(),
        "kse5": kr5.reindex(dates).pipe(lambda s: pd.DataFrame(np.repeat(s.values[:, None], len(syms), 1), index=dates, columns=syms)).stack(),
        "kse20": pd.DataFrame(np.repeat(kr20.values[:, None], len(syms), 1), index=dates, columns=syms).stack(),
        "sec5": sec5.stack(), "sec20": sec20.stack(), "vol20": vol20.stack(), "logturn60": logturn60.stack(),
        "amihud20": amihud20.stack(), "regime": pd.DataFrame(np.repeat(regime.values[:, None], len(syms), 1), index=dates, columns=syms).stack(),
        "Msel": pd.DataFrame(np.repeat(Msel.values[:, None], len(syms), 1), index=dates, columns=syms).stack(),
        "post_vol": post_vol.stack(), "post_absret": post_absret.stack(), "post_range": post_range.stack(), "rv20": rv20.stack()}
for h in HS:
    cols[f"fex{h}"] = fex[h].stack(); cols[f"fsec{h}"] = fsec[h].stack(); cols[f"exec{h}"] = exec_net[h].stack()
    cols[f"raw{h}"] = fwd_raw[h].stack()
cols["sector"] = pd.Series(np.tile(sector.reindex(syms).values, len(dates)), index=pd.MultiIndex.from_product([dates, syms]))
X = pd.DataFrame(cols)
X = X[uses.stack().reindex(X.index).fillna(False).astype(bool)]
X.index.names = ["date", "symbol"]
X = X.replace([np.inf, -np.inf], np.nan)
X["split"] = per(X.index.get_level_values(0))
X["tercile"] = np.nan
for sp in ["DEV"]:
    cut = pd.qcut(X.loc[X.split == "DEV", "logturn60"].dropna(), 3, labels=False, retbins=True)[1]
X["liq"] = np.select([X.logturn60 <= cut[1], X.logturn60 <= cut[2]], ["low", "mid"], "high")
Msel_dev80 = float(np.nanpercentile(Msel[(dates <= DEV[1])], 80))
X["mkt_regime"] = np.where(X.Msel >= Msel_dev80, "market_selloff", "stock_specific")
R["design"] = {"liquidity_cut_logturn60_DEV_terciles": [float(cut[1]), float(cut[2])], "market_selloff_threshold_DEV_p80": Msel_dev80,
               "rows": int(len(X)), "events_by_split": X[X.ev3].split.value_counts().to_dict(), "dn3_by_split": X[X.dn3].split.value_counts().to_dict()}
X.to_pickle("_heavy_long.pkl")
print("design", R["design"], flush=True)
json.dump(R, open("heavy_selling_results.json", "w"), indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print("saved", flush=True)
