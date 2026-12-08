"""report_tags.py -- display-only research tags for the daily report's Wyckoff 1.0 table.

Pure helpers, no database writes and no effect on the Wyckoff scanner (its logic, scores, thresholds, ranking and
selection are untouched). Every helper takes data up to the scan date only and returns 'n/a' instead of raising.

  one_year_high_tag(closes)   distance of the last close from the highest close of the last 250 sessions:
                              '✅ At 1Y high' if within 3% (or above), else '❌ X% below'
  prior_crash_tag(closes)     % fall from the 250-session highest close to the lowest close of the current base:
                              '⚠️ X% crash' if >= 38%, else '— X%'
  kse_trend_tag(kse_closes)   '📈 Up' if KSE-100 SMA50 > SMA200, else '📉 Down'

Base definition (copied from research/wyckoff_study/build_panel.py, branch claude/wyckoff-study, commit d1ccf63 rules):
the longest stretch of consecutive closes ending at the last day (at most 250) whose highest close <= 1.35 x the lowest
close; a base needs >= 40 sessions. Price tags use split/bonus/rights-adjusted closes (adjust_with_status): the SCS
board-meetings calendar plus the owner's confirmed actions in config/corporate_actions.csv (splits; rights with their
actual price). No calendar, or a rights issue without a confirmed price -> 'n/a'; failed sanity checks -> 'n/a (check
data)', logged. Tags are research hypotheses, not buy or sell signals.
"""
import math

NA = "n/a"
YEAR = 250
NEAR_HIGH = 0.03
CRASH = 0.38
BASE_MIN, BASE_MAX, BASE_RANGE = 40, 250, 1.35
NOTE = ("Tags are research hypotheses (1-year-high breakouts did better and post-crash bases did worse "
        "historically), not buy or sell signals.")


def _clean(closes):
    out = []
    for x in closes or []:
        try:
            v = float(x)
        except (TypeError, ValueError):
            continue
        if math.isfinite(v) and v > 0:
            out.append(v)
    return out


def base_low(closes):
    """Lowest close of the current base (ending at the last close), or None if no base."""
    c = _clean(closes)
    n = 0
    hi = lo = None
    for v in reversed(c[-BASE_MAX:]):
        h2, l2 = (v if hi is None else max(hi, v)), (v if lo is None else min(lo, v))
        if h2 > BASE_RANGE * l2:
            break
        hi, lo, n = h2, l2, n + 1
    return lo if n >= BASE_MIN else None


def one_year_high_tag(closes):
    try:
        c = _clean(closes)
        if len(c) < YEAR:
            return NA
        hi = max(c[-YEAR:])
        gap = 1 - c[-1] / hi
        return "✅ At 1Y high" if gap <= NEAR_HIGH else f"❌ {gap * 100:.0f}% below"
    except Exception:
        return NA


def prior_crash_tag(closes):
    try:
        c = _clean(closes)
        if len(c) < YEAR:
            return NA
        lo = base_low(c)
        if lo is None:
            return NA
        fall = 1 - lo / max(c[-YEAR:])
        return f"⚠️ {fall * 100:.0f}% crash" if fall >= CRASH else f"— {fall * 100:.0f}%"
    except Exception:
        return NA


def kse_trend_tag(kse_closes):
    try:
        k = _clean(kse_closes)
        if len(k) < 200:
            return NA
        return "📈 Up" if sum(k[-50:]) / 50 > sum(k[-200:]) / 200 else "📉 Down"
    except Exception:
        return NA


def fetch_kse_closes(session):
    """KSE-100 daily closes up to `session` from the SCS chart feed (the source the report already uses for the index;
    honest UA). Network only when SUPPORT_SETUPS_NETWORK=1, as the existing report code does. Returns [] on any failure."""
    import os
    if os.environ.get("SUPPORT_SETUPS_NETWORK") != "1":
        return []
    try:
        import time
        from datetime import datetime, timezone
        import requests
        r = requests.get("https://chart.scstrade.com/history", timeout=30,
                         params={"symbol": "KSE 100", "resolution": "D", "from": int(time.time()) - 86400 * 500,
                                 "to": int(time.time())},
                         headers={"User-Agent": "Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)"}).json()
        if r.get("s") != "ok":
            return []
        return [c for t, c in zip(r["t"], r["c"])
                if datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d") <= str(session)[:10]]
    except Exception:
        return []


CHECK = "n/a (check data)"
ACTIONS_CSV = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),
                                         "config", "corporate_actions.csv")
