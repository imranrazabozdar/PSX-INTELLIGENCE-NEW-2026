"""Step 6: 5C pattern mining + addendum (volume confirmation, failure conditions, calendar/rollover, absorption/distribution,
sector/cluster playbooks) on the trades of the 4 frozen candidates (both versions). Pre-holdout only.
Each pattern = a split of a candidate's trades on a feature known at the signal close (or at the entry open for gap features).
Tests: permutation p-value for (mean in group - mean of rest), placebo = same split on random-entry trades with the same exit
rule (the feature must not just be a generic return predictor), Benjamini-Hochberg FDR across all tests, >= 30 independent
cases per side, and the same sign in >= 3 of the 4 out-of-sample windows."""
import os, sys
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import rules as RU, step3_drift_meanrev as s3

ROOT = s3.ROOT; OUT = f"{ROOT}/results/psx"; START = "2021-11-01"
rng = np.random.default_rng(23)


# ---------------------------------------------------------------- features for every (symbol, date)
def features(px, k):
    p = px.sort_values(["symbol", "date"]).copy(); g = p.groupby("symbol")
    rngd = (p.high - p.low).replace(0, np.nan)
    p["clv"] = ((p.close - p.low) / rngd).fillna(0.5)                       # close location in day's range
    p["ret5"] = g.close.transform(lambda s: s / s.shift(5) - 1)
    p["ret10"] = g.close.transform(lambda s: s / s.shift(10) - 1)
    p["hi250"] = g.high.transform(lambda s: s.rolling(250, min_periods=120).max())
    p["dist_hi"] = p.close / p.hi250 - 1
    p["vtrend"] = g.volume.transform(lambda s: s.rolling(5).mean() / s.rolling(20).mean())
    sgn = np.sign(p.ret.fillna(0))
    p["obv10"] = (sgn * p.volume).groupby(p.symbol).transform(lambda s: s.rolling(10).sum()) / g.volume.transform(lambda s: s.rolling(10).sum())
    p["nxt_open"] = g.open.shift(-1)
    p["gap"] = p.nxt_open / p.close - 1                                      # known at entry open
    p["dow"] = (p.date + pd.offsets.BDay(1)).dt.dayofweek                    # approx entry weekday
    p["mon"] = p.date.dt.month
    eom = p.groupby([p.date.dt.to_period("M")]).date.transform("max")
    p["last5"] = (eom - p.date).dt.days <= 7                                 # last ~5 sessions: futures rollover week
    p["first5"] = p.date.dt.day <= 7
    kc = k.close; kr5 = (kc / kc.shift(5) - 1)
    p["kse5"] = kr5.reindex(p.date).values
    return p


