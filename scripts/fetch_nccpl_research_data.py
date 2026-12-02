"""Historical NCCPL leverage + investor-flow data for offline research (no production use).

NCCPL's own site (nccpl.com.pk/en/market-information) sits behind a Cloudflare bot challenge and its
robots.txt disallows AI crawlers, so it is NOT accessed. The same NCCPL-published datasets are taken
from public JSON endpoints of two sites that republish them (owner-approved 2026-12-02, research only):

  MTS open positions (per symbol/day)  KHistocks  POST https://www.khistocks.com/ajax/mts_rates   (month per request)
  MFS open positions (per symbol/day)  KHistocks  POST https://www.khistocks.com/ajax/mfs_rates   (month per request)
  FIPI/LIPI sector x participant/day   SCSTrade   POST https://www.scstrade.com/FIPILIPI.aspx/loadfipisector (one day)
  FIPI / LIPI market totals per day    SCSTrade   .../loadfipi and .../loadlipi                    (one day)

Not available without NCCPL access: VAR margins, Top-15 financees/financiers, the separate Force Release report
(MTS rows still carry current-day release volume/amount and the adjustment column).

Output (one CSV per tab per trading date; existing non-empty files are skipped so runs resume cleanly):
  data/nccpl/mts_open/open-positions_YYYY-MM-DD.csv
  data/nccpl/mfs_open/mfs-open_YYYY-MM-DD.csv
  data/nccpl/fipi_lipi/fipi-lipi_YYYY-MM-DD.csv          (sector x participant, USD mn)
  data/nccpl/fipi_lipi_totals/fipi-lipi-totals_YYYY-MM-DD.csv (participant x market, PKR)

Politeness: honest research-bot User-Agent, no spoofed headers, single-threaded, random 1.5-3.0 s between
requests, 3 attempts with exponential backoff, stop on 401/403/429/503 or a challenge page.

Usage:
  python scripts/fetch_nccpl_research_data.py --days 30            # test on the last 30 calendar days
  python scripts/fetch_nccpl_research_data.py --start-date 2024-01-01 --end-date 2026-12-01
  python scripts/fetch_nccpl_research_data.py --days 5 --only mts,mfs   # daily top-up
"""
import argparse
import calendar
import os
import random
import re
import sys
import time
from datetime import date, datetime, timedelta

import pandas as pd
import requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "data", "nccpl")
UA = "Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)"
KH = "https://www.khistocks.com/ajax/"
SCS = "https://www.scstrade.com/FIPILIPI.aspx/"
BLOCK = {401, 403, 407, 429, 451, 503}

TABS = {
    "mts": ("mts_open", "open-positions"),
    "mfs": ("mfs_open", "mfs-open"),
    "fipi": ("fipi_lipi", "fipi-lipi"),
    "totals": ("fipi_lipi_totals", "fipi-lipi-totals"),
}


class Blocked(RuntimeError):
    pass


def _path(tab, d):
    folder, stem = TABS[tab]
    return os.path.join(OUT, folder, f"{stem}_{d}.csv")


def _have(tab, d):
    p = _path(tab, d)
    return os.path.exists(p) and os.path.getsize(p) > 0


def num(v):
    """'1,234.50' -> 1234.5 ; '-' / '' -> 0 ; '(10,189.28)' -> -10189.28 ; numbers pass through."""
    if v is None:
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace("\xa0", "")
    if s in ("", "-", "--", "N/A", "n/a"):
        return 0.0
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()").replace(",", "")
    try:
        x = float(s)
    except ValueError:
        return float("nan")
    return -x if neg else x


def _strip_html(s):
    return re.sub(r"<[^>]+>", "", str(s or "")).strip()


class Client:
    def __init__(self, min_wait=1.5, max_wait=3.0):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = UA
        self.min_wait, self.max_wait = min_wait, max_wait
        self.n = 0

    def post(self, url, **kw):
        last = None
        for attempt in range(3):
            if self.n:
                time.sleep(random.uniform(self.min_wait, self.max_wait))
            self.n += 1
            try:
                r = self.s.post(url, timeout=60, allow_redirects=False, **kw)
            except requests.RequestException as e:
                last = e
                time.sleep(2 ** (attempt + 1))
                continue
            if r.status_code in BLOCK or "Just a moment" in r.text[:2000]:
                raise Blocked(f"{url} -> HTTP {r.status_code} (blocked/challenge): stopping, not retrying")
            if r.status_code == 200:
                return r
            last = RuntimeError(f"HTTP {r.status_code}")
            time.sleep(2 ** (attempt + 1))
        raise RuntimeError(f"{url} failed after 3 attempts: {last}")


