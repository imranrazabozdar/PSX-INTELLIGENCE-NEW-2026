#!/usr/bin/env python3
"""psx_winner_events.py -- READ-ONLY bottom-up event study of PSX multibaggers (WINNER_DNA).

Steps (all causal: features at bar t0 use bars <= t0; pattern/indicator features at t-1
use bars <= t-1):

  1. Events on daily_ohlc from 2021-09-01 (one ordered SELECT per symbol):
       ignition candidate  : close > max(prior 20 closes) AND Volume >= 1.5 x SMA20(prior vol)
       Tier 1 winner       : ignition candidate with close-to-close max gain >= +80% in next 45 sessions
       Tier 2 winner       : ignition candidate with close-to-close max gain >= +50% in next 30 sessions
       failed breakout     : close > prior-20 high AND Volume >= 2.0 x SMA20 AND turnover >= PKR 5M,
                             next 20 sessions gain < +10% AND a close below the prior 10-day low
       Each stream is de-duplicated with a 45-bar cooldown per symbol (earliest kept).
       The ignition-candidate universe (cooldown only, no outcome labels) is the backtest population.
  2. Features at t-1 (and t0 where stated); see FEATURE NOTES below.
  3. Pattern frequency table and lift (Tier 1 / Tier 2 / failed), discovery and validation.
  4. Search on DISCOVERY events only (t0 < 2023-01-01): conditions = feature >= P75, feature <= P25
     of the discovery cohort, pattern flags, up to 3 conditions; min n = 30; ranked by lift
     (winner share / failed share); top 10 distinct combinations.
  5. Validation: the frozen combinations are applied to the ignition-candidate universe for
     discovery (pre-2023) and validation (2023-01-01 .. 2026-11-27) separately.

Read-only: every query goes through a SELECT/PRAGMA guard (phase_d_ytd_audit.GuardDB).
Data source: --local-db PATH (SQLite, mode=ro) or LIBSQL_URL (Turso, CI only).

FEATURE NOTES
  * Reused from backend/spring_ignition_scanner.py: rolling_regression, add_indicators (RVI_10,
    Vol_Osc, OBV, PVT, OBV/PVT 30-bar slope, MFI_14, KST, Keltner, Ichimoku, VPVR, weekly cloud).
    RSI_14 is fire_engine/phase_d_badges._rsi. Bulkowski patterns: pattern_scanner.bulkowski_detector
    (CUP_WITH_HANDLE, HIGH_TIGHT_FLAG_PSX, BROADENING_BOTTOM; a CONFIRMED hit counts as present for
    30 bars).
  * Patterns NOT covered by an existing causal detector are APPROXIMATE rule-based detectors written
    here (WYCKOFF_SPRING, TRADING_RANGE, FLAT_BASE, VCP, DOUBLE_BOTTOM, TRIPLE_BOTTOM,
    ASCENDING_TRIANGLE, SYMMETRICAL_TRIANGLE, FALLING_WEDGE). See the report for the rules.

  python analysis/psx_winner_events.py [--local-db PATH] [--out-dir DIR]
"""
import argparse
import json
import sys
from itertools import combinations
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
for p in (str(ROOT), str(ROOT / "backend"), str(ROOT / "analysis")):
    if p not in sys.path:
        sys.path.insert(0, p)
import watchlist_breakout_audit as A  # noqa: E402
import phase_d_ytd_audit as Y  # noqa: E402
import spring_ignition_scanner as S  # noqa: E402
from fire_engine import phase_d_badges as BD  # noqa: E402
from pattern_scanner import bulkowski_detector as BK  # noqa: E402

START = "2021-09-01"
DISC_END = "2023-01-01"          # discovery: t0 < DISC_END
VAL_END = "2026-11-27"           # validation: DISC_END <= t0 <= VAL_END
COOLDOWN = 45
IGN_VOL, FAIL_VOL, LIQ_PKR = 1.5, 2.0, 5_000_000.0
T1_GAIN, T1_H = 0.80, 45
T2_GAIN, T2_H = 0.50, 30
FAIL_H, FAIL_GAIN_MAX = 20, 0.10
STOP_FRAC = 0.92                 # -8% stop
EXIT_H = 40
MIN_N = 30
TOP_K = 10
PASL_DATE = "2026-10-14"
CAUGHT = ["PASL", "SSGC", "BOP", "FFC"]
BAR_SQL = ("SELECT trade_date, open, high, low, close, volume FROM daily_ohlc "
           "WHERE symbol = ? AND trade_date >= ? ORDER BY trade_date")