def kmeans(X, kk=5, it=100, seed=0):
    r = np.random.default_rng(seed); C = X[r.choice(len(X), kk, replace=False)]
    for _ in range(it):
        lab = ((X[:, None, :] - C[None]) ** 2).sum(-1).argmin(1)
        C2 = np.array([X[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(kk)])
        if np.allclose(C, C2): break
        C = C2
    return lab, C


def profiles(px, k, bm, cut):
    q = px[px.date < cut].copy()
    kr = k.close.pct_change()
    q["kr"] = kr.reindex(q.date).values
    rows = []
    for s, x in q.groupby("symbol"):
        x = x.dropna(subset=["ret", "kr"]); x = x[~x.event_day]
        if len(x) < 150: continue
        v = x.ret.std(); b = np.cov(x.ret, x.kr)[0, 1] / x.kr.var()
        rows.append(dict(symbol=s, vol=v * np.sqrt(250), beta=b, corr=x.ret.corr(x.kr), logto=np.log10((x.close * x.volume).median() + 1),
                         ac1=x.ret.autocorr(1), lockfreq=(x.high == x.low).mean()))
    P = pd.DataFrame(rows)
    sec = bm.dropna(subset=["sector"]).drop_duplicates("symbol", keep="first").set_index("symbol").sector
    P["sector"] = P.symbol.map(sec).fillna("UNKNOWN")
    F = P[["vol", "beta", "corr", "logto", "ac1", "lockfreq"]].fillna(0).values
    Z = (F - F.mean(0)) / F.std(0)
    lab, C = kmeans(Z, 5)
    P["cluster"] = lab
    # name clusters by centroid
    names = {}
    for j in range(5):
        c = dict(zip(["vol", "beta", "corr", "logto", "ac1", "lockfreq"], C[j]))
        top = sorted(c.items(), key=lambda t: -abs(t[1]))[:2]
        names[j] = f"C{j} (" + ", ".join(f"{'high' if v > 0 else 'low'} {n}" for n, v in top) + ")"
    P["cluster_name"] = P.cluster.map(names)
    return P


# ---------------------------------------------------------------- stats
def perm_p(a, b, n=2000):
    obs = a.mean() - b.mean(); allv = np.r_[a, b]; na = len(a); c = 0
    for _ in range(n):
        rng.shuffle(allv); c += abs(allv[:na].mean() - allv[na:].mean()) >= abs(obs)
    return obs, (c + 1) / (n + 1)


def bh(p, q=0.10):
    p = np.asarray(p); n = len(p); o = np.argsort(p); thr = q * (np.arange(1, n + 1)) / n
    passed = p[o] <= thr; kmax = np.where(passed)[0].max() + 1 if passed.any() else 0
    out = np.zeros(n, bool); out[o[:kmax]] = True
    adj = np.minimum.accumulate((p[o] * n / np.arange(1, n + 1))[::-1])[::-1]; a = np.empty(n); a[o] = np.minimum(adj, 1)
    return out, a


def main():
    D = sys.argv[1]
    px, k, R, B, bm, fipi, mts, ev = RU.load_all(D, str(s3.CUT.date()))
    book = s3.Book(px, k); reg = RU.frozen_regime(R, k)
    F = features(px, k)
    P = profiles(px, k, bm, s3.CUT); P.to_csv(f"{OUT}/stock_profiles.csv", index=False)
    sig = pd.concat([RU.s2_signals(px, bm, book, reg, B, START, s3.CUT), RU.s5_signals(px, bm, book, reg, START, s3.CUT)], ignore_index=True)
    fi = F.set_index(["symbol", "date"])
    cols = ["clv", "ret5", "ret10", "dist_hi", "vtrend", "obv10", "gap", "dow", "mon", "last5", "first5", "kse5"]

    def attach(T):
        f = fi.reindex(pd.MultiIndex.from_arrays([T.symbol, T.sig]))[cols].reset_index(drop=True)
        T = pd.concat([T.reset_index(drop=True), f], axis=1)
        T = T.merge(P[["symbol", "sector", "cluster_name"]], on="symbol", how="left")
        T["win"] = [s3.window_of(d) for d in T.entry]
        return T

    # random-entry placebo pools: same symbols, random dates, same exit rule
    def random_pool(rule, ver, n=2500):
        syms = sig[sig.rule == rule].symbol.unique(); rows = []
        tries = 0
        while len(rows) < n and tries < n * 6:
            tries += 1
            s = syms[rng.integers(len(syms))]; a = book.s[s]
            if len(a["d"]) < 60: continue
            i = int(rng.integers(30, len(a["d"]) - 1)); d = pd.Timestamp(a["d"][i - 1])
            if d < pd.Timestamp(START) or d >= s3.CUT: continue
            rows.append(dict(rule=rule, symbol=s, sig=d, entry=pd.Timestamp(a["d"][i]), i=i, to20=1e9, regime="Bull",
                             rvol=1.5, close=a["c"][i - 1], drop_hi=a["c"][max(0, i - 4)] if a["c"][max(0, i - 4)] > a["c"][i - 1] else a["c"][i - 1] * 1.08, bucket=""))
        return attach(RU.exits(pd.DataFrame(rows), book, ver))

    splits = {
        "Volume: signal-day rvol >= 1.5": lambda T: T.rvol >= 1.5,
        "Volume: 5d/20d volume trend >= 1.3 (rising into signal)": lambda T: T.vtrend >= 1.3,
        "Absorption: close in top 20% of day range": lambda T: T.clv >= 0.8,
        "Distribution: close in bottom 20% of day range": lambda T: T.clv <= 0.2,
        "Absorption: 10d signed-volume balance > +0.3": lambda T: T.obv10 > 0.3,
        "Distribution: 10d signed-volume balance < -0.3": lambda T: T.obv10 < -0.3,
        "Failure: gap up >= 3% at entry": lambda T: T.gap >= 0.03,
        "Failure: gap down <= -3% at entry": lambda T: T.gap <= -0.03,
        "Failure: run-up >= +10% in prior 10d": lambda T: T.ret10 >= 0.10,
        "Failure: hot run (+20% in 5d)": lambda T: T.ret5 >= 0.20,
        "Failure: within 5% of 250d high": lambda T: T.dist_hi >= -0.05,
        "Failure: > 40% below 250d high": lambda T: T.dist_hi <= -0.40,
        "Failure: KSE-100 down >= 3% over 5d": lambda T: T.kse5 <= -0.03,
        "Calendar: rollover week (last ~5 sessions of month)": lambda T: T.last5 == True,
        "Calendar: first week of month": lambda T: T.first5 == True,
        "Calendar: entry Monday": lambda T: T.dow == 0,
        "Calendar: entry Friday": lambda T: T.dow == 4,
        "Calendar: June (fiscal year-end)": lambda T: T.mon == 6,
        "Calendar: Dec-Jan": lambda T: T.mon.isin([12, 1]),
    }
    L = ["# Step 6: pattern mining + addendum on the 4 frozen candidates", "",
         f"Trades = frozen rules (PREREGISTERED_RULES.md), both versions, signals {START} .. {s3.CUT.date()} (pre-holdout). "
         "Each pattern splits a candidate's trades into 'in group' vs 'rest'. Delta = mean net return in group minus rest. "
         "p = two-sided permutation test (2,000 shuffles). Placebo delta = the same split on 2,500 random-entry trades in the same "
         "stocks with the same exit rule. BH = Benjamini-Hochberg at FDR 10% across all tests in this file. "
         "A pattern PASSES only if: BH-significant, >= 30 independent cases in the group, same-sign delta in >= 3 of the 4 OOS windows "
         "(windows with >= 5 trades on both sides), and the placebo delta is not as large with the same sign (|placebo| < |delta|/2 or opposite sign).",
         "The addendum file itself was not available in this session; its topics were taken from your message "
         "(volume confirmation, failure conditions, calendar and rollover, absorption/distribution, sector and stock playbooks).", ""]
    L += ["## Stock profiles and clusters (built once, pre-holdout)", "",
          f"{len(P)} stocks; features: annualised volatility, beta and correlation to KSE-100, log median turnover, lag-1 autocorrelation, "
          "frequency of locked days. k-means (k=5) on standardised features. Saved to results/psx/stock_profiles.csv.", "",
          "| Cluster | Stocks | Median vol | Median beta | Median corr | Median turnover (PKR m) |", "|---|---|---|---|---|---|"]
    for c, x in P.groupby("cluster_name"):
        L.append(f"| {c} | {len(x)} | {x.vol.median()*100:.0f}% | {x.beta.median():.2f} | {x["corr"].median():.2f} | {10**x.logto.median()/1e6:.1f} |")

    tests = []
    for ver in ("orig", "impr"):
        T = attach(RU.exits(sig, book, ver))
        T.to_csv(f"{OUT}/candidates/step6_trades_{ver}.csv", index=False)
        for rule in ("S2-A", "S2-B", "S2-C", "S5-Q"):
            X = T[T.rule == rule].copy()
            if len(X) < 60: continue
            hold = 5 if (rule == "S5-Q" and ver == "orig") else 10 if (rule == "S5-Q" or ver == "orig") else 20
            X["ind"] = s3.independent(X, hold)
            Rp = random_pool(rule, ver)
            sp = dict(splits)
            for sct in X.sector.value_counts().index[:8]: sp[f"Sector: {sct}"] = (lambda v: (lambda T: T.sector == v))(sct)
            for cl in X.cluster_name.dropna().unique(): sp[f"Cluster: {cl}"] = (lambda v: (lambda T: T.cluster_name == v))(cl)
            for name, fn in sp.items():
                m = fn(X).fillna(False).values.astype(bool)
                if m.sum() < 10 or (~m).sum() < 10: continue
                d, p = perm_p(X.net.values[m], X.net.values[~m])
                mr = fn(Rp).fillna(False).values.astype(bool)
                pd_ = Rp.net.values[mr].mean() - Rp.net.values[~mr].mean() if mr.sum() >= 10 and (~mr).sum() >= 10 else np.nan
                ws = []
                for w in ("W1", "W2", "W3", "W4"):
                    a = X.net.values[m & (X.win == w).values]; b = X.net.values[~m & (X.win == w).values]
                    if len(a) >= 5 and len(b) >= 5: ws.append(np.sign(a.mean() - b.mean()))
                same = sum(1 for s in ws if s == np.sign(d))
                tests.append(dict(ver=ver, rule=rule, pattern=name, n_in=int(m.sum()), ind_in=int(X.ind.values[m].sum()),
                                  mean_in=X.net.values[m].mean(), mean_out=X.net.values[~m].mean(), delta=d, p=p, placebo=pd_,
                                  win_same=same, win_n=len(ws)))
    Tt = pd.DataFrame(tests)
    Tt["bh_sig"], Tt["p_bh"] = bh(Tt.p.values)
    Tt["placebo_ok"] = Tt.placebo.isna() | (np.sign(Tt.placebo) != np.sign(Tt.delta)) | (Tt.placebo.abs() < Tt.delta.abs() / 2)
    Tt["PASS"] = Tt.bh_sig & (Tt.ind_in >= 30) & (Tt.win_same >= 3) & Tt.placebo_ok
    Tt.to_csv(f"{OUT}/step6_pattern_tests.csv", index=False)
    L += ["", f"## Pattern tests: {len(Tt)} tests, {int(Tt.bh_sig.sum())} BH-significant, {int(Tt.PASS.sum())} pass all checks", "",
          "| Rule | Version | Pattern | In group (ind) | Mean in | Mean rest | Delta | p | BH-adj p | Placebo delta | Windows same sign | PASS |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    show = Tt[(Tt.p < 0.05) | Tt.PASS].sort_values(["PASS", "p_bh"], ascending=[False, True])
    for r in show.itertuples():
        L.append(f"| {r.rule} | {r.ver} | {r.pattern} | {r.n_in} ({r.ind_in}) | {r.mean_in*100:+.2f}% | {r.mean_out*100:+.2f}% | {r.delta*100:+.2f}% | "
                 f"{r.p:.3f} | {r.p_bh:.3f} | {'' if r.placebo != r.placebo else f'{r.placebo*100:+.2f}%'} | {r.win_same}/{r.win_n} | {'**PASS**' if r.PASS else ''} |")
    L.append(f"\n(Only tests with raw p < 0.05 or PASS are shown; all {len(Tt)} are in results/psx/step6_pattern_tests.csv.)")
    open(f"{ROOT}/research/psx/step6_patterns.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
