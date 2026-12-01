"""Integrated, realistic backtest of everything found so far.

Entry fingerprints (from fingerprint_miner):
  SQUEEZE   atr_contracting & brk_hi40 & big_up_day
  INSIDE    higher_low & big_up_day & inside_day
  IGNITION  gap_up & ema_stack_bull & circuit_up
  SPRING    spring_recent15 & brk_hi20 & rvol_ge2 & strong_close
  RELIEF    market relief day (>=90% liquid stocks up after a >=10% 10-day market fall)
            & stock up >=5% & above EMA50

Context filters -- all KNOWN AT THE SIGNAL CLOSE (no look-ahead):
  kse_ok      KSE-100 not in BEAR regime (close<EMA50<EMA200)
  sec_lag     stock's PSX sector lagged KSE-100 by >=3% over the last 20 days
  no_exdate   no announced ex-date (dividend/bonus/right) inside the next 28 days
              (only board meetings already held on/before the signal date count)
  no_results  no results board meeting in the next 7 days (notices go out ~7 days ahead)
  indep       stock's 120-day correlation with the market < 0.5
  no_inquiry  no PSX "unusual movement" reply in the prior 30 days (needs Investify
              titles; only Jul-2025+, treated as pass where unknown)

Execution realism:
  entry = next day's open; skipped if that open is locked at the +10% upper circuit
  (open == high and >= prev close * 1.095); round-trip cost 0.35%; stop -10%,
  target +20%, max hold 20 bars, stop checked before target on the same bar;
  cash dividends paid inside the hold are added back (face value Rs 10 assumed).

Walk-forward: every filter combination is ranked on TRAIN (<2025) and the chosen
one is reported on TEST (2025-2026) which never influenced the choice.

Usage:
  python analysis/integrated_backtest.py --prices P --indices I --meetings M \
      [--titles T] [--watchlist W] [--out results.csv]
"""
import argparse, itertools, sys, os
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from fingerprint_miner import signs_for_symbol

COST, STOP, TARGET, HOLD = 0.0035, 0.10, 0.20, 20
FILTERS = ["kse_ok", "sec_lag", "no_exdate", "no_results", "indep", "no_inquiry"]
SPLIT = pd.Timestamp("2025-01-01")


def load(a):
    px = pd.read_csv(a.prices, parse_dates=["date"]).sort_values(["symbol", "date"])
    for c in "open high low close volume".split():
        px[c] = pd.to_numeric(px[c])
    idx = pd.read_csv(a.indices, parse_dates=["date"]); idx["symbol"] = idx.symbol.str.strip()
    bm = pd.read_csv(a.meetings, parse_dates=["meeting_date", "ex_date"])
    tit = pd.read_csv(a.titles, parse_dates=["date"]) if a.titles and os.path.exists(a.titles) else None
    return px, idx, bm, tit


def market_context(px, idx, f):
    k = idx[idx.symbol == "KSE 100"].set_index("date").close
    K = pd.DataFrame({"k": k})
    e50, e200 = k.ewm(span=50).mean(), k.ewm(span=200).mean()
    K["kse_bear"] = (k < e50) & (e50 < e200)
    K["k_r20"] = k / k.shift(20) - 1
    liq = f[f.turn20 >= 5e7]
    m = liq.groupby("date").agg(med=("ret1", "median"), adv=("ret1", lambda x: (x > 0).mean()))
    m["idx"] = (1 + m.med.fillna(0)).cumprod()
    m["dd10"] = m.idx / m.idx.rolling(10).max() - 1
    m["relief"] = (m.adv >= 0.9) & (m.dd10.shift(1) <= -0.10)
    return K, m


def sector_lag(px, bm, K):
    sec = bm.dropna(subset=["sector"]).groupby("symbol").sector.agg(lambda s: s.mode()[0])
    p = px.copy(); p["ret"] = p.groupby("symbol").close.pct_change().clip(-.15, .15)
    p["sector"] = p.symbol.map(sec)
    SI = p.dropna(subset=["sector"]).groupby(["sector", "date"]).ret.median().unstack(0)
    SC = (1 + SI.fillna(0)).cumprod()
    rel = (SC / SC.shift(20) - 1).sub(K.k_r20.reindex(SC.index), axis=0)
    return sec, rel


def calendar_flags(sig, bm):
    """no_exdate / no_results using only meetings known at signal time."""
    bm = bm.dropna(subset=["meeting_date"])
    g = {s: d for s, d in bm.groupby("symbol")}
    ne, nr = [], []
    for s, d in zip(sig.symbol.values, sig.date.values):
        b = g.get(s)
        if b is None:
            ne.append(True); nr.append(True); continue
        d = pd.Timestamp(d)
        known = b[b.meeting_date <= d]
        ex = known[(known.ex_date > d) & (known.ex_date <= d + pd.Timedelta(days=28)) &
                   ((known.dividend.fillna(0) > 0) | (known.bonus.fillna(0) > 0) | (known.right.fillna(0) > 0))]
        ne.append(len(ex) == 0)
        up = b[(b.meeting_date > d) & (b.meeting_date <= d + pd.Timedelta(days=7))]
        nr.append(len(up) == 0)
    return np.array(ne), np.array(nr)


