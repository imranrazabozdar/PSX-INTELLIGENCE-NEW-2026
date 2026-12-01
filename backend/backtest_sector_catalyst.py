#!/usr/bin/env python3
"""backtest_sector_catalyst.py — READ-ONLY OBV+MFI signal split into three flow-proxy buckets.

Signal: backend/obv_mfi_scanner.scan_obv_mfi_setup, called unchanged on the history up to each
date t0 (the scanner's own "today" is t0). One ordered SELECT per symbol on daily_ohlc from 2021-09-01.

These are PRICE / FLOW PROXIES, not news catalysts. The news database is not used.

Buckets (on each signal date t0; mutually exclusive by priority):
  TECH_CATALYST_SURGE  stock itself: RVOL >= 3.0 AND turnover >= Rs 50,000,000 on t0
  TECH_SECTOR_WAVE     >= 3 OTHER liquid stocks in the same sector gained > +3.5% with RVOL >= 1.5 on t0
                       (liquid = turnover >= Rs 20,000,000; sector from backend/symbol_names.json;
                        symbols with no sector are never counted and never bucketed here)
  TECH_ONLY            everything else
Universe: fire_engine/config/fire_config.yaml stocks.universe. Signal filter: t0 turnover >= Rs 20,000,000.

Execution model
  entry      open of t0+1
  skip       t0+1 bar with Open == High == Low and open / close(t0) - 1 >= +9.5% (upper-circuit lock)
  friction   0.45 percentage points round trip, subtracted from every net return
  +Nd        net close return at bar t0+N, N in (10, 20, 40)
  clean exit first of: intraday low <= entry * 0.92 (fill at min(open, stop));
             close < 1D Kijun-sen (26-bar (highest high + lowest low) / 2) -> next session open,
             deferred past lower-circuit locked sessions (watchlist_breakout_audit.fill_exit)
  stop10     intraday low <= entry * 0.92 within the first 10 entry sessions

Usage
  python backend/backtest_sector_catalyst.py [--out-dir DIR] [--local-db PATH] [--symbols A,B]
  (production: LIBSQL_URL / LIBSQL_AUTH_TOKEN secrets; the address is never printed)
"""
import argparse
import csv
import json
import math
import os
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (str(ROOT), str(ROOT / "backend"), str(ROOT / "analysis")):
    if p not in sys.path:
        sys.path.insert(0, p)

import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from obv_mfi_scanner import (LOOKBACK_MAX, LOOKBACK_MIN, MIN_BARS_REQUIRED, _is_day0,  # noqa: E402
                             _normalise, add_indicators, scan_obv_mfi_setup)
import watchlist_breakout_audit as W  # noqa: E402

START = "2021-09-01"
TURNOVER_MIN = 20_000_000.0
SURGE_TURNOVER_MIN = 50_000_000.0
SURGE_RVOL = 3.0
WAVE_GAIN = 0.035
WAVE_RVOL = 1.5
WAVE_MIN_COUNT = 3
UPPER_LOCK_GAIN = 0.095
FRICTION_PCT = 0.45
STOP_PCT = 0.08
KIJUN = 26
HORIZONS = (10, 20, 40)
SWING_PCT = 10.0
LOCK_TOL = 0.005
BUCKETS = ("TECH_ONLY", "TECH_SECTOR_WAVE", "TECH_CATALYST_SURGE")
PERIODS = (("ALL", lambda y: True), ("2021-2024", lambda y: y <= 2024), ("2025-2026", lambda y: y >= 2025))


def wilson(k, n, z=1.96):
    """95% Wilson score interval for k successes in n, in percent."""
    if n == 0:
        return None, None
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return 100 * (c - h), 100 * (c + h)


def load_sectors():
    """{SYMBOL: sector name} from the cached PSX symbol directory snapshot (read-only)."""
    data = json.loads((ROOT / "backend" / "symbol_names.json").read_text(encoding="utf-8"))
    out = {}
    for sym, rec in data["map"].items():
        sec = (rec.get("sector") or "").strip()
        if sec:
            out[sym.upper()] = sec
    return out


