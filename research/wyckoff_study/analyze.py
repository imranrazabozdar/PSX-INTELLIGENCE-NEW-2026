"""Stage 2: Parts A-D per RULES_FROZEN.md. Writes only into research/wyckoff_study/."""
import sys, math, numpy as np, pandas as pd
PANEL, STLCASES = sys.argv[1:3]; O = "research/wyckoff_study/"
P = pd.read_pickle(PANEL); P["date"] = pd.to_datetime(P.date)
DESIGN, DEVEND = pd.Timestamp("2026-09-27"), pd.Timestamp("2025-06-30")
G = {s: g.reset_index(drop=True) for s, g in P.groupby("symbol")}
dates = np.sort(P.date.unique())
def tshift(d, k): i = np.searchsorted(dates, np.datetime64(d)); return pd.Timestamp(dates[min(max(i + k, 0), len(dates) - 1)]).date()
def link(c): return "NA" if pd.isna(c) else ("FOLLOWS" if c >= .5 else "PARTIAL" if c >= .2 else "AGAINST")
def baseinfo(g, t):
    s = int(g.base_start_i[t])
    if s < 0: return dict(base_start=None, base_end=None, base_top=np.nan, base_low=np.nan, base_days=0, prior_move_pct=np.nan, decline_before_base_pct=np.nan)
    pre = g.close[max(0, s - 60):s]
    return dict(base_start=g.date[s].date(), base_end=g.date[t].date(), base_top=g.base_top[t], base_low=g.base_low[t], base_days=t - s + 1,
                prior_move_pct=(g.close[s] / pre.min() - 1) * 100 if len(pre) else np.nan,
                decline_before_base_pct=(g.base_low[t] / pre.max() - 1) * 100 if len(pre) else np.nan)
def fwd(g, t):
    n = len(g); c0 = g.close[t]; r = {}
    for h in (5, 20, 60): r[f"ret_{h}d"] = (g.close[t + h] / c0 - 1) * 100 if t + h < n else np.nan
    seg = g.iloc[t + 1:t + 61]
    r["MFE_60d"] = (seg.high.max() / c0 - 1) * 100 if len(seg) else np.nan; r["MAE_60d"] = (seg.low.min() / c0 - 1) * 100 if len(seg) else np.nan
    top, lo = g.base_top[t], g.base_low[t]
    r["above_top_60"] = (seg.close > top).any() if not np.isnan(top) and len(seg) == 60 else np.nan
    r["below_low_60"] = (seg.close < lo).any() if not np.isnan(lo) and len(seg) == 60 else np.nan
    return r
def label(g, t):
    n = len(g)
    if t + 60 >= n: return "INCOMPLETE", None
    top, lo, c0 = g.base_top[t], g.base_low[t], g.close[t]
    if np.isnan(top): return "NO_BASE", None
    broke = None
    for j in range(t + 1, t + 61):
        c = g.close[j]
        if broke is None and c > top: broke = j
        if c < lo: return ("FAILED_BREAKOUT" if broke is not None else "FAILED_TO_FIRE"), broke
        if broke is not None and c >= 1.15 * c0: return "SUCCESS", broke
    return "NO_RESULT", broke
L = []  # report lines
def md(df, cols=None, fl=2): 
    df = df if cols is None else df[cols]
    h = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    rows = ["| " + " | ".join((f"{v:.{fl}f}" if isinstance(v, (float, np.floating)) else str(v)) for v in r) + " |" for r in df.itertuples(index=False)]
    return h + "\n" + "\n".join(rows)

# ---------------- Part A: episodes ----------------
eps = []
for s, g in G.items():
    tier = g.tier.values; liq = (g.v50 >= 1e5).values; cur = None; quiet = 99
    for t in range(len(g)):
        sig = tier[t] >= 1
        if sig: 
            if cur is None and quiet >= 10 and liq[t]: cur = dict(symbol=s, w=t, r=None, x=None, maxs=0)
            quiet = 0
        else: quiet += 1
        if cur is not None:
            if sig:
                cur["maxs"] = max(cur["maxs"], g.score[t])
                if tier[t] >= 2 and cur["r"] is None: cur["r"] = t
                if tier[t] >= 3 and cur["x"] is None: cur["x"] = t
            if quiet >= 10: eps.append(cur); cur = None
    if cur is not None: eps.append(cur)