_log = __import__("logging").getLogger("report_tags")


def load_confirmed_actions(path=ACTIONS_CSV):
    """Owner-maintained confirmed corporate actions (splits, rights with their actual price and ratio, bonuses).
    {symbol: [row dicts]}. A row here overrides the SCS calendar for the same symbol and ex-date, so one event is never
    applied twice (e.g. as both split and bonus). Missing/broken file -> {}."""
    import csv
    out = {}
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                out.setdefault((r.get("symbol") or "").strip().upper(), []).append(r)
    except Exception:
        return {}
    return out


def _num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else 0.0
    except (TypeError, ValueError):
        return 0.0


def adjust_with_status(bars, meetings, confirmed=None, symbol=""):
    """Back-adjusted closes and a status: 'ok', 'no_calendar', 'rights_price_missing' or 'check_data'.

    Events per ex-date (one per date; a confirmed row replaces the calendar row for that date):
      split r-for-1  factor 1/r                        (confirmed file only; the SCS calendar has no splits)
      bonus b%       factor 1/(1+b/100)
      rights r% at P factor (prev + r/100 x P) / (prev x (1+r/100)); P from the confirmed file. A calendar right
                     with no confirmed price -> 'rights_price_missing' (the caller shows n/a; no Rs10 assumption).
    A factor is applied to all earlier closes only when < 0.97 and the ex-date open gap shows the unadjusted drop
    (gap < 0.6 x expected), the research rule. Sanity: a non-split factor < 0.5 or > 2, or any remaining day-to-day
    close ratio < 0.5 or > 2 after adjustment (an unrecorded split/consolidation), -> 'check_data' (logged).
    bars: [(date, open, close)] oldest first. meetings None -> 'no_calendar'."""
    try:
        if meetings is None:
            return None, "no_calendar"
        bars = [(str(d)[:10], float(o), float(c)) for d, o, c in bars]
        if not bars:
            return None, "no_calendar"
        idx = {d: i for i, (d, _, _) in enumerate(bars)}
        ev = {}
        for m in meetings:
            ex = str(m.get("ex_date") or "")[:10]
            if ex in idx and (_num(m.get("bonus")) > 0 or _num(m.get("right")) > 0):
                ev[ex] = {"action": "calendar", "bonus": _num(m.get("bonus")), "right": _num(m.get("right"))}
        for r in confirmed or []:
            ex = str(r.get("ex_date") or "")[:10]
            if ex in idx:
                ev[ex] = dict(r)                       # confirmed row wins for that date (no double application)
        adj = [1.0] * len(bars)
        for ex, e in ev.items():
            i = idx[ex]
            if i == 0:
                continue
            prev, op = bars[i - 1][2], bars[i][1]
            act = str(e.get("action") or "").lower()
            if act == "split":
                f = 1 / _num(e.get("ratio")) if _num(e.get("ratio")) > 0 else 0
            elif act == "bonus":
                f = 1 / (1 + _num(e.get("ratio")) / 100)
            elif act == "rights":
                rp, pr = _num(e.get("rights_pct")), _num(e.get("rights_price"))
                if rp <= 0 or pr <= 0:
                    return None, "rights_price_missing"
                f = (prev + rp / 100 * pr) / (prev * (1 + rp / 100))
            else:                                    # SCS calendar row
                if e["right"] > 0:
                    _log.warning("%s: rights %.0f%% ex %s has no confirmed price -> tags n/a", symbol, e["right"], ex)
                    return None, "rights_price_missing"
                f = 1 / (1 + e["bonus"] / 100)
            if f <= 0 or (act != "split" and (f < 0.5 or f > 2)):
                _log.warning("%s: adjustment factor %.3f on %s outside 0.5-2 -> check data", symbol, f, ex)
                return None, "check_data"
            if f < 0.97 and (op / prev - 1) < (f - 1) * 0.6:
                for j in range(i):
                    adj[j] *= f
        out = [c * a for (_, _, c), a in zip(bars, adj)]
        for j in range(1, len(out)):
            q = out[j] / out[j - 1]
            if q < 0.5 or q > 2:
                _log.warning("%s: unexplained %.2fx close change on %s -> check data", symbol, q, bars[j][0])
                return None, "check_data"
        return out, "ok"
    except Exception:
        return None, "check_data"


