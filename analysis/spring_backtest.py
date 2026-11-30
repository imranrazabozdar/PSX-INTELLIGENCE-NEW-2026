#!/usr/bin/env python3
"""spring_backtest.py -- READ-ONLY backtest of the Spring Ignition scanner.

Runs backend/spring_ignition_scanner.py over every symbol in daily_ohlc (one ordered
SELECT per symbol), then reports:
  * PASL calibration log (Jul-Nov 2026): Stage 1 / Stage 2 / Stage 3 dates + metrics
  * Trigger statistics for all Stage 2 entries (entry = close of the breakout bar)
  * Live PRE_IGNITION_COIL / IGNITION_BREAKOUT hits on backend/app.py WATCHLIST_SYMBOLS

Outputs (never committed; uploaded as a workflow artifact):
  <out-dir>/spring_backtest.md
  <out-dir>/spring_backtest_triggers.csv

Only SELECT/PRAGMA statements are issued (analysis/phase_d_ytd_audit.GuardDB refuses others).

  python analysis/spring_backtest.py [--local-db PATH] [--out-dir DIR]
"""
import argparse
import ast
import csv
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

CALIB_SYMBOL = "PASL"
CALIB_START, CALIB_END = "2026-07-01", "2026-11-30"
EXPECT_STAGE2, EXPECT_STAGE3 = "2026-10-14", ("2026-11-24", "2026-11-30")
MIN_BARS = 300
HORIZONS = (10, 20, 40)
CSV_COLS = ["symbol", "entry_date", "entry_close", "exit_date", "exit_close", "status",
            "days_held", "realized_pct", "max_pct_10d", "max_pct_20d", "max_pct_40d",
            "max_pct_to_exit", "spring_low", "spring_fail_10d"]


def watchlist_symbols():
    tree = ast.parse((ROOT / "backend" / "app.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "WATCHLIST_SYMBOLS"
                                                for t in node.targets):
            return [str(x).upper() for x in ast.literal_eval(node.value)]
    return []


def trade_metrics(sym, L, trade):
    close = L["close"].to_numpy(dtype=float)
    low = L["low"].to_numpy(dtype=float)
    dates = L["date"].dt.strftime("%Y-%m-%d").to_numpy()
    n = len(close)
    e = trade["entry"]
    x = trade["exit"]
    entry_px = close[e]
    row = {"symbol": sym, "entry_date": dates[e], "entry_close": round(entry_px, 2)}
    for h in HORIZONS:
        key = f"max_pct_{h}d"
        row[key] = (close[e + 1:e + h + 1].max() / entry_px - 1) * 100 if e + h < n else np.nan
    spring_low = low[max(0, e - 5):e + 1].min()
    row["spring_low"] = round(spring_low, 2)
    row["spring_fail_10d"] = (bool((close[e + 1:e + 11] < spring_low).any())
                              if e + 10 < n else np.nan)
    if x is not None:
        row.update({"status": "EXITED", "exit_date": dates[x], "exit_close": round(close[x], 2),
                    "days_held": x - e, "realized_pct": (close[x] / entry_px - 1) * 100,
                    "max_pct_to_exit": (close[e + 1:x + 1].max() / entry_px - 1) * 100})
    else:
        row.update({"status": "OPEN", "exit_date": "", "exit_close": round(close[-1], 2),
                    "days_held": n - 1 - e, "realized_pct": (close[-1] / entry_px - 1) * 100,
                    "max_pct_to_exit": (close[e + 1:].max() / entry_px - 1) * 100
                    if e + 1 < n else np.nan})
    return row


def calibration_log(L):
    sub = L[(L["date"] >= CALIB_START) & (L["date"] <= CALIB_END)]
    lines = [f"PASL calibration {CALIB_START}..{CALIB_END} ({len(sub)} sessions)"]
    cols = ["close", "ma_pinch_pct", "stderr_pct", "rvi10", "vol_osc", "mfi14", "kc_upper",
            "senkou_a", "senkou_b", "w_senkou_a", "w_senkou_b", "vpvr_poc", "kst"]
    for _, r in sub[sub["signal"] != ""].iterrows():
        vals = {c: (round(float(r[c]), 4) if pd.notna(r[c]) else None) for c in cols}
        lines.append(f"  {r['date'].strftime('%Y-%m-%d')} {r['signal']:<19} {vals}")
    if (sub["signal"] == "").all():
        lines.append("  no Stage 1/2/3 signal in the window")
    e2 = sub[sub["signal"] == S.SIGNAL_IGNITION]["date"].dt.strftime("%Y-%m-%d").tolist()
    e3 = sub[sub["signal"] == S.SIGNAL_EXIT]["date"].dt.strftime("%Y-%m-%d").tolist()
    lines.append(f"  Stage 2 dates found: {e2 or 'none'} (expected ~{EXPECT_STAGE2}: "
                 f"{'REPRODUCED' if EXPECT_STAGE2 in e2 else 'NOT reproduced'})")
    in_win = [d for d in e3 if EXPECT_STAGE3[0] <= d <= EXPECT_STAGE3[1]]
    lines.append(f"  Stage 3 dates found: {e3 or 'none'} (expected {EXPECT_STAGE3[0]}..{EXPECT_STAGE3[1]}: "
                 f"{'REPRODUCED' if in_win else 'NOT reproduced'})")
    return lines


def pct(v):
    return "n/a" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:+.2f}%"


