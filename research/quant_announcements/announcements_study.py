#!/usr/bin/env python3
"""Announcement-event study for PSX (see PLAN.md).

Events = SCS board-meeting calendar (board_meetings_all.csv), NOT the production announcements database,
which is not available to this repo. Writes output.md and registry.csv next to this file.
No insider-trading interpretation is made or implied.
"""
import math
import os
from statistics import NormalDist

import numpy as np
import pandas as pd

RNG = np.random.default_rng(20261212)
DATA = os.environ.get(
    "PSX_DATA",
    "/tmp/claude-0/-home-user-PSX-INTELLIGENCE-NEW-2026/5902a80b-3ad6-571c-8ce7-f8425445f905/scratchpad",
)
REPO = "/home/user/PSX-INTELLIGENCE-NEW-2026"
HERE = os.path.join(REPO, "research/quant_announcements")
NORM = NormalDist()
PER = {
    "DEV": (pd.Timestamp("2022-01-01"), pd.Timestamp("2024-06-30")),
    "VAL": (pd.Timestamp("2024-07-01"), pd.Timestamp("2025-06-30")),
    "OOS": (pd.Timestamp("2025-07-01"), pd.Timestamp("2026-12-01")),
}
FEATS = ["pre5_AR", "pre5_volratio", "pre5_range", "pre5_closeloc", "pre5_gap"]
COST = 0.005  # round trip, applied once per executable trade
N_PLACEBO = 200
BH_Q = 0.10
DEDUP_GAP = 10

# ------------------------------------------------------------------ price panel
panel = pd.read_pickle(f"{DATA}/wy_panel.pkl")[["date", "symbol", "open", "high", "low", "close", "volume"]]
panel["date"] = pd.to_datetime(panel["date"])
panel = panel.drop_duplicates(["date", "symbol"])
ki = pd.read_csv(f"{DATA}/indices.csv", parse_dates=["date"])
ki = ki[ki.symbol == "KSE 100"].drop_duplicates("date").set_index("date").sort_index()
dates = pd.DatetimeIndex(sorted(set(panel["date"]) | set(ki.index)))
syms = sorted(panel.symbol.unique())
sidx = {s: i for i, s in enumerate(syms)}


def wide(col):
    return panel.pivot(index="date", columns="symbol", values=col).reindex(index=dates, columns=syms)


O, H, Lo, C, V = (wide(c) for c in ["open", "high", "low", "close", "volume"])
Cf = C.ffill()
r = Cf.pct_change(fill_method=None)
r = r.where(r.abs() <= 0.40)
K = ki["close"].reindex(dates).ffill()
kr = K.pct_change(fill_method=None)
SMA200 = K.rolling(200, min_periods=200).mean()
REG_ABOVE = (K > SMA200)

import json
names = json.load(open(f"{REPO}/backend/symbol_names.json"))["map"]
sec = pd.Series({s: names.get(s, {}).get("sector", "UNKNOWN") for s in syms})

# sector-adjusted return: minus same-day median return of same-sector stocks (includes the stock itself)
sec_med = pd.DataFrame(index=dates, columns=syms, dtype=float)
for s_name, cols in sec.groupby(sec).groups.items():
    cl = list(cols)
    sec_med[cl] = r[cl].median(axis=1).values[:, None] * np.ones((1, len(cl)))
AR = r.sub(kr, axis=0)
SAR = r - sec_med

# feature and outcome matrices (all aligned to the event day E = row index)
FM = {}
FM["pre5_AR"] = AR.rolling(5, min_periods=5).sum().shift(1)
FM["pre5_volratio"] = V.rolling(5, min_periods=5).mean().shift(1) / V.rolling(60, min_periods=40).median().shift(1)
FM["pre5_range"] = ((H - Lo) / C).rolling(5, min_periods=5).mean().shift(1)
FM["pre5_closeloc"] = ((C - Lo) / (H - Lo)).rolling(5, min_periods=5).mean().shift(1)
FM["pre5_gap"] = (O.shift(1) / C.shift(2) - 1).abs()
OUT = {}
OUT["post5_AR"] = AR.rolling(5, min_periods=5).sum().shift(-5)
OUT["post1_AR"] = AR.shift(-1)
OUT["post5_SAR"] = SAR.rolling(5, min_periods=5).sum().shift(-5)
OUT["post1_SAR"] = SAR.shift(-1)
OUT["theo_AR_E_E5"] = AR.rolling(6, min_periods=6).sum().shift(-5)  # includes event day E (gross, close E to E+5)
OUT["kse_pre5"] = kr.rolling(5, min_periods=5).sum().shift(1)
USABLE = (C > 0) & (V >= 1e5)
pos_of = {d: i for i, d in enumerate(dates)}