def load_symbol(db, sym, start):
    rows = db.query("SELECT trade_date, open, high, low, close, volume FROM daily_ohlc "
                    "WHERE symbol = ? AND trade_date >= ? ORDER BY trade_date", (sym, start))
    if not rows:
        return None
    df = pd.DataFrame(rows)
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["trade_date"] = df["trade_date"].astype(str).str[:10]
    df = df.dropna(subset=["open", "high", "low", "close"]).copy()
    df["volume"] = df["volume"].fillna(0.0)
    df = df.drop_duplicates("trade_date").sort_values("trade_date").reset_index(drop=True)
    return df


def prep(df):
    d = df.copy()
    d["turnover"] = d["close"] * d["volume"]
    d["ret"] = d["close"] / d["close"].shift(1) - 1
    sma = d["volume"].shift(1).rolling(20).mean()
    d["rvol"] = d["volume"] / sma.where(sma > 0)
    d["q"] = ((d["ret"] > WAVE_GAIN) & (d["rvol"] >= WAVE_RVOL) & (d["turnover"] >= TURNOVER_MIN)).astype(int)
    hh = d["high"].rolling(KIJUN).max()
    ll = d["low"].rolling(KIJUN).min()
    d["kijun"] = (hh + ll) / 2
    return d


def to_bars(d):
    return [{"date": r.trade_date, "open": r.open, "high": r.high, "low": r.low, "close": r.close,
             "volume": r.volume, "kijun": (None if pd.isna(r.kijun) else float(r.kijun))}
            for r in d.itertuples(index=False)]


def signal_indices(d):
    """Indices t0 where the unchanged OBV+MFI scanner fires on history through t0 inclusive.

    Speed-up only, results unchanged: every indicator the scanner uses is causal (looks backward),
    so the Day 0 test computed once on the full series equals the test on any prefix. The scanner
    can only fire at t0 if some Day 0 in the 3-45 sessions before t0 passes that test, so other
    dates are skipped without calling it. Every date that could fire is still checked by the scanner.
    """
    raw = d[["trade_date", "open", "high", "low", "close", "volume"]]
    full = add_indicators(_normalise(raw))
    day0 = [bool(_is_day0(full, i)) for i in range(len(full))]
    out = []
    for t in range(MIN_BARS_REQUIRED - 1, len(d) - 1):  # t0+1 must exist for the entry
        if not any(day0[t - k] for k in range(LOOKBACK_MIN, LOOKBACK_MAX + 1)):
            continue
        if scan_obv_mfi_setup(raw.iloc[: t + 1]):
            out.append(t)
    return out


def clean_exit(bars, e):
    """Return (exit_index, exit_price, reason) for the clean trailing exit from entry session e."""
    n = len(bars)
    stop = bars[e]["open"] * (1 - STOP_PCT)
    for j in range(e, n):
        b = bars[j]
        if b["low"] <= stop:
            return j, min(b["open"], stop), "STOP_-8PCT"
        if b["kijun"] is not None and b["close"] < b["kijun"]:
            k = W.fill_exit(bars, j + 1)
            if k < n:
                return k, bars[k]["open"], "KIJUN_BREAK" + ("_LLOCK_DEFERRED" if k > j + 1 else "")
            return n - 1, bars[-1]["close"], "OPEN_AT_DATA_END"
    return n - 1, bars[-1]["close"], "OPEN_AT_DATA_END"


def summarise(rows):
    n = len(rows)
    s = {"n": n}
    if n == 0:
        return s
    clean = [r["clean_net"] for r in rows]
    k = sum(1 for v in clean if v > 0)
    s["win_clean"], s["win_clean_lo"], s["win_clean_hi"] = (100 * k / n,) + wilson(k, n)
    s["clean_median"] = statistics.median(clean)
    s["clean_mean"] = statistics.mean(clean)
    s["clean_open_at_end"] = sum(1 for r in rows if r["clean_reason"].startswith("OPEN"))
    s10 = [r["stop10"] for r in rows if r["stop10"] is not None]
    s["stop10_n"] = len(s10)
    s["stop10_pct"] = 100 * sum(s10) / len(s10) if s10 else None
    for h in HORIZONS:
        vals = [r[f"net_{h}d"] for r in rows if r[f"net_{h}d"] is not None]
        s[f"n_{h}d"] = len(vals)
        if vals:
            s[f"med_{h}d"] = statistics.median(vals)
            s[f"mean_{h}d"] = statistics.mean(vals)
            kw = sum(1 for v in vals if v > 0)
            s[f"win_{h}d"] = (100 * kw / len(vals),) + wilson(kw, len(vals))
    v20 = [r["net_20d"] for r in rows if r["net_20d"] is not None]
    if v20:
        ks = sum(1 for v in v20 if v >= SWING_PCT)
        s["swing_pct"], s["swing_lo"], s["swing_hi"] = (100 * ks / len(v20),) + wilson(ks, len(v20))
    return s


