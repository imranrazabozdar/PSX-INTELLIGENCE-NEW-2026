"""report_events.py -- the daily report's "Events (+/-10d)" column. Display only; never changes a scanner.

For every symbol shown in the report, from SCS (www.scstrade.com) only:
  * company announcements filed in the last 10 days (material information, results, shareholder meetings,
    board-meeting notices) -- SCS company-snapshot "Recent Announcements" table;
  * board meetings held in the last 10 days or scheduled ahead, and ex-dates -- SCS board-meeting calendar.

Never raises: if both SCS reads fail the cell is 'n/a'; nothing found is '-'.
"""
import time
from datetime import date, datetime, timedelta

WINDOW = 10
NONE = "-"
NA = "n/a"
NOTE = ("Events (+/-10d): company announcements filed in the last 10 days (material information, results, meetings), "
        "board meetings held in that window or scheduled ahead ('upcoming', SCS calendar), and ex-dates - from SCS (scstrade.com). "
        "'-' = none found; 'n/a' = SCS unavailable. Read the PSX filing itself before acting.")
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
    """SCS 'Recent Announcements' rows filed in the last 10 days."""
    if anns is None:
        return None
    lo, out = session - timedelta(days=WINDOW), []
    for a in anns:
        typ, d = a.get("type") or "", _d(a.get("date"))
        # Meeting dates written inside SCS descriptions are not used: many companies show the same next-day
        # date (a placeholder), so upcoming meetings come from the SCS calendar only.
        if d and lo <= d <= session + timedelta(days=1):
            out.append((d, f"{'BM notice' if 'Board' in typ else SHORT.get(typ, typ)} {_md(d)}"))
    return out


def cell(meeting_items, ann_items):
    if meeting_items is None and ann_items is None:
        return NA
    items = sorted((meeting_items or []) + (ann_items or []), key=lambda x: x[0], reverse=True)
    txt = list(dict.fromkeys(t for _, t in items))
    if not txt:
        return NONE
    return "; ".join(txt[:3]) + (f" (+{len(txt) - 3})" if len(txt) > 3 else "")


def upcoming_events(dates, session):
    """Dates from the SCS all-companies board-meetings list (any purpose), shown when still ahead."""
    return [(d, f"BM {_md(d)} (upcoming)") for d in (_d(x) for x in dates or []) if d and d > session]


def events_for(symbols, session, fetch=None, fetch_ann=None, pause=0.5, workers=4, upcoming=None):
    """{SYMBOL: cell text}. fetch(symbol) -> calendar rows or None; fetch_ann(symbol) -> announcement rows or None.
    A few symbols are fetched at once (each worker pauses between its requests) to keep the run short but polite."""
    from concurrent.futures import ThreadPoolExecutor
    session = session if isinstance(session, date) else _d(session)

    def one(s):
        try:
            if pause:
                time.sleep(pause)
            m = fetch(s) if fetch else None
            a = fetch_ann(s) if fetch_ann else None
            me = meeting_events(m, session)
            up = upcoming_events((upcoming or {}).get(s), session)
            if up:
                me = (me or []) + up
            return s, cell(me, announcement_events(a, session))
        except Exception:
            return s, NA

    syms = sorted(set(x.upper() for x in symbols if x))
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        return dict(ex.map(one, syms))