def adjusted_closes(bars, meetings, confirmed=None, symbol=""):
    """Adjusted closes or None (see adjust_with_status)."""
    return adjust_with_status(bars, meetings, confirmed, symbol)[0]


# Old ticker -> the ticker the SCS calendar now files it under (price history stays under the old ticker).
CALENDAR_ALIASES = {"LOTCHEM": "NOVENTRA"}  # renamed Noventra Limited, effective 5 Oct 2026
_MEETINGS_CACHE = {}  # one SCS calendar call per symbol per run (tags and the Events column share it)


def fetch_meetings(symbol):
    """SCS board-meetings calendar for one symbol (the source the report already uses), as a list of dicts, or None if
    unavailable (network off, error, or an empty answer -- every listed company has results meetings)."""
    import os
    if os.environ.get("SUPPORT_SETUPS_NETWORK") != "1":
        return None
    try:
        import sys
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if os.path.join(root, "backend") not in sys.path:
            sys.path.insert(0, os.path.join(root, "backend"))
        import scs_announcements
        key = CALENDAR_ALIASES.get(str(symbol).upper(), symbol)
        if key in _MEETINGS_CACHE:
            return _MEETINGS_CACHE[key]
        df = scs_announcements.fetch_board_meetings(key)
        rows = df.to_dict("records") if len(df) else None
        if rows is not None:
            _MEETINGS_CACHE[key] = rows
        return rows
    except Exception:
        return None


def fetch_announcements(symbol):
    """SCS company-snapshot 'Recent Announcements' for one symbol (list of dicts), or None if unavailable."""
    import os
    if os.environ.get("SUPPORT_SETUPS_NETWORK") != "1":
        return None
    try:
        import sys
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if os.path.join(root, "backend") not in sys.path:
            sys.path.insert(0, os.path.join(root, "backend"))
        import scs_announcements
        return scs_announcements.fetch_recent_announcements(CALENDAR_ALIASES.get(str(symbol).upper(), symbol))
    except Exception:
        return None


def _over90(tag):
    import re
    m = re.search(r"(\d+)%", tag or "")
    return bool(m) and int(m.group(1)) > 90


def tags_for(closes_by_symbol, kse_closes):
    """{symbol: {'high_1y', 'prior_crash', 'kse_trend'}}; never raises. Values may be adjusted closes, None ('n/a'), or
    (closes, status) from adjust_with_status: status 'check_data' -> 'n/a (check data)'. A tag above 90% is also
    replaced by 'n/a (check data)' and logged."""
    k = kse_trend_tag(kse_closes)
    out = {}
    for s, v in (closes_by_symbol or {}).items():
        c, st = v if isinstance(v, tuple) else (v, "ok" if v is not None else "no_calendar")
        if c is None:
            t = CHECK if st == "check_data" else NA
            out[s] = {"high_1y": t, "prior_crash": t, "kse_trend": k}
            continue
        hi, cr = one_year_high_tag(c), prior_crash_tag(c)
        if _over90(hi) or _over90(cr):
            _log.warning("%s: tag above 90%% (%s / %s) -> check data", s, hi, cr)
            hi = cr = CHECK
        out[s] = {"high_1y": hi, "prior_crash": cr, "kse_trend": k}
    return out
