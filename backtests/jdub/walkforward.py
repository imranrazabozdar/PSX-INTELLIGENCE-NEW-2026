"""Sensitivity grid + walk-forward: for each focus line pick the parameter set with the best in-sample (first 70%
of dates) net expectancy, then report its out-of-sample (last 30%) result next to the default set.
Liquidity thresholds are applied post-hoc (0 / 20m / 50m / 100m)."""
import argparse, glob, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from metrics import build, apply_overlap, net_r   # noqa: E402

FOCUS = [("A", "A1", "E2", "T2_HOD"), ("A", "A2", "E1", "T1_2R"), ("A", "A1", "E1", "T1_2R"),
         ("B", "A1", "M1", "HOD"), ("B", "A2", "M1", "2R"), ("B", "A2", "M2", "2R"), ("B", "A2", "M3", "2R"), ("B", "A2", "COMB", "2R")]


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--glob", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args(argv); rows = []
    for f in sorted(glob.glob(a.glob)):
        name = os.path.basename(f)[5:-4]
        T = pd.read_pickle(f); T = T[(T.side == "long") & (T.hold == 1)]
        L, _ = build(T); L = apply_overlap(L[L.dir == "b"])
        cut = L.date.sort_values().iloc[int(len(L) * 0.7)]
        for liq in (0, 20e6, 50e6, 100e6):
            for fo in FOCUS:
                g = L[(L.strat == fo[0]) & (L["stack"] == fo[1]) & (L["var"] == fo[2]) & (L.target == fo[3]) & (L.tv20 >= liq)]
                if g.empty: continue
                r = net_r(g); i = g.date < cut
                rows.append(dict(params=name, liq=liq / 1e6, line="/".join(fo), trades=len(g), win=(r > 0).mean() * 100,
                                 avgR_net=r.mean(), IS_avgR=r[i].mean(), OOS_avgR=r[~i].mean(), OOS_win=(r[~i] > 0).mean() * 100,
                                 OOS_trades=int((~i).sum())))
    G = pd.DataFrame(rows)
    best = G[G.liq == 50].sort_values("IS_avgR", ascending=False).groupby("line").head(1).assign(pick="best-IS")
    dflt = G[(G.liq == 50) & (G.params == "tol0.25window20k2")].assign(pick="default")
    out = pd.concat([best, dflt, G.assign(pick="grid")]).round(3); out.to_csv(a.out, index=False); print(out.head(20).to_string())


if __name__ == "__main__":
    main()
