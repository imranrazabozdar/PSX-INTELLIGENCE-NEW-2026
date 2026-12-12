"""Step 3: JKP Pakistan discovery (2007-2016) and confirmation (2017-2025), exactly per PREREGISTERED_FACTORS.md."""
import glob, math, os, sys
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
J = f"{ROOT}/data/jkp_pak"; OUT = f"{ROOT}/results/factors"; os.makedirs(OUT, exist_ok=True)
TURN = {"momentum": .60, "short_term_reversal": .60, "seasonality": .60, "low_risk": .25,
        "value": .15, "quality": .15, "profitability": .15, "investment": .15, "accruals": .15, "size": .15}
DISC = ("2007-01-01", "2016-12-31"); CONF = ("2017-01-01", "2025-12-31"); EARLY = ("1994-01-01", "2006-12-31")
rng = np.random.default_rng(7)


def ncdf(z): return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def nw_t(x, lags=6):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x)
    if n < 12: return np.nan, n
    e = x - x.mean(); s = (e @ e) / n
    for l in range(1, lags + 1):
        s += 2 * (1 - l / (lags + 1)) * (e[l:] @ e[:-l]) / n
    return x.mean() / math.sqrt(s / n), n


def bh(p, q=0.10):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p)
    ok = p[o] <= q * np.arange(1, n + 1) / n; k = np.where(ok)[0].max() + 1 if ok.any() else 0
    out = np.zeros(n, bool); out[o[:k]] = True
    a = np.minimum.accumulate((p[o] * n / np.arange(1, n + 1))[::-1])[::-1]; adj = np.empty(n); adj[o] = np.minimum(a, 1)
    return out, adj


def sboot(n, b=6):
    idx = np.empty(n, int); i = rng.integers(n)
    for t in range(n):
        idx[t] = i; i = rng.integers(n) if rng.random() < 1 / b else (i + 1) % n
    return idx


def spa(D, B=2000):
    D = np.where(np.isnan(D), 0.0, D); n, k = D.shape; dbar = D.mean(0)
    boots = np.array([D[sboot(n)].mean(0) for _ in range(B)])
    om = np.sqrt(n) * boots.std(0); om[om == 0] = np.inf
    t = np.sqrt(n) * dbar / om; T = max(0.0, t.max())
    mu = np.where(t >= -np.sqrt(2 * np.log(np.log(n))), dbar, 0.0)
    Tb = np.maximum(0, (np.sqrt(n) * (boots - mu) / om).max(1))
    return float((Tb >= T).mean()), int(np.argmax(t))


def per(s, a, b): return s[(s.index >= a) & (s.index <= b)]


def yrs_pos(s):
    g = s.dropna().groupby(s.dropna().index.year); y = g.sum()[g.size() >= 6]
    return (y > 0).mean() if len(y) else np.nan, len(y)