# ------------------------------------------------------------------ KHistocks MTS / MFS (monthly chunks)
MTS_COLS = {"ksecode": "symbol", "d_date": "date", "ab_symbol": "ab_symbol",
            "open_mst_vol_before_rel": "open_mts_vol_before_release", "open_mst_amt_before_rel": "open_mts_amt_before_release",
            "adjustment": "adjustment", "cur_day_rel_vol": "release_vol", "cur_day_rel_amt": "release_amt",
            "cur_day_mts_vol": "new_mts_vol", "cur_day_mts_amt": "new_mts_amt", "weighted_avg": "weighted_avg_rate",
            "net_open_mts_vol": "net_open_mts_vol", "net_open_mts_amt": "net_open_mts_amt",
            "mts_open_percentage": "mts_open_pct"}
MFS_COLS = {"ksecode": "symbol", "d_date": "date", "open_pos_before_release_vol": "open_mfs_vol_before_release",
            "open_pos_before_release_val": "open_mfs_val_before_release", "cur_day_release_vol": "release_vol",
            "cur_day_release_val": "release_val", "cur_day_takeup_vol": "takeup_vol", "cur_day_takeup_val": "takeup_val",
            "net_open_pos_vol": "net_open_mfs_vol", "net_open_pos_val": "net_open_mfs_val",
            "markup_weighted_avg": "markup_weighted_avg", "percentage": "mfs_open_pct", "free_float": "free_float",
            "per_of_free_float_financed": "pct_free_float_financed"}


def normalise_kh(rows, cols):
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df[[c for c in cols if c in df.columns]].rename(columns=cols)
    df["symbol"] = df["symbol"].map(_strip_html).str.upper()
    df = df[df["symbol"].astype(bool)]                                 # drop summary/total rows (no symbol)
    df["date"] = pd.to_datetime(df["date"], format="%b %d, %Y", errors="coerce").dt.strftime("%Y-%m-%d")
    for c in df.columns:
        if c not in ("symbol", "date", "ab_symbol"):
            df[c] = df[c].map(num)
    return df.dropna(subset=["date"]).drop_duplicates(["date", "symbol"])


def fetch_kh_month(cli, tab, y, m, start, end):
    first, last = date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])
    a, b = max(first, start), min(last, end)
    url, cols = (KH + "mts_rates", MTS_COLS) if tab == "mts" else (KH + "mfs_rates", MFS_COLS)
    r = cli.post(url, data={"draw": 1, "start": 0, "length": 50000, "kseid": "", "from": a.isoformat(), "to": b.isoformat()})
    df = normalise_kh(r.json().get("data") or [], cols)
    n = 0
    if df.empty or "date" not in df:
        return [], 0
    for d, g in df.groupby("date"):
        if not _have(tab, d):
            os.makedirs(os.path.dirname(_path(tab, d)), exist_ok=True)
            g.sort_values("symbol").to_csv(_path(tab, d), index=False); n += 1
    return sorted(df["date"].unique()) if len(df) else [], n


# ------------------------------------------------------------------ SCS FIPI/LIPI (one day per request)
def fetch_scs_day(cli, d, totals=False):
    us = datetime.strptime(d, "%Y-%m-%d").strftime("%m/%d/%Y")
    body = {"date1": us, "date2": us}
    wrote = 0
    if not _have("fipi", d):
        rows = cli.post(SCS + "loadfipisector", json=body).json().get("d") or []
        df = pd.DataFrame(rows)
        if len(df):
            df = df.rename(columns={"FLSectorName": "sector", "FLTypeNew": "participant", "FLBuyVolume": "buy_vol_mn",
                                    "FLBuyValue": "buy_value_usd_mn", "FLSellVolume": "sell_vol_mn",
                                    "FLSellValue": "sell_value_usd_mn", "FLNetValueUSD": "net_value_usd_mn"})
            df["sector"] = df["sector"].str.replace(r"\s*\(mn\$\)\s*$", "", regex=True).str.strip()
            df.insert(0, "date", d)
            for c in ("buy_vol_mn", "buy_value_usd_mn", "sell_vol_mn", "sell_value_usd_mn", "net_value_usd_mn"):
                df[c] = df[c].map(num)
            df = df[["date", "sector", "participant", "buy_vol_mn", "buy_value_usd_mn", "sell_vol_mn",
                     "sell_value_usd_mn", "net_value_usd_mn"]]
            os.makedirs(os.path.dirname(_path("fipi", d)), exist_ok=True)
            df.to_csv(_path("fipi", d), index=False); wrote += 1
    if totals and not _have("totals", d):
        parts = []
        for ep, side in (("loadfipi", "FIPI"), ("loadlipi", "LIPI")):
            rows = cli.post(SCS + ep, json=body).json().get("d") or []
            t = pd.DataFrame(rows)
            if len(t):
                t = t.rename(columns={"FLType": "participant", "FLMarket": "market", "FLBuyVolume": "buy_vol",
                                      "FLBuyValue": "buy_value_pkr", "FLSellVolume": "sell_vol",
                                      "FLSellValue": "sell_value_pkr", "NetValue": "net_value_pkr"})
                t.insert(0, "side", side); t.insert(0, "date", d)
                parts.append(t)
        if parts:
            t = pd.concat(parts, ignore_index=True)
            for c in ("buy_vol", "buy_value_pkr", "sell_vol", "sell_value_pkr", "net_value_pkr"):
                t[c] = t[c].map(num)
            os.makedirs(os.path.dirname(_path("totals", d)), exist_ok=True)
            t.to_csv(_path("totals", d), index=False); wrote += 1
    return wrote


