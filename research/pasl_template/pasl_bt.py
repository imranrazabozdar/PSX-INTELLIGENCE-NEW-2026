import pandas as pd, numpy as np, os
rng = np.random.default_rng(7)
import sys
STRUCT = sys.argv[1] == "struct"
S = os.environ.get("PSX_DATA", os.path.dirname(os.path.abspath(__file__)))
P = pd.read_pickle(f"{S}/wy_panel.pkl").sort_values(["symbol", "date"]).reset_index(drop=True)
DEV_END = pd.Timestamp("2025-06-30"); START = pd.Timestamp("2022-01-01")
COST = 0.005

def band(d, flat_from="2024-07-22", sched=False):
    if sched:
        for lim, s in [(.10, "2024-07-22"), (.095, "2024-07-08"), (.09, "2024-06-24"), (.085, "2024-06-10"), (.08, "2024-05-27")]:
            if d >= pd.Timestamp(s): return lim
        return .075
    return .10 if d >= pd.Timestamp(flat_from) else .075

rows = []; daypool = []
for sym, g in P.groupby("symbol", sort=False):
    g = g.reset_index(drop=True)
    o, h, l, c, v = (g[k].values for k in ["open", "high", "low", "close", "volume"])
    dts = g.date.values
    pc = np.r_[np.nan, c[:-1]]
    blen = np.where(g.base_start_i.values >= 0, g.i.values - g.base_start_i.values + 1, 0)
    btop, blow = g.base_top.values, g.base_low.values
    vol20 = pd.Series(v).rolling(20).mean().shift().values
    hi20 = pd.Series(h).rolling(20).max().shift().values
    med10 = pd.Series(v).rolling(10).median().shift().values
    med60 = pd.Series(v).rolling(60).median().shift().values
    rngd = np.where(h - l > 0, h - l, np.nan)
    lw = (np.minimum(o, c) - l) / rngd
    n = len(g)
    # labels helper
    def label(t):
        e = t + 1
        if e >= n: return None
        ent = o[e]; L = hi20[t] if not np.isnan(hi20[t]) else c[t]
        end = min(e + 20, n)
        if end - e < 20 and end == n: return None
        for k in range(e, end):
            if l[k] <= ent * 0.90: return "FAIL", min(o[k], ent * .9) / ent - 1
            if STRUCT and c[k] < 0.95 * L: return "FAIL", c[k] / ent - 1
            if h[k] >= ent * 1.20: return "WIN", max(o[k], ent * 1.2) / ent - 1
        return "NEUTRAL", c[end - 1] / ent - 1
    for t in range(61, n - 1):
        d = pd.Timestamp(dts[t])
        if d < START: continue
        liq = v[t] >= 1e5 and v[t] * c[t] >= 2e6
        if not liq: continue
        lk = c[t] >= h[t] - 1e-9 and (c[t] - pc[t]) >= max(band(d) * pc[t], 1.0) * 0.98
        lk2 = c[t] >= h[t] - 1e-9 and (c[t] - pc[t]) >= max(band(d, sched=True) * pc[t], 1.0) * 0.98
        if rng.random() < 0.08:
            daypool.append((sym, d, t))
        rv = v[t] / vol20[t] if vol20[t] > 0 else np.nan
        if not (blen[t - 1] >= 40 and c[t] > hi20[t] and rv >= 3): continue
        rows.append(dict(sym=sym, date=d, t=t, locked=lk, locked_sched=lk2, rvol=rv, price=c[t],
            f1=np.log(blen[t - 1]) - np.log(max((btop[t-1] - blow[t-1]) / ((btop[t-1] + blow[t-1]) / 2), 1e-3)),
            f2=(c[t-1] - blow[t-1]) / (btop[t-1] - blow[t-1]) if btop[t-1] > blow[t-1] else np.nan,
            f3=med10[t] / med60[t] if med60[t] > 0 else np.nan,
            f4=np.nanmax([lw[k] * np.clip(1 - (l[k] - blow[t-1]) / max(btop[t-1] - blow[t-1], 1e-9), 0, 1) for k in range(t - 5, t)]),
            f5=((c[t] - o[t]) / rngd[t]) * ((c[t] - l[t]) / rngd[t]) * min(rv, 5) / 5 if rngd[t] == rngd[t] else np.nan,
            lab=label(t)))
E = pd.DataFrame(rows)
E = E[E.lab.notna()].copy()
E["label"] = E.lab.str[0]; E["ret"] = E.lab.str[1] - COST
# random pool labels
G = {s: g.reset_index(drop=True) for s, g in P.groupby("symbol")}
def lab_any(sym, t):
    g = G[sym]; o, h, l, c = g.open.values, g.high.values, g.low.values, g.close.values; n = len(g); e = t + 1
    if e + 20 > n: return None
    ent = o[e]; L = max(h[max(0, t - 20):t]) if t > 0 else c[t]
    for k in range(e, e + 20):
        if l[k] <= ent * .9: return "FAIL", min(o[k], ent * .9) / ent - 1
        if STRUCT and c[k] < .95 * L: return "FAIL", c[k] / ent - 1
        if h[k] >= ent * 1.2: return "WIN", max(o[k], ent * 1.2) / ent - 1
    return "NEUTRAL", c[e + 19] / ent - 1
R = pd.DataFrame(daypool, columns=["sym", "date", "t"])
R["lab"] = [lab_any(s, t) for s, t in zip(R.sym, R.t)]
R = R[R.lab.notna()]; R["label"] = R.lab.str[0]; R["ret"] = R.lab.str[1] - COST
R["ym"] = R.date.dt.to_period("M")