def summarise(df):
    out = []
    n = len(df)
    closed = df[df["status"] == "EXITED"]
    out.append(f"Total Stage 2 triggers: {n} (exited by Stage 3: {len(closed)}, still open: {n - len(closed)})")
    if n == 0:
        return out
    out.append(f"Win rate (realized return to exit or last close > 0): "
               f"{(df['realized_pct'] > 0).mean() * 100:.1f}%")
    rows = []
    for col, lab in [("max_pct_10d", "+10d"), ("max_pct_20d", "+20d"), ("max_pct_40d", "+40d"),
                     ("max_pct_to_exit", "to Stage 3 exit"), ("realized_pct", "realized")]:
        s = df[col].dropna()
        rows.append((lab, len(s), f"{s.median():+.2f}%" if len(s) else "n/a",
                     f"{s.mean():+.2f}%" if len(s) else "n/a"))
    sf = df["spring_fail_10d"].dropna()
    out.append(f"10-day spring-low failure rate: "
               f"{(sf.astype(bool).mean() * 100 if len(sf) else float('nan')):.1f}% (n={len(sf)})")
    out.append("")
    out.append("| Horizon | n | Median max return | Mean max return |")
    out.append("|---|---|---|---|")
    for lab, k, med, mean in rows:
        out.append(f"| {lab} | {k} | {med} | {mean} |")
    out.append("")
    out.append("Top 10 winners by realized return:")
    top = df.sort_values("realized_pct", ascending=False).head(10)
    for _, r in top.iterrows():
        out.append(f"  {r['symbol']:<10} {r['entry_date']} -> {r['exit_date'] or 'open'} "
                   f"realized {pct(r['realized_pct'])} (held {r['days_held']}d)")
    return out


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
    watch = set(watchlist_symbols())
    trade_rows, live, calib, scanned, skipped = [], [], [], 0, []
    for sym in symbols:
        bars = S.load_symbol_bars(guard, sym)
        if len(bars) < MIN_BARS:
            skipped.append(sym)
            continue
        scanned += 1
        L = S.scan_bars(bars)
        for t in S.extract_triggers(L):
            trade_rows.append(trade_metrics(sym, L, t))
        if sym == CALIB_SYMBOL:
            calib = calibration_log(L)
        if sym in watch:
            st = S.latest_status(L)
            if st:
                live.append({"symbol": sym, **st})

    df = pd.DataFrame(trade_rows, columns=CSV_COLS)
    with open(out_dir / "spring_backtest_triggers.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLS)
        w.writeheader()
        for r in trade_rows:
            w.writerow({k: (round(v, 2) if isinstance(v, float) and not np.isnan(v) else
                            ("" if isinstance(v, float) else v)) for k, v in r.items()})

    md = ["# Spring Ignition scanner backtest (read-only)", "",
          f"Symbols with >= {MIN_BARS} bars scanned: {scanned}; skipped (short history): {len(skipped)}", ""]
    md += ["## Summary"] + [""] + summarise(df) + [""]
    md += ["## PASL calibration"] + [""] + [f"    {l}" if l.startswith("  ") else l for l in calib] + [""]
    md += ["## Live watchlist hits (latest bar)", ""]
    md += ([f"- {h['symbol']} {h['signal']} on {h['date']}: close {h['close']}, RVI {h['rvi10']}, "
            f"Vol_Osc {h['vol_osc']}, MFI {h['mfi14']}, StdErr% {h['stderr_pct']}" for h in live]
           or ["No watchlist symbol shows PRE_IGNITION_COIL or IGNITION_BREAKOUT on its latest bar."])
    (out_dir / "spring_backtest.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print("\n".join(md))
    print(f"Turso/DB reads: {guard.reads}; non-read statements refused: {guard.writes_refused}")
    return 0 if guard.writes_refused == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
