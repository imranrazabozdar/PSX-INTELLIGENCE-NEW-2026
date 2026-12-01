#!/usr/bin/env python3
"""scanner_signals.py -- replay the repo's automated scanners over daily history, point-in-time.

Reads a daily price CSV (symbol,date,open,high,low,close,volume) and an index CSV, runs the repo's own
detector code for every scanner shown in the daily report, and writes every historical signal as

    scanner, side (BULL/BEAR), symbol, date (signal bar date), detail

POINT-IN-TIME: a signal dated D uses only bars with date <= D. Each scanner either (a) calls a detector that is
causal per bar by construction (full-history pass, signal read at bar t), or (b) replays the detector on the
bars up to t (trailing window), exactly as the repo's own run_*_backtest.py / run_phase_d_tracker.py replays do.
The per-scanner notes in SCANNER_NOTES (printed at the end of a run) say which and list known deviations from
the live scanner.

Read-only: no database, no network, nothing written except --out.  Run:
    python3 analysis/scanner_signals.py --prices P.csv --indices I.csv --out OUT.csv [--only a,b] [--symbols X,Y]
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
import time
import traceback
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT), str(ROOT / "backend")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

FAR_FUTURE = "2100-01-01"   # as_of for patterns_engine.normalize_daily_ohlc: keep every historical candle

FAMILIES = ["bulkowski", "wyckoff1", "wyckoff2", "vol_expansion", "engulfing", "obv_mfi", "phase_d",
            "macd_ema", "three_line_strike", "engulfing_star", "stars", "level_breakout", "gp_evolved"]

SCANNER_NOTES = {
    "bulkowski": "pattern_scanner.bulkowski_detector.scan_symbol; one pass over full history, CONFIRMED events only "
                 "(detector reads bars <= t at each t; FORMING snapshots are last-bar only so skipped).",
    "wyckoff1": "fire_engine.wyckoff_detector.WyckoffDetector.detect_stealth_accumulation (rolling/ewm, causal). "
                "No 4h history -> BB-compression component is 0 in the strict variant (max score 80, EXTREME "
                "unreachable); '(daily-BB proxy)' rows feed the daily bars as df_4h as an approximation.",
    "wyckoff2": "backend.wyckoff2_research.compute()/classify() (per-bar causal, KSE 100 as market). Thresholds = "
                "train-period (first 60% of dates) 70th pct of pooled components, as run_wyckoff2_backtest.py; "
                "signals dated inside the train period use thresholds that saw later train data (marked).",
    "vol_expansion": "backend.volatility_engine compute_frame+classify_series+scores_at (causal, same code as live "
                     "and run_volatility_backtest.py). Report filter: score>=40, liquidity Moderate+, "
                     "'Confirmed breakout/breakdown'. One signal per break instance (first qualifying day).",
    "engulfing": "backend.patterns_engine helpers (_classify_geometry[_bearish], _prior_downtrend/_prior_uptrend, "
                 "_data_quality_flags, _avg_volume_20, _swing_high_20) over every consecutive pair "
                 "(same pattern as run_bullish_engulfing_backtest.py / run_bearish_backtest.py).",
    "obv_mfi": "backend.obv_mfi_scanner add_indicators + the vectorised per-bar rule of "
               "run_obv_mfi_backtest.signals_for (copied: that module imports the DB layer). First day per Day 0.",
    "phase_d": "fire_engine.phase_d_detector.evaluate on trailing 90-bar windows (as run_phase_d_tracker replay) + "
               "phase_d_badges.compute_badges on <=400 bars for the setup grade; first day per (type, ignition) "
               "where grade is A+ PRIME or STANDARD. Cheap volume pre-filter skips days that cannot signal.",
    "macd_ema": "backend.macd_ema_detector.build_features (full history, causal EMA/rolling); bars >= MIN_BARS_REQUIRED.",
    "three_line_strike": "backend.patterns_engine _classify_geometry_tls/_prior_uptrend_tls/_avg_volume_20 over every "
                         "4-candle window (as run_three_line_strike_backtest.py); VALID (volume-confirmed) only.",
    "engulfing_star": "backend.engulfing_star_detector._evaluate_at at every bar.",
    "stars": "backend.morning_star_detector.MorningStarDetector.detect_patterns / detect_evening_star "
             "(vectorised; Day-1 anchored shifts, signal date = Day 3).",
    "level_breakout": "backend.level_breakout_detector._evaluate_at over full-history pivots (as "
                      "run_level_breakout_backtest.py), then each hit re-verified on pivots recomputed from "
                      "bars <= t only (drops hits that depended on later pivot-alternation).",
    "gp_evolved": "SKIPPED: needs trained per-symbol DEAP/dill models stored in the analysis_cache DB table "
                  "(gp_evolved_model_<SYM>, gp_evolved_ranking) -- not in the repo and no DB access allowed.",
}

# ---------------------------------------------------------------------------------------------- globals (fork)
PRICES: dict = {}          # symbol -> DataFrame(date:str, open, high, low, close, volume)
KSE: pd.Series | None = None
VOL_MARKET = None
VOL_SECTOR: dict = {}
ONLY: set = set()
WY_PROXY = True


def R(scanner, side, symbol, date, detail=""):
    return {"scanner": scanner, "side": side, "symbol": symbol, "date": str(date)[:10], "detail": detail}


def _ohlc_frame(df):
    d = df.copy()
    d["dt"] = pd.to_datetime(d["date"])
    return d.set_index("dt")[["open", "high", "low", "close", "volume"]]


# ---------------------------------------------------------------------------------------------- scanners
def sc_bulkowski(sym, df):
    from pattern_scanner import bulkowski_detector as B
    out = []
    for s in B.scan_symbol(sym, df):
        if s["state"] != B.CONFIRMED:
            continue
        out.append(R(f"Bulkowski {s['pattern']}", "BULL", sym, s["signal_date"],
                     f"rvol={s['rvol']} runway={s['runway_flag']} stop={s['suggested_stop']}"))
    return out


_RANK = {"NO_SIGNAL": 0, "WATCH": 1, "READY": 2, "EXTREME": 3}


def _wy1_rows(sym, d, df_4h, label_suffix):
    from fire_engine.wyckoff_detector import WyckoffDetector
    res = WyckoffDetector().detect_stealth_accumulation(d, df_4h)
    sig = res["signal_type"].map(_RANK).fillna(0).to_numpy()
    score = res["accumulation_score"].to_numpy()
    out = []
    prev = 0
    for t in range(len(res)):
        cur = sig[t]
        if cur >= 2 and cur > prev:
            name = "READY" if cur == 2 else "EXTREME"
            r = res.iloc[t]
            comp = "".join(k for k, v in (("B", r["bb_compression"]), ("D", r["dry_supply_flag"]),
                                          ("A", r["absorption_active"]), ("O", r["obv_divergence"])) if bool(v))
            out.append(R(f"Wyckoff 1.0 {name}{label_suffix}", "BULL", sym, res.index[t].strftime("%Y-%m-%d"),
                         f"score={int(score[t])} comps={comp}"))
        prev = cur
    return out


def sc_wyckoff1(sym, df):
    d = _ohlc_frame(df)
    out = _wy1_rows(sym, d, None, "")
    if WY_PROXY:
        out += _wy1_rows(sym, d, d, " (daily-BB proxy)")
    return out


def sc_vol_expansion(sym, df):
    import volatility_engine as ve
    import obv_mfi_scanner as om
    cfg = ve.DEFAULT_CONFIG
    d = ve.compute_frame(df, cfg, VOL_MARKET, VOL_SECTOR.get(sym))
    if len(d) < 60:
        return []
    cl = ve.classify_series(d, cfg)
    det = cl["stage_detail"].to_numpy()
    since = cl["bars_since_break"].to_numpy()
    tv = d["TV20"].to_numpy()
    out, seen = [], set()
    for t in np.flatnonzero((det == "Confirmed breakout") | (det == "Confirmed breakdown")):
        bull = det[t] == "Confirmed breakout"
        liq = ve.liquidity_class(None if np.isnan(tv[t]) else float(tv[t]), cfg)
        if liq not in ("Highly Liquid", "Liquid", "Moderate Liquidity"):
            continue
        sc = ve.scores_at(d, cl, int(t), cfg)
        score = sc["bull_score"] if bull else sc["bear_score"]
        if not ((score or 0) >= 40):
            continue
        key = (bull, int(t) - int(since[t]))
        if key in seen:
            continue
        seen.add(key)
        name = "Bullish Expansion Confirmed Breakout" if bull else "Bearish Expansion Confirmed Breakdown"
        out.append(R(name, "BULL" if bull else "BEAR", sym, d["Date"].iloc[t].strftime("%Y-%m-%d"),
                     f"score={score} exp={sc['bull_expansion_score' if bull else 'bear_expansion_score']} "
                     f"lvl={cl['break_level'].iloc[t]:.2f} rv={cl['break_rv'].iloc[t]:.2f} {liq}"))
    return out


def sc_engulfing(sym, df):
    import patterns_engine as pe
    rows = df.to_dict("records")
    candles = pe.normalize_daily_ohlc(rows, date_key="date", as_of=FAR_FUTURE)
    if len(candles) < 30:
        return []
    raw = pe._raw_dedup_by_date(rows, "date")
    out = []
    for idx1 in range(len(candles) - 1):
        idx2 = idx1 + 1
        c1, c2 = candles[idx1], candles[idx2]
        if pe._classify_geometry(c1, c2) is not None and pe._prior_downtrend(candles, idx1):
            reliable, _ = pe._data_quality_flags(candles, idx1, idx2, raw)
            if reliable is not False:
                out.append(R("Bullish Engulfing BUY", "BULL", sym, c2["date"].isoformat(), "VALID_BULLISH_ENGULFING"))
        if pe._classify_geometry_bearish(c1, c2) is not None and pe._prior_uptrend(candles, idx1):
            avg20 = pe._avg_volume_20(candles, raw, idx2)
            v2 = raw.get(c2["date"], {}).get("volume")
            vol_ok = avg20 is not None and v2 is not None and float(v2) >= pe.VOLUME_MIN_RATIO_DAY2 * avg20
            sh = pe._swing_high_20(candles, idx1)
            near = bool(sh and c1["high"] >= sh * (1 - pe.NEAR_RESISTANCE_MAX_PCT / 100.0))
            if vol_ok and near:
                out.append(R("Bearish Engulfing SHORT", "BEAR", sym, c2["date"].isoformat(), "VALID_BEARISH_ENGULFING"))
    return out


def sc_obv_mfi(sym, df):
    import obv_mfi_scanner as om
    d = om.add_indicators(om._normalise(df))
    if len(d) < om.MIN_BARS_REQUIRED:
        return []
    C, V, O, M, A, S = (d[c].to_numpy(float) for c in ("Close", "Volume", "OBV", "MFI", "ATR", "SMA20"))
    day0 = ((d["Close"] > d["PrevHighClose20"]) & (d["Volume"] > 3 * d["PrevVolSMA20"])
            & (d["OBV"] > d["PrevOBVHigh20"]) & (d["MFI"] > 80)).to_numpy()
    cv = np.concatenate([[0.0], np.cumsum(V)])
    d0_idx = np.flatnonzero(day0)
    dates = d["Date"].dt.strftime("%Y-%m-%d").to_numpy()
    out, used = [], set()
    for t in range(om.MIN_BARS_REQUIRED - 1, len(d)):
        cands = d0_idx[(d0_idx <= t - om.LOOKBACK_MIN) & (d0_idx >= t - om.LOOKBACK_MAX)][::-1]
        for i0 in cands:
            drop = (C[i0] - C[t]) / C[i0]
            avg_after = (cv[t + 1] - cv[i0 + 1]) / (t - i0)
            if (0.04 <= drop <= 0.30 and C[t] > S[t] and avg_after < 0.40 * V[i0]
                    and M[t] < 55 and O[t] >= O[i0] - 0.10 * abs(O[i0]) and A[t] < A[i0]):
                if int(i0) not in used:
                    used.add(int(i0))
                    out.append(R("OBV+MFI BUY", "BULL", sym, dates[t],
                                 f"day0={dates[i0]} pullback={drop * 100:.1f}% mfi={M[t]:.0f}"))
                break
    return out


def sc_phase_d(sym, df):
    from fire_engine import phase_d_detector as D
    from fire_engine import phase_d_badges as PB
    bars = D.as_bars(df.to_dict("records"))
    n = len(bars)
    if n < D.RULES["min_bars"]:
        return []
    v = np.array([b["volume"] for b in bars], float)
    sma = pd.Series(v).shift(1).rolling(20).mean().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        rvol = v / sma
    ok25 = np.nan_to_num(rvol, nan=0.0) >= 2.4
    ok4 = np.nan_to_num(rvol, nan=0.0) >= 3.9
    cs = np.concatenate([[0], np.cumsum(ok4)])
    out, done = [], set()
    for t in range(D.RULES["min_bars"] - 1, n):
        lo, hi = max(0, t - 12), t - 2           # ignition candidates t-12 .. t-3
        if not (ok25[t] or (hi > lo and cs[hi] - cs[lo] > 0)):
            continue
        r = D.evaluate(bars[max(0, t + 1 - D.RULES["bars"]):t + 1])
        if not r:
            continue
        key = (r["signal_type"], r["ignition_date"])
        if key in done:
            continue
        g = PB.compute_badges(bars[max(0, t + 1 - PB.BARS):t + 1], r["ignition_date"], r["date"])["setup_grade"]
        if g in (PB.GRADE_PRIME, PB.GRADE_STANDARD):
            done.add(key)
            out.append(R(f"Phase D {g}", "BULL", sym, r["date"],
                         f"{r['signal_type']} ign={r['ignition_date']} rvol={(r['rvol'] or 0):.1f} "
                         f"ceil={r['base_or_shelf_high']:.2f}"))
    return out


def sc_macd_ema(sym, df):
    import macd_ema_detector as M
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"])
    d = d.sort_values("date").reset_index(drop=True)
    if len(d) < M.MIN_BARS_REQUIRED:
        return []
    f = M.build_features(d)
    out = []
    ps = f["pre_signal"].to_numpy()
    for i in np.flatnonzero(ps != 0):
        if i < M.MIN_BARS_REQUIRED - 1:
            continue
        bull = ps[i] == 1
        out.append(R("MACD+EMA200 Bullish BUY" if bull else "MACD+EMA200 Bearish SHORT", "BULL" if bull else "BEAR",
                     sym, f["date"].iloc[i].strftime("%Y-%m-%d"), ""))
    return out


def sc_three_line_strike(sym, df):
    import patterns_engine as pe
    rows = df.to_dict("records")
    candles = pe.normalize_daily_ohlc(rows, date_key="date", as_of=FAR_FUTURE)
    if len(candles) < 30:
        return []
    raw = pe._raw_dedup_by_date(rows, "date")
    out = []
    for idx1 in range(len(candles) - 3):
        idx4 = idx1 + 3
        c1, c2, c3, c4 = candles[idx1], candles[idx1 + 1], candles[idx1 + 2], candles[idx4]
        if not pe._classify_geometry_tls(c1, c2, c3, c4) or not pe._prior_uptrend_tls(candles, idx1):
            continue
        avg20 = pe._avg_volume_20(candles, raw, idx4)
        v4 = raw.get(c4["date"], {}).get("volume")
        if avg20 is not None and v4 is not None and float(v4) >= pe.VOLUME_MIN_RATIO_TLS * avg20:
            out.append(R("Bullish Three-Line Strike", "BULL", sym, c4["date"].isoformat(),
                         f"vol={float(v4) / avg20:.1f}x"))
    return out


def sc_engulfing_star(sym, df):
    import engulfing_star_detector as E
    import patterns_engine as pe
    candles = pe.normalize_daily_ohlc(df.to_dict("records"), date_key="date", as_of=FAR_FUTURE)
    out = []
    for i in range(1, len(candles)):
        dr = E._evaluate_at(candles, i)
        if dr:
            out.append(R("Engulfing+Star Reversal " + ("Bullish" if dr == "BULL" else "Bearish"), dr, sym,
                         candles[i]["date"].isoformat(), ""))
    return out


def sc_stars(sym, df):
    from morning_star_detector import MorningStarDetector
    det = MorningStarDetector()
    out = []
    try:
        m = det.detect_patterns(df, date_col="date")
        for _, r in m.iterrows():
            out.append(R("Morning Star", "BULL", sym, pd.Timestamp(r["date"]).strftime("%Y-%m-%d"),
                         f"{r['strength_rating']} pen={r['day3_penetration_pct']}% vol={r['volume_ratio_day3']}x"))
        e = det.detect_evening_star(df, date_col="date")
        for _, r in e.iterrows():
            out.append(R("Evening Star", "BEAR", sym, pd.Timestamp(r["date"]).strftime("%Y-%m-%d"),
                         f"{r['strength_rating']} pen={r['day3_penetration_pct']}% vol={r['volume_ratio_day3']}x"))
    except Exception:
        raise
    return out


def sc_level_breakout(sym, df):
    import level_breakout_detector as L
    from pivots import find_pivots
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"])
    d = d.sort_values("date").reset_index(drop=True)
    if len(d) < L.MIN_BARS_REQUIRED:
        return []
    d["atr14"] = L._atr14(d)
    pivots = find_pivots(d, k=L.PIVOT_K)
    out = []
    for i in range(L.MIN_BARS_REQUIRED, len(d)):
        ex = L._evaluate_at(d, pivots, i)
        if ex is None:
            continue
        dt = d.iloc[:i + 1].copy()                    # strict PIT re-check: pivots from bars <= i only
        ex2 = L._evaluate_at(dt, find_pivots(dt, k=L.PIVOT_K), i)
        if ex2 is None or ex2["levelbreak"] != ex["levelbreak"]:
            continue
        bull = ex2["levelbreak"] == 2
        out.append(R("Level Break Out Resistance" if bull else "Level Break Out Support Breakdown",
                     "BULL" if bull else "BEAR", sym, d["date"].iloc[i].strftime("%Y-%m-%d"),
                     f"level={ex2['level_price']}"))
    return out


SYMBOL_SCANNERS = {
    "bulkowski": sc_bulkowski, "wyckoff1": sc_wyckoff1, "vol_expansion": sc_vol_expansion,
    "engulfing": sc_engulfing, "obv_mfi": sc_obv_mfi, "phase_d": sc_phase_d, "macd_ema": sc_macd_ema,
    "three_line_strike": sc_three_line_strike, "engulfing_star": sc_engulfing_star, "stars": sc_stars,
    "level_breakout": sc_level_breakout,
}


def _worker(sym):
    df = PRICES[sym]
    rows, errs, secs = [], [], defaultdict(float)
    for fam, fn in SYMBOL_SCANNERS.items():
        if fam not in ONLY:
            continue
        t0 = time.time()
        try:
            rows += fn(sym, df)
        except Exception as e:                                   # one failing scanner never kills the run
            errs.append((fam, sym, f"{type(e).__name__}: {e}", traceback.format_exc(limit=3)))
        secs[fam] += time.time() - t0
    return sym, rows, errs, dict(secs)


def _w2_worker(sym):
    import wyckoff2_research as w2
    t0 = time.time()
    try:
        f = w2.compute(PRICES[sym], KSE)
        return sym, f, None, time.time() - t0
    except Exception as e:
        return sym, None, f"{type(e).__name__}: {e}", time.time() - t0


# ---------------------------------------------------------------------------------------------- data
def load_data(prices_path, indices_path, symbols):
    p = pd.read_csv(prices_path, dtype={"symbol": str, "date": str})
    p["symbol"] = p["symbol"].str.strip()
    p["date"] = p["date"].str[:10]
    for c in ("open", "high", "low", "close", "volume"):
        p[c] = pd.to_numeric(p[c], errors="coerce")
    p = p.dropna(subset=["open", "high", "low", "close", "volume"])
    p = p[(p["close"] > 0) & (p["open"] > 0) & (p["high"] >= p["low"])]
    out = {}
    for s, g in p.groupby("symbol"):
        if symbols and s not in symbols:
            continue
        g = g.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)
        if len(g) >= 40:
            out[s] = g[["date", "open", "high", "low", "close", "volume"]]
    ix = pd.read_csv(indices_path, dtype={"symbol": str, "date": str})
    ix["symbol"] = ix["symbol"].str.strip()
    k = ix[ix["symbol"] == "KSE 100"].copy()
    k["date"] = pd.to_datetime(k["date"].str[:10])
    kse = k.drop_duplicates("date").set_index("date").sort_index()["close"].astype(float)
    return out, kse


def load_sectors():
    """sector per symbol from the repo's cached PSX symbol directory (local file, no network)."""
    try:
        with open(ROOT / "backend" / "symbol_names.json", encoding="utf-8") as f:
            m = json.load(f)["map"]
        return {k.upper(): (v or {}).get("sector") for k, v in m.items()}
    except Exception:
        return {}


