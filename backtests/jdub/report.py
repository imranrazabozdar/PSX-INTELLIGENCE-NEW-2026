"""Build results/jdub artifacts: trades CSVs, summary.csv, HTML report with equity/drawdown charts and trade snapshots."""
import argparse, base64, glob, io, os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from metrics import build, apply_overlap, summarize, stats, net_r, mc_dd, KEY   # noqa: E402
from data import load_m5, resample   # noqa: E402

CLAIM = {"M1": "30-40%", "M2": "~50%", "M3": "60-70% (70-80% bull)"}


def fig_b64(fig):
    buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=80, bbox_inches="tight"); plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def snapshot(t, m5_dir, outdir, tag):
    b = load_m5(os.path.join(m5_dir, t.symbol + ".pkl"))
    em = 15 if t["stack"] == "A1" else 5
    E = b if em == 5 else resample(b, em)
    d = pd.Timestamp(t.date); E = E[E.date == d].reset_index(drop=True)
    if E.empty: return None
    fig, ax = plt.subplots(figsize=(9, 4))
    for i, r in E.iterrows():
        col = "g" if r.close >= r.open else "r"
        ax.plot([i, i], [r.low, r.high], color=col, lw=0.8); ax.add_patch(plt.Rectangle((i - 0.3, min(r.open, r.close)), 0.6, abs(r.close - r.open) or 1e-6, color=col))
    ax.axhline(t.level_px, color="b", ls="--", lw=1, label=f"{t.level} {t.level_px:.2f}")
    ax.axhline(t.stop, color="r", lw=0.8, label="stop"); ax.axhline(t.entry, color="k", lw=0.8, label="entry")
    if t.tgt_px == t.tgt_px: ax.axhline(t.tgt_px, color="g", lw=0.8, label="target")
    ts = list(E.ts)
    for lab, col in (("break_ts", "b"), ("entry_ts", "k"), ("exit_ts", "m")):
        if t[lab] in ts: ax.axvline(ts.index(t[lab]), color=col, lw=0.6, alpha=0.6)
    if t.strat == "A":
        for n in (1, 2, 3):
            hh = t[f"b{n}_h"]; m = E.index[(E.high - hh).abs() < 1e-9]
            idx = [i for i in m if ts[i] <= t.entry_ts]
            if idx: ax.annotate(f"B{n}", (idx[-1], hh), fontsize=8, color="purple")
    ax.set_title(f"{tag}: {t.symbol} {t.date} {t.side} {t.strat}/{t['var']} {t["stack"]} -> {t.reason} {t.R_gross:+.2f}R (gross)", fontsize=9)
    ax.legend(fontsize=7, loc="best"); fn = f"{tag}_{t.symbol}_{t.date}_{t.strat}{t['var']}.png".replace(" ", "")
    fig.savefig(os.path.join(outdir, fn), dpi=80, bbox_inches="tight"); plt.close(fig)
    return fn


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--trades", required=True); ap.add_argument("--m5-dir", required=True)
    ap.add_argument("--grid", default=""); ap.add_argument("--out", default="results/jdub"); ap.add_argument("--liq", type=float, default=50e6)
    a = ap.parse_args(argv); os.makedirs(os.path.join(a.out, "charts"), exist_ok=True)
    T = pd.read_pickle(a.trades)
    drop = [c for c in T.columns if c in ("v20",)]
    T = T.drop(columns=drop)
    S, S0, keep, rr_removed = [], [], [], 0
    for (st, sk, sd), sub in T.groupby(["strat", "stack", "side"]):      # chunked: memory
        Lall, rr = build(sub); rr_removed += rr if sd == "long" else 0
        Lall = apply_overlap(Lall); Lq = Lall[Lall.tv20 >= a.liq]
        S.append(summarize(Lq)); S0.append(summarize(Lall))
        keep.append(Lq[(Lq.dir == "b") & (Lq.hold == 1)])
        del Lall, Lq
    del T
    S = pd.concat(S).assign(liq="PKR50m"); S0 = pd.concat(S0).assign(liq="none"); L = pd.concat(keep, ignore_index=True)
    SUM = pd.concat([S, S0]); SUM.round(3).to_csv(os.path.join(a.out, "summary.csv"), index=False)
    for st, g in L.groupby("strat"): g.to_csv(os.path.join(a.out, f"trades_{st}.csv.gz"), index=False)
    H = ["<html><head><meta charset='utf-8'><title>Jdub PSX backtest</title><style>body{font-family:sans-serif;margin:16px}"
         "table{border-collapse:collapse;font-size:12px}td,th{border:1px solid #ccc;padding:3px 6px}</style></head><body>",
         "<h1>Jdub Strategies A and B on PSX (5-minute data, Jun-2024 to Dec-2026)</h1>"]
    def tbl(df, n=60): H.append(df.head(n).round(2).to_html(index=False))
    core = S[(S.side == "long")].sort_values("avgR_net", ascending=False)
    H.append("<h2>Top long lines (net, liquidity >= PKR 50m)</h2>"); tbl(core[core.trades >= 50], 30)
    H.append("<h2>All lines with >= 50 trades</h2>"); tbl(S[S.trades >= 50].sort_values(KEY), 400)
    # claims
    cl = S[(S.strat == "B") & (S.side == "long") & (S.dir == "b") & (S.hold == 1)].pivot_table(index=["stack", "target"], columns="var", values="win")
    H.append(f"<h2>Reality check: win rates vs his claims (long, intraday)</h2><p>Claims: {CLAIM}. M3 trades removed by R:R-to-HOD &lt; 1: {rr_removed} setups.</p>"); H.append(cl.round(1).to_html())
    # breakdowns for the main comparison lines
    focus = [("A", "A2", "E1", "T1_2R"), ("B", "A2", "M1", "2R"), ("B", "A2", "M2", "2R"), ("B", "A2", "M3", "2R"), ("B", "A2", "COMB", "2R"),
             ("A", "A1", "E1", "T1_2R"), ("B", "A1", "M3", "2R")]
    H.append("<h2>Breakdowns (long, dir b, intraday, liquid)</h2>")
    cuts = {"year": "year", "regime": "regime", "level": "level", "time": None, "very": "very", "agg_ema": "agg_ema", "rs": "rs",
            "highvol": "highvol", "inside": "inside", "no_disp": "no_disp", "symbol": "symbol"}
    for f in focus:
        g = L[(L.strat == f[0]) & (L["stack"] == f[1]) & (L["var"] == f[2]) & (L.target == f[3]) & (L.side == "long") & (L.dir == "b") & (L.hold == 1)]
        if g.empty: continue
        g = g.assign(time=pd.cut(g.entry_min, [-1, 30, 90, 1e4], labels=["first30", "first90", "rest"]), rn=net_r(g))
        H.append(f"<h3>{' / '.join(f)}</h3>")
        for cname, col in cuts.items():
            col = col or cname
            if col not in g or g[col].isna().all(): continue
            t = g.groupby(col, observed=True).rn.agg(trades="size", win=lambda x: (x > 0).mean() * 100, avgR_net="mean").reset_index()
            if cname == "symbol": t = t[t.trades >= 15].sort_values("avgR_net", ascending=False)
            H.append(f"<b>by {cname}</b>"); tbl(t, 15)
        p = mc_dd(g.rn.values); H.append(f"<p>Monte Carlo (1,000 shuffles) max DD in R: 5th {p[0]:.1f}, median {p[1]:.1f}, 95th {p[2]:.1f}</p>")
        cs = [dict(cost_per_side=c, avgR_net=net_r(g, c).mean(), win=(net_r(g, c) > 0).mean() * 100) for c in (0.0010, 0.0015, 0.0020, 0.0025, 0.0030)]
        H.append("<b>cost sensitivity</b>"); tbl(pd.DataFrame(cs))
        fig, ax = plt.subplots(2, 1, figsize=(8, 4), sharex=True); gg = g.sort_values("exit_ts"); cr = gg.rn.cumsum().values
        ax[0].plot(gg.exit_ts, cr); ax[0].set_ylabel("cum R (net)"); ax[1].plot(gg.exit_ts, cr - np.maximum.accumulate(cr), color="r"); ax[1].set_ylabel("DD (R)")
        H.append(f"<img src='data:image/png;base64,{fig_b64(fig)}'>")
    # walk-forward / grid
    if a.grid and os.path.exists(a.grid):
        H.append("<h2>Sensitivity grid and walk-forward (70% / 30% of dates)</h2>"); G = pd.read_csv(a.grid); tbl(G, 200)
    # snapshots
    H.append("<h2>Trade snapshots</h2>")
    for f in (("A", "A2", "E1", "T1_2R"), ("B", "A2", "M3", "2R")):
        g = L[(L.strat == f[0]) & (L["stack"] == f[1]) & (L["var"] == f[2]) & (L.target == f[3]) & (L.side == "long") & (L.dir == "b") & (L.hold == 1)]
        if g.empty: continue
        pick = [("random", g.sample(min(10, len(g)), random_state=7)), ("best", g.nlargest(5, "R_gross")), ("worst", g.nsmallest(5, "R_gross"))]
        for tag, sub in pick:
            for _, t in sub.iterrows():
                fn = snapshot(t, a.m5_dir, os.path.join(a.out, "charts"), f"{f[0]}{f[2]}_{tag}")
                if fn: H.append(f"<img src='charts/{fn}' width='640'>")
    H.append("</body></html>"); open(os.path.join(a.out, "report.html"), "w").write("\n".join(H))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
