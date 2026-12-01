#!/usr/bin/env python3
"""abnormal_volume_check.py -- READ-ONLY test: does an Abnormal Volume Surge requirement separate
PSX multibagger breakouts (WINNER_DNA population) from negative-median fakeouts?

Population: every event flagged by psx_winner_events.build_symbol (ignition candidates, Tier-1 and
Tier-2 winners, failed breakouts; 45-bar cooldown per stream). Events and features are reused by
import; nothing is re-implemented except the abnormal-volume metrics and the open-entry exit path.

Causal metrics on ignition bar t0 (all use bars <= t0 - 1 for the baseline):
  RVOL_20                 = Volume / SMA20(Volume).shift(1)
  Vol_ZScore_60           = (Volume - Mean60(Volume).shift(1)) / Std60(Volume).shift(1)
  Vacuum_to_Surge_Ratio   = Volume / min(Volume, trailing 5 bars).shift(1)
  Close*Volume            = turnover on t0 (PKR)

Tiers:
  A: RVOL_20 >= 5.0  AND Vol_ZScore_60 >= 3.5
  B: RVOL_20 >= 8.0  AND Vol_ZScore_60 >= 4.0
  C: RVOL_20 >= 10.0 AND Vacuum_to_Surge_Ratio >= 15.0
  D: RVOL_20 >= 5.0  AND Close*Volume >= 20,000,000 PKR
  ALL: unfiltered population (baseline)

Entries: (i) t0 Close (psx_winner_events.exit_path, already in events); (ii) realistic t+1 Open.
Signals whose t+1 bar is locked at upper circuit (O == H == L and close gain vs t0 close >= +9.5%)
are skipped for the open-entry column. Clean exit = first close <= 0.92 x entry or close < Kijun-26,
within 40 sessions, else time exit. Friction 0.45% round trip is subtracted from every clean exit.

Periods: pre-2023 (t0 < 2023-01-01) and 2023-2026 (t0 >= 2023-01-01).
Decision gate (2023-2026): PASS for a tier if n >= 30 AND the t+1-Open clean-exit median (net) > 0.
Any PASS -> GO. None -> NO-GO.

Read-only: every query goes through the SELECT/PRAGMA guard (phase_d_ytd_audit.GuardDB).
Data source: --local-db PATH (SQLite, mode=ro) or LIBSQL_URL (Turso, CI only).

  python analysis/abnormal_volume_check.py [--local-db PATH] [--out-dir DIR]
"""
import argparse
import sys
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
import psx_winner_events as W  # noqa: E402

FRIC = 0.0045
LOCK_GAIN = 0.095
PERIOD_SPLIT = "2023-01-01"
MIN_N = 30
TIER_DEFS = [
    ("A", "RVOL_20>=5.0 & Vol_ZScore_60>=3.5",
     lambda d: (d["RVOL_20"] >= 5.0) & (d["Vol_ZScore_60"] >= 3.5)),
    ("B", "RVOL_20>=8.0 & Vol_ZScore_60>=4.0",
     lambda d: (d["RVOL_20"] >= 8.0) & (d["Vol_ZScore_60"] >= 4.0)),
    ("C", "RVOL_20>=10.0 & Vacuum_to_Surge_Ratio>=15.0",
     lambda d: (d["RVOL_20"] >= 10.0) & (d["Vacuum_to_Surge_Ratio"] >= 15.0)),
    ("D", "RVOL_20>=5.0 & Close*Volume>=20M PKR",
     lambda d: (d["RVOL_20"] >= 5.0) & (d["Close_x_Vol"] >= 2.0e7)),
    ("ALL", "no filter (population baseline)",
     lambda d: np.ones(len(d), dtype=bool)),
]


def exit_from_open(e, o, c, kij, N):
    """Clean exit from a t+1 Open entry at bar e (first close check on bar e)."""
    entry = o[e]
    stop = W.STOP_FRAC * entry
    horizon = min(W.EXIT_H, N - 1 - e)
    for k in range(0, horizon + 1):
        j = e + k
        if c[j] <= stop:
            return c[j] / entry - 1
        if np.isfinite(kij[j]) and c[j] < kij[j]:
            return c[j] / entry - 1
    return c[e + horizon] / entry - 1