PATTERNS = ["WYCKOFF_SPRING", "TRADING_RANGE", "FLAT_BASE", "VCP", "DOUBLE_BOTTOM",
            "TRIPLE_BOTTOM", "CUP_WITH_HANDLE", "ASCENDING_TRIANGLE", "SYMMETRICAL_TRIANGLE",
            "FALLING_WEDGE", "BROADENING_BOTTOM", "HIGH_TIGHT_FLAG"]
BK_MAP = {BK.CUP: "CUP_WITH_HANDLE", "HIGH_TIGHT_FLAG_PSX": "HIGH_TIGHT_FLAG",
          BK.BROAD: "BROADENING_BOTTOM"}
NUM_FEATS = ["rsi14_p", "stderr_pct_p", "ma_pinch_p", "obv_slope_n_p", "pvt_slope_n_p", "kst_p",
             "rvi_min5_p", "rvi_t0", "kc_width_p", "volosc_min5_p", "volosc_t0", "vpvr_dist_p",
             "mfi14_t0", "mfi50max_t0", "volratio_t0", "turnover_t0_m", "close_t0"]
FLAG_FEATS = PATTERNS + ["obv_high60_p", "kst_above_p", "kst_cross_up_p", "kc_breakout_t0",
                         "kumo_d_above_p", "kumo_w_above_p"]
STREAMS = ["is_ign", "is_t1", "is_t2", "is_fail"]


# ---------------------------------------------------------------- helpers
def at_p(x):
    """Value at t-1 for every bar t (NaN for the first bar)."""
    x = np.asarray(x, dtype=float)
    return np.concatenate([[np.nan], x[:-1]])


def shift(x, k):
    x = np.asarray(x, dtype=float)
    return np.concatenate([np.full(k, np.nan), x[:-k]])


def fwd_max(c, n):
    """max(c[t+1..t+n]) truncated at the series end (NaN for the last bar)."""
    s = pd.Series(c).shift(-1)
    return s.iloc[::-1].rolling(n, min_periods=1).max().iloc[::-1].to_numpy(dtype=float)


def fwd_min(c, n):
    s = pd.Series(c).shift(-1)
    return s.iloc[::-1].rolling(n, min_periods=1).min().iloc[::-1].to_numpy(dtype=float)


def dedupe(mask, cool=COOLDOWN):
    keep = np.zeros(len(mask), dtype=bool)
    last = -10 ** 9
    for k in np.flatnonzero(mask):
        if k - last >= cool:
            keep[k] = True
            last = k
    return keep


def exit_path(i, c, kij, N):
    """Clean exit: first close < Kijun-26 (1D) or close <= entry x 0.92, within EXIT_H sessions."""
    entry = c[i]
    stop = STOP_FRAC * entry
    horizon = min(EXIT_H, N - 1 - i)
    for k in range(1, horizon + 1):
        j = i + k
        if c[j] <= stop:
            return k, "STOP", c[j] / entry - 1
        if np.isfinite(kij[j]) and c[j] < kij[j]:
            return k, "KIJUN", c[j] / entry - 1
    if horizon == EXIT_H:
        return EXIT_H, "TIME", c[i + EXIT_H] / entry - 1
    return horizon, "CENSORED", c[i + horizon] / entry - 1 if horizon > 0 else 0.0


# ---------------------------------------------------------------- pattern detectors
def _double(ks, l, h, cp):
    for a, b in combinations(ks, 2):
        if b - a < 8:
            continue
        la, lb = l[a], l[b]
        if abs(la - lb) / min(la, lb) > 0.03:
            continue
        neck = h[a:b + 1].max()
        if neck < 1.05 * max(la, lb):
            continue
        if cp >= 0.97 * neck:
            return True
    return False


def _triple(ks, l, h, cp):
    for a, b, e in combinations(ks, 3):
        if b - a < 6 or e - b < 6:
            continue
        vals = [l[a], l[b], l[e]]
        if (max(vals) - min(vals)) / min(vals) > 0.04:
            continue
        neck = h[a:e + 1].max()
        if neck < 1.05 * max(vals):
            continue
        if cp >= 0.97 * neck:
            return True
    return False


