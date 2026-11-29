"""One-off READ-ONLY scan of recently added PSX stocks for TARGET_DATE (2026-11-27).

Runs the existing detectors by import only:
  * Bulkowski chart patterns (pattern_scanner.bulkowski_detector.scan_universe), CONFIRMED + FORMING
  * Wyckoff v1 stealth-accumulation detector (fire_engine.wyckoff_detector.WyckoffDetector)
  * OBV+MFI setup (backend.obv_mfi_scanner.scan_obv_mfi_setup)

Turso usage: SELECT only, one statement per chunk of 25 symbols, bars capped to the most
recent 400 per symbol and to trade_date <= TARGET_DATE. Nothing is written to Turso.
Phase D is NOT read or recomputed (already stored for 27 Nov).

Outputs (only): out/oneoff_new_stocks_0127.csv, out/oneoff_new_stocks_0127.txt
and out/oneoff_new_stocks_0127.pdf (reportlab, pinned to backend/requirements.txt)
"""
import argparse
import csv
import datetime as _dt
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

TARGET_DATE = "2026-11-27"
MAX_BARS = 400            # most recent bars per symbol (the minimum read)
CHUNK = 25                # symbols per SELECT
WYCKOFF_BARS = 90         # same window the Wyckoff batch uses (load_daily_df default)
FLOOR_CALENDAR_DAYS = 700 # index-range floor; 400 PSX sessions fit well inside ~700 calendar days
NML_FIRST_BAR_AFTER = "2025-01-01"
RUN_LABEL = "oneoff_new_stocks_0127"

NEW_SYMBOLS = [
    "DWSM", "HWQS", "ANSM", "MIRKS", "SKRS", "FRSM", "CHBL", "PASM", "GFIL", "ANL",
    "KTML", "TOWL", "ARUJ", "KML", "NCL", "NML", "CWHC", "RPL", "SPEL", "CEPB",
    "DLL", "PAKQATAR", "SHNI", "MFL", "BAPL", "DFSM", "RUBY", "CTM", "SSML", "GSPM",
    "SAIF", "ARCTM", "SITC", "HTL", "WAFI", "LSECL", "LSEFSL", "FDPL", "TPLL", "AGHA",
]

_FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|REPLACE|UPSERT|PRAGMA|VACUUM|ATTACH)\b", re.I)


# ---------------------------------------------------------------- pure helpers (unit-tested)

def assert_read_only(sql):
    s = sql.strip().upper()
    if not (s.startswith("SELECT") or s.startswith("WITH")) or _FORBIDDEN.search(sql):
        raise ValueError("refusing non-SELECT statement in read-only one-off scan")
    return sql


def chunks(items, size=CHUNK):
    items = list(items)
    for i in range(0, len(items), size):
        yield items[i:i + size]


def floor_date(target=TARGET_DATE, days=FLOOR_CALENDAR_DAYS):
    d = _dt.date.fromisoformat(target) - _dt.timedelta(days=days)
    return d.isoformat()


def chunk_query(n_symbols):
    """SQL text for one chunk. Bind order: *symbols, floor, TARGET_DATE, MAX_BARS."""
    ph = ",".join("?" * n_symbols)
    sql = (
        "SELECT symbol, trade_date, open, high, low, close, volume FROM ("
        " SELECT symbol, trade_date, open, high, low, close, volume,"
        " ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY trade_date DESC) AS rn"
        f" FROM daily_ohlc WHERE symbol IN ({ph}) AND trade_date >= ? AND trade_date <= ?"
        ") WHERE rn <= ? ORDER BY symbol, trade_date"
    )
    return assert_read_only(sql)


def chunk_params(symbols):
    return (*symbols, floor_date(), TARGET_DATE, MAX_BARS)


def keep_nml(first_bar_date):
    """NML is included only when its first stored bar is after NML_FIRST_BAR_AFTER."""
    return bool(first_bar_date) and str(first_bar_date)[:10] > NML_FIRST_BAR_AFTER


