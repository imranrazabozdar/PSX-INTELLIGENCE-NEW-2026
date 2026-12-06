"""Wyckoff 1.0 pattern mining per MINING_PLAN.md. Writes only into research/wyckoff_mining/."""
import sys, math, itertools, numpy as np, pandas as pd
sys.path.insert(0, "."); from analysis.psx_sectors import sector
PANEL, IDX, V3 = sys.argv[1:4]; O = "research/wyckoff_mining/"; DEVEND = pd.Timestamp("2025-06-30")
P = pd.read_pickle(PANEL); P["date"] = pd.to_datetime(P.date)
k = pd.read_csv(IDX); k = k[k.symbol == "KSE 100"]; kse = pd.Series(k.close.values, index=pd.to_datetime(k.date)).sort_index()
K = pd.DataFrame({"k": kse}); K["k_sma50"] = (kse / kse.rolling(50).mean() - 1) * 100; K["k_up"] = (kse.rolling(50).mean() > kse.rolling(200).mean()).astype(float)
K["k_ret20"] = (kse / kse.shift(20) - 1) * 100
for w in (5, 10, 20, 60, 120): K[f"kr{w}"] = (kse / kse.shift(w) - 1) * 100
# ---- vectorised daily features ----
fr = []
for s, g in P.groupby("symbol"):
    g = g.sort_values("date").reset_index(drop=True); c, v = g.close, g.volume
    tr = pd.concat([g.high - g.low, (g.high - c.shift()).abs(), (g.low - c.shift()).abs()], axis=1).max(axis=1); atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    f = pd.DataFrame({"symbol": s, "date": g.date, "i": g.i})
    for col in ["is_consolidating", "dry_supply_flag", "absorption_active", "obv_divergence", "bb_compression", "macd_confirmation"]: f[col] = g[col].astype(float)
    f["score"] = g.score
    for w in (5, 10, 20, 60): f[f"ready_last{w}"] = (g.tier >= 2).astype(int).rolling(w, min_periods=1).max()
    up = (c.diff() > 0); dn = (c.diff() < 0)
    for w in (10, 20, 60): f[f"updn_vol{w}"] = (v * up).rolling(w).sum() / (v * dn).rolling(w).sum().replace(0, np.nan)
    v60 = v.rolling(60).mean()
    for w in (5, 10, 20): f[f"vol{w}_vs60"] = v.rolling(w).mean() / v60
    f["bo_vol_x50"] = v / v.shift(1).rolling(50).mean(); f["close_pos"] = (c - g.low) / (g.high - g.low).replace(0, np.nan)
    f["gap_pct"] = (g.open / c.shift() - 1) * 100; f["day_ret"] = (c / c.shift() - 1) * 100
    for w in (5, 10, 20, 60, 120): f[f"ret{w}"] = (c / c.shift(w) - 1) * 100
    f["dist_hi120"] = (c / g.high.rolling(120).max() - 1) * 100; f["dist_hi250"] = (c / g.high.rolling(250, min_periods=120).max() - 1) * 100
    f["atr_vs20"] = atr / atr.shift(20); f["atr_vs60"] = atr / atr.shift(60)
    f["sector"] = sector(s); f["v50"] = g.v50
    fr.append(f)
F = pd.concat(fr, ignore_index=True).merge(K.drop(columns="k"), left_on="date", right_index=True, how="left")
for w in (5, 10, 20, 60, 120): F[f"rs_kse{w}"] = F[f"ret{w}"] - F[f"kr{w}"]
F.loc[F.sector == "OTHER", "sector"] = np.nan
for w in (20, 60):
    m = F.dropna(subset=["sector"]).groupby(["sector", "date"])[f"ret{w}"].transform("mean")
    F[f"rs_sector{w}"] = np.nan; F.loc[m.index, f"rs_sector{w}"] = F.loc[m.index, f"ret{w}"] - m
