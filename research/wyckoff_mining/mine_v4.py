"""Wyckoff 1.0 pattern mining v3 (MINING_PLAN_v3.md; v2 features, new labels). Writes only *_v3 files into research/wyckoff_mining/."""
import sys, math, itertools, numpy as np, pandas as pd
sys.path.insert(0, "."); from analysis.psx_sectors import sector
PANEL, IDX, V3 = sys.argv[1:4]; O = "research/wyckoff_mining/"; DEVEND = pd.Timestamp("2025-06-30")
W = [10, 20, 40, 60, 90, 120, 250]
P = pd.read_pickle(PANEL); P["date"] = pd.to_datetime(P.date)
k = pd.read_csv(IDX); k = k[k.symbol == "KSE 100"]; kse = pd.Series(k.close.values, index=pd.to_datetime(k.date)).sort_index()
# panel-level: breadth and sector mean returns
P["above50"] = (P.close > P.sma50).astype(float); liqm = P.v50 >= 1e5
breadth = P[liqm].groupby("date").above50.mean() * 100
P["sector"] = P.symbol.map(sector)
for w in W: P[f"r{w}"] = P.groupby("symbol").close.transform(lambda s: s / s.shift(w) - 1) * 100
SECM = {w: P[P.sector != "OTHER"].groupby(["sector", "date"])[f"r{w}"].mean() for w in W}
G = {}
for s, g in P.groupby("symbol"):
    g = g.sort_values("date").reset_index(drop=True); c = g.close
    tr = pd.concat([g.high - g.low, (g.high - c.shift()).abs(), (g.low - c.shift()).abs()], axis=1).max(axis=1)
    g["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean(); g["sma20"] = c.rolling(20).mean(); g["sma200"] = c.rolling(200).mean()
    sd = c.rolling(20).std(ddof=0); g["bbw"] = 4 * sd / g.sma20; g["v20"] = g.volume.rolling(20).mean()
    h, l = g.high.values, g.low.values; n = len(g)
    ph = [j for j in range(5, n - 5) if h[j] == h[j - 5:j + 6].max()]; pl = [j for j in range(5, n - 5) if l[j] == l[j - 5:j + 6].min()]
    g.attrs = dict(ph=np.array(ph, int), pl=np.array(pl, int)); g["kse"] = kse.reindex(g.date).values
    G[s] = g
def clusters(prices, idxs):
    """greedy +-2% clusters -> list of (level, touches, first_idx)"""
    if len(prices) == 0: return []
    o = np.argsort(prices); out = []; cur = [o[0]]
    for a in o[1:]:
        if prices[a] <= prices[cur[0]] * 1.04: cur.append(a)
        else: out.append(cur); cur = [a]
    out.append(cur)
    return [(float(np.mean(prices[cl])), len(cl), int(min(idxs[cl]))) for cl in out]
AFTER = {"vol_after3_x50"}
def feats(s, t):
    g = G[s]; o, h, l, c, v = (g[x].values for x in ("open", "high", "low", "close", "volume")); n = len(g); d = g.date[t]
    F = {}; atr = g.atr.values
    ph, pl = g.attrs["ph"], g.attrs["pl"]; phk = ph[ph + 5 <= t]; plk = pl[pl + 5 <= t]
    # ---- a) time
    best = None
    for w in W:
        if t - w + 1 < 0: continue
        cw = c[t - w + 1:t + 1]; rg = cw.max() / cw.min() - 1; F[f"range_tight[{w}]"] = rg * 100
        mid = (cw.max() + cw.min()) / 2; F[f"upper_half_share[{w}]"] = (cw > mid).mean() * 100
        sc = rg / math.sqrt(w); best = (sc, w) if best is None or sc < best[0] else best
    F["tightest_window"] = best[1] if best else np.nan
    lo250 = max(0, t - 249); F["days_since_250d_high"] = t - (lo250 + int(np.argmax(h[lo250:t + 1]))); F["days_since_250d_low"] = t - (lo250 + int(np.argmin(l[lo250:t + 1])))
    F["days_since_swing_high"] = t - phk[-1] if len(phk) else np.nan; F["days_since_swing_low"] = t - plk[-1] if len(plk) else np.nan
    F["dow"] = d.dayofweek; F["month"] = d.month
    qe = [pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0) for y in (d.year - 1, d.year, d.year + 1) for m in (3, 6, 9, 12)]
    F["days_to_qend"] = min((d - q).days for q in qe if True) if False else sorted(((d - q).days for q in qe), key=abs)[0]
    # base
    bs = int(g.base_start_i[t - 1]); hasb = bs >= 0
    btop = g.base_top[t - 1] if hasb else np.nan; blow = g.base_low[t - 1] if hasb else np.nan
    if hasb: F["base_len"] = t - bs
    # ---- b) S/R
    for w in W:
        a = t - w + 1
        if a < 0: continue
        hp = phk[phk >= a]; lp = plk[plk >= a]
        CH = clusters(h[hp], hp) if len(hp) else []; CL = clusters(l[lp], lp) if len(lp) else []
        if hasb:
            br = [x for x in CH if 0.98 * btop <= x[0] <= c[t]]
            tch = max((x[1] for x in br), default=0); F[f"bo_touches[{w}]"] = tch
            F[f"bo_touch_cat[{w}]"] = 1 if tch <= 1 else min(tch, 4)
            F[f"bo_level_age[{w}]"] = t - min(x[2] for x in br) if br else np.nan
        up = [x[0] for x in CH if x[0] > c[t]]; F[f"room_to_run[{w}]"] = (min(up) / c[t] - 1) * 100 if up else 100.0
        dn = [x[0] for x in CL if x[0] < c[t]]; F[f"support_below[{w}]"] = (1 - max(dn) / c[t]) * 100 if dn else np.nan
        rr = 0
        for lvl, _, fi in CH:
            if (c[fi:t + 1] > lvl * 1.02).any(): rr += int(np.sum((np.abs(l[lp] / lvl - 1) <= .02) & (lp > fi)))
        F[f"role_reversal[{w}]"] = rr
        cw, vw = c[a:t + 1], v[a:t + 1]; F[f"overhead_supply[{w}]"] = vw[cw > c[t]].sum() / vw.sum() * 100 if vw.sum() else np.nan
    for step in (5, 10, 50, 100): F[f"round_cross_{step}"] = int(math.floor(c[t] / step) > math.floor(c[t - 1] / step))
    # ---- c) volume
    v50 = g.v50.values; v250 = pd.Series(v[max(0, t - 249):t + 1]).mean()
    for w in W:
        a = t - w + 1
        if a < 0: continue
        if w < 250: F[f"vol_mean_vs250[{w}]"] = v[a:t + 1].mean() / v250 if v250 else np.nan
        dc = np.diff(c[a - 1:t + 1]) if a >= 1 else np.diff(c[a:t + 1]); vv = v[a:t + 1][-len(dc):]
        dnv = vv[dc < 0].sum(); F[f"updn_vol[{w}]"] = vv[dc > 0].sum() / dnv if dnv else np.nan
    if hasb:
        bc, bv, bh, bl = c[bs:t], v[bs:t], h[bs:t], l[bs:t]
        m10 = pd.Series(bv).rolling(10).mean().min(); v120 = v[max(0, t - 120):t].mean()
        F["base_dryup_vs50"] = m10 / v50[t - 1] if v50[t - 1] else np.nan; F["base_dryup_vs120"] = m10 / v120 if v120 else np.nan
        dc = np.diff(c[bs - 1:t]) if bs >= 1 else np.diff(bc); vv = bv[-len(dc):]; dnv = vv[dc < 0].sum()
        F["base_updn_vol"] = vv[dc > 0].sum() / dnv if dnv else np.nan
        rngb = btop - blow if btop > blow else np.nan
        F["maxvol_day_pos"] = (bc[int(np.argmax(bv))] - blow) / rngb
        bins = np.clip(((bc - blow) / rngb * 10).astype(int), 0, 9) if rngb == rngb else None
        if bins is not None:
            prof = np.bincount(bins, weights=bv, minlength=10); F["hvn_pos"] = (int(np.argmax(prof)) + .5) / 10; F["vol_top20pct_share"] = prof[8:].sum() / prof.sum() * 100
        tp = (h[bs:t + 1] + l[bs:t + 1] + c[bs:t + 1]) / 3; av = np.cumsum(tp * v[bs:t + 1]) / np.cumsum(v[bs:t + 1])
        F["avwap_dist"] = (c[t] / av[-1] - 1) * 100; F["share_above_avwap"] = (c[bs:t] > av[:-1]).mean() * 100
        # ---- d) highs/lows in base
        bpl = plk[(plk >= bs) & (plk < t)]; bph = phk[(phk >= bs) & (phk < t)]
        hl = int(np.sum(np.diff(l[bpl]) > 0)) if len(bpl) > 1 else 0; lh = int(np.sum(np.diff(h[bph]) < 0)) if len(bph) > 1 else 0
        F["higher_lows"] = hl; F["lower_highs"] = lh; F["triangle"] = int(hl >= 2 and lh >= 2)
        F["pivot_low_slope"] = np.polyfit(bpl, l[bpl] / l[bpl].mean(), 1)[0] * 100 if len(bpl) > 1 else np.nan
        for kk in (1, 3, 5):
            sp = 0
            for j in range(bs, t):
                if l[j] < .98 * blow and (c[j:min(j + kk + 1, t)] > blow).any(): sp = 1; break
            F[f"spring_{kk}d"] = sp
    for w in W:
        a = t - w + 1
        if a < 1: continue
        cnt = 0
        for j in range(a, t + 1):
            if (h[j] - l[j]) > 1.5 * atr[j] and c[j] < c[j - 1] and v[j] > 2 * g.v20.values[j - 1] and (c[j + 1:min(j + 6, t + 1)] > o[j]).any(): cnt += 1
        F[f"shakeouts[{w}]"] = cnt
    F["new_250d_close_high"] = int(c[t] >= c[max(0, t - 249):t + 1].max()); F["dist_ath"] = (c[t] / h[:t + 1].max() - 1) * 100
    F["close_pos"] = (c[t] - l[t]) / (h[t] - l[t]) if h[t] > l[t] else np.nan; F["gap_pct"] = (o[t] / c[t - 1] - 1) * 100
    F["body_atr"] = abs(c[t] - o[t]) / atr[t] if atr[t] else np.nan
    F["bo_vol_x20"] = v[t] / g.v20.values[t - 1]; F["bo_vol_x50"] = v[t] / g.vavg50_prev.values[t]
    F["vol_after3_x50"] = v[t + 1:t + 4].mean() / g.vavg50_prev.values[t] if t + 3 < n else np.nan
    # ---- e) trend/context
    if hasb:
        pre = c[max(0, bs - 60):bs]
        if len(pre): F["prior_rally"] = (c[bs] / pre.min() - 1) * 100; F["prior_decline"] = (blow / pre.max() - 1) * 100
    for nm in ("sma20", "sma50", "sma200"):
        x = g[nm].values; F[f"slope_{nm}"] = (x[t] / x[t - 10] - 1) * 100 if t >= 10 and x[t - 10] == x[t - 10] else np.nan
    ks = g.kse.values; sec = sector(s); bbw = g.bbw.values
    for w in W:
        if t - w < 0: continue
        F[f"atr_contraction[{w}]"] = atr[t] / atr[t - w] if atr[t - w] else np.nan; F[f"bb_contraction[{w}]"] = bbw[t] / bbw[t - w] if bbw[t - w] else np.nan
        r = (c[t] / c[t - w] - 1) * 100; kr = (ks[t] / ks[t - w] - 1) * 100 if ks[t - w] == ks[t - w] else np.nan
        F[f"rs_kse[{w}]"] = r - kr; F[f"kse_ret[{w}]"] = kr
        if sec != "OTHER": F[f"rs_sector[{w}]"] = r - SECM[w].get((sec, d), np.nan)
        F[f"ready_last[{w}]"] = int((g.tier.values[t - w + 1:t + 1] >= 2).any())
    kk = kse[:d]; F["kse_vs_sma50"] = (kk.iloc[-1] / kk.iloc[-50:].mean() - 1) * 100 if len(kk) >= 50 else np.nan
    F["kse_sma50_gt_200"] = int(kk.iloc[-50:].mean() > kk.iloc[-200:].mean()) if len(kk) >= 200 else np.nan
    F["breadth_above50"] = breadth.get(d, np.nan)
    for col in ["is_consolidating", "dry_supply_flag", "absorption_active", "obv_divergence", "bb_compression", "macd_confirmation", "score"]:
        F[col] = float(g[col][t]) if g[col][t] == g[col][t] else np.nan
    return F
