"""Backtest: PASL-type 'squeeze + spring + volume-surge' breakout on PSX daily bars.

Input: CSV with columns symbol,date,open,high,low,close,volume (e.g. a dump
of price_daily / daily_ohlc). Uses only data up to the signal bar; entry is
the NEXT bar's open. Money-flow indicators (CMF/MFI/EFI) are deliberately
excluded -- in the PASL post-mortem they lagged the move.

Setups compared (all require a breakout close above the prior N-bar high):
  BASE      breakout only
  RVOL      + volume >= RVOL_MIN x 20-bar median, close in top 30% of range
  SQZ       + RVOL, and Bollinger width was compressed before the breakout
  SQZ_SPR   + SQZ, and a spring (undercut of base low then reclaim) in prior 15 bars
"""
import argparse, numpy as np, pandas as pd

def features(g, base_n, rvol_min):
    g = g.sort_values("date").reset_index(drop=True)
    c, h, l, v = g.close, g.high, g.low, g.volume
    ma = c.rolling(20).mean(); sd = c.rolling(20).std()
    bbw = (4 * sd / ma)
    sqz_bar = bbw <= bbw.rolling(base_n, min_periods=base_n).quantile(0.25)
    g["sqz"] = sqz_bar.shift(1).rolling(10).max().fillna(0).astype(bool)  # squeeze within prior 10 bars
    prior_hi = h.shift(1).rolling(base_n).max(); prior_lo = l.shift(1).rolling(base_n).min()
    g["base_ht"] = prior_hi / prior_lo - 1
    g["brk"] = (c > prior_hi) & (g.base_ht <= 0.40)
    med = v.shift(1).rolling(20).median()
    g["rvol"] = v / med.replace(0, np.nan)
    rng = (h - l).replace(0, np.nan)
    g["strong"] = (g.rvol >= rvol_min) & (((c - l) / rng).fillna(1) >= 0.7)
    # spring: some bar in last 15 undercut the low of the 40 bars before it, and closed back above it
    lo_ref = l.shift(1).rolling(base_n).min()
    undercut = (l < lo_ref) & (c > lo_ref)
    g["spring"] = undercut.shift(1).rolling(15).max().fillna(0).astype(bool)
    # forward outcomes, entry next open
    ent = g.open.shift(-1)
    for k in (10, 20):
        g[f"ret{k}"] = c.shift(-k) / ent - 1
        g[f"mfe{k}"] = h[::-1].rolling(k).max()[::-1].shift(-1) / ent - 1
        g[f"mae{k}"] = l[::-1].rolling(k).min()[::-1].shift(-1) / ent - 1
    g["entry"] = ent
    return g

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv"); ap.add_argument("--base-n", type=int, default=40)
    ap.add_argument("--rvol", type=float, default=5.0)
    ap.add_argument("--min-turnover", type=float, default=2e6, help="min 20d median PKR turnover")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    df = pd.read_csv(a.csv, parse_dates=["date"])
    for col in "open high low close volume".split(): df[col] = pd.to_numeric(df[col])
    f = pd.concat([features(g, a.base_n, a.rvol) for _, g in df.groupby("symbol")])
    f["turn"] = (f.close * f.volume).groupby(f.symbol).transform(lambda s: s.shift(1).rolling(20).median())
    f = f[f.turn >= a.min_turnover]
    sets = {"BASE": f.brk, "RVOL": f.brk & f.strong, "SQZ": f.brk & f.strong & f.sqz,
            "SQZ_SPR": f.brk & f.strong & f.sqz & f.spring}
    rows = []
    for name, m in sets.items():
        s = f[m]
        # keep first signal per symbol per 20 bars to avoid double counting a run
        s = s.sort_values(["symbol", "date"])
        s = s[s.groupby("symbol").date.diff().dt.days.fillna(999) > 28]
        r = s.dropna(subset=["ret20"])
        rows.append(dict(setup=name, signals=len(s), scored=len(r),
            win20=(r.ret20 > 0).mean(), med_ret20=r.ret20.median(), avg_ret20=r.ret20.mean(),
            hit20pct=(r.mfe20 >= 0.20).mean(), med_mfe20=r.mfe20.median(), med_mae20=r.mae20.median()))
        if name in ("SQZ", "SQZ_SPR") or a.out:
            print(f"\n--- {name} signals ---")
            print(s[["symbol", "date", "close", "rvol", "base_ht", "ret10", "ret20", "mfe20", "mae20"]]
                  .sort_values("date").round(3).to_string(index=False))
    print("\n=== SUMMARY (20-bar horizon, entry next open) ===")
    print(pd.DataFrame(rows).round(3).to_string(index=False))

if __name__ == "__main__":
    main()