def inquiry_flag(sig, tit):
    if tit is None:
        return np.ones(len(sig), bool), np.zeros(len(sig), bool)
    q = tit[tit.title.str.contains("unusual|movement", case=False, na=False)]
    g = {s: d.date.values for s, d in q.groupby("symbol")}
    covered = sig.date >= pd.Timestamp("2025-07-01")
    ok = []
    for s, d in zip(sig.symbol.values, sig.date.values):
        v = g.get(s)
        ok.append(v is None or not ((v <= d) & (v > d - np.timedelta64(30, "D"))).any())
    return np.array(ok), covered.values


def simulate(sig, px, bm):
    """realistic trade per signal row -> net return or NaN if not executable."""
    divs = bm[(bm.dividend.fillna(0) > 0) & bm.ex_date.notna()][["symbol", "ex_date", "dividend"]]
    dv = {s: d for s, d in divs.groupby("symbol")}
    P = {s: g.reset_index(drop=True) for s, g in px.groupby("symbol")}
    pos = {s: {d: i for i, d in enumerate(g.date)} for s, g in P.items()}
    out, held = [], []
    for s, d in zip(sig.symbol.values, sig.date.values):
        g = P[s]; i = pos[s].get(pd.Timestamp(d))
        if i is None or i + 1 >= len(g):
            out.append(np.nan); held.append(np.nan); continue
        o, h, prevc = g.open[i + 1], g.high[i + 1], g.close[i]
        if o <= 0 or (o >= h and o >= prevc * 1.095):          # locked upper circuit: cannot buy
            out.append(np.nan); held.append(np.nan); continue
        r, n = None, 0
        for j in range(i + 1, min(i + 1 + HOLD, len(g))):
            n += 1
            if g.low[j] <= o * (1 - STOP): r = -STOP; break
            if g.high[j] >= o * (1 + TARGET): r = TARGET; break
        if r is None:
            if i + HOLD >= len(g):
                out.append(np.nan); held.append(np.nan); continue      # not finished yet
            r = g.close[min(i + HOLD, len(g) - 1)] / o - 1
        exit_date = g.date[min(i + n, len(g) - 1)]
        b = dv.get(s)
        if b is not None:
            paid = b[(b.ex_date > pd.Timestamp(d)) & (b.ex_date <= exit_date)].dividend.sum()
            r += paid / 100 * 10 / o
        out.append(r - COST); held.append(n)
    return np.array(out), np.array(held)


def stats(x):
    x = pd.Series(x).dropna()
    if len(x) == 0:
        return dict(n=0, win=np.nan, avg=np.nan, pf=np.nan)
    pf = x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
    return dict(n=len(x), win=(x > 0).mean(), avg=x.mean() * 100, pf=pf)


def portfolio(tr, slots=5):
    """equal-weight, max `slots` concurrent positions, first-come; returns CAGR, maxDD."""
    tr = tr.dropna(subset=["net"]).sort_values("date")
    eq, cash_free, open_ = 1.0, [], []
    curve = []
    for d, g in tr.groupby("date"):
        open_ = [p for p in open_ if p[0] > d]
        for _, r in g.iterrows():
            if len(open_) >= slots: break
            eq *= 1 + r.net / slots
            open_.append((d + pd.Timedelta(days=int(r.held * 1.4) + 1),))
        curve.append((d, eq))
    if not curve:
        return np.nan, np.nan
    c = pd.Series(dict(curve)); yrs = max((c.index[-1] - c.index[0]).days / 365.25, 0.5)
    return c.iloc[-1] ** (1 / yrs) - 1, (c / c.cummax() - 1).min()


