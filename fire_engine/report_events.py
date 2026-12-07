"""report_events.py -- the daily report's "Events (+/-10d)" column. Display only; never changes a scanner.

For every symbol shown in the report it lists:
  * board meetings (results / dividends) held in the last 10 days or announced for a future date, and
    ex-dates inside that window -- from the SCS board-meeting calendar the report already uses;
  * other company announcements (material information, notices, ...) published in the last 10 days, from the
    facts-only `source_items` rows the Investify ingester stores (docs/SOURCE_PERMISSION_LOG.md, PILOT-2026-11-09-04).
    That table is only as fresh as the ingester's last run; missing table -> silently skipped.

Never raises: any failure leaves the cell as 'n/a' (calendar unavailable) or '-' (nothing found).
"""
import json
import time
from datetime import date, datetime, timedelta

WINDOW = 10
NONE = "-"
NA = "n/a"
NOTE = ("Events (+/-10d): board meetings / results held in the last 10 days or announced ahead (SCS calendar), "
        "ex-dates in that window, and company announcements filed in the last 10 days (stored announcement feed). "
        "'-' = none found; 'n/a' = calendar unavailable. Check the PSX announcement itself before acting.")


def _d(x):
    s = str(x or "")[:10]
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


def _md(d):
    return d.strftime("%d %b")


def meeting_events(meetings, session):
    """Board-meeting / ex-date items for one symbol. meetings: list of dicts (scs_announcements columns) or None."""
    if meetings is None:
        return None
    lo, out = session - timedelta(days=WINDOW), []
    for m in meetings:
        md, ex = _d(m.get("meeting_date")), _d(m.get("ex_date"))
        per = str(m.get("period") or "").strip()
        tag = f"BM {per}".strip()
        if md and md > session:
            out.append((md, f"{tag} {_md(md)} (upcoming)"))
        elif md and md >= lo:
            out.append((md, f"{tag} {_md(md)}"))
        if ex and ex >= lo:
            out.append((ex, f"ex-date {_md(ex)}" + (" (upcoming)" if ex > session else "")))
    return out


def announcement_events(rows, session):
    """Stored announcement rows (event_date, title, source_metadata_json) for one symbol in the last 10 days."""
    lo, out = session - timedelta(days=WINDOW), []
    for r in rows or []:
        d = _d(r.get("event_date"))
        if not d or d < lo or d > session + timedelta(days=1):
            continue
        cat = ""
        try:
            cat = json.loads(r.get("source_metadata_json") or "{}").get("category") or ""
        except ValueError:
            pass
        title = str(r.get("title") or "").strip()
        label = cat or title[:40]
        if label:
            out.append((d, f"{label} {_md(d)}"))
    return out


def cell(meeting_items, ann_items):
    if meeting_items is None and not ann_items:
        return NA
    items = sorted(set((meeting_items or []) + (ann_items or [])), key=lambda x: x[0], reverse=True)
    seen, txt = set(), []
    for _, t in items:
        if t not in seen:
            seen.add(t)
            txt.append(t)
    return "; ".join(txt[:3]) + (f" (+{len(txt) - 3})" if len(txt) > 3 else "") if txt else NONE


def stored_announcements(conn, session):
    """{TICKER: [rows]} from source_items for the window; {} if the table is missing or the read fails."""
    try:
        lo = (session - timedelta(days=WINDOW)).isoformat()
        cur = conn.execute("SELECT event_date, title, source_metadata_json FROM source_items "
                           "WHERE document_type='announcement' AND event_date >= ?", (lo,))
        out = {}
        for r in cur.fetchall():
            r = dict(r) if not isinstance(r, dict) else r
            try:
                t = (json.loads(r.get("source_metadata_json") or "{}").get("ticker") or "").upper()
            except ValueError:
                t = ""
            if t:
                out.setdefault(t, []).append(r)
        return out
    except Exception:
        return {}


def events_for(symbols, session, conn=None, fetch=None, pause=0.3):
    """{SYMBOL: cell text}. fetch(symbol) -> list of meeting dicts or None (report_tags.fetch_meetings)."""
    session = session if isinstance(session, date) else _d(session)
    ann = stored_announcements(conn, session) if conn is not None else {}
    out = {}
    for i, s in enumerate(sorted(set(x.upper() for x in symbols if x))):
        try:
            if fetch and pause and i:
                time.sleep(pause)
            m = fetch(s) if fetch else None
            out[s] = cell(meeting_events(m, session), announcement_events(ann.get(s), session))
        except Exception:
            out[s] = NA
    return out