rows = []
for e in eps:
    g = G[e["symbol"]]; t = e["r"] if e["r"] is not None else e["w"]
    lab, br = label(g, t); f = fwd(g, t); bi = baseinfo(g, t)
    rows.append(dict(symbol=e["symbol"], segment="unknown", first_watch_date=g.date[e["w"]].date(),
        first_ready_date=g.date[e["r"]].date() if e["r"] is not None else None, first_extreme_date=g.date[e["x"]].date() if e["x"] is not None else None,
        max_score=e["maxs"], score_mode=g.score_mode[t], signal_date=g.date[t].date(), **bi, index_link=link(g["corr"][t]),
        breakout_date=g.date[br].date() if br is not None else None,
        outcome_label=lab if e["r"] is not None else "WATCH_ONLY:" + lab, ret_20d=f["ret_20d"], ret_60d=f["ret_60d"], MFE_60d=f["MFE_60d"], MAE_60d=f["MAE_60d"],
        days_to_breakout=(br - t) if br is not None else None, _t=t))
E = pd.DataFrame(rows); E.drop(columns="_t").to_csv(O + "A_all_episodes.csv", index=False)

# group stats: first WATCH / READY / EXTREME day per episode vs baselines
rng = np.random.default_rng(42)
liqday = P[P.v50 >= 1e5]; bydate = {d: x for d, x in liqday.groupby("date")}
def stat_rows(pairs, name):
    F = pd.DataFrame([fwd(G[s], t) for s, t in pairs]) if pairs else pd.DataFrame()
    if F.empty: return dict(group=name, n=0)
    return dict(group=name, n=len(F), r5_mean=F.ret_5d.mean(), r20_mean=F.ret_20d.mean(), r20_med=F.ret_20d.median(), r60_mean=F.ret_60d.mean(),
                r60_med=F.ret_60d.median(), above_top_60=F.above_top_60.astype(float).mean() * 100, below_low_60=F.below_low_60.astype(float).mean() * 100,
                MFE60_med=F.MFE_60d.median(), MAE60_med=F.MAE_60d.median())
def first_at(level, ep_filter=lambda e: True):
    out = []
    for e in eps:
        if not ep_filter(e): continue
        t = {1: e["w"], 2: e["r"], 3: e["x"]}[level]
        if t is not None: out.append((e["symbol"], t))
    return out
def randoms(pairs, k=10):
    out = []
    for s, t in pairs:
        x = bydate.get(G[s].date[t]); 
        if x is None: continue
        for j in rng.integers(0, len(x), k): out.append((x.symbol.iloc[j], int(x.i.iloc[j])))
    return out
allsig = set((s, t) for s, g in G.items() for t in np.where(g.tier.values >= 1)[0])
other = liqday[liqday.tier == 0].sample(20000, random_state=42)
views = {"all": lambda e: True, "excl. CNERGY": lambda e: e["symbol"] != "CNERGY",
         "after design date": lambda e: G[e["symbol"]].date[e["w"]] > DESIGN}
L.append("# Wyckoff 1.0 / STL-shelf study: results\n\nRules: RULES_FROZEN.md. Returns in %, from the signal close (Part A).\n")
L.append("## Part A3: first WATCH / READY / EXTREME day per episode vs baselines\n")
for vn, vf in views.items():
    R = []
    for lv, nm in ((1, "WATCH"), (2, "READY"), (3, "EXTREME")):
        pr = first_at(lv, vf); R.append(stat_rows(pr, nm)); R.append(stat_rows(randoms(pr), nm + " random same-date"))
    if vn == "all": R.append(stat_rows(list(zip(other.symbol, other.i.astype(int))), "other liquid stock-days (20k sample)"))
    L.append(f"### {vn}\n\n" + md(pd.DataFrame(R).fillna(np.nan), fl=1) + "\n")