def select_symbols(universe, first_bar_lookup=None):
    """New symbols present in the universe, with the NML history rule applied.
    first_bar_lookup(symbol) -> first trade_date string (only called for NML)."""
    uni = {str(s).upper() for s in universe}
    out, skipped = [], []
    for s in NEW_SYMBOLS:
        if s not in uni:
            skipped.append((s, "not in universe"))
            continue
        if s == "NML":
            first = first_bar_lookup(s) if first_bar_lookup else None
            if not keep_nml(first):
                skipped.append((s, f"first bar {first} not after {NML_FIRST_BAR_AFTER}"))
                continue
        out.append(s)
    return out, skipped


def filter_to_target(rows, key="signal_date", target=TARGET_DATE):
    return [r for r in rows if str(r.get(key, ""))[:10] == target]


# ---------------------------------------------------------------- scans

def _frame(rows, index_as_date=False):
    import pandas as pd
    df = pd.DataFrame([{"trade_date": r["trade_date"], "open": r["open"], "high": r["high"],
                        "low": r["low"], "close": r["close"], "volume": r["volume"]} for r in rows])
    for col in ("open", "high", "low", "close", "volume"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["close", "high", "low", "volume"])
    if index_as_date:
        df["date"] = pd.to_datetime(df["trade_date"])
        df = df.set_index("date")
    return df


def bulkowski_hits(bars):
    from pattern_scanner.bulkowski_detector import scan_universe
    frames = {}
    for sym, rows in bars.items():
        d = _frame([r for r in rows if str(r["trade_date"])[:10] <= TARGET_DATE])
        d = d.rename(columns={"trade_date": "date"})
        if len(d):
            frames[sym] = d
    signals, _breadth = scan_universe(frames)
    return filter_to_target([dict(s) for s in signals]), len(frames)


def wyckoff_hits(bars, cfg):
    from fire_engine.wyckoff_detector import WyckoffDetector
    det = WyckoffDetector(cfg)
    out, errors = [], []
    for sym, rows in bars.items():
        rows = [r for r in rows if str(r["trade_date"])[:10] <= TARGET_DATE][-WYCKOFF_BARS:]
        if not rows or str(rows[-1]["trade_date"])[:10] != TARGET_DATE:
            continue
        try:
            df = _frame(rows, index_as_date=True)
            res = det.detect_stealth_accumulation(df, None)  # no 4h df: BB compression not computed
            if res.empty or str(res.index[-1])[:10] != TARGET_DATE:
                continue
            prep = det.prepare_for_db_and_ui(res, sym, TARGET_DATE)
            if prep.get("signal_type") not in (None, "NO_SIGNAL"):
                out.append(prep)
        except Exception as exc:  # per-symbol failure must not stop the scan
            errors.append(f"{sym}:{type(exc).__name__}")
    return out, errors


def obv_hits(bars):
    from backend.obv_mfi_scanner import scan_obv_mfi_setup
    out = []
    for sym, rows in bars.items():
        rows = [r for r in rows if str(r["trade_date"])[:10] <= TARGET_DATE]
        if not rows or str(rows[-1]["trade_date"])[:10] != TARGET_DATE:
            continue
        ok, det = scan_obv_mfi_setup(_frame(rows), return_details=True)
        if ok and det:
            row = {"symbol": sym}
            row.update(det)
            out.append(row)
    return out


# ---------------------------------------------------------------- output

