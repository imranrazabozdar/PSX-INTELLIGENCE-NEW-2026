"""scs_announcements.py -- board-meeting / financial-result calendar per symbol
from SCS (www.scstrade.com/MarketStatistics/MS_Announcements.aspx).

One POST per symbol returns every board meeting SCS has on file with: meeting
date, period (e.g. 3Q26, HY26, FY25), quarterly & cumulative EPS, cash dividend,
bonus, right %, book-closure expiry / ex-date, PSX PDF link and PSX sector.
Never raises: failures return an empty DataFrame.
"""
import re
from datetime import datetime, timezone
import pandas as pd
import requests

URL = "https://www.scstrade.com/MarketStatistics/MS_Announcements.aspx/chartact"
_HEADERS = {
    # honest project UA, no browser-mimicking headers (docs/SOURCE_PERMISSION_LOG.md)
    "User-Agent": "Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)",
    "Content-Type": "application/json",
}
COLUMNS = ["symbol", "sector", "meeting_date", "period", "eps_q", "eps_cum",
           "dividend", "bonus", "right", "ex_date", "pdf"]


def _ms_date(s):
    m = re.search(r"/Date\((-?\d+)\)/", s or "")
    if not m:
        return None
    # SCS stamps local midnight PKT (UTC+5) -> shift before taking the date
    ts = int(m.group(1)) / 1000 + 5 * 3600
    return datetime.fromtimestamp(ts, tz=timezone.utc).date().isoformat()


def _num(s):
    try:
        return float(str(s).replace(",", "").replace("%", "").strip())
    except ValueError:
        return None


def fetch_board_meetings(symbol, timeout=30):
    try:
        r = requests.post(URL, json={"par": symbol}, headers=_HEADERS, timeout=timeout)
        r.raise_for_status()
        rows = r.json().get("d") or []
    except Exception:
        return pd.DataFrame(columns=COLUMNS)
    out = []
    for x in rows:
        ex = (x.get("bm_bc_exp") or "").strip()
        try:
            ex = datetime.strptime(ex, "%d %b %Y").date().isoformat() if ex else None
        except ValueError:
            ex = None
        out.append(dict(symbol=(x.get("company_code") or symbol).strip(),
                        sector=(x.get("sector_name") or "").strip(),
                        meeting_date=_ms_date(x.get("bm_date")),
                        period=(x.get("bm_quarter_number") or "").strip(),
                        eps_q=_num(x.get("bm_eps_quarter")), eps_cum=_num(x.get("bm_eps_cum")),
                        dividend=_num(x.get("bm_dividend")), bonus=_num(x.get("bm_bonus")),
                        right=_num(x.get("bm_right_per")), ex_date=ex,
                        pdf=(x.get("bm_PDFLink") or "").strip()))
    return pd.DataFrame(out, columns=COLUMNS)


BM_URL = "https://www.scstrade.com/MarketStatistics/MS_BoardMeetings.aspx/chartact"


def fetch_upcoming_board_meetings(timeout=60):
    """SCS 'Board Meetings' page, all companies (one POST): upcoming and just-held meetings of any purpose
    (results, dividends, rights, other business). {SYMBOL: [ISO dates]}; failure -> None."""
    try:
        r = requests.post(BM_URL, json={"par": ""}, headers=_HEADERS, timeout=timeout)
        r.raise_for_status()
        rows = r.json().get("d") or []
    except Exception:
        return None
    out = {}
    for x in rows:
        d = _ms_date(x.get("bm_date"))
        sym = (x.get("company_code") or "").strip().upper()
        if d and sym:
            out.setdefault(sym, [])
            if d not in out[sym]:
                out[sym].append(d)
    return out


SNAPSHOT_URL = "https://www.scstrade.com/stockscreening/SS_CompanySnapShot.aspx"
_ROW = re.compile(r"<tr[^>]*>\s*<td>(.*?)</td>\s*<td>(\d{1,2}-[A-Za-z]{3}-\d{4})</td>\s*<td>(.*?)</td>", re.S)
_TAG = re.compile(r"<[^>]+>")


def fetch_recent_announcements(symbol, timeout=30):
    """'Recent Announcements' table from the SCS company snapshot page (one GET per symbol): list of
    {type, date (ISO), description}. These are PSX filings as SCS lists them (material information, board
    meetings, results, shareholder meetings, ...). Never raises: failure -> None, no table -> []."""
    try:
        r = requests.get(SNAPSHOT_URL, params={"symbol": symbol}, headers={"User-Agent": _HEADERS["User-Agent"]},
                         timeout=timeout)
        r.raise_for_status()
        html = r.text
    except Exception:
        return None
    i = html.find("ContentPlaceHolder1_GridView1")
    if i < 0:
        return []
    j = html.find("</table>", i)
    out = []
    for typ, d, desc in _ROW.findall(html[i:j if j > 0 else None]):
        try:
            iso = datetime.strptime(d, "%d-%b-%Y").date().isoformat()
        except ValueError:
            continue
        clean = lambda x: re.sub(r"\s+", " ", _TAG.sub("", x)).replace("&amp;", "&").strip()
        out.append({"type": clean(typ), "date": iso, "description": clean(desc)})
    return out


if __name__ == "__main__":
    import sys
    print(fetch_board_meetings(sys.argv[1] if len(sys.argv) > 1 else "EPQL").to_string(index=False))