# ---- events (v1 list) and random control (same construction as v1)
E = pd.read_csv(O + "events.csv", parse_dates=["date"])[["symbol", "t", "date", "label", "period"]]
def relabel(s, t):
    g = G[s]; n = len(g); c = g.close.values
    if t + 60 >= n: return "INCOMPLETE"
    e = g.open.values[t + 1]; top = g.base_top.values[t - 1]
    for j in range(t + 1, t + 61):
        if j <= t + 20 and (c[j] < .95 * top or c[j] <= .90 * e): return "FAIL"
        if c[j] >= 1.20 * e: return "WIN"
    return "NEUTRAL"
E["label"] = [relabel(s, int(t)) for s, t in zip(E.symbol, E.t)]
E["good"] = E.label.map({"WIN": 1.0, "FAIL": 0.0})
rng = np.random.default_rng(42); evk = set(zip(E.symbol, E.t))
pool = [(s, t) for s, g in G.items() for t in np.where((g.v50.values >= 1e5))[0] if t >= 60 and (s, t) not in evk]
R = pd.DataFrame([pool[j] for j in rng.choice(len(pool), 5 * len(E), replace=False)], columns=["symbol", "t"])
R["date"] = [G[s].date[t] for s, t in zip(R.symbol, R.t)]; R["period"] = np.where(R.date <= DEVEND, "dev", "OOS")
E = E.join(pd.DataFrame([feats(s, int(t)) for s, t in zip(E.symbol, E.t)], index=E.index))
R = R.join(pd.DataFrame([feats(s, int(t)) for s, t in zip(R.symbol, R.t)], index=R.index))
E.to_csv(O + "events_v4.csv", index=False)
FEATS = [c for c in E.columns if c not in ("symbol", "t", "date", "label", "period", "good")]
fam = lambda f: f.split("[")[0]; win = lambda f: int(f.split("[")[1][:-1]) if "[" in f else None
CAT = {"dow", "month", "tightest_window"} | {f for f in FEATS if f.startswith("bo_touch_cat")}
dev = E[(E.period == "dev") & E.good.notna()].reset_index(drop=True); oos = E[(E.period == "OOS") & E.good.notna()].reset_index(drop=True)
BOOL = {f for f in FEATS if set(dev[f].dropna().unique()) <= {0, 1}}
CUTS = {f: np.unique(np.quantile(dev[f].dropna(), [.2, .4, .6, .8])) for f in FEATS if f not in CAT | BOOL and dev[f].nunique() >= 5}
def binof(df, f):
    if f in CAT or f in BOOL: return df[f].map(lambda x: f"={x:g}" if pd.notna(x) else None)
    if f not in CUTS: return pd.Series([None] * len(df), index=df.index)
    cu = CUTS[f]; lab = [f"<={cu[0]:.3g}"] + [f"({cu[i]:.3g},{cu[i+1]:.3g}]" for i in range(len(cu) - 1)] + [f">{cu[-1]:.3g}"]
    return df[f].map(lambda x: lab[int(np.searchsorted(cu, x, side="left"))] if pd.notna(x) else None)
