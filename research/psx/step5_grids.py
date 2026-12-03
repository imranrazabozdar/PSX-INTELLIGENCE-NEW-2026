"""Step 5 (5B) on the 4 candidates: stop x target x time x volume grids with plateau checks, S5-Q disaster stops,
tail risk, Monte Carlo drawdowns and position sizing. S2-A split by MTS eligibility and liquidity. Pre-holdout only."""
import argparse, glob, os, sys
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import step3_drift_meanrev as s3

ROOT, CUT = s3.ROOT, s3.CUT
CAND = f"{ROOT}/results/psx/candidates"
rng = np.random.default_rng(11)


def pf(r):
    return r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.inf


def summarize(Y, hold):
    if len(Y) == 0: return None
    Y = Y.copy(); Y["ind"] = s3.independent(Y, hold)
    r = Y.net.values
    w = {wn: Y[Y.win == wn].net.mean() for wn in ("W1", "W2", "W3", "W4")}
    return dict(n=len(Y), ind=int(Y.ind.sum()), win=(r > 0).mean(), exp=r.mean(), pf=pf(r), alpha=r.mean() - Y.kse.mean(),
                wpos=sum(1 for v in w.values() if v == v and v > 0), **w)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True); D = ap.parse_args(argv).data
    os.makedirs(CAND, exist_ok=True)
    px, k, R, B, bm, fipi, mts, ev = s3.load(D)
    book = s3.Book(px, k)
    # ATR14 (fraction of close) per symbol/date
    px["tr"] = np.maximum(px.high - px.low, np.maximum((px.high - px.prev).abs(), (px.low - px.prev).abs()))
    px["atr"] = px.groupby("symbol").tr.transform(lambda s: s.rolling(14, min_periods=10).mean()) / px.close
    atr = px.set_index(["symbol", "date"]).atr
    mts_syms = set()
    for f in glob.glob(f"{ROOT}/data/nccpl/mts_open/*.csv"):
        if os.path.getsize(f): mts_syms |= set(pd.read_csv(f, usecols=["symbol"]).symbol)

    E = pd.read_pickle(f"{D}/s2_events.pkl")
    sets = {"S2-A": E[(E.regime == "Bull") & (E.yoy == ">+25%")], "S2-B": E[(E.bucket == "FOLLOWER") & (E.yoy == ">+25%")],
            "S2-C": E[E.qoq == "turn to profit"]}
    # S5-Q signals (same definition as Step 4)
    px["r3"] = px.groupby("symbol").close.transform(lambda s: s / s.shift(3) - 1)
    px["r5"] = px.groupby("symbol").close.transform(lambda s: s / s.shift(5) - 1)
    px["reg"] = R.regime.reindex(px.date).values
    bmk = {(r.symbol, r.meeting_date + pd.Timedelta(days=d)) for r in bm.itertuples() for d in range(3)}
    px["news"] = [(s, d) in bmk for s, d in zip(px.symbol, px.date)]
    px["excl5"] = (px.ex_day | px.event_day).groupby(px.symbol).transform(lambda s: s.rolling(5, min_periods=1).max().astype(bool))
    m = (~px.excl5) & (px.to20 >= 5e6) & px.reg.isin(["Bull", "Neutral"]) & ~px.news & ~px.dn_lock_hist & (px.rvol < 2) & \
        ((px.ret <= -.07) | (px.r3 <= -.10) | (px.r5 <= -.15))
    rows = []
    for r in px[m].itertuples():
        a = book.s[r.symbol]; i = a["idx"].get(np.datetime64(r.date))
        if i is None or i + 1 >= len(a["d"]): continue
        look = 1 if r.ret <= -.07 else 3 if r.r3 <= -.10 else 5
        rows.append(dict(symbol=r.symbol, sig=r.date, entry=pd.Timestamp(a["d"][i + 1]), i=i + 1, close=r.close,
                         drop_hi=a["c"][max(0, i - look)], rvol=r.rvol, liq=str(r.liq), regime=r.reg, atr=r.atr))
    Q = pd.DataFrame(rows)
    for nm, S in sets.items():
        sets[nm] = S.assign(atr=[atr.get((s, d), np.nan) for s, d in zip(S.symbol, S.sig)])

    L = ["# Step 5 (5B): grids, plateau checks, tail risk and sizing for the 4 candidates", "",
         f"Pre-holdout data to {CUT.date()}; costs 0.15% per side; entry next open; exits on locked-down bars fill next open. "
         "Window columns = expectancy per out-of-sample window (W1..W4). 'Windows +' = number of the 4 windows with positive expectancy. "
         "Plateau check: for the chosen cell, every neighbouring cell (one step in any single dimension) is listed; a plateau means "
         "neighbours stay positive and keep most of the edge, not a lone peak.", ""]

    def run(name, S, stop, tgt, hold, vol):
        sub = S if vol == "any" else S[S.rvol < 1] if vol == "rvol<1" else S[(S.rvol >= 1) & (S.rvol < 2)] if vol == "rvol 1-2" else S[S.rvol >= 2]
        res = []
        for r in sub.itertuples():
            st = stop
            if isinstance(stop, str) and stop.endswith("ATR"):
                if r.atr != r.atr: res.append(None); continue
                st = float(stop[0]) * r.atr
            if name == "S5-Q":
                tp = (r.close + tgt * (r.drop_hi - r.close)) if tgt else None
                res.append(book.trade(r.symbol, r.i, hold, stop=st, tgt_px=tp))
            else:
                res.append(book.trade(r.symbol, r.i, hold, stop=st, target=tgt))
        Y = sub.assign(net=[t[0] if t else np.nan for t in res], kse=[t[1] if t else np.nan for t in res],
                       days=[t[2] if t else np.nan for t in res]).dropna(subset=["net"])
        Y["win"] = [s3.window_of(d) for d in Y.entry]
        return Y

    GRID = {"S2": dict(stop=[None, .05, .08, .12, "2ATR", "3ATR"], tgt=[None, .05, .10, .15], hold=[5, 10, 20], vol=["any", "rvol<1", "rvol 1-2", "rvol>=2"]),
            "S5-Q": dict(stop=[None, .10, .15, "2ATR", "3ATR"], tgt=[.25, .5, .75, 1.0, None], hold=[3, 5, 10], vol=["any", "rvol<1", "rvol 1-2"])}
    BASE = {"S2-A": (None, None, 10, "any"), "S2-B": (None, None, 10, "any"), "S2-C": (None, None, 10, "any"), "S5-Q": (None, .5, 5, "any")}
    lab = lambda v: "none" if v is None else (f"{v*100:.0f}%" if isinstance(v, float) else str(v))
    allsets = dict(sets); allsets["S5-Q"] = Q
    best_cfg = {}
    for name, S in allsets.items():
        G = GRID["S5-Q" if name == "S5-Q" else "S2"]
        recs = []
        for st in G["stop"]:
            for tg in G["tgt"]:
                for h in G["hold"]:
                    for v in G["vol"]:
                        Y = run(name, S, st, tg, h, v); s = summarize(Y, h)
                        if s: recs.append(dict(stop=lab(st), tgt=lab(tg), hold=h, vol=v, **s))
        T = pd.DataFrame(recs); T.to_csv(f"{CAND}/{name}_grid.csv", index=False)
        ok = T[(T.ind >= 30)]
        L += ["", f"## {name}: grid ({len(T)} cells; {len(ok)} with >= 30 independent cases)", "",
              f"Cells with positive expectancy: {(ok.exp > 0).mean()*100:.0f}%; positive in all 4 windows: {(ok.wpos == 4).mean()*100:.0f}%.", "",
              "Top 8 cells by expectancy (>= 30 independent cases, positive in >= 3 windows):", "",
              "| Stop | Target | Time exit | Volume | Trades / ind | Win rate | Expectancy | Profit factor | Alpha vs KSE | W1 | W2 | W3 | W4 | Windows + |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        fr = lambda r: (f"| {r.stop} | {r.tgt} | {r.hold}d | {r.vol} | {r.n} / {r.ind} | {r.win*100:.0f}% | {r.exp*100:+.2f}% | {r.pf:.2f} | {r.alpha*100:+.2f}% | "
                        + " | ".join("" if v != v else f"{v*100:+.1f}%" for v in (r.W1, r.W2, r.W3, r.W4)) + f" | {r.wpos} |")
        for r in ok[ok.wpos >= 3].sort_values("exp", ascending=False).head(8).itertuples(): L.append(fr(r))
        # marginal views
        for dim in ("stop", "tgt", "hold", "vol"):
            mg = ok.groupby(dim).agg(cells=("exp", "size"), mean_exp=("exp", "mean"), pos=("exp", lambda x: (x > 0).mean()), all4=("wpos", lambda x: (x == 4).mean()))
            L.append(f"- By {dim}: " + "; ".join(f"{i}: {r.mean_exp*100:+.2f}% avg, {r.pos*100:.0f}% of cells positive, {r.all4*100:.0f}% all-4-windows" for i, r in mg.iterrows()))
        # plateau around base
        b = BASE[name]; bl = dict(stop=lab(b[0]), tgt=lab(b[1]), hold=b[2], vol=b[3])
        base = T[(T.stop == bl["stop"]) & (T.tgt == bl["tgt"]) & (T.hold == bl["hold"]) & (T.vol == bl["vol"])]
        L += ["", f"Plateau check around the Step-3 rule (stop {bl['stop']}, target {bl['tgt']}, {bl['hold']}d, volume {bl['vol']}):", "",
              "| Cell | Trades / ind | Win rate | Expectancy | Profit factor | W1 | W2 | W3 | W4 | Windows + |", "|---|---|---|---|---|---|---|---|---|---|"]
        neigh = [("BASE", base)]
        for dim, vals in (("stop", [lab(x) for x in G["stop"]]), ("tgt", [lab(x) for x in G["tgt"]]), ("hold", G["hold"])):
            idx = vals.index(bl[dim])
            for j in (idx - 1, idx + 1):
                if 0 <= j < len(vals):
                    q = dict(bl); q[dim] = vals[j]
                    neigh.append((f"{dim} -> {vals[j]}", T[(T.stop == q["stop"]) & (T.tgt == q["tgt"]) & (T.hold == q["hold"]) & (T.vol == q["vol"])]))
        npos = 0; nn = 0
        for nm2, c in neigh:
            if not len(c): continue
            r = c.iloc[0]
            if nm2 != "BASE": nn += 1; npos += r.exp > 0
            L.append(f"| {nm2} | {r.n} / {r.ind} | {r.win*100:.0f}% | {r.exp*100:+.2f}% | {r.pf:.2f} | " +
                     " | ".join("" if v != v else f"{v*100:+.1f}%" for v in (r.W1, r.W2, r.W3, r.W4)) + f" | {r.wpos} |")
        L.append(f"- Neighbours positive: {npos} of {nn}.")
        best_cfg[name] = b

    # ---------------- S2-A split by MTS eligibility and liquidity
    A = run("S2-A", sets["S2-A"], None, None, 10, "any")
    A["mts"] = np.where(A.symbol.isin(mts_syms), "MTS-eligible", "not MTS-eligible")
    L += ["", "## S2-A split: margin-eligible vs not, and by liquidity (10-day hold, no stop)", "",
          "MTS eligibility = the symbol appears in any NCCPL MTS open-position file (2024-2026); applied to the whole period as a static label.", "",
          "| Group | Trades / ind | Win rate | Expectancy | Profit factor | Alpha vs KSE | Median daily turnover (PKR m) | W1 | W2 | W3 | W4 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    tom = px.set_index(["symbol", "date"]).to20
    A["to20"] = [tom.get((s, d), np.nan) for s, d in zip(A.symbol, A.sig)]
    for g, y in list(A.groupby("mts")) + list(A.groupby("liq")) + list(A.groupby(["mts", "liq"])):
        s = summarize(y, 10)
        note = " (insufficient, <30)" if s["ind"] < 30 else ""
        L.append(f"| {g if isinstance(g, str) else ' · '.join(g)}{note} | {s['n']} / {s['ind']} | {s['win']*100:.0f}% | {s['exp']*100:+.2f}% | {s['pf']:.2f} | {s['alpha']*100:+.2f}% | "
                 f"{y.to20.median()/1e6:.0f} | " + " | ".join("" if s[w] != s[w] else f"{s[w]*100:+.1f}%" for w in ("W1", "W2", "W3", "W4")) + " |")

    # ---------------- trade lists
    finals = {}
    for name, S in allsets.items():
        b = best_cfg[name]; Y = run(name, S, *b)
        Y = Y.drop(columns=[c for c in ("i",) if c in Y.columns])
        Y.to_csv(f"{CAND}/{name}_trades.csv", index=False); finals[name] = Y

    # ---------------- S5-Q tail risk + disaster stops
    L += ["", "## S5-Q tail risk: disaster stops (target 50% retrace, 5-day time exit, all quiet drops)", "",
          "| Disaster stop | Trades | Win rate | Expectancy | Profit factor | Worst trade | Worst 5 consecutive trades (sum) | W1 | W2 | W3 | W4 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    tails = {}
    for st in (None, .10, .15, "2ATR", "3ATR"):
        Y = run("S5-Q", Q, st, .5, 5, "any").sort_values("entry"); tails[lab(st)] = Y
        r = Y.net.values; w5 = pd.Series(r).rolling(5).sum().min()
        L.append(f"| {lab(st)} | {len(Y)} | {(r>0).mean()*100:.0f}% | {r.mean()*100:+.2f}% | {pf(r):.2f} | {r.min()*100:.1f}% ({Y.loc[Y.net.idxmin(),'symbol']} {Y.loc[Y.net.idxmin(),'entry'].date()}) | "
                 f"{w5*100:.1f}% | " + " | ".join(f"{Y[Y.win==w].net.mean()*100:+.1f}%" for w in ("W1", "W2", "W3", "W4")) + " |")

    # ---------------- Monte Carlo drawdown + sizing (weekly portfolio returns, 4-week block bootstrap, 1 year)
    def mc(Y, f, sims=4000, weeks=52):
        wk = Y.assign(w=Y.entry.dt.to_period("W")).groupby("w").net.sum()
        allw = pd.period_range(Y.entry.min(), Y.entry.max(), freq="W")
        wk = wk.reindex(allw, fill_value=0).values * f
        nb = weeks // 4; dd = np.empty(sims); ret = np.empty(sims)
        for s in range(sims):
            st = rng.integers(0, len(wk) - 4, nb)
            seq = np.concatenate([wk[a:a + 4] for a in st])
            eq = np.cumprod(1 + seq); peak = np.maximum.accumulate(np.r_[1, eq])[1:]
            dd[s] = (eq / peak - 1).min(); ret[s] = eq[-1] - 1
        return np.percentile(-dd, [5, 50, 95]), np.median(ret)

    L += ["", "## Monte Carlo drawdowns and position size", "",
          "Method: trades grouped into calendar weeks (all trades entered that week added together, so same-week losses cluster), weeks resampled "
          "in 4-week blocks to keep streaks, 4,000 one-year paths. Position size f = fraction of equity per trade; concurrent trades each take f. "
          "Suggested size = largest f (0.5% steps) with the 95th-percentile one-year drawdown under 15%.", "",
          "| Candidate (exit rule) | Trades per year | Max concurrent (observed) | Suggested size per trade | DD 5th / 50th / 95th pct at that size | Median 1-year return at that size |", "|---|---|---|---|---|---|"]
    mc_sets = dict(finals); mc_sets["S5-Q + 15% disaster stop"] = tails["15%"]; mc_sets["S5-Q + 3ATR disaster stop"] = tails["3ATR"]
    for name, Y in mc_sets.items():
        yrs = (Y.entry.max() - Y.entry.min()).days / 365.25
        ex = Y.entry + pd.to_timedelta(Y.days * 1.45, unit="D")
        conc = max(((Y.entry <= d) & (ex > d)).sum() for d in Y.entry)
        best = None
        for f in np.arange(0.005, 0.205, 0.005):
            p, mr = mc(Y, f, sims=1500)
            if p[2] < 0.15: best = (f, p, mr)
            else: break
        if best:
            p, mr = mc(Y, best[0])
            L.append(f"| {name} | {len(Y)/yrs:.0f} | {conc} | {best[0]*100:.1f}% | {p[0]*100:.1f}% / {p[1]*100:.1f}% / {p[2]*100:.1f}% | {mr*100:+.1f}% |")
        else:
            L.append(f"| {name} | {len(Y)/yrs:.0f} | {conc} | < 0.5% | | |")

    open(f"{ROOT}/research/psx/step5_grids.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
