#!/usr/bin/env python3
"""Cross-sectional ranking study v2 for PSX daily data. Implements PLAN.md.

Writes output.md and registry.csv next to this file. Reads PSX_DATA (default: scratchpad folder).
Deviations from PLAN.md are listed in RESULTS.md.
"""
import json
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
HERE = os.path.join(REPO, "research/quant_xs_v2")
PER = {
    "DEV": (pd.Timestamp("2022-01-01"), pd.Timestamp("2024-06-30")),
    "VAL": (pd.Timestamp("2024-07-01"), pd.Timestamp("2025-06-30")),
    "OOS": (pd.Timestamp("2025-07-01"), pd.Timestamp("2026-12-01")),
}
HS = [1, 3, 5]
TGTS = ["raw", "exc"]  # raw stock return, KSE-relative excess return
FEATS = ["REV5", "MOM12_1", "RS_KSE20", "RS_SEC20", "TURN60", "VOL20", "VOLCHG"]
GROUPS = ["all", "liq_low", "liq_mid", "liq_high", "kse_above", "kse_below"]
COST_LO, COST_LS = 0.005, 0.01
NORM = NormalDist()
EULER = 0.5772156649015329
N_PLACEBO = 200
N_SHUF = 200
BH_Q = 0.10

# ----------------------------------------------------------------- data
panel = pd.read_pickle(f"{DATA}/wy_panel.pkl")[["date", "symbol", "open", "high", "low", "close", "volume"]]
panel["date"] = pd.to_datetime(panel["date"])
panel = panel.drop_duplicates(["date", "symbol"])
ki = pd.read_csv(f"{DATA}/indices.csv", parse_dates=["date"])
ki = ki[ki.symbol == "KSE 100"].drop_duplicates("date").set_index("date").sort_index()
dates = pd.DatetimeIndex(sorted(set(panel["date"]) | set(ki.index)))
syms = sorted(panel.symbol.unique())
ND = len(dates)


def wide(col):
    return panel.pivot(index="date", columns="symbol", values=col).reindex(index=dates, columns=syms)


C, V = wide("close"), wide("volume")
Cf = C.ffill()
r = Cf.pct_change(fill_method=None)
r = r.where(r.abs() <= 0.40)  # unadjusted-price guard: |daily return| > 40% treated as corporate action
P = (1 + r.fillna(0)).cumprod().where(Cf.notna())  # adjusted index (jumps neutralised)
K = ki["close"].reindex(dates).ffill()
KP = (1 + K.pct_change(fill_method=None).fillna(0)).cumprod()
SMA200 = K.rolling(200, min_periods=200).mean()

F = {}
F["REV5"] = -(P / P.shift(5) - 1)
F["MOM12_1"] = P.shift(21) / P.shift(252) - 1
ret20 = P / P.shift(20) - 1
F["RS_KSE20"] = ret20.sub(KP / KP.shift(20) - 1, axis=0)
F["TURN60"] = np.log((Cf * V).rolling(60, min_periods=40).median())
F["VOL20"] = r.rolling(20, min_periods=15).std()
F["VOLCHG"] = np.log(V.rolling(5, min_periods=3).mean() / V.rolling(60, min_periods=40).mean())

T = {}
for h in HS:
    er = P.shift(-(1 + h)) / P.shift(-1) - 1  # executable: enter next close, exit h sessions later
    ek = KP.shift(-(1 + h)) / KP.shift(-1) - 1
    gr = P.shift(-h) / P - 1  # theoretical: close_t to close_{t+h}
    gk = KP.shift(-h) / KP - 1
    T[f"e_raw_{h}"], T[f"e_exc_{h}"] = er, er.sub(ek, axis=0)
    T[f"g_raw_{h}"], T[f"g_exc_{h}"] = gr, gr.sub(gk, axis=0)

L = pd.DataFrame({
    "date": np.repeat(dates.values, len(syms)),
    "sym": np.tile(np.array(syms, dtype=object), ND),
    "pos": np.repeat(np.arange(ND), len(syms)),
})
for k, w in {**F, **T}.items():
    L[k] = w.values.ravel()