def pattern_flags(c, h, l, v, slo_hi, slo_lo, bk_hits, N):
    """Pattern presence flags per bar t (uses bars <= t only)."""
    F = {}
    with np.errstate(all="ignore"):
        sb = np.zeros(N, dtype=bool)
        for k in range(41, N):
            pm = l[k - 40:k].min()
            sb[k] = (l[k] < pm) and (c[k] > pm)
        F["WYCKOFF_SPRING"] = pd.Series(sb.astype(float)).rolling(6, min_periods=1).max().to_numpy() > 0

        cs, hs, ls = pd.Series(c), pd.Series(h), pd.Series(l)
        F["TRADING_RANGE"] = ((hs.rolling(40).max() - ls.rolling(40).min()).to_numpy() / c) <= 0.25
        mx30, mn30 = cs.rolling(30).max().to_numpy(), cs.rolling(30).min().to_numpy()
        F["FLAT_BASE"] = ((mx30 - mn30) / mx30 <= 0.10) & (c >= 0.97 * mx30)

        r15 = ((cs.rolling(15).max() - cs.rolling(15).min()) / cs.rolling(15).max()).to_numpy()
        vm10 = pd.Series(v).rolling(10).mean().to_numpy()
        F["VCP"] = (r15 < 0.8 * shift(r15, 15)) & (shift(r15, 15) < 0.8 * shift(r15, 30)) \
            & (vm10 < shift(vm10, 10))

        piv = np.zeros(N, dtype=bool)
        for k in range(3, N - 3):
            w = l[k - 3:k + 4]
            piv[k] = (l[k] == w.min()) and np.count_nonzero(w == l[k]) == 1

        asc, sym, wedge = np.zeros(N, bool), np.zeros(N, bool), np.zeros(N, bool)
        dbl, tri = np.zeros(N, bool), np.zeros(N, bool)
        for p in range(80, N):
            hw, lw = h[p - 29:p + 1], l[p - 29:p + 1]
            narrow = (hw[-10:].max() - lw[-10:].min()) < 0.8 * (hw[:10].max() - lw[:10].min())
            sh, sl = slo_hi[p], slo_lo[p]
            asc[p] = (np.count_nonzero(hw >= 0.985 * hw.max()) >= 3) and sl > 0
            sym[p] = (sh < 0) and (sl > 0) and narrow
            wedge[p] = (sh < 0) and (sl < 0) and (abs(sl) < abs(sh)) and narrow
            ks = np.flatnonzero(piv[p - 80:p - 2]) + (p - 80)   # pivots confirmed by bar p
            if len(ks) >= 2:
                dbl[p] = _double(ks, l, h, c[p])
            if len(ks) >= 3:
                tri[p] = _triple(ks, l, h, c[p])
        F["ASCENDING_TRIANGLE"], F["SYMMETRICAL_TRIANGLE"] = asc, sym
        F["FALLING_WEDGE"], F["DOUBLE_BOTTOM"], F["TRIPLE_BOTTOM"] = wedge, dbl, tri

    bk = {name: np.zeros(N) for name in set(BK_MAP.values())}
    for idx, pat in bk_hits:
        bk[pat][idx] = 1.0
    for name in ("CUP_WITH_HANDLE", "HIGH_TIGHT_FLAG", "BROADENING_BOTTOM"):
        F[name] = pd.Series(bk[name]).rolling(30, min_periods=1).max().to_numpy() > 0
    return F


