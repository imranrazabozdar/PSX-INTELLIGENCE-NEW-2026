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
close; a base needs >= 40 sessions. Tags are research hypotheses, not buy or sell signals.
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


def tags_for(closes_by_symbol, kse_closes):
    """{symbol: {'high_1y', 'prior_crash', 'kse_trend'}} for every symbol given; never raises."""
    k = kse_trend_tag(kse_closes)
    out = {}
    for s, c in (closes_by_symbol or {}).items():
        out[s] = {"high_1y": one_year_high_tag(c), "prior_crash": prior_crash_tag(c), "kse_trend": k}
    return out