def write_outputs(out_dir, wyck, bulk, obv, meta):
    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.join(out_dir, f"{RUN_LABEL}.csv")
    txt_path = os.path.join(out_dir, f"{RUN_LABEL}.txt")
    rows = []
    for b in bulk:
        rows.append({"scan": "bulkowski", "symbol": b.get("symbol"), "label": b.get("pattern"),
                     "state": b.get("state"), "signal_date": b.get("signal_date"),
                     "close": b.get("close"), "stop": b.get("suggested_stop"),
                     "detail": f"runway={b.get('clear_runway_pct')} {b.get('runway_flag')}"})
    for w in wyck:
        rows.append({"scan": "wyckoff_v1", "symbol": w.get("symbol"), "label": w.get("signal_type"),
                     "state": w.get("accumulation_score"), "signal_date": TARGET_DATE,
                     "close": w.get("close"), "stop": "",
                     "detail": "no 4h BB compression"})
    for o in obv:
        rows.append({"scan": "obv_mfi", "symbol": o.get("symbol"), "label": "OBV_MFI_SETUP",
                     "state": "", "signal_date": TARGET_DATE,
                     "close": o.get("close", ""), "stop": "", "detail": ""})
    fields = ["scan", "symbol", "label", "state", "signal_date", "close", "stop", "detail"]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    lines = [f"ONE-OFF NEW STOCKS SCAN  target={TARGET_DATE}  read-only (no Turso writes)",
             f"symbols used ({len(meta['symbols'])}): {' '.join(meta['symbols'])}",
             f"skipped: {meta['skipped'] or 'none'}",
             f"bars read: {meta['rows_read']} rows over {meta['symbols_with_bars']} symbols",
             ""]
    def section(title, items, fmt):
        lines.append(f"== {title} ({len(items)}) ==")
        for it in items:
            lines.append(fmt(it))
        if not items:
            lines.append("  (none)")
        lines.append("")
    section("Bulkowski CONFIRMED/FORMING", bulk,
            lambda b: f"  {b.get('symbol'):<10}{b.get('pattern'):<28}{b.get('state'):<11}"
                      f"close={b.get('close')}  stop={b.get('suggested_stop')}  "
                      f"runway={b.get('runway_flag')}")
    section("Wyckoff v1 (no 4h BB component)", wyck,
            lambda w: f"  {w.get('symbol'):<10}{str(w.get('signal_type')):<14}"
                      f"score={w.get('accumulation_score')}  close={w.get('close')}")
    section("OBV+MFI setup", obv, lambda o: f"  {o.get('symbol'):<10}close={o.get('close', '')}")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return csv_path, txt_path


def ensure_reportlab(version="5.0.1"):
    """Import reportlab; if absent (fire_engine/requirements.txt does not list it), install the
    same pinned version that backend/requirements.txt uses."""
    try:
        import reportlab  # noqa: F401
    except ImportError:
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", f"reportlab=={version}"])
    import reportlab  # noqa: F401,F811
    return reportlab


