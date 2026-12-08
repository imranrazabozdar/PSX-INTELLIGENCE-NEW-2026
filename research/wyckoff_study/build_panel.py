"""Stage 1: per-stock panel with the live Wyckoff score (daily-only and full), base, and helpers. Read-only use of fire_engine."""
import sys, glob, os, numpy as np, pandas as pd
sys.path.insert(0, "."); from fire_engine.wyckoff_detector import WyckoffDetector
PX, M5, IDX, OUT = sys.argv[1:5]
det = WyckoffDetector()  # fire_config.yaml wyckoff section == DEFAULT_CONFIG
px = pd.read_pickle(PX); kse = pd.read_csv(IDX); kse = kse[kse.symbol == "KSE 100"].set_index(pd.to_datetime(kse[kse.symbol == "KSE 100"].date)).close
kr = kse.pct_change()
TIER = {"NO_SIGNAL": 0, "WATCH": 1, "READY": 2, "EXTREME": 3}

def base_end_at(c):
    """longest window ending at t with max/min <= 1.35 (cap 250); returns start index array (or -1)."""
    n = len(c); st = np.full(n, -1); from collections import deque
    mx, mn = deque(), deque(); s = 0
    for t in range(n):
        while mx and c[mx[-1]] <= c[t]: mx.pop()
        mx.append(t)
        while mn and c[mn[-1]] >= c[t]: mn.pop()
        mn.append(t)
        while c[mx[0]] > 1.35 * c[mn[0]] or t - s + 1 > 250:
            s += 1
            if mx[0] < s: mx.popleft()
            if mn[0] < s: mn.popleft()
        if t - s + 1 >= 40: st[t] = s
    return st

frames = []
for sym, g in px.groupby("symbol"):
    g = g.sort_values("date").set_index("date")
    d = g[["open", "high", "low", "close", "volume"]].astype(float)
    if len(d) < 80: continue
    a = det.detect_stealth_accumulation(d, None)
    out = pd.DataFrame(index=d.index)
    for c in ["open", "high", "low", "close", "volume"]: out[c] = d[c]
    out["dn_lock"] = g.dn_lock_hist.values; out["symbol"] = sym
    for c in ["is_consolidating", "dry_supply_flag", "absorption_active", "obv_divergence", "macd_confirmation"]: out[c] = a[c].values
    out["score_d"] = a.accumulation_score.values; out["tier_d"] = a.signal_type.map(TIER).values
    out["bb_compression"] = np.nan; out["score_f"] = np.nan; out["tier_f"] = np.nan
    f = f"{M5}/{sym}.pkl"
    if os.path.exists(f):
        m = pd.read_pickle(f).set_index("ts")
        h4 = m.resample("4h", offset="1h").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna()
        h4.columns = ["open", "high", "low", "close", "volume"]
        b = det.detect_stealth_accumulation(d, h4)
        ok = (d.index >= "2024-08-01") & (d.index >= h4.index.min() + pd.Timedelta(days=30))
        out.loc[ok, "bb_compression"] = b.bb_compression[ok].astype(float).values
        out.loc[ok, "score_f"] = b.accumulation_score[ok].values; out.loc[ok, "tier_f"] = b.signal_type[ok].map(TIER).values
    full = out.tier_f.notna()
    out["score"] = np.where(full, out.score_f, out.score_d); out["tier"] = np.where(full, out.tier_f, out.tier_d).astype(int)
    out["score_mode"] = np.where(full, "full", "daily-only")
    c = d.close.values; st = base_end_at(c)
    top = np.full(len(c), np.nan); low = top.copy(); bst = np.full(len(c), -1)
    for t in np.where(st >= 0)[0]: top[t] = c[st[t]:t + 1].max(); low[t] = c[st[t]:t + 1].min(); bst[t] = st[t]
    out["base_start_i"] = bst; out["base_top"] = top; out["base_low"] = low
    out["v50"] = d.volume.rolling(50).mean(); out["vavg50_prev"] = d.volume.shift(1).rolling(50).mean()
    out["ema20"] = d.close.ewm(span=20, adjust=False).mean(); out["sma50"] = d.close.rolling(50).mean()
    out["hi120_prev"] = d.close.shift(1).rolling(120).max(); out["lo40_prev"] = d.close.shift(1).rolling(40).min()
    out["corr"] = d.close.pct_change().rolling(250, min_periods=120).corr(kr.reindex(d.index))
    out["i"] = np.arange(len(out))
    frames.append(out.reset_index())
P = pd.concat(frames, ignore_index=True); P.to_pickle(OUT); print(P.shape, P.symbol.nunique())
# agreement daily-only vs full where both exist
b = P[P.tier_f.notna() & (P.v50 >= 1e5)]
print("agree(tier) %.3f  n=%d" % ((b.tier_d == b.tier_f).mean(), len(b)))
print(pd.crosstab(b.tier_d, b.tier_f))