def z2(a, n1, b, n2):
    if n1 == 0 or n2 == 0: return 0.0
    p = (a + b) / (n1 + n2); se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) if 0 < p < 1 else 0; return (a / n1 - b / n2) / se if se else 0.0
pz = lambda z: math.erfc(abs(z) / math.sqrt(2))
def apply(df, feats_, bins_):
    m = np.ones(len(df), bool)
    for f, b in zip(feats_, bins_): m &= (binof(df, f) == b).values
    return m
DB = {f: binof(dev, f) for f in FEATS}
def mine(y):
    rows = []; base = np.nanmean(y)
    for f in FEATS:
        B = DB[f]
        for b in B.dropna().unique():
            m = (B == b).values; n = int(m.sum())
            if n < 30: continue
            a = y[m].sum(); z = z2(a, n, y[~m].sum(), int((~m).sum()))
            rows.append(dict(feature=f, family=fam(f), window=win(f), bin=b, n=n, hit=a / n * 100, lift=(a / n) / base, p=pz(z)))
    S = pd.DataFrame(rows)
    bestw = S.sort_values("p").drop_duplicates("family")[["family", "feature"]]
    chosen = set(bestw.feature)
    top = S[S.feature.isin(chosen)].sort_values("p").drop_duplicates("feature").head(20)
    pr = []
    for (_, r1), (_, r2) in itertools.combinations(top.iterrows(), 2):
        m = ((DB[r1.feature] == r1.bin) & (DB[r2.feature] == r2.bin)).values; n = int(m.sum())
        if n < 30: continue
        a = y[m].sum(); z = z2(a, n, y[~m].sum(), int((~m).sum()))
        pr.append(dict(feature=r1.feature + " & " + r2.feature, family="PAIR", window=None, bin=r1.bin + " & " + r2.bin, n=n, hit=a / n * 100, lift=(a / n) / base, p=pz(z),
                       pf=(r1.feature, r2.feature), pb=(r1.bin, r2.bin)))
    S = pd.concat([S, pd.DataFrame(pr)], ignore_index=True)
    p = S.p.values; o = np.argsort(p); q = np.empty(len(p)); prev = 1
    for rank in range(len(p) - 1, -1, -1): prev = min(prev, p[o[rank]] * len(p) / (rank + 1)); q[o[rank]] = prev
    S["p_BH"] = q; S["chosen"] = S.feature.isin(chosen) | (S.family == "PAIR")
    return S, bestw
