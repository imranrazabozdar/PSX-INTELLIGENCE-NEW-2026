"""Rotation study: do lesser-known (small) PSX stocks lead on KSE-100 down days, and well-known large caps in Bull markets?
Is there a tradable version? Full SCS universe (591 symbols listed; delisted names missing -> survivorship caveat).

Point-in-time: tiers from the previous 120 sessions' median turnover (recomputed monthly); fundamentals proxy only from board
meetings dated before the signal; regime = frozen Step-2 definition (causal). Prices adjusted for bonus/rights where the PSX
calendar has them (230 symbols); any other move beyond the circuit band (impossible without a corporate action) or beyond +-30%
is an event day, excluded with the 5 sessions after it.
Costs: 0.3% per side + slippage max(1 tick = Rs0.01, 0.25% of price) per side; and a 2x-cost run.
Fills: enter t+1 open; no fill if t+1 is an upper-circuit lock; exit at close of t+h, but if that bar is a lower-circuit lock the exit
waits for the next tradable day's open (counted as trapped).
Honest tests: stock split A/B (stratified by size tercile and sector, seed 42): discover on A, test frozen on B; every year separately;
Wilcoxon signed-rank on excess vs matched benchmark (independent cases), Mann-Whitney trades vs matched pool, BH (FDR 10%) across
all discovery tests, Hansen's SPA over the whole rule family, stationary block bootstrap CIs."""
import json, os, sys, time
import numpy as np, pandas as pd, requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, f"{ROOT}/research/psx")
import step2_regime as s2, rules as RU, step3_drift_meanrev as s3

OUT = f"{ROOT}/results/rotation"; os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)"}
START = pd.Timestamp("2022-01-01"); END = pd.Timestamp("2026-12-02")
HOLDS = (1, 3, 5, 10, 20)
rng = np.random.default_rng(42)


# ------------------------------------------------------------------ statistics (no scipy available)
def _ncdf(z):
    return 0.5 * (1 + np.vectorize(lambda v: __import__("math").erf(v / np.sqrt(2)))(z))


def wilcoxon(x):
    """Signed-rank test vs 0, normal approximation with tie correction. Returns (W+, two-sided p, one-sided p for mean>0)."""
    x = np.asarray(x); x = x[x != 0]; n = len(x)
    if n < 8: return np.nan, np.nan, np.nan
    r = pd.Series(np.abs(x)).rank().values; wp = r[x > 0].sum()
    mu = n * (n + 1) / 4; _, cnt = np.unique(np.abs(x), return_counts=True)
    sd = np.sqrt(n * (n + 1) * (2 * n + 1) / 24 - (cnt ** 3 - cnt).sum() / 48)
    z = (wp - mu) / sd
    return wp, float(2 * (1 - _ncdf(abs(z)))), float(1 - _ncdf(z))


def mannwhitney(a, b):
    a = np.asarray(a); b = np.asarray(b); n1, n2 = len(a), len(b)
    if n1 < 8 or n2 < 8: return np.nan
    r = pd.Series(np.r_[a, b]).rank().values; u = r[:n1].sum() - n1 * (n1 + 1) / 2
    _, cnt = np.unique(np.r_[a, b], return_counts=True); n = n1 + n2
    sd = np.sqrt(n1 * n2 / 12 * ((n + 1) - (cnt ** 3 - cnt).sum() / (n * (n - 1))))
    z = (u - n1 * n2 / 2) / sd
    return float(2 * (1 - _ncdf(abs(z))))


def bh(p, q=0.10):
    p = np.asarray(p, float); ok = ~np.isnan(p); out = np.zeros(len(p), bool); adj = np.full(len(p), np.nan)
    pp = p[ok]; n = len(pp)
    if n == 0: return out, adj
    o = np.argsort(pp); passed = pp[o] <= q * np.arange(1, n + 1) / n
    k = np.where(passed)[0].max() + 1 if passed.any() else 0
    sel = np.zeros(n, bool); sel[o[:k]] = True
    a = np.minimum.accumulate((pp[o] * n / np.arange(1, n + 1))[::-1])[::-1]; aa = np.empty(n); aa[o] = np.minimum(a, 1)
    out[ok] = sel; adj[ok] = aa
    return out, adj


