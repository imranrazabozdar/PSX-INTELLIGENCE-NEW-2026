#!/usr/bin/env python3
"""Pre-registered PSX lead-lag study. Implements research/quant_discovery/PLAN.md exactly.

Run:  PSX_DATA=<folder with wy_panel.pkl and indices.csv> python3 leadlag.py
Writes output.md and registry.csv next to this file. Uses numpy and pandas only.
"""
from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

T_START = time.time()
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = Path(os.environ.get(
    "PSX_DATA",
    "/tmp/claude-0/-home-user-PSX-INTELLIGENCE-NEW-2026/5902a80b-3ad6-571c-8ce7-f8425445f905/scratchpad",
))

ND = NormalDist()
EULER = 0.5772156649015329
DEV0, DEV1 = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-06-30")
OOS0, OOS1 = pd.Timestamp("2025-07-01"), pd.Timestamp("2026-12-01")
COST = 0.005          # round trip
MAXABS = 0.40         # corporate-action filter on daily close-to-close returns
MIN_VOL = 100_000
LEADERS = ["L1", "L2", "L3"]
LEAD_DESC = {
    "L1": "KSE-100 day-t return",
    "L2": "top-20 turnover equal-weight day-t return (ex-follower)",
    "L3": "sector-peer equal-weight day-t return (ex-follower)",
}
GROUPS = ["bottom", "top"]
HORIZONS = [1, 3]
MODES = ["open", "close"]
Q_BH = 0.10
N_DRAWS = 200
DRAW_SEED = 20260101


def phi(x: float) -> float:
    return ND.cdf(x)


def pval2(t: float) -> float:
    return 2.0 * (1.0 - ND.cdf(abs(t)))


# ---------------------------------------------------------------- data
def load():
    panel = pd.read_pickle(DATA / "wy_panel.pkl")
    panel = panel[["date", "symbol", "open", "high", "low", "close", "volume"]].copy()
    panel["symbol"] = panel["symbol"].astype(str)
    panel["date"] = pd.to_datetime(panel["date"])
    panel = panel.drop_duplicates(["date", "symbol"], keep="last")
    idx = pd.read_csv(DATA / "indices.csv")
    idx = idx[idx["symbol"] == "KSE 100"].copy()
    idx["date"] = pd.to_datetime(idx["date"])
    idx = idx.drop_duplicates("date", keep="last").set_index("date").sort_index()
    cal = pd.DatetimeIndex(sorted(set(panel["date"]) | set(idx.index)))
    wide = {
        f: panel.pivot(index="date", columns="symbol", values=f).reindex(cal).sort_index(axis=1)
        for f in ["open", "close", "volume"]
    }
    kse = idx["close"].reindex(cal).astype(float)
    return wide, kse, cal


def sectors_for(syms):
    m = json.loads((REPO / "backend" / "symbol_names.json").read_text())["map"]
    out = []
    for s in syms:
        v = m.get(s) or {}
        out.append((v.get("sector") or "").strip())
    return np.array(out, dtype=object)


# ---------------------------------------------------------------- stats helpers
def ols_cluster(d: pd.DataFrame, lead: str, ycol: str) -> dict:
    X = np.column_stack([np.ones(len(d)), d[lead].to_numpy(float), d["own"].to_numpy(float)])
    y = d[ycol].to_numpy(float)
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    codes, uniq = pd.factorize(d["date"])
    G = len(uniq)
    n, k = X.shape
    S = np.zeros((G, k))
    np.add.at(S, codes, X * e[:, None])
    V = XtX_inv @ (S.T @ S) @ XtX_inv * (G / (G - 1)) * ((n - 1) / (n - k))
    se = math.sqrt(V[1, 1])
    t = b[1] / se
    return dict(n=n, G=G, coef=b[1], tstat=t, p=pval2(t), own_coef=b[2])


def bh_reject(p, q: float) -> np.ndarray:
    p = np.asarray(p, float)
    p = np.where(np.isnan(p), 1.0, p)
    m = len(p)
    order = np.argsort(p)
    below = p[order] <= q * np.arange(1, m + 1) / m
    passed = np.zeros(m, dtype=bool)
    if below.any():
        kmax = np.max(np.nonzero(below)[0])
        passed[order[: kmax + 1]] = True
    return passed


def moments(x: np.ndarray):
    m, s = x.mean(), x.std(ddof=0)
    z = (x - m) / s
    return float((z ** 3).mean()), float((z ** 4).mean())