# 4h feature f6: on breakout day, fraction of 4h bars closing in upper third & above developing VWAP
def f6(sym, d):
    f = f"{S}/m5/{sym}.pkl"
    if not os.path.exists(f): return np.nan
    m = M5.get(sym)
    if m is None:
        m = pd.read_pickle(f); m["d"] = m.ts.dt.normalize(); M5[sym] = m
    x = m[m.d == d]
    if x.empty or x.v.sum() == 0: return np.nan
    x = x.set_index("ts")
    tp = (x.h + x.l + x.c) / 3; vw = (tp * x.v).cumsum() / x.v.cumsum().replace(0, np.nan)
    b = x.resample("4h", offset="1h").agg({"h": "max", "l": "min", "c": "last"}).dropna()
    vwb = vw.resample("4h", offset="1h").last().reindex(b.index)
    r = (b.h - b.l).replace(0, np.nan)
    ok = ((b.c - b.l) / r >= 2 / 3) & (b.c >= vwb)
    return ok.mean()
M5 = {}
E["f6"] = [f6(s, d) if d >= pd.Timestamp("2024-08-01") else np.nan for s, d in zip(E.sym, E.date)]

E = E[~E.locked]  # tradability
E["dev"] = E.date <= DEV_END
# no-overlap: 1 trade per ticker per 20-day window
keep = []; last = {}
for i, r in E.sort_values("date").iterrows():
    if r.sym in last and r.t <= last[r.sym] + 21: continue
    last[r.sym] = r.t; keep.append(i)
E = E.loc[keep].sort_values("date")

pasl = E[(E.sym == "PASL") & (E.date == "2026-10-14")]
print("PASL event present:", len(pasl)); print(pasl[["f1","f2","f3","f4","f5","f6","label","ret"]])
E = E[E.sym != "PASL"]
F5 = ["f1", "f2", "f3", "f4", "f5"]; F6 = F5 + ["f6"]
def score(feats):
    dv = E[E.dev]
    med = dv[feats].median(); iqr = (dv[feats].quantile(.75) - dv[feats].quantile(.25)).replace(0, 1)
    if "f6" in feats:  # f6 dev only Aug24-Jun25
        pass
    Z = ((E[feats] - med) / iqr).clip(-3, 3)
    zp = ((pasl[feats].iloc[0] - med) / iqr).clip(-3, 3)
    return -np.sqrt(((Z - zp) ** 2).sum(axis=1, min_count=len(feats)))
E["s5"] = score(F5); E["s6"] = score(F6)
for s in ["s5", "s6"]:
    cut = E.loc[E.dev, s].quantile(.8)
    E[s + "_top"] = E[s] >= cut

kse = pd.read_csv(f"{S}/indices.csv", parse_dates=["date"]); kse = kse[kse.symbol == "KSE 100"].set_index("date").close
up = (kse > kse.rolling(200).mean())
E["kse_up"] = E.date.map(up).fillna(False).astype(bool)

def summ(x):
    if len(x) == 0: return "n=0"
    b = [x.ret.sample(len(x), replace=True, random_state=i).mean() for i in range(500)]
    return f"n={len(x):4d} win={100*(x.label=='WIN').mean():5.1f}% fail={100*(x.label=='FAIL').mean():5.1f}% avg={100*x.ret.mean():+6.2f}% CI[{100*np.percentile(b,2.5):+.2f},{100*np.percentile(b,97.5):+.2f}]"
def rand_match(x):
    rs = R[R.ym.isin(x.date.dt.to_period("M"))]
    return summ(rs)
for per, m in [("DEV", E.dev), ("OOS", ~E.dev)]:
    X = E[m]
    print(f"\n==== {per}")
    print("Arm1 random (same months):", rand_match(X))
    print("Arm2 base+RVOL breakout:  ", summ(X))
    for s in ["s5", "s6"]:
        Y = X[X[s].notna()]
        print(f"Arm3 {s} top20%:            ", summ(Y[Y[s + '_top']]))
        print(f"     {s} rest:              ", summ(Y[~Y[s + '_top']]))
O = E[~E.dev]
for s in ["s5", "s6"]:
    Y = O[O[s].notna()]; k = int(Y[s + "_top"].sum()); obs = Y[Y[s + "_top"]].ret.mean()
    ym = Y.date.dt.to_period("M")
    null = []
    for i in range(2000):
        null.append(Y.ret.sample(k, random_state=i).mean())
    print(f"\nPlacebo {s}: obs top mean {100*obs:+.2f}% vs random-20%-subset mean {100*np.mean(null):+.2f}%, p={np.mean(np.array(null)>=obs):.3f}")
print("\n--- OOS splits (s5 top vs rest)")
for name, m in [("KSE up", O.kse_up), ("KSE down", ~O.kse_up), ("<Rs10", O.price < 10), (">=Rs10", O.price >= 10)]:
    Y = O[m]; print(f"{name:9s} top: {summ(Y[Y.s5_top])}\n{'':9s} rest: {summ(Y[~Y.s5_top])}")
print("\n--- OOS top s5 concentration:", O[O.s5_top].sym.value_counts().head(5).to_dict())
print("lock sensitivity: events flagged differently by step schedule:", int((E.locked != E.locked_sched).sum()))
E.to_pickle(f"{S}/pasl_bt_events.pkl")