def stat_boot_idx(n, mean_block=10):
    idx = np.empty(n, int); i = rng.integers(n); p = 1 / mean_block
    for t in range(n):
        idx[t] = i
        i = rng.integers(n) if rng.random() < p else (i + 1) % n
    return idx


def boot_ci(series, B=1000, mean_block=10):
    s = np.asarray(series); n = len(s)
    if n < 20: return (np.nan, np.nan)
    m = [s[stat_boot_idx(n, mean_block)].mean() for _ in range(B)]
    return tuple(np.percentile(m, [2.5, 97.5]))


def spa(D, B=1000, mean_block=10):
    """Hansen (2005) SPA, consistent version. D: (n_days x k) matrix of daily excess returns (0 on no-trade days).
    H0: no rule has positive expected excess. Returns p-value and index of best rule."""
    n, k = D.shape; dbar = D.mean(0)
    idxs = [stat_boot_idx(n, mean_block) for _ in range(B)]
    boots = np.array([D[ix].mean(0) for ix in idxs])
    om = np.sqrt(n) * boots.std(0); om[om == 0] = np.inf
    t = np.sqrt(n) * dbar / om; T = max(0.0, t.max())
    mu = np.where(t >= -np.sqrt(2 * np.log(np.log(n))), dbar, 0.0)
    Tb = np.maximum(0, (np.sqrt(n) * (boots - mu) / om).max(1))
    return float((Tb >= T).mean()), int(np.argmax(t))


# ------------------------------------------------------------------ data
def load(D):
    raw = pd.read_csv(f"{ROOT}/data/rotation/prices_full_universe.csv.gz", parse_dates=["date"])
    raw = raw[(raw.close > 0)].drop_duplicates(["symbol", "date"]).sort_values(["symbol", "date"])
    bm = pd.read_csv(f"{D}/board_meetings.csv", parse_dates=["meeting_date", "ex_date"])
    px, chk = s2.adjust(raw, bm)
    px["band"] = [s2.band(d) for d in px.date]
    lim = np.maximum(px.prev * px.band, 1.0)
    px["uplock"] = (px.high == px.low) & (px.close >= px.prev + lim * 0.98)
    px["dnlock"] = (px.high == px.low) & (px.close <= px.prev - lim * 0.98)
    imposs = (px.ret.abs() > px.band + 0.02) & ~px.ex_day      # beyond the band: unrecorded corporate action / data break
    px["event_day"] = px.ex_day | imposs | (px.ret.abs() > 0.30)
    px["event5"] = px.groupby("symbol").event_day.transform(lambda s: s.rolling(6, min_periods=1).max().astype(bool))
    px["to"] = px.close * px.volume
    g = px.groupby("symbol")
    px["v20"] = g.volume.transform(lambda s: s.rolling(20, min_periods=10).mean().shift(1))
    px["to120"] = g.to.transform(lambda s: s.rolling(120, min_periods=60).median().shift(1))
    # KSE-100
    now = int(time.time())
    r = requests.get("https://chart.scstrade.com/history", params={"symbol": "KSE 100", "resolution": "D", "from": now - 86400 * 1900, "to": now}, headers=UA, timeout=60).json()
    k = pd.DataFrame({"date": pd.to_datetime(r["t"], unit="s").normalize(), "open": r["o"], "close": r["c"], "volume": r["v"]}).drop_duplicates("date").set_index("date")
    R = pd.read_csv(f"{ROOT}/results/psx/regime_daily.csv", parse_dates=["date"]).set_index("date")
    reg = RU.frozen_regime(R, k)
    return px, k, reg, bm, chk


def tiers(px):
    """Monthly point-in-time tiers by to120 rank: Large = top 50, Mid = 51-150, Small = rest (stocks with a value)."""
    px["month"] = px.date.dt.to_period("M")
    first = px.groupby(["symbol", "month"]).to120.first().reset_index()
    first["rk"] = first.groupby("month").to120.rank(ascending=False, method="first")
    first["tier"] = np.where(first.rk <= 50, "Large", np.where(first.rk <= 150, "Mid", "Small"))
    first.loc[first.to120.isna(), "tier"] = "NA"
    first["liqq"] = first.groupby(["month", "tier"]).to120.transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) if len(s) >= 5 else 0)
    return px.merge(first[["symbol", "month", "tier", "liqq"]], on=["symbol", "month"], how="left")


