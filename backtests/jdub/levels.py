"""Swing pivots, trend and per-session key levels. Everything is point-in-time (no look-ahead)."""
import numpy as np, pandas as pd


def pivots(high, low, k):
    """Fractal pivots. Returns (ph_idx, pl_idx): bar indices p with k strictly-lower highs (higher lows) on each side.
    A pivot at p is only CONFIRMED once bar p+k has closed (callers enforce that)."""
    h, l = np.asarray(high, float), np.asarray(low, float); n = len(h); ph, pl = [], []
    for p in range(k, n - k):
        w = np.r_[h[p - k:p], h[p + 1:p + k + 1]]
        if h[p] > w.max(): ph.append(p)
        w = np.r_[l[p - k:p], l[p + 1:p + k + 1]]
        if l[p] < w.min(): pl.append(p)
    return np.array(ph, int), np.array(pl, int)


def trend(high, low, k=2):
    """'up' if the last two confirmed swing highs AND lows are each higher, 'down' if both lower, else 'neutral'.
    Input = the lookback window of fully closed bars only."""
    ph, pl = pivots(high, low, k)
    if len(ph) < 2 or len(pl) < 2: return "neutral"
    h, l = np.asarray(high), np.asarray(low)
    up = h[ph[-1]] > h[ph[-2]] and l[pl[-1]] > l[pl[-2]]
    dn = h[ph[-1]] < h[ph[-2]] and l[pl[-1]] < l[pl[-2]]
    return "up" if up else "down" if dn else "neutral"


def old_swings(loc, session_start, k, lookback):
    """Confirmed location-TF swing highs/lows (confirmed before the session) not yet traded through.
    loc: resampled bars with ts,end,high,low. Returns list of (name, price)."""
    past = loc[loc.end <= session_start].tail(lookback).reset_index(drop=True)
    if len(past) < 2 * k + 1: return []
    ph, pl = pivots(past.high, past.low, k); out = []
    for p in ph:
        if p + k < len(past) and past.high.iloc[p + 1:].max() < past.high.iloc[p]:
            out.append(("SWING_H", float(past.high.iloc[p])))
    for p in pl:
        if p + k < len(past) and past.low.iloc[p + 1:].min() > past.low.iloc[p]:
            out.append(("SWING_L", float(past.low.iloc[p])))
    return out
