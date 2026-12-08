"""report_events.py -- the daily report's "Events (+/-10d)" column. Display only; never changes a scanner.

For every symbol shown in the report:
  * company announcements filed in the last 10 days, and board / shareholder meetings they schedule ahead --
    Investify's public company announcements page (owner-approved 2026-12-08: one polite request per symbol per
    report run; only public facts: date, PSX title, type, meeting date);
  * board meetings held in the last 10 days or scheduled ahead, and ex-dates -- SCS board-meeting calendar and
    SCS all-companies board-meetings list.

Never raises: if both SCS reads fail the cell is 'n/a'; nothing found is '-'.
"""
import time
from datetime import date, datetime, timedelta

WINDOW = 10
NONE = "-"
NA = "n/a"
NOTE = ("Events (+/-10d): company announcements filed in the last 10 days (material info, results, meetings, "
        "dividends, PSX query replies...), board/shareholder meetings scheduled ahead ('upcoming'; 'non-results' = "
        "other than financial results), meetings held in the window and ex-dates. Sources: Investify company "
        "announcements (PSX filings) and the SCS calendar. '-' = none found; 'n/a' = sources unavailable. "
        "Read the PSX filing itself before acting.")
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


LABELS = {"board_meeting": "BM", "agm_egm": "AGM/EGM", "financial_result": "Results", "dividend": "Dividend",
          "rights_bonus": "Rights/bonus", "share_split": "Split", "unusual_movement_reply": "PSX query reply",
          "insider_buy": "Insider buy", "insider_sell": "Insider sell", "insider_mixed": "Insider trade",
          "director_management_change": "Mgmt change", "briefing_notice": "Briefing", "briefing_video": "Briefing"}


def _label(a):
    sub, ev = a.get("sub_type") or "", a.get("event_type") or ""
    if sub in LABELS:
        return LABELS[sub]
    if ev == "material_disclosure":
        return "Material info"
    return (a.get("title") or ev.replace("_", " ") or "Announcement")[:28].strip()


def announcement_events(anns, session):
    """Announcement facts (date, title, event_type, sub_type, meeting_at): filings in the last 10 days, and any
    board/shareholder meeting they schedule on a future date (shown as 'upcoming', with 'non-results' when the
    filing says it is not a results meeting)."""
    if anns is None:
        return None
    lo, out = session - timedelta(days=WINDOW), []
    for a in anns:
        d, meet, lab = _d(a.get("date")), _d(a.get("meeting_at")), _label(a)
        if meet and meet > session:
            kind = "BM" if a.get("sub_type") == "board_meeting" else lab
            extra = " non-results" if "other than financial" in (a.get("title") or "").lower() else ""
            out.append((meet, f"{kind}{extra} {_md(meet)} (upcoming)"))
        elif d and lo <= d <= session + timedelta(days=1):
            out.append((d, f"{lab} {_md(d)}"))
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