# ---------------------------------------------------------------- per-symbol build
def build_symbol(sym, raw):
    ind = S.add_indicators(raw)
    N = len(ind)
    if N < 120:
        return None
    c = ind["close"].to_numpy(float)
    h = ind["high"].to_numpy(float)
    l = ind["low"].to_numpy(float)
    v = ind["volume"].to_numpy(float)
    dates = ind["date"].dt.strftime("%Y-%m-%d").to_numpy()
    cs, vs = pd.Series(c), pd.Series(v)
    rem = (N - 1) - np.arange(N)
    turnover = c * v
    with np.errstate(all="ignore"):
        volsma20 = vs.rolling(20).mean().to_numpy()
        vr = v / vs.shift(1).rolling(20).mean().to_numpy()
        prior20max = cs.shift(1).rolling(20).max().to_numpy()
        prior10min = cs.shift(1).rolling(10).min().to_numpy()
        f20max, f20min = fwd_max(c, 20), fwd_min(c, 20)
        f30max, f45max, f40max = fwd_max(c, T2_H), fwd_max(c, T1_H), fwd_max(c, EXIT_H)
        ig = (c > prior20max) & (vr >= IGN_VOL)
        fl = ((c > prior20max) & (vr >= FAIL_VOL) & (turnover >= LIQ_PKR) & (rem >= FAIL_H)
              & (f20max < (1 + FAIL_GAIN_MAX) * c) & (f20min < prior10min))
        t1r = f45max >= (1 + T1_GAIN) * c
        t2r = f30max >= (1 + T2_GAIN) * c

        # Reused indicators (spring_ignition_scanner) and RSI from phase_d_badges.
        rsi = BD._rsi(cs, 14).to_numpy(float)
        slo_lo = S.rolling_regression(l, 30)[0] / c
        slo_hi = S.rolling_regression(h, 30)[0] / c
        obv = ind["obv"].to_numpy(float)
        obvhi60 = obv >= pd.Series(obv).rolling(60).max().to_numpy()
        kst, sig = ind["kst"].to_numpy(float), ind["kst_signal"].to_numpy(float)
        kst_cross = (kst > sig) & (at_p(kst) <= at_p(sig))
        rvi = ind["rvi10"].to_numpy(float)
        vosc = ind["vol_osc"].to_numpy(float)
        mfi14 = ind["mfi14"].to_numpy(float)
        kc_w = (ind["kc_upper"] - ind["kc_lower"]).to_numpy(float) / ind["kc_mid"].to_numpy(float)
        kumo_d = np.fmax(ind["senkou_a"].to_numpy(float), ind["senkou_b"].to_numpy(float))
        kumo_w = np.fmax(ind["w_senkou_a"].to_numpy(float), ind["w_senkou_b"].to_numpy(float))
        vpvr_d = (c - ind["vpvr_poc"].to_numpy(float)) / c
        kc_up = ind["kc_upper"].to_numpy(float)

    bk_hits = []
    date_idx = {d: i for i, d in enumerate(dates)}
    for sgn in BK.scan_symbol(sym, ind[["date", "open", "high", "low", "close", "volume"]]):
        if sgn["state"] == BK.CONFIRMED and sgn["pattern"] in BK_MAP and sgn["signal_date"] in date_idx:
            bk_hits.append((date_idx[sgn["signal_date"]], BK_MAP[sgn["pattern"]]))
    PF = pattern_flags(c, h, l, v, slo_hi, slo_lo, bk_hits, N)

    def bflag(cond, *srcs):
        out = cond.astype(float)
        bad = np.zeros(N, dtype=bool)
        for s in srcs:
            bad |= ~np.isfinite(s)
        out[bad] = np.nan
        return out

    with np.errstate(all="ignore"):
        feat = {
            "rsi14_p": at_p(rsi),
            "stderr_pct_p": at_p(ind["stderr_pct"].to_numpy(float)),
            "ma_pinch_p": at_p(ind["ma_pinch_pct"].to_numpy(float)),
            "obv_slope_n_p": at_p(ind["obv_slope30"].to_numpy(float) / volsma20),
            "pvt_slope_n_p": at_p(ind["pvt_slope30"].to_numpy(float) / volsma20),
            "kst_p": at_p(kst),
            "rvi_min5_p": at_p(pd.Series(rvi).rolling(5).min().to_numpy()),
            "rvi_t0": rvi,
            "kc_width_p": at_p(kc_w),
            "volosc_min5_p": at_p(pd.Series(vosc).rolling(5).min().to_numpy()),
            "volosc_t0": vosc,
            "vpvr_dist_p": at_p(vpvr_d),
            "mfi14_t0": mfi14,
            "mfi50max_t0": pd.Series(mfi14).rolling(50).max().to_numpy(),
            "volratio_t0": vr,
            "turnover_t0_m": turnover / 1e6,
            "close_t0": c,
            "obv_high60_p": at_p(bflag(obvhi60, obv)),
            "kst_above_p": at_p(bflag(kst > sig, kst, sig)),
            "kst_cross_up_p": at_p(bflag(kst_cross, kst, sig)),
            "kc_breakout_t0": bflag(c > at_p(kc_up), at_p(kc_up)),
            "kumo_d_above_p": at_p(bflag(c > kumo_d, kumo_d)),
            "kumo_w_above_p": at_p(bflag(c > kumo_w, kumo_w)),
        }
    for name in PATTERNS:
        feat[name] = at_p(PF[name].astype(float))

    T = pd.DataFrame({"symbol": sym, "date": dates, "close": c, "volume": v})
    for k, arr in feat.items():
        T[k] = arr
    T["is_ign"] = dedupe(ig)
    T["is_t1"] = dedupe(ig & t1r)
    T["is_t2"] = dedupe(ig & t2r)
    T["is_fail"] = dedupe(fl)

    with np.errstate(all="ignore"):
        T["ret10"] = pd.Series(c).shift(-10).to_numpy() / c - 1
        T["ret20"] = pd.Series(c).shift(-20).to_numpy() / c - 1
        T["ret40"] = pd.Series(c).shift(-40).to_numpy() / c - 1
        T["max20"] = np.where(rem >= 20, f20max / c - 1, np.nan)
        T["best40"] = f40max / c - 1

    pasl = (sym == "PASL")
    flagged = np.any([T[s].to_numpy(bool) for s in STREAMS], axis=0)
    keep = flagged | (np.array(dates) == PASL_DATE) if pasl else flagged
    T = T.loc[keep].copy()
    kij = ind["kijun26"].to_numpy(float)
    rows = T.index.to_numpy()
    ex = {"exit_day": [], "exit_reason": [], "exit_ret": []}
    for i in rows:
        if i < N - 1 and (rem[i] >= 1):
            d, r, x = exit_path(i, c, kij, N)
        else:
            d, r, x = 0, "CENSORED", np.nan
        ex["exit_day"].append(d)
        ex["exit_reason"].append(r)
        ex["exit_ret"].append(x)
    for k, arr in ex.items():
        T[k] = arr
    return T