# ------------------------------------------------------------------ events
bm = pd.read_csv(f"{DATA}/board_meetings_all.csv")
bm = bm[bm.meeting_date.notna()].copy()
bm["symbol"] = bm["req_symbol"].astype(str)
bm["mdate"] = pd.to_datetime(bm["meeting_date"])
bm = bm[(bm.mdate >= PER["DEV"][0]) & (bm.mdate <= PER["OOS"][1]) & bm.symbol.isin(syms)]
bm = bm.drop_duplicates(["symbol", "mdate"]).sort_values(["symbol", "mdate"])
raw_events = len(bm)
# event day E = first trading day on or after meeting date
bm["E"] = np.searchsorted(dates.values, bm.mdate.values, side="left")
bm = bm[bm.E < len(dates)]
bm["Edate"] = dates[bm.E.values]
bm = bm[(bm.Edate >= PER["DEV"][0]) & (bm.Edate <= PER["OOS"][1])]
keep = []
for sym, g in bm.groupby("symbol"):
    last = -10 ** 9
    for idx, e in zip(g.index, g.E.values):
        if e - last > DEDUP_GAP:  # no kept event within the 10 sessions before this one
            keep.append(idx)
            last = e
ev = bm.loc[keep].copy()
ev = ev[(ev.E >= 60) & (ev.E + 6 < len(dates))]
ev["sym_i"] = ev.symbol.map(sidx)
ev = ev[USABLE.values[ev.E.values, ev.sym_i.values]]
ev["per"] = np.select([ev.Edate.between(*PER[p]) for p in ["DEV", "VAL", "OOS"]], ["DEV", "VAL", "OOS"], "none")
ev = ev[ev.per != "none"].reset_index(drop=True)
ev["month"] = ev.Edate.dt.to_period("M").astype(str)
EV_N = ev.groupby("per").size().to_dict()


def pull(mat, ev_df):
    return mat.values[ev_df.E.values, ev_df.sym_i.values]


for f in FEATS:
    ev[f] = pull(FM[f], ev)
for o in OUT:
    ev[o] = pull(OUT[o], ev)
ev["regime_above"] = REG_ABOVE.values[ev.E.values - 1]
ev["kse_known"] = SMA200.notna().values[ev.E.values - 1]
ev["exec_net"] = ev.post5_AR - COST
ev["theo"] = ev.theo_AR_E_E5
ev = ev.dropna(subset=FEATS + ["post5_AR", "post1_AR"]).reset_index(drop=True)

# ------------------------------------------------------------------ placebo universe
# per stock: usable days with full pre/post windows, not within 10 sessions of any real event of that stock
stock_days = {}
ev_pos_by_sym = ev.groupby("sym_i").E.apply(list).to_dict()
ok_mat = USABLE.values & np.isfinite(FM["pre5_AR"].values) & np.isfinite(OUT["post5_AR"].values)
for i in range(len(syms)):
    days = np.flatnonzero(ok_mat[:, i])
    days = days[(days >= 60) & (days + 6 < len(dates))]
    evs = np.array(ev_pos_by_sym.get(i, []), dtype=int)
    if len(evs):
        bad = np.zeros(len(dates), bool)
        for e in evs:
            bad[max(0, e - DEDUP_GAP): e + DEDUP_GAP + 1] = True
        days = days[~bad[days]]
    stock_days[i] = days

# ------------------------------------------------------------------ statistics
def ols_cluster(x, y, g):
    X = np.column_stack([np.ones(len(x)), x])
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    u = y - X @ beta
    meat = np.zeros((2, 2))
    G = 0
    for m in np.unique(g):
        sel = g == m
        s = X[sel].T @ u[sel]
        meat += np.outer(s, s)
        G += 1
    adj = G / (G - 1) * (len(y) - 1) / (len(y) - 2)
    V_ = adj * XtX_inv @ meat @ XtX_inv
    se = math.sqrt(V_[1, 1])
    return beta[1], se, beta[1] / se, math.erfc(abs(beta[1] / se) / math.sqrt(2)), G


