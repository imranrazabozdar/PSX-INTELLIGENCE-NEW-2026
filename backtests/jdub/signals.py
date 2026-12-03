"""Break / retest detection and the entry patterns of Strategy A (3-bar) and Strategy B (models 1-3).
All logic is written for LONGS; shorts run on mirrored prices (see run.mirror)."""
import numpy as np


def find_break(c, L, start, end, prev_close):
    """First execution bar i in [start, end) whose CLOSE is above L while the previous close was <= L."""
    pc = prev_close
    for i in range(start, end):
        if c[i] > L and pc <= L: return i
        pc = c[i]
    return None


def three_bar(o, h, l, c, L, tol, b, end, run_lo):
    """Strategy A after a break at bar b. Returns dict(j1,j2,j3,very) for the first valid pattern, or None.
    Expiry: any close below L - tol before the pattern completes kills the setup."""
    zone = L + tol
    for j in range(b + 1, end - 2):
        if c[j] < L - tol: return None                       # closed back through the level: setup dead
        if l[j] > zone: continue                             # Bar 1 must reach the retest zone
        j2, j3 = j + 1, j + 2
        if not (l[j2] <= zone and c[j2] > L): continue       # Bar 2: into zone, close back above level
        if c[j3] < L: return None
        rng = h[j3] - l[j3]; red = c[j3] < o[j3]
        if red and c[j3] <= run_lo[j3] + 1e-9 and rng > 0 and (h[j3] - max(o[j3], c[j3])) > 0.5 * rng:
            continue
        if c[j3] > h[j2]:
            return dict(j1=j, j2=j2, j3=j3, very=bool(c[j3] > h[j]))
    return None


def two_bar(h, l, c, L, tol, b, end):
    """Bars 1-2 only (for E2 / E3, which act BEFORE Bar 3 is known): Bar 1 reaches the zone, Bar 2 trades into
    the zone and closes back above L. Same expiry as three_bar."""
    zone = L + tol
    for j in range(b + 1, end - 1):
        if c[j] < L - tol: return None
        if l[j] <= zone and l[j + 1] <= zone and c[j + 1] > L:
            return j, j + 1
        if c[j + 1] < L - tol: return None
    return None


def rejection(o, h, l, c, L, tol, b, end, wick=0.40):
    """Model 2: first bar in the window trading into the zone, closing above L with lower wick >= 40% of range."""
    for j in range(b + 1, end):
        if c[j] < L - tol: return None
        rng = h[j] - l[j]
        if l[j] <= L + tol and c[j] > L and rng > 0 and (min(o[j], c[j]) - l[j]) >= wick * rng:
            return j
    return None


def confirmation(h, c, r, end, n=3):
    """Model 3: within n bars after the rejection bar, a bar closing above the previous bar's high."""
    for j in range(r + 1, min(r + 1 + n, end)):
        if c[j] > h[j - 1]: return j
    return None


def limit_fill(l, L, b, end):
    """Model 1: resting limit at L placed at the break; fills on the first bar trading THROUGH it (low < L)."""
    for j in range(b + 1, end):
        if l[j] < L: return j
    return None