def trading_dates(start, end):
    """Trading dates = dates present in the downloaded MTS files (NCCPL publishes only on sessions);
    falls back to weekdays when no MTS file exists yet."""
    folder = os.path.join(OUT, TABS["mts"][0])
    have = []
    if os.path.isdir(folder):
        for f in os.listdir(folder):
            m = re.search(r"(\d{4}-\d{2}-\d{2})\.csv$", f)
            if m and start.isoformat() <= m.group(1) <= end.isoformat():
                have.append(m.group(1))
    if have:
        return sorted(have)
    return [d.isoformat() for d in pd.bdate_range(start, end).date]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start-date"); ap.add_argument("--end-date")
    ap.add_argument("--days", type=int, help="last N calendar days (overrides --start-date)")
    ap.add_argument("--only", default="mts,mfs,fipi", help="comma list of mts,mfs,fipi,totals (totals = FIPI/LIPI market totals, 2 extra requests/day)")
    ap.add_argument("--dry-run", action="store_true", help="fetch one month of MTS + one FIPI day, print, write nothing")
    a = ap.parse_args(argv)
    end = date.fromisoformat(a.end_date) if a.end_date else date.today()
    start = (end - timedelta(days=a.days)) if a.days else date.fromisoformat(a.start_date or "2024-01-01")
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    cli = Client()
    if a.dry_run:
        r = cli.post(KH + "mts_rates", data={"draw": 1, "start": 0, "length": 50000, "kseid": "",
                                             "from": max(start, end - timedelta(days=7)).isoformat(), "to": end.isoformat()})
        df = normalise_kh(r.json().get("data") or [], MTS_COLS)
        print(f"MTS rows {len(df)}; dates {sorted(df.date.unique())[-3:] if len(df) else []}")
        print(df.head(5).to_string(index=False))
        d = df.date.max() if len(df) else end.isoformat()
        rows = cli.post(SCS + "loadfipisector", json={"date1": datetime.strptime(d, '%Y-%m-%d').strftime('%m/%d/%Y'),
                                                       "date2": datetime.strptime(d, '%Y-%m-%d').strftime('%m/%d/%Y')}).json().get("d") or []
        print(f"FIPI/LIPI sector rows for {d}: {len(rows)}")
        return 0
    try:
        months = pd.period_range(start, end, freq="M")
        for tab in ("mts", "mfs"):
            if tab not in only:
                continue
            for p in months:
                a_, b_ = max(date(p.year, p.month, 1), start), min(date(p.year, p.month, p.days_in_month), end)
                days = [d.isoformat() for d in pd.bdate_range(a_, b_).date]
                if days and all(_have(tab, d) for d in days):
                    continue                                          # month already complete
                got, n = fetch_kh_month(cli, tab, p.year, p.month, start, end)
                print(f"{tab} {p}: {len(got)} trading days, {n} new files", flush=True)
        if "fipi" in only:
            tot = "totals" in only
            todo = [d for d in trading_dates(start, end) if not (_have("fipi", d) and (_have("totals", d) or not tot))]
            print(f"fipi/lipi: {len(todo)} dates to fetch", flush=True)
            for i, d in enumerate(todo, 1):
                fetch_scs_day(cli, d, totals=tot)
                if i % 25 == 0:
                    print(f"  fipi {i}/{len(todo)} ({d})", flush=True)
    except Blocked as e:
        print("STOPPED:", e, file=sys.stderr)
        return 3
    print(f"done; {cli.n} requests")
    return 0


if __name__ == "__main__":
    sys.exit(main())