# A4 components
L.append("## Part A4: each component alone (liquid stock-days, flag True vs False)\n\nDiff = mean(True) - mean(False) per month, averaged; t over months.\n")
samp = liqday.sample(60000, random_state=1).copy()
fw = pd.DataFrame([fwd(G[s], int(t)) for s, t in zip(samp.symbol, samp.i)], index=samp.index)
samp = samp.join(fw); samp["m"] = samp.date.dt.to_period("M"); samp["above"] = samp.above_top_60.astype(float)
CR = []
for c in ["is_consolidating", "dry_supply_flag", "absorption_active", "obv_divergence", "macd_confirmation", "bb_compression"]:
    x = samp.dropna(subset=[c]); x = x.assign(f=x[c].astype(bool))
    for y in ("ret_20d", "above"):
        m = x.dropna(subset=[y]).groupby(["m", "f"])[y].mean().unstack().dropna()
        if len(m) < 6 or True not in m or False not in m: continue
        d = m[True] - m[False]; tt = d.mean() / (d.std(ddof=1) / math.sqrt(len(d)))
        CR.append(dict(component=c, outcome="20d return %" if y == "ret_20d" else "% above base top in 60d",
                       share_true=x.f.mean() * 100, mean_true=x[x.f][y].mean() * (100 if y == "above" else 1),
                       mean_false=x[~x.f][y].mean() * (100 if y == "above" else 1), monthly_diff=d.mean() * (100 if y == "above" else 1), t=tt, months=len(d)))
L.append(md(pd.DataFrame(CR), fl=2) + "\n")

# outcome counts
def ocount(df):
    d = df[~df.outcome_label.str.startswith("WATCH_ONLY") & (df.outcome_label != "INCOMPLETE")]
    return d.outcome_label.value_counts().to_dict(), len(d)
L.append("## Episode outcomes (READY/EXTREME episodes)\n")
for vn, f in (("all", E), ("excl. CNERGY", E[E.symbol != "CNERGY"]), ("after design date", E[pd.to_datetime(E.signal_date) > DESIGN]),
              ("dev (<= 2025-06-30)", E[pd.to_datetime(E.signal_date) <= DEVEND]), ("OOS (>= 2025-07-01)", E[pd.to_datetime(E.signal_date) > DEVEND])):
    c, n = ocount(f); L.append(f"- {vn}: n={n} {c}")
inc = E[E.outcome_label == "INCOMPLETE"]; L.append(f"- INCOMPLETE (listed in A_all_episodes.csv): {len(inc)}\n")