def symbol_frame(sym, raw):
    T = W.build_symbol(sym, raw)
    if T is None or T.empty:
        return None
    ind = S.add_indicators(raw)
    N = len(ind)
    o = ind["open"].to_numpy(float)
    h = ind["high"].to_numpy(float)
    l = ind["low"].to_numpy(float)
    c = ind["close"].to_numpy(float)
    v = ind["volume"].to_numpy(float)
    kij = ind["kijun26"].to_numpy(float)
    vs = pd.Series(v)
    with np.errstate(all="ignore"):
        rvol = v / vs.shift(1).rolling(20).mean().to_numpy()
        m60 = vs.rolling(60).mean().shift(1).to_numpy()
        s60 = vs.rolling(60).std().shift(1).to_numpy()
        z60 = (v - m60) / s60
        vac = v / vs.rolling(5).min().shift(1).to_numpy()
        tov = c * v
    idx = T.index.to_numpy()
    out = T.copy()
    out["RVOL_20"] = rvol[idx]
    out["Vol_ZScore_60"] = z60[idx]
    out["Vacuum_to_Surge_Ratio"] = vac[idx]
    out["Close_x_Vol"] = tov[idx]
    status, open_exit = [], []
    for i in idx:
        e = i + 1
        if e >= N:
            status.append("nobar")
            open_exit.append(np.nan)
            continue
        locked = (o[e] == h[e]) and (h[e] == l[e]) and (c[e] / c[i] - 1 >= LOCK_GAIN)
        if locked:
            status.append("locked")
            open_exit.append(np.nan)
            continue
        status.append("fill")
        open_exit.append(exit_from_open(e, o, c, kij, N))
    out["t1_status"] = status
    out["exit_open"] = open_exit
    return out


def stat(x):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return np.nan, np.nan, 0
    return float(np.median(x)), float(np.mean(x)), int(x.size)