L["ret20"] = ret20.values.ravel()
L["close"] = C.values.ravel()
L["vol"] = V.values.ravel()
names = json.load(open(f"{REPO}/backend/symbol_names.json"))["map"]
L["sector"] = L.sym.map({s: names.get(s, {}).get("sector", "UNKNOWN") for s in syms})
L["sec_med"] = L.groupby(["date", "sector"])["ret20"].transform("median")
L["RS_SEC20"] = L.ret20 - L.sec_med
L["base"] = (L.close > 0) & (L.vol >= 1e5)
L["ok"] = L.base & L[FEATS].notna().all(axis=1)
for f in FEATS:
    L[f + "_p"] = L[f].where(L.ok).groupby(L.date).rank(pct=True)
L["per"] = np.select([L.date.between(*PER[p]) for p in ["DEV", "VAL", "OOS"]], ["DEV", "VAL", "OOS"], "other")
tp = L.TURN60_p
L["liq"] = np.select([tp <= 1 / 3, tp <= 2 / 3, tp > 2 / 3], ["liq_low", "liq_mid", "liq_high"], "none")
reg_above = (K > SMA200).reindex(dates).values
reg_known = SMA200.notna().reindex(dates).values
L["kse_above"] = reg_above[L.pos.values] & reg_known[L.pos.values]
L["kse_below"] = (~reg_above[L.pos.values]) & reg_known[L.pos.values]
GMASK = {
    "all": L.ok.values,
    "liq_low": (L.ok & (L.liq == "liq_low")).values,
    "liq_mid": (L.ok & (L.liq == "liq_mid")).values,
    "liq_high": (L.ok & (L.liq == "liq_high")).values,
    "kse_above": (L.ok & L.kse_above).values,
    "kse_below": (L.ok & L.kse_below).values,
}
GROUP_META = {
    "all": ("all", "all"), "liq_low": ("low", "all"), "liq_mid": ("mid", "all"), "liq_high": ("high", "all"),
    "kse_above": ("all", "above_sma200"), "kse_below": ("all", "below_sma200"),
}
POS = L.pos.values
DATE_PER = {p: np.asarray((dates >= a) & (dates <= b)) for p, (a, b) in PER.items()}
PERM = {p: L.per.values == p for p in PER}
RB = {h: (POS % h == 0) for h in HS}
N_VARIANTS = len(FEATS) * len(HS) * len(TGTS) * len(GROUPS) * 2


def bin_mean(sel, val):
    c = np.bincount(POS[sel], minlength=ND).astype(float)
    s = np.bincount(POS[sel], weights=val[sel], minlength=ND)
    return np.where(c > 0, s / np.maximum(c, 1), np.nan)


def daily_ic(mask, f, ecol):
    m = mask & np.isfinite(L[ecol].values) & np.isfinite(L[f + "_p"].values)
    sub = pd.DataFrame({"date": POS[m], "x": L[f + "_p"].values[m], "yv": L[ecol].values[m]})
    sub["x"] = sub.groupby("date")["x"].rank(pct=True)
    sub["y"] = sub.groupby("date")["yv"].rank(pct=True)
    sub["xy"], sub["xx"], sub["yy"] = sub.x * sub.y, sub.x ** 2, sub.y ** 2
    g = sub.groupby("date").agg(n=("x", "size"), sx=("x", "sum"), sy=("y", "sum"),
                                sxy=("xy", "sum"), sxx=("xx", "sum"), syy=("yy", "sum"))
    g = g[g.n >= 20]
    num = g.n * g.sxy - g.sx * g.sy
    den = np.sqrt((g.n * g.sxx - g.sx ** 2) * (g.n * g.syy - g.sy ** 2))
    return pd.Series(num / den, index=g.index).reindex(range(ND))


def portfolio(mask, f, h, t, fp=None):
    fp = L[f + "_p"].values if fp is None else fp
    ge, ee = L[f"g_{t}_{h}"].values, L[f"e_{t}_{h}"].values
    m = mask & RB[h] & np.isfinite(fp) & np.isfinite(ge) & np.isfinite(ee)
    top, bot = m & (fp >= 0.8), m & (fp <= 0.2)
    gt, et = bin_mean(top, ge), bin_mean(top, ee)
    gb, eb = bin_mean(bot, ge), bin_mean(bot, ee)
    both = np.isfinite(gb) & np.isfinite(gt)
    return {"lo_g": gt, "lo_e": et, "ls_g": np.where(both, gt - gb, np.nan),
            "ls_e": np.where(both, et - eb, np.nan)}


def pstat(arr, per):
    v = arr[DATE_PER[per]]
    v = v[np.isfinite(v)]
    return (v.mean() if len(v) else np.nan), len(v)