# ---------------- Part B ----------------
done = E[~E.outcome_label.str.startswith("WATCH_ONLY")]
S_ = done[done.outcome_label == "SUCCESS"]; F_ = done[done.outcome_label.isin(["FAILED_BREAKOUT", "FAILED_TO_FIRE"])]
pk = pd.concat([S_.sample(min(20, len(S_)), random_state=42), F_.sample(min(20, len(F_)), random_state=42)]).sample(frac=1, random_state=42).reset_index(drop=True)
pk["code"] = [f"W{i+1:02d}" for i in range(len(pk))]
pk["chart_from"] = pk.signal_date.map(lambda d: tshift(d, -90)); pk["stop_replay_on"] = pk.signal_date; pk["chart_to"] = pk.signal_date.map(lambda d: tshift(d, 60))
pk["my_call"] = ""; pk["my_notes"] = ""
pk[["code", "symbol", "chart_from", "stop_replay_on", "chart_to", "base_top", "base_low", "my_call", "my_notes"]].to_csv(O + "A_review_sheet.csv", index=False)
pk[["code", "outcome_label", "ret_20d", "ret_60d", "MFE_60d", "MAE_60d", "breakout_date", "days_to_breakout"]].to_csv(O + "A_review_key.csv", index=False)
tb = done.dropna(subset=["ret_60d"]).sort_values("ret_60d")
tb = pd.concat([tb.tail(10).iloc[::-1].assign(rank="top10"), tb.head(10).assign(rank="bottom10")])
tb["chart_from"] = tb.signal_date.map(lambda d: tshift(d, -90)); tb["chart_to"] = tb.signal_date.map(lambda d: tshift(d, 60))
tb.drop(columns="_t").to_csv(O + "A_top_bottom.csv", index=False)
L.append(f"## Part B\n\nReview sheet: {len(pk)} episodes ({min(20,len(S_))} SUCCESS of {len(S_)}, {min(20,len(F_))} FAILED of {len(F_)}).\n")
L.append("### Specific checks (READY/EXTREME days in the window; daily score shown)\n")
for s, a, b in (("CNERGY", "2025-03-01", "2025-07-31"), ("ALAC", "2025-02-01", "2025-05-31"), ("ALAC", "2026-02-01", "2026-06-15"),
                ("PASL", "2026-07-01", "2026-10-31"), ("JSCL", "2026-07-01", "2026-10-16"), ("STL", "2026-09-01", "2026-12-04")):
    g = G.get(s)
    if g is None: L.append(f"- {s}: not in stored data"); continue
    w = g[(g.date >= a) & (g.date <= b)]; r = w[w.tier >= 2]
    lst = ", ".join(f"{d.date()} {['','W','READY','EXTREME'][t]}({int(sc)},{m[0]})" for d, t, sc, m in zip(r.date, r.tier, r.score, r.score_mode))
    wt = w[w.tier == 1]
    L.append(f"- {s} {a}..{b}: READY/EXTREME on {len(r)} days: {lst or 'none'}; WATCH days: {len(wt)}; max score {int(w.score.max())}; last stored day {g.date.iloc[-1].date()} tier {int(g.tier.iloc[-1])} score {int(g.score.iloc[-1])}")
L.append("")

# ---------------- Part C ----------------
COST = 0.0025
def sim(g, t, stop_kind, mode, stop_px=None, Rpct=None):
    """signal at t (close), entry open t+1. returns dict or None"""
    n = len(g)
    if t + 1 >= n: return None
    e = g.open[t + 1]
    if g.open[t + 1] == g.high[t + 1] == g.low[t + 1] and e > g.close[t]: return None
    if Rpct is not None: stop = e * (1 - Rpct)
    else: stop = stop_px if stop_kind == "a" else g.ema20[t]
    R = e - stop
    if not R > 0: return None
    cap = 60 if mode == "TARGET_ONLY" else 20
    if t + cap >= n + 0: 
        if t + 20 >= n: return dict(incomplete=True)
    tgt = e + 2 * R; xp = None
    for k in range(cap):
        j = t + 1 + k
        if j >= n: return dict(incomplete=True)
        if mode != "TIME_ONLY" and k > 0 and g.open[j] >= tgt: xp, why = g.open[j], "target"; break
        if mode != "TIME_ONLY" and g.high[j] >= tgt: xp, why = tgt, "target"; break
        lvl = (stop if (stop_kind == "a" or Rpct is not None) else g.ema20[j])
        if g.close[j] < lvl:
            if g.dn_lock[j] and j + 1 < n: xp, why, j = g.open[j + 1], "stop(locked->next open)", j + 1
            else: xp, why = g.close[j], "stop"
            break
    else: why = "time"; xp = g.close[j]
    seg = g.iloc[t + 1:j + 1]
    return dict(entry_date=g.date[t + 1].date(), entry_price=e, stop_level=stop, R_value=R, exit_date=g.date[j].date(), exit_price=xp, exit_reason=why,
                result_R=(xp - e - COST * (e + xp)) / R, MFE_R=(seg.high.max() - e) / R, MAE_R=(seg.low.min() - e) / R, days_held=j - t, Rpct=R / e)

