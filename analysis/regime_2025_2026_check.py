#!/usr/bin/env python3
"""regime_2025_2026_check.py -- READ-ONLY regime-isolated backtest, signals dated 2025-01-01..2026-11-30.

Signal universe: ignition-scanner signals (psx_winner_events 'is_ign' stream, 45-bar cooldown),
built by import from psx_winner_events.build_symbol and abnormal_volume_check.symbol_frame. Only signals
whose ignition date t0 lies in [2025-01-01, 2026-11-30] are kept. Reported separately for 2025, 2026
and combined. No existing logic is changed.

Buckets:
  ALL  : all ignition signals (no turnover cap)
  TL   : Tradable Liquid -- t0 turnover (Close x Volume) >= PKR 20,000,000 AND t+1 bar not locked
         at upper circuit (O == H == L with t+1 close gain vs t0 close >= +9.5%)
  AV   : Abnormal Volume Surge -- RVOL_20 >= 5.0 AND Vol_ZScore_60 >= 3.5

Entries:
  t0 : t0 Close
  t1 : realistic t+1 Open (locked t+1 bars are not fillable and are excluded from this entry)

Metrics (all returns net of 0.45% round-trip friction):
  n                 : signals (t0) or fills (t1)
  win               : clean-exit net return > 0
  swing20           : share whose High reaches >= +10% vs entry within 20 sessions
  ret +10/+20/+40d  : median / mean of net close-to-close return from entry
  clean exit        : first close < 1D Kijun-26 or close <= entry x 0.92, within 40 sessions (median / mean)
  fail10            : share with net +10d return <= 0
  top10             : 10 largest best-40-session High vs t0 Close among ALL 2025-2026 signals

Gate: a bucket passes if combined n >= 30 on BOTH entries AND the clean-exit median (net) > 0 on BOTH entries.

Read-only: every query goes through the SELECT/PRAGMA guard (phase_d_ytd_audit.GuardDB).
Data source: --local-db PATH (SQLite, mode=ro) or LIBSQL_URL (Turso, CI only).

  python analysis/regime_2025_2026_check.py [--local-db PATH] [--out-dir DIR]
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
import abnormal_volume_check as AV  # noqa: E402

FRIC = 0.0045
REG_START = "2025-01-01"
REG_END = "2026-11-30"
TURN_MIN = 2.0e7
SWING = 0.10
MIN_N = 30
PERIODS = [("2025", lambda d: d[:4] == "2025"),
           ("2026", lambda d: d[:4] == "2026"),
           ("2025-2026", lambda d: True)]
BUCKETS = ["ALL", "TL", "AV"]
ENTRIES = ["t0", "t1"]
NEW_COLS = ([f"t0_ret{k}" for k in (10, 20, 40)] + [f"op_ret{k}" for k in (10, 20, 40)] +
            ["t0_best40", "t0_swing20", "op_swing20"])


def enrich(F, raw):
    """Add forward-return, swing and best-40 columns on the t0-Close and t+1-Open bases."""
    ind = S.add_indicators(raw)
    N = len(ind)
    o = ind["open"].to_numpy(float)
    h = ind["high"].to_numpy(float)
    c = ind["close"].to_numpy(float)
    out = {k: [] for k in NEW_COLS}
    for i in F.index.to_numpy():
        e = i + 1
        t0c = c[i]
        for k in (10, 20, 40):
            out[f"t0_ret{k}"].append(c[i + k] / t0c - 1 if i + k < N else np.nan)
            out[f"op_ret{k}"].append(c[e + k] / o[e] - 1 if e < N and e + k < N else np.nan)
        out["t0_best40"].append(h[i + 1:i + 41].max() / t0c - 1 if i + 40 < N else np.nan)
        out["t0_swing20"].append(float(h[i + 1:i + 21].max() / t0c - 1 >= SWING) if i + 20 < N else np.nan)
        out["op_swing20"].append(float(h[e:e + 20].max() / o[e] - 1 >= SWING) if e + 19 < N else np.nan)
    F = F.copy()
    for k, v in out.items():
        F[k] = v
    return F


def pos_stat(x):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return np.nan, np.nan, 0
    return float(np.median(x)), float(np.mean(x)), int(x.size)


def pct(x):
    return "n/a" if x is None or not np.isfinite(x) else f"{100 * x:+.2f}%"


def bucket_mask(D, bucket):
    if bucket == "ALL":
        return np.ones(len(D), dtype=bool)
    if bucket == "TL":
        return (D["Close_x_Vol"].to_numpy(float) >= TURN_MIN) & (D["t1_status"].to_numpy() != "locked")
    if bucket == "AV":
        return (D["RVOL_20"].to_numpy(float) >= 5.0) & (D["Vol_ZScore_60"].to_numpy(float) >= 3.5)
    raise ValueError(bucket)


def summarise(D, entry):
    """Metrics for one bucket/period on one entry. Returns a dict of scalars."""
    if entry == "t0":
        sub = D
        pre = "t0"
        clean = sub["exit_ret"].to_numpy(float) - FRIC
        sw = sub["t0_swing20"].to_numpy(float)
    else:
        sub = D[D["t1_status"] == "fill"]
        pre = "op"
        clean = sub["exit_open"].to_numpy(float) - FRIC
        sw = sub["op_swing20"].to_numpy(float)
    res = {"n": len(sub)}
    cl = clean[np.isfinite(clean)]
    res["win"] = float(np.mean(cl > 0)) if cl.size else np.nan
    swf = sw[np.isfinite(sw)]
    res["swing"] = float(np.mean(swf)) if swf.size else np.nan
    for k in (10, 20, 40):
        m, a, _ = pos_stat(sub[f"{pre}_ret{k}"].to_numpy(float) - FRIC)
        res[f"m{k}"], res[f"a{k}"] = m, a
    cm, ca, _ = pos_stat(clean)
    res["cm"], res["ca"] = cm, ca
    r10 = sub[f"{pre}_ret10"].to_numpy(float)
    r10 = r10[np.isfinite(r10)] - FRIC
    res["fail10"] = float(np.mean(r10 <= 0)) if r10.size else np.nan
    return res


def fmt_row(bucket, entry, per, r):
    win = "n/a" if not np.isfinite(r["win"]) else f"{100 * r['win']:.1f}%"
    sw = "n/a" if not np.isfinite(r["swing"]) else f"{100 * r['swing']:.1f}%"
    fl = "n/a" if not np.isfinite(r["fail10"]) else f"{100 * r['fail10']:.1f}%"
    return (f"| {bucket} | {entry} | {per} | {r['n']} | {win} | {sw} | "
            f"{pct(r['m10'])} / {pct(r['a10'])} | {pct(r['m20'])} / {pct(r['a20'])} | "
            f"{pct(r['m40'])} / {pct(r['a40'])} | {pct(r['cm'])} / {pct(r['ca'])} | {fl} |")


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

    frames, skipped = [], []
    for sym in symbols:
        raw = pd.DataFrame(guard.query(W.BAR_SQL, (sym, W.START)))
        if len(raw) < 120:
            skipped.append(sym)
            continue
        F = AV.symbol_frame(sym, raw)
        if F is None:
            skipped.append(sym)
            continue
        frames.append(enrich(F, raw))
    ALL = pd.concat(frames, ignore_index=True)
    # scanner signals only, dated inside the isolated regime window
    SIG = ALL[ALL["is_ign"].astype(bool) & (ALL["date"] >= REG_START) & (ALL["date"] <= REG_END)].copy()
    print(f"symbols={len(symbols)} scanned={len(frames)} skipped={len(skipped)} "
          f"signals_2025_2026={len(SIG)} guard_reads={guard.reads} "
          f"guard_writes_refused={guard.writes_refused}")

    keep = ["symbol", "date", "close", "volume", "RVOL_20", "Vol_ZScore_60", "Close_x_Vol", "t1_status",
            "exit_ret", "exit_open", "t0_best40"] + NEW_COLS
    SIG[keep].to_csv(out_dir / "regime_2025_2026_events.csv", index=False)

    lines = ["# 2025-2026 regime-isolated results (read-only)", "",
             f"Signals: ignition-scanner stream (is_ign), t0 in [{REG_START}, {REG_END}]. "
             f"Total signals: {len(SIG)}. Friction {FRIC * 100:.2f}% round trip on every return. "
             "Swing = High >= +10% vs entry within 20 sessions. Win = clean-exit net > 0. "
             "Fail10 = share with net +10d return <= 0. t+1 Open excludes locked t+1 bars.", "",
             "| Bucket | Entry | Period | n | Win | Swing20 | +10d med / mean | +20d med / mean | "
             "+40d med / mean | Clean exit med / mean | Fail10 |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    res = {}
    for bucket in BUCKETS:
        B = SIG[bucket_mask(SIG, bucket)]
        for entry in ENTRIES:
            for per, pf in PERIODS:
                D = B[B["date"].map(pf)]
                r = summarise(D, entry)
                res[(bucket, entry, per)] = r
                lines.append(fmt_row(bucket, entry, per, r))

    # ---- top 10 winners (ALL bucket, 2025-2026, ranked by best 40-session High vs t0 Close)
    top = SIG.dropna(subset=["t0_best40"]).sort_values("t0_best40", ascending=False).head(10)
    lines += ["", "## Top 10 winners caught in 2025-2026 (ranked by best 40-session High vs t0 Close)", "",
              "| Rank | Symbol | t0 date | Best40 High vs t0 Close | Clean exit net (t0) | In TL | In AV |",
              "|---|---|---|---|---|---|---|"]
    tl_mask = bucket_mask(top, "TL")
    av_mask = bucket_mask(top, "AV")
    for rank, (idx, row) in enumerate(top.iterrows(), start=1):
        ce = row["exit_ret"] - FRIC if np.isfinite(row["exit_ret"]) else np.nan
        lines.append(f"| {rank} | {row['symbol']} | {row['date']} | {pct(row['t0_best40'])} | {pct(ce)} | "
                     f"{'yes' if tl_mask[list(top.index).index(idx)] else 'no'} | "
                     f"{'yes' if av_mask[list(top.index).index(idx)] else 'no'} |")
    top_syms = set(top["symbol"])
    caught_lines = []
    for s in W.CAUGHT:
        n_sig = int((SIG["symbol"] == s).sum())
        caught_lines.append(f"{s}: in top 10 = {'yes' if s in top_syms else 'no'}; "
                            f"2025-2026 ignition signals = {n_sig}")
    lines += ["", "Caught-name check: " + "; ".join(caught_lines), ""]

    # ---- sub-rule gate (combined period, both entries)
    passing = []
    for bucket in BUCKETS:
        ok = True
        for entry in ENTRIES:
            r = res[(bucket, entry, "2025-2026")]
            if not (r["n"] >= MIN_N and np.isfinite(r["cm"]) and r["cm"] > 0):
                ok = False
        if ok:
            passing.append(bucket)
    lines += ["## Gate", "",
              f"Rule: bucket passes if combined n >= {MIN_N} on BOTH entries AND clean-exit median (net) > 0 on BOTH entries.",
              f"Passing buckets: {', '.join(passing) if passing else 'none'}.",
              f"Sub-rule to port: {', '.join(passing) if passing else 'none'}.", ""]

    md = "\n".join(lines) + "\n"
    (out_dir / "regime_2025_2026_report.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