def sr0_from(sr_values, n_trials: int) -> float:
    v = float(np.nanvar(np.asarray(sr_values, float), ddof=1))
    a = (1 - EULER) * ND.inv_cdf(1 - 1 / n_trials)
    b = EULER * ND.inv_cdf(1 - 1 / (n_trials * math.e))
    return math.sqrt(v) * (a + b)


def dsr_val(sr: float, T: int, g3: float, g4: float, sr0: float) -> float:
    den = 1 - g3 * sr + (g4 - 1) / 4 * sr * sr
    if not np.isfinite(sr) or den <= 0:
        return float("nan")
    return phi((sr - sr0) * math.sqrt(T - 1) / math.sqrt(den))


def period_days(cal, per):
    lo, hi = (DEV0, DEV1) if per == "DEV" else (OOS0, OOS1)
    return cal[(cal >= lo) & (cal <= hi)]


def trade_stats(tr: pd.DataFrame, per: str, cal) -> dict:
    t = tr[tr["period"] == per]
    net = t["net"].to_numpy(float)
    days = period_days(cal, per)
    d = t.groupby("date")["net"].mean().reindex(days).fillna(0.0).to_numpy(float)
    n = len(net)
    out = dict(n=n, daily=d)
    if n == 0:
        out.update(mean=np.nan, median=np.nan, win=np.nan, pf=np.nan, sharpe=np.nan, mdd=np.nan, sr_daily=np.nan)
        return out
    sd = d.std(ddof=1)
    cum = np.cumprod(1 + d)
    gains = net[net > 0].sum()
    losses = -net[net <= 0].sum()
    out.update(
        mean=net.mean(),
        median=float(np.median(net)),
        win=float((net > 0).mean()),
        pf=float(gains / losses) if losses > 0 else float("nan"),
        sharpe=float(d.mean() / sd * math.sqrt(252)) if sd > 0 else float("nan"),
        mdd=float((cum / np.maximum.accumulate(cum) - 1).min()),
        sr_daily=float(d.mean() / sd) if sd > 0 else float("nan"),
    )
    return out