def signals():
    S = {k: [] for k in ["V0", "V1", "V2", "V3", "V4", "V5"]}
    for s, g in G.items():
        rdy = pd.Series((g.tier.values >= 2).astype(int)).rolling(61, min_periods=1).max().values.astype(bool)
        liq = (g.v50 >= 1e5).values; last_base = -1; last_v3 = -99
        c, v, va = g.close.values, g.volume.values, g.vavg50_prev.values
        for t in range(1, len(g)):
            if not liq[t]: continue
            volok = va[t] > 0 and v[t] >= 2 * va[t]
            bs = g.base_start_i[t - 1]
            if bs >= 0 and c[t] > g.base_top[t - 1] and volok and bs > last_base:
                last_base = t
                d = dict(symbol=s, t=t, stop_px=g.base_low[t - 1], base_top=g.base_top[t - 1], base_low=g.base_low[t - 1], base_i=t - 1)
                S["V1"].append(d)
                if rdy[t]:
                    S["V2"].append(d); S["V4"].append(d)
                    if t >= 10 and g.sma50[t] >= g.sma50[t - 10]: S["V5"].append(d)
            if rdy[t] and volok and c[t] > g.hi120_prev[t] and t - last_v3 >= 20:
                last_v3 = t; hb = g.base_start_i[t - 1] >= 0
                S["V3"].append(dict(symbol=s, t=t, stop_px=g.base_low[t - 1] if hb else g.lo40_prev[t], base_top=g.base_top[t - 1] if hb else np.nan,
                                    base_low=g.base_low[t - 1] if hb else g.lo40_prev[t], base_i=t - 1 if hb else None))
    # V0 from the STL-shelf state replay (same detector, same data; research/setups/stl_shelf_cases.csv @0828ee5)
    A = pd.read_csv(STLCASES); A = A[(A.rvol >= 4) & A.spike & A.below.between(.005, .04)].sort_values(["sym", "t"])
    lastv0 = {}
    for r in A.itertuples():
        g = G.get(r.sym)
        if g is None or r.t - lastv0.get(r.sym, -99) <= 20: continue
        if not g.v50[r.t] >= 1e5: continue
        lastv0[r.sym] = r.t; sh = r.close / (1 - r.below); shlow = g.low[r.t - r.days + 1:r.t + 1].min()
        for j in range(r.t + 1, min(r.t + 21, len(g))):
            if g.close[j] > sh:
                hb = g.base_start_i[j - 1] >= 0
                S["V0"].append(dict(symbol=r.sym, t=j, stop_px=g.base_low[j - 1] if hb else shlow, base_top=sh, base_low=g.base_low[j - 1] if hb else shlow, base_i=j - 1 if hb else None,
                                    shelf_date=g.date[r.t].date()))
                break
            if g.close[j] <= g.ema20[j]: break
    return S
SIG = signals()
def run(sigs, sk, mode):
    out = []
    for d in sigs:
        g = G[d["symbol"]]; r = sim(g, d["t"], sk, mode, stop_px=d["stop_px"])
        if r is None: continue
        bi = baseinfo(g, d["base_i"]) if d.get("base_i") is not None else {}
        row = dict(symbol=d["symbol"], signal_date=g.date[d["t"]].date(), signal_close=g.close[d["t"]], trigger_level=d["base_top"], base_low=d["base_low"],
                   base_days=bi.get("base_days"), decline_before_base_pct=bi.get("decline_before_base_pct"), prior_move_pct=bi.get("prior_move_pct"),
                   index_link=link(g["corr"][d["t"]]), t=d["t"], **r)
        row["base_type"] = "post-decline" if (row["decline_before_base_pct"] is not None and row["decline_before_base_pct"] <= -30) else ("flat" if row["decline_before_base_pct"] is not None else "NA")
        out.append(row)
    T = pd.DataFrame(out)
    if len(T) and "incomplete" in T: T["incomplete"] = T.incomplete.fillna(False).astype(bool)
    elif len(T): T["incomplete"] = False
    return T
def stats(T):
    T = T[~T.incomplete] if len(T) else T
    if len(T) == 0: return dict(trades=0)
    r = T.result_R; cum = T.sort_values("exit_date").result_R.cumsum(); dd = (cum - cum.cummax()).min()
    months = max(1, (pd.to_datetime(T.signal_date).max() - pd.to_datetime(T.signal_date).min()).days / 30.4)
    return dict(trades=len(T), win_rate=(r > 0).mean() * 100, avg_R=r.mean(), med_R=r.median(), PF=r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.inf,
                maxDD_R=min(dd, 0), worst_R=r.min(), avg_days=T.days_held.mean(), per_month=len(T) / months)
