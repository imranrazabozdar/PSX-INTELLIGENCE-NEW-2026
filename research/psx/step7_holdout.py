"""Step 7: ONE run of every frozen rule on the holdout (signals 2025-12-01 .. 2026-12-01), plus the combined portfolio.
Rules and portfolio constraints come from PREREGISTERED_RULES.md / rules.py exactly as committed before this run. No changes after."""
import os, sys
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import rules as RU, step3_drift_meanrev as s3

ROOT = s3.ROOT; OUT = f"{ROOT}/results/psx"; H0, H1 = "2025-12-01", "2026-12-02"
rng = np.random.default_rng(2025)
RULES = ["S2-A", "S2-B", "S2-C", "S2-C-G", "S5-Q"]


def pf(x):
    return x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf


def main():
    D = sys.argv[1]
    px, k, R, B, bm, fipi, mts, ev = RU.load_all(D, H1)
    book = s3.Book(px, k); reg = RU.frozen_regime(R, k)
    P = pd.read_csv(f"{OUT}/stock_profiles.csv")
    sec = bm.dropna(subset=["sector"]).drop_duplicates("symbol").set_index("symbol").sector
    last = px.date.max()
    sig = pd.concat([RU.s2_signals(px, bm, book, reg, B, H0, H1), RU.s5_signals(px, bm, book, reg, H0, H1)], ignore_index=True)
    sig["sector"] = sig.symbol.map(sec).fillna("UNKNOWN")
    kc = k.close[(k.index >= H0)]
    kbh = kc.iloc[-1] / k.close[k.index < H0].iloc[-1] - 1
    kdd = -(kc / kc.cummax() - 1).min()

    def rand_trades(rule, ver, n):
        """Random entries in the holdout, same stocks as the rule's signals (or all liquid stocks if few), same exit rule."""
        syms = sig[sig.rule == rule].symbol.unique()
        if len(syms) < 5: syms = sig.symbol.unique()
        rows = []; tries = 0
        while len(rows) < n and tries < n * 8:
            tries += 1; s = syms[rng.integers(len(syms))]; a = book.s[s]
            ii = np.where((a["d"] >= np.datetime64(H0)) & (a["d"] < np.datetime64(last)))[0]
            if len(ii) < 5: continue
            i = int(ii[rng.integers(len(ii))]);
            if i < 6: continue
            hi = a["c"][max(0, i - 4)]
            rows.append(dict(rule=rule, symbol=s, sig=pd.Timestamp(a["d"][i - 1]), entry=pd.Timestamp(a["d"][i]), i=i, to20=1e9,
                             regime="Bull", rvol=1.5, close=a["c"][i - 1], drop_hi=hi if hi > a["c"][i - 1] else a["c"][i - 1] * 1.08))
        return RU.exits(pd.DataFrame(rows), book, ver)

    L = ["# Step 7: holdout (run once)", "",
         f"Signals {H0} .. {last.date()} (data end). Rules exactly as frozen in PREREGISTERED_RULES.md (commits bd69cff, 87d16a3 and the Step 6b freeze). "
         "Costs 0.15% per side. Trades still open at the data end are closed at the last close (marked 'open at end'). "
         "Beat buy-and-hold = trade return above KSE-100 over the same days. Beat random = expectancy above 95% of 400 equal-size draws "
         "from random holdout entries in the same stocks with the same exit rule.", "",
         f"KSE-100 over the holdout: {kbh*100:+.1f}% buy-and-hold, deepest fall {kdd*100:.1f}%. Regime days: " +
         ", ".join(f"{a} {b}" for a, b in reg[(reg.index >= H0)].value_counts().items()) + ".", "",
         "## Each rule", "",
         "| Rule | Version | Trades / independent | Open at end | Win rate | Expectancy | Profit factor | Alpha vs KSE (beat B&H?) | Random expectancy | Beat random? | Pre-holdout expectancy (same rule) |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    pre = {}
    for ver in ("orig", "impr"):
        pt = RU.exits(pd.concat([RU.s2_signals(px, bm, book, reg, B, "2021-11-01", H0), RU.s5_signals(px, bm, book, reg, "2021-11-01", H0)]), book, ver)
        for rule in RULES:
            y = pt[pt.rule == rule]; pre[(rule, ver)] = y.net.mean() if len(y) else np.nan
    allT = {}
    for ver in ("orig", "impr"):
        T = RU.exits(sig, book, ver); T["open_end"] = T.exit >= last; allT[ver] = T
        T.to_csv(f"{OUT}/candidates/holdout_trades_{ver}.csv", index=False)
        for rule in RULES:
            y = T[T.rule == rule]
            if not len(y): L.append(f"| {rule} | {ver} | 0 | | | | | | | | {pre[(rule, ver)]*100:+.2f}% |"); continue
            hold = 5 if (rule == "S5-Q" and ver == "orig") else 10 if (rule == "S5-Q" or ver == "orig") else 20
            ind = int(s3.independent(y, hold).sum()); x = y.net.values; al = x.mean() - y.kse.mean()
            rt = rand_trades(rule, ver, 1500).net.values
            draws = np.array([rng.choice(rt, len(x)).mean() for _ in range(400)]); pc = (x.mean() > draws).mean()
            note = " (insufficient, <30)" if ind < 30 else ""
            L.append(f"| {rule}{note} | {ver} | {len(y)} / {ind} | {int(y.open_end.sum())} | {(x>0).mean()*100:.0f}% | {x.mean()*100:+.2f}% | {pf(x):.2f} | "
                     f"{al*100:+.2f}% ({'yes' if al > 0 else 'no'}) | {rt.mean()*100:+.2f}% | {'yes' if pc >= .95 else 'no'} ({pc*100:.0f}%) | {pre[(rule, ver)]*100:+.2f}% |")

    L += ["", "## Combined portfolio (sizes 2% S2-A/S5-Q, 5% S2-B/S2-C/S2-C-G; 100% exposure cap; 30% sector cap; one position per stock; no new longs in Stress)", "",
          "Realized equity (marked at exits). Random portfolio = each accepted trade replaced by a random holdout entry in the same stock with the same "
          "exit rule (300 runs).", "",
          "| Portfolio | Signals | Trades taken | Return | Max drawdown (realized) | KSE-100 B&H | Beat B&H? | Random portfolio median return | Beat random (pct) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for lab, ver, rset in (("Original rules (S2-A, S2-B, S2-C, S5-Q)", "orig", ["S2-A", "S2-B", "S2-C", "S5-Q"]),
                           ("Improved rules (S2-A, S2-B, S2-C, S5-Q)", "impr", ["S2-A", "S2-B", "S2-C", "S5-Q"]),
                           ("Original with S2-C-G instead of S2-C", "orig", ["S2-A", "S2-B", "S2-C-G", "S5-Q"]),
                           ("Improved with S2-C-G instead of S2-C", "impr", ["S2-A", "S2-B", "S2-C-G", "S5-Q"])):
        T = allT[ver]; T = T[T.rule.isin(rset)]
        if not len(T): L.append(f"| {lab} | 0 |||||||"); continue
        A, C = RU.portfolio(T)
        ret = C.iloc[-1] - 1 if len(C) else 0.0
        rr = []
        pools = {}
        for rule in rset:
            pools[rule] = rand_trades(rule, ver, 600)
        for _ in range(300):
            Z = A.copy()
            Z["net"] = [pools[r_].net.values[rng.integers(len(pools[r_]))] for r_ in Z.rule]
            eq = 1.0
            for r_ in Z.sort_values("exit").itertuples(): eq += RU.SIZE[r_.rule] * eq * r_.net   # approx compounding at exit
            rr.append(eq - 1)
        rr = np.array(rr)
        L.append(f"| {lab} | {len(T)} | {len(A)} | {ret*100:+.1f}% | {RU.max_dd(C)*100:.1f}% | {kbh*100:+.1f}% | {'yes' if ret > kbh else 'no'} | "
                 f"{np.median(rr)*100:+.1f}% | {(ret > rr).mean()*100:.0f}% |")
        if lab.startswith("Improved with"):
            A.to_csv(f"{OUT}/candidates/holdout_portfolio_impr_G.csv", index=False)
    L += ["", "Note: the portfolio is never more than partly invested (see trades taken vs. sizes), so its return should also be read per unit of "
          "exposure: compare rule alphas above, not only the portfolio total against a 100%-invested index."]
    open(f"{ROOT}/research/psx/step7_holdout.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