y = dev.good.values; S, bestw = mine(y)
K = S[S.chosen & (S.p_BH < .10)].copy()
yo = oos.good.values; out = []
for r in K.itertuples():
    fs, bs = (r.pf, r.pb) if r.family == "PAIR" else ((r.feature,), (r.bin,))
    m = apply(oos, fs, bs); n = int(m.sum()); a = yo[m].sum(); z = z2(a, n, yo[~m].sum(), int((~m).sum()))
    lift = (a / n) / np.nanmean(yo) if n else np.nan; pone = 0.5 * math.erfc((z if r.lift > 1 else -z) / math.sqrt(2)) if n else np.nan
    rf = R[R.period == "dev"]; ed = E[E.period == "dev"]
    out.append(dict(oos_n=n, oos_hit=a / n * 100 if n else np.nan, oos_lift=lift, oos_p=pone, lift_vs_random=apply(ed, fs, bs).mean() / max(apply(rf, fs, bs).mean(), 1e-9),
                    after_event=any(f in AFTER for f in fs), survives=bool(n >= 15 and (lift > 1) == (r.lift > 1) and pone < .05)))
K = pd.concat([K.reset_index(drop=True), pd.DataFrame(out)], axis=1)
S.drop(columns=[c for c in ("pf", "pb") if c in S]).to_csv(O + "dev_all_tests_v4.csv", index=False)
K.drop(columns=[c for c in ("pf", "pb") if c in K]).to_csv(O + "kept_and_oos_v4.csv", index=False)
bw = S[S.feature.isin(bestw.feature)].sort_values("p").drop_duplicates("family")[["family", "feature", "bin", "n", "lift", "p", "p_BH"]]
pl = []
for k_ in range(20):
    S2, _ = mine(np.random.default_rng(42 + k_).permutation(y)); pl.append(int((S2.chosen & (S2.p_BH < .10)).sum()))