def forward(px, cost_mult=1.0):
    """Net forward returns for entry at t+1 open, exit close t+h (lower-lock trap rolls to next tradable open)."""
    cols = {h: np.full(len(px), np.nan) for h in HOLDS}; trap = {h: np.zeros(len(px), bool) for h in HOLDS}
    nofill = np.zeros(len(px), bool)
    for s, ix in px.groupby("symbol").indices.items():
        o = px.open.values[ix]; c = px.close.values[ix]; up = px.uplock.values[ix]; dn = px.dnlock.values[ix]; n = len(ix)
        for j in range(n - 1):
            e = j + 1
            if up[e] or not o[e] > 0: nofill[ix[j]] = True; continue
            slip_in = max(0.01 / o[e], 0.0025)
            for h in HOLDS:
                x = j + h
                if x >= n: break
                tr = False; px_out = c[x]
                while x < n and dn[x]:
                    tr = True; x += 1
                if x >= n: break
                if tr: px_out = o[x]
                slip_out = max(0.01 / px_out, 0.0025)
                cols[h][ix[j]] = (px_out * (1 - slip_out)) / (o[e] * (1 + slip_in)) - 1 - 0.006
                trap[h][ix[j]] = tr
    for h in HOLDS:
        gross = cols[h]
        if cost_mult != 1.0:                                     # add the extra cost of the multiplier approximately
            px.loc[:, f"f{h}_x"] = gross - (cost_mult - 1) * (0.006 + 2 * np.maximum(0.01 / px.open.shift(-1).values, 0.0025))
        px[f"f{h}"] = gross; px[f"t{h}"] = trap[h]
    px["nofill"] = nofill
    return px