def mi_bits(xb, yb, nx, ny):
    j = np.zeros((nx, ny))
    np.add.at(j, (xb, yb), 1)
    p = j / j.sum()
    px, py = p.sum(1, keepdims=True), p.sum(0, keepdims=True)
    nz = p > 0
    return float((p[nz] * np.log2(p[nz] / (px @ py)[nz])).sum())


def bins5(x):
    q = pd.qcut(pd.Series(x).rank(method="first"), 5, labels=False).values
    return q


# DEV-frozen decile cut and tercile cuts (computed on DEV events only)
dev = ev[ev.per == "DEV"]
DEV_CUT90 = {f: dev[f].quantile(0.9) for f in FEATS}
DEV_TER = {f: (dev[f].quantile(1 / 3), dev[f].quantile(2 / 3)) for f in FEATS}
# liquidity: trailing 60-day median turnover at E-1 (close*volume), terciles from DEV events
TURN60 = (C * V).rolling(60, min_periods=40).median().shift(1)
ev["turn60"] = pull(TURN60, ev)
tc = ev[ev.per == "DEV"].turn60.quantile([1 / 3, 2 / 3]).values
ev["liq"] = np.select([ev.turn60 <= tc[0], ev.turn60 <= tc[1]], ["low", "mid"], "high")
ev["regime"] = np.where(~ev.kse_known.astype(bool), "unknown", np.where(ev.regime_above.astype(bool), "above", "below"))


def exec_stat(df, f):
    sel = df[f] > DEV_CUT90[f]
    if sel.sum() == 0:
        return np.nan, np.nan, 0
    return df.loc[sel, "exec_net"].mean(), df.loc[sel, "theo"].mean(), int(sel.sum())


# ------------------------------------------------------------------ per-period tests
rows = []
for o_name, adj in [("post5_AR", "AR"), ("post1_AR", "AR"), ("post5_SAR", "SAR"), ("post1_SAR", "SAR")]:
    for f in FEATS:
        for p in ["DEV", "VAL", "OOS"]:
            d = ev[ev.per == p]
            y = d[o_name].values
            b, se, t, pv, G = ols_cluster(d[f].values, y, d.month.values)
            rows.append(dict(kind="OLS", feature=f, outcome=o_name, adj=adj, period=p, n=len(d),
                             clusters=G, coef=b, se_cluster=se, t=t, p=pv))
reg = pd.DataFrame(rows)
oos_m = (reg.kind == "OLS") & (reg.period == "OOS")
pv = reg.loc[oos_m, "p"].values
m_ = len(pv)
order = np.argsort(pv)
passed = np.zeros(m_, bool)
ks = [k for k, i in enumerate(order, 1) if pv[i] <= k / m_ * BH_Q]
if ks:
    passed[order[:max(ks)]] = True
reg["bh_pass"] = ""
reg.loc[oos_m, "bh_pass"] = np.where(passed, "yes", "no")

# executable top-decile long statistic, per feature and period (AR-based, DEV cut)
ex_rows = []
for f in FEATS:
    for p in ["DEV", "VAL", "OOS"]:
        d = ev[ev.per == p]
        e_net, th, n_sel = exec_stat(d, f)
        ex_rows.append(dict(kind="EXEC_TOP_DECILE", feature=f, outcome="post5_AR", adj="AR", period=p,
                            n=n_sel, exec_net_mean=e_net, theo_gross_mean=th))