F["dow"] = F.date.dt.dayofweek; F["month"] = F.date.dt.month
F = F.drop(columns=[c for c in F.columns if c.startswith("kr")] + ["sector"])
F = F.set_index(["symbol", "i"])
G = {s: g.reset_index(drop=True) for s, g in P.groupby("symbol")}
def basefeat(g, t):
    """base features for the base ending t-1 (the one being broken)"""
    s = int(g.base_start_i[t - 1]) if t >= 1 else -1
    if s < 0: return {}
    c = g.close.values[s:t]; lo, top = c.min(), c.max(); n = len(c); x = np.arange(n)
    slope = np.polyfit(x, c / c.mean(), 1)[0] * 100
    lows = g.low.values[s:t]; spring = 0
    for j in range(n):
        if lows[j] < 0.98 * lo and (c[j:min(j + 6, n)] > lo).any(): spring = 1; break
    vv = g.volume.values[s:t]; h = n // 2
    pre = g.close.values[max(0, s - 60):s]
    return dict(base_len=n, base_depth=(top / lo - 1) * 100, base_slope=slope, tests_top=int((c >= .97 * top).sum()), tests_low=int((c <= 1.03 * lo).sum()),
                spring=spring, base_vol_trend=vv[h:].mean() / vv[:h].mean() if h and vv[:h].mean() > 0 else np.nan,
                prior_rally=(g.close[s] / pre.min() - 1) * 100 if len(pre) else np.nan, prior_decline=(lo / pre.max() - 1) * 100 if len(pre) else np.nan)
# ---- events ----
ev = []
for s, g in G.items():
    last = -1; c = g.close.values; n = len(g)
    for t in range(1, n):
        bs = g.base_start_i[t - 1]
        if bs < 0 or not g.v50[t] >= 1e5 or not c[t] > g.base_top[t - 1] or bs <= last: continue
        last = t; lo = g.base_low[t - 1]
        if t + 60 >= n: lab = "INCOMPLETE"
        else:
            lab = "NEUTRAL"; best = 0
            for j in range(t + 1, t + 61):
                if c[j] < lo: lab = "FAIL" if best < .15 else lab; break
                best = max(best, c[j] / c[t] - 1)
                if best >= .30: break
            if lab != "FAIL": lab = "BIG_WIN" if best >= .30 else "WIN" if best >= .15 else "NEUTRAL"
        ev.append(dict(symbol=s, i=int(g.i[t]), t=t, date=g.date[t], label=lab, **basefeat(g, t)))
E = pd.DataFrame(ev); E = E.join(F.drop(columns="date"), on=["symbol", "i"])
E["period"] = np.where(E.date <= DEVEND, "dev", "OOS"); E["good"] = E.label.isin(["BIG_WIN", "WIN"]).astype(float); E.loc[~E.label.isin(["BIG_WIN", "WIN", "FAIL"]), "good"] = np.nan
E.drop(columns=["i"]).to_csv(O + "events.csv", index=False)
rng = np.random.default_rng(42); evk = set(zip(E.symbol, E.i))
liq = F[F.v50 >= 1e5].reset_index(); liq = liq[[(a, b) not in evk for a, b in zip(liq.symbol, liq.i)]]
Rnd = liq.iloc[rng.choice(len(liq), 5 * len(E), replace=False)].copy(); Rnd["period"] = np.where(Rnd.date <= DEVEND, "dev", "OOS")
Rnd = Rnd.join(pd.DataFrame([basefeat(G[a], int(b)) for a, b in zip(Rnd.symbol, Rnd.i)], index=Rnd.index))
FEATS = [c for c in E.columns if c not in ("symbol", "i", "t", "date", "label", "period", "good", "v50")]
CAT = {"dow", "month"}; BOOL = {c for c in FEATS if set(E[c].dropna().unique()) <= {0, 1}}
dev = E[(E.period == "dev") & E.good.notna()]; oos = E[(E.period == "OOS") & E.good.notna()]
def ztest(a, n1, b, n2):
    if n1 == 0 or n2 == 0: return np.nan
    p = (a + b) / (n1 + n2); se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) if 0 < p < 1 else 0
    return (a / n1 - b / n2) / se if se else 0.0
def pz(z, two=True): return math.erfc(abs(z) / math.sqrt(2)) if two else 0.5 * math.erfc(z / math.sqrt(2))
CUTS = {}
for f in FEATS:
    if f in CAT or f in BOOL: continue
    q = dev[f].dropna()
    if q.nunique() >= 5: CUTS[f] = np.unique(np.quantile(q, [.2, .4, .6, .8]))
def bins(df, f):
    if f in CAT or f in BOOL: return df[f].map(lambda x: f"={int(x)}" if pd.notna(x) else None)
    if f not in CUTS: return pd.Series([None] * len(df), index=df.index)
    cu = CUTS[f]; lab = [f"<={cu[0]:.3g}"] + [f"({cu[i]:.3g},{cu[i+1]:.3g}]" for i in range(len(cu) - 1)] + [f">{cu[-1]:.3g}"]
    return df[f].map(lambda x: lab[int(np.searchsorted(cu, x, side="left"))] if pd.notna(x) else None)