dev["month_"] = dev.date.dt.to_period("M"); months = dev.month_.unique(); blk = []
for k_ in range(20):
    rb = np.random.default_rng(42 + k_); y2 = np.empty(len(dev))
    for m in months:
        idx = np.where(dev.month_.values == m)[0]; src = dev.good.values[dev.month_.values == rb.choice(months)]
        y2[idx] = rb.choice(src, len(idx), replace=True)
    S3, _ = mine(y2); blk.append(int((S3.chosen & (S3.p_BH < .10)).sum()))
REG = []
for per, df in (("dev", dev), ("OOS", oos)):
    for rg, val in (("UP", 1), ("DOWN", 0)):
        x = df[df.kse_sma50_gt_200 == val]; REG.append(dict(period=per, regime=rg, decided=len(x), win_share=x.good.mean() * 100 if len(x) else np.nan))
REG = pd.DataFrame(REG)
KR = []
for r in K.itertuples():
    fs, bs = (r.pf, r.pb) if r.family == "PAIR" else ((r.feature,), (r.bin,))
    row = dict(pattern=f"{r.feature} {r.bin}")
    for per, df in (("dev", dev), ("OOS", oos)):
        for rg, val in (("UP", 1), ("DOWN", 0)):
            x = df[df.kse_sma50_gt_200 == val].reset_index(drop=True); m = apply(x, fs, bs); yy = x.good.values
            row[f"{per}_{rg}_n"] = int(m.sum()); row[f"{per}_{rg}_lift"] = (yy[m].mean() / yy.mean()) if m.sum() and yy.mean() else np.nan
    KR.append(row)
