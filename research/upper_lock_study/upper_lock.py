"""Upper-lock study (see PLAN.md). Usage: PSX_DATA=<folder with wy_panel.pkl, indices.csv> python upper_lock.py"""
import os
import numpy as np
import pandas as pd

S = os.environ["PSX_DATA"]
OUT = os.path.dirname(os.path.abspath(__file__))
DEV_END, START, OOS_END = pd.Timestamp("2025-06-30"), pd.Timestamp("2022-01-01"), pd.Timestamp("2026-12-01")
COST = 0.005
SCHED = [("2024-07-22", .10), ("2024-07-08", .095), ("2024-06-24", .09), ("2024-06-10", .085), ("2024-05-27", .08)]
rng = np.random.default_rng(11)


def pct(d):
    for s, p in SCHED:
        if d >= pd.Timestamp(s):
            return p
    return .075


def barrier(o, h, l, c, e):
    if e + 20 > len(c):
        return None
    ent = o[e]
    for k in range(e, e + 20):
        if l[k] <= ent * .9:
            return "FAIL", min(o[k], ent * .9) / ent - 1 - COST
        if h[k] >= ent * 1.2:
            return "WIN", max(o[k], ent * 1.2) / ent - 1 - COST
    return "NEUTRAL", c[e + 19] / ent - 1 - COST


P = pd.read_pickle(f"{S}/wy_panel.pkl").sort_values(["symbol", "date"])
P = P[P.symbol != "PASL"]
kse = pd.read_csv(f"{S}/indices.csv", parse_dates=["date"])
kse = kse[kse.symbol == "KSE 100"].set_index("date").close
kse_up = (kse > kse.rolling(200).mean())

days, trades, rand, ref = [], [], [], []
for sym, g in P.groupby("symbol"):
    g = g.reset_index(drop=True)
    o, h, l, c, v = (g[k].values.astype(float) for k in ["open", "high", "low", "close", "volume"])
    d = g.date.values
    n = len(g)
    pc = np.r_[np.nan, c[:-1]]
    lim = np.array([max(pct(pd.Timestamp(x)) * p, 1.0) if p == p else np.nan for x, p in zip(d, pc)])
    locked = c >= pc + lim - 0.01 - 1e-9
    lockd = np.nan_to_num(locked, nan=0).astype(bool)
    prev10 = pd.Series(lockd.astype(int)).rolling(10).sum().shift().fillna(0).values > 0
    liq = (v >= 1e5) & (v * c >= 2e6)
    first = lockd & ~prev10 & liq
    vol20 = pd.Series(v).rolling(20).mean().shift().values
    rv = np.where(vol20 > 0, v / vol20, np.nan)
    r = np.where(h - l > 0, h - l, np.nan)
    body = np.abs(c - o)
    lw, uw = np.minimum(o, c) - l, h - np.maximum(o, c)
    clv = (c - l) / r
    tags = {
        "consolidation": g.is_consolidating.values.astype(bool),
        "dry_up": g.dry_supply_flag.values.astype(bool),
        "hammer": (lw >= 2 * body) & (uw <= body) & (r > 0),
        "bull_engulf": (c > o) & (np.r_[np.nan, c[:-1]] < np.r_[np.nan, o[:-1]]) & (c >= np.r_[np.nan, o[:-1]]) & (o <= np.r_[np.nan, c[:-1]]),
        "inside_bar": (h < np.r_[np.nan, h[:-1]]) & (l > np.r_[np.nan, l[:-1]]),
        "strong_close": (clv >= .85) & (rv >= 1.5),
    }
    fut = np.array([first[t + 1:t + 6].any() for t in range(n)])
    for t in range(25, n - 5):
        dt = pd.Timestamp(d[t])
        if dt < START or dt > OOS_END or v[t] < 1e5:
            continue
        row = {"dev": dt <= DEV_END, "fut": fut[t]}
        row.update({k: bool(a[t]) for k, a in tags.items()})
        days.append(row)
        if liq[t] and rng.random() < .08:
            lab = barrier(o, h, l, c, t + 1)
            if lab:
                rand.append(dict(sym=sym, date=dt, label=lab[0], ret=lab[1]))
    busy = -1
    for L in np.where(first)[0]:
        dL = pd.Timestamp(d[L])
        if dL < START or dL > OOS_END:
            continue
        lab = barrier(o, h, l, c, L + 1)
        if lab:
            ref.append(dict(sym=sym, date=dL, label=lab[0], ret=lab[1], price=c[L]))
        for k in range(L + 1, min(L + 8, n - 1)):
            if rv[k] < 1.0 and l[k] > pc[L] and ((c[k] > o[k]) or (r[k] > 0 and lw[k] >= .5 * r[k])):
                if k + 1 <= busy:
                    break
                lab = barrier(o, h, l, c, k + 1)
                if lab:
                    trades.append(dict(sym=sym, lock_date=dL, date=pd.Timestamp(d[k + 1]), label=lab[0], ret=lab[1], price=c[L]))
                    busy = k + 21
                break