def main():
    D = sys.argv[1]
    px, k, reg, bm, chk = load(D)
    px = tiers(px)
    px = px[(px.date >= START - pd.Timedelta(days=10)) & (px.date < END)].copy()
    px = forward(px.reset_index(drop=True), cost_mult=2.0)
    kc = k.close; kret = kc.pct_change(); px["kret"] = kret.reindex(px.date).values
    px["reg"] = reg.reindex(px.date).values
    ko = k.open
    for h in HOLDS:
        kf = (kc.shift(-h) / ko.shift(-1) - 1); px[f"k{h}"] = kf.reindex(px.date).values
    base = (px.date >= START) & ~px.event5 & (px.tier != "NA") & px.ret.notna()
    px = px[base].copy()
    # stock split A/B stratified by overall size tercile x sector
    sec = bm.dropna(subset=["sector"]).drop_duplicates("symbol").set_index("symbol").sector
    st = px.groupby("symbol").to120.median().rename("med").to_frame()
    st["terc"] = pd.qcut(st.med.rank(method="first"), 3, labels=["S", "M", "L"]); st["sector"] = st.index.map(sec).fillna("UNKNOWN")
    st["half"] = ""
    for _, g in st.groupby(["terc", "sector"]):
        idx = g.index.values.copy(); rng.shuffle(idx)
        st.loc[idx[::2], "half"] = "A"; st.loc[idx[1::2], "half"] = "B"
    px["half"] = px.symbol.map(st.half)
    st.to_csv(f"{OUT}/stock_split.csv")
    # matched benchmark (same date, tier, liquidity quintile): mean of all eligible stocks; EW universe: all stocks
    for h in HOLDS:
        grp = px.groupby(["date", "tier", "liqq"])[f"f{h}"]
        px[f"m{h}"] = grp.transform("mean"); px[f"mn{h}"] = grp.transform("count")
        px[f"ew{h}"] = px.groupby("date")[f"f{h}"].transform("mean")
    L = ["# Rotation study: small stocks on KSE down days vs large caps in Bull markets", "",
         f"Universe: {px.symbol.nunique()} PSX symbols with SCS price history ({START.date()} .. {px.date.max().date()}); "
         "delisted companies are missing (survivorship bias: results flatter small stocks). Tiers by previous-120-session median "
         "turnover, recomputed monthly: Large = top 50, Mid = 51-150, Small = the rest. Event days (ex-dates, moves beyond the circuit band "
         "or +-30%) and the 5 sessions after are excluded.", ""]

    # -------------------------------------------- 1. descriptive: who are the top gainers?
    px["rk"] = px.groupby("date").ret.rank(ascending=False, method="first")
    top = px[px.rk <= 15]
    day = pd.DataFrame({"kret": kret, "reg": reg}).reindex(sorted(px.date.unique()))
    cats = {"KSE down <= -1%": day.kret <= -0.01, "KSE down 0..-1%": (day.kret < 0) & (day.kret > -0.01),
            "KSE up 0..+1%": (day.kret >= 0) & (day.kret < 0.01), "KSE up >= +1%": day.kret >= 0.01,
            "Bull regime (any day)": day.reg == "Bull", "Correction/Stress regime": day.reg.isin(["Correction", "Stress"])}
    L += ["## 1. Who are the day's top 15 gainers?", "",
          "| Day type | Days | Small share of top 15 | Large share | Top-15 gainers locked at upper circuit | Top-15 with volume < 100k shares | Small tier mean return | Large tier mean return | Small minus Large |",
          "|---|---|---|---|---|---|---|---|---|"]
    tm = px.groupby(["date", "tier"]).ret.mean().unstack()
    for lab, m in cats.items():
        dd = day.index[m.fillna(False).values]; t = top[top.date.isin(dd)]
        if not len(t): continue
        sm = tm.reindex(dd)
        L.append(f"| {lab} | {len(dd)} | {(t.tier=='Small').mean()*100:.0f}% | {(t.tier=='Large').mean()*100:.0f}% | {t.uplock.mean()*100:.0f}% | "
                 f"{(t.volume<1e5).mean()*100:.0f}% | {sm.Small.mean()*100:+.2f}% | {sm.Large.mean()*100:+.2f}% | {(sm.Small-sm.Large).mean()*100:+.2f}% |")
    share_all = (px.groupby("tier").size() / len(px) * 100).round(0).to_dict()
    L.append(f"- Base rate: share of stock-days by tier = {share_all}. Small stocks dominate any top-gainer list simply because there are more of them and they move more.")

    # -------------------------------------------- 2. tradable rules
    fund = bm.dropna(subset=["eps_q"]).sort_values("meeting_date")
    S = s3.surprises(bm)[["symbol", "meeting_date", "eps_q", "yoy"]].sort_values("meeting_date")
    px = px.sort_values("date")
    px = pd.merge_asof(px, S.rename(columns={"meeting_date": "date"}), on="date", by="symbol", direction="backward", allow_exact_matches=False)
    px["fund_cov"] = px.eps_q.notna()
    px["fund_ok"] = (px.eps_q > 0) & px.yoy.isin([">+25%", "0..+25%", "turn to profit"])
    RULES = []
    for thr in (-0.01, -0.015):
        for gname, gfn in (("+5%", lambda d: d.ret >= .05), ("+7.5%", lambda d: d.ret >= .075), ("upper lock", lambda d: d.uplock)):
            for h in (1, 3, 5, 10):
                RULES.append((f"DOWN: KSE <= {thr*100:.1f}%, Small, day {gname}, hold {h}d", h,
                              (lambda thr, gfn: lambda d: (d.kret <= thr) & (d.tier == "Small") & gfn(d))(thr, gfn)))
    for gname, gv in (("+3%", .03), ("+5%", .05)):
        for h in (5, 10, 20):
            RULES.append((f"BULL: regime Bull, KSE up day, Large, day {gname}, hold {h}d", h,
                          (lambda gv: lambda d: (d.reg == "Bull") & (d.kret > 0) & (d.tier == "Large") & (d.ret >= gv))(gv)))
    for h in (5, 10, 20):
        RULES.append((f"BULL-tier: regime Bull, all Large stocks (any day), hold {h}d", h, lambda d: (d.reg == "Bull") & (d.tier == "Large")))

    def evaluate(X, h, cost2=False):
        """X: candidate rows (signals). Returns trades with net, excess vs matched, vs EW, vs KSE, independent flag."""
        X = X[X[f"f{h}"].notna() & ~X.nofill].copy()
        if not len(X): return X
        X["net"] = X[f"f{h}_x"] if cost2 else X[f"f{h}"]
        bench = X[f"m{h}"] if not cost2 else X[f"m{h}"] - (X[f"f{h}"] - X[f"f{h}_x"])
        X["exm"] = X.net - bench; X["exew"] = X.net - X[f"ew{h}"]; X["exk"] = X.net - X[f"k{h}"]
        X["trap"] = X[f"t{h}"]; X["entry"] = X.date
        X["ind"] = s3.independent(X.assign(entry=X.date), h)
        return X

    def summ(X):
        if not len(X): return dict(n=0, ind=0)
        Xi = X[X.ind]
        w2, wp, wp1 = wilcoxon(Xi.exm.values)
        mw = mannwhitney(Xi.net.values, X[f"bench_pool"].values) if "bench_pool" in X else np.nan
        return dict(n=len(X), ind=int(X.ind.sum()), win=(X.net > 0).mean(), exp=X.net.mean(), exm=X.exm.mean(), exew=X.exew.mean(), exk=X.exk.mean(),
                    p_w=wp, p_w1=wp1, trap=int(X.trap.sum()), med_vol=X.volume.median(), lock_sig=X.uplock.mean())

    def daily_series(X, dates):
        s = X.groupby("date").exm.mean().reindex(dates).fillna(0.0)
        return s.values

    dates_all = np.array(sorted(px.date.unique()))
    res = []; Dmat = []
    for name, h, fn in RULES:
        for fund_lab in ("no fundamental filter", "fundamental proxy"):
            A = px[(px.half == "A")]; m = fn(A).fillna(False)
            if fund_lab != "no fundamental filter": m &= A.fund_ok
            XA = evaluate(A[m], h)
            if not len(XA): continue
            # MW: rule trades vs matched pool (same date/tier/liq rows that did not signal)
            pool = A[~m & A.set_index(["date", "tier", "liqq"]).index.isin(pd.MultiIndex.from_frame(XA[["date", "tier", "liqq"]]))][f"f{h}"].dropna().values
            s_ = summ(XA); s_["p_mw"] = mannwhitney(XA[XA.ind].net.values, pool) if len(pool) > 20 else np.nan
            res.append(dict(rule=name, fund=fund_lab, h=h, **s_)); Dmat.append(daily_series(XA, dates_all))
    Rz = pd.DataFrame(res)
    Rz["bh_w"], Rz["padj_w"] = bh(Rz.p_w.values)
    Rz["bh_mw"], Rz["padj_mw"] = bh(Rz.p_mw.values)
    Rz["discover"] = Rz.bh_w & (Rz.exm > 0) & (Rz.ind >= 30)
    Dm = np.column_stack(Dmat); spa_p, best = spa(Dm)
    Rz.to_csv(f"{OUT}/discovery_half_A.csv", index=False)
    L += ["", "## 2. Discovery on half A (stocks split by size tercile x sector)", "",
          f"{len(Rz)} rule variants. Excess = net return minus the matched benchmark (same day, same tier, same liquidity quintile, entered "
          "the same way). Wilcoxon on independent cases; Mann-Whitney vs the matched pool; BH at FDR 10% across all variants. "
          f"Hansen SPA over the whole family (stationary bootstrap, mean block 10 days, 1,000 draws): p = {spa_p:.3f}; best rule by SPA t-stat: "
          f"'{Rz.rule.iloc[best]}' ({Rz.fund.iloc[best]}).", "",
          "| Rule | Fundamentals | Trades / ind | Win rate | Net expectancy | Excess vs matched | vs EW universe | vs KSE | Wilcoxon p (BH adj) | MW p (BH adj) | Trapped exits | Median signal-day volume | Discovered? |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in Rz.sort_values("padj_w").itertuples():
        L.append(f"| {r.rule} | {r.fund} | {r.n} / {r.ind} | {r.win*100:.0f}% | {r.exp*100:+.2f}% | {r.exm*100:+.2f}% | {r.exew*100:+.2f}% | {r.exk*100:+.2f}% | "
                 f"{r.p_w:.3f} ({r.padj_w:.3f}) | {r.p_mw:.3f} ({r.padj_mw:.3f}) | {r.trap} | {r.med_vol:,.0f} | {'**yes**' if r.discover else ''} |")

    # -------------------------------------------- 3. frozen test on half B (+ years, 2x costs, 100k floor)
    disc = Rz[Rz.discover]
    L += ["", "## 3. Frozen test on half B, by year, at 2x costs, and with a 100,000 shares/day floor", ""]
    if not len(disc):
        L.append("No rule variant was discovered on half A (none passed BH with positive excess and >= 30 independent cases), so nothing is "
                 "tested on half B and nothing is frozen. For reference, the 5 best half-A variants by raw Wilcoxon p are re-run on B below "
                 "(descriptive only, not a pass).")
        disc = Rz.sort_values("p_w").head(5)
    L += ["| Rule | Fundamentals | Half B trades / ind | Excess vs matched (95% block-bootstrap CI) | One-sided Wilcoxon p | Years positive (>= 10 cases) | Excess at 2x costs | With 100k floor: ind / excess / p | PASS |",
          "|---|---|---|---|---|---|---|---|---|"]
    rmap = {n: (h, fn) for n, h, fn in RULES}; frozen = []
    for r in disc.itertuples():
        h, fn = rmap[r.rule]; Bh = px[px.half == "B"]; m = fn(Bh).fillna(False)
        if r.fund != "no fundamental filter": m &= Bh.fund_ok
        XB = evaluate(Bh[m], h)
        if not len(XB): L.append(f"| {r.rule} | {r.fund} | 0 |||||||"); continue
        sb = summ(XB); ci = boot_ci(daily_series(XB, dates_all)[daily_series(XB, dates_all) != 0])
        yrs = XB.groupby(XB.date.dt.year).exm.agg(["mean", "size"]); yy = yrs[yrs["size"] >= 10]
        ypos = f"{int((yy['mean']>0).sum())}/{len(yy)}"
        X2 = evaluate(Bh[m], h, cost2=True)
        Xf = evaluate(Bh[m & (Bh.v20 >= 1e5)], h); sf = summ(Xf) if len(Xf) else dict(ind=0, exm=np.nan, p_w1=np.nan)
        ok = (r.discover and sb["exm"] > 0 and sb["p_w1"] < 0.05 and len(yy) and (yy["mean"] > 0).all() and X2.exm.mean() > 0)
        if ok: frozen.append((r.rule, r.fund))
        L.append(f"| {r.rule} | {r.fund} | {sb['n']} / {sb['ind']} | {sb['exm']*100:+.2f}% ({ci[0]*100:+.2f}%, {ci[1]*100:+.2f}% per signal day) | {sb['p_w1']:.3f} | {ypos} | "
                 f"{X2.exm.mean()*100:+.2f}% | {sf['ind']} / {sf['exm']*100 if sf['exm']==sf['exm'] else float('nan'):+.2f}% / {sf['p_w1']:.3f} | {'**PASS**' if ok else 'no'} |")
        XB.to_csv(f"{OUT}/halfB_trades_{len(frozen)}_{r.h}d.csv", index=False) if ok else None
    # year table for the hypothesis-level spreads
    L += ["", "## 4. Hypothesis by year (all stocks, no split): Small minus Large mean same-day return", "",
          "| Year | KSE down days (<= -1%): Small - Large | n | Bull-regime days: Large - Small (next 10d, entry next open) | n |", "|---|---|---|---|---|"]
    tm10 = px.groupby(["date", "tier"]).f10.mean().unstack()
    for y in sorted(set(day.index.year)):
        dd = day.index[(day.index.year == y) & (day.kret <= -0.01).values]; bb = day.index[(day.index.year == y) & (day.reg == "Bull").values]
        a = (tm.reindex(dd).Small - tm.reindex(dd).Large); b = (tm10.reindex(bb).Large - tm10.reindex(bb).Small)
        L.append(f"| {y} | {a.mean()*100:+.2f}% | {a.notna().sum()} | {b.mean()*100:+.2f}% | {b.notna().sum()} |")
    L += ["", "## 5. 3-Dec-2026 gainers you listed", "",
          "Of the 14, only FPRM and TSPL were in the earlier 242-stock research universe; all 14 are in this full universe. On 3 Dec, 13 of 14 closed "
          "at or near +10% (the upper band) and BELA and SEL were fully locked; 5 traded under 100,000 shares (SUHJ 13k, NSRM 6k, SANSM 3k, "
          "ASIC 2k, BELA 82k), so a 100k floor removes most of them before any test."]
    L += ["", "## Frozen rules", "", ("None passed; PREREGISTERED_RULES_ROTATION.md records 'none'." if not frozen else
          "Passed and frozen in PREREGISTERED_RULES_ROTATION.md: " + "; ".join(f"{a} ({b})" for a, b in frozen))]
    open(f"{ROOT}/research/rotation/rotation_study.md", "w").write("\n".join(L) + "\n")
    json.dump([list(f) for f in frozen], open(f"{OUT}/frozen.json", "w"))
    print("\n".join(L))


if __name__ == "__main__":
    main()