KR = pd.DataFrame(KR); KR.to_csv(O + "kept_by_regime_v4.csv", index=False)
# model on best windows (point-in-time only)
NUM = [f for f in bestw.feature if f not in CAT and f not in AFTER]
X = dev[NUM].astype(float); med = X.median(); X = X.fillna(med).fillna(0); mu, sd = X.mean(), X.std().replace(0, 1); Xd = ((X - mu) / sd).values
Xo = ((oos[NUM].astype(float).fillna(med).fillna(0) - mu) / sd).values
w_ = np.zeros(len(NUM)); b0 = 0.0
for it in range(3000):
    pr_ = 1 / (1 + np.exp(-(Xd @ w_ + b0))); w_ -= .1 * (Xd.T @ (pr_ - y) / len(y) + w_ / len(y)); b0 -= .1 * (pr_ - y).mean()
def auc(yy, s):
    r = pd.Series(s).rank().values; n1 = yy.sum(); n0 = len(yy) - n1; return (r[yy == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
so = Xo @ w_ + b0; Ao, Ad = auc(yo, so), auc(y, Xd @ w_ + b0); rs = np.random.default_rng(42); nul = np.array([auc(rs.permutation(yo), so) for _ in range(1000)])
AR = []
for rg, val in (("UP", 1), ("DOWN", 0)):
    m = (oos.kse_sma50_gt_200 == val).values
    AR.append(f"{rg}: OOS AUC {auc(yo[m], so[m]):.3f} (n={int(m.sum())})" if m.sum() > 5 and 0 < yo[m].sum() < m.sum() else f"{rg}: n/a")
coef = pd.Series(w_, index=NUM).sort_values(key=abs, ascending=False)
# V3 comparison + examples for surviving point-in-time patterns
V = pd.read_csv(V3); V["signal_date"] = pd.to_datetime(V.signal_date); V = V[~V.incomplete.astype(bool)].reset_index(drop=True)
V = V.join(pd.DataFrame([feats(s, int(t)) for s, t in zip(V.symbol, V.t)]), rsuffix="_f"); V["period"] = np.where(V.signal_date <= DEVEND, "dev", "OOS")
surv = K[K.survives & ~K.after_event].sort_values("oos_p"); VC = []; EX = []
for per in ("dev", "OOS"):
    x = V[V.period == per]; VC.append(dict(pattern="V3 (all)", period=per, trades=len(x), win=(x.result_R > 0).mean() * 100, avgR=x.result_R.mean()))
    for rg, val in (("UP", 1), ("DOWN", 0)):
        xr = x[x.kse_sma50_gt_200 == val]; VC.append(dict(pattern=f"V3 regime {rg}", period=per, trades=len(xr), win=(xr.result_R > 0).mean() * 100 if len(xr) else np.nan, avgR=xr.result_R.mean() if len(xr) else np.nan))
    for r in surv.itertuples():
        fs, bs = (r.pf, r.pb) if r.family == "PAIR" else ((r.feature,), (r.bin,)); yv = x[apply(x, fs, bs)]
        VC.append(dict(pattern=f"V3 + {r.feature} {r.bin}", period=per, trades=len(yv), win=(yv.result_R > 0).mean() * 100 if len(yv) else np.nan, avgR=yv.result_R.mean() if len(yv) else np.nan))
        for rg, val in (("UP", 1), ("DOWN", 0)):
            yr = yv[yv.kse_sma50_gt_200 == val]; VC.append(dict(pattern=f"V3 + {r.feature} {r.bin} | {rg}", period=per, trades=len(yr), win=(yr.result_R > 0).mean() * 100 if len(yr) else np.nan, avgR=yr.result_R.mean() if len(yr) else np.nan))
EA = E[E.good.notna()].reset_index(drop=True)
for r in surv.head(3).itertuples():
    fs, bs = (r.pf, r.pb) if r.family == "PAIR" else ((r.feature,), (r.bin,)); x = EA[apply(EA, fs, bs)]
    gg, ff = x[x.good == 1], x[x.good == 0]
    pk = pd.concat([gg.sample(min(5 + max(0, 5 - len(ff)), len(gg)), random_state=42), ff.sample(min(5, len(ff)), random_state=42)])
    for e in pk.itertuples(): EX.append(dict(pattern=f"{r.feature} {r.bin}", symbol=e.symbol, event_date=e.date.date(), period=e.period, label=e.label))
VC, EX = pd.DataFrame(VC), pd.DataFrame(EX); VC.to_csv(O + "v3_comparison_v4.csv", index=False); EX.to_csv(O + "top3_examples_v4.csv", index=False)
def md(df, fl=2):
    return "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n" + "\n".join("| " + " | ".join(f"{v:.{fl}f}" if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |" for r in df.itertuples(index=False))
NS = int((K.survives & ~K.after_event).sum()) if len(K) else 0
L = ["# Wyckoff 1.0 pattern mining v4: results", "", "Plan: MINING_PLAN_v4.md (frozen before running): v2 features, new labels (FAIL: close < 95% of breakout level or <= -10% from entry within 20 sessions; WIN: +20% from entry first).", "",
     ("## CONCLUSION: no point-in-time pattern survives out of sample. Nothing found improves on the current rules; the work stops here." if NS == 0 else f"## {NS} point-in-time pattern(s) survive out of sample (see below)."), "",
     "Labels: " + ", ".join(f"{p}: " + str(E[E.period == p].label.value_counts().to_dict()) for p in ("dev", "OOS")), "", "## Win share by regime (decided events)", "", md(REG), "",
     f"Features: {len(FEATS)} (incl. every window), {bestw.shape[0]} families. Development decided events {len(dev)}, OOS {len(oos)}.",
     f"Tests run (all windows + pairs): {len(S)}; kept after BH at the chosen windows: {len(K)}; survive OOS: {int(K.survives.sum())} "
     f"(of which point-in-time: {int((K.survives & ~K.after_event).sum())}).", "",
     "## Best window per family (development)", "", md(bw.head(60)), "",
     "## Kept patterns and out-of-sample check", "", md(K.sort_values("p")[["feature", "bin", "n", "hit", "lift", "p_BH", "lift_vs_random", "oos_n", "oos_hit", "oos_lift", "oos_p", "after_event", "survives"]]) if len(K) else "none", "",
     f"## Placebo: plain label shuffles (20): kept {pl} (mean {np.mean(pl):.2f}); monthly block bootstrap (20): kept {blk} (mean {np.mean(blk):.2f})", "",
     "## Kept patterns by regime (lift within each regime)", "", md(KR) if len(KR) else "none", "",
     f"## Logistic regression (best windows, point-in-time features, {len(NUM)}): AUC dev {Ad:.3f}, OOS {Ao:.3f}; p vs shuffled {(nul >= Ao).mean():.3f}; by regime: " + "; ".join(AR), "",
     "Largest coefficients: " + ", ".join(f"{a} {b:+.2f}" for a, b in coef.head(12).items()), "",
     "## V3 vs V3 + surviving point-in-time pattern", "", md(VC), "", "## Examples (top 3 surviving point-in-time patterns)", "", md(EX) if len(EX) else "none"]
UH = []
for per, df in (("dev", dev), ("OOS", oos)):
    for rg, sel in (("all", None), ("UP", 1), ("DOWN", 0)):
        x = df if sel is None else df[df.kse_sma50_gt_200 == sel]; x = x.reset_index(drop=True)
        m = (x["upper_half_share[250]"] > 44.8).values; yy = x.good.values; n = int(m.sum())
        z = z2(yy[m].sum(), n, yy[~m].sum(), int((~m).sum())) if n else 0
        UH.append(dict(period=per, regime=rg, n=n, win_share=yy[m].mean() * 100 if n else np.nan, rest_win_share=yy[~m].mean() * 100 if (~m).sum() else np.nan,
                       lift=yy[m].mean() / yy.mean() if n and yy.mean() else np.nan, p_one_sided=0.5 * math.erfc(z / math.sqrt(2))))
UH = pd.DataFrame(UH)
L += ["", "## Watch candidate: upper-half share > 45% over 250 days, under the new labels", "", md(UH, 3)]
open(O + "RESULTS_v4.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
