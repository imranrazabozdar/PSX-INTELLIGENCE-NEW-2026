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
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.scstrade.com/MarketStatistics/MS_Announcements.aspx",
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


if __name__ == "__main__":
    import sys
    print(fetch_board_meetings(sys.argv[1] if len(sys.argv) > 1 else "EPQL").to_string(index=False))