def pct(x):
    return "n/a" if x is None or not np.isfinite(x) else f"{100 * x:+.2f}%"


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
    print("guard: only SELECT/PRAGMA issued; writes refused = 0 at start")
    symbols = [r["symbol"] for r in guard.query("SELECT DISTINCT symbol FROM daily_ohlc ORDER BY symbol")]

    frames, n_bars, skipped = [], 0, []
    for sym in symbols:
        raw = pd.DataFrame(guard.query(W.BAR_SQL, (sym, W.START)))
        if len(raw) < 120:
            skipped.append(sym)
            continue
        n_bars += len(raw)
        F = symbol_frame(sym, raw)
        if F is None:
            skipped.append(sym)
            continue
        frames.append(F)
    ALL = pd.concat(frames, ignore_index=True)
    ALL["post"] = ALL["date"] >= PERIOD_SPLIT
    print(f"symbols={len(symbols)} scanned={len(frames)} skipped={len(skipped)} bars={n_bars} "
          f"events={len(ALL)} guard_reads={guard.reads} guard_writes_refused={guard.writes_refused}")
    keep_cols = ["symbol", "date", "close", "volume", "RVOL_20", "Vol_ZScore_60", "Vacuum_to_Surge_Ratio",
                 "Close_x_Vol", "is_ign", "is_t1", "is_t2", "is_fail", "ret10", "ret20", "ret40",
                 "exit_ret", "t1_status", "exit_open", "post"]
    ALL[keep_cols].to_csv(out_dir / "abnormal_volume_events.csv", index=False)

    lines = ["# Abnormal Volume Surge check on the WINNER_DNA population (read-only)", "",
             f"Events: {len(ALL)} (population = ignition candidates, Tier-1/Tier-2 winners and failed "
             f"breakouts, 45-bar cooldown per stream). Pre-2023 = t0 < 2023-01-01; 2023-2026 = t0 >= 2023-01-01. "
             f"Friction {FRIC * 100:.2f}% round trip subtracted from clean exits.", ""]

    caught_lines = []
    res = {}
    for tname, tdesc, fn in TIER_DEFS:
        for per, want in (("pre-2023", False), ("2023-2026", True)):
            sel = np.asarray(fn(ALL), dtype=bool) & (ALL["post"].to_numpy() == want)
            D = ALL[sel]
            n = len(D)
            caught = {s: int((D["symbol"] == s).sum()) for s in W.CAUGHT}
            r20 = D["ret20"].to_numpy(float)
            win = float(np.mean(r20[np.isfinite(r20)] > 0)) if np.isfinite(r20).any() else np.nan
            t1 = float(D["is_t1"].mean()) if n else np.nan
            m10, a10, _ = stat(D["ret10"])
            m20, a20, _ = stat(D["ret20"])
            m40, a40, _ = stat(D["ret40"])
            c0m, c0a, c0n = stat(D["exit_ret"] - FRIC)
            F_ = D[D["t1_status"] == "fill"]
            om, oa, on = stat(F_["exit_open"] - FRIC)
            n_locked = int((D["t1_status"] == "locked").sum())
            n_nobar = int((D["t1_status"] == "nobar").sum())
            res[(tname, per)] = dict(n=n, caught=caught, win=win, t1=t1, m10=m10, a10=a10, m20=m20, a20=a20,
                                     m40=m40, a40=a40, c0m=c0m, c0a=c0a, c0n=c0n, om=om, oa=oa, on=on,
                                     n_locked=n_locked, n_nobar=n_nobar)
    lines += ["## 1. Tier outcomes (t0 Close basis, gross)", "",
              "| Tier | Rule | Period | n | PASL | SSGC | BOP | FFC | +20d>0 | Tier-1 label | "
              "+10d med / mean | +20d med / mean | +40d med / mean |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for tname, tdesc, _ in TIER_DEFS:
        for per in ("pre-2023", "2023-2026"):
            r = res[(tname, per)]
            cs = [f"{'yes' if r['caught'][s] else 'no'} ({r['caught'][s]})" for s in W.CAUGHT]
            win_s = "n/a" if not np.isfinite(r["win"]) else f"{100 * r['win']:.1f}%"
            t1_s = "n/a" if not np.isfinite(r["t1"]) else f"{100 * r['t1']:.1f}%"
            lines.append(f"| {tname} | {tdesc} | {per} | {r['n']} | " + " | ".join(cs) +
                         f" | {win_s} | {t1_s}"
                         f" | {pct(r['m10'])} / {pct(r['a10'])} | {pct(r['m20'])} / {pct(r['a20'])}"
                         f" | {pct(r['m40'])} / {pct(r['a40'])} |")
    lines += ["", "## 2. Clean exits after 0.45% friction (both entries)", "",
              "| Tier | Period | n | t0 Close: n | t0 med | t0 mean | t+1 Open: fillable | locked skipped | "
              "no t+1 bar | t+1 Open med | t+1 Open mean |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for tname, _, _ in TIER_DEFS:
        for per in ("pre-2023", "2023-2026"):
            r = res[(tname, per)]
            lines.append(f"| {tname} | {per} | {r['n']} | {r['c0n']} | {pct(r['c0m'])} | {pct(r['c0a'])} | "
                         f"{r['on']} | {r['n_locked']} | {r['n_nobar']} | {pct(r['om'])} | {pct(r['oa'])} |")

    # ---- decision gate (2023-2026, tiers A-D)
    passing = []
    for tname, _, _ in TIER_DEFS:
        if tname == "ALL":
            continue
        r = res[(tname, "2023-2026")]
        ok = r["n"] >= MIN_N and np.isfinite(r["om"]) and r["om"] > 0
        if ok:
            passing.append(tname)
    verdict = "GO" if passing else "NO-GO"
    lines += ["", "## 3. Decision gate", "",
              f"Rule: a tier passes if 2023-2026 n >= {MIN_N} AND the t+1-Open clean-exit median (net of friction) > 0.",
              f"Passing tiers: {', '.join(passing) if passing else 'none'}.",
              f"VERDICT: {verdict}", ""]

    pasl = ALL[(ALL["symbol"] == "PASL") & (ALL["date"] == W.PASL_DATE)]
    if len(pasl):
        p = pasl.iloc[0]
        lines.append(f"PASL {W.PASL_DATE}: RVOL_20={p['RVOL_20']:.2f}, Vol_ZScore_60={p['Vol_ZScore_60']:.2f}, "
                     f"Vacuum_to_Surge={p['Vacuum_to_Surge_Ratio']:.2f}, turnover={p['Close_x_Vol'] / 1e6:.1f}M PKR; "
                     f"is_t1={bool(p['is_t1'])}, is_fail={bool(p['is_fail'])}.")
    else:
        lines.append(f"PASL {W.PASL_DATE} row not in the event population.")

    md = "\n".join(lines) + "\n"
    (out_dir / "abnormal_volume_report.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