def masks(df):
    return {(f,): bins(df, f) for f in FEATS}
def test(df, m):
    y = df.good.values; base = np.nanmean(y); n = int(m.sum()); a = y[m].sum(); nr = int((~m).sum()); b = y[~m].sum()
    z = ztest(a, n, b, nr); return dict(n=n, hit=a / n * 100 if n else np.nan, lift=(a / n) / base if n and base else np.nan, z=z, p=pz(z) if not np.isnan(z) else np.nan)
def mine(df):
    B = {f: bins(df, f) for f in FEATS}; rows = []
    for f in FEATS:
        for b in B[f].dropna().unique():
            m = (B[f] == b).values; r = test(df, m)
            if r["n"] >= 30: rows.append(dict(pattern=f"{f} {b}", feats=(f,), bins=(b,), **r))
    S = pd.DataFrame(rows)
    top = S.sort_values("p").drop_duplicates("feats").head(20)
    for (_, r1), (_, r2) in itertools.combinations(top.iterrows(), 2):
        m = ((B[r1.feats[0]] == r1.bins[0]) & (B[r2.feats[0]] == r2.bins[0])).values; r = test(df, m)
        if r["n"] >= 30: rows.append(dict(pattern=f"{r1.pattern} & {r2.pattern}", feats=r1.feats + r2.feats, bins=r1.bins + r2.bins, **r))
    S = pd.DataFrame(rows); p = S.p.values; o = np.argsort(p); q = np.empty(len(p)); prev = 1
    for rank in range(len(p) - 1, -1, -1): prev = min(prev, p[o[rank]] * len(p) / (rank + 1)); q[o[rank]] = prev
    S["p_BH"] = q; return S
def apply(df, feats, bns):
    m = np.ones(len(df), bool)
    for f, b in zip(feats, bns): m &= (bins(df, f) == b).values
    return m
S = mine(dev); kept = S[S.p_BH < .10].copy()
# events vs random frequency (descriptive)
rd = Rnd[Rnd.period == "dev"]; evd = E[E.period == "dev"]
kept["freq_events"] = [apply(evd, r.feats, r.bins).mean() * 100 for r in kept.itertuples()]
kept["freq_random"] = [apply(rd, r.feats, r.bins).mean() * 100 for r in kept.itertuples()]
kept["lift_vs_random"] = kept.freq_events / kept.freq_random.replace(0, np.nan)
oo = []
for r in kept.itertuples():
    m = apply(oos, r.feats, r.bins); y = oos.good.values; n = int(m.sum()); a = y[m].sum(); b = y[~m].sum(); nr = int((~m).sum())
    z = ztest(a, n, b, nr); lift = (a / n) / np.nanmean(y) if n else np.nan
    pone = pz(z if r.lift > 1 else -z, two=False) if n else np.nan
    oo.append(dict(oos_n=n, oos_hit=a / n * 100 if n else np.nan, oos_lift=lift, oos_p=pone,
                   survives=bool(n >= 15 and ((lift > 1) == (r.lift > 1)) and pone < .05)))
kept = pd.concat([kept.reset_index(drop=True), pd.DataFrame(oo)], axis=1)
S.drop(columns=["feats", "bins"]).to_csv(O + "dev_all_tests.csv", index=False); kept.drop(columns=["feats", "bins"]).to_csv(O + "kept_and_oos.csv", index=False)
# placebo
pl = []
for k_ in range(20):
    d2 = dev.copy(); d2["good"] = np.random.default_rng(42 + k_).permutation(d2.good.values); pl.append(int((mine(d2).p_BH < .10).sum()))
# logistic model
NUM = [f for f in FEATS if f not in CAT]
def prep(df, mu=None, sd=None, med=None):
    X = df[NUM].astype(float)
    if med is None: med = X.median()
    X = X.fillna(med).fillna(0)
    if mu is None: mu, sd = X.mean(), X.std().replace(0, 1)
    return ((X - mu) / sd).values, mu, sd, med
Xd, mu, sd, med = prep(dev); yd = dev.good.values; Xo, *_ = prep(oos, mu, sd, med); yo = oos.good.values
w = np.zeros(Xd.shape[1]); b0 = 0.0
for it in range(3000):
    pr = 1 / (1 + np.exp(-(Xd @ w + b0))); gw = Xd.T @ (pr - yd) / len(yd) + 1.0 * w / len(yd); gb = (pr - yd).mean(); w -= .1 * gw; b0 -= .1 * gb
def auc(y, s):
    r = pd.Series(s).rank().values; n1 = y.sum(); n0 = len(y) - n1; return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