# placebo: draw per period (OOS), one random valid date per event stock, 200 draws
def placebo_draws(period):
    lo, hi = PER[period]
    lo_p, hi_p = pos_of.get(dates[dates >= lo][0]), pos_of.get(dates[dates <= hi][-1])
    out = {f: [] for f in FEATS}
    coef_draws = {f: [] for f in FEATS}
    for _ in range(N_PLACEBO):
        rows_ = []
        for i, days in stock_days.items():
            dd = days[(days >= lo_p) & (days <= hi_p)]
            if len(dd) == 0:
                continue
            e = dd[RNG.integers(len(dd))]
            rows_.append((i, e))
        if not rows_:
            continue
        ii = np.array([a for a, _ in rows_])
        ee = np.array([b for _, b in rows_])
        pdf = pd.DataFrame({"sym_i": ii, "E": ee})
        for f in FEATS:
            pdf[f] = FM[f].values[ee, ii]
        pdf["post5_AR"] = OUT["post5_AR"].values[ee, ii]
        pdf["theo"] = OUT["theo_AR_E_E5"].values[ee, ii]
        pdf["exec_net"] = pdf.post5_AR - COST
        pdf = pdf.dropna(subset=FEATS + ["post5_AR"])
        for f in FEATS:
            sel = pdf[f] > DEV_CUT90[f]
            out[f].append(pdf.loc[sel, "exec_net"].mean() if sel.sum() else np.nan)
            X_ = pdf[f].values
            coef_draws[f].append(np.cov(X_, pdf.post5_AR.values)[0, 1] / np.var(X_, ddof=1))
    return out, coef_draws


plac_exec, plac_coef = placebo_draws("OOS")
PLAC_EXEC95 = {f: float(np.nanquantile(plac_exec[f], 0.95)) for f in FEATS}
PLAC_COEF95 = {f: float(np.nanquantile(plac_coef[f], 0.95)) for f in FEATS}
ex = pd.DataFrame(ex_rows)
for f in FEATS:
    ex.loc[(ex.feature == f) & (ex.period == "OOS"), "placebo95_exec"] = PLAC_EXEC95[f]

# ------------------------------------------------------------------ pass rule (primary: post5_AR, AR-adjusted)
status = {}
for f in FEATS:
    d_c = reg[(reg.feature == f) & (reg.outcome == "post5_AR") & (reg.adj == "AR") & (reg.period == "DEV")].coef.iloc[0]
    v_c = reg[(reg.feature == f) & (reg.outcome == "post5_AR") & (reg.adj == "AR") & (reg.period == "VAL")].coef.iloc[0]
    o_row = reg[(reg.feature == f) & (reg.outcome == "post5_AR") & (reg.adj == "AR") & (reg.period == "OOS")].iloc[0]
    e_dev = ex[(ex.feature == f) & (ex.period == "DEV")].exec_net_mean.iloc[0]
    e_oos = ex[(ex.feature == f) & (ex.period == "OOS")].exec_net_mean.iloc[0]
    passes = (np.sign(d_c) == np.sign(v_c)) and o_row.bh_pass == "yes" and e_oos > 0 \
        and e_oos > PLAC_EXEC95[f] and e_dev > 0
    status[f] = "PASS" if passes else "FAIL"
ex["status"] = ex.feature.map(status)

# ------------------------------------------------------------------ DEV-only MI screen, decile spreads, pair table, splits
mi_rows = []
dv = ev[ev.per == "DEV"].copy()
dv["sign_post5"] = (dv.post5_AR > 0).astype(int)
for f in FEATS:
    xb = bins5(dv[f].values)
    yb_sign = dv.sign_post5.values
    yb5 = bins5(dv.post5_AR.values)
    mi_rows.append(dict(feature=f, MI_sign_bits=mi_bits(xb, yb_sign, 5, 2), MI_post5_bits=mi_bits(xb, yb5, 5, 5)))
mi = pd.DataFrame(mi_rows).sort_values("MI_post5_bits", ascending=False)
top2 = list(mi.feature.iloc[:2])

spread_rows = []
for f in FEATS:
    for p in ["DEV", "VAL", "OOS"]:
        d = ev[ev.per == p]
        q = pd.qcut(d[f].rank(method="first"), 10, labels=False)
        top = d.post5_AR[q == 9].mean()
        bot = d.post5_AR[q == 0].mean()
        spread_rows.append(dict(feature=f, period=p, n=len(d), top_decile_post5=top, bottom_decile_post5=bot,
                                spread=top - bot))
spread = pd.DataFrame(spread_rows)

pair_rows = []
a, b = top2
for p in ["DEV", "VAL", "OOS"]:
    d = ev[ev.per == p]
    ta, tb = DEV_TER[a], DEV_TER[b]
    xa = np.digitize(d[a].values, ta)
    xb_ = np.digitize(d[b].values, tb)
    for i in range(3):
        for j in range(3):
            sel = (xa == i) & (xb_ == j)
            pair_rows.append(dict(period=p, pair=f"{a} x {b}", cell_a=i, cell_b=j, n=int(sel.sum()),
                                  mean_post5=d.post5_AR.values[sel].mean() if sel.sum() else np.nan))
