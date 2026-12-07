"""report_events.py -- the daily report's "Events (+/-10d)" column. Display only; never changes a scanner.

For every symbol shown in the report, from SCS (www.scstrade.com) only:
  * company announcements filed in the last 10 days (material information, results, shareholder meetings, ...)
    and board meetings announced for a future date -- SCS company-snapshot "Recent Announcements" table;
  * board meetings held in the last 10 days and ex-dates in the window -- SCS board-meeting calendar.

Never raises: if both SCS reads fail the cell is 'n/a'; nothing found is '-'.
"""
import re
import time
from datetime import date, datetime, timedelta

WINDOW = 10
NONE = "-"
NA = "n/a"
NOTE = ("Events (+/-10d): company announcements filed in the last 10 days (material information, results, meetings), "
        "board meetings held in that window or announced ahead ('upcoming'), and ex-dates - from SCS (scstrade.com). "
        "'-' = none found; 'n/a' = SCS unavailable. Read the PSX filing itself before acting.")
_AT = re.compile(r"\bat (\d{1,2}-[A-Za-z]{3}-\d{4})")
SHORT = {"Material Information": "Material info", "Financial Result": "Results", "Shareholder Meetings": "AGM/EGM",
         "Board Meetings": "BM"}


def _d(x):
    s = str(x or "")[:10]
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


def _md(d):
    return d.strftime("%d %b")


def meeting_events(meetings, session):
    """Calendar items: board meetings held in the last 10 days or upcoming, ex-dates from 10 days back onward."""
    if meetings is None:
        return None
    lo, out = session - timedelta(days=WINDOW), []
    for m in meetings:
        md, ex = _d(m.get("meeting_date")), _d(m.get("ex_date"))
        tag = f"BM {str(m.get('period') or '').strip()}".strip()
        if md and md > session:
            out.append((md, f"BM {_md(md)} (upcoming)"))
        elif md and md >= lo:
            out.append((md, f"{tag} {_md(md)}"))
        if ex and ex >= lo:
            out.append((ex, f"ex-date {_md(ex)}" + (" (upcoming)" if ex > session else "")))
    return out


def announcement_events(anns, session):
    """SCS 'Recent Announcements' rows: filed in the last 10 days, plus any future meeting date they announce."""
    if anns is None:
        return None
    lo, out = session - timedelta(days=WINDOW), []
    for a in anns:
        typ, d, desc = a.get("type") or "", _d(a.get("date")), a.get("description") or ""
        at = _AT.search(desc)
        if at:
            try:
                md = datetime.strptime(at.group(1), "%d-%b-%Y").date()
                if md > session:
                    out.append((md, f"BM {_md(md)} (upcoming)" if "Board" in typ else f"{SHORT.get(typ, typ)} {_md(md)} (upcoming)"))
                    continue
            except ValueError:
                pass
        if d and lo <= d <= session + timedelta(days=1) and "Board" not in typ:
            out.append((d, f"{SHORT.get(typ, typ)} {_md(d)}"))
    return out


def cell(meeting_items, ann_items):
    if meeting_items is None and ann_items is None:
        return NA
    items = sorted((meeting_items or []) + (ann_items or []), key=lambda x: x[0], reverse=True)
    txt = list(dict.fromkeys(t for _, t in items))
    if not txt:
        return NONE
    return "; ".join(txt[:3]) + (f" (+{len(txt) - 3})" if len(txt) > 3 else "")


def events_for(symbols, session, fetch=None, fetch_ann=None, pause=0.5):
    """{SYMBOL: cell text}. fetch(symbol) -> calendar rows or None; fetch_ann(symbol) -> announcement rows or None."""
    session = session if isinstance(session, date) else _d(session)
    out = {}
    for i, s in enumerate(sorted(set(x.upper() for x in symbols if x))):
        try:
            if pause and i:
                time.sleep(pause)
            m = fetch(s) if fetch else None
            a = fetch_ann(s) if fetch_ann else None
            out[s] = cell(meeting_events(m, session), announcement_events(a, session))
        except Exception:
            out[s] = NA
    return out