def rand_p(T, draws=1000):
    T = T[~T.incomplete]
    if len(T) < 3: return np.nan
    rs = np.random.default_rng(42); pools = []
    for x in T.itertuples():
        g = G[x.symbol]; m = pd.to_datetime(x.signal_date).to_period("M")
        idx = np.where((g.date.dt.to_period("M") == m).values & (g.v50 >= 1e5).values)[0]
        idx = idx[idx + 21 < len(g)]
        pools.append((g, idx if len(idx) else np.array([x.t]), x.Rpct))
    cache = {}; avgs = np.empty(draws)
    for k in range(draws):
        tot = 0; cnt = 0
        for pi, (g, idx, rp) in enumerate(pools):
            t = int(idx[rs.integers(0, len(idx))]); key = (pi, t)
            if key not in cache:
                rr = sim(g, t, "a", "COMBINED", Rpct=rp); cache[key] = rr["result_R"] if rr and "result_R" in rr else np.nan
            if not np.isnan(cache[key]): tot += cache[key]; cnt += 1
        avgs[k] = tot / cnt if cnt else np.nan
    return float((avgs >= T.result_R.mean()).mean())
def bh(p):
    p = np.asarray(p, float); n = np.sum(~np.isnan(p)); o = np.argsort(np.where(np.isnan(p), 9, p)); q = np.full(len(p), np.nan); prev = 1
    for rank in range(n - 1, -1, -1):
        i = o[rank]; prev = min(prev, p[i] * n / (rank + 1)); q[i] = prev
    return q
L.append("## Part C: variants (entry next open, costs 0.25%/side, R after costs)\n")
TR = {}; summ = []
for v, sg in SIG.items():
    for sk in ("a", "b"):
        for mode in ("COMBINED", "TIME_ONLY", "TARGET_ONLY"):
            T = run(sg, sk, mode); TR[(v, sk, mode)] = T
            for per, f in (("dev", lambda d: d <= DEVEND), ("OOS", lambda d: d > DEVEND)):
                x = T[pd.to_datetime(T.signal_date).map(f)] if len(T) else T
                st = stats(x); st.update(variant=v, stop="base low" if sk == "a" else "EMA20", exit=mode, period=per)
                if sk == "a" and mode == "COMBINED": st["p_random"] = rand_p(x) if len(x) else np.nan
                summ.append(st)
SM = pd.DataFrame(summ)
pri = SM[(SM.stop == "base low") & (SM.exit == "COMBINED") & (SM.period == "OOS")].copy(); pri["p_BH"] = bh(pri.p_random.values)
SM = SM.merge(pri[["variant", "p_BH"]], on="variant", how="left"); SM.loc[~((SM.stop == "base low") & (SM.exit == "COMBINED") & (SM.period == "OOS")), "p_BH"] = np.nan
SM["survives"] = np.where(SM.p_BH.notna(), np.where((SM.avg_R > 0) & (SM.p_BH < .10), "YES", "no"), "")
cols = ["variant", "period", "stop", "exit", "trades", "win_rate", "avg_R", "med_R", "PF", "maxDD_R", "worst_R", "avg_days", "per_month", "p_random", "p_BH", "survives"]
SM[cols].to_csv(O + "C_variant_stats.csv", index=False)
L.append("### Primary config (stop = close below base low, COMBINED exit)\n\n" + md(SM[(SM.stop == "base low") & (SM.exit == "COMBINED")][cols], fl=2) + "\n")
L.append("All stop/exit combinations: C_variant_stats.csv.\n")
for vn, fx in (("excl. CNERGY", lambda T: T[T.symbol != "CNERGY"]), ("after design date", lambda T: T[pd.to_datetime(T.signal_date) > DESIGN])):
    R = []
    for v in SIG:
        st = stats(fx(TR[(v, "a", "COMBINED")])); st["variant"] = v; R.append(st)
    L.append(f"### {vn}, all periods, primary config\n\n" + md(pd.DataFrame(R)[["variant", "trades", "win_rate", "avg_R", "med_R", "PF"]].fillna(0), fl=2) + "\n")