# ---------------------------------------------------------------- conditions and search
def cmask(df, cond):
    f, op, thr = cond
    x = df[f].to_numpy(float)
    with np.errstate(invalid="ignore"):
        if op == ">=":
            m = x >= thr
        elif op == "<=":
            m = x <= thr
        else:
            m = x == 1.0
    return m & np.isfinite(x)


def cond_name(cond):
    f, op, thr = cond
    return f"{f}=1" if op == "==" else f"{f} {op} {thr:.4g}"


def build_conditions(pool):
    conds = []
    for f in NUM_FEATS:
        x = pool[f].to_numpy(float)
        x = x[np.isfinite(x)]
        if len(x) == 0:
            continue
        conds.append((f, ">=", float(np.percentile(x, 75))))
        conds.append((f, "<=", float(np.percentile(x, 25))))
    for f in FLAG_FEATS:
        conds.append((f, "==", 1.0))
    return conds


def discovery_search(pool, conds):
    y = pool["is_t1"].to_numpy(bool)
    W, F = int(y.sum()), int((~y).sum())
    M = np.column_stack([cmask(pool, c) for c in conds]) if conds else np.zeros((len(pool), 0), bool)
    fam = [c[0] for c in conds]
    scored = []
    for k in (1, 2, 3):
        for combo in combinations(range(len(conds)), k):
            if len({fam[j] for j in combo}) < k:
                continue
            m = M[:, list(combo)].all(axis=1)
            nw = int((m & y).sum())
            nf = int((m & ~y).sum())
            if nw == 0 or nw + nf < MIN_N:
                continue
            lift = (nw / W) / max(nf / F, 1.0 / F)
            scored.append((lift, nw, nf, combo))
    scored.sort(key=lambda r: (-r[0], -r[1], r[3]))
    chosen, masks = [], []
    for lift, nw, nf, combo in scored:
        m = M[:, list(combo)].all(axis=1)
        dup = False
        for mk in masks:
            inter = int((m & mk).sum())
            union = int((m | mk).sum())
            if union and inter / union >= 0.7:
                dup = True
                break
        if dup:
            continue
        masks.append(m)
        chosen.append({"conditions": [conds[j] for j in combo], "disc_nw": nw, "disc_nf": nf,
                       "disc_lift": lift})
        if len(chosen) == TOP_K:
            break
    return chosen, W, F, len(scored)


def combo_mask(df, conditions):
    m = np.ones(len(df), dtype=bool)
    for cond in conditions:
        m &= cmask(df, tuple(cond))
    return m


def perf(df):
    out = {"n": int(len(df))}
    for H in (10, 20, 40):
        r = df[f"ret{H}"].dropna()
        out[f"n{H}"] = int(len(r))
        out[f"med{H}"] = float(r.median()) if len(r) else np.nan
        out[f"mean{H}"] = float(r.mean()) if len(r) else np.nan
    m20 = df["max20"].dropna()
    out["win10"] = float((m20 >= 0.10).mean()) if len(m20) else np.nan
    out["win20"] = float((m20 >= 0.20).mean()) if len(m20) else np.nan
    ex = df["exit_ret"].dropna()
    out["exit_med"] = float(ex.median()) if len(ex) else np.nan
    out["exit_mean"] = float(ex.mean()) if len(ex) else np.nan
    out["fail10"] = float(((df["exit_day"] <= 10) & df["exit_reason"].isin(["STOP", "KIJUN"])).mean()) if len(df) else np.nan
    out["censored"] = int((df["exit_reason"] == "CENSORED").sum())
    return out