def write_pdf(out_dir, wyck, bulk, obv, meta):
    """Write out/oneoff_new_stocks_0127.pdf from the same result lists as the CSV/TXT."""
    ensure_reportlab()
    from xml.sax.saxutils import escape
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    os.makedirs(out_dir, exist_ok=True)
    pdf_path = os.path.join(out_dir, f"{RUN_LABEL}.pdf")
    styles = getSampleStyleSheet()
    cell = styles["BodyText"]
    cell.fontSize = 8
    cell.leading = 10

    def P(text, style="BodyText"):
        return Paragraph(escape(str(text)), styles[style])

    def table(header, rows):
        data = [[P(h, "Heading5") for h in header]]
        for r in rows:
            data.append([P("" if v is None else v) for v in r])
        t = Table(data, repeatRows=1, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8e8e8")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        return t

    def section(title, header, rows):
        story = [P(f"{title} ({len(rows)})", "Heading3")]
        if rows:
            story.append(table(header, rows))
        else:
            story.append(P("No hits"))
        story.append(Spacer(1, 10))
        return story

    skipped = ", ".join(meta["skipped"]) if meta["skipped"] else "none"
    story = [
        P(f"PSX one-time scan of new stocks \u2014 session {TARGET_DATE}", "Title"),
        P(f"Symbols used: {len(meta['symbols'])}. Skipped: {skipped}.", "BodyText"),
        Spacer(1, 12),
    ]
    story += section(
        "Chart Patterns (CONFIRMED and FORMING)",
        ["Symbol", "Pattern", "State", "Signal date"],
        [[b.get("symbol"), b.get("pattern"), b.get("state"), b.get("signal_date")] for b in bulk])
    story += section(
        "Wyckoff accumulation v1",
        ["Symbol", "Score", "Class", "Signal"],
        [[w.get("symbol"), w.get("accumulation_score"), w.get("signal_type"), TARGET_DATE]
         for w in wyck])
    story += section(
        "OBV+MFI setup",
        ["Symbol", "Close", "Label", "Signal date"],
        [[o.get("symbol"), o.get("close", ""), "OBV_MFI_SETUP", TARGET_DATE] for o in obv])
    story += [
        Spacer(1, 12),
        P("Wyckoff volume-compression component not evaluated (documented)"),
        P("Source: daily_ohlc up to 2026-11-27, read-only"),
    ]
    doc = SimpleDocTemplate(pdf_path, pagesize=A4, leftMargin=36, rightMargin=36,
                            topMargin=36, bottomMargin=36,
                            title=f"PSX one-time scan of new stocks {TARGET_DATE}")
    doc.build(story)
    return pdf_path


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out-dir", default="out")
    args = ap.parse_args(argv)

    import yaml
    from backend import turso_db

    if not turso_db.USING_TURSO:
        print("Turso credentials not set (LIBSQL_URL / LIBSQL_AUTH_TOKEN); refusing to run on a local file.")
        return 2
    conn = turso_db.get_connection()
    if getattr(turso_db, "_on_local_fallback", False):
        print("Turso connection failed; refusing to run against the local fallback file.")
        return 3

    with open(os.path.join(ROOT, "fire_engine", "config", "fire_config.yaml"), encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    universe = cfg["stocks"]["universe"]

    def first_bar(sym):
        assert_read_only("SELECT MIN(trade_date) AS first_date FROM daily_ohlc WHERE symbol = ?")
        r = conn.execute("SELECT MIN(trade_date) AS first_date FROM daily_ohlc WHERE symbol = ?",
                         (sym,)).fetchone()
        return r["first_date"] if r else None

    symbols, skipped = select_symbols(universe, first_bar)
    print(f"symbols used ({len(symbols)}): {' '.join(symbols)}")
    for s, why in skipped:
        print(f"skipped {s}: {why}")

    bars, rows_read = {}, 0
    for part in chunks(symbols, CHUNK):
        sql = chunk_query(len(part))
        for r in conn.execute(sql, chunk_params(part)).fetchall():
            bars.setdefault(str(r["symbol"]).upper(), []).append(dict(r))
            rows_read += 1

    bulk, n_frames = bulkowski_hits(bars)
    wyck, wyck_errors = wyckoff_hits(bars, cfg)
    obv = obv_hits(bars)

    usage = turso_db.usage_report()
    written = int(usage.get("rows_written", 0))
    read = int(usage.get("rows_read", rows_read))
    print(f"[turso usage] {RUN_LABEL}: {usage.get('calls', 0)} statements, "
          f"{read:,} rows read, {written:,} rows written")
    if written:
        print("ABORT: unexpected Turso writes reported")
        return 4

    meta = {"symbols": symbols, "skipped": [f"{s} ({w})" for s, w in skipped],
            "rows_read": rows_read, "symbols_with_bars": len(bars)}
    csv_path, txt_path = write_outputs(args.out_dir, wyck, bulk, obv, meta)
    print(f"bulkowski hits {len(bulk)} | wyckoff v1 hits {len(wyck)} | obv_mfi hits {len(obv)}")
    if wyck_errors:
        print(f"wyckoff per-symbol errors: {wyck_errors}")
    print(f"wrote {csv_path}")
    print(f"wrote {txt_path}")
    pdf_path = write_pdf(args.out_dir, wyck, bulk, obv, meta)
    print(f"wrote {pdf_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