def tstat(v):
    v = v[np.isfinite(v)]
    n = len(v)
    if n < 3 or v.std(ddof=1) == 0:
        return np.nan, np.nan, n
    t = v.mean() / (v.std(ddof=1) / math.sqrt(n))
    return v.mean(), t, n


def pval(t):
    return math.erfc(abs(t) / math.sqrt(2)) if np.isfinite(t) else np.nan


# ----------------------------------------------------------------- main grid
rows, ls_oos = [], {}
store = {}
for f in FEATS:
    for h in HS:
        for t in TGTS:
            for g in GROUPS:
                mask = GMASK[g]
                ic = daily_ic(mask, f, f"e_{t}_{h}")
                pf = portfolio(mask, f, h, t)
                store[(f, h, t, g)] = (ic, pf)
                for p in PER:
                    dm = DATE_PER[p]
                    ic_m, ic_t, ic_n = tstat(ic.values[dm])
                    rows.append(dict(
                        feature=f, horizon=h, target=t, liquidity_group=GROUP_META[g][0],
                        regime=GROUP_META[g][1], group=g, period=p, n_days=ic_n,
                        IC_mean=ic_m, IC_t=ic_t, IC_p=pval(ic_t),
                        LO_gross_mean=pstat(pf["lo_g"], p)[0],
                        LO_net_mean=pstat(pf["lo_e"], p)[0] - COST_LO,
                        LS_gross_mean=pstat(pf["ls_g"], p)[0],
                        LS_net_mean=pstat(pf["ls_e"], p)[0] - COST_LS,
                        n_rebal=pstat(pf["ls_e"], p)[1],
                    ))
reg = pd.DataFrame(rows)

# BH on OOS IC tests (all groups)
oos = reg.period.eq("OOS")
pv = reg.loc[oos, "IC_p"].fillna(1.0).values
m_ = len(pv)
order = np.argsort(pv)
passed = np.zeros(m_, bool)
thr_ok = [k for k, i in enumerate(order, 1) if pv[i] <= k / m_ * BH_Q]
if thr_ok:
    kmax = max(thr_ok)
    passed[order[:kmax]] = True
reg["bh_pass"] = ""
reg.loc[oos, "bh_pass"] = np.where(passed, "yes", "no")

# ----------------------------------------------------------------- placebo (OOS, group all)
PLAC = {}
oos_ok = PERM["OOS"] & GMASK["all"]
for f in FEATS:
    for h in HS:
        for t in TGTS:
            fp_all = L[f + "_p"].values
            ee, ge = L[f"e_{t}_{h}"].values, L[f"g_{t}_{h}"].values
            S = oos_ok & np.isfinite(fp_all) & np.isfinite(ee) & np.isfinite(ge)
            idx = np.flatnonzero(S)
            code = POS[idx]
            base_order = np.argsort(code, kind="stable")
            rb = RB[h][idx]
            vals, e = fp_all[idx], ee[idx]
            draws = []
            for _ in range(N_PLACEBO):
                key = RNG.random(len(idx))
                order2 = np.lexsort((key, code))
                newfp = np.empty(len(idx))
                newfp[base_order] = vals[order2]
                top, bot = rb & (newfp >= 0.8), rb & (newfp <= 0.2)
                def bm(sel):
                    c = np.bincount(code[sel], minlength=ND).astype(float)
                    s = np.bincount(code[sel], weights=e[sel], minlength=ND)
                    return np.where(c > 0, s / np.maximum(c, 1), np.nan)
                ls = bm(top) - bm(bot)
                draws.append(np.nanmean(ls[DATE_PER["OOS"]]) - COST_LS)
            PLAC[(f, h, t)] = float(np.quantile(draws, 0.95))

# ----------------------------------------------------------------- pass rule
reg["status"] = ""
for f in FEATS:
    for h in HS:
        for t in TGTS:
            sel = (reg.feature == f) & (reg.horizon == h) & (reg.target == t) & (reg.group == "all")
            d = reg[sel & (reg.period == "DEV")].iloc[0]
            v = reg[sel & (reg.period == "VAL")].iloc[0]
            o = reg[sel & (reg.period == "OOS")].iloc[0]
            ok_ = (np.sign(d.IC_mean) == np.sign(v.IC_mean)) and o.bh_pass == "yes" \
                and o.LS_net_mean > 0 and o.LS_net_mean > PLAC[(f, h, t)] and d.LS_net_mean > 0
            reg.loc[sel & (reg.period == "OOS"), "status"] = "PASS" if ok_ else "FAIL"
            reg.loc[sel & (reg.period == "OOS"), "placebo95"] = PLAC[(f, h, t)]