def main():
    ap = argparse.ArgumentParser()
    for k in ("prices", "indices", "meetings"): ap.add_argument("--" + k, required=True)
    ap.add_argument("--titles"); ap.add_argument("--watchlist"); ap.add_argument("--out")
    ap.add_argument("--min-turnover", type=float, default=2e6)
    a = ap.parse_args()
    px, idx, bm, tit = load(a)
    f = pd.concat([signs_for_symbol(g) for _, g in px.groupby("symbol")], ignore_index=True)
    f = f[f.valid & (f.turn20 >= a.min_turnover)]
    K, M = market_context(px, idx, f)
    sec, rel = sector_lag(px, bm, K)
    f = f.merge(M[["relief", "med"]], left_on="date", right_index=True, how="left")
    rho = (f[["symbol", "date", "ret1", "med"]].sort_values(["symbol", "date"])
           .groupby("symbol", group_keys=False)
           .apply(lambda g: g.ret1.rolling(120, min_periods=80).corr(g.med)))
    f["rho"] = rho.reindex(f.index)
    trig = {
        "SQUEEZE": f.atr_contracting & f.brk_hi40 & f.big_up_day,
        "INSIDE": f.higher_low & f.big_up_day & f.inside_day,
        "IGNITION": f.gap_up & f.ema_stack_bull & f.circuit_up,
        "SPRING": f.spring_recent15 & f.brk_hi20 & f.rvol_ge2 & f.strong_close,
        "RELIEF": f.relief.fillna(False) & f.big_up_day & f.above_ema50,
    }
    rows = []
    for name, m in trig.items():
        s = f[m.values][["symbol", "date", "rho"]].copy(); s["rule"] = name
        s = s.sort_values(["symbol", "date"])
        s = s[s.groupby("symbol").date.diff().dt.days.fillna(999) > 28]
        rows.append(s)
    sig = pd.concat(rows, ignore_index=True)
    sig["kse_ok"] = ~sig.date.map(K.kse_bear).fillna(False).astype(bool)
    sig["sector"] = sig.symbol.map(sec)
    sig["sec_lag"] = [bool(rel.at[d, s] <= -0.03) if (s in rel and d in rel.index and pd.notna(rel.at[d, s])) else False
                      for s, d in zip(sig.sector, sig.date)]
    sig["no_exdate"], sig["no_results"] = calendar_flags(sig, bm)
    sig["indep"] = sig.rho < 0.5
    sig["no_inquiry"], sig["inq_covered"] = inquiry_flag(sig, tit)
    sig["net"], sig["held"] = simulate(sig, px, bm)
    sig = sig.dropna(subset=["net"])
    wl = set(open(a.watchlist).read().split()) if a.watchlist else None
    universes = {"DATABASE (all)": sig}
    if wl: universes["WATCHLIST"] = sig[sig.symbol.isin(wl)]
    pd.set_option("display.width", 220)
    report = []
    for uname, U in universes.items():
        print(f"\n################  {uname}: {U.symbol.nunique()} symbols, {len(U)} executable trades  ################")
        for rule, R in U.groupby("rule"):
            tr, te = R[R.date < SPLIT], R[R.date >= SPLIT]
            base_tr, base_te = stats(tr.net), stats(te.net)
            best = None
            for k in range(0, 4):
                for combo in itertools.combinations(FILTERS, k):
                    mtr = np.ones(len(tr), bool)
                    for c in combo: mtr &= tr[c].values
                    st = stats(tr.net[mtr])
                    if st["n"] < 15: continue
                    score = st["avg"] * np.sqrt(st["n"])          # reward edge AND sample size
                    if best is None or score > best[0]: best = (score, combo, st)
            if best is None:
                print(f"{rule:9} too few train trades"); continue
            combo = best[1]; mte = np.ones(len(te), bool)
            for c in combo: mte &= te[c].values
            st_te = stats(te.net[mte])
            cagr, mdd = portfolio(te[mte])
            line = dict(universe=uname, rule=rule, filters=" + ".join(combo) or "(none)",
                        train_n=best[2]["n"], train_win=best[2]["win"], train_avg=best[2]["avg"],
                        base_test_n=base_te["n"], base_test_win=base_te["win"], base_test_avg=base_te["avg"],
                        test_n=st_te["n"], test_win=st_te["win"], test_avg=st_te["avg"], test_pf=st_te["pf"],
                        test_port_cagr=cagr, test_port_maxdd=mdd)
            report.append(line)
            print(f"{rule:9} chosen on train: [{line['filters']}]  train {best[2]['n']} tr {best[2]['win']:.0%} {best[2]['avg']:+.1f}%"
                  f"  |  TEST no-filter {base_te['n']} tr {base_te['win']:.0%} {base_te['avg']:+.1f}%"
                  f"  ->  TEST filtered {st_te['n']} tr {st_te['win']:.0%} {st_te['avg']:+.1f}% PF {st_te['pf']:.2f}"
                  f"  | 5-slot portfolio CAGR {cagr:+.0%} maxDD {mdd:.0%}")
        print("\n  single-filter effect on ALL rules pooled (2022-2026):")
        for c in FILTERS:
            a1, a0 = stats(U.net[U[c]]), stats(U.net[~U[c]])
            print(f"   {c:11} pass {a1['n']:4} {a1['win']:.0%} {a1['avg']:+.1f}%   fail {a0['n']:4} "
                  f"{a0['win'] if a0['n'] else float('nan'):.0%} {a0['avg'] if a0['n'] else float('nan'):+.1f}%")
    k = idx[idx.symbol == "KSE 100"].set_index("date").close
    kk = k[k.index >= SPLIT]
    print(f"\nKSE-100 over TEST period: {kk.iloc[-1]/kk.iloc[0]-1:+.0%} "
          f"({(kk.iloc[-1]/kk.iloc[0])**(365.25/(kk.index[-1]-kk.index[0]).days)-1:+.0%} a year), "
          f"maxDD {(kk/kk.cummax()-1).min():.0%}")
    if a.out:
        pd.DataFrame(report).to_csv(a.out, index=False)
        sig.to_csv(a.out.replace(".csv", "_trades.csv"), index=False)


if __name__ == "__main__":
    main()
