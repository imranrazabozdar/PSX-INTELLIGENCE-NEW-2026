"""Cross-sectional factor study (see PLAN.md). Usage: PSX_DATA=<folder with wy_panel.pkl, indices.csv> python xs_study.py"""
import math, os
import numpy as np
import pandas as pd

S = os.environ["PSX_DATA"]
OUT = os.path.dirname(os.path.abspath(__file__))
DEV_END = pd.Timestamp("2025-06-30")
COST = 0.005
rng = np.random.default_rng(2026)

P = pd.read_pickle(f"{S}/wy_panel.pkl")[["date", "symbol", "open", "close", "volume"]]
P = P[P.symbol != "PASL"].sort_values(["symbol", "date"]).copy()
P["date"] = pd.to_datetime(P.date)
g = P.groupby("symbol", sort=False)
P["ret"] = g.close.pct_change()
P.loc[P.ret.abs() > 0.40, "ret"] = np.nan
P["turn"] = P.close * P.volume
P["c5"] = g.close.shift(5)
P["c21"] = g.close.shift(21)
P["c252"] = g.close.shift(252)
P["vol20"] = g.ret.transform(lambda s: s.rolling(20, min_periods=15).std())
P["med60"] = g.turn.transform(lambda s: s.rolling(60, min_periods=45).median())
P["F1"] = -(P.close / P.c5 - 1)
P["F2"] = P.c21 / P.c252 - 1
P["F3"] = -P.vol20
P["F4"] = -np.log(P.med60)
P["fwd"] = g.close.shift(-5) / g.close.shift(-1) - 1  # entry close t+1, exit close t+5
P["fwd"] = P.fwd.where(P.fwd.abs() < 0.8)
P["usable"] = (P.volume >= 100_000) & (P.close > 0)
U = P[P.usable & P[["F1", "F2", "F3", "F4", "fwd"]].notna().all(axis=1)].copy()
FACT = ["F1", "F2", "F3", "F4"]
NAMES = {"F1": "rev5 (short-term reversal)", "F2": "mom12_1 (momentum)", "F3": "lowvol20 (low volatility)",
         "F4": "illiq60 (illiquidity)"}
for f in FACT:
    U[f + "_p"] = U.groupby("date")[f].rank(pct=True)

dates = sorted(U.date.unique())
rebal = dates[::5]  # non-overlapping 5-session rebalances


def daily_ic(df, f):
    r = df.assign(rf=df[f + "_p"], rr=df.groupby("date").fwd.rank(pct=True))
    return r.groupby("date").apply(lambda x: x.rf.corr(x.rr), include_groups=False).dropna()  # Spearman = Pearson on ranks


def spread(df, f, sel=None):
    """Net long-short decile spread per 5-day rebalance (equal weight, cost 1.0% of gross per period)."""
    out = []
    for d in rebal:
        x = df[df.date == d]
        if len(x) < 30:
            continue
        top = x[x[f + "_p"] >= 0.9].fwd.mean()
        bot = x[x[f + "_p"] <= 0.1].fwd.mean()
        out.append((d, top - bot - 2 * COST))
    return pd.Series(dict(out))


def perm_null(df, f, n=200):
    means = []
    for _ in range(n):
        d2 = df.copy()
        d2["perm"] = d2.groupby("date")[f + "_p"].transform(lambda s: rng.permutation(s.values))
        vals = []
        for d in rebal:
            x = d2[d2.date == d]
            if len(x) < 30:
                continue
            vals.append(x[x.perm >= 0.9].fwd.mean() - x[x.perm <= 0.1].fwd.mean() - 2 * COST)
        means.append(np.nanmean(vals))
    return np.nanpercentile(means, 95)


def ttest(x):
    x = pd.Series(x).dropna()
    if len(x) < 3:
        return float("nan"), float("nan")
    t = x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))
    p = math.erfc(abs(t) / math.sqrt(2))
    return t, p


dev_u, oos_u = U[U.date <= DEV_END], U[U.date > DEV_END]
rows = []
for f in FACT:
    rec = dict(factor=f, name=NAMES[f])
    for per, df in [("dev", dev_u), ("oos", oos_u)]:
        ic = daily_ic(df, f)
        t, p = ttest(ic)
        sp = spread(df, f)
        st, sp_p = ttest(sp)
        rec.update({f"{per}_ic": ic.mean(), f"{per}_ic_t": t, f"{per}_ic_p": p, f"{per}_spread": sp.mean(),
                    f"{per}_spread_t": st, f"{per}_periods": len(sp), f"{per}_hit": (sp > 0).mean()})
        # binned MI, dev only, descriptive
        if per == "dev":
            b = np.minimum((df[f + "_p"] * 5).astype(int), 4)
            y = pd.qcut(df.fwd.rank(method="first"), 5, labels=False)
            ct = pd.crosstab(b, y, normalize=True).values
            px, py = ct.sum(1, keepdims=True), ct.sum(0, keepdims=True)
            nz = ct > 0
            rec["dev_mi_bits"] = float((ct[nz] * np.log2(ct[nz] / (px @ py)[nz])).sum())
    rec["oos_null95"] = perm_null(oos_u, f)
    rows.append(rec)

R = pd.DataFrame(rows)
# BH on OOS IC p-values
p = R.oos_ic_p.values
order = np.argsort(p)
m = len(p)
bh = np.zeros(m, bool)
thr = 0
for k, i in enumerate(order, 1):
    if p[i] <= 0.10 * k / m:
        thr = k
for k, i in enumerate(order, 1):
    if k <= thr:
        bh[i] = True
R["oos_bh_pass"] = bh
R["same_sign"] = np.sign(R.dev_ic) == np.sign(R.oos_ic)
R["dev_spread_pos"] = R.dev_spread > 0
R["oos_spread_pos"] = R.oos_spread > 0
R["oos_above_null"] = R.oos_spread > R.oos_null95
R["status"] = np.where(R.oos_bh_pass & R.same_sign & R.oos_spread_pos & R.oos_above_null & R.dev_spread_pos,
                       "PASS", "FAIL")
R.to_csv(f"{OUT}/registry.csv", index=False)
pd.set_option("display.width", 250)
with open(f"{OUT}/output.md", "w") as fh:
    fh.write(f"Universe: usable stock-days dev={len(dev_u):,}, OOS={len(oos_u):,}; rebalances dev={len([d for d in rebal if d<=DEV_END])}, OOS={len([d for d in rebal if d>DEV_END])}\n\n")
    fh.write(R.round(4).to_markdown(index=False) if hasattr(R, "to_markdown") else R.round(4).to_string(index=False))
    fh.write("\n")
print(R.round(4).T.to_string())
