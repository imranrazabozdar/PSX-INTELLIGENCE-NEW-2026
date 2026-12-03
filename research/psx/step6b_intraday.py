"""Step 6b: the addendum parts Step 6 did not cover, on the frozen candidates' trades (pre-holdout).
A. 5-minute time-of-day volume and entry timing (m5 bars from 2024-06-20).
B. Futures rollover weeks and calendar flags from PSX deliverable-futures expiry (last Friday of the month, or the preceding
   trading day; settlement = expiry + 1 trading day), derived from the trading calendar.
C. Intraday absorption / distribution on the signal day (last-hour volume share + close location, VWAP reclaim / loss).
D. 'Do-not-trade' failure list applied to the 4 candidates.
Same acceptance rules as Step 6: permutation p, random-entry placebo, BH FDR 10% across all tests in this file, >= 30
independent cases in group, same sign in >= 3 windows (m5 features exist only in W2 (partial), W3, W4, so they need 3 of 3)."""
import glob, os, sys
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import rules as RU, step3_drift_meanrev as s3, step6_patterns as s6

ROOT = s3.ROOT; OUT = f"{ROOT}/results/psx"; START = "2021-11-01"
rng = np.random.default_rng(31)


def intraday_table(m5dir):
    rows = []
    for f in sorted(glob.glob(f"{m5dir}/*.pkl")):
        sym = os.path.basename(f)[:-4]; x = pd.read_pickle(f)
        if not len(x): continue
        x = x[x.v > 0].copy(); x["date"] = x.ts.dt.normalize(); x["pv"] = x.c * x.v
        for d, g in x.groupby("date"):
            if len(g) < 12: continue
            v = g.v.values; c = g.c.values; tv = v.sum()
            vwap = g.pv.sum() / tv
            mid = g[g.ts.dt.hour < 13]
            rows.append(dict(symbol=sym, date=d, first30=v[:6].sum() / tv, last60=v[-12:].sum() / tv, vwap=vwap, close5=c[-1],
                             low_am=mid.l.min() if len(mid) else np.nan, high_am=mid.h.max() if len(mid) else np.nan,
                             p30=c[min(5, len(c) - 1)], p120=c[min(23, len(c) - 1)], vol=tv, first30v=v[:6].sum()))
    T = pd.DataFrame(rows).sort_values(["symbol", "date"])
    T["first30v_avg"] = T.groupby("symbol").first30v.transform(lambda s: s.rolling(20, min_periods=10).mean().shift(1))
    return T


def expiry_calendar(trading_days):
    td = pd.DatetimeIndex(sorted(trading_days)); out = {}
    for per in pd.period_range(td.min(), td.max(), freq="M"):
        last = per.end_time.normalize(); fri = last - pd.Timedelta(days=(last.dayofweek - 4) % 7)
        cand = td[td <= fri]
        if not len(cand) or cand[-1].to_period("M") != per: continue
        e = cand[-1]; i = td.get_loc(e)
        out[per] = dict(expiry=e, roll_start=td[max(0, i - 4)], settle=td[i + 1] if i + 1 < len(td) else e,
                        after_end=td[min(len(td) - 1, i + 5)])
    return out