# ---------------------------------------------------------------- main
def main():
    wide, kse, cal = load()
    O, C, V = wide["open"], wide["close"], wide["volume"]
    syms = list(C.columns)
    nT, nS = len(cal), len(syms)
    print(f"calendar={nT} symbols={nS}", flush=True)

    # --- returns, usability, liquidity
    R = C / C.shift(1) - 1
    Rv = R.where(R.abs() <= MAXABS)                       # valid daily returns only
    usable_df = ((V >= MIN_VOL) & (C > 0)).astype(bool)
    usable = usable_df.to_numpy()
    TM = (C * V).rolling(60, min_periods=40).median()     # trailing 60d median turnover, data to t
    RR = Rv.where(usable_df)                               # valid day-t return on usable stock-days
    RR0 = RR.fillna(0.0).to_numpy(float)
    Vld = RR.notna().to_numpy(float)
    Own = Rv.to_numpy(float)

    n_ret_total = int(R.notna().sum().sum())
    n_ret_filtered = int((R.abs() > MAXABS).sum().sum())

    # --- leaders
    RK = kse / kse.shift(1) - 1
    RKv = RK.where(RK.abs() <= MAXABS)
    L1 = np.repeat(RKv.to_numpy(float)[:, None], nS, axis=1)

    rk = TM.shift(1).rank(axis=1, ascending=False, method="first").to_numpy(float)  # as of t-1
    in20, in21 = rk <= 20, rk <= 21
    S20 = (RR0 * in20).sum(1)[:, None]
    C20 = (Vld * in20).sum(1)[:, None]
    S21 = (RR0 * in21).sum(1)[:, None]
    C21 = (Vld * in21).sum(1)[:, None]
    # follower inside top-20 -> top-21 minus follower (20 peers); otherwise top-20
    sum2 = np.where(in20, S21 - RR0, S20)
    cnt2 = np.where(in20, C21 - Vld, C20)
    L2 = np.where(cnt2 >= 10, sum2 / np.where(cnt2 > 0, cnt2, 1), np.nan)
    n_peers_l2 = np.where(in20, C21 - Vld, C20)

    sec = sectors_for(syms)
    secs = sorted({s for s in sec if s})
    Msec = (sec[:, None] == np.array(secs, dtype=object)[None, :]).astype(float)
    has_sec = Msec.sum(1) > 0
    sums = RR0 @ Msec
    cnts = Vld @ Msec
    S3 = sums @ Msec.T - RR0            # sector sum over the other members
    C3 = cnts @ Msec.T - Vld
    L3 = np.where(has_sec[None, :] & (C3 >= 3), S3 / np.where(C3 > 0, C3, 1), np.nan)

    # --- targets (close-to-close, valid returns only)
    ok1 = Rv.shift(-1).notna()
    Y1 = (C.shift(-1) / C - 1).where(ok1).to_numpy(float)
    ok3 = ok1 & Rv.shift(-2).notna() & Rv.shift(-3).notna()
    Y3 = (C.shift(-3) / C - 1).where(ok3).to_numpy(float)

    # --- liquidity buckets (terciles of trailing turnover among usable stocks that day)
    pct = TM.where(usable_df).rank(axis=1, pct=True).to_numpy(float)
    bucket = np.where(pct <= 1 / 3, "bottom", np.where(pct > 2 / 3, "top", "")).astype(object)

    per_date = np.select(
        [(cal >= DEV0) & (cal <= DEV1), (cal >= OOS0) & (cal <= OOS1)], ["DEV", "OOS"], ""
    )
    per_rep = np.repeat(per_date.astype(object), nS)
    cal_rep = np.repeat(cal.values, nS)
    sym_rep = np.tile(np.array(syms, dtype=object), nT)

    def flat(a):
        return np.asarray(a).ravel()

    Lg = pd.DataFrame({
        "date": cal_rep,
        "period": per_rep,
        "sym": sym_rep,
        "usable": flat(usable),
        "bucket": flat(bucket),
        "own": flat(Own),
        "L1": flat(L1),
        "L2": flat(L2),
        "L3": flat(L3),
        "Y1": flat(Y1),
        "Y3": flat(Y3),
    })

    # --- sample diagnostics
    diag = []
    for per in ["DEV", "OOS"]:
        for g in GROUPS:
            m = (Lg.period == per) & Lg.usable & (Lg.bucket == g)
            diag.append(dict(period=per, group=g, usable_stock_days=int(m.sum()),
                             mean_L2_peers=float(np.nanmean(n_peers_l2[(per_date == per)[:, None].repeat(nS, 1) & usable & (bucket == g)]))
                             if m.sum() else np.nan))

    # --- 12 pooled slope tests
    tests = []
    for lead in LEADERS:
        for h in HORIZONS:
            for g in GROUPS:
                tests.append(dict(id=f"{lead}_h{h}_{g}", lead=lead, h=h, group=g,
                                  ycol="Y1" if h == 1 else "Y3"))
    reg = {}
    for t in tests:
        for per in ["DEV", "OOS"]:
            d = Lg[(Lg.period == per) & Lg.usable & (Lg.bucket == t["group"]) & Lg.own.notna()
                   & Lg[t["lead"]].notna() & Lg[t["ycol"]].notna()]
            reg[(t["id"], per)] = ols_cluster(d, t["lead"], t["ycol"])
    oos_p = [reg[(t["id"], "OOS")]["p"] for t in tests]
    bh = bh_reject(oos_p, Q_BH)
    for t, b in zip(tests, bh):
        t["bh_pass"] = bool(b)
    print(f"regressions done {time.time()-T_START:.1f}s", flush=True)

    # --- thresholds: 80th pct of DEV leader distribution
    dev_dates = (cal >= DEV0) & (cal <= DEV1)
    q80 = {}
    q80["L1"] = float(pd.Series(RKv.to_numpy(float)[dev_dates]).dropna().quantile(0.8))
    dev_rows = dev_dates[:, None] & usable
    for lead, arr in (("L2", L2), ("L3", L3)):
        vals = arr[dev_rows]
        q80[lead] = float(np.nanquantile(vals[~np.isnan(vals)], 0.8))

    # --- trading variants (12 tests x 2 entry modes) and benchmark pools
    def win_ok(a, b):
        ok = pd.DataFrame(True, index=cal, columns=syms)
        for j in range(a, b + 1):
            ok &= Rv.shift(-j).notna()
        return ok

    trades = {}
    pools = {}
    for h in HORIZONS:
        for mode in MODES:
            if mode == "open":
                ent, ext, wok = O.shift(-1), C.shift(-h), win_ok(1, h)
            else:
                ent, ext, wok = C.shift(-1), C.shift(-(1 + h)), win_ok(1, 1 + h)
            e = ent.to_numpy(float)
            x = ext.to_numpy(float)
            with np.errstate(all="ignore"):
                good = wok.to_numpy(bool) & (e > 0) & (x > 0)
                gross = np.where(good, x / e - 1, np.nan)
            gf = flat(gross)
            for g in GROUPS:
                m = usable & (bucket == g) & ~np.isnan(gross)
                mf = flat(m)
                pools[(h, mode, g)] = pd.DataFrame({
                    "date": cal_rep[mf], "period": per_rep[mf], "net": gf[mf] - COST,
                })
            for lead, Lv in (("L1", L1), ("L2", L2), ("L3", L3)):
                base = usable & ~np.isnan(gross) & ~np.isnan(Own) & ~np.isnan(Lv) \
                    & (Lv >= q80[lead]) & (Own < Lv)
                for g in GROUPS:
                    m = flat(base & (bucket == g))
                    trades[(f"{lead}_h{h}_{g}", mode)] = pd.DataFrame({
                        "date": cal_rep[m], "period": per_rep[m], "sym": sym_rep[m],
                        "net": gf[m] - COST, "lead": flat(Lv)[m], "own": flat(Own)[m],
                    })
    print(f"trades built {time.time()-T_START:.1f}s", flush=True)

    # --- per-variant stats (all 24 variants count as trials)
    vstats = {}
    for key, tr in trades.items():
        for per in ["DEV", "OOS"]:
            vstats[(key, per)] = trade_stats(tr, per, cal)
    n_trials = len(trades)
    sr0 = sr0_from([vstats[(k, "OOS")]["sr_daily"] for k in trades], n_trials)
    dsr_oos = {}
    for key in trades:
        st = vstats[(key, "OOS")]
        if st["n"] == 0:
            dsr_oos[key] = float("nan")
            continue
        g3, g4 = moments(st["daily"])
        dsr_oos[key] = dsr_val(st["sr_daily"], len(st["daily"]), g3, g4, sr0)

    # tradable variant per test = higher DEV mean net return (chosen on DEV only)
    tradable = {}
    for t in tests:
        tid = t["id"]
        means = {m: vstats[((tid, m), "DEV")]["mean"] for m in MODES}
        tradable[tid] = max(MODES, key=lambda m: -np.inf if np.isnan(means[m]) else means[m])
    for t in tests:
        t["mode"] = tradable[t["id"]]

    # best variant: highest DEV Sharpe (chosen on DEV only); post-hoc highest OOS Sharpe shown too
    dev_sh = {k: vstats[(k, "DEV")]["sharpe"] for k in trades}
    best_key = max(trades, key=lambda k: -np.inf if np.isnan(dev_sh[k]) else dev_sh[k])
    oos_sh = {k: vstats[(k, "OOS")]["sharpe"] for k in trades}
    posthoc_key = max(trades, key=lambda k: -np.inf if np.isnan(oos_sh[k]) else oos_sh[k])

    # --- benchmark: random usable stock-days, same group, same dates, same trade count
    bench = {}
    rng = np.random.default_rng(DRAW_SEED)
    for t in tests:
        tid, mode = t["id"], t["mode"]
        for per in ["DEV", "OOS"]:
            tr = trades[(tid, mode)]
            st = vstats[((tid, mode), per)]
            if st["n"] == 0:
                bench[(tid, per)] = dict(mean=np.nan, lo=np.nan, hi=np.nan, frac_ge=np.nan)
                continue
            pool = pools[(t["h"], mode, t["group"])]
            pool = pool[pool["period"] == per]
            pg = {d: g["net"].to_numpy(float) for d, g in pool.groupby("date")}
            counts = tr[tr["period"] == per].groupby("date").size()
            sums_d = np.zeros(N_DRAWS)
            tot = 0
            for d, k in counts.items():
                vals = pg.get(d)
                if vals is None or len(vals) < k:
                    continue
                keys = rng.random((N_DRAWS, len(vals)))
                sel = np.argpartition(keys, k - 1, axis=1)[:, :k]
                sums_d += vals[sel].sum(1)
                tot += k
            draws = sums_d / tot
            bench[(tid, per)] = dict(
                mean=float(draws.mean()), lo=float(np.percentile(draws, 5)),
                hi=float(np.percentile(draws, 95)), frac_ge=float((draws >= st["mean"]).mean()),
                n_used=tot,
            )
    print(f"benchmark done {time.time()-T_START:.1f}s", flush=True)

    # ---------------------------------------------------------- registry
    reg_rows = []
    for t in tests:
        tid = t["id"]
        ro, rd = reg[(tid, "OOS")], reg[(tid, "DEV")]
        so = vstats[((tid, t["mode"]), "OOS")]
        sd_ = vstats[((tid, t["mode"]), "DEV")]
        hyp = (f"Follower {t['group']}-liquidity stocks: {LEAD_DESC[t['lead']]} predicts "
               f"{'r(t+1)' if t['h'] == 1 else 'cum r(t+1..t+3)'}")
        sign_ok = np.sign(ro["coef"]) == np.sign(rd["coef"])
        dsr_t = dsr_oos[((tid, t["mode"]))]
        reasons = []
        if not sign_ok:
            reasons.append("OOS sign differs from DEV")
        if not t["bh_pass"]:
            reasons.append("fails BH q=10%")
        if not (so["mean"] > 0):
            reasons.append("tradable OOS mean <= 0 after costs")
        if not (dsr_t > 0.95):
            reasons.append(f"DSR {dsr_t:.3f} <= 0.95")
        t["status"] = "PASS" if not reasons else "FAIL: " + "; ".join(reasons)
        t["sign_ok"] = bool(sign_ok)
        t["dsr_t"] = dsr_t
        t["so"], t["sd"], t["ro"], t["rd"] = so, sd_, ro, rd
        for per, r, s in (("DEV", rd, sd_), ("OOS", ro, so)):
            reg_rows.append(dict(
                id=tid, hypothesis=hyp, leader=t["lead"], horizon=t["h"], liquidity_group=t["group"],
                period=per, n=r["n"], coef=r["coef"], tstat=r["tstat"], p=r["p"],
                bh_pass=(t["bh_pass"] if per == "OOS" else ""),
                mean_ret=s["mean"], win_rate=s["win"], pf=s["pf"], sharpe=s["sharpe"],
                dsr=(dsr_t if per == "OOS" else ""),
                status=(t["status"] if per == "OOS" else "DEV screen only"),
                trade_mode=t["mode"],
            ))
    registry = pd.DataFrame(reg_rows)
    registry.to_csv(HERE / "registry.csv", index=False, float_format="%.6g")

    # ---------------------------------------------------------- output.md
    def f(x, nd=4):
        if x is None or (isinstance(x, float) and np.isnan(x)) or x == "":
            return "n/a"
        if isinstance(x, (bool, np.bool_)):
            return "yes" if x else "no"
        if isinstance(x, (int, np.integer)):
            return str(int(x))
        return f"{x:.{nd}f}"

    def md(rows, headers):
        lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
        for r in rows:
            lines.append("| " + " | ".join(str(c) for c in r) + " |")
        return "\n".join(lines)

    out = []
    out.append("# PSX lead-lag study: output tables\n")
    out.append("Generated by `leadlag.py` from `PLAN.md`. DEV = 2022-01-01..2025-06-30, OOS = 2025-07-01..2026-12-01.\n")
    out.append("## 0. Data and sample diagnostics\n")
    out.append(f"- Calendar days: {nT}; symbols: {nS}; usable stock-days by group are below.")
    out.append(f"- Close-to-close returns: {n_ret_total} finite; {n_ret_filtered} with |ret| > 0.40 set to NaN (corporate-action filter).")
    out.append(f"- Sector coverage: {int(has_sec.sum())} of {nS} symbols have a sector string; {len(secs)} distinct sectors. "
               f"Largest sector: {pd.Series(sec[has_sec]).value_counts().index[0]} "
               f"({int(pd.Series(sec[has_sec]).value_counts().iloc[0])} symbols).")
    out.append(f"- 80th-percentile leader thresholds (DEV): L1 = {q80['L1']:.5f}, L2 = {q80['L2']:.5f}, L3 = {q80['L3']:.5f}.")
    out.append("")
    out.append(md([[d["period"], d["group"], d["usable_stock_days"], f(d["mean_L2_peers"], 1)] for d in diag],
                  ["period", "liquidity group", "usable stock-days", "mean L2 peers (approx)"]))
    out.append("")

    out.append("## 1. Pooled slope tests (target ~ leader + own day-t return; SE clustered by date)\n")
    rows = []
    for t in tests:
        rd, ro = t["rd"] if "rd" in t else reg[(t["id"], "DEV")], t["ro"]
        rows.append([t["id"], t["lead"], t["h"], t["group"],
                     rd["n"], f(rd["coef"], 5), f(rd["tstat"], 2), f(rd["p"], 4),
                     ro["n"], f(ro["coef"], 5), f(ro["tstat"], 2), f(ro["p"], 4),
                     f(t["sign_ok"]), f(t["bh_pass"])])
    out.append(md(rows, ["id", "leader", "h", "group", "DEV n", "DEV coef", "DEV t", "DEV p",
                         "OOS n", "OOS coef", "OOS t", "OOS p", "OOS sign = DEV", "BH pass (OOS, q=0.10)"]))
    out.append("")

    out.append(f"## 2. Trading translation, all 24 variants (net of 0.5% round trip). DSR uses N={n_trials} trials\n")
    rows = []
    for key in trades:
        tid, mode = key
        sd_, so = vstats[(key, "DEV")], vstats[(key, "OOS")]
        t_ = next(x for x in tests if x["id"] == tid)
        rows.append([tid, mode, "yes" if t_["mode"] == mode else "",
                     sd_["n"], f(sd_["mean"], 5), f(sd_["win"], 3), f(sd_["pf"], 3), f(sd_["sharpe"], 3),
                     so["n"], f(so["mean"], 5), f(so["median"], 5), f(so["win"], 3), f(so["pf"], 3),
                     f(so["sharpe"], 3), f(so["mdd"], 3), f(dsr_oos[key], 3)])
    out.append(md(rows, ["id", "entry", "tradable", "DEV n", "DEV mean", "DEV win", "DEV PF", "DEV Sharpe",
                         "OOS n", "OOS mean", "OOS median", "OOS win", "OOS PF", "OOS Sharpe", "OOS MaxDD", "OOS DSR"]))
    out.append("\n'open' = entry open(t+1), exit close(t+h). 'close' = entry close(t+1), exit close(t+1+h). "
               "Sharpe is annualized on the daily series (zero on no-trade days). DSR is on the OOS daily series.\n")

    out.append("## 3. Benchmark: random usable stock-days, same liquidity group, same dates, same trade count\n")
    rows = []
    for t in tests:
        for per in ["DEV", "OOS"]:
            b = bench[(t["id"], per)]
            st = vstats[((t["id"], t["mode"]), per)]
            rows.append([t["id"], t["mode"], per, st["n"], f(st["mean"], 5), f(b["mean"], 5),
                         f"[{b['lo']:.5f}, {b['hi']:.5f}]" if not np.isnan(b["mean"]) else "n/a",
                         f(b["frac_ge"], 3)])
    out.append(md(rows, ["id", "entry", "period", "strategy n", "strategy mean", "benchmark mean",
                         "benchmark 5-95%", "frac draws >= strategy"]))
    out.append(f"\nDraws: {N_DRAWS}, sampling without replacement within each date.\n")

    out.append("## 4. Best trading variant and deflated Sharpe\n")
    for label, key in (("Best by DEV Sharpe (pre-registered choice)", best_key),
                       ("Highest OOS Sharpe (post-hoc label only, not used for pass)", posthoc_key)):
        so, sd_ = vstats[(key, "OOS")], vstats[(key, "DEV")]
        g3, g4 = moments(so["daily"])
        out.append(f"- **{label}:** `{key[0]}` entry `{key[1]}`. DEV Sharpe {f(sd_['sharpe'], 3)}, "
                   f"OOS Sharpe {f(so['sharpe'], 3)}, OOS mean net {f(so['mean'], 5)}, "
                   f"OOS n {so['n']}. OOS daily T = {len(so['daily'])}, skew {f(g3, 3)}, kurtosis {f(g4, 3)}, "
                   f"DSR = {f(dsr_oos[key], 4)}.")
    out.append(f"- Trial-variance SR0 (daily, from the {n_trials} OOS variant Sharpes) = {sr0:.5f}.\n")

    out.append("## 5. Pass rule (pre-registered)\n")
    rows = []
    for t in tests:
        rows.append([t["id"], t["mode"], f(t["sign_ok"]), f(t["bh_pass"]), f(t["so"]["mean"], 5),
                     f(t["dsr_t"], 3), t["status"]])
    out.append(md(rows, ["id", "tradable entry", "OOS sign = DEV", "BH pass", "OOS tradable mean",
                         "OOS DSR", "status"]))
    out.append("")
    (HERE / "output.md").write_text("\n".join(out) + "\n")

    npass = sum(1 for t in tests if t["status"] == "PASS")
    print(f"PASS count: {npass} / {len(tests)}")
    print(f"best DEV-Sharpe variant: {best_key}; posthoc OOS best: {posthoc_key}")
    print(f"done in {time.time()-T_START:.1f}s")


if __name__ == "__main__":
    main()