reg.loc[reg.group != "all", "status"] = "n/a (conditioning split)"
reg.loc[(reg.group == "all") & (reg.period != "OOS"), "status"] = "n/a (DEV/VAL)"
# fix status for OOS group-all rows only
reg.loc[(reg.group == "all") & (reg.period == "OOS") & (reg.status == ""), "status"] = "FAIL"

# ----------------------------------------------------------------- DSR for best OOS executable L/S variant
best = None
sr_all = []
for (f, h, t, g), (ic, pf) in store.items():
    if g != "all":  # DSR family = group-all variants only (conditioning splits have very few OOS rebalances)
        continue
    arr = pf["ls_e"][DATE_PER["OOS"]] - COST_LS
    arr = arr[np.isfinite(arr)]
    if len(arr) < 3:
        continue
    sr = arr.mean() / arr.std(ddof=1)
    sr_all.append(sr)
    cand = (arr.mean(), (f, h, t, g), arr, sr)
    if best is None or cand[0] > best[0]:
        best = cand
V_SR = float(np.var(sr_all, ddof=1))
N = N_VARIANTS
e_max = math.sqrt(V_SR) * ((1 - EULER) * NORM.inv_cdf(1 - 1 / N) + EULER * NORM.inv_cdf(1 - 1 / (N * math.e)))
_, bkey, barr, bsr = best
Tn = len(barr)
skew = np.mean(((barr - barr.mean()) / barr.std()) ** 3)
kurt = np.mean(((barr - barr.mean()) / barr.std()) ** 4)
dsr = NORM.cdf((bsr - e_max) * math.sqrt(Tn - 1) / math.sqrt(1 - skew * bsr + (kurt - 1) / 4 * bsr ** 2))
dsr_info = dict(best=bkey, oos_mean_net=best[0], SR=bsr, T=Tn, skew=skew, kurt=kurt,
                N_variants=N, n_ls_trials=len(sr_all), n_trials_note="42 LS variants (group all) used for variance; N counts all 504 portfolio variants", V_SR=V_SR, SR0=e_max, DSR=dsr)

# ----------------------------------------------------------------- MI and interaction screens (DEV only)
def mi_bits(x_bin, y_bin, nb=5):
    j = np.zeros((nb, nb))
    np.add.at(j, (x_bin, y_bin), 1)
    p = j / j.sum()
    px, py = p.sum(1, keepdims=True), p.sum(0, keepdims=True)
    nz = p > 0
    return float((p[nz] * np.log2(p[nz] / (px @ py)[nz])).sum())


dev = PERM["DEV"] & GMASK["all"]
mi_rows = []
for h in HS:
    yr = np.full(len(L), np.nan)
    ee = L[f"e_raw_{h}"].values
    m0 = dev & np.isfinite(ee)
    sub = pd.DataFrame({"date": POS[m0], "e": ee[m0]})
    yr[m0] = sub.groupby("date")["e"].rank(pct=True).values
    for f in FEATS:
        fp = L[f + "_p"].values
        m = m0 & np.isfinite(fp) & np.isfinite(yr)
        xb = np.clip(np.floor(fp[m] * 5).astype(int), 0, 4)
        yb = np.clip(np.floor(yr[m] * 5).astype(int), 0, 4)
        mi_rows.append(dict(feature=f, horizon=h, MI_bits=mi_bits(xb, yb), n=int(m.sum())))
mi = pd.DataFrame(mi_rows)
mi_rank = mi.groupby("feature").MI_bits.mean().sort_values(ascending=False)
TOP3 = list(mi_rank.index[:3])