pair = pd.DataFrame(pair_rows)

split_rows = []
for f in FEATS:
    for p in ["DEV", "VAL", "OOS"]:
        d = ev[ev.per == p]
        sel_top = d[f] > DEV_CUT90[f]
        for g_name, col, vals in [("KSE regime", "regime", ["above", "below"]), ("liquidity", "liq", ["low", "mid", "high"])]:
            for v in vals:
                m = sel_top & (d[col] == v)
                split_rows.append(dict(feature=f, period=p, split=g_name, group=v, n_top=int(m.sum()),
                                       top_exec_net=d.loc[m, "exec_net"].mean() if m.sum() else np.nan))
splits = pd.DataFrame(split_rows)

# ------------------------------------------------------------------ outputs
reg_all = pd.concat([reg.assign(placebo95_coef=np.nan), ex.assign(n=ex.n)], ignore_index=True, sort=False)
for f in FEATS:
    reg_all.loc[(reg_all.kind == "OLS") & (reg_all.feature == f) & (reg_all.outcome == "post5_AR") & (reg_all.adj == "AR") & (reg_all.period == "OOS"), "placebo95_coef"] = PLAC_COEF95[f]
reg_all["status"] = reg_all.apply(
    lambda r_: status.get(r_.feature, "") if (r_.kind == "EXEC_TOP_DECILE" or (r_.outcome == "post5_AR" and r_.adj == "AR")) else "n/a", axis=1)
reg_all.to_csv(os.path.join(HERE, "registry.csv"), index=False, float_format="%.6g")


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, rr in df.iterrows():
        vals = []
        for c in cols:
            v = rr[c]
            vals.append(f"{v:.4g}" if isinstance(v, (float, np.floating)) and np.isfinite(v) else
                        ("" if isinstance(v, (float, np.floating)) else str(v)))
        out.append("| " + " | ".join(vals) + " |")
    return "\n".join(out)


lines = ["# Announcement-event study: output", "",
         "Event source: SCS board-meeting calendar (board_meetings_all.csv). The corporate-announcements database is not available.",
         f"Raw board-meeting rows in window: {raw_events}. Events after same-stock 10-session dedup and usable-day filter: "
         + ", ".join(f"{k}={v}" for k, v in sorted(EV_N.items())) + f" (total {len(ev)}).", "",
         "## 1. Pooled OLS: post5_AR on each pre-feature (cluster-robust SE by event month, small-sample adjusted)",
         md(reg[reg.adj == "AR"][["feature", "outcome", "period", "n", "clusters", "coef", "se_cluster", "t", "p", "bh_pass"]].query("outcome=='post5_AR'").round(6)), "",
         "Other outcomes (post1_AR, SAR variants) are in registry.csv; BH family = all OOS coefficient tests (20).", "",
         "## 2. Mutual information (DEV only, bits, 5 bins)", md(mi.round(5)), "",
         "## 3. Decile spread of post5_AR by pre-feature (own-period deciles)", md(spread.round(6)), "",
         f"## 4. Conditional 3x3 table for top-MI pair ({top2[0]} x {top2[1]}; tercile cuts frozen on DEV)", md(pair.round(6)), "",
         "## 5. Splits (top-decile events by DEV cut): KSE regime and liquidity", md(splits.round(6)), "",
         "## 6. Executable top-decile long (DEV cut; entry close E+1, exit close E+5; net of 0.5%) with OOS placebo", md(ex.round(6)), "",
         "## 7. Placebo 95th percentiles (OOS, 200 draws, one random valid date per event stock)",
         md(pd.DataFrame([dict(feature=f, placebo95_exec=PLAC_EXEC95[f], placebo95_coef=PLAC_COEF95[f]) for f in FEATS]).round(6)), ""]
open(os.path.join(HERE, "output.md"), "w").write("\n".join(lines) + "\n")

print("events:", EV_N, "total", len(ev))
print(reg[reg.adj == "AR"].query("outcome=='post5_AR'")[["feature", "period", "n", "coef", "t", "p", "bh_pass"]].round(4).to_string())
print(ex[["feature", "period", "n", "exec_net_mean", "theo_gross_mean", "placebo95_exec", "status"]].round(5).to_string())
print(mi.round(4).to_string())
