"""Shared panel for forensic work on Experiment 3. Reproduces discovery_v3.py's dataset exactly
(same features, same outcome, same row filter), then adds extra columns for forensic splits.
Nothing here changes the frozen experiment."""
import os
import numpy as np
import pandas as pd

D = os.environ.get("PSX_DATA", "/tmp/claude-0/-home-user-PSX-INTELLIGENCE-NEW-2026/5902a80b-3ad6-571c-8ce7-f8425445f905/scratchpad")
DEV = (pd.Timestamp("2021-09-20"), pd.Timestamp("2024-06-30"))
VAL = (pd.Timestamp("2024-07-01"), pd.Timestamp("2025-06-30"))
LEG = (pd.Timestamp("2025-07-01"), pd.Timestamp("2026-12-01"))
COST = 0.005
FEATS = ["vshock", "compress", "pvdiv", "amihud", "clos", "ret5"]


def build():
    p = pd.read_pickle(f"{D}/wy_panel.pkl")[["date", "symbol", "open", "high", "low", "close", "volume"]]
    p["date"] = pd.to_datetime(p["date"])
    p = p.drop_duplicates(["date", "symbol"])
    ki = pd.read_csv(f"{D}/indices.csv", parse_dates=["date"])
    ki = ki[ki.symbol == "KSE 100"].drop_duplicates("date").set_index("date").sort_index()
    dates = pd.DatetimeIndex(sorted(set(p.date) | set(ki.index)))
    syms = sorted(p.symbol.unique())

    def wide(c):
        return p.pivot(index="date", columns="symbol", values=c).reindex(index=dates, columns=syms)

    O, H, L, C, V = (wide(c) for c in ["open", "high", "low", "close", "volume"])
    obs = C.notna() & (V > 0)
    Cf = C.ffill()
    ret = Cf.pct_change(fill_method=None).where(obs & obs.shift(1, fill_value=False))
    ret = ret.where(ret.abs() <= 0.40)
    uses = ret.notna()
    kse = ki["close"].reindex(dates).ffill()
    F = {}
    F["vshock"] = np.log(V / V.rolling(60, min_periods=40).median())
    F["compress"] = (H.rolling(5).max() - L.rolling(5).min()) / (H.rolling(60, min_periods=40).max() - L.rolling(60, min_periods=40).min())
    vz = np.log(V.rolling(5, min_periods=5).mean() / V.rolling(20, min_periods=20).mean())
    F["pvdiv"] = np.sign(Cf / Cf.shift(5) - 1) * np.sign(vz)
    F["amihud"] = np.log(((ret.abs() / (Cf * V)).replace([np.inf, -np.inf], np.nan)).rolling(20, min_periods=15).mean().where(lambda x: x > 0))
    F["clos"] = ((C - L) / (H - L)).rolling(3, min_periods=3).mean()
    F["ret5"] = Cf / Cf.shift(5) - 1
    outc = (Cf.shift(-5) / O.shift(-1) - 1) - COST
    fwd_raw = Cf.shift(-5) / Cf - 1
    entry_gap = O.shift(-1) / Cf - 1          # open t+1 vs close t
    exit_day_ret = Cf.shift(-5) / Cf.shift(-4) - 1  # return on t+5 (exit day)
    # extra columns for forensic splits (all known at t)
    turn60 = (C * V).rolling(60, min_periods=40).median()
    vol20 = ret.rolling(20, min_periods=15).std()
    kse_sma = kse.rolling(200, min_periods=200).mean()
    kse_reg = pd.Series((kse > kse_sma).astype(float), index=dates).where(kse_sma.notna())

    def st(df):
        return df.stack()

    long = pd.DataFrame({k: st(v) for k, v in F.items()})
    long["y"] = st(outc)
    long["mask"] = st(uses)
    long["fwd_raw"] = st(fwd_raw)
    long["entry_gap"] = st(entry_gap)
    long["exit_day_ret"] = st(exit_day_ret)
    long["turn60"] = st(turn60)
    long["vol20"] = st(vol20)
    long["ret1"] = st(ret)
    long = long[long["mask"].fillna(False).astype(bool)].drop(columns="mask")
    long = long.dropna(subset=FEATS + ["y", "fwd_raw"])
    long = long[(long.index.get_level_values(0) >= DEV[0]) & (long.index.get_level_values(0) <= LEG[1])]
    long["regime"] = kse_reg.reindex(long.index.get_level_values(0)).values
    long.index.names = ["date", "symbol"]
    return long, dict(O=O, H=H, L=L, C=C, V=V, Cf=Cf, ret=ret, kse=kse, dates=dates, syms=syms, uses=uses)


def split(df):
    d = df.index.get_level_values(0)
    return df[(d >= DEV[0]) & (d <= DEV[1])], df[(d >= VAL[0]) & (d <= VAL[1])], df[d >= LEG[0]]