D, T, R, F = pd.DataFrame(days), pd.DataFrame(trades), pd.DataFrame(rand), pd.DataFrame(ref)
lines = []
pr = lambda s: (print(s), lines.append(s))

pr("## Test 1: pre-lock diagnostic (tag on day t, first lock within t+1..t+5)")
pr("| tag | period | tag days | P(lock | tag) | base P(lock) | lift | 95% CI |")
pr("|---|---|---|---|---|---|---|---|")
for per, m in [("dev", D.dev), ("OOS", ~D.dev)]:
    X = D[m]
    base = X.fut.mean()
    for k in ["consolidation", "dry_up", "hammer", "bull_engulf", "inside_bar", "strong_close"]:
        Y = X[X[k]]
        p = Y.fut.mean()
        se = np.sqrt(p * (1 - p) / max(len(Y), 1))
        pr(f"| {k} | {per} | {len(Y)} | {100*p:.2f}% | {100*base:.2f}% | {p/base:.2f} | {(p-1.96*se)/base:.2f}–{(p+1.96*se)/base:.2f} |")


def summ(x):
    if len(x) == 0:
        return "| 0 | | | |"
    return f"| {len(x)} | {100*(x.label=='WIN').mean():.1f}% | {100*(x.label=='FAIL').mean():.1f}% | {100*x.ret.mean():+.2f}% |"


def pval(x, rnd):
    obs = x.ret.mean() - rnd.ret.mean()
    pool = np.r_[x.ret.values, rnd.ret.values]
    cnt = 0
    for i in range(2000):
        rng.shuffle(pool)
        cnt += pool[:len(x)].mean() - pool[len(x):].mean() >= obs
    return (cnt + 1) / 2001


for Z in (T, R, F):
    Z["dev"] = Z.date <= DEV_END
    Z["ym"] = Z.date.dt.to_period("M")
for Z in (T, F):
    Z["kse_up"] = Z.date.map(kse_up).fillna(False).astype(bool)

pr("\n## Test 2: post-lock retest entry")
pr("| group | period | n | win | fail | avg net |")
pr("|---|---|---|---|---|---|")
pv = []
for per, dv in [("dev", True), ("OOS", False)]:
    Tm, Rm, Fm = T[T.dev == dv], R[R.dev == dv], F[F.dev == dv]
    Rm = Rm[Rm.ym.isin(Tm.ym)]
    pr(f"| random, same months | {per} " + summ(Rm))
    pr(f"| buy next open after lock | {per} " + summ(Fm))
    for name, m in [("retest, all", Tm.index == Tm.index), ("retest, <Rs10", Tm.price < 10), ("retest, >=Rs10", Tm.price >= 10),
                    ("retest, KSE up", Tm.kse_up), ("retest, KSE down", ~Tm.kse_up)]:
        x = Tm[m]
        line = f"| {name} | {per} " + summ(x)
        if not dv and len(x):
            p = pval(x, Rm)
            pv.append((name, p))
            line += f" p={p:.3f}"
        pr(line)
pv.sort(key=lambda z: z[1])
pr("\nBH (10%) on OOS retest comparisons vs random:")
for i, (name, p) in enumerate(pv, 1):
    pr(f"- {name}: p={p:.3f}, BH threshold {0.10*i/len(pv):.3f} -> {'PASS' if p <= 0.10*i/len(pv) else 'fail'}")
To = T[~T.dev]
pr(f"\nOOS retest trades by stock (top 5): {To.sym.value_counts().head(5).to_dict()}")
pr(f"OOS retest avg excluding top 2 stocks: {100*To[~To.sym.isin(To.sym.value_counts().index[:2])].ret.mean():+.2f}%")
pr(f"First-lock events: dev {int(F.dev.sum())}, OOS {int((~F.dev).sum())}")
open(f"{OUT}/output.md", "w").write("\n".join(lines) + "\n")
T.to_csv(f"{OUT}/retest_trades.csv", index=False)