# ---------------------------------------------------------------------------------------------- main
def main():
    global PRICES, KSE, VOL_MARKET, VOL_SECTOR, ONLY, WY_PROXY
    ap = argparse.ArgumentParser()
    ap.add_argument("--prices", required=True)
    ap.add_argument("--indices", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="", help="comma list of scanner families: " + ",".join(FAMILIES))
    ap.add_argument("--symbols", default="")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2)))
    ap.add_argument("--no-wy-proxy", action="store_true", help="omit the '(daily-BB proxy)' Wyckoff 1.0 variant")
    a = ap.parse_args()
    T0 = time.time()
    ONLY = set(x.strip() for x in a.only.split(",") if x.strip()) or set(FAMILIES)
    bad = ONLY - set(FAMILIES)
    if bad:
        sys.exit(f"unknown scanner(s): {sorted(bad)}; choose from {FAMILIES}")
    WY_PROXY = not a.no_wy_proxy
    syms = set(x.strip() for x in a.symbols.split(",") if x.strip())
    PRICES, KSE = load_data(a.prices, a.indices, syms)
    print(f"loaded {len(PRICES)} symbols, KSE 100 bars={len(KSE)}, scanners={sorted(ONLY)}", flush=True)

    skipped, errors, secs = {}, [], defaultdict(float)
    if "gp_evolved" in ONLY:
        skipped["gp_evolved"] = SCANNER_NOTES["gp_evolved"]

    if "vol_expansion" in ONLY:
        import volatility_engine as ve
        import obv_mfi_scanner as om
        frames = {s: om._normalise(df) for s, df in PRICES.items() if len(df) >= 60}
        sectors = {s: v for s, v in load_sectors().items() if s in frames}
        try:
            VOL_MARKET, VOL_SECTOR, _ = ve.build_indices(frames, sectors, KSE if len(KSE) > 100 else None)
        except Exception as e:
            errors.append(("vol_expansion", "-", f"build_indices failed: {e}", ""))
            VOL_MARKET, VOL_SECTOR = (KSE if len(KSE) > 100 else None), {}

    ctx = mp.get_context("fork")
    rows = []
    todo = sorted(PRICES)
    if ONLY & set(SYMBOL_SCANNERS):
        with ctx.Pool(a.workers) as pool:
            for k, (sym, r, errs, sc) in enumerate(pool.imap_unordered(_worker, todo, chunksize=2), 1):
                rows += r
                errors += errs
                for f, v in sc.items():
                    secs[f] += v
                if k % 25 == 0 or k == len(todo):
                    print(f"  per-symbol scanners: {k}/{len(todo)} symbols, {len(rows)} signals, "
                          f"{time.time() - T0:.0f}s", flush=True)

    if "wyckoff2" in ONLY:
        import wyckoff2_research as w2
        frames2 = {}
        t0 = time.time()
        with ctx.Pool(a.workers) as pool:
            for sym, f, err, dt in pool.imap_unordered(_w2_worker, todo, chunksize=2):
                secs["wyckoff2"] += dt
                if err:
                    errors.append(("wyckoff2", sym, err, ""))
                elif f is not None:
                    frames2[sym] = f
        try:
            all_dates = sorted({x for f in frames2.values() for x in f.index[60:]})
            d0, d1 = all_dates[0], all_dates[-1]
            c_tr = d0 + (d1 - d0) * 0.6
            pool_df = pd.concat([f.loc[f.index <= c_tr, ["abs_q", "obv_q", "struct_q", "rs_q"]]
                                 for f in frames2.values()])
            th = {k: round(float(pool_df[c].dropna().quantile(0.70)), 1)
                  for k, c in (("abs", "abs_q"), ("obv", "obv_q"), ("struct", "struct_q"), ("rs", "rs_q"))}
            print(f"  wyckoff2 thresholds (train p70, train end {c_tr.date()}): {th}", flush=True)
            bull_cls = ("STRONG ACCUMULATION", "ADVANCED ACCUMULATION", "POTENTIAL BREAKOUT")
            for sym, f in frames2.items():
                w2.classify(f, th)
                cls = f["enh_class"].to_numpy()
                for t in range(1, len(f)):
                    c = cls[t]
                    if c == cls[t - 1] or (c not in bull_cls and c != "FAILED ACCUMULATION"):
                        continue
                    ts = f.index[t]
                    note = " [train-period date: thresholds used later data]" if ts <= c_tr else ""
                    bull = c != "FAILED ACCUMULATION"
                    rows.append(R(f"Wyckoff 2.0 {c}", "BULL" if bull else "BEAR", sym, ts.strftime("%Y-%m-%d"),
                                  f"conf={int(f['confirming'].iloc[t])} A={f['abs_q'].iloc[t]:.0f} "
                                  f"O={f['obv_q'].iloc[t]:.0f} S={f['struct_q'].iloc[t]:.0f} "
                                  f"R={f['rs_q'].iloc[t]:.0f}{note}"))
        except Exception as e:
            errors.append(("wyckoff2", "-", f"classify/emit failed: {type(e).__name__}: {e}", traceback.format_exc(limit=3)))

    out = pd.DataFrame(rows, columns=["scanner", "side", "symbol", "date", "detail"])
    out = out.drop_duplicates(["scanner", "symbol", "date"]).sort_values(["date", "scanner", "symbol"])
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(a.out, index=False)

    print("\n=== signals per scanner ===")
    if len(out):
        g = out.groupby(["scanner", "side"]).agg(n=("symbol", "size"), symbols=("symbol", "nunique"),
                                                 first=("date", "min"), last=("date", "max"))
        print(g.to_string())
    print("\n=== runtime seconds (summed over workers) ===")
    for f, v in sorted(secs.items(), key=lambda x: -x[1]):
        print(f"  {f:18s} {v:8.0f}")
    if skipped:
        print("\n=== skipped scanners ===")
        for k, v in skipped.items():
            print(f"  {k}: {v}")
    if errors:
        print(f"\n=== errors ({len(errors)}) ===")
        cnt = defaultdict(list)
        for fam, sym, msg, _ in errors:
            cnt[(fam, msg)].append(sym)
        for (fam, msg), s in cnt.items():
            print(f"  {fam}: {msg}  [{len(s)} symbols, e.g. {s[:5]}]")
    print(f"\nwrote {len(out)} signals to {a.out} in {time.time() - T0:.0f}s")


if __name__ == "__main__":
    main()