def fmt(x, nd=2):
    return "-" if x is None else f"{x:.{nd}f}"


def ci(t):
    return "-" if not t or t[0] is None else f"{t[0]:.1f} [{t[1]:.1f}, {t[2]:.1f}]"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--local-db", default=None)
    ap.add_argument("--symbols", default="", help="optional comma list overriding the universe (testing)")
    a = ap.parse_args(argv)
    if not a.local_db and not os.getenv("LIBSQL_URL"):
        raise SystemExit("LIBSQL_URL (production) or --local-db is required")
    os.makedirs(a.out_dir, exist_ok=True)

    db, desc = W.open_db(argparse.Namespace(local_db=a.local_db, host=None))
    print("Data source:", desc if a.local_db else "production Turso via LIBSQL_URL (address not printed)")
    cfg = yaml.safe_load((ROOT / "fire_engine" / "config" / "fire_config.yaml").read_text(encoding="utf-8"))
    universe = list(dict.fromkeys(s.upper() for s in cfg["stocks"]["universe"]))
    if a.symbols:
        universe = [s.strip().upper() for s in a.symbols.split(",") if s.strip()]
    sectors = load_sectors()
    print(f"Universe: {len(universe)} symbols from fire_config.yaml stocks.universe")

    panel, failed, liquid = {}, [], set()
    for sym in universe:
        try:
            df = load_symbol(db, sym, START)
        except Exception as exc:  # noqa: BLE001
            failed.append((sym, type(exc).__name__))
            continue
        if df is None or len(df) < MIN_BARS_REQUIRED:
            continue
        d = prep(df)
        panel[sym] = d
        if (d["turnover"] >= TURNOVER_MIN).any():
            liquid.add(sym)
    print(f"Loaded {len(panel)} symbols with >= {MIN_BARS_REQUIRED} bars; failed reads: {len(failed)}")
    if not panel:
        raise SystemExit("no symbol had enough bars; nothing to test")

    liquid_with_sector = sorted(s for s in liquid if s in sectors)
    print(f"Sector coverage: {len(liquid_with_sector)} of {len(liquid)} liquid symbols have a sector")

    long = pd.concat([pd.DataFrame({"date": d["trade_date"], "sector": sectors.get(sym), "q": d["q"]})
                      for sym, d in panel.items()], ignore_index=True)
    cnt = long.dropna(subset=["sector"]).groupby(["date", "sector"])["q"].sum().to_dict()

    events = []
    skipped = {"liquidity": 0, "upper_lock_entry": 0}
    total_hits = 0
    for sym, d in panel.items():
        bars = to_bars(d)
        n = len(bars)
        for t in signal_indices(d):
            total_hits += 1
            row = d.iloc[t]
            if row["turnover"] < TURNOVER_MIN:
                skipped["liquidity"] += 1
                continue
            e = t + 1
            eb = bars[e]
            if abs(eb["open"] - eb["high"]) < LOCK_TOL and abs(eb["open"] - eb["low"]) < LOCK_TOL \
                    and eb["open"] / bars[t]["close"] - 1 >= UPPER_LOCK_GAIN:
                skipped["upper_lock_entry"] += 1
                continue
            entry = eb["open"]
            sec = sectors.get(sym)
            others = (cnt.get((row["trade_date"], sec), 0) - int(row["q"])) if sec else 0
            surge = bool(row["rvol"] >= SURGE_RVOL and row["turnover"] >= SURGE_TURNOVER_MIN)
            wave = bool(sec and others >= WAVE_MIN_COUNT)
            ev = {"symbol": sym, "signal_date": row["trade_date"], "year": int(row["trade_date"][:4]),
                  "sector": sec or "", "turnover_t0": round(float(row["turnover"]), 0),
                  "rvol_t0": round(float(row["rvol"]), 3) if pd.notna(row["rvol"]) else None,
                  "wave_others": int(others) if sec else 0,
                  "surge": surge, "wave": wave,
                  "bucket": "TECH_CATALYST_SURGE" if surge else "TECH_SECTOR_WAVE" if wave else "TECH_ONLY"}
            for h in HORIZONS:
                j = t + h
                ev[f"net_{h}d"] = (bars[j]["close"] / entry - 1) * 100 - FRICTION_PCT if j < n else None
            ev_exit_i, ev_exit_px, reason = clean_exit(bars, e)
            ev["clean_net"] = (ev_exit_px / entry - 1) * 100 - FRICTION_PCT
            ev["clean_reason"] = reason
            ev["clean_hold"] = ev_exit_i - e
            ev["stop10"] = (any(bars[j]["low"] <= entry * (1 - STOP_PCT) for j in range(e, e + 10))
                            if e + 9 < n else None)
            events.append(ev)
    print(f"Scanner hits: {total_hits}; skipped liquidity {skipped['liquidity']}; "
          f"skipped upper-lock entry {skipped['upper_lock_entry']}; events {len(events)}")

    ev_cols = ["symbol", "signal_date", "year", "sector", "turnover_t0", "rvol_t0", "wave_others", "surge",
               "wave", "bucket", "net_10d", "net_20d", "net_40d", "clean_net", "clean_reason", "clean_hold", "stop10"]
    with open(os.path.join(a.out_dir, "sector_catalyst_events.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ev_cols, extrasaction="ignore")
        w.writeheader()
        for ev in sorted(events, key=lambda x: (x["signal_date"], x["symbol"])):
            w.writerow(ev)

    n_wave = sum(1 for x in events if x["wave"])
    n_surge = sum(1 for x in events if x["surge"])
    n_both = sum(1 for x in events if x["wave"] and x["surge"])
    overlap = {"events": len(events), "sector_wave_flag": n_wave, "catalyst_surge_flag": n_surge,
               "both_flags": n_both, "wave_only_after_priority": n_wave - n_both,
               "surge_only_after_priority": n_surge - n_both}

    lines = [
        "Sector / catalyst proxy backtest (OBV+MFI signals). PRICE/FLOW PROXIES, NOT NEWS CATALYSTS.",
        f"Universe {len(universe)} symbols; loaded {len(panel)}; failed reads {len(failed)}",
        f"Liquid symbols (any session turnover >= Rs 20M since {START}): {len(liquid)}; "
        f"with sector: {len(liquid_with_sector)}",
        f"Scanner hits {total_hits}; skipped liquidity {skipped['liquidity']}; "
        f"skipped upper-lock entry {skipped['upper_lock_entry']}; events {len(events)}",
        f"Overlap (flags before priority): {json.dumps(overlap)}",
        "Columns: n | win% (clean exit net>0) [Wilson 95%] | win% (+20d net>0) [CI] | "
        "swing% (+20d net >= +10%) [CI] | median/mean net +10d, +20d, +40d | clean exit median/mean | "
        "clean exits still open | stop-out within 10 sessions %",
        "",
    ]
    summary_rows = []
    for period, pred in PERIODS:
        lines.append(f"=== {period} ===")
        for bucket in BUCKETS:
            rows = [x for x in events if x["bucket"] == bucket and pred(x["year"])]
            s = summarise(rows)
            s["bucket"], s["period"] = bucket, period
            summary_rows.append(s)
            if not rows:
                lines.append(f"{bucket:20s} n=0")
                continue
            lines.append(
                f"{bucket:20s} n={s['n']:<5d} win_clean={fmt(s['win_clean'], 1)} {ci((s['win_clean'], s['win_clean_lo'], s['win_clean_hi']))}"
                f" | win20={ci(s.get('win_20d'))} | swing10_20d={ci((s.get('swing_pct'), s.get('swing_lo'), s.get('swing_hi')) if 'swing_pct' in s else None)}"
                f" | med {fmt(s.get('med_10d'))}/{fmt(s.get('med_20d'))}/{fmt(s.get('med_40d'))}"
                f" | mean {fmt(s.get('mean_10d'))}/{fmt(s.get('mean_20d'))}/{fmt(s.get('mean_40d'))}"
                f" | clean med {fmt(s['clean_median'])} mean {fmt(s['clean_mean'])}"
                f" | open {s['clean_open_at_end']} | stop10 {fmt(s['stop10_pct'], 1)}% (n={s['stop10_n']})")
        lines.append("")
    report = "\n".join(lines)
    with open(os.path.join(a.out_dir, "sector_catalyst_report.txt"), "w", encoding="utf-8") as f:
        f.write(report + "\n")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
