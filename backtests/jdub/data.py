"""Data loading + audit for the Jdub backtest.
Sources (already collected by the repo's research scripts, see analysis/intraday_m5_footprint.py):
  5-minute bars per symbol (SCS chart feed, PKT, timestamp = bar OPEN), Jun-2024 onward  -> execution TF.
  15m / 1H bars are RESAMPLED from 5m (label = bar open, a bar is usable only after its last 5m bar closed).
  Daily bars = prices_5y.csv (PSX daily OHLCV), KSE-100 daily from indices.csv.
"""
import glob, os
import numpy as np, pandas as pd


def load_m5(path):
    b = pd.read_pickle(path).rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})
    b = b.sort_values("ts").drop_duplicates("ts").reset_index(drop=True)
    b["date"] = b.ts.dt.normalize()
    return b


def resample(b, minutes):
    """Session-anchored resample (bars never straddle days). 'end' = time the bar is fully closed."""
    g = b.set_index("ts").groupby("date", group_keys=False)
    out = g.resample(f"{minutes}min", origin="start_day", offset="15min" if False else "0min").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna(subset=["close"])
    out = out.reset_index()
    out["date"] = out.ts.dt.normalize(); out["end"] = out.ts + pd.Timedelta(minutes=minutes)
    return out


def audit(m5_dir, prices_csv):
    rows = []
    px = pd.read_csv(prices_csv, parse_dates=["date"])
    for f in sorted(glob.glob(os.path.join(m5_dir, "*.pkl"))):
        s = os.path.basename(f)[:-4]; b = load_m5(f)
        d = b.groupby("date").agg(first=("ts", "min"), n=("ts", "size"), c=("close", "last"), o=("open", "first"))
        gap = d.o / d.c.shift(1) - 1
        rows.append(dict(symbol=s, start=b.ts.min().date(), end=b.ts.max().date(), bars=len(b), days=len(d),
                         short_days=int((d.n < 30).sum()), dup_ts=int(b.ts.duplicated().sum()),
                         zero_vol_pct=round((b.volume == 0).mean() * 100, 1),
                         bad_px=int(((b.high < b.low) | (b.close <= 0) | (b.close > b.high * 1.0001) | (b.close < b.low * 0.9999)).sum()),
                         gaps_gt_11pct=int((gap.abs() > 0.11).sum())))
    return pd.DataFrame(rows)
