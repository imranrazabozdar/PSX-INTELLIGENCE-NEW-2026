"""Bear-market stress check (Nov-2021 .. Dec-2022) of the frozen rules, both versions. In-sample for training."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import rules as RU, step3_drift_meanrev as s3

D = sys.argv[1]; START, END = "2021-11-01", "2023-01-01"
px, k, R, B, bm, fipi, mts, ev = RU.load_all(D, "2023-03-01")
book = s3.Book(px, k); reg = RU.frozen_regime(R, k)
L = ["# Bear-market stress check: Nov-2021 .. Dec-2022 (frozen rules, both versions)", "",
     "In-sample for training; the only bear-ish stretch available. Regime = frozen definition (no event leg), causal. "
     "Sizes per PREREGISTERED_RULES.md, 100% exposure cap, one position per stock.", ""]
r = reg[(reg.index >= START) & (reg.index < END)]
kk = k.close[(k.index >= START) & (k.index < END)]
L += [f"KSE-100 {kk.iloc[0]:.0f} -> {kk.iloc[-1]:.0f} ({(kk.iloc[-1]/kk.iloc[0]-1)*100:+.1f}%), max drawdown {-(kk/kk.cummax()-1).min()*100:.1f}%.", "",
      "Regime days: " + ", ".join(f"{a} {b}" for a, b in r.value_counts().items()) + ". 'NA' = MA200 not yet available (data starts Sep-2021).",
      "S2-B cannot be tested here: the rolling FOLLOWER labels start Jan-2023 (need 250 days of history).", ""]
sig = pd.concat([RU.s2_signals(px, bm, book, reg, B, START, END), RU.s5_signals(px, bm, book, reg, START, END)], ignore_index=True)
L += ["## Regime gate: S2-A signals", "",
      f"Board-meeting signals with YoY EPS > +25% and turnover >= PKR 10m in the period: see S2-C/S2-A counts below. S2-A fired on "
      f"{(sig.rule=='S2-A').sum()} signals; YoY >+25% announcements by regime at signal: " , ""]
S = s3.surprises(bm); pxi = px.set_index(["symbol", "date"])
cnt = {}
for q in S[(S.yoy == ">+25%") & (S.meeting_date >= START) & (S.meeting_date < END)].itertuples():
    rg = reg[reg.index <= q.meeting_date]; rg = rg.iloc[-1] if len(rg) else "NA"; cnt[rg] = cnt.get(rg, 0) + 1
L.append("- " + ", ".join(f"{a}: {b}" for a, b in sorted(cnt.items())))
L += ["", "## Results by rule and version", "",
      "| Rule | Version | Trades | Win rate | Expectancy | Profit factor | Alpha vs KSE | Worst trade | Worst 5 in a row | MC DD 5/50/95 at rule size |", "|---|---|---|---|---|---|---|---|---|---|"]
allT = {}
for ver in ("orig", "impr"):
    T = RU.exits(sig, book, ver); allT[ver] = T
    T.to_csv(f"{RU.s3.ROOT}/results/psx/candidates/bear2022_trades_{ver}.csv", index=False)
    for rule in ("S2-A", "S2-B", "S2-C", "S5-Q"):
        y = T[T.rule == rule].sort_values("entry")
        if not len(y): L.append(f"| {rule} | {ver} | 0 | | | | | | | |"); continue
        x = y.net.values; pf = x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
        p = RU.mc_dd(y, RU.SIZE[rule])
        L.append(f"| {rule} | {ver} | {len(y)} | {(x>0).mean()*100:.0f}% | {x.mean()*100:+.2f}% | {pf:.2f} | {(x.mean()-y.kse.mean())*100:+.2f}% | "
                 f"{x.min()*100:.1f}% | {pd.Series(x).rolling(5).sum().min()*100:.1f}% | " + " / ".join(f"{v*100:.1f}%" for v in p) + " |")
# S5-Q failures: drops that did not bounce
L += ["", "## S5-Q when drops did not bounce", ""]
for ver in ("orig", "impr"):
    y = allT[ver][allT[ver].rule == "S5-Q"]
    if not len(y): continue
    y = y.assign(month=y.entry.dt.to_period("M"))
    bad = y[y.net < -.05]
    L.append(f"- {ver}: {len(bad)} of {len(y)} trades lost more than 5% (mean {bad.net.mean()*100:.1f}%); "
             f"{int(y.trapped.sum())} exits trapped by a lower lock. Worst months: " +
             ", ".join(f"{m} {g.net.mean()*100:+.1f}% ({len(g)})" for m, g in sorted(y.groupby("month"), key=lambda t: t[1].net.mean())[:3]))
    L.append(f"  By regime at signal: " + ", ".join(f"{a} {g.net.mean()*100:+.2f}% ({len(g)})" for a, g in y.groupby("regime")))
# portfolio
L += ["", "## Combined portfolio (all rules, sizes 2%/5%, 100% cap): realized-equity drawdown", "",
      "| Version | Trades taken / signals | Return over period | Max drawdown (realized) | KSE-100 same period |", "|---|---|---|---|---|"]
for ver in ("orig", "impr"):
    A, C = RU.portfolio(allT[ver])
    L.append(f"| {ver} | {len(A)} / {len(allT[ver])} | {(C.iloc[-1]-1)*100 if len(C) else 0:+.1f}% | {RU.max_dd(C)*100:.1f}% | {(kk.iloc[-1]/kk.iloc[0]-1)*100:+.1f}% |")
    for rule in ("S5-Q",):
        y = allT[ver][allT[ver].rule == rule]
        if len(y):
            for f in (.02, .015, .01):
                p = RU.mc_dd(y, f); L.append(f"  - {ver} S5-Q MC 95th-pct DD at {f*100:.1f}%/trade: {p[2]*100:.1f}%")
open(f"{RU.s3.ROOT}/research/psx/step5b_bear.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
