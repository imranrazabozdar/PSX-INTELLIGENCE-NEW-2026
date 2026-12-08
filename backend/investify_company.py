"""investify_company.py -- per-company PSX announcements from Investify's public company page, for the daily
report's Events column only (OWNER APPROVAL 2026-12-08, docs/SOURCE_PERMISSION_LOG.md).

One GET per symbol per report run (https://www.investify.pk/company/<SYMBOL>/announcements), honest project
User-Agent, pause between requests, nothing stored. Only public facts are kept: date filed, the PSX filing title,
Investify's event type, and the meeting date/time Investify extracted from the filing. Investify's own headlines,
summaries, sentiment and AI text are never used. Never raises: failure -> None.
"""
import json
import re
from datetime import datetime, timedelta

import requests

# Same honest project User-Agent as investify_pilot.py, defined here so this module needs only `requests`
# (the daily report workflow does not install BeautifulSoup/lxml).
USER_AGENT = "Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)"

URL = "https://www.investify.pk/company/{}/announcements"
_PUSH = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')


def _items(html):
    try:
        txt = "".join(json.loads(c) for c in _PUSH.findall(html))
    except ValueError:
        return []
    i = txt.find('"items":[{"externalId"')
    if i < 0:
        return []
    try:
        items, _ = json.JSONDecoder().raw_decode(txt[i + len('"items":'):])
    except ValueError:
        return []
    return items if isinstance(items, list) else []


def _pkt_date(iso):
    try:
        return (datetime.strptime(iso[:19], "%Y-%m-%dT%H:%M:%S") + timedelta(hours=5)).date().isoformat()
    except (TypeError, ValueError):
        return None


def facts(item):
    """Public facts of one filing: date (PKT), title, event_type, sub_type, meeting_at (YYYY-MM-DD or None)."""
    cl = item.get("classification") or {}
    det = item.get("details") or {}
    meet = None
    for k in ("boardMeeting", "shareholderMeeting"):
        m = det.get(k) or {}
        at = str(m.get("adjournedTo") or m.get("meetingAt") or "")[:10]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", at):
            meet = at
            break
    return {"date": _pkt_date(item.get("announcedAt") or ""), "title": (item.get("title") or "").strip(),
            "event_type": cl.get("eventType") or "", "sub_type": cl.get("subType") or "", "meeting_at": meet}


def fetch_company_announcements(symbol, timeout=30, session=None):
    try:
        r = (session or requests).get(URL.format(symbol.upper()), headers={"User-Agent": USER_AGENT}, timeout=timeout)
        if r.status_code == 404:
            return []
        r.raise_for_status()
    except Exception:
        return None
    return [f for f in (facts(x) for x in _items(r.text)) if f["date"]]


if __name__ == "__main__":
    import sys
    for f in fetch_company_announcements(sys.argv[1] if len(sys.argv) > 1 else "EPQL") or []:
        print(f)
