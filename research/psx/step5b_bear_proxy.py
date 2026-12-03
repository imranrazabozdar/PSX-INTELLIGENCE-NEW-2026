"""Sensitivity: 2022 bear check with NA regime days filled by an MA50-only proxy (Stress / Correction if close<MA50 / else Neutral;
Bull impossible without MA200). Also an ungated run (regime ignored) to show what the gate protects against."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import rules as RU, step3_drift_meanrev as s3
D = sys.argv[1]; START, END = "2021-11-01", "2023-01-01"
px, k, R, B, bm, fipi, mts, ev = RU.load_all(D, "2023-03-01")
book = s3.Book(px, k); reg = RU.frozen_regime(R, k)
c = k.close.reindex(R.index); ma50 = c.rolling(50, min_periods=40).mean(); r5 = c / c.shift(5) - 1
proxy = pd.Series(np.select([r5 < -.05, c < ma50], ["Stress", "Correction"], "Neutral"), index=R.index)
L = ["", "## Sensitivity A: NA regime days filled with an MA50-only proxy (Bull not possible, so S2-A still cannot fire)", ""]
regA = reg.where(reg != "NA", proxy)
L.append("Regime days with proxy: " + ", ".join(f"{a} {b}" for a, b in regA[(regA.index >= START) & (regA.index < END)].value_counts().items()))
regU = pd.Series("Bull", index=R.index)  # ungated: every day passes both S2-A (Bull) and S5-Q (Bull/Neutral) gates
L += ["", "| Run | Rule | Version | Trades | Win rate | Expectancy | Profit factor | Alpha vs KSE | Worst trade | Worst 5 in a row | MC DD 95th at rule size | MC DD 95th at 1% |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for lab, rg in (("A: proxy-filled gate", regA), ("B: no gate (regime ignored)", regU)):
    sig = pd.concat([RU.s2_signals(px, bm, book, rg, B, START, END), RU.s5_signals(px, bm, book, rg, START, END)], ignore_index=True)
    for ver in ("orig", "impr"):
        T = RU.exits(sig, book, ver)
        for rule in ("S2-A", "S2-C", "S5-Q"):
            y = T[T.rule == rule].sort_values("entry") if len(T) else T
            if not len(y): L.append(f"| {lab} | {rule} | {ver} | 0 |||||||||"); continue
            x = y.net.values; pf = x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
            p = RU.mc_dd(y, RU.SIZE[rule]); p1 = RU.mc_dd(y, .01)
            L.append(f"| {lab} | {rule} | {ver} | {len(y)} | {(x>0).mean()*100:.0f}% | {x.mean()*100:+.2f}% | {pf:.2f} | {(x.mean()-y.kse.mean())*100:+.2f}% | "
                     f"{x.min()*100:.1f}% | {pd.Series(x).rolling(5).sum().min()*100:.1f}% | {p[2]*100:.1f}% | {p1[2]*100:.1f}% |")
        if lab.startswith("B"):
            A, C = RU.portfolio(T); L.append(f"| {lab} | portfolio | {ver} | {len(A)} | | | | | | max realized DD {RU.max_dd(C)*100:.1f}% | return {(C.iloc[-1]-1)*100:+.1f}% | |")
open(f"{RU.s3.ROOT}/research/psx/step5b_bear.md", "a").write("\n".join(L) + "\n"); print("\n".join(L))