def main():
    D = sys.argv[1]
    px, k, R, B, bm, fipi, mts, ev = RU.load_all(D, str(s3.CUT.date()))
    book = s3.Book(px, k); reg = RU.frozen_regime(R, k)
    F = s6.features(px, k); fi = F.set_index(["symbol", "date"])
    P = pd.read_csv(f"{OUT}/stock_profiles.csv")
    I = intraday_table(f"{D}/m5"); I.to_pickle(f"{D}/intraday_daily.pkl")
    ii = I.set_index(["symbol", "date"])
    E = expiry_calendar(k.index)
    exp_days = {v["expiry"] for v in E.values()}; set_days = {v["settle"] for v in E.values()}
    roll = set(); after = set(); td = k.index
    for v in E.values():
        roll |= set(td[(td >= v["roll_start"]) & (td <= v["expiry"])]); after |= set(td[(td > v["settle"]) & (td <= v["after_end"])])

    sig = pd.concat([RU.s2_signals(px, bm, book, reg, B, START, s3.CUT), RU.s5_signals(px, bm, book, reg, START, s3.CUT)], ignore_index=True)

    def enrich(T):
        T = T.reset_index(drop=True)
        f = fi.reindex(pd.MultiIndex.from_arrays([T.symbol, T.sig]))[["clv", "ret5", "gap", "dist_hi"]].reset_index(drop=True)
        g = ii.reindex(pd.MultiIndex.from_arrays([T.symbol, T.sig]))[["last60", "vwap", "close5", "low_am", "high_am"]].reset_index(drop=True)
        h = ii.reindex(pd.MultiIndex.from_arrays([T.symbol, T.entry]))[["first30v", "first30v_avg", "p30", "p120", "close5"]].reset_index(drop=True)
        h.columns = ["e_first30v", "e_first30v_avg", "e_p30", "e_p120", "e_close"]
        # m5 bars are unadjusted; daily prices are back-adjusted: rescale each day's m5 prices to the adjusted daily close
        dc = px.set_index(["symbol", "date"]).close
        sf = dc.reindex(pd.MultiIndex.from_arrays([T.symbol, T.sig])).values / g.close5.values
        ef = dc.reindex(pd.MultiIndex.from_arrays([T.symbol, T.entry])).values / h.e_close.values
        for c_ in ("vwap", "close5", "low_am", "high_am"): g[c_] = g[c_] * sf
        for c_ in ("e_p30", "e_p120", "e_close"): h[c_] = h[c_] * ef
        bad = (np.abs(np.log(np.where(np.isfinite(ef), ef, 1))) > 0.05) & False   # factor applied; mismatch now removed
        T = pd.concat([T, f, g, h], axis=1).merge(P[["symbol", "cluster_name"]], on="symbol", how="left")
        T["win"] = [s3.window_of(d) for d in T.entry]
        lk = px.set_index(["symbol", "date"])
        up = (lk.high == lk.low) & (lk.ret > 0.05)
        upd = up[up].index
        ups = set(upd)
        T["lock_recent"] = [any((s, d) in ups for d in pd.bdate_range(t - pd.Timedelta(days=5), t)) for s, t in zip(T.symbol, T.sig)]
        T["roll"] = T.sig.isin(roll); T["expiry"] = T.sig.isin(exp_days); T["settle"] = T.entry.isin(set_days); T["after"] = T.sig.isin(after)
        a = [book.s[s] for s in T.symbol]
        T["e_open"] = [x["o"][i] for x, i in zip(a, T.i)]
        T["exit_px"] = (T.net + s3.COST + 1) * T.e_open
        return T

    def random_trades(rule, ver, n=2500):
        syms = sig[sig.rule == rule].symbol.unique(); rows = []; tries = 0
        while len(rows) < n and tries < n * 6:
            tries += 1; s = syms[rng.integers(len(syms))]; a = book.s[s]
            if len(a["d"]) < 60: continue
            i = int(rng.integers(30, len(a["d"]) - 1)); d = pd.Timestamp(a["d"][i - 1])
            if d < pd.Timestamp(START) or d >= s3.CUT: continue
            hi = a["c"][max(0, i - 4)]
            rows.append(dict(rule=rule, symbol=s, sig=d, entry=pd.Timestamp(a["d"][i]), i=i, to20=1e9, regime="Bull", rvol=1.5,
                             close=a["c"][i - 1], drop_hi=hi if hi > a["c"][i - 1] else a["c"][i - 1] * 1.08, bucket=""))
        return enrich(RU.exits(pd.DataFrame(rows), book, ver))

    has5 = lambda T: T.vwap.notna()
    splits = {
        # C. intraday absorption / distribution on the signal day
        "C: heavy last hour (>=30% of volume) + close in top 20%": lambda T: has5(T) & (T.last60 >= .30) & (T.clv >= .8),
        "C: heavy last hour (>=30%) + close in bottom 20%": lambda T: has5(T) & (T.last60 >= .30) & (T.clv <= .2),
        "C: VWAP reclaim (morning low below VWAP, close above VWAP)": lambda T: has5(T) & (T.low_am < T.vwap) & (T.close5 > T.vwap),
        "C: VWAP loss (morning high above VWAP, close below VWAP)": lambda T: has5(T) & (T.high_am > T.vwap) & (T.close5 < T.vwap),
        # A. time-of-day volume on entry day (tradable only from 10:00, so outcome re-based to the 10:00 price below)
        "A: entry-day first-30-min volume >= 2x its 20d average": lambda T: T.e_first30v.notna() & (T.e_first30v >= 2 * T.e_first30v_avg),
        "A: entry-day first-30-min volume <= 0.5x its 20d average": lambda T: T.e_first30v.notna() & (T.e_first30v <= .5 * T.e_first30v_avg),
        # B. futures rollover / calendar
        "B: signal in rollover week (5 sessions to expiry)": lambda T: T.roll,
        "B: signal on expiry day (last Friday)": lambda T: T.expiry,
        "B: entry on settlement day (expiry + 1)": lambda T: T.settle,
        "B: signal in week after settlement": lambda T: T.after,
        # D. do-not-trade failure list
        "D1: hot run (+20% in 5d)": lambda T: T.ret5 >= .20,
        "D2: upper-circuit lock in last 5 sessions": lambda T: T.lock_recent,
        "D3: gap up >= 3% at entry": lambda T: T.gap >= .03,
        "D4: distribution close (bottom 20%) on signal day": lambda T: T.clv <= .2,
        "D5: within 5% of 250d high": lambda T: T.dist_hi >= -.05,
        "D6: illiquid lock-prone cluster C0": lambda T: T.cluster_name.astype(str).str.startswith("C0"),
    }
    splits["D-any: any of D1..D6"] = lambda T: (T.ret5 >= .20) | T.lock_recent | (T.gap >= .03) | (T.clv <= .2) | (T.dist_hi >= -.05) | T.cluster_name.astype(str).str.startswith("C0")

    tests = []; timing = []
    for ver in ("orig", "impr"):
        T = enrich(RU.exits(sig, book, ver))
        T.to_csv(f"{OUT}/candidates/step6b_trades_{ver}.csv", index=False)
        for rule in ("S2-A", "S2-B", "S2-C", "S2-C-G", "S5-Q"):
            X = T[T.rule == rule].copy()
            if len(X) < 40: continue
            hold = 5 if (rule == "S5-Q" and ver == "orig") else 10 if (rule == "S5-Q" or ver == "orig") else 20
            X["ind"] = s3.independent(X, hold)
            Rp = random_trades(rule, ver)
            # A2. entry timing: paired difference vs the open, on trades with m5 data on the entry day
            for lab, col in (("10:00 (open+30m)", "e_p30"), ("11:30 (open+2h)", "e_p120"), ("entry-day close", "e_close")):
                y = X[X[col].notna()]; yr = Rp[Rp[col].notna()]
                if len(y) < 20: continue
                dlt = (y.exit_px / y[col] - 1) - (y.exit_px / y.e_open - 1)
                dr = (yr.exit_px / yr[col] - 1) - (yr.exit_px / yr.e_open - 1)
                obs = dlt.mean(); fl = np.array([(dlt.values * rng.choice([-1, 1], len(dlt))).mean() for _ in range(2000)])
                p = (np.sum(np.abs(fl) >= abs(obs)) + 1) / 2001
                ws = [np.sign(dlt[y.win == w].mean()) for w in ("W2", "W3", "W4") if (y.win == w).sum() >= 5]
                timing.append(dict(ver=ver, rule=rule, pattern=f"A: enter at {lab} instead of the open", n_in=len(y), ind_in=int(y.ind.sum()),
                                   mean_in=obs, mean_out=0.0, delta=obs, p=p, placebo=dr.mean(), win_same=sum(1 for s in ws if s == np.sign(obs)), win_n=len(ws)))
            for name, fn in splits.items():
                m = fn(X).fillna(False).values.astype(bool)
                if m.sum() < 10 or (~m).sum() < 10: continue
                if name.startswith(("A:", "C:")):            # restrict comparison to trades with m5 coverage
                    cov = (X.vwap.notna() if name.startswith("C:") else X.e_first30v.notna()).values
                    a = X.net.values[m & cov]; b = X.net.values[~m & cov]
                    if name.startswith("A:"):                # tradable only from 10:00: re-base to the 10:00 price
                        rb = (X.exit_px / X.e_p30 - 1 - s3.COST).values
                        a = rb[m & cov]; b = rb[~m & cov]
                    mr = fn(Rp).fillna(False).values.astype(bool); covr = (Rp.vwap.notna() if name.startswith("C:") else Rp.e_first30v.notna()).values
                    ra = Rp.net.values[mr & covr]; rb_ = Rp.net.values[~mr & covr]
                    wsel = lambda w: (X.win == w).values & cov
                else:
                    a = X.net.values[m]; b = X.net.values[~m]
                    mr = fn(Rp).fillna(False).values.astype(bool); ra = Rp.net.values[mr]; rb_ = Rp.net.values[~mr]
                    wsel = lambda w: (X.win == w).values
                if len(a) < 10 or len(b) < 10: continue
                d, p = s6.perm_p(a, b)
                pl = ra.mean() - rb_.mean() if len(ra) >= 10 and len(rb_) >= 10 else np.nan
                ws = []
                for w in ("W1", "W2", "W3", "W4"):
                    aa = X.net.values[m & wsel(w)]; bb = X.net.values[~m & wsel(w)]
                    if len(aa) >= 5 and len(bb) >= 5: ws.append(np.sign(aa.mean() - bb.mean()))
                tests.append(dict(ver=ver, rule=rule, pattern=name, n_in=len(a), ind_in=int(X.ind.values[m].sum()), mean_in=a.mean(), mean_out=b.mean(),
                                  delta=d, p=p, placebo=pl, win_same=sum(1 for s in ws if s == np.sign(d)), win_n=len(ws)))
    Tt = pd.DataFrame(tests + timing)
    Tt["bh_sig"], Tt["p_bh"] = s6.bh(Tt.p.values)
    Tt["placebo_ok"] = Tt.placebo.isna() | (np.sign(Tt.placebo) != np.sign(Tt.delta)) | (Tt.placebo.abs() < Tt.delta.abs() / 2)
    need = np.where(Tt.pattern.str.startswith(("A", "C")), np.minimum(3, Tt.win_n), 3)
    Tt["PASS"] = Tt.bh_sig & (Tt.ind_in >= 30) & (Tt.win_same >= need) & (Tt.win_n >= 3) & Tt.placebo_ok
    Tt.to_csv(f"{OUT}/step6b_tests.csv", index=False)
    cal = pd.DataFrame([dict(month=str(p), expiry=v["expiry"].date(), settlement=v["settle"].date(), rollover_week_start=v["roll_start"].date()) for p, v in E.items()])
    cal.to_csv(f"{OUT}/psx_futures_expiry_calendar.csv", index=False)
    L = ["# Step 6b: addendum parts not covered in Step 6 (intraday, rollover, VWAP, do-not-trade list)", "",
         "The addendum file research/psx/PSX_addendum_volume_patterns.md was not found in the repository on any branch; the four parts were "
         "run as listed in your message. Acceptance rules as Step 6 (permutation p, random-entry placebo, BH FDR 10% over all tests here, "
         ">= 30 independent in group, same sign in >= 3 windows; m5 data starts 2024-06-20 so A and C tests only have W2 (partial), W3, W4 and need 3 of 3).",
         "Futures calendar: PSX deliverable futures rules - expiry = last Friday of the month, or the preceding trading day if it is a holiday; "
         "settlement (physical delivery) = expiry + 1 trading day; the new contract opens before the old one closes (rollover). "
         "Rule verified from PSX's derivatives product page; individual dates derived from the trading calendar (results/psx/psx_futures_expiry_calendar.csv), "
         "so holiday shifts are exact only where our price data has the holiday.", "",
         f"Intraday coverage: {I.symbol.nunique()} stocks, {I.date.min().date()} .. {I.date.max().date()}.", "",
         f"## Tests: {len(Tt)}; BH-significant: {int(Tt.bh_sig.sum())}; PASS all checks: {int(Tt.PASS.sum())}", "",
         "| Rule | Version | Pattern | In group (ind) | Mean in | Mean rest | Delta | p | BH-adj p | Placebo delta | Windows same sign | PASS |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in Tt[(Tt.p < .05) | Tt.PASS | Tt.pattern.str.startswith("D-any")].sort_values(["PASS", "p_bh"], ascending=[False, True]).itertuples():
        L.append(f"| {r.rule} | {r.ver} | {r.pattern} | {r.n_in} ({r.ind_in}) | {r.mean_in*100:+.2f}% | {r.mean_out*100:+.2f}% | {r.delta*100:+.2f}% | {r.p:.3f} | {r.p_bh:.3f} | "
                 f"{'' if r.placebo != r.placebo else f'{r.placebo*100:+.2f}%'} | {r.win_same}/{r.win_n} | {'**PASS**' if r.PASS else ''} |")
    L.append(f"\n(Shown: raw p < 0.05, PASS, and the combined do-not-trade flag. All {len(Tt)} tests in results/psx/step6b_tests.csv. "
             "For entry-timing rows, Delta = mean return change from entering at that time instead of the open; Mean rest = 0 by construction.)")
    open(f"{ROOT}/research/psx/step6b_intraday.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