def main():
    mp = pd.read_csv(f"{J}/factor_theme_map.csv"); mp["hand"] = mp.mapping_method.str.startswith("hand-mapped")
    mkt = pd.read_parquet(glob.glob(f"{J}/factors/*_mkt_*")[0]); mkt["date"] = pd.to_datetime(mkt.date)
    mkt = mkt.set_index("date").ret
    rows = []; series = {}; drop = {"no file": 0, "disc<60": 0, "conf<60": 0}
    raw_months = {}
    for r in mp.itertuples():
        f = glob.glob(f"{J}/portfolios/*_{r.factor}_monthly_vw_cap.parquet")
        if not f: drop["no file"] += 1; continue
        P = pd.read_parquet(f[0]); P["date"] = pd.to_datetime(P.date)
        leg = 3 if r.file_direction == 1 else 1
        L = P[P.pf == leg].set_index("date")
        raw_months[r.factor] = (len(per(L.ret, *DISC)), len(per(L.ret, *CONF)))
        L = L[L.n >= 30]
        theme = r.jkp_theme; turn = TURN.get(theme, .30); cost = 0.006 * turn
        gross = (L.ret - mkt.reindex(L.index)).dropna(); net = gross - cost
        nd, nc = len(per(net, *DISC)), len(per(net, *CONF))
        series[r.factor] = net
        rows.append(dict(factor=r.factor, theme=theme, hand=r.hand, direction=r.file_direction, turnover=turn, cost=cost,
                         n_disc=nd, n_conf=nc, raw_disc=raw_months[r.factor][0], raw_conf=raw_months[r.factor][1],
                         gross_disc=per(gross, *DISC).mean(), gross_conf=per(gross, *CONF).mean()))
    F = pd.DataFrame(rows)
    raw_ok = (F.raw_disc >= 60) & (F.raw_conf >= 60)
    F["included"] = (F.n_disc >= 60) & (F.n_conf >= 60)
    drop_n30 = int((raw_ok & ~F.included).sum()); drop_raw = int((~raw_ok).sum())
    for i, r in F.iterrows():
        s = series[r.factor]
        for lab, (a, b) in (("disc", DISC), ("conf", CONF), ("early", EARLY)):
            x = per(s, a, b); t, n = nw_t(x.values)
            F.loc[i, f"net_{lab}"] = x.mean() if len(x) else np.nan; F.loc[i, f"t_{lab}"] = t
        F.loc[i, "yrs_pos_disc"], F.loc[i, "n_yrs_disc"] = yrs_pos(per(s, *DISC))
        F.loc[i, "breakeven_turn"] = max(0.0, r.gross_disc / 0.006) if r.gross_disc == r.gross_disc else np.nan
        F.loc[i, "breakeven_turn_conf"] = max(0.0, r.gross_conf / 0.006) if r.gross_conf == r.gross_conf else np.nan
        F.loc[i, "net_0715"] = per(s, "2007-01-01", "2015-12-31").mean(); F.loc[i, "net_1625"] = per(s, "2016-01-01", "2025-12-31").mean()
    I = F[F.included].copy()
    I["p_disc"] = [1 - ncdf(t) if t == t else 1.0 for t in I.t_disc]
    I["bh"], I["p_bh"] = bh(I.p_disc.values)
    I["disc_pass"] = (I.t_disc > 2) & (I.yrs_pos_disc >= 0.6) & I.bh
    I["conf_pass"] = I.disc_pass & (I.net_conf > 0) & (I.t_conf > 1.5)
    # SPA
    idxD = pd.date_range(DISC[0], DISC[1], freq="ME"); idxC = pd.date_range(CONF[0], CONF[1], freq="ME")
    DD = np.column_stack([per(series[f], *DISC).reindex(idxD).values for f in I.factor])
    DC = np.column_stack([per(series[f], *CONF).reindex(idxC).values for f in I.factor])
    spaD, bD = spa(DD); spaC, bC = spa(DC)
    # themes
    def theme_tab(exclude_hand):
        out = []
        for th, g in I.groupby("theme"):
            mem = g[~g.hand] if exclude_hand else g
            if not len(mem): continue
            ts = pd.concat([series[f] for f in mem.factor], axis=1).mean(axis=1)
            d = per(ts, *DISC); c = per(ts, *CONF); e = per(ts, *EARLY)
            td, _ = nw_t(d.values); tc, _ = nw_t(c.values); te, _ = nw_t(e.values); yp, ny = yrs_pos(d)
            out.append(dict(theme=th, members=len(mem), hand=int(mem.hand.sum()), net_disc=d.mean(), t_disc=td, yrs_pos=yp,
                            net_conf=c.mean(), t_conf=tc, net_early=e.mean(), t_early=te,
                            n_0715=per(ts, "2007-01-01", "2015-12-31").mean(), n_1625=per(ts, "2016-01-01", "2025-12-31").mean()))
        T = pd.DataFrame(out)
        T["p"] = [1 - ncdf(t) if t == t else 1.0 for t in T.t_disc]; T["bh"], T["p_bh"] = bh(T.p.values)
        T["disc_pass"] = (T.t_disc > 2) & (T.yrs_pos >= .6) & T.bh; T["conf_pass"] = T.disc_pass & (T.net_conf > 0) & (T.t_conf > 1.5)
        return T
    TH = theme_tab(False); THx = theme_tab(True)
    F.merge(I[["factor", "p_disc", "bh", "p_bh", "disc_pass", "conf_pass"]], on="factor", how="left").to_csv(f"{OUT}/step3_factors.csv", index=False)
    TH.to_csv(f"{OUT}/step3_themes.csv", index=False); THx.to_csv(f"{OUT}/step3_themes_excl_hand.csv", index=False)

    pc = lambda v: "" if v != v else f"{v*100:+.2f}%"
    ft = lambda v: "" if v != v else f"{v:.2f}"
    L = ["# Step 3: JKP Pakistan factors - discovery 2007-2016, confirmation 2017-2025", "",
         "Frozen plan: research/factors/PREREGISTERED_FACTORS.md (commit 496671d). Metric = long-leg tercile (published direction) minus the "
         "Pakistan market factor, monthly, net of 0.6% x assumed turnover. NW t (6 lags). * = factor placed by hand in a theme (verified vs Table 9).", "",
         "## Data-quality funnel", "",
         f"- Factors in the theme map: {len(mp)}; portfolio file missing: {drop['no file']}; with a file: {len(F)}.",
         f"- Fewer than 60 discovery or confirmation months even before the n >= 30 rule: {drop_raw}.",
         f"- Dropped additionally by the n >= 30 stocks per portfolio-month rule: {drop_n30}.",
         f"- **Included: {int(F.included.sum())} factors.**", "",
         f"## Family-wide tests", "",
         f"- BH (FDR 10%) on discovery: {int(I.bh.sum())} of {len(I)} significant. Discovery pass (t > 2, >= 60% positive years, BH): {int(I.disc_pass.sum())}. "
         f"Confirmation pass: **{int(I.conf_pass.sum())}**.",
         f"- Hansen SPA, discovery: p = {spaD:.3f} (best: {I.factor.iloc[bD]}); confirmation: p = {spaC:.3f} (best: {I.factor.iloc[bC]}).", "",
         "## Themes (equal-weight average of member factors' net excess per month)", "",
         "| Theme | Members (hand) | Disc net/mo | Disc t | Years + | Conf net/mo | Conf t | 1994-2006 net (t) | 2007-15 | 2016-25 | Disc pass | Conf pass | Excl. hand-mapped: disc t / conf t |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in TH.sort_values("t_disc", ascending=False).itertuples():
        x = THx[THx.theme == r.theme]
        xs = f"{ft(x.t_disc.iloc[0])} / {ft(x.t_conf.iloc[0])}" if len(x) and r.hand else "same"
        L.append(f"| {r.theme} | {r.members} ({r.hand}) | {pc(r.net_disc)} | {ft(r.t_disc)} | {r.yrs_pos*100:.0f}% | {pc(r.net_conf)} | {ft(r.t_conf)} | "
                 f"{pc(r.net_early)} ({ft(r.t_early)}) | {pc(r.n_0715)} | {pc(r.n_1625)} | {'**yes**' if r.disc_pass else 'no'} | {'**yes**' if r.conf_pass else 'no'} | {xs} |")
    L += ["", "## Factors that passed discovery", "",
          "| Factor | Theme | Assumed turnover | Disc net/mo (t) | Years + | BH-adj p | Conf net/mo (t) | Break-even turnover disc / conf | 1994-2006 net (t) | 2007-15 vs 2016-25 | Confirmed |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in I[I.disc_pass].sort_values("t_disc", ascending=False).itertuples():
        L.append(f"| {r.factor}{'*' if r.hand else ''} | {r.theme} | {r.turnover*100:.0f}% | {pc(r.net_disc)} ({ft(r.t_disc)}) | {r.yrs_pos_disc*100:.0f}% | {r.p_bh:.3f} | "
                 f"{pc(r.net_conf)} ({ft(r.t_conf)}) | {r.breakeven_turn*100:.0f}% / {r.breakeven_turn_conf*100:.0f}% | {pc(r.net_early)} ({ft(r.t_early)}) | "
                 f"{pc(r.net_0715)} vs {pc(r.net_1625)} | {'**yes**' if r.conf_pass else 'no'} |")
    L += ["", "## Top 15 included factors by discovery t (pass or not), for context", "",
          "| Factor | Theme | Disc net (t) | Years + | Conf net (t) | Break-even turnover (disc) |", "|---|---|---|---|---|---|"]
    for r in I.sort_values("t_disc", ascending=False).head(15).itertuples():
        L.append(f"| {r.factor}{'*' if r.hand else ''} | {r.theme} | {pc(r.net_disc)} ({ft(r.t_disc)}) | {r.yrs_pos_disc*100:.0f}% | {pc(r.net_conf)} ({ft(r.t_conf)}) | {r.breakeven_turn*100:.0f}% |")
    w = I.dropna(subset=["net_0715", "net_1625"])
    L += ["", "## Weakening after 2015 (all included factors)", "",
          f"- Mean net excess across factors: 2007-2015 {pc(w.net_0715.mean())}/month vs 2016-2025 {pc(w.net_1625.mean())}/month; "
          f"{(w.net_1625 < w.net_0715).mean()*100:.0f}% of factors were weaker after 2015.",
          f"- Sign agreement discovery vs confirmation (net excess): {(np.sign(I.net_disc) == np.sign(I.net_conf)).mean()*100:.0f}% of included factors; "
          f"rank correlation of discovery and confirmation net excess: {I[['net_disc','net_conf']].rank().corr().iloc[0,1]:+.2f}.",
          "", "All factor rows (including excluded ones and reasons): results/factors/step3_factors.csv; themes: step3_themes.csv and step3_themes_excl_hand.csv."]
    open(f"{ROOT}/research/factors/step3_results.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
