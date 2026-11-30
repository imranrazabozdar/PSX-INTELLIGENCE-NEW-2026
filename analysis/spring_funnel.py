#!/usr/bin/env python3
"""spring_funnel.py -- READ-ONLY attrition funnel for the Spring Ignition scanner (v2 rules).

For every symbol in daily_ohlc (one ordered SELECT per symbol) it applies the current
Stage 1 and Stage 2 gates from backend/spring_ignition_scanner.py CUMULATIVELY, one gate
at a time, and counts the stock-days that survive after each gate, over 2021-09..2026-11,
both in total and split by calendar year. The gate lists are the scanner's own
(stage1_core_gates / stage1_score / stage2_core_gates / stage2_expansion_components), so
the funnel cannot drift from the rules that the backtest uses.

Outputs (never committed):  <out-dir>/spring_funnel.md

Only SELECT/PRAGMA statements are issued (analysis/phase_d_ytd_audit.GuardDB refuses others).

  python analysis/spring_funnel.py [--local-db PATH] [--out-dir DIR]
"""
import argparse
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "analysis"))

import spring_ignition_scanner as S  # noqa: E402
import watchlist_breakout_audit as A  # noqa: E402
import phase_d_ytd_audit as Y  # noqa: E402

WINDOW_START = pd.Timestamp("2021-09-01")
WINDOW_END = pd.Timestamp("2026-11-30")
MIN_BARS = 300


def cumulative_funnel(gates):
    """gates: ordered list of (name, bool Series on one aligned index).
    Returns (names, DataFrame of per-gate cumulative masks)."""
    names = [n for n, _ in gates]
    cum = {}
    mask = None
    for name, g in gates:
        g = g.fillna(False).astype(bool)
        mask = g if mask is None else (mask & g)
        cum[name] = mask
    return names, pd.DataFrame(cum)


def symbol_gates(ind: pd.DataFrame):
    """Ordered cumulative gate list for one symbol's indicator frame (scanner rules)."""
    s1_core = S.stage1_core_gates(ind)
    comp1 = S.stage1_score_components(ind)
    s1_score = comp1.sum(axis=1) >= S.S1_SCORE_MIN
    s1_gates = list(s1_core) + [(f"S1 composite score >= {S.S1_SCORE_MIN} of 5", s1_score)]
    s1 = S.stage1_signal_bool(ind)
    s2_core, se_ratio = S.stage2_core_gates(ind, s1)
    comp2 = S.stage2_expansion_components(ind, se_ratio)
    s2_gates = list(s2_core) + [(f"S2 composite expansion >= {S.S2_SCORE_MIN} of 2",
                                 comp2.sum(axis=1) >= S.S2_SCORE_MIN)]
    return s1_gates, s2_gates


def build_frame(per_symbol_ind):
    """per_symbol_ind: {symbol: indicator frame}. Returns (stage gate names, long DataFrame
    with one row per stock-day and one boolean cumulative column per gate)."""
    rows, names = [], None
    for sym, ind in per_symbol_ind.items():
        if ind is None:
            continue
        s1_gates, s2_gates = symbol_gates(ind)
        gates = [("S1", n, g) for n, g in s1_gates] + [("S2", n, g) for n, g in s2_gates]
        if names is None:
            names = [(st, n) for st, n, _ in gates]
        cum = {}
        mask = None
        for st, n, g in gates:
            g = g.fillna(False).astype(bool).to_numpy()
            mask = g if mask is None else (mask & g)
            cum[(st, n)] = mask
        frame = pd.DataFrame(cum)
        frame.insert(0, "date", pd.to_datetime(ind["date"]).to_numpy())
        frame.insert(0, "symbol", sym)
        rows.append(frame)
    if not rows:
        return names or [], pd.DataFrame()
    long = pd.concat(rows, ignore_index=True)
    long = long[(long["date"] >= WINDOW_START) & (long["date"] <= WINDOW_END)]
    return names, long


def render(names, long):
    lines = ["# Spring Ignition funnel (v2 rules, cumulative, 2021-09..2026-11)", ""]
    if long.empty:
        return "\n".join(lines + ["No stock-days (no symbols with >= 300 bars)."]) + "\n"
    n_days = len(long)
    lines += [f"Symbols with data: {long['symbol'].nunique()} | stock-days in window: {n_days}", ""]
    lines += ["| # | Gate (cumulative) | Survivors | Remaining % | Dropped at this gate |",
              "|---|---|---:|---:|---:|"]
    prev = n_days
    drops = []
    for i, c in enumerate(names, 1):
        label = f"{c[0]}: {c[1]}"
        surv = int(long[c].sum())
        dropped = prev - surv
        drops.append((dropped, label))
        lines.append(f"| {i} | {label} | {surv} | {100.0 * surv / n_days:.2f}% | {dropped} |")
        prev = surv
    lines += ["", "## Largest bottleneck gates (stock-days removed at the gate)", ""]
    for dropped, label in sorted(drops, reverse=True)[:3]:
        lines.append(f"- {label}: -{dropped}")
    lines += ["", "## By year (survivors after each cumulative gate)", ""]
    year = pd.to_datetime(long["date"]).dt.year
    years = sorted(year.unique())
    header = ["Gate", "ALL"] + [str(y) for y in years]
    lines.append("| " + " | ".join(header) + " |")
    lines.append("|" + "---|" * len(header))
    lines.append("| stock-days | " + str(n_days) + " | "
                 + " | ".join(str(int((year == y).sum())) for y in years) + " |")
    for c in names:
        vals = [str(int(long[c].sum()))] + [str(int(long.loc[year == y, c].sum())) for y in years]
        lines.append("| " + f"{c[0]}: {c[1]}" + " | " + " | ".join(vals) + " |")
    return "\n".join(lines) + "\n"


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
    symbols = [r["symbol"] for r in guard.query("SELECT DISTINCT symbol FROM daily_ohlc ORDER BY symbol")]
    per_symbol, skipped = {}, []
    for sym in symbols:
        bars = S.load_symbol_bars(guard, sym)
        if len(bars) < MIN_BARS:
            skipped.append(sym)
            continue
        per_symbol[sym] = S.add_indicators(bars)
    names, long = build_frame(per_symbol)
    md = render(names, long)
    md += f"\nSymbols scanned: {len(per_symbol)} of {len(symbols)} (skipped, < {MIN_BARS} bars: {len(skipped)})\n"
    (out_dir / "spring_funnel.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
