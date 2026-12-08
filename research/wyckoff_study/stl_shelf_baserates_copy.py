# COPY of research/setups/stl_shelf_baserates.py at commit 0828ee5 (branch claude/hy-caukfq; not on main). Reference only, not run.
"""Descriptive base rates for STL-like Phase D shelf states (4 Dec 2026). Not a rule search.
Replays fire_engine.phase_d_detector.evaluate point-in-time (last 80 bars per day) on adjusted daily bars."""
import sys, pandas as pd, numpy as np
sys.path.insert(0, "."); from fire_engine.phase_d_detector import evaluate
D = sys.argv[1]; px = pd.read_pickle(D)
rows = []
for sym, g in px.groupby("symbol"):
    g = g.sort_values("date").reset_index(drop=True)
    bars = [dict(date=str(r.date)[:10], open=r.open, high=r.high, low=r.low, close=r.close, volume=float(r.volume or 0)) for r in g.itertuples()]
    ema = g.close.ewm(span=20, adjust=False).mean().values
    for t in range(60, len(g) - 1):
        s = evaluate(bars[max(0, t - 79):t + 1])
        if not s or s["signal_type"] != "ACTIVE_SHELF": continue
        b = bars[t]; sh = s["base_or_shelf_high"]
        rows.append(dict(sym=sym, t=t, date=b["date"], days=s["shelf_days"], rvol=s["rvol"] or 0, close=b["close"],
            below=1 - b["close"] / sh, spike=b["high"] >= 0.99 * sh, chg=s["pct_change"] or 0))
        # outcome: first close > shelf high (breakout) or <= EMA20 (cancel) within 20 sessions
        out, k = "expired", None
        for j in range(t + 1, min(t + 21, len(g))):
            if g.close[j] > sh: out, k = "breakout", j - t; break
            if g.close[j] <= ema[j]: out, k = "cancel", j - t; break
        e = g.open[t + 1]; f = lambda h: g.close[t + h] / e - 1 - 0.006 if t + h < len(g) else np.nan
        mae = g.low[t + 1:t + 21].min() / e - 1
        rows[-1].update(outcome=out, k=k, r5=f(5), r10=f(10), r20=f(20), mae20=mae, open_lock=g.open[t+1]==g.high[t+1]==g.low[t+1])
A = pd.DataFrame(rows)
def indep(x):
    x = x.sort_values(["sym", "t"]); keep, last = [], {}
    for r in x.itertuples():
        if r.t - last.get(r.sym, -99) > 20: keep.append(r.Index); last[r.sym] = r.t
    return x.loc[keep]
sets = {"all ACTIVE_SHELF": A,
        "shelf day 8-12": A[A.days >= 8],
        "+ rvol>=4": A[(A.days >= 8) & (A.rvol >= 4)],
        "+ spike to ceiling, close 0.5-4% below (STL-like)": A[(A.days >= 8) & (A.rvol >= 4) & A.spike & A.below.between(.005, .04)],
        "STL-like, any shelf day": A[(A.rvol >= 4) & A.spike & A.below.between(.005, .04)],
        "close<=100 STL-like any day": A[(A.close <= 100) & (A.rvol >= 4) & A.spike & A.below.between(.005, .04)]}
L = ["# Base rates: STL-like Phase D shelf states", "", "Script: research/setups/stl_shelf_baserates.py. Data: adjusted daily bars, %d symbols, %s..%s."
     % (px.symbol.nunique(), str(px.date.min())[:10], str(px.date.max())[:10]),
     "Outcome within 20 sessions: breakout = first close above the shelf ceiling; cancel = first close <= EMA20; else expired.",
     "Returns from the next open, net 0.6% round trip. Independent = one case per stock per 20 sessions.", "",
     "| Set | indep. cases | breakout | cancel | expired | med. days to outcome | r5 mean / win | r10 mean / win | r20 mean / win | median worst dip 20d |", "|---|---|---|---|---|---|---|---|---|---|"]
for n, x in sets.items():
    x = indep(x); c = x.outcome.value_counts(normalize=True)
    m = lambda col: f"{x[col].mean()*100:+.1f}% / {(x[col]>0).mean()*100:.0f}%"
    L.append(f"| {n} | {len(x)} | {c.get('breakout',0)*100:.0f}% | {c.get('cancel',0)*100:.0f}% | {c.get('expired',0)*100:.0f}% | {x.k.median():.0f} | {m('r5')} | {m('r10')} | {m('r20')} | {x.mae20.median()*100:.1f}% |")
x = indep(sets["shelf day 8-12"]); L += ["", "Shelf day 8-12, by outcome (r20 mean):", ""] + [f"- {o}: {len(y)} cases, r20 {y.r20.mean()*100:+.1f}%" for o, y in x.groupby("outcome")]
open("research/setups/stl_shelf_baserates.md", "w").write("\n".join(L) + "\n"); A.to_csv("research/setups/stl_shelf_cases.csv", index=False); print("\n".join(L))