inter_rows = []
for h in HS:
    ee = L[f"e_raw_{h}"].values
    m0 = dev & np.isfinite(ee) & np.isfinite(L[TOP3[0] + "_p"].values) & np.isfinite(L[TOP3[1] + "_p"].values) \
        & np.isfinite(L[TOP3[2] + "_p"].values)
    idx = np.flatnonzero(m0)
    codes = POS[idx]
    base_order = np.argsort(codes, kind="stable")
    y = ee[idx]
    for a, b in [(0, 1), (0, 2), (1, 2)]:
        fa, fb = TOP3[a], TOP3[b]
        xa = np.clip(np.floor(L[fa + "_p"].values[idx] * 3).astype(int), 0, 2)
        xb = np.clip(np.floor(L[fb + "_p"].values[idx] * 3).astype(int), 0, 2)
        cell = xa * 3 + xb

        def stat(yy):
            cnt = np.bincount(cell, minlength=9).astype(float)
            s = np.bincount(cell, weights=yy, minlength=9)
            M = np.where(cnt > 0, s / np.maximum(cnt, 1), np.nan).reshape(3, 3)
            gm = np.nanmean(M)
            rm = np.nanmean(M, axis=1, keepdims=True)
            cm = np.nanmean(M, axis=0, keepdims=True)
            resid = M - (rm + cm - gm)
            return float(np.nanmean(resid ** 2)), M
        obs, M = stat(y)
        null = []
        for _ in range(N_SHUF):
            key = RNG.random(len(idx))
            order2 = np.lexsort((key, codes))
            yy = np.empty(len(idx))
            yy[base_order] = y[order2]
            null.append(stat(yy)[0])
        p_int = (1 + sum(v >= obs for v in null)) / (1 + N_SHUF)
        inter_rows.append(dict(horizon=h, pair=f"{fa} x {fb}", interaction_var=obs,
                               null_95th=float(np.quantile(null, 0.95)), p_shuffle=p_int,
                               noted=p_int < 0.05, n=len(idx),
                               cell_means=" / ".join(f"{v:.4f}" for v in M.ravel())))
inter = pd.DataFrame(inter_rows)

# ----------------------------------------------------------------- outputs
reg["feature"] = reg.feature.astype(str)
reg.to_csv(os.path.join(HERE, "registry.csv"), index=False, float_format="%.6g")


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, rr in df.iterrows():
        vals = []
        for c in cols:
            v = rr[c]
            if isinstance(v, float):
                vals.append("" if not np.isfinite(v) else f"{v:.4g}")
            else:
                vals.append(str(v))
        out.append("| " + " | ".join(vals) + " |")
    return "\n".join(out)


lines = ["# Cross-sectional ranking v2: full output", "",
         f"Variants (portfolio specs) counted for DSR: {N_VARIANTS}. IC tests (OOS, BH family): {m_}.", ""]
lines += ["## 1. Mutual information (DEV only, bits, 5 bins, raw forward rank)", md(mi.round(4)), "",
          "Feature ranking by mean MI across horizons:", md(mi_rank.reset_index().rename(columns={"MI_bits": "mean_MI"}).round(4)), ""]
lines += [f"DEV-selected top-3 features (frozen for interaction screen): {TOP3}", ""]
lines += ["## 2. Nonlinear interaction screen (DEV only, 200 within-day shuffles)", md(inter.round(6)), ""]
lines += ["## 3. Main results, group = all, by period (IC on executable window; portfolios gross and net)"]
main = reg[reg.group == "all"][["feature", "horizon", "target", "period", "n_days", "IC_mean", "IC_t", "IC_p",
                                "LO_gross_mean", "LO_net_mean", "LS_gross_mean", "LS_net_mean", "n_rebal"]]
lines += [md(main.round(6)), ""]
lines += ["## 4. OOS placebo (95th percentile of OOS executable L/S mean, 200 within-day permutations)",
          md(pd.DataFrame([dict(feature=k[0], horizon=k[1], target=k[2], placebo95=v) for k, v in PLAC.items()]).round(6)), ""]
lines += ["## 5. Deflated Sharpe Ratio (best OOS executable long-short variant)", md(pd.DataFrame([dsr_info]).astype(str)), ""]
lines += ["## 6. Conditioning splits (OOS, executable)",
          md(reg[(reg.period == "OOS") & (reg.group != "all")][["feature", "horizon", "target", "group", "n_days",
                                                              "IC_mean", "IC_t", "IC_p", "bh_pass", "LS_net_mean"]].round(6)), ""]
lines += ["## 7. Full registry", "See registry.csv (one row per feature x horizon x target x group x period)."]
open(os.path.join(HERE, "output.md"), "w").write("\n".join(lines) + "\n")

print("tests:", len(reg), "OOS IC tests:", m_, "BH passes:", int(passed.sum()))
print("PASS rows:", int((reg.status == "PASS").sum()))
print("DSR:", dsr_info)
print("MI rank:", mi_rank.round(4).to_dict())
print(inter[["horizon", "pair", "interaction_var", "null_95th", "p_shuffle"]].to_string())
