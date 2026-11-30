#!/usr/bin/env python3
"""spring_diag.py -- READ-ONLY PASL day-by-day diagnostic for the Spring Ignition scanner.

Reads PASL from daily_ohlc (one ordered SELECT, same read path as spring_backtest.py) and
writes <out-dir>/pasl_diagnostic.md: for each session 2026-09-25..2026-11-30, every
indicator value and True/False per condition (Stage 1 core gates, the five coil-score
components, Stage 2 recency/core/expansion gates). No thresholds are changed here; this
is a diagnostic only, not a fit to PASL.

Only SELECT/PRAGMA statements are issued (analysis/phase_d_ytd_audit.GuardDB refuses others).

  python analysis/spring_diag.py [--local-db PATH] [--out-dir DIR]
"""
import argparse
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "analysis"))

import spring_ignition_scanner as S  # noqa: E402
import watchlist_breakout_audit as A  # noqa: E402
import phase_d_ytd_audit as Y  # noqa: E402

SYMBOL = "PASL"
DIAG_START = pd.Timestamp("2026-09-25")
DIAG_END = pd.Timestamp("2026-11-30")


def tf(x):
    return "T" if bool(x) else "F"


def fmt(x, nd=3):
    try:
        return "nan" if pd.isna(x) else f"{float(x):.{nd}f}"
    except (TypeError, ValueError):
        return str(x)


def diag_table(ind: pd.DataFrame) -> pd.DataFrame:
    s1 = S.stage1_signal_bool(ind)
    comp1 = S.stage1_score_components(ind)
    gates2, se_ratio = S.stage2_core_gates(ind, s1)
    comp2 = S.stage2_expansion_components(ind, se_ratio)
    d = ind.copy()
    d["_s1"] = s1
    d["_score1"] = comp1.sum(axis=1)
    d["_c1a"] = S.stage1_core_gates(ind)[0][1]
    d["_c1b"] = S.stage1_core_gates(ind)[1][1]
    d["_recency"] = gates2[0][1]
    d["_kc2"] = gates2[1][1]
    d["_cloud"] = gates2[2][1]
    d["_volosc2"] = gates2[3][1]
    d["_liq"] = gates2[4][1]
    d["_se_ratio"] = se_ratio
    d["_score2"] = comp2.sum(axis=1)
    d["_s2"] = ind["stage2"] if "stage2" in ind else pd.NA
    for k, col in [("a", "a_senkou_floor"), ("b", "b_rvi_dip"), ("c", "c_volosc_dip"),
                   ("d", "d_mfi_strength"), ("e", "e_kst")]:
        d[f"_k{k}"] = comp1[col]
    d["_rvi_min5"] = ind["rvi10"].rolling(5).min()
    d["_volosc_min5"] = ind["vol_osc"].rolling(5).min()
    d["_mfi_max50"] = ind["mfi14"].rolling(50).max()
    d["_cloud_floor"] = pd.concat([ind["w_senkou_a"], ind["w_senkou_b"]], axis=1).min(axis=1)
    d["_kst_rising3"] = ((ind["kst"].diff() > 0) & (ind["kst"].diff().shift(1) > 0)
                         & (ind["kst"].diff().shift(2) > 0))
    mask = (d["date"] >= DIAG_START) & (d["date"] <= DIAG_END)
    return d[mask]


def render(d: pd.DataFrame, n_hist: int) -> str:
    lines = [f"# {SYMBOL} day-by-day diagnostic, {DIAG_START.date()}..{DIAG_END.date()}", "",
             f"Bars in history used for indicators: {n_hist}. Read-only; thresholds unchanged.", "",
             "Stage 1 core: 1a = stderr_pct<0.020 & ma_pinch_pct<0.035; 1b = OBV or PVT slope30>=0.",
             "Score (need >=3 of 5): a = Close>=0.95*min(W_Senkou); b = RVI5min<30; c = VolOsc5min<-20; "
             "d = MFI50max>=65; e = KST>0 or (KST>sig & rising3).",
             "Stage 2 gates: recency (S1 in prior 1..7); kc = Close>KC_Upper; cloud = Close>max(1D Senkou); "
             "volosc = VolOsc>25; liq = Close*Vol>=5M; expansion score (need >=1 of 2): RVI>55 or SE ratio>=2.0.",
             ""]
    lines += ["| date | close | stderr_pct | pinch_pct | 1a | obv_slope | pvt_slope | 1b | rvi10 | rvi_min5 | "
              "volosc | volosc_min5 | mfi14 | mfi_max50 | w_cloud_floor | kst | kst_sig | a | b | c | d | e | "
              "score1 | S1 | kc_upper | senkou_max | recency | kc | cloud | volosc>25 | liq | se_ratio | "
              "score2 | S2 |",
              "|" + "---|" * 35]
    for _, r in d.iterrows():
        lines.append("| " + " | ".join([
            str(pd.Timestamp(r["date"]).date()), fmt(r["close"], 2), fmt(r["stderr_pct"], 4),
            fmt(r["ma_pinch_pct"], 4), tf(r["_c1a"]), fmt(r["obv_slope30"], 1), fmt(r["pvt_slope30"], 1),
            tf(r["_c1b"]), fmt(r["rvi10"], 1), fmt(r["_rvi_min5"], 1), fmt(r["vol_osc"], 1),
            fmt(r["_volosc_min5"], 1), fmt(r["mfi14"], 1), fmt(r["_mfi_max50"], 1),
            fmt(r["_cloud_floor"], 2), fmt(r["kst"], 2), fmt(r["kst_signal"], 2),
            tf(r["_ka"]), tf(r["_kb"]), tf(r["_kc"]), tf(r["_kd"]), tf(r["_ke"]),
            str(int(r["_score1"])), tf(r["_s1"]), fmt(r["kc_upper"], 2),
            fmt(max(r["senkou_a"], r["senkou_b"]), 2), tf(r["_recency"]), tf(r["_kc2"]), tf(r["_cloud"]),
            tf(r["_volosc2"]), tf(r["_liq"]), fmt(r["_se_ratio"], 2), str(int(r["_score2"])),
            tf(r["stage2"])]) + " |")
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
    bars = S.load_symbol_bars(guard, SYMBOL)
    if bars.empty:
        msg = (f"# {SYMBOL} diagnostic\n\nNo rows for {SYMBOL} in daily_ohlc through the read path. "
               "Check symbol spelling/variants and the loader filters before re-running.\n")
        (out_dir / "pasl_diagnostic.md").write_text(msg)
        print(msg)
        return
    ind = S.label_stages(S.add_indicators(bars))
    d = diag_table(ind)
    md = render(d, len(bars))
    (out_dir / "pasl_diagnostic.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