so = Xo @ w + b0; A_oos = auc(yo, so); A_dev = auc(yd, Xd @ w + b0)
rs = np.random.default_rng(42); nulls = np.array([auc(rs.permutation(yo), so) for _ in range(1000)]); p_auc = (nulls >= A_oos).mean()
coef = pd.Series(w, index=NUM).sort_values(key=abs, ascending=False)
# V3 comparison
V = pd.read_csv(V3); V["signal_date"] = pd.to_datetime(V.signal_date); V = V[~V.incomplete.astype(bool)]
gi = {s: dict(zip(g.date, g.i)) for s, g in P.groupby("symbol")}
V["i"] = [gi[s].get(d) for s, d in zip(V.symbol, V.signal_date)]
V = V.join(F, on=["symbol", "i"], rsuffix="_f")
bf = pd.DataFrame([basefeat(G[s], int(t)) for s, t in zip(V.symbol, V.t)], index=V.index); V = V.join(bf, rsuffix="_b")
V["period"] = np.where(V.signal_date <= DEVEND, "dev", "OOS")
surv = kept[kept.survives].sort_values("oos_p")
VC = []
for per in ("dev", "OOS"):
    x = V[V.period == per]; VC.append(dict(pattern="V3 (all)", period=per, trades=len(x), win=(x.result_R > 0).mean() * 100, avgR=x.result_R.mean()))
    for r in surv.itertuples():
        m = apply(x, r.feats, r.bins); y = x[m]
        VC.append(dict(pattern="V3 + " + r.pattern, period=per, trades=len(y), win=(y.result_R > 0).mean() * 100 if len(y) else np.nan, avgR=y.result_R.mean() if len(y) else np.nan))
VC = pd.DataFrame(VC)
# examples
EX = []
for r in surv.head(3).itertuples():
    m = apply(E[E.good.notna()], r.feats, r.bins); x = E[E.good.notna()][m]
    g_, f_ = x[x.good == 1], x[x.good == 0]
    pk = pd.concat([g_.sample(min(5, len(g_)), random_state=42), f_.sample(min(5 + max(0, 5 - len(g_)), len(f_)), random_state=42)])
    for e in pk.itertuples(): EX.append(dict(pattern=r.pattern, symbol=e.symbol, event_date=e.date.date(), period=e.period, label=e.label))
EX = pd.DataFrame(EX); EX.to_csv(O + "top3_examples.csv", index=False); VC.to_csv(O + "v3_comparison.csv", index=False)
def md(df, fl=2):
    h = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns)
    return h + "\n" + "\n".join("| " + " | ".join(f"{v:.{fl}f}" if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |" for r in df.itertuples(index=False))
L = ["# Wyckoff 1.0 pattern mining: results", "", "Plan: MINING_PLAN.md (frozen before running).", "",
     "Events: " + ", ".join(f"{p}: " + str(E[E.period == p].label.value_counts().to_dict()) for p in ("dev", "OOS")),
     f"Development hit rate (Good / (Good+FAIL)): {dev.good.mean()*100:.1f}% of {len(dev)}; OOS: {oos.good.mean()*100:.1f}% of {len(oos)}.",
     f"Random control days: {len(Rnd)}.", "",
     f"## Mining: {len(S)} tests (single bins + pairs), {len(kept)} kept after BH (FDR 10%), {int(kept.survives.sum())} survive out of sample", "",
     md(kept.sort_values("p")[["pattern", "n", "hit", "lift", "p", "p_BH", "lift_vs_random", "oos_n", "oos_hit", "oos_lift", "oos_p", "survives"]].head(40)), "",
     "Top 15 development tests before BH (for context):", "", md(S.sort_values("p").head(15)[["pattern", "n", "hit", "lift", "p", "p_BH"]]), "",
     f"## Placebo (labels shuffled, 20 runs): kept counts {pl} (mean {np.mean(pl):.2f})", "",
     f"## Logistic regression: AUC dev {A_dev:.3f}, OOS {A_oos:.3f}; p vs shuffled labels {p_auc:.3f} (null 95th pct {np.quantile(nulls,.95):.3f})", "",
     "Largest coefficients (standardised): " + ", ".join(f"{k} {v:+.2f}" for k, v in coef.head(12).items()), "",
     "## V3 vs V3 + surviving pattern", "", md(VC) if len(VC) else "none", "",
     "## Top-3 surviving patterns: example events", "", md(EX) if len(EX) else "No pattern survived; no examples."]
open(O + "RESULTS.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