R = []
for v in SIG:
    T = TR[(v, "a", "COMBINED")]; T = T[~T.incomplete]
    for col in ("base_type", "index_link"):
        for k, x in T.groupby(col): R.append(dict(variant=v, split=col, group=k, trades=len(x), win_rate=(x.result_R > 0).mean() * 100, avg_R=x.result_R.mean()))
L.append("### Splits (all periods, primary config)\n\n" + md(pd.DataFrame(R), fl=2) + "\n")

# ---------------- Part D ----------------
L.append("## Part D files\n")
key = lambda T: set(zip(T.symbol, T.t))
for v in SIG:
    T = TR[(v, "a", "COMBINED")]
    if len(T[~T.incomplete]) < 15: L.append(f"- {v}: fewer than 15 trades, no files"); continue
    T.to_csv(O + f"{v}_all_trades.csv", index=False); D = T[~T.incomplete]
    w, l = D[D.result_R > 0], D[D.result_R <= 0]
    pk = pd.concat([w.sample(min(15, len(w)), random_state=42), l.sample(min(15, len(l)), random_state=42)]).sample(frac=1, random_state=42).reset_index(drop=True)
    pk["code"] = [f"{v}-{i+1:02d}" for i in range(len(pk))]
    pk["chart_from"] = pk.signal_date.map(lambda d: tshift(d, -60)); pk["chart_to"] = pk.entry_date.map(lambda d: tshift(d, 20)); pk["my_call"] = ""; pk["my_notes"] = ""
    pk[["code", "symbol", "chart_from", "chart_to", "signal_date", "trigger_level", "base_low", "stop_level", "my_call", "my_notes"]].to_csv(O + f"{v}_review_sheet.csv", index=False)
    pk[["code", "exit_date", "exit_reason", "result_R", "MFE_R", "MAE_R", "days_held"]].to_csv(O + f"{v}_review_key.csv", index=False)
    s2 = D.sort_values("result_R"); tb = pd.concat([s2.tail(10).iloc[::-1].assign(rank="best10"), s2.head(10).assign(rank="worst10")])
    tb["chart_from"] = tb.signal_date.map(lambda d: tshift(d, -60)); tb["chart_to"] = tb.entry_date.map(lambda d: tshift(d, 20)); tb.to_csv(O + f"{v}_top_bottom.csv", index=False)
    L.append(f"- {v}: {len(D)} completed trades ({len(w)} winners, {len(l)} losers); review sheet {len(pk)} rows")
def near(T, U, k=10):
    u = {}
    for s, t in zip(U.symbol, U.t): u.setdefault(s, []).append(t)
    return T[[not any(abs(t - x) <= k for x in u.get(s, [])) for s, t in zip(T.symbol, T.t)]]
P1, P2, P5, P0, P3 = (TR[(v, "a", "COMBINED")] for v in ("V1", "V2", "V5", "V0", "V3"))
CH = pd.concat([P1[~P1.set_index(["symbol", "t"]).index.isin(P2.set_index(["symbol", "t"]).index)].assign(change="removed: in V1, not V2"),
                P2[~P2.set_index(["symbol", "t"]).index.isin(P5.set_index(["symbol", "t"]).index)].assign(change="removed: in V2, not V5"),
                near(P0, P2).assign(change="removed: in V0, no V2 trade within 10 sessions"),
                near(P3, P1).assign(change="added: in V3, no V1 trade within 10 sessions")])
CH.to_csv(O + "C_changed_cases.csv", index=False)
for c, x in CH[~CH.incomplete].groupby("change"): L.append(f"- {c}: {len(x)} trades, win {(x.result_R>0).mean()*100:.0f}%, avg R {x.result_R.mean():+.2f}")
open(O + "RESULTS.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
print("\nREVIEW CODES"); print(pd.read_csv(O + "A_review_sheet.csv")[["code", "symbol", "chart_from", "stop_replay_on", "chart_to"]].to_string(index=False))