def top_symbols(df, k=5):
    if df.empty:
        return []
    g = df.groupby("symbol").agg(n=("symbol", "size"), best=("best40", "max"),
                                 med_exit=("exit_ret", "median")).sort_values(["best", "n"], ascending=False)
    return [(s, int(r.n), float(r.best), float(r.med_exit)) for s, r in g.head(k).iterrows()]


# ---------------------------------------------------------------- formatting
def fp(x, pct=True, nd=1):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "-"
    return f"{100 * x:.{nd}f}%" if pct else f"{x:.{nd}f}"


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--local-db", default=None)
    ap.add_argument("--host", default=None)
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args()
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    db, desc = A.open_db(SimpleNamespace(local_db=a.local_db, host=a.host))
    guard = Y.GuardDB(db)
    print(f"source: {desc}")
    print(f"guard: only SELECT/PRAGMA issued; writes refused = 0 at start")
    symbols = [r["symbol"] for r in guard.query("SELECT DISTINCT symbol FROM daily_ohlc ORDER BY symbol")]

    frames, n_bars, skipped = [], 0, []
    for sym in symbols:
        raw = pd.DataFrame(guard.query(BAR_SQL, (sym, START)))
        if len(raw) < 120:
            skipped.append(sym)
            continue
        n_bars += len(raw)
        T = build_symbol(sym, raw)
        if T is None:
            skipped.append(sym)
            continue
        frames.append(T)
    ALL = pd.concat(frames, ignore_index=True)
    ALL["period"] = np.where(ALL["date"] < DISC_END, "disc",
                             np.where(ALL["date"] <= VAL_END, "val", "post"))
    print(f"symbols={len(symbols)} scanned={len(frames)} skipped={len(skipped)} bars={n_bars} "
          f"guard_reads={guard.reads} guard_writes_refused={guard.writes_refused}")

    ALL.to_csv(out_dir / "winner_events.csv", index=False)

    disc = ALL[ALL["period"] == "disc"]
    val = ALL[ALL["period"] == "val"]
    t1d = disc[disc["is_t1"]]
    t2d = disc[disc["is_t2"]]
    fld = disc[disc["is_fail"]]
    pool = pd.concat([t1d, fld], ignore_index=True)

    lines = ["# PSX multibagger anatomy: WINNER_DNA (read-only)", "",
             f"Symbols scanned: {len(frames)} of {len(symbols)} (skipped {len(skipped)} with < 120 bars). "
             f"Bars read: {n_bars}. Discovery t0 < {DISC_END}; validation {DISC_END} to {VAL_END}.", "",
             f"Event counts (after 45-bar cooldown): discovery Tier1={len(t1d)}, Tier2={len(t2d)}, "
             f"failed={len(fld)}, ignition universe={int(disc['is_ign'].sum())}; "
             f"validation Tier1={int(val['is_t1'].sum())}, failed={int(val['is_fail'].sum())}, "
             f"ignition universe={int(val['is_ign'].sum())}.", ""]

    # ---- Step 3: frequency table
    lines += ["## 1. Pattern frequency and lift", "",
              "Share of each event class showing the pattern at t-1. Lift = Tier1 share / failed share "
              "(discovery). Validation columns are descriptive only.", ""]
    rows = []
    for pat in PATTERNS:
        s_t1 = t1d[pat].mean() if len(t1d) else np.nan
        s_t2 = t2d[pat].mean() if len(t2d) else np.nan
        s_f = fld[pat].mean() if len(fld) else np.nan
        lift1 = s_t1 / s_f if s_f and np.isfinite(s_f) and s_f > 0 else np.nan
        lift2 = s_t2 / s_f if s_f and np.isfinite(s_f) and s_f > 0 else np.nan
        v1 = val[val["is_t1"]][pat].mean() if int(val["is_t1"].sum()) else np.nan
        vf = val[val["is_fail"]][pat].mean() if int(val["is_fail"].sum()) else np.nan
        lv = v1 / vf if vf and np.isfinite(vf) and vf > 0 else np.nan
        rows.append([pat, fp(s_t1), fp(s_t2), fp(s_f), f"{lift1:.2f}" if np.isfinite(lift1) else "-",
                     f"{lift2:.2f}" if np.isfinite(lift2) else "-", fp(v1), fp(vf),
                     f"{lv:.2f}" if np.isfinite(lv) else "-"])
    lines.append(md_table(["Pattern", "T1 disc", "T2 disc", "Failed disc", "Lift T1/F", "Lift T2/F",
                           "T1 val", "Failed val", "Lift val"], rows))
    lines.append("")

    # ---- Step 3b: PASL comparison
    lines += ["## 2. PASL at 2026-10-14 vs cohort medians", ""]
    pasl = ALL[(ALL["symbol"] == "PASL") & (ALL["date"] == PASL_DATE)]
    if pasl.empty:
        lines.append("PASL bar not found in the loaded data.")
    else:
        pr = pasl.iloc[0]
        rows = []
        for f in NUM_FEATS:
            rows.append([f, f"{pr[f]:.4g}" if np.isfinite(pr[f]) else "-",
                         f"{t1d[f].median():.4g}" if len(t1d) else "-",
                         f"{fld[f].median():.4g}" if len(fld) else "-"])
        lines.append(md_table(["Feature (t-1 or t0)", "PASL", "Tier1 median (disc)", "Failed median (disc)"], rows))
        lines.append("")
        matched_pat = [p for p in PATTERNS if pr[p] == 1.0]
        lines.append(f"PASL pattern flags at t-1 = 1: {', '.join(matched_pat) if matched_pat else 'none'}.")
        flag_rows = [[f, int(pr[f]) if np.isfinite(pr[f]) else "-", fp(t1d[f].mean()) if len(t1d) else "-",
                      fp(fld[f].mean()) if len(fld) else "-"] for f in FLAG_FEATS]
        lines += ["", md_table(["Flag", "PASL", "Tier1 share (disc)", "Failed share (disc)"], flag_rows), ""]
        pasl_ign = bool(pr["is_ign"]) or bool(pr["is_t1"])
        lines.append(f"PASL {PASL_DATE} row flagged as an event stream member: {pasl_ign}.")
        lines.append("")
    pasl_row = pasl.iloc[0] if not pasl.empty else None

    # ---- Step 4: search on discovery only
    conds = build_conditions(pool)
    chosen, W, F, n_scored = discovery_search(pool, conds)
    lines += ["## 3. Discovery search (pre-2023 events only)", "",
              f"Discovery pool: {W} Tier1 winners, {F} failed breakouts. Conditions: {len(conds)} "
              f"(feature >= P75 / <= P25 of the pool, and pattern/indicator flags). Combinations scored "
              f"(n >= {MIN_N}): {n_scored}. Ranking: discovery lift = winner share / failed share.", ""]
    frozen = []
    for r_i, ch in enumerate(chosen, 1):
        frozen.append({"rank": r_i, "conditions": [list(c) for c in ch["conditions"]],
                       "names": [cond_name(c) for c in ch["conditions"]],
                       "disc_nw": ch["disc_nw"], "disc_nf": ch["disc_nf"], "disc_lift": ch["disc_lift"]})
    # Freeze: written before any validation statistic is computed.
    (out_dir / "winner_dna_frozen.json").write_text(json.dumps(frozen, indent=1), encoding="utf-8")

    # ---- Step 5: validation and backtest on the ignition universe (outcome-free population)
    ign_disc = disc[disc["is_ign"]]
    ign_val = val[val["is_ign"]]
    base_disc, base_val = perf(ign_disc), perf(ign_val)
    lines += ["## 4. Frozen top 10: discovery vs validation (side by side)", "",
              f"Backtest population = every ignition candidate (close > prior 20-day high, Volume >= 1.5 x SMA20, "
              f"45-bar cooldown), with no outcome label used to select it. Entry = close of t0. "
              f"Win = max close within 20 sessions >= +10% (or >= +20%). Clean exit = first close below 1D Kijun-26 "
              f"or close <= entry x 0.92; time stop at 40 sessions. Baseline ignition universe: discovery n={base_disc['n']}, "
              f"win+20% = {fp(base_disc['win20'])}, median +20d = {fp(base_disc['med20'])}; validation n={base_val['n']}, "
              f"win+20% = {fp(base_val['win20'])}, median +20d = {fp(base_val['med20'])}.", ""]
    summary_rows, verdicts, top_lines = [], [], []
    for fz in frozen:
        conds_fz = [tuple(c) for c in fz["conditions"]]
        m_disc = combo_mask(ign_disc, conds_fz)
        m_val = combo_mask(ign_val, conds_fz)
        pd_ = perf(ign_disc[m_disc])
        pv_ = perf(ign_val[m_val])
        t1_val_m = combo_mask(val[val["is_t1"]], conds_fz)
        fa_val_m = combo_mask(val[val["is_fail"]], conds_fz)
        lift_val = ((t1_val_m.mean()) / max(fa_val_m.mean(), 1e-9)
                    if int(val["is_t1"].sum()) and int(val["is_fail"].sum()) else np.nan)
        reasons = []
        if pv_["n"] < 10:
            reasons.append(f"n={pv_['n']}<10")
        if not (pv_["med20"] > 0):
            reasons.append("median +20d <= 0")
        if not (pv_["win20"] >= base_val["win20"]):
            reasons.append("win+20% below ignition baseline")
        verdict = "SURVIVES" if not reasons else "FAILS (" + "; ".join(reasons) + ")"
        verdicts.append((fz["rank"], verdict))
        name = " AND ".join(fz["names"])
        lines += [f"### Combo {fz['rank']}: {name}", "",
                  f"Discovery lift {fz['disc_lift']:.2f} (winners {fz['disc_nw']}, failed {fz['disc_nf']}). "
                  f"Validation lift {'-' if not np.isfinite(lift_val) else f'{lift_val:.2f}'} "
                  f"(descriptive). Verdict: **{verdict}**.", ""]
        def col(p_):
            return [str(p_["n"]), fp(p_["win10"]), fp(p_["win20"]),
                    f"{fp(p_['med10'])} / {fp(p_['mean10'])}",
                    f"{fp(p_['med20'])} / {fp(p_['mean20'])}",
                    f"{fp(p_['med40'])} / {fp(p_['mean40'])}",
                    fp(p_["exit_med"]), fp(p_["fail10"]), str(p_["censored"])]
        cnames = ["Signals n", "Win +10% (20d)", "Win +20% (20d)", "Ret +10d med/mean",
                  "Ret +20d med/mean", "Ret +40d med/mean", "Clean exit median", "Exit within 10d (stop/Kijun)",
                  "Censored exits"]
        rows = [[cn, vd, vv] for cn, vd, vv in zip(cnames, col(pd_), col(pv_))]
        lines.append(md_table(["Metric", "Discovery (pre-2023)", "Validation (2023-01-01 to 2026-11-27)"], rows))
        lines.append("")
        for label, dfp in (("Discovery", ign_disc[m_disc]), ("Validation", ign_val[m_val])):
            tops = top_symbols(dfp, 5)
            t_rows = [[s, n_, fp(b_, nd=1), fp(md_)] for s, n_, b_, md_ in tops]
            lines.append(f"Top 5 caught ({label}), ranked by best close gain within 40 sessions:")
            lines.append("")
            lines.append(md_table(["Symbol", "Signals", "Best gain within 40d", "Median clean exit"], t_rows) if t_rows else "none")
            caught = {s: int((dfp["symbol"] == s).sum()) for s in CAUGHT}
            lines.append("")
            lines.append(f"Named stocks caught ({label}): " + ", ".join(
                f"{s}={'yes (' + str(caught[s]) + ')' if caught[s] else 'no'}" for s in CAUGHT))
            lines.append("")
        summary_rows.append([fz["rank"], name, verdict])

    lines += ["## 5. Verdict summary", "",
              md_table(["Rank", "Combination", "Verdict"], summary_rows), ""]
    if pasl_row is not None:
        pm = [fz["rank"] for fz in frozen if combo_mask(pasl.iloc[[0]], [tuple(c) for c in fz["conditions"]])[0]]
        lines.append(f"PASL 2026-10-14 matches frozen combos: {pm if pm else 'none'} (its row is evaluated on the same features).")
        lines.append("")

    lines += ["## 6. Method and limits", "",
              "* Discovery/validation split is by t0 date. Selection (thresholds from the pool's P25/P75, the "
              "combination search, the lift ranking and the distinctness filter) reads discovery events only. "
              "The frozen list is written to winner_dna_frozen.json before any validation statistic is computed. "
              "The freeze is enforced by code order in a single run, not by a second hand-edit after seeing "
              "discovery results.",
              "* Pattern detectors other than CUP_WITH_HANDLE, HIGH_TIGHT_FLAG and BROADENING_BOTTOM are approximate "
              "rule sets written for this study, not calibrated detectors. Their flags may be noisy.",
              "* Small sample: Tier1 winners are a few dozen PSX names; n >= 30 in discovery is a weak floor.",
              "* Universe survivorship: the symbol list is today's daily_ohlc, so delisted names are absent.",
              "* Win rates use close-to-close bars; PSX circuit breakers and thin liquidity can make fills worse "
              "than the close used here.",
              "* A failed validation is reported as a failure. Nothing was re-tuned after seeing 2023+ results.", ""]

    report = "\n".join(lines)
    (out_dir / "winner_dna_report.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
