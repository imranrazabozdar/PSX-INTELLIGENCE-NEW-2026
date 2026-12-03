"""Line construction (overlap rule, M3 R:R filter, rule-based combined), costs and metrics."""
import numpy as np, pandas as pd

TICK = 0.01
KEY = ["strat", "stack", "var", "target", "hold", "side", "dir"]


def net_r(T, cost=0.0015):
    return T.R_gross - (cost * (T.ent_abs + T.ex_abs) + TICK * (T.slip_e + T.slip_x)) / T.R_px


def build(T):
    """Expand into strategy lines: dir a (clear trend only) / b (fallback allowed); M3 R:R filter; COMB line."""
    T = T[T.R_px >= 2 * TICK - 1e-9].copy()          # untradeable: stop closer than 2 ticks to entry
    T["setup"] = T.symbol + "|" + T.side + "|" + T["stack"] + "|" + T.date.astype(str) + "|" + T.level + "|" + T.break_ts.astype(str)
    m3 = T["var"] == "M3"; T["rr_removed"] = m3 & (T.rr_hod < 1.0)
    rr_removed = T[T.rr_removed & (T.target == "2R") & (T.hold == 1)].setup.nunique()
    T = T[~T.rr_removed]
    B = T[T.strat == "B"]
    if B.empty:
        a = T[T.dmode == "clear"].assign(dir="a"); b = T.assign(dir="b")
        return pd.concat([a, b], ignore_index=True), rr_removed
    B = B.assign(_a=B.agg_ema.astype(bool) | (B.rs == True) | B.highvol.astype(bool) | (B.side == "short"),
                 _c=(B.dmode == "fallback") | B.inside.astype(bool) | B.no_disp.fillna(True).astype(bool))
    agg = B.groupby("setup")._a.any(); cons = B.groupby("setup")._c.any()
    pick = pd.Series(np.where(agg, "M1", np.where(cons.reindex(agg.index), "M3", "M2")), index=agg.index)
    C = B[B["var"] == B.setup.map(pick)].copy(); C["var"] = "COMB"
    T = pd.concat([T, C], ignore_index=True)
    a = T[T.dmode == "clear"].assign(dir="a"); b = T.assign(dir="b")
    return pd.concat([a, b], ignore_index=True), rr_removed


def no_overlap(g):
    g = g.sort_values("entry_ts"); keep, last = [], pd.Timestamp.min
    for et, xt in zip(g.entry_ts, g.exit_ts):
        ok = et > last; keep.append(ok)
        if ok: last = xt
    return g[keep]


def apply_overlap(L):
    L = L.sort_values(KEY + ["symbol", "entry_ts"]).reset_index(drop=True)
    grp = L[KEY + ["symbol"]].astype(str).agg("|".join, axis=1).values
    et, xt = L.entry_ts.values, L.exit_ts.values; keep = np.zeros(len(L), bool); last_g, last = None, None
    for i in range(len(L)):
        if grp[i] != last_g: last_g, last = grp[i], None
        if last is None or et[i] > last: keep[i] = True; last = xt[i]
    return L[keep]


def stats(g, cost=0.0015, start_eq=1_000_000):
    r = net_r(g, cost).values; rg = g.R_gross.values; n = len(r)
    if n == 0: return {}
    g = g.assign(rn=r).sort_values("exit_ts")
    eq, curve = start_eq, []
    for x in g.rn: eq += eq * 0.01 * x; curve.append(eq)
    curve = np.array(curve); peak = np.maximum.accumulate(curve); dd = (curve / peak - 1).min()
    cr = np.cumsum(g.rn.values); ddr = (cr - np.maximum.accumulate(np.r_[0, cr])[1:]).min()
    days = (g.exit_ts.max() - g.entry_ts.min()).days or 1
    cagr = (curve[-1] / start_eq) ** (365 / days) - 1 if curve[-1] > 0 else -1
    daily = g.groupby(g.exit_ts.dt.date).rn.sum() * 0.01
    sh = daily.mean() / daily.std() * np.sqrt(250) if daily.std() > 0 else np.nan
    dn = daily[daily < 0].std(); so = daily.mean() / dn * np.sqrt(250) if dn and dn > 0 else np.nan
    streak = mx = 0
    for x in g.rn:
        streak = streak + 1 if x <= 0 else 0; mx = max(mx, streak)
    gp, gl = r[r > 0].sum(), -r[r < 0].sum()
    hold_h = ((g.exit_ts - g.entry_ts).dt.total_seconds() / 3600).mean()
    return dict(trades=n, win=(r > 0).mean() * 100, avgR_gross=rg.mean(), avgR_net=r.mean(),
                exp_pkr=r.mean() * 0.01 * start_eq, pf=gp / gl if gl > 0 else np.nan, net_pnl=curve[-1] - start_eq,
                cagr=cagr * 100, maxdd_pct=dd * 100, maxdd_R=ddr, sharpe=sh, sortino=so, hold_h=hold_h,
                lose_streak=mx, exposure_days_pct=g.entry_ts.dt.date.nunique() / max(1, np.busday_count(g.entry_ts.min().date(), g.exit_ts.max().date())) * 100)


def summarize(L, cost=0.0015, by=KEY):
    rows = []
    for k, g in L.groupby(by):
        s = stats(g, cost)
        if s: rows.append(dict(zip(by, k if isinstance(k, tuple) else (k,)), **s))
    return pd.DataFrame(rows)


def mc_dd(r, runs=1000, seed=0):
    rng = np.random.default_rng(seed); out = []
    for _ in range(runs):
        x = rng.permutation(r); c = np.cumsum(x); out.append((c - np.maximum.accumulate(np.r_[0, c])[1:]).min())
    return np.percentile(out, [5, 50, 95])
