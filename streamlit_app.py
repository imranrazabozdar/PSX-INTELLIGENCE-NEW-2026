"""streamlit_app.py — PSX Intelligence, Streamlit front end.

Replaces the Android client. The architecture underneath is unchanged: this
talks to backend/app.py over plain HTTP, exactly like MainActivity.java did
(BACKEND="http://host:8000" -> GET /market, etc.) — same server, same
endpoints, same truth rule (nothing here invents a number the backend didn't
return). Set PSX_BACKEND to point at a non-local backend; defaults to the
usual `uvicorn app:app --port 8000` on localhost.

Run:
    cd backend && uvicorn app:app --reload
    streamlit run streamlit_app.py
"""

import json
import os
import sys
import threading
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import time
import streamlit as st

BACKEND = os.getenv("PSX_BACKEND", "http://localhost:8000")
TIMEOUT = 45  # generous margin for cross-region latency to Turso (Streamlit
              # Cloud's runtime and this database aren't in the same region)

# Streamlit Community Cloud only runs one process per app, so there's no
# separate host for backend/app.py the way local dev (two terminals: uvicorn
# + streamlit run) or a split Render+Streamlit deploy has. PSX_EMBED_BACKEND=1
# makes this script start the FastAPI app itself, in a background thread
# inside the same process, before rendering anything. Local dev is unaffected
# unless this env var is explicitly set.
_EMBED_BACKEND = os.getenv("PSX_EMBED_BACKEND", "").lower() in ("1", "true", "yes")
_BACKEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend")

def _backend_code_version():
    """Manual tag + a hash of the backend's own .py files, so any backend code
    change deployed to this process makes the embedded server restart."""
    import hashlib
    h = hashlib.sha256()
    for name in sorted(os.listdir(_BACKEND_DIR)) if os.path.isdir(_BACKEND_DIR) else []:
        if name.endswith(".py"):
            try:
                with open(os.path.join(_BACKEND_DIR, name), "rb") as f:
                    h.update(name.encode() + f.read())
            except OSError:
                pass
    return "v8-" + h.hexdigest()[:12]


_BACKEND_VERSION = _backend_code_version()  # v8: Phase D /patterns/phase-d-scan


@st.cache_resource
def _ensure_embedded_backend(version=None):
    """Serves backend/app.py on :8000 inside this process (embedded_backend.py).
    `version` is part of the cache key (no leading underscore -- Streamlit does
    not hash underscore-prefixed arguments), and embedded_backend stops a
    server left running by older code, so a deploy really serves new routes."""
    if not _EMBED_BACKEND:
        return False
    import embedded_backend
    embedded_backend.ensure(version, _BACKEND_DIR)
    return True


_ensure_embedded_backend(version=_BACKEND_VERSION)

st.set_page_config(page_title="PSX Intelligence", layout="wide",
                    initial_sidebar_state="collapsed",
                    page_icon="📈")

st.markdown("""
<style>
:root {
    --teal: #14D9B0; --teal-dark: #0FBF9A; --teal-light: rgba(20,217,176,0.12);
    --gold: #F0B429; --gold-dark: #D69E1F;
    --ink: #EDF1F4; --sub: #8B96A3; --line: rgba(255,255,255,0.08);
    --up: #22C55E; --up-bg: rgba(34,197,94,0.14); --down: #F0475B; --down-bg: rgba(240,71,91,0.14);
    --alert: #F0B429; --alert-bg: rgba(240,180,41,0.14);
    --info: #3B82F6; --info-bg: rgba(59,130,246,0.14);
    --bg: #0A0D11; --card-bg: rgba(255,255,255,0.045); --card-bg-solid: #12161C;
}
#MainMenu, footer, header {visibility: hidden;}
.stApp {background: radial-gradient(circle at 15% 0%, #101720 0%, #0A0D11 45%);}
.block-container {padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1240px;}
html, body, [class*="css"] {font-family: -apple-system, "Segoe UI", Inter, Roboto, sans-serif; color: var(--ink);}

/* ---- top brand bar ---- */
.psx-topbar {
    display: flex; align-items: center; justify-content: space-between;
    padding: 2px 4px 18px; border-bottom: 1px solid var(--line); margin-bottom: 18px;
}
.psx-brand {display: flex; align-items: center; gap: 10px;}
.psx-brand .mark {
    width: 38px; height: 38px; border-radius: 10px;
    background: linear-gradient(135deg, var(--teal) 0%, #0B7A70 100%);
    display: flex; align-items: center; justify-content: center;
    font-size: 20px; box-shadow: 0 4px 14px rgba(20,217,176,0.3);
}
.psx-brand .name {font-size: 1.32rem; font-weight: 800; color: var(--ink); letter-spacing: -0.02em;}
.psx-brand .tagline {font-size: 0.82rem; color: var(--sub); margin-top: -2px;}
.psx-live-badge {
    display: inline-flex; align-items: center; gap: 6px; font-size: 0.78rem;
    font-weight: 700; padding: 5px 12px; border-radius: 999px;
}
.psx-live-badge.on {background: var(--up-bg); color: var(--up);}
.psx-live-badge.off {background: var(--down-bg); color: var(--down);}
.psx-live-badge .dot {width: 7px; height: 7px; border-radius: 50%; background: currentColor;}

/* ---- glass card base (used by every card-like block below) ---- */
.psx-glass {
    background: var(--card-bg); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
    border: 1px solid var(--line); border-radius: 16px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.25);
}

/* ---- index pill strip ---- */
.psx-idx-row {display: flex; gap: 10px; overflow-x: auto; padding: 2px 2px 6px; margin-bottom: 18px;}
.psx-idx-pill {
    flex: 0 0 auto; min-width: 148px; padding: 12px 16px;
    background: var(--card-bg); backdrop-filter: blur(14px); border: 1px solid var(--line);
    border-radius: 14px; box-shadow: 0 4px 20px rgba(0,0,0,0.25);
}
.psx-idx-pill .lbl {font-size: 0.74rem; font-weight: 700; color: var(--sub); letter-spacing: 0.03em;}
.psx-idx-pill .val {font-size: 1.12rem; font-weight: 800; color: var(--ink); margin-top: 2px;}
.psx-idx-pill .chg {font-size: 0.8rem; font-weight: 700; margin-top: 2px;}
.psx-idx-pill .chg.up {color: var(--up);} .psx-idx-pill .chg.down {color: var(--down);}
/* CHANGE 2: day-range bar (low->high track, dot at close) -- bottom ~25%
   of the card. No intraday data source exists (see /live-market's
   daily-OHLCV-only shape) so this is an honest today's-range indicator,
   not a fabricated intraday sparkline. */
.psx-idx-pill .idx-range {margin-top: 7px; height: 12px;}
.psx-idx-pill .idx-range svg {width: 100%; height: 100%; display: block; overflow: visible;}
.idx-range-track {stroke: rgba(255,255,255,0.25); stroke-width: 3; stroke-linecap: round;}
.idx-range-flat {stroke: var(--sub); stroke-width: 3; stroke-linecap: round;}
.idx-range-dot.up {fill: var(--up);} .idx-range-dot.down {fill: var(--down);} .idx-range-dot.flat {fill: var(--sub);}

/* ---- section headers ---- */
.psx-section-eyebrow {font-size: 0.74rem; font-weight: 800; color: var(--teal); letter-spacing: 0.08em; margin-bottom: 2px;}
.psx-section-title {font-size: 1.32rem; font-weight: 800; color: var(--ink); margin: 0 0 12px; letter-spacing: -0.01em;}

/* ---- generic card ---- */
.psx-card {
    padding: 16px 18px; margin-bottom: 10px;
    background: var(--card-bg); backdrop-filter: blur(14px); border: 1px solid var(--line);
    border-radius: 16px; box-shadow: 0 4px 20px rgba(0,0,0,0.25);
}

/* ---- mover row (gainers/losers/most active) ---- */
.psx-mover {
    display: flex; align-items: center; gap: 10px; padding: 9px 4px;
    border-bottom: 1px solid var(--line);
}
.psx-mover:last-child {border-bottom: none;}
.psx-avatar {
    width: 30px; height: 30px; border-radius: 50%; flex: 0 0 auto;
    display: flex; align-items: center; justify-content: center;
    font-size: 0.72rem; font-weight: 800; color: #06231C; background: var(--teal);
}
.psx-mover .sym {font-weight: 700; color: var(--ink); font-size: 0.9rem;}
.psx-mover .co {font-size: 0.74rem; color: var(--sub);}
.psx-mover .right {margin-left: auto; text-align: right;}
.psx-mover .price {font-weight: 700; color: var(--ink); font-size: 0.88rem;}
.psx-mover .chg {font-size: 0.78rem; font-weight: 700;}
.psx-mover .chg.up {color: var(--up);} .psx-mover .chg.down {color: var(--down);}

/* ---- sector chip grid ---- */
.psx-chip-grid {display: flex; flex-wrap: wrap; gap: 8px;}
.psx-chip {
    border: 1px solid var(--line); background: var(--card-bg); border-radius: 10px;
    padding: 8px 12px; min-width: 150px; flex: 1 1 150px;
}
.psx-chip .name {font-size: 0.8rem; font-weight: 700; color: var(--ink);}
.psx-chip .stat {font-size: 0.74rem; color: var(--sub); margin-top: 2px;}
.psx-chip .stat b {font-weight: 700;}
.psx-chip .stat .up {color: var(--up);} .psx-chip .stat .down {color: var(--down);}

div[data-testid="stMetric"] {
    background: var(--card-bg); backdrop-filter: blur(14px); border: 1px solid var(--line);
    border-radius: 12px; padding: 14px 16px 10px;
}
div[data-testid="stMetricLabel"] {font-weight: 600; color: var(--sub);}
div[data-testid="stMetricValue"] {color: var(--ink);}

.stTabs [data-baseweb="tab-list"] {gap: 4px; border-bottom: 1px solid var(--line);}
.stTabs [data-baseweb="tab"] {
    height: 42px; border-radius: 10px 10px 0 0; padding: 0 18px;
    font-weight: 600; color: var(--sub);
}
.stTabs [aria-selected="true"] {color: var(--teal) !important; background: var(--teal-light);}

div[data-testid="stExpander"] {
    border: 1px solid var(--line); border-radius: 10px; box-shadow: none; background: var(--card-bg);
}
.stAlert {border-radius: 10px;}
[data-testid="stDataFrame"] {border-radius: 10px; overflow: hidden;}
div.stButton > button {
    border-radius: 10px; font-weight: 700; border: 1px solid var(--line);
    background: var(--card-bg); color: var(--ink);
}
div.stButton > button[kind="primary"] {background: var(--teal); border-color: var(--teal); color: #06231C;}

/* ---- real bordered cards (st.container(border=True)) ---- */
div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 16px !important; border-color: var(--line) !important;
    background: var(--card-bg) !important; backdrop-filter: blur(14px);
    box-shadow: 0 4px 20px rgba(0,0,0,0.2);
}
.psx-panel-title {font-weight: 800; color: var(--ink); font-size: 0.98rem; margin-bottom: 8px;}

/* ---- stock hero (Stock Research tab) ---- */
.psx-stock-hero {
    display: flex; align-items: center; gap: 14px; padding: 16px 20px; margin-bottom: 14px;
    background: var(--card-bg); backdrop-filter: blur(14px); border: 1px solid var(--line);
    border-radius: 16px; box-shadow: 0 4px 20px rgba(0,0,0,0.25);
}
.psx-stock-hero .psx-avatar {width: 46px; height: 46px; font-size: 1rem;}
.psx-stock-hero .sym {font-size: 1.3rem; font-weight: 800; color: var(--ink);}
.psx-stock-hero .co {font-size: 0.86rem; color: var(--sub);}
.psx-stock-hero .right {margin-left: auto; text-align: right;}
.psx-stock-hero .price {font-size: 1.35rem; font-weight: 800; color: var(--ink);}
.psx-stock-hero .chg {font-size: 0.9rem; font-weight: 700;}
.psx-stock-hero .chg.up {color: var(--up);} .psx-stock-hero .chg.down {color: var(--down);}

/* ---- signal badge ---- */
.psx-badge {
    display: inline-block; font-size: 0.78rem; font-weight: 800; padding: 4px 12px;
    border-radius: 999px; letter-spacing: 0.02em;
}
.psx-badge.buy {background: var(--up-bg); color: var(--up);}
.psx-badge.sell {background: var(--down-bg); color: var(--down);}
.psx-badge.watch {background: var(--alert-bg); color: var(--alert);}
.psx-badge.neutral {background: rgba(255,255,255,0.06); color: var(--sub);}
.psx-badge.pending {background: rgba(255,255,255,0.04); color: #5B6673; font-style: italic;}
.psx-badge.grade-strong {background: var(--up-bg); color: var(--up); font-size: 1rem; padding: 6px 16px;}
.psx-badge.grade-weak {background: var(--down-bg); color: var(--down); font-size: 1rem; padding: 6px 16px;}
.psx-badge.grade-mid {background: var(--alert-bg); color: var(--alert); font-size: 1rem; padding: 6px 16px;}

/* ---- quick-pick symbol chips ---- */
div[data-testid="column"] div.stButton > button {padding: 4px 14px; height: 34px;}

/* ---- DSS evidence score gauge + confluence rows ---- */
.psx-score-hero {display: flex; align-items: center; gap: 24px; flex-wrap: wrap;}
.psx-score-num {font-size: 2.6rem; font-weight: 800; color: var(--ink); line-height: 1;}
.psx-score-sub {font-size: 0.8rem; color: var(--sub); margin-top: 4px;}
.psx-conf-row {
    display: flex; align-items: center; gap: 10px; padding: 8px 4px;
    border-bottom: 1px solid var(--line); font-size: 0.85rem;
}
.psx-conf-row:last-child {border-bottom: none;}
.psx-conf-row .bar-track {flex: 0 0 90px; height: 8px; border-radius: 4px; background: rgba(255,255,255,0.08); position: relative; overflow: hidden;}
.psx-conf-row .bar-fill {position: absolute; top: 0; bottom: 0; border-radius: 4px;}
.psx-conf-row .bar-fill.bullish {background: var(--up); left: 50%;}
.psx-conf-row .bar-fill.bearish {background: var(--down); right: 50%;}
.psx-conf-row .comp-name {flex: 1 1 auto; color: var(--ink); font-weight: 600;}
.psx-conf-row .comp-pts {flex: 0 0 56px; text-align: right; font-weight: 700;}
.psx-conf-row .comp-pts.up {color: var(--up);} .psx-conf-row .comp-pts.down {color: var(--down);}
.psx-conf-row .comp-detail {flex: 0 0 100%; font-size: 0.74rem; color: var(--sub); padding-left: 100px; margin-top: -2px;}
.psx-scenario-card {border-left: 4px solid var(--line); padding: 8px 0 8px 12px; margin-bottom: 8px;}
.psx-scenario-card.bullish {border-left-color: var(--up);}
.psx-scenario-card.bearish {border-left-color: var(--down);}
.psx-scenario-card.base {border-left-color: var(--sub);}

/* ---- range gauge (Day's Range / 52W / Invalidation-Target style slider) ---- */
.psx-gauge {position: relative; margin: 26px 0 10px;}
.psx-gauge .end-lbl {position: absolute; top: -24px; font-size: 0.7rem; font-weight: 700; color: var(--sub); line-height: 1.35;}
.psx-gauge .end-lbl b {display: block; font-size: 0.86rem;}
.psx-gauge .end-lbl.lo {left: 0;} .psx-gauge .end-lbl.lo b {color: var(--down);}
.psx-gauge .end-lbl.hi {right: 0; text-align: right;} .psx-gauge .end-lbl.hi b {color: var(--up);}
.psx-gauge .track {position: relative; height: 6px; border-radius: 3px;
    background: linear-gradient(90deg, var(--down) 0%, rgba(255,255,255,0.12) 50%, var(--up) 100%);}
.psx-gauge .dot {position: absolute; top: 50%; width: 14px; height: 14px; border-radius: 50%;
    background: var(--card-bg-solid); border: 3px solid var(--ink); transform: translate(-50%, -50%);
    box-shadow: 0 1px 4px rgba(0,0,0,0.5); z-index: 2;}
.psx-gauge .val-tag {position: absolute; bottom: 14px; transform: translateX(-50%);
    font-size: 0.74rem; font-weight: 800; color: var(--ink); background: var(--card-bg-solid);
    padding: 1px 7px; border-radius: 6px; border: 1px solid var(--line); white-space: nowrap; z-index: 3;}

/* ---- indicator verdict pill (RSI/MACD/Stoch-style colored badges) ---- */
.psx-ind-grid {display: flex; flex-wrap: wrap; gap: 8px; margin: 6px 0;}
.psx-ind-pill {display: flex; align-items: center; gap: 8px; padding: 7px 12px;
    border-radius: 10px; background: rgba(255,255,255,0.03); border: 1px solid var(--line); flex: 1 1 140px;}
.psx-ind-pill .lbl {font-size: 0.7rem; color: var(--sub); font-weight: 700;}
.psx-ind-pill .val {font-size: 0.88rem; font-weight: 800; color: var(--ink); margin-left: auto;}
.psx-ind-pill .tag {font-size: 0.66rem; font-weight: 800; padding: 2px 8px; border-radius: 999px;}
.psx-ind-pill .tag.buy {background: var(--up-bg); color: var(--up);}
.psx-ind-pill .tag.sell {background: var(--down-bg); color: var(--down);}
.psx-ind-pill .tag.neutral {background: rgba(255,255,255,0.06); color: var(--sub);}

/* ---- circular progress ring gauge (Market Health / Evidence Score) ---- */
.psx-ring-wrap {display: flex; align-items: center; gap: 20px; flex-wrap: wrap;}
.psx-ring {
    position: relative; width: 108px; height: 108px; border-radius: 50%; flex: 0 0 auto;
    display: flex; align-items: center; justify-content: center;
}
.psx-ring::before {
    content: ""; position: absolute; inset: 0; border-radius: 50%;
    background: conic-gradient(var(--ring-color, var(--teal)) calc(var(--ring-pct, 50) * 1%), rgba(255,255,255,0.08) 0);
    -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 12px), #000 calc(100% - 11px));
    mask: radial-gradient(farthest-side, transparent calc(100% - 12px), #000 calc(100% - 11px));
}
.psx-ring .ring-num {font-size: 1.7rem; font-weight: 800; color: var(--ink); z-index: 1; line-height: 1;}
.psx-ring .ring-sub {position: absolute; bottom: -20px; font-size: 0.68rem; color: var(--sub); font-weight: 700; white-space: nowrap;}
.psx-ring-stats {display: flex; flex-direction: column; gap: 10px;}
.psx-ring-stat {display: flex; align-items: center; gap: 10px;}
.psx-ring-stat .k {font-size: 0.76rem; color: var(--sub); font-weight: 700; min-width: 70px;}
.psx-ring-stat .v {font-size: 0.92rem; font-weight: 800;}
.psx-ring-stat .v.up {color: var(--up);} .psx-ring-stat .v.down {color: var(--down);}
.psx-ring-stat .v.alert {color: var(--alert);} .psx-ring-stat .v.info {color: var(--info);}

/* ---- rich stock card (screener/watchlist-style, Investify layout) ---- */
.psx-scard {
    padding: 14px 16px; margin-bottom: 10px;
    background: var(--card-bg); backdrop-filter: blur(14px); border: 1px solid var(--line);
    border-radius: 16px; box-shadow: 0 4px 20px rgba(0,0,0,0.25);
    transition: transform 0.15s ease, border-color 0.15s ease;
}
.psx-scard:hover {border-color: rgba(20,217,176,0.35); transform: translateY(-1px);}
.psx-scard .row1 {display: flex; align-items: center; gap: 12px;}
.psx-scard .psx-avatar {width: 40px; height: 40px; font-size: 0.86rem;}
.psx-scard .mid {flex: 1 1 auto; min-width: 0;}
.psx-scard .sym {font-weight: 800; color: var(--ink); font-size: 1rem;}
.psx-scard .co {font-size: 0.76rem; color: var(--sub); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}
.psx-scard .right {text-align: right; flex: 0 0 auto;}
.psx-scard .price {font-weight: 800; color: var(--ink); font-size: 1.02rem;}
.psx-scard .chg {font-size: 0.82rem; font-weight: 700; margin-top: 2px;}
.psx-scard .chg.up {color: var(--up);} .psx-scard .chg.down {color: var(--down);}
.psx-scard .row2 {display: flex; gap: 18px; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--line);}
.psx-scard .stat {font-size: 0.72rem; color: var(--sub);}
.psx-scard .stat b {display: block; font-size: 0.82rem; color: var(--ink); font-weight: 700; margin-top: 1px;}
.psx-scard .score-block {margin-left: auto; text-align: right;}
.psx-scard .score-block .sk {font-size: 0.68rem; color: var(--sub); font-weight: 700; letter-spacing: 0.04em;}
.psx-scard .score-block .sv {font-size: 1.15rem; font-weight: 800; color: var(--ink);}

/* ---- ENHANCED: pulse dot animation on LIVE badge ---- */
.psx-live-badge.on .dot {animation: psx-pulse 2s ease-in-out infinite;}
@keyframes psx-pulse {0%,100%{opacity:1;transform:scale(1)}50%{opacity:.5;transform:scale(1.4)}}

/* ---- ENHANCED: smoother card hover transitions ---- */
.psx-card, .psx-glass, .psx-idx-pill, div[data-testid="stVerticalBlockBorderWrapper"] {
    transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.15s ease;
}
.psx-card:hover, div[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: rgba(20,217,176,0.2) !important;
    box-shadow: 0 6px 28px rgba(0,0,0,0.35);
}

/* ---- ENHANCED: metric cards refinement ---- */
div[data-testid="stMetric"] {
    transition: border-color 0.2s ease, transform 0.15s ease;
    border-radius: 14px; padding: 16px 18px 12px;
}
div[data-testid="stMetric"]:hover {
    border-color: rgba(20,217,176,0.25) !important;
    transform: translateY(-1px);
}
div[data-testid="stMetricValue"] {font-size: 1.5rem !important; font-weight: 800 !important;}

/* ---- ENHANCED: section eyebrow with accent bar ---- */
.psx-section-eyebrow {
    position: relative; padding-left: 12px;
}
.psx-section-eyebrow::before {
    content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px;
    border-radius: 2px; background: var(--teal);
}

/* ---- ENHANCED: tab bar polish ---- */
.stTabs [data-baseweb="tab"] {
    transition: background 0.2s ease, color 0.2s ease;
    font-size: 0.88rem;
}
.stTabs [data-baseweb="tab"]:hover {
    background: rgba(20,217,176,0.06);
}

/* ---- ENHANCED: empty state styling ---- */
.psx-empty-state {
    text-align: center; padding: 28px 20px; color: var(--sub);
    font-size: 0.88rem; border: 1px dashed rgba(255,255,255,0.1);
    border-radius: 14px; margin: 10px 0;
}
.psx-empty-state .icon {font-size: 2rem; margin-bottom: 8px; display: block; opacity: 0.5;}
.psx-empty-state .msg {font-weight: 600;}

/* ---- ENHANCED: quick-pick symbol chips (horizontal flow) ---- */
.psx-symbol-chips {display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0 14px;}
.psx-symbol-chips button, div[data-testid="column"] div.stButton > button {
    padding: 6px 16px !important; height: 36px !important; font-size: 0.82rem !important;
    border-radius: 999px !important; font-weight: 700 !important;
    transition: all 0.15s ease !important;
}

/* ---- ENHANCED: scrollbar styling ---- */
::-webkit-scrollbar {width: 6px; height: 6px;}
::-webkit-scrollbar-track {background: transparent;}
::-webkit-scrollbar-thumb {background: rgba(255,255,255,0.12); border-radius: 3px;}
::-webkit-scrollbar-thumb:hover {background: rgba(255,255,255,0.2);}

/* ---- ENHANCED: dataframe improvements ---- */
[data-testid="stDataFrame"] {
    border-radius: 12px !important; overflow: hidden;
    border: 1px solid var(--line) !important;
}

/* ---- ENHANCED: info/warning/error boxes ---- */
.stAlert {border-radius: 12px !important; border: none !important;}
div[data-testid="stNotification"] {border-radius: 12px !important;}

/* ---- ENHANCED: header brand polish ---- */
.psx-brand .name {
    background: linear-gradient(135deg, var(--ink) 0%, var(--teal) 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    background-clip: text;
}
.psx-topbar {padding: 6px 4px 20px; margin-bottom: 22px;}
.psx-live-badge {font-size: 0.72rem; letter-spacing: 0.04em; text-transform: uppercase;}

/* ---- ENHANCED: responsive mobile fixes ---- */
@media (max-width: 768px) {
    .block-container {padding-top: 0.8rem; padding-bottom: 1rem;}
    .psx-topbar {flex-direction: column; align-items: flex-start; gap: 8px;}
    .psx-brand .name {font-size: 1.1rem;}
    .psx-brand .tagline {font-size: 0.72rem;}
    .psx-section-title {font-size: 1.1rem;}
    .psx-stock-hero {flex-direction: column; align-items: flex-start; gap: 10px; padding: 14px 16px;}
    .psx-stock-hero .right {margin-left: 0; text-align: left;}
    .psx-ring-wrap {flex-direction: column; align-items: center;}
    div[data-testid="stMetricValue"] {font-size: 1.2rem !important;}
}
</style>
""", unsafe_allow_html=True)


def _signal_kind(text):
    t = (text or "").upper()
    if any(k in t for k in ("BUY", "BULL", "POSITIVE", "ACCUM")):
        return "buy"
    if any(k in t for k in ("SELL", "BEAR", "NEGATIVE", "DISTRIB")):
        return "sell"
    if any(k in t for k in ("WATCH", "TRIGGER", "NEUTRAL MIXED")):
        return "watch"
    return "neutral"


def _badge(text):
    if not text:
        return ""
    return f'<span class="psx-badge {_signal_kind(text)}">{text}</span>'


_DSS_BULLISH_BUCKETS = ("top_10_strongest_buy_setups", "top_10_accumulation_setups",
                        "top_10_reaccumulation_setups", "top_10_breakout_setups")
_DSS_BEARISH_BUCKETS = ("top_10_distribution_warnings", "top_10_markdown_avoid")


def _compute_consensus(sr, br):
    """Cross-reference DSS's named buckets against psx_brain's independent
    verdicts to find symbols BOTH engines read the same way (higher-conviction
    agreement) and symbols where they actively disagree (worth investigating,
    not a bug to hide). Deliberately does NOT blend their scores into one
    number — that would fabricate a combined metric neither engine's own
    methodology supports. Returns None if either scan isn't loaded yet."""
    if not (isinstance(sr, dict) and "top_10_strongest_buy_setups" in sr):
        return None
    if not (isinstance(br, dict) and isinstance(br.get("ranked"), list)):
        return None

    dss_bull, dss_bear = {}, {}
    for key in _DSS_BULLISH_BUCKETS:
        for item in sr.get(key, []):
            dss_bull[item["symbol"]] = item
    for key in _DSS_BEARISH_BUCKETS:
        for item in sr.get(key, []):
            dss_bear[item["symbol"]] = item

    brain_bull, brain_bear = {}, {}
    for item in br.get("ranked", []):
        sym = item.get("symbol")
        if not sym:
            continue
        cls = (item.get("class") or item.get("verdict") or "").lower()
        if "buy" in cls:
            brain_bull[sym] = item
        elif "sell" in cls or "avoid" in cls:
            brain_bear[sym] = item

    agree_buy = [(s, dss_bull[s], brain_bull[s]) for s in dss_bull if s in brain_bull]
    agree_avoid = [(s, dss_bear[s], brain_bear[s]) for s in dss_bear if s in brain_bear]
    disagree = ([(s, dss_bull[s], brain_bear[s], "DSS bullish · psx_brain bearish") for s in dss_bull if s in brain_bear]
                + [(s, dss_bear[s], brain_bull[s], "DSS bearish · psx_brain bullish") for s in dss_bear if s in brain_bull])
    return {"agree_buy": agree_buy, "agree_avoid": agree_avoid, "disagree": disagree}


def _initials(symbol):
    s = "".join(ch for ch in (symbol or "") if ch.isalpha())
    return (s[:2] or "??").upper()


def _fmt_vol(v):
    try:
        v = float(v)
    except Exception:
        return "—"
    if v >= 1_000_000:
        return f"{v/1_000_000:.2f}M"
    if v >= 1_000:
        return f"{v/1_000:.1f}K"
    return f"{v:.0f}"


def _range_gauge_html(lo, hi, val, lo_label="Low", hi_label="High", fmt=None):
    """Visual range slider — Investify-style Day's Range/52-Week Range gauge:
    colored low/high endpoints, a dot at the current value's position, and a
    floating label showing the exact value above the dot. Returns "" (renders
    nothing) if any input isn't a real number, rather than a broken gauge."""
    try:
        lo_f, hi_f, val_f = float(lo), float(hi), float(val)
    except (TypeError, ValueError):
        return ""
    pct = 50.0 if hi_f == lo_f else max(2.0, min(98.0, (val_f - lo_f) / (hi_f - lo_f) * 100))
    fmt = fmt or (lambda x: f"{x:,.2f}")
    return (f'<div class="psx-gauge">'
            f'<div class="end-lbl lo">{lo_label}<b>{fmt(lo_f)}</b></div>'
            f'<div class="end-lbl hi">{hi_label}<b>{fmt(hi_f)}</b></div>'
            f'<div class="val-tag" style="left:{pct}%;">{fmt(val_f)}</div>'
            f'<div class="track"><div class="dot" style="left:{pct}%;"></div></div>'
            f'</div>')


def _rsi_verdict(rsi):
    if rsi is None: return "neutral", "—"
    if rsi >= 70: return "sell", "OVERBOUGHT"
    if rsi <= 30: return "buy", "OVERSOLD"
    return "neutral", "NEUTRAL"


def _macd_verdict(hist):
    if hist is None: return "neutral", "—"
    return ("buy", "BULLISH") if hist > 0 else ("sell", "BEARISH") if hist < 0 else ("neutral", "FLAT")


def _adx_verdict(adx):
    if adx is None: return "neutral", "—"
    return ("buy", "TRENDING") if adx >= 25 else ("neutral", "RANGE-BOUND")


def _ind_pill_html(label, value, kind, tag):
    val_str = f"{value:.1f}" if isinstance(value, (int, float)) else (value if value is not None else "—")
    return (f'<div class="psx-ind-pill"><span class="lbl">{label}</span>'
            f'<span class="val">{val_str}</span><span class="tag {kind}">{tag}</span></div>')


_RING_COLORS = {"up": "var(--up)", "down": "var(--down)", "alert": "var(--alert)",
                "info": "var(--info)", "teal": "var(--teal)"}


def _ring_html(value, max_value=100, sub_label="", color="teal", size=108):
    """Circular progress-ring gauge (Market Health / Evidence Score style) —
    pure CSS conic-gradient, no chart library needed. `value`/`max_value`
    drive the fill percentage; the number shown is `value` itself, not a
    rescaled percentage, so a caller passing an already-meaningful 0-100
    score (e.g. breadth_pct, evidence_score) shows that real number."""
    try:
        pct = max(0.0, min(100.0, float(value) / float(max_value) * 100))
        num_str = f"{value:.0f}" if isinstance(value, (int, float)) else str(value)
    except (TypeError, ValueError, ZeroDivisionError):
        pct, num_str = 0.0, "—"
    ring_color = _RING_COLORS.get(color, color)
    style = f"--ring-pct:{pct};--ring-color:{ring_color};width:{size}px;height:{size}px;"
    return (f'<div class="psx-ring" style="{style}"><span class="ring-num">{num_str}</span>'
            + (f'<span class="ring-sub">{sub_label}</span>' if sub_label else "") + '</div>')


def _scard_html(symbol, company, price, pct, hi=None, lo=None, volume=None,
                 score=None, score_label="SCORE", badge_text=None):
    """Rich Investify-style stock card: avatar, symbol/company, price/change,
    a High/Low/Volume stat row, and a score block with an optional signal
    badge — used for short, curated lists where the visual card treatment
    earns its keep (longer lists stay as st.dataframe for sort/search/scale,
    see the Screener tab's own comment on that tradeoff)."""
    cls = "up" if (pct or 0) >= 0 else "down"
    arrow = "▲" if (pct or 0) >= 0 else "▼"
    price_str = f"{price:,.2f}" if isinstance(price, (int, float)) else (price or "—")
    stats = []
    if hi is not None or lo is not None:
        hi_s = f"{hi:,.2f}" if isinstance(hi, (int, float)) else (hi or "—")
        lo_s = f"{lo:,.2f}" if isinstance(lo, (int, float)) else (lo or "—")
        stats.append(f'<div class="stat">High<b>{hi_s}</b></div>')
        stats.append(f'<div class="stat">Low<b>{lo_s}</b></div>')
    if volume is not None:
        stats.append(f'<div class="stat">Volume<b>{_fmt_vol(volume)}</b></div>')
    score_html = ""
    if score is not None:
        badge_html = f'<span class="psx-badge {_signal_kind(badge_text)}" style="margin-top:4px;display:inline-block;">{badge_text}</span>' if badge_text else ""
        score_html = (f'<div class="score-block"><div class="sk">{score_label}</div>'
                      f'<div class="sv">{score:.0f}</div>{badge_html}</div>')
    return (
        f'<div class="psx-scard"><div class="row1">'
        f'<div class="psx-avatar">{_initials(symbol)}</div>'
        f'<div class="mid"><div class="sym">{symbol}</div><div class="co">{company or ""}</div></div>'
        f'<div class="right"><div class="price">{price_str}</div>'
        f'<div class="chg {cls}">{arrow} {abs(pct or 0):.2f}%</div></div></div>'
        f'<div class="row2">{"".join(stats)}{score_html}</div></div>'
    )


_EVENT_MARKER_STYLE = {
    # accumulation — below the bar, teal/up-colored
    "PS": ("triangle-up", "#0D9488", "below"), "SC": ("triangle-up", "#0D9F6E", "below"),
    "AR": ("circle", "#64748B", "above"), "ST": ("circle", "#64748B", "below"),
    "SPRING": ("star", "#0D9F6E", "below"), "TEST": ("diamond", "#0D9F6E", "below"),
    "SOS": ("triangle-up", "#0D9F6E", "below"), "LPS": ("triangle-up", "#0D9488", "below"),
    # distribution — above the bar, red/down-colored
    "PSY": ("triangle-down", "#DC2626", "above"), "BC": ("triangle-down", "#B91C1C", "above"),
    "UT": ("star", "#DC2626", "above"), "SOW": ("triangle-down", "#B91C1C", "above"),
    "LPSY": ("triangle-down", "#DC2626", "above"),
}


def build_wyckoff_chart(ohlc, wyckoff_events=None, support=None, resistance=None, title=""):
    """Candlesticks + volume, with real Wyckoff event markers (from
    /wyckoff-events — SC/AR/ST/Spring/Test/SOS/LPS and PSY/BC/UT/SOW/LPSY)
    and the current support/resistance band overlaid. Dashboard Page 3 of
    the source framework — was entirely missing from the app before this."""
    df = pd.DataFrame(ohlc)
    if df.empty:
        return None
    df["date"] = pd.to_datetime(df["trade_date"])

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25],
                        vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(x=df["date"], open=df["open"], high=df["high"],
                                  low=df["low"], close=df["close"], name="Price",
                                  increasing_line_color="#0D9F6E", decreasing_line_color="#DC2626"),
                  row=1, col=1)
    vol_colors = ["#0D9F6E" if c >= o else "#DC2626" for c, o in zip(df["close"], df["open"])]
    fig.add_trace(go.Bar(x=df["date"], y=df["volume"], name="Volume", marker_color=vol_colors,
                         opacity=0.5), row=2, col=1)

    if support:
        fig.add_hline(y=support, line_dash="dot", line_color="#0D9F6E", opacity=0.6,
                      annotation_text=f"Support {support}", annotation_position="right", row=1, col=1)
    if resistance:
        fig.add_hline(y=resistance, line_dash="dot", line_color="#DC2626", opacity=0.6,
                      annotation_text=f"Resistance {resistance}", annotation_position="right", row=1, col=1)

    if wyckoff_events:
        for seq_key in ("accumulation", "distribution"):
            for ev in (wyckoff_events.get(seq_key, {}) or {}).get("events", []):
                code = ev.get("event")
                style = _EVENT_MARKER_STYLE.get(code)
                if not style or not ev.get("date"):
                    continue
                symbol, color, pos = style
                try:
                    ev_date = pd.to_datetime(ev["date"])
                    row = df[df["date"] == ev_date]
                    y = (row["low"].iloc[0] * 0.985 if pos == "below" else row["high"].iloc[0] * 1.015) \
                        if not row.empty else ev.get("price")
                except Exception:
                    y = ev.get("price")
                fig.add_trace(go.Scatter(x=[ev.get("date")], y=[y], mode="markers+text",
                                         marker=dict(symbol=symbol, size=13, color=color,
                                                     line=dict(width=1, color="white")),
                                         text=[code], textposition="top center" if pos == "above" else "bottom center",
                                         textfont=dict(size=10, color=color), name=ev.get("name", code),
                                         showlegend=False, hovertext=f"{ev.get('name')} — {ev.get('date')}"),
                              row=1, col=1)

    fig.update_layout(title=title, height=520, margin=dict(l=10, r=10, t=40, b=10),
                      xaxis_rangeslider_visible=False, showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(size=11))
    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)
    return fig


@st.cache_resource
def _http_session():
    """One pooled connection (keep-alive, no repeat TCP/TLS handshake) per
    container process, reused across every _get()/_post() call and every
    rerun -- a bare module-level `requests.get()` opens a fresh connection
    every time, which adds up over the dozens of backend calls one page
    render makes, especially against the embedded-backend's own localhost
    round trip on every rerun."""
    s = requests.Session()
    adapter = requests.adapters.HTTPAdapter(pool_connections=20, pool_maxsize=20)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    return s


@st.cache_data(ttl=60)
def _get(path, **params):
    try:
        r = _http_session().get(f"{BACKEND}{path}", params=params, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"status": "error", "reason": f"{type(e).__name__}: {e}"}


@st.cache_data(ttl=1800, show_spinner=False)
def _get_ranked_opportunities(limit=40):
    """Dedicated 30-min cache for /ranked-opportunities only (the generic
    _get stays at 60s). This endpoint walks every liquid symbol and reads
    daily_ohlc per symbol, so repeated Streamlit reruns must not re-hit it.
    Raises on failure on purpose: st.cache_data does not cache exceptions,
    whereas an error dict from _get() would be cached for the full 30 min."""
    r = _http_session().get(f"{BACKEND}/ranked-opportunities", params={"limit": limit}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def _post(path, **params):
    try:
        r = _http_session().post(f"{BACKEND}{path}", params=params, timeout=60)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"status": "error", "reason": f"{type(e).__name__}: {e}"}


def _session_cache(key, fetcher, ttl=300):
    """Session-state cache with TTL. Re-fetches via `fetcher()` when the key
    is missing or older than `ttl` seconds. Keeps the session_state caching
    (so data persists across reruns/button clicks) but adds automatic refresh
    so data doesn't go stale for the entire session."""
    ts_key = f"_ts_{key}"
    now = time.time()
    if key not in st.session_state or now - st.session_state.get(ts_key, 0) > ttl:
        st.session_state[key] = fetcher()
        st.session_state[ts_key] = now
    return st.session_state[key]


def _backend_port_open():
    import socket
    try:
        with socket.create_connection(("127.0.0.1", 8000), timeout=2):
            return True
    except OSError:
        return False


def _backend_up():
    for _attempt in range(3):
        try:
            r = requests.get(f"{BACKEND}/health", timeout=5)
            if r.ok:
                return True
        except Exception:
            pass
        if _EMBED_BACKEND and _attempt < 2:
            time.sleep(2)
    # Last resort: if embedded backend was supposed to start but didn't,
    # try starting it now (cache_resource may have returned True from a
    # previous hot-reload where the thread was still alive but has since died)
    _started_at = float(os.environ.get("PSX_EMBED_STARTED_AT", "0") or 0)
    if _EMBED_BACKEND and (_backend_port_open() or time.time() - _started_at < 180):
        # Something still owns :8000 -- the backend is alive but busy (e.g. a
        # long scan on its event loop), not dead. Starting another one here
        # re-ran its whole startup (DB self-test write, background scans)
        # each time, multiplying Turso usage; wait for it instead.
        for _ in range(3):
            try:
                if requests.get(f"{BACKEND}/health", timeout=10).ok:
                    return True
            except Exception:
                pass
        return False
    if _EMBED_BACKEND:
        try:
            _ensure_embedded_backend.clear()
            _ensure_embedded_backend(version=_BACKEND_VERSION)
            r = requests.get(f"{BACKEND}/health", timeout=5)
            return r.ok
        except Exception:
            return False
    return False


@st.cache_data(ttl=6 * 3600)
def _company_names():
    """{SYMBOL: official name} from PSX's own directory, via the backend."""
    r = _get("/company-names")
    return {k: (v or {}).get("name") for k, v in r.get("names", {}).items()}


def _with_company(df, symbol_col="symbol"):
    """Insert a 'company' column right after the symbol column, using PSX's
    official name directory. Symbols with no match keep their bare ticker
    rather than a blank cell — never fabricates a name."""
    if symbol_col not in df.columns:
        return df
    names = _company_names()
    df = df.copy()
    company = df[symbol_col].map(lambda s: names.get(str(s).upper()) or "")
    pos = df.columns.get_loc(symbol_col) + 1
    df.insert(pos, "company", company)
    return df


_BULLISH_DSS_ACTIONS = {"STRONG BUY", "BUY", "ACCUMULATE"}
_BEARISH_DSS_ACTIONS = {"STRONG SELL / AVOID", "SELL / REDUCE", "AVOID"}


def _action_badge(action):
    """Color-codes a DSS `final_action` value for display (🟢 bullish /
    🔴 bearish / ⚪ neutral-or-watch) without collapsing the original label
    — STRONG BUY still reads as STRONG BUY, just with a color cue in front."""
    a = str(action or "").strip().upper()
    if a in _BULLISH_DSS_ACTIONS:
        return f"🟢 {action}"
    if a in _BEARISH_DSS_ACTIONS:
        return f"🔴 {action}"
    return f"⚪ {action}" if action else action


def _grade_badge(grade):
    """Color-codes a confidence letter grade (A+/A/B/C/D/F). ProgressColumn
    can't render a non-numeric letter grade, so this uses the same emoji
    color cue as _action_badge for a comparable visual hierarchy instead."""
    g = str(grade or "").strip().upper()
    if g in ("A+", "A"):
        return f"🟢 {grade}"
    if g in ("B", "C"):
        return f"🟡 {grade}"
    if g in ("D", "F"):
        return f"🔴 {grade}"
    return grade


def _render_watchlist_section(key_prefix, show_token_input=True):
    """Shared by the Home and Screener tabs -- the curated ~90-symbol
    watchlist the backend refreshes every 30 min during PSX trading hours
    (see backend/app.py's _watchlist_refresh_loop), shown here as a
    click-to-open ranked table matching the pattern used by the other
    ranking tables (Consensus, DSS buckets, Conviction) elsewhere in this
    file.

    show_token_input=False (Home tab, see CHANGE 1): skips rendering the
    admin-token widget itself, but the force-refresh button below still
    works -- every admin-token widget in the app shares one synced value
    via _SYNC_GROUPS["admin_token"] (see _sync_cb), and
    f"watchlist_token_{key_prefix}" is pre-seeded into session_state by
    _SYNC_DEFAULTS at module load regardless of whether its own widget
    ever renders. So reading it directly here picks up whatever token was
    entered elsewhere (e.g. the More tab), with no functionality lost."""
    st.markdown('<div class="psx-section-eyebrow">WATCHLIST</div>'
                '<div class="psx-section-title">🎯 Watchlist</div>', unsafe_allow_html=True)
    st.caption("89 curated symbols · refreshed every 30 min during market hours · click a row to research")
    if show_token_input:
        with st.expander("Admin settings", expanded=False):
            wl_token = _admin_token_input(f"watchlist_token_{key_prefix}")
    else:
        wl_token = st.session_state.get(f"watchlist_token_{key_prefix}", "")
    if st.button("Refresh watchlist now (89 symbols)", type="secondary", key=f"wl_refresh_btn_{key_prefix}"):
        params = {"force": "true"}
        if wl_token:
            params["token"] = wl_token
        kickoff = requests.get(f"{BACKEND}/watchlist/scan", params=params, timeout=30).json()
        if kickoff.get("status") == "forbidden":
            st.error(kickoff.get("reason"))
        elif kickoff.get("_background_refresh_running"):
            st.toast("Watchlist refresh started in the background — reload this section in a "
                     "minute or two for the fresh result.", icon="🔄")
    wl = _get("/watchlist/scan")
    if not isinstance(wl, dict) or wl.get("status") != "ok":
        st.markdown('<div class="psx-empty-state"><span class="icon">📊</span>'
                    '<span class="msg">Watchlist populates during market hours (Mon-Thu 09:30-15:30 PKT)</span></div>',
                    unsafe_allow_html=True)
        return
    age = wl.get("age_seconds")
    age_str = f"{int(age // 60)} min ago" if isinstance(age, (int, float)) else "—"
    results = wl.get("results") or {}
    rows = []
    for sym in wl.get("symbols") or []:
        r = results.get(sym) or {}
        if r.get("status") != "ok":
            continue
        q = r.get("quote") or {}
        rows.append({"symbol": sym, "price": q.get("price"), "chg %": q.get("pct"),
                     "evidence score": r.get("evidence_score"), "grade": _grade_badge(r.get("confidence_grade")),
                     "action": _action_badge(r.get("final_action"))})
    if not rows:
        st.markdown('<div class="psx-empty-state"><span class="icon">⏳</span>'
                    '<span class="msg">Scan completed but no results yet — data populates during next trading session</span></div>',
                    unsafe_allow_html=True)
        return
    st.caption(f"Last refreshed {age_str} · {len(rows)}/{len(wl.get('symbols') or [])} symbols with a result")
    wdf = pd.DataFrame(rows).sort_values("evidence score", ascending=False, na_position="last")
    watchlist_col_cfg = {
        "evidence score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f"),
        "price": st.column_config.NumberColumn(format="%.2f"),
        "chg %": st.column_config.NumberColumn(format="%.2f%%"),
    }

    with st.expander(f"All {len(rows)} watchlist symbols"):
        wsel = st.dataframe(
            wdf, use_container_width=True, height=380, hide_index=True,
            on_select="rerun", selection_mode="single-row", key=f"watchlist_table_{key_prefix}",
            column_config=watchlist_col_cfg)
        wrows = wsel.selection.rows if wsel and wsel.selection else []
        if wrows:
            st.session_state.research_symbol = wdf.iloc[wrows[0]]["symbol"]
            st.toast(f"Opened {st.session_state.research_symbol} in Stock Research →", icon="🎯")


_backend_ok = _backend_up()
st.markdown(
    '<div class="psx-topbar"><div class="psx-brand">'
    '<div class="mark">📈</div><div><div class="name">PSX Intelligence</div>'
    '<div class="tagline">Live technicals, fundamentals, driver-exposure & news for the Pakistan Stock Exchange</div>'
    '</div></div>'
    + (f'<div class="psx-live-badge on"><span class="dot"></span>LIVE</div>'
       if _backend_ok else
       f'<div class="psx-live-badge off"><span class="dot"></span>OFFLINE</div>')
    + '</div>',
    unsafe_allow_html=True,
)

if not _backend_ok:
    st.error(
        f"Cannot reach the backend at {BACKEND}. Start it first:\n\n"
        "```bash\ncd backend && uvicorn app:app --reload\n```\n\n"
        "Or set PSX_BACKEND to point at a running instance."
    )
    st.stop()

# Filter widgets that mirror each other across tabs (min volume, scan limit,
# admin token) share one value each. Streamlit only honors a widget's `value=`
# argument the FIRST time its key is created — every rerun after that, the
# widget's own persisted state wins over `value=`, so a plain "read shared,
# write shared" pattern silently stops syncing after the first edit. The fix:
# on_change callbacks that, the instant one widget changes, overwrite every
# sibling widget's session_state entry directly — so next render each sibling
# reads its own now-updated key, no `value=` override needed.
_SYNC_GROUPS = {
    "min_volume": ["home_min_vol", "op_vol", "al_vol"],
    "limit": ["op_limit", "al_limit", "bf_limit"],
    "admin_token": ["scan_token", "al_token", "dssscan_token", "more_admin_token",
                    "watchlist_token_home", "watchlist_token_screener", "patterns_scan_token",
                    "morning_star_scan_token"],
}
_SYNC_DEFAULTS = {"home_min_vol": 50_000, "op_vol": 50_000, "al_vol": 50_000,
                  "op_limit": 50, "al_limit": 50, "bf_limit": 50,
                  "scan_token": "", "al_token": "", "dssscan_token": "", "more_admin_token": "",
                  "watchlist_token_home": "", "watchlist_token_screener": "", "patterns_scan_token": "",
                  "morning_star_scan_token": ""}
for _k, _v in _SYNC_DEFAULTS.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v


def _sync_cb(group, source_key):
    def _cb():
        val = st.session_state[source_key]
        for k in _SYNC_GROUPS[group]:
            st.session_state[k] = val
    return _cb


def _admin_token_input(key):
    """Admin token field synced across every tab that needs one (Screener scan,
    Pulse alerts, More backfill-bulk) — enter it once, it's filled in everywhere,
    since PSX_ADMIN_TOKEN is one value per backend, not per-panel."""
    return st.text_input("Admin token (if set on backend)", type="password", key=key,
                          on_change=_sync_cb("admin_token", key))


st.session_state.setdefault("research_symbol", "OGDC")
_gs_col, _gs_btn_col = st.columns([3, 1])
with _gs_col:
    _gs_query = st.text_input("Search symbol or company", value="",
                               key="global_symbol_search", label_visibility="collapsed",
                               placeholder="🔎 Search any symbol or company name...")
_gs_matches = []
if _gs_query.strip():
    _gs_q = _gs_query.strip().lower()
    for _gs_sym, _gs_name in _company_names().items():
        if _gs_q in _gs_sym.lower() or (_gs_name and _gs_q in _gs_name.lower()):
            _gs_matches.append((_gs_sym, _gs_name or ""))
    _gs_matches = _gs_matches[:8]
if _gs_matches:
    _gs_options = [f"{s} — {n}" if n else s for s, n in _gs_matches]
    with _gs_col:
        _gs_pick = st.selectbox("Results", _gs_options, key="global_symbol_search_pick",
                                 label_visibility="collapsed")
    with _gs_btn_col:
        if st.button("→ Research", key="global_symbol_search_go", use_container_width=True):
            st.session_state.research_symbol = _gs_pick.split(" — ")[0].strip()
            st.rerun()
elif _gs_query.strip():
    with _gs_btn_col:
        st.caption("No matches")

_health_banner = _session_cache("_global_health_check", lambda: _get("/health"), ttl=60)
_health_db = _health_banner.get("database", {}) if isinstance(_health_banner, dict) else {}
if _health_db.get("on_local_fallback"):
    st.error("⚠️ **Database fallback active** — Turso is configured but currently unreachable, "
             "so this app is serving an empty, non-persistent local database. Pattern scans, "
             "screener, and history will show \"no data\" until this clears on its own "
             "(auto-retries every 30s) — see More → Status → Backend Health for details.")
elif _health_banner.get("status") == "error":
    st.warning(f"⚠️ Backend unreachable: {_health_banner.get('reason')} — data below may be stale or missing.")

tab_home, tab_intraday, tab_screener, tab_pulse, tab_dss, tab_patterns, tab_breakouts, tab_chart_patterns, tab_more = st.tabs(
    ["🏠 Home", "⚡ Intraday", "🔍 Screener", "📰 Pulse", "🎯 Stock Research", "🕯️ Patterns", "🚀 Breakouts",
     "📐 Chart Patterns", "⚙️ More"]
)


def _day_range_bar_html(open_v, high_v, low_v, close_v):
    """CHANGE 2: honest day-range indicator for one index card -- a
    horizontal low->high track with a dot marking where today's close
    sits. /live-market only has daily OHLCV (confirmed: psx_live.py's
    index_snapshot() fetches limit=1 daily klines), so this deliberately
    does NOT pretend to be an intraday sparkline. Falls back to a flat
    grey line (never an error, never empty space) if any of the four
    values is missing or the range is degenerate (high <= low)."""
    try:
        o, h, l, c = float(open_v), float(high_v), float(low_v), float(close_v)
        if h <= l:
            raise ValueError("degenerate range")
    except (TypeError, ValueError):
        return ('<div class="idx-range"><svg viewBox="0 0 100 12" preserveAspectRatio="none">'
                '<line x1="2" y1="6" x2="98" y2="6" class="idx-range-flat"/></svg></div>')
    pos = max(2.0, min(98.0, (c - l) / (h - l) * 96 + 2))
    color_cls = "up" if c > o else "down" if c < o else "flat"
    return (
        '<div class="idx-range"><svg viewBox="0 0 100 12" preserveAspectRatio="none">'
        '<line x1="2" y1="6" x2="98" y2="6" class="idx-range-track"/>'
        f'<circle cx="{pos:.1f}" cy="6" r="4" class="idx-range-dot {color_cls}"/>'
        '</svg></div>'
    )


def _rank_label(i):
    return ["🥇", "🥈", "🥉"][i] if i < 3 else str(i + 1)


def _rr_label(v, coloured=False):
    try:
        f = float(v)
        label = f"{f:.1f}×"
        if not coloured:
            return label
        if f >= 1.5:
            colour = "green"
        elif f >= 1.0:
            colour = "orange"
        else:
            colour = "red"
        return f'<span style="color:{colour}">{label}</span>'
    except (TypeError, ValueError):
        return "—"


def _colour_rr(val):
    try:
        f = float(str(val).replace("×", ""))
        if f >= 1.5:
            return "color: rgba(34,197,94,1)"
        elif f >= 1.0:
            return "color: rgba(234,179,8,1)"
        else:
            return "color: rgba(240,71,91,1)"
    except Exception:
        return ""


def _safe_rr(entry, stop, target):
    try:
        rr = (target - entry) / (entry - stop)
        return rr if (entry - stop) != 0 else None
    except (TypeError, ValueError, ZeroDivisionError):
        return None


# ---------------------------------------------------------------- Home ----
with tab_home:
    lm = _get("/live-market")
    idx = (lm.get("indices") or {}) if isinstance(lm, dict) else {}
    if idx:
        pills = []
        for name, d in idx.items():
            chg = d.get("chg_pct")
            close_v = d.get("close")
            close_str = f"{close_v:,.2f}" if isinstance(close_v, (int, float)) else "—"
            pts = None
            if isinstance(close_v, (int, float)) and chg is not None:
                pts = close_v - close_v / (1 + chg / 100)
            cls = "up" if (chg or 0) >= 0 else "down"
            arrow = "▲" if (chg or 0) >= 0 else "▼"
            pts_str = f"{pts:+,.1f} " if pts is not None else ""
            range_html = _day_range_bar_html(d.get("open"), d.get("high"), d.get("low"), close_v)
            pills.append(
                f'<div class="psx-idx-pill"><div class="lbl">{name}</div>'
                f'<div class="val">{close_str}</div>'
                f'<div class="chg {cls}">{arrow} {pts_str}({abs(chg):.2f}%)</div>'
                f'{range_html}</div>'
                if chg is not None else
                f'<div class="psx-idx-pill"><div class="lbl">{name}</div>'
                f'<div class="val">{close_str}</div>{range_html}</div>'
            )
        st.markdown(f'<div class="psx-idx-row">{"".join(pills)}</div>', unsafe_allow_html=True)

    # CHANGE 8: market breadth stats. _bs_asr is also fetched again inside
    # _feed_col below -- both are cache-reads on the backend (no fresh scan
    # triggered), so this is an extra round-trip, not an extra scan.
    _bs_asr = _get("/patterns/all-scan")
    _bs_asr_ok = isinstance(_bs_asr, dict) and _bs_asr.get("status") == "ok"
    _bs_hits = (_bs_asr.get("hits") or []) if _bs_asr_ok else []
    _bs_bulls = sum(1 for h in _bs_hits if h.get("direction") == "bullish")
    _bs_bears = sum(1 for h in _bs_hits if h.get("direction") == "bearish")
    _bs_rr_vals = [h["risk_reward_measured"] for h in _bs_hits
                   if h.get("risk_reward_measured") is not None]

    _bs_wl = _get("/watchlist/scan")
    _bs_wl_ok = isinstance(_bs_wl, dict) and _bs_wl.get("status") == "ok"
    _bs_adv = _bs_dec = 0
    if _bs_wl_ok:
        _bs_results = _bs_wl.get("results") or {}
        for _bs_sym in _bs_wl.get("symbols") or []:
            _bs_pct = ((_bs_results.get(_bs_sym) or {}).get("quote") or {}).get("pct")
            if _bs_pct is None:
                continue
            if _bs_pct > 0:
                _bs_adv += 1
            elif _bs_pct < 0:
                _bs_dec += 1

    _stat_col1, _stat_col2, _stat_col3, _stat_col4 = st.columns(4)
    with _stat_col1:
        st.metric("Signals Today", str(len(_bs_hits)) if _bs_asr_ok else "—",
                   delta=f"↑{_bs_bulls} bull · ↓{_bs_bears} bear" if _bs_asr_ok else None)
    with _stat_col2:
        _ad_delta = (_bs_adv - _bs_dec) if _bs_wl_ok else None
        st.metric("Advancers / Decliners", f"{_bs_adv} / {_bs_dec}" if _bs_wl_ok else "—",
                   delta=f"Net {_ad_delta:+d}" if _ad_delta is not None else None)
    with _stat_col3:
        st.metric("Top Win Rate", "53.9%",
                   delta="Morning Star · 5yr", delta_color="off")
    with _stat_col4:
        st.metric("Avg R:R",
                   f"{(sum(_bs_rr_vals) / len(_bs_rr_vals)):.1f}×" if _bs_rr_vals else "—",
                   delta="Today's signals" if _bs_rr_vals else None, delta_color="off")

    _feed_col, _news_col = st.columns([2, 1])
    with _feed_col:
        st.markdown("### 🔔 Live Signal Feed")
        asr = _get("/patterns/all-scan")
        if not asr or asr.get("status") != "ok" or not asr.get("hits"):
            st.markdown('<div class="psx-empty-state"><span class="icon">🔔</span>'
                        '<span class="msg">No signals yet — scans refresh every 15 min during market hours</span></div>',
                        unsafe_allow_html=True)
        else:
            _feed_rows = []
            for h in asr["hits"]:
                _feed_rows.append({
                    "Symbol": h.get("symbol"),
                    "Pattern": h.get("pattern_type") or h.get("pattern") or h.get("strength_rating", ""),
                    "Direction": "▲ Bull" if h.get("direction") == "bullish" else "▼ Bear",
                    "R:R": _rr_label(h.get("risk_reward_measured") or _safe_rr(
                        h.get("entry_price"), h.get("stop_loss"), h.get("target_1"))),
                    "Entry": h.get("entry_price"),
                    "Stop": h.get("stop_loss"),
                    "Date": h.get("signal_date"),
                    "_direction_raw": h.get("direction"),
                })
            _feed_df = pd.DataFrame(_feed_rows)

            _feed_filter = st.radio("Filter", ["All", "▲ Bullish", "▼ Bearish"],
                                     horizontal=True, key="feed_direction_filter",
                                     label_visibility="collapsed")
            if _feed_filter == "▲ Bullish":
                _feed_df = _feed_df[_feed_df["_direction_raw"] == "bullish"]
            elif _feed_filter == "▼ Bearish":
                _feed_df = _feed_df[_feed_df["_direction_raw"] == "bearish"]
            _feed_df = _feed_df.drop(columns=["_direction_raw"])

            _feed_df = _feed_df.sort_values("Date", ascending=False, kind="stable").head(20).reset_index(drop=True)

            def _tint_signal_row(row):
                if "▲" in str(row.get("Direction", "")):
                    return ["background-color: rgba(34,197,94,0.12)"] * len(row)
                elif "▼" in str(row.get("Direction", "")):
                    return ["background-color: rgba(240,71,91,0.12)"] * len(row)
                return [""] * len(row)

            _feed_styled = _feed_df.style.apply(_tint_signal_row, axis=1).map(_colour_rr, subset=["R:R"])

            st.dataframe(
                _feed_styled, use_container_width=True, hide_index=True,
                column_config={
                    "Entry": st.column_config.NumberColumn("Entry", format="Rs %.2f"),
                    "Stop": st.column_config.NumberColumn("Stop", format="Rs %.2f"),
                    "R:R": st.column_config.TextColumn("R:R"),
                    "Date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
                },
            )
            st.caption("Merged from 8 pattern scans, each refreshed on its own cycle · "
                       "Showing up to 20 most recent signals")
    with _news_col:
        st.markdown("### 📰 Latest News")
        nr = _get("/news-feed")
        _nr_mm = nr.get("macro_verdict") if isinstance(nr, dict) else None
        if _nr_mm:
            _nr_mm_icon = {"positive": "🟢", "negative": "🔴"}.get(_nr_mm.get("direction"), "⚪")
            st.caption(f"{_nr_mm_icon} Market Mood: {_nr_mm.get('direction', 'neutral').title()} "
                       f"({_nr_mm.get('score')}/100, {_nr_mm.get('confidence')} confidence)")
        if not nr or nr.get("status") != "ok" or not nr.get("symbols_with_news"):
            st.caption("No recent news · See Pulse tab for full feed")
        else:
            _sent_map = {
                "positive": ("BULLISH", "rgba(34,197,94,0.2)", "rgba(34,197,94,1)"),
                "negative": ("BEARISH", "rgba(240,71,91,0.2)", "rgba(240,71,91,1)"),
            }
            for _nitem in (nr.get("stocks") or [])[:3]:
                _label, _bg, _fg = _sent_map.get(
                    _nitem.get("direction"),
                    ("NEUTRAL", "rgba(139,150,163,0.2)", "rgba(139,150,163,1)"))
                _headlines = _nitem.get("headlines") or []
                _headline_text = (_headlines[0] if _headlines else _nitem.get("summary")) or ""
                if len(_headline_text) > 80:
                    _headline_text = _headline_text[:80] + "…"
                st.markdown(
                    f'<div style="padding:8px 0; border-bottom:1px solid rgba(255,255,255,0.08);">'
                    f'<div style="display:flex;gap:6px;align-items:center;margin-bottom:4px;">'
                    f'<span style="font-weight:700;font-size:12px;">{_nitem.get("symbol", "")}</span>'
                    f'<span style="font-size:10px;font-weight:600;padding:1px 6px;border-radius:3px;'
                    f'background:{_bg};color:{_fg};">{_label}</span>'
                    f'</div>'
                    f'<div style="font-size:11px;color:#8B96A3;line-height:1.4;">{_headline_text}</div>'
                    f'<div style="font-size:10px;color:#475569;margin-top:2px;">{_nitem.get("sector", "") or ""}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            _news_age = nr.get("age_minutes")
            if _news_age is not None:
                st.caption(f"Feed updated {_news_age} min ago")
            else:
                st.caption("News feed · See Pulse tab for full detail")

    _render_watchlist_section("home", show_token_input=False)

    st.markdown('<div class="psx-section-eyebrow">MULTI-INDICATOR CONFLUENCE</div>'
                '<div class="psx-section-title">🎯 Confluence Signals — 1D</div>', unsafe_allow_html=True)
    st.caption("Every pattern-family scan's latest-bar hits, merged into ONE bullish list and ONE "
               "bearish list — ranked by how many indicators agree, most first. A stock is never "
               "left off for having only 1 agreeing indicator; a stock with an equal bull/bear vote "
               "count (a genuine split) is left off both lists rather than forced onto one.")
    _conf_scope_label = st.radio("Scope", ["Watchlist (89 symbols)", "Overall Market"],
                                  horizontal=True, key="confluence_scope", label_visibility="collapsed")
    _conf_scope = "watchlist" if _conf_scope_label.startswith("Watchlist") else "market"
    _confluence = _get("/patterns/confluence", scope=_conf_scope)
    if not _confluence or _confluence.get("status") != "ok":
        st.info("Confluence signals aren't available yet — this needs at least one completed "
                "daily pattern-scan refresh.")
    else:
        _fam_avail = _confluence.get("families_available", 0)
        _fam_total = _confluence.get("families_total", 8)
        _age = _confluence.get("oldest_family_age_seconds")
        _age_str = f"{int(_age // 60)} min ago" if isinstance(_age, (int, float)) else "—"
        st.caption(f"📦 {_fam_avail} of {_fam_total} indicators contributing · oldest contributing "
                   f"scan last refreshed {_age_str}"
                   f"{' — not every indicator has run yet' if _fam_avail < _fam_total else ''}.")

        _names_conf = _company_names()
        _CONF_ROW_CAP = 50  # mobile-render safety cap, same rationale as the Patterns tab's
                             # MOBILE_ROW_CAP (not reused directly -- that helper is defined later
                             # in the script, inside the Patterns tab's own block, so isn't in
                             # scope yet when the Home tab's code runs earlier in the same script)

        def _confluence_rows(entries):
            return [{
                "symbol": e["symbol"], "company": _names_conf.get(e["symbol"], ""),
                "agreement": f"{e['agree']} of {_fam_total}",
                "agreeing indicators": ", ".join(e["indicators"]),
                "disagreeing": ", ".join(e["opposing_indicators"]) if e["opposing_indicators"] else "—",
            } for e in entries]

        def _render_confluence_table(entries, bg_color, key):
            df = pd.DataFrame(_confluence_rows(entries))
            total = len(df)
            if total > _CONF_ROW_CAP:
                df = df.head(_CONF_ROW_CAP).reset_index(drop=True)
            styled = df.style.apply(lambda row: [f"background-color: {bg_color}"] * len(row), axis=1)
            sel = st.dataframe(
                styled, use_container_width=True, hide_index=True,
                on_select="rerun", selection_mode="single-row", key=key,
                column_config={
                    "symbol": "Symbol", "company": "Company", "agreement": "Agreement",
                    "agreeing indicators": "Agreeing Indicators", "disagreeing": "Disagreeing",
                })
            if total > _CONF_ROW_CAP:
                st.caption(f"Showing top {_CONF_ROW_CAP} of {total} by agreement")
            srows = sel.selection.rows if sel and sel.selection else []
            if srows:
                st.session_state.research_symbol = df.iloc[srows[0]]["symbol"]
                st.toast(f"Opened {df.iloc[srows[0]]['symbol']} in Stock Research →", icon="🎯")

        _conf_col_bull, _conf_col_bear = st.columns(2)
        with _conf_col_bull:
            st.markdown("#### 🟢 Bullish")
            _bull_entries = _confluence.get("bullish") or []
            if not _bull_entries:
                st.info("No symbol currently has a net-bullish vote.")
            else:
                _render_confluence_table(_bull_entries, "rgba(40, 167, 69, 0.16)",
                                          f"confluence_bull_{_conf_scope}")
        with _conf_col_bear:
            st.markdown("#### 🔴 Bearish")
            _bear_entries = _confluence.get("bearish") or []
            if not _bear_entries:
                st.info("No symbol currently has a net-bearish vote.")
            else:
                _render_confluence_table(_bear_entries, "rgba(220, 53, 69, 0.20)",
                                          f"confluence_bear_{_conf_scope}")

        with st.expander("📖 About Confluence Signals"):
            st.caption("Merges 10 pattern-family scans: Bullish Engulfing, MHarris 5-Bar Reversal, "
                       "MACD+EMA200 Trend Resumption, Triangle Squeeze, Level Break Out, Morning "
                       "Star, Advanced (IHS/Double Bottom), GP-Evolved Formula, Head & Shoulders "
                       "Top, and Engulfing + Star Confirmed Reversal. Agreement is a raw vote "
                       "COUNT, not weighted by how each indicator actually backtested on "
                       "PSX — several of these are net losers at their own default settings (see "
                       "each pattern's own expander in the Patterns tab for its real walk-forward "
                       "numbers). A high agreement count means several indicators independently "
                       "point the same way TODAY, not that the combination has itself been "
                       "backtested — treat it as a starting point for your own research, not a "
                       "verified edge.")

    st.markdown('<div class="psx-section-eyebrow">MARKET COMMAND CENTER</div>'
                '<div class="psx-section-title">Regime & Sector Leadership</div>',
                unsafe_allow_html=True)
    with st.container(border=True):
        mcc = _get("/market-command-center")
        if mcc.get("status") == "ok":
            mr = mcc.get("market_regime") or {}
            vol = mcc.get("kse100_volatility_regime") or {}
            regime_label = mr.get("label", "—")
            trend_word = ("Bullish" if "RISK-ON" in regime_label.upper() else
                          "Bearish" if "RISK-OFF" in regime_label.upper() else "Mixed")
            trend_color = "up" if trend_word == "Bullish" else "down" if trend_word == "Bearish" else "alert"
            risk_word = vol.get("regime", "—") if vol.get("status") == "ok" else "—"
            risk_color = ("down" if risk_word in ("High", "Very High") else
                          "alert" if risk_word == "Medium" else "up" if risk_word in ("Low", "Very Low") else "info")
            breadth = mr.get("breadth_pct")
            ring_color = "up" if (breadth or 0) >= 55 else "down" if (breadth or 0) <= 45 else "alert"
            _mcc_ring_col, _mcc_stats_col = st.columns([1, 2])
            with _mcc_ring_col:
                st.markdown(
                    '<div style="display:flex;justify-content:center;padding:10px 0 20px;">'
                    + _ring_html(breadth, max_value=100, sub_label="BREADTH", color=ring_color, size=120)
                    + '</div>',
                    unsafe_allow_html=True)
            with _mcc_stats_col:
                st.markdown(
                    '<div class="psx-ring-stats" style="padding-top:8px;">'
                    + f'<div class="psx-ring-stat"><span class="k">Trend</span><span class="v {trend_color}">{trend_word} ({regime_label})</span></div>'
                    + f'<div class="psx-ring-stat"><span class="k">Risk</span><span class="v {risk_color}">{risk_word} volatility</span></div>'
                    + f'<div class="psx-ring-stat"><span class="k">Momentum</span><span class="v {"up" if (mr.get("avg_change_pct") or 0) >= 0 else "down"}">{mr.get("avg_change_pct", "—")}% avg chg</span></div>'
                    + '</div>',
                    unsafe_allow_html=True)
            sc1, sc2 = st.columns(2)
            with sc1:
                st.markdown("**🟢 Strongest sectors**")
                for s in mcc.get("top_sectors", []):
                    st.caption(f"{s['sector']} · {s['breadth_pct']}% breadth · {s['avg_change_pct']:+.2f}%")
            with sc2:
                st.markdown("**🔴 Weakest sectors**")
                for s in mcc.get("bottom_sectors", []):
                    st.caption(f"{s['sector']} · {s['breadth_pct']}% breadth · {s['avg_change_pct']:+.2f}%")
        else:
            st.markdown('<div class="psx-empty-state"><span class="icon">📊</span>'
                        '<span class="msg">Market data populates during trading hours</span></div>',
                        unsafe_allow_html=True)

# ----------------------------------------------------------- Screener ----
with tab_intraday:
    from collections import Counter

    # ---- SECTION 1: Market Status Bar -----------------------------------
    _pkt_now = datetime.now(ZoneInfo("Asia/Karachi"))
    _wd, _hr, _mn = _pkt_now.weekday(), _pkt_now.hour, _pkt_now.minute
    _mins_now = _hr * 60 + _mn
    # WATCHLIST_HOURS_PKT schedule, replicated here since _is_trading_hours()
    # only exists in backend/app.py (a separate process) -- same convention
    # already established for the (now-removed) Home tab Session Anomalies
    # section.
    if _wd < 4:
        _market_open = (9 * 60 + 30) <= _mins_now <= (15 * 60 + 30)
    elif _wd == 4:
        _market_open = ((9 * 60 + 15) <= _mins_now <= (12 * 60)
                         or (14 * 60 + 15) <= _mins_now <= (16 * 60 + 5))
    else:
        _market_open = False

    if _market_open:
        st.markdown(
            f'<div style="background: rgba(34,197,94,0.15); padding:10px 14px; '
            f'border-radius:6px; font-weight:600; margin-bottom:12px;">'
            f'🟢 PSX LIVE · Session in progress · PKT {_pkt_now.strftime("%H:%M")}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div style="background: rgba(240,71,91,0.15); padding:10px 14px; '
            f'border-radius:6px; font-weight:600; margin-bottom:12px;">'
            f'🔴 PSX CLOSED · Intraday monitoring paused</div>',
            unsafe_allow_html=True,
        )

    # ---- Cached /intraday/alerts (60s TTL) -- shared by every section below
    _IA_CACHE_KEY = "intraday_alerts_cache"
    _IA_TIME_KEY = "intraday_alerts_time"
    if (_IA_CACHE_KEY not in st.session_state
            or time.time() - st.session_state.get(_IA_TIME_KEY, 0) > 60):
        st.session_state[_IA_CACHE_KEY] = _get("/intraday/alerts")
        st.session_state[_IA_TIME_KEY] = time.time()
    _ia = st.session_state[_IA_CACHE_KEY]
    _alerts = (_ia or {}).get("alerts", [])
    _alert_count = len(_alerts)

    if _alert_count == 0 and not _market_open:
        st.info(
            "📴 Market is closed. Intraday monitoring activates automatically "
            "at next session open. Mon-Thu: 09:30 PKT · Friday: 09:15 PKT"
        )
    else:
        # ---- SECTION 2: Session Stats Row --------------------------------
        _IBC_CACHE_KEY = "intraday_bars_count_cache"
        _IBC_TIME_KEY = "intraday_bars_count_time"
        if (_IBC_CACHE_KEY not in st.session_state
                or time.time() - st.session_state.get(_IBC_TIME_KEY, 0) > 60):
            st.session_state[_IBC_CACHE_KEY] = _get("/intraday/bars-count")
            st.session_state[_IBC_TIME_KEY] = time.time()
        _bars_count = (st.session_state[_IBC_CACHE_KEY] or {}).get("count", 0)

        _bull_types = ("AD_BULL_DIVERGENCE", "RANGE_HIGH_VOLUME")
        _bear_types = ("AD_BEAR_DIVERGENCE", "RANGE_LOW_VOLUME")
        _bull_count = sum(1 for a in _alerts if a.get("alert_type") in _bull_types)
        _bear_count = sum(1 for a in _alerts if a.get("alert_type") in _bear_types)

        _ALERT_SHORT = {
            "AD_BULL_DIVERGENCE": "Bull Div",
            "AD_BEAR_DIVERGENCE": "Bear Div",
            "EXTREME_VOLUME": "Ext Vol",
            "HIGH_VOLUME": "High Vol",
            "RANGE_HIGH_VOLUME": "Rng Hi",
            "RANGE_LOW_VOLUME": "Rng Lo",
        }
        _type_counts = Counter(a["alert_type"] for a in _alerts)
        _top_type, _top_count = _type_counts.most_common(1)[0] if _type_counts else ("—", 0)
        _top_short = _ALERT_SHORT.get(_top_type, _top_type)

        _last = _alerts[0] if _alerts else None

        _stat_c1, _stat_c2, _stat_c3, _stat_c4 = st.columns(4)
        with _stat_c1:
            st.metric("⚡ Alerts Today", _alert_count, delta=f"{_bull_count} bull · {_bear_count} bear")
        with _stat_c2:
            st.metric("📊 Bars Collected", _bars_count, delta="Since market open")
        with _stat_c3:
            st.metric("🔥 Top Alert", _top_short, delta=f"{_top_count}× today")
        with _stat_c4:
            st.metric("🕐 Last Alert", _last["triggered_at"][11:16] if _last else "—",
                       delta=_last["symbol"] if _last else "—")

        # ---- Frontend-driven bars collector (fallback for when backend loops don't start)
        if _market_open:
            _FBCOLL_KEY = "_frontend_bars_collected_at"
            _last_coll = st.session_state.get(_FBCOLL_KEY, 0)
            if time.time() - _last_coll > 60:
                try:
                    _bd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend")
                    if _bd not in sys.path:
                        sys.path.insert(0, _bd)
                    import turso_db as _tdb
                    _mw_resp = _get("/market")
                    _mw_rows = _mw_resp if isinstance(_mw_resp, list) else _mw_resp.get("data", []) if isinstance(_mw_resp, dict) else []
                    if _mw_rows:
                        _conn = _tdb.get_connection()
                        _bar_time = _pkt_now.strftime("%Y-%m-%d %H:%M:00")
                        _good = [(_r.get("symbol"), _bar_time, _r.get("price"), _r.get("volume"),
                                  _r.get("high"), _r.get("low")) for _r in _mw_rows if _r.get("symbol")]
                        if _good and hasattr(_conn, 'batch_query'):
                            _sql = ("INSERT OR IGNORE INTO intraday_bars"
                                    "(symbol,bar_time,price,volume_cumulative,day_high,day_low) "
                                    "VALUES(?,?,?,?,?,?)")
                            _CHUNK = 100
                            for _ci in range(0, len(_good), _CHUNK):
                                _conn.batch_query([(_sql, _p) for _p in _good[_ci:_ci + _CHUNK]])
                            st.session_state[_FBCOLL_KEY] = time.time()
                except Exception:
                    pass  # silent — don't break the UI

        # ---- SECTION 3: Session Anomaly Alerts Table ---------------------
        st.markdown("### ⚡ Session Anomalies")

        _feed_filter = st.radio(
            "Filter", ["All", "📈 Volume", "🌊 A/D Divergence"],
            horizontal=True, key="intraday_feed_filter",
        )
        _volume_types = ("EXTREME_VOLUME", "HIGH_VOLUME", "RANGE_HIGH_VOLUME", "RANGE_LOW_VOLUME")
        _diverge_types = ("AD_BULL_DIVERGENCE", "AD_BEAR_DIVERGENCE")
        if _feed_filter == "📈 Volume":
            _filtered_alerts = [a for a in _alerts if a.get("alert_type") in _volume_types]
        elif _feed_filter == "🌊 A/D Divergence":
            _filtered_alerts = [a for a in _alerts if a.get("alert_type") in _diverge_types]
        else:
            _filtered_alerts = _alerts

        _BULL_ALERTS = {"AD_BULL_DIVERGENCE", "EXTREME_VOLUME", "HIGH_VOLUME", "RANGE_HIGH_VOLUME"}
        _ALERT_TYPE_NAMES = {
            "AD_BULL_DIVERGENCE": "A/D Divergence",
            "AD_BEAR_DIVERGENCE": "A/D Divergence",
            "EXTREME_VOLUME": "Extreme Volume",
            "HIGH_VOLUME": "High Volume",
            "RANGE_HIGH_VOLUME": "Range Breakout",
            "RANGE_LOW_VOLUME": "Range Breakdown",
        }

        _clicked_symbol = None

        if not _filtered_alerts:
            st.info("No anomalies detected this session — volume and price monitoring active during market hours")
        else:
            _ia_df = pd.DataFrame(_filtered_alerts)
            _ia_df["Side"] = _ia_df["alert_type"].apply(
                lambda t: "▲ BULL" if t in _BULL_ALERTS else "▼ BEAR")
            _ia_df["_sort"] = _ia_df["alert_type"].apply(
                lambda t: 0 if t not in _BULL_ALERTS else 1)
            _ia_df = _ia_df.sort_values(["_sort", "triggered_at"], ascending=[True, False])

            _ia_df["Time"] = pd.to_datetime(_ia_df["triggered_at"]).dt.strftime("%H:%M")
            _ia_df["Alert"] = _ia_df["alert_type"].map(_ALERT_TYPE_NAMES).fillna(_ia_df["alert_type"])
            _ia_df["Price"] = pd.to_numeric(_ia_df["price_at_trigger"], errors="coerce")
            _vr_raw = pd.to_numeric(_ia_df["volume_ratio"], errors="coerce")
            _has_vol_data = _vr_raw.notna().any()
            _ia_df["Vol ×Avg"] = _vr_raw.apply(lambda v: f"{v:.1f}x" if pd.notna(v) else "")
            _ia_df["Day Pos"] = (_ia_df["range_position"].apply(
                lambda v: round(v * 100) if v and v <= 1 else (round(v) if v else None)
            ))

            _display_cols = ["symbol", "Side", "Alert", "Price", "Time"]
            if _has_vol_data:
                _display_cols.insert(4, "Vol ×Avg")
            _display_cols.append("Day Pos")
            _ia_display = _ia_df[_display_cols].rename(columns={"symbol": "Symbol"})

            st.caption(
                "⚠️ Flags highlight unusual session activity. **▲ BULL** = bullish divergence/breakout, "
                "**▼ BEAR** = bearish divergence/breakdown. Day Pos = where price sits in today's "
                "high-low range (0% = at low, 100% = at high). **Click a row to inspect below.**"
            )

            _col_cfg = {
                "Price": st.column_config.NumberColumn("Price", format="Rs %.2f"),
                "Day Pos": st.column_config.ProgressColumn(
                    "Day Pos", help="Price position in today's high-low range",
                    min_value=0, max_value=100, format="%d%%"),
            }

            _sel_event = st.dataframe(
                _ia_display,
                use_container_width=True, hide_index=True,
                selection_mode="single-row",
                on_select="rerun",
                key="anomaly_table_selection",
                column_config=_col_cfg,
            )

            if _sel_event and _sel_event.selection and _sel_event.selection.rows:
                _clicked_row = _sel_event.selection.rows[0]
                if _clicked_row < len(_ia_display):
                    _clicked_symbol = _ia_display.iloc[_clicked_row]["Symbol"]

            st.caption(f"{len(_filtered_alerts)} anomaly flag(s) shown · Updated {(_ia or {}).get('as_of', '—')}")

        # ---- SECTION 4: Most Active Stocks Ranking -------------------------
        if _alerts:
            st.markdown("### 🏆 Most Active Stocks")
            _sym_alert_df = pd.DataFrame(_alerts)
            _sym_bull = _sym_alert_df[_sym_alert_df["alert_type"].isin(_BULL_ALERTS)].groupby("symbol").size().rename("▲ Bull")
            _sym_bear = _sym_alert_df[~_sym_alert_df["alert_type"].isin(_BULL_ALERTS)].groupby("symbol").size().rename("▼ Bear")
            _rank_df = pd.concat([_sym_bull, _sym_bear], axis=1).fillna(0).astype(int)
            _rank_df["Total"] = _rank_df["▲ Bull"] + _rank_df["▼ Bear"]
            _rank_df = _rank_df.sort_values("Total", ascending=False).reset_index().rename(columns={"symbol": "Symbol"})
            _rank_df.insert(0, "#", range(1, len(_rank_df) + 1))

            _rank_sel = st.dataframe(
                _rank_df,
                use_container_width=True, hide_index=True,
                selection_mode="single-row",
                on_select="rerun",
                key="rank_table_selection",
                column_config={
                    "#": st.column_config.NumberColumn("#", width="small"),
                    "Total": st.column_config.NumberColumn("Total", width="small"),
                },
            )
            if _rank_sel and _rank_sel.selection and _rank_sel.selection.rows:
                _rank_row = _rank_sel.selection.rows[0]
                if _rank_row < len(_rank_df):
                    _clicked_symbol = _rank_df.iloc[_rank_row]["Symbol"]

        # ---- SECTION 5: Symbol Deep-Dive ----------------------------------
        st.markdown("### 🔍 Symbol Deep-Dive")
        _symbols_today = sorted(set(a["symbol"] for a in _alerts))

        if not _symbols_today:
            st.caption("No symbols with alerts today.")
        else:
            _default_idx = 0
            if _clicked_symbol and _clicked_symbol in _symbols_today:
                _default_idx = _symbols_today.index(_clicked_symbol)

            _selected = st.selectbox(
                "🔍 Inspect symbol intraday", options=_symbols_today,
                index=_default_idx, key="intraday_symbol_select",
            )

            _sym_alerts = [a for a in _alerts if a["symbol"] == _selected]

            _bars_key = f"bars_{_selected}"
            _bars_resp = _session_cache(_bars_key, lambda: _get(f"/intraday/bars/{_selected}"), ttl=120)
            _bars = (_bars_resp or {}).get("bars", [])

            _cur_price_str = ""
            if _bars:
                _prices_list = [b.get("price") for b in _bars if b.get("price")]
                if _prices_list:
                    _open_p = _prices_list[0]
                    _last_p = _prices_list[-1]
                    _pct_chg = ((_last_p - _open_p) / _open_p * 100) if _open_p else 0
                    _chg_sign = "+" if _pct_chg >= 0 else ""
                    _chg_color = "green" if _pct_chg >= 0 else "red"
                    _cur_price_str = (
                        f" · Rs {_last_p:,.2f} "
                        f"(:{_chg_color}[{_chg_sign}{_pct_chg:.2f}%])"
                    )

            st.markdown(f"**{_selected}** — {len(_sym_alerts)} alert(s) today{_cur_price_str}")

            _sym_detail_df = pd.DataFrame(_sym_alerts)
            _sym_detail_df["Side"] = _sym_detail_df["alert_type"].apply(
                lambda t: "▲ BULL" if t in _BULL_ALERTS else "▼ BEAR")
            _sym_detail_df["Alert"] = _sym_detail_df["alert_type"].map(
                _ALERT_TYPE_NAMES).fillna(_sym_detail_df["alert_type"])
            _sym_detail_df["Time"] = pd.to_datetime(_sym_detail_df["triggered_at"]).dt.strftime("%H:%M")
            _sym_detail_df["Price"] = pd.to_numeric(_sym_detail_df["price_at_trigger"], errors="coerce")
            _svr_raw = pd.to_numeric(_sym_detail_df["volume_ratio"], errors="coerce")
            _sym_has_vol = _svr_raw.notna().any()
            _sym_detail_df["Vol ×Avg"] = _svr_raw.apply(lambda v: f"{v:.1f}x" if pd.notna(v) else "")
            _sym_detail_df["Day Pos"] = _sym_detail_df["range_position"].apply(
                lambda v: round(v * 100) if v and v <= 1 else (round(v) if v else None))
            _sd_cols = ["Side", "Alert", "Time", "Price"]
            if _sym_has_vol:
                _sd_cols.append("Vol ×Avg")
            _sd_cols.append("Day Pos")
            st.dataframe(
                _sym_detail_df[_sd_cols],
                use_container_width=True, hide_index=True,
                column_config={
                    "Price": st.column_config.NumberColumn("Price", format="Rs %.2f"),
                    "Day Pos": st.column_config.ProgressColumn(
                        "Day Pos", help="Price position in today's high-low range",
                        min_value=0, max_value=100, format="%d%%"),
                },
            )

            if _bars:
                _bars_df = pd.DataFrame(_bars)
                _bars_df["time"] = pd.to_datetime(_bars_df["time"])
                _bars_df = _bars_df.sort_values("time")

                _fig = make_subplots(
                    rows=2, cols=1, shared_xaxes=True,
                    row_heights=[0.7, 0.3], vertical_spacing=0.03,
                )

                _price_min = _bars_df["price"].min()
                _fig.add_trace(go.Scatter(
                    x=_bars_df["time"],
                    y=[_price_min] * len(_bars_df),
                    mode="lines", line=dict(width=0),
                    showlegend=False, hoverinfo="skip",
                ), row=1, col=1)
                _fig.add_trace(go.Scatter(
                    x=_bars_df["time"], y=_bars_df["price"],
                    mode="lines", fill="tonexty",
                    line=dict(color="#14D9B0", width=2),
                    fillcolor="rgba(20,217,176,0.12)",
                    hovertemplate="Rs %{y:.2f}<extra></extra>",
                ), row=1, col=1)

                if "volume" in _bars_df.columns:
                    _price_diff = _bars_df["price"].diff().fillna(0)
                    _bar_colors = ["#22c55e" if d >= 0 else "#f0475b" for d in _price_diff]
                    _fig.add_trace(go.Bar(
                        x=_bars_df["time"], y=_bars_df["volume"],
                        marker_color=_bar_colors,
                        hovertemplate="%{y:,.0f}<extra></extra>",
                    ), row=2, col=1)

                _fig.update_layout(
                    height=420, margin=dict(l=0, r=0, t=10, b=0),
                    showlegend=False,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#E8ECEF"),
                    hovermode="x unified",
                )
                _fig.update_xaxes(
                    showgrid=False, zeroline=False,
                    tickformat="%H:%M", row=2, col=1,
                )
                _fig.update_xaxes(showgrid=False, zeroline=False, showticklabels=False, row=1, col=1)
                _fig.update_yaxes(showgrid=False, zeroline=False, tickprefix="Rs ",
                                  autorange=True, fixedrange=False, row=1, col=1)
                _fig.update_yaxes(showgrid=False, zeroline=False, row=2, col=1)

                st.plotly_chart(_fig, use_container_width=True, config={"displayModeBar": False})
            else:
                st.caption(f"No intraday bar data for {_selected} today yet.")

        # ---- SECTION 6: Top 10 by Volume Ratio ----------------------------
        if _alerts:
            _vol_alerts = [a for a in _alerts if a.get("volume_ratio")]
            if _vol_alerts:
                _vol_df = pd.DataFrame(_vol_alerts)
                _top_vol = (
                    _vol_df.groupby("symbol")
                    .agg(peak_vol_ratio=("volume_ratio", "max"),
                         peak_range=("range_position", "max"),
                         alert_count=("alert_type", "count"))
                    .reset_index()
                    .sort_values("peak_vol_ratio", ascending=False)
                    .head(10)
                )
                _top_vol.columns = ["Symbol", "Peak Vol Ratio", "Peak Range", "Alert Count"]
                st.markdown("### 🔥 Highest Volume Ratio Today")
                st.dataframe(_top_vol, use_container_width=True, hide_index=True)


with tab_screener:
    st.markdown('<div class="psx-section-eyebrow">SCREENER</div>'
                '<div class="psx-section-title">Whole-Market Rankings</div>', unsafe_allow_html=True)
    with st.expander("About the ranking engines", expanded=False):
        st.caption("Three independent engines rank the whole market differently — shown in order of rigor. "
                    "The **Decision Support Scan** is the primary ranking (confluence-matrix + backtested-stats). "
                    "The other two are genuinely different methodologies, useful as a cross-check. "
                    "Click any row to open that symbol in Stock Research.")

    _render_watchlist_section("screener")

    if "show_whole_market_scan" not in st.session_state:
        st.session_state.show_whole_market_scan = False
    with st.container(border=True):
        st.markdown("**📊 Full Whole-Market Scan**")
        wm_col1, wm_col2 = st.columns([1, 3])
        with wm_col1:
            if not st.session_state.show_whole_market_scan:
                if st.button("Load whole-market scan"):
                    st.session_state.show_whole_market_scan = True
                    st.rerun()
            else:
                if st.button("Hide whole-market scan"):
                    st.session_state.show_whole_market_scan = False
                    st.rerun()

    if st.session_state.show_whole_market_scan:
        op_min_vol = st.number_input("Min volume (applies to all three below)", step=10_000, key="op_vol",
                                      on_change=_sync_cb("min_volume", "op_vol"))

        # Pre-fetch both scans (cheap — cached client- and server-side) so the
        # consensus section below can cross-reference them before either
        # section's own detailed UI renders further down this tab.
        _sr_pre = _session_cache("dss_scan_result", lambda: _get("/dss-scan"), ttl=300)
        _br_pre = _session_cache("brain_scan_result", lambda: _get("/scan"), ttl=300)

        consensus = _compute_consensus(_sr_pre, _br_pre)
        st.markdown('<div class="psx-section-eyebrow">CONSENSUS</div>'
                    '<div class="psx-section-title">🤝 Where The Two Independent Engines Agree</div>',
                    unsafe_allow_html=True)
        with st.container(border=True):
            st.caption("Cross-referencing DSS and psx_brain buy/avoid buckets — agreement is a stronger signal than either alone.")
            if consensus is None:
                st.info("Waiting on both scans below to finish loading — consensus appears once the Primary "
                        "Ranking and Whole-Book Scan sections have real data.")
            else:
                if consensus["agree_buy"]:
                    st.markdown(f"**✅ Both engines bullish ({len(consensus['agree_buy'])})**")
                    rows = [{"symbol": s, "DSS action": _action_badge(d.get("action")), "DSS score": d.get("score"),
                            "psx_brain verdict": b.get("verdict"), "psx_brain confidence": b.get("confidence")}
                            for s, d, b in consensus["agree_buy"]]
                    cdf = pd.DataFrame(rows)
                    csel = st.dataframe(cdf, use_container_width=True, hide_index=True,
                                        on_select="rerun", selection_mode="single-row", key="consensus_buy_table",
                                        column_config={
                                            "DSS score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f"),
                                            "psx_brain confidence": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f")})
                    crows = csel.selection.rows if csel and csel.selection else []
                    if crows:
                        st.session_state.research_symbol = cdf.iloc[crows[0]]["symbol"]
                        st.toast(f"Opened {st.session_state.research_symbol} in Stock Research →", icon="🎯")
                else:
                    st.info("No consensus bullish picks right now.")

                if consensus["agree_avoid"]:
                    st.markdown(f"**🔴 Both engines bearish ({len(consensus['agree_avoid'])})**")
                    rows = [{"symbol": s, "DSS action": _action_badge(d.get("action")), "DSS score": d.get("score"),
                            "psx_brain verdict": b.get("verdict")} for s, d, b in consensus["agree_avoid"]]
                    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

                if consensus["disagree"]:
                    with st.expander(f"⚠️ Where they disagree ({len(consensus['disagree'])}) — shown, not hidden"):
                        rows = [{"symbol": s, "DSS reads": f"{d.get('action')} (score {d.get('score')})",
                                "psx_brain reads": f"{b.get('verdict')} (confidence {b.get('confidence')})",
                                "note": note} for s, d, b, note in consensus["disagree"]]
                        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        st.markdown('<div class="psx-section-eyebrow">PRIMARY RANKING</div>'
                    '<div class="psx-section-title">🎯 Decision Support Market Scanner</div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.caption("Full DSS confluence analysis across all symbols · auto-refreshed in the background")
            status = _get("/dss-scan/status")
            if status.get("status") == "ok":
                age_min = round(status["age_seconds"] / 60, 1)
                running_note = " · a background refresh is running right now" if status.get("job_running") else ""
                st.caption(f"📦 {status['scanned']} symbols · {age_min} min ago{running_note}")
            elif status.get("status") == "never_run":
                st.info("No scan cached yet — first run starts automatically after backend startup.")
            scan_token = _admin_token_input("dssscan_token")
            force_col1, force_col2 = st.columns([1, 3])
            with force_col1:
                force_rescan = st.button("Refresh in background", type="secondary")
            # The backend ALWAYS returns real data instantly if any exists — a full
            # universe scan can take several minutes, so this never blocks the page
            # on it. force just kicks off a background recompute; the response you
            # get back right after clicking is still last known good data, and the
            # fresh result shows up next time this section reloads once it lands.
            params = {}
            if force_rescan:
                params["force"] = "true"
                if scan_token:
                    params["token"] = scan_token
                kickoff = requests.get(f"{BACKEND}/dss-scan", params=params, timeout=30).json()
                if kickoff.get("status") == "forbidden":
                    st.error(kickoff.get("reason"))
                else:
                    st.session_state["dss_scan_result"] = kickoff
                    if kickoff.get("_background_refresh_running"):
                        st.toast("Full recompute started in the background — showing last known data below; "
                                 "reload this section in a few minutes for the fresh scan.", icon="🔄")
            else:
                _session_cache("dss_scan_result", lambda: _get("/dss-scan"), ttl=300)
            sr = st.session_state.get("dss_scan_result")
            if sr and "top_10_strongest_buy_setups" in sr:
                if sr.get("_background_refresh_running"):
                    st.caption("🔄 A background refresh is in progress — the data below is the last completed scan.")
                st.caption(f"Scanned {sr.get('scanned')} symbols · market regime "
                           f"{(sr.get('market_regime') or {}).get('label','—')}")
                buckets = [
                    ("🟢 Top 10 Strongest Buy Setups", "top_10_strongest_buy_setups"),
                    ("🔵 Top 10 Accumulation Setups", "top_10_accumulation_setups"),
                    ("🔷 Top 10 Reaccumulation Setups", "top_10_reaccumulation_setups"),
                    ("🚀 Top 10 Breakout Setups", "top_10_breakout_setups"),
                    ("👀 Top 10 Early Reversal Watchlist", "top_10_early_reversal_watchlist"),
                    ("💪 Top 10 Strongest Relative-Strength Stocks", "top_10_strongest_relative_strength"),
                    ("🟠 Top 10 Distribution Warnings", "top_10_distribution_warnings"),
                    ("🔴 Top 10 Markdown / Avoid Stocks", "top_10_markdown_avoid"),
                ]
                cols_per_row = ["symbol", "name", "sector", "price", "pct", "phase", "signal_stage", "score",
                                "grade", "action", "rs_vs_index", "rs_class", "entry", "stop", "target", "rr"]
                for label, key in buckets:
                    items = sr.get(key, [])
                    if not items:
                        continue
                    st.markdown(f"**{label}** ({len(items)})")
                    df_ = pd.DataFrame(items)
                    if "action" in df_.columns:
                        df_["action"] = df_["action"].map(_action_badge)
                    if "grade" in df_.columns:
                        df_["grade"] = df_["grade"].map(_grade_badge)
                    shown_cols = [c for c in cols_per_row if c in df_.columns]
                    col_cfg = {"score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.0f"),
                               "price": st.column_config.NumberColumn("Price", format="%.2f"),
                               "pct": st.column_config.NumberColumn("Chg %", format="%.2f%%")}
                    dsel = st.dataframe(df_[shown_cols],
                                use_container_width=True, hide_index=True, height=min(38 * (len(items) + 1) + 3, 420),
                                on_select="rerun", selection_mode="single-row", key=f"dss_bucket_{key}",
                                column_config={k: v for k, v in col_cfg.items() if k in shown_cols})
                    drows = dsel.selection.rows if dsel and dsel.selection else []
                    if drows:
                        st.session_state.research_symbol = df_.iloc[drows[0]]["symbol"]
                        st.toast(f"Opened {st.session_state.research_symbol} in Stock Research →", icon="🎯")

        st.markdown('<div class="psx-section-eyebrow">SECOND OPINION</div>'
                    '<div class="psx-section-title">🧠 Conviction Ranking</div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.caption("A different methodology: liquidity/momentum/trend/structure/Wyckoff/fundamentals blend "
                       "over every liquid symbol in the live market (not just the backfilled-history subset the "
                       "primary ranking above uses). Worth checking when it agrees or disagrees with the primary "
                       "ranking — it isn't a subset or a looser version of it.")
            try:
                ranked = _get_ranked_opportunities(limit=40)
            except Exception as e:
                ranked = {"status": "error", "reason": f"{type(e).__name__}: {e}"}
            if isinstance(ranked, list) and ranked:
                names_ = _company_names()
                rdf = pd.DataFrame(ranked)
                rdf.insert(1, "company", rdf["symbol"].map(lambda s: names_.get(str(s).upper(), "")))
                display_cols = [c for c in ["symbol", "company", "sector", "price", "pct", "score", "label"]
                                if c in rdf.columns]
                conv_col_cfg = {"score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.0f"),
                                "price": st.column_config.NumberColumn("Price", format="%.2f"),
                                "pct": st.column_config.NumberColumn("Chg %", format="%.2f%%")}
                sel = st.dataframe(rdf[display_cols], use_container_width=True, hide_index=True, height=380,
                                   on_select="rerun", selection_mode="single-row", key="conviction_rank_table",
                                   column_config={k: v for k, v in conv_col_cfg.items() if k in display_cols})
                rows_sel = sel.selection.rows if sel and sel.selection else []
                if rows_sel:
                    st.session_state.research_symbol = rdf.iloc[rows_sel[0]]["symbol"]
                    st.toast(f"Opened {st.session_state.research_symbol} in Stock Research →", icon="🎯")
            else:
                st.info("Conviction ranking unavailable.")

        st.markdown('<div class="psx-section-eyebrow">SECOND OPINION</div>'
                    '<div class="psx-section-title">📈 Whole-Book Scan (psx_brain)</div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.caption("Independent trade-plan verdicts (BUY/WAIT/SELL) across liquid names")
            admin_token = _admin_token_input("scan_token")
            is_default_scan = op_min_vol == _SYNC_DEFAULTS.get("home_min_vol", 50_000)
            if st.button("Run scan", type="primary"):
                params = {"min_volume": op_min_vol, "limit": 40, "top": 20}
                if admin_token:
                    params["token"] = admin_token
                # With min_volume/limit/top at their defaults this returns real
                # cached data instantly (and refreshes in the background if
                # stale) — never blocks the page. A non-default min_volume runs
                # synchronously and can take a little while, hence the spinner.
                with st.spinner("Scanning..."):
                    r = requests.get(f"{BACKEND}/scan", params=params, timeout=180).json()
                if is_default_scan and r.get("ranked"):
                    st.session_state["brain_scan_result"] = r
            else:
                # No click this run — show whatever was already pre-fetched at
                # the top of this tab (for the consensus section) rather than an
                # empty panel until someone clicks. Non-default min_volume still
                # needs an explicit click since it's not the pre-fetched default.
                r = _br_pre if is_default_scan else None
            if r is None:
                st.caption("Adjust the min-volume filter above, then click **Run scan** for this custom view.")
            elif r.get("status") == "forbidden":
                st.error(r.get("reason"))
            elif r.get("status") == "running":
                st.info(r.get("reason", "First scan is running in the background — check back shortly."))
            elif r.get("ranked"):
                if r.get("_background_refresh_running"):
                    st.caption("🔄 A background refresh is in progress — showing the last completed scan.")
                st.text(r.get("commentary", ""))
                bdf = _with_company(pd.DataFrame(r["ranked"]))
                brain_col_cfg = {"confidence": st.column_config.ProgressColumn("Confidence", min_value=0, max_value=100, format="%.0f"),
                                 "price": st.column_config.NumberColumn("Price", format="%.2f")}
                bsel = st.dataframe(bdf, use_container_width=True, hide_index=True, height=420,
                                    on_select="rerun", selection_mode="single-row", key="brain_scan_table",
                                    column_config={k: v for k, v in brain_col_cfg.items() if k in bdf.columns})
                brows = bsel.selection.rows if bsel and bsel.selection else []
                if brows and "symbol" in bdf.columns:
                    st.session_state.research_symbol = bdf.iloc[brows[0]]["symbol"]
                    st.toast(f"Opened {st.session_state.research_symbol} in Stock Research →", icon="🎯")
                if r.get("skipped"):
                    with st.expander(f"Skipped ({len(r['skipped'])})"):
                        st.json(r["skipped"])
            else:
                st.warning(r.get("reason", "Scan returned nothing."))

# --------------------------------------------------------------- Pulse ----
with tab_pulse:
    st.markdown('<div class="psx-section-eyebrow">MARKET PULSE</div>'
                '<div class="psx-section-title">News, Sector Impact & Alerts</div>', unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown('<div class="psx-panel-title">📰 News Feed</div>', unsafe_allow_html=True)
        feed = _get("/news-feed")
        if feed.get("status") == "ok":
            st.caption(f"{feed.get('as_of')} · {feed.get('symbols_with_news')} symbols")
            _mm = feed.get("macro_verdict")
            if _mm:
                _mm_icon = {"positive": "🟢", "negative": "🔴"}.get(_mm.get("direction"), "⚪")
                st.markdown(f"**{_mm_icon} Market Mood: {_mm.get('direction', 'neutral').title()}** "
                            f"({_mm.get('score')}/100, {_mm.get('confidence')} confidence)")
                st.caption(_mm.get("caveat", ""))
            if feed.get("stocks"):
                _news_df = pd.DataFrame(feed["stocks"])[
                    ["symbol", "sector", "price", "observed_move_pct", "direction",
                     "materiality", "confidence", "agreement", "summary"]
                ].copy()
                _direction_label = {"positive": "🟢 Positive", "negative": "🔴 Negative"}
                _news_df["direction"] = _news_df["direction"].map(lambda d: _direction_label.get(d, d))
                _news_df["agreement"] = _news_df["agreement"].map(
                    lambda a: "✅ Confirmed" if a and "agrees" in str(a) else ("❌ Diverging" if a and "diverges" in str(a) else "—"))
                st.dataframe(
                    _news_df.rename(columns={
                        "direction": "News Sentiment", "materiality": "Market Impact",
                        "agreement": "Source Consensus",
                    }),
                    use_container_width=True, height=420,
                )
            if feed.get("macro_headlines"):
                with st.expander(f"All macro headlines ({len(feed['macro_headlines'])})"):
                    for m in feed["macro_headlines"]:
                        themes = ", ".join(t["theme"] for t in m.get("themes", []))
                        st.markdown(f"**{m.get('title')}**" + (f"  \n_{themes}_" if themes else ""))
        else:
            st.warning(feed.get("reason") or feed.get("note") or "News feed unavailable.")

    themed = [m for m in (feed.get("macro_headlines", []) if isinstance(feed, dict) else []) if m.get("themes")]
    if themed:
        with st.container(border=True):
            st.markdown('<div class="psx-panel-title">📊 Sector Impact</div>', unsafe_allow_html=True)
            st.caption("Macro headlines mapped to conventionally sensitive sectors — directional guidance, not a score.")
            for m in themed:
                for t in m["themes"]:
                    chips = "".join(f'<span class="psx-badge watch" style="margin:2px 4px 2px 0">→ {s}</span>'
                                     for s in t.get("sectors_conventionally_sensitive", []))
                    st.markdown(f'<div style="margin-bottom:10px;"><b>{m.get("title")}</b><br>{chips}</div>',
                                unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown('<div class="psx-panel-title">🔔 Volume & Accumulation/Distribution Alerts</div>',
                    unsafe_allow_html=True)
        st.caption("89-symbol watchlist · refreshed every 30 min during market hours")

        _ALERT_LABEL = {"ACCUMULATION": "POSITIVE MONEY-FLOW PRESSURE", "DISTRIBUTION": "NEGATIVE MONEY-FLOW PRESSURE",
                        "VOLUME_SURGE": "VOLUME SURGE"}

        def _render_alerts(r):
            if r.get("alerts"):
                st.caption(f"Scanned {r['scanned']} · flagged {r['flagged']} · "
                           f"{r['skipped_no_data']} skipped (no backfilled OHLC)"
                           + (f" · cached {r['_cache_age_seconds']}s ago" if "_cache_age_seconds" in r else ""))
                st.caption("CMF/OBV money-flow proxies · see Stock Research for Wyckoff confirmation")
                rows_html = []
                for a in r["alerts"]:
                    cls = "up" if (a["pct"] or 0) >= 0 else "down"
                    arrow = "▲" if (a["pct"] or 0) >= 0 else "▼"
                    badges = " ".join(_badge(_ALERT_LABEL.get(x["type"], x["type"])) for x in a["alerts"])
                    cmf_val = a.get("cmf")
                    cmf_str = f"{cmf_val:+.2f}" if isinstance(cmf_val, (int, float)) else "—"
                    rows_html.append(
                        f'<div class="psx-mover"><div class="psx-avatar">{_initials(a["symbol"])}</div>'
                        f'<div><div class="sym">{a["symbol"]} &nbsp;{badges}</div>'
                        f'<div class="co">{a.get("name") or ""} · {a["vol_x_avg"]}x avg vol · CMF {cmf_str}</div></div>'
                        f'<div class="right"><div class="price">{a["price"]}</div>'
                        f'<div class="chg {cls}">{arrow} {abs(a["pct"]):.2f}%</div></div></div>'
                    )
                st.markdown(f'<div class="psx-card">{"".join(rows_html)}</div>', unsafe_allow_html=True)
                st.caption(r.get("note", ""))
            else:
                st.info(f"Scanned {r.get('scanned', 0)} symbols — nothing crossed "
                        "the surge/accumulation thresholds right now.")

        _render_alerts(_session_cache("alerts_result", lambda: _get("/watchlist/alerts"), ttl=300))

        with st.expander("Whole-market custom scan (on-demand, uses far more data than the watchlist above)"):
            a1, a2, a3 = st.columns(3)
            with a1:
                al_min_vol = st.number_input("Min volume", step=50_000, key="al_vol",
                                              on_change=_sync_cb("min_volume", "al_vol"))
            with a2:
                al_surge_x = st.number_input("Surge threshold (x avg)", value=2.0, step=0.5, key="al_surge")
            with a3:
                al_limit = st.number_input("Scan top-N liquid", step=10, key="al_limit",
                                            on_change=_sync_cb("limit", "al_limit"))
            al_token = _admin_token_input("al_token")
            if st.button("Run custom alert scan", type="primary"):
                params = {"min_volume": al_min_vol, "volume_surge_x": al_surge_x, "limit": al_limit}
                if al_token:
                    params["token"] = al_token
                with st.spinner("Scanning for volume surges and accumulation/distribution..."):
                    r = requests.get(f"{BACKEND}/alerts", params=params, timeout=180).json()
                if r.get("status") == "forbidden":
                    st.error(r.get("reason"))
                else:
                    _render_alerts(r)

    with st.container(border=True):
        st.markdown('<div class="psx-panel-title">📡 Live Tape (psxterminal.com, supplementary)</div>',
                    unsafe_allow_html=True)
        tape = _get("/live-tape")
        if tape.get("status") == "ok":
            st.text(tape.get("summary", ""))
            if tape.get("alerts"):
                st.dataframe(pd.DataFrame(tape["alerts"]), use_container_width=True)
        else:
            st.info("Not available — psxterminal.com stopped publishing per-stock "
                    "live data (the endpoint now returns 403/404, confirmed by "
                    "direct testing, not a bug here). See the Live indices section "
                    "on the More tab for what's still genuinely live from that "
                    "source (KSE100/KMI30/KSE30/ALLSHR).")

# --------------------------------------------------------- Stock Research ----
with tab_dss:
    st.markdown('<div class="psx-section-eyebrow">STOCK RESEARCH</div>'
                '<div class="psx-section-title">Deep-Dive Analysis</div>',
                unsafe_allow_html=True)
    with st.expander("How this works", expanded=False):
        st.caption("Every engine's read on a single symbol — psx_brain's Verdict, the blended Decision, and the "
                   "full Decision Support System (confluence matrix, Wyckoff, candlesticks, price action, "
                   "backtested stats). Hierarchy of evidence: Market Regime → Sector Regime → Stock Structure → "
                   "Wyckoff → Supply/Demand → Candlesticks → Price Action → Relative Strength → Risk/Reward → "
                   "Final Decision. Pick a symbol below, or click a row on the Screener tab.")

    if "research_symbol" not in st.session_state:
        st.session_state.research_symbol = "OGDC"
    dss_picks = ["OGDC", "PPL", "HBL", "UBL", "LUCK", "FFC", "ENGRO", "MCB", "SYS", "MARI"]
    _row1 = st.columns(6)
    for i, p in enumerate(dss_picks[:5]):
        if _row1[i].button(p, key=f"dsspick_{p}",
                           type="primary" if st.session_state.research_symbol == p else "secondary",
                           use_container_width=True):
            st.session_state.research_symbol = p
    with _row1[5]:
        dss_typed = st.text_input("Symbol", value="", key="dss_typed",
                                  label_visibility="collapsed", placeholder="Type symbol...")
    _row2 = st.columns(5)
    for i, p in enumerate(dss_picks[5:]):
        if _row2[i].button(p, key=f"dsspick_{p}",
                           type="primary" if st.session_state.research_symbol == p else "secondary",
                           use_container_width=True):
            st.session_state.research_symbol = p
        if dss_typed.strip():
            st.session_state.research_symbol = dss_typed.strip().upper()
    dss_symbol = st.session_state.research_symbol

    if dss_symbol:
        d = _get(f"/dss/{dss_symbol}")
        if d.get("status") != "ok":
            st.warning(d.get("reason") or "Decision Support unavailable for this symbol.")
        else:
            q = d.get("quote") or {}
            names_dss = _company_names()
            cname = names_dss.get(dss_symbol)
            cls = "up" if (q.get("pct") or 0) >= 0 else "down"
            arrow = "▲" if (q.get("pct") or 0) >= 0 else "▼"
            st.markdown(
                f'<div class="psx-stock-hero"><div class="psx-avatar">{_initials(dss_symbol)}</div>'
                f'<div><div class="sym">{dss_symbol}</div>'
                f'<div class="co">{cname or "—"}{" · " + q.get("sector","") if q.get("sector") else ""}</div></div>'
                f'<div class="right"><div class="price">{q.get("price","—")}</div>'
                f'<div class="chg {cls}">{arrow} {abs(q.get("pct") or 0):.2f}%</div></div></div>',
                unsafe_allow_html=True)

            with st.spinner("Generating AI Analyst Synthesis..."):
                try:
                    _ai_resp = requests.post(
                        f"{BACKEND}/ai/stock-research-summary",
                        json={
                            "ticker": dss_symbol,
                            "dss_score": d.get("evidence_score"),
                            "technical_data": {
                                "confidence_grade": d.get("confidence_grade"),
                                "final_action": d.get("final_action"),
                                "confluence_matrix": d.get("confluence_matrix"),
                            },
                            "recent_news": (d.get("event_risk") or {}).get("items"),
                        },
                        timeout=30,
                    ).json()
                    _ai_summary = _ai_resp.get("summary", "AI summary unavailable.")
                except Exception:
                    _ai_summary = ("AI Analyst Synthesis unavailable right now — the backend's "
                                    "/ai/stock-research-summary endpoint could not be reached.")
            st.info(f"**AI Analyst Synthesis**\n\n{_ai_summary}", icon="🧠")

            event_risk = d.get("event_risk") or {}
            if event_risk.get("level") == "HIGH":
                st.error(f"🚨 EVENT RISK: HIGH — {event_risk.get('reason','')} "
                         f"Score capped at {event_risk.get('score_cap')}/100 as a result.")
                for it in event_risk.get("items", [])[:2]:
                    st.caption(f"• {it.get('date','')}: {it.get('title','')}")
            elif event_risk.get("level") == "MEDIUM":
                st.warning(f"⚠️ EVENT RISK: MEDIUM — {event_risk.get('reason','')}")
                for it in event_risk.get("items", [])[:2]:
                    st.caption(f"• {it.get('date','')}: {it.get('title','')}")

            sstate = d.get("signal_state") or {}
            slc = d.get("since_last_check")
            st.markdown(f'<span class="psx-badge watch">📍 {sstate.get("stage","NO STRUCTURE DETECTED")}</span>',
                        unsafe_allow_html=True)
            if slc is None:
                st.caption("First time this symbol has been checked — nothing to compare against yet.")
            elif slc.get("meaningful_change"):
                delta = slc.get("score_delta", 0)
                delta_str = f"{delta:+.1f}"
                bits = []
                if slc.get("action_changed"):
                    bits.append(f"action changed from **{slc.get('prior_action')}**")
                if slc.get("grade_changed"):
                    bits.append(f"grade changed from **{slc.get('prior_grade')}**")
                if slc.get("new_events"):
                    bits.append(f"new Wyckoff event(s): **{', '.join(slc['new_events'])}**")
                st.info(f"🔔 Since last check ({slc.get('prior_checked_at','')[:16].replace('T',' ')}): "
                        f"score {delta_str} — " + "; ".join(bits))
            else:
                st.caption(f"No meaningful change since last check "
                           f"({slc.get('prior_checked_at','')[:16].replace('T',' ')}).")

            wev = _get(f"/wyckoff-events/{dss_symbol}")  # needed by both the LIVE tab's chart and the TECHNICALS tab's event timeline

            st.markdown('<div class="psx-section-eyebrow">DEEP DIVE</div>'
                        '<div class="psx-section-title">Live · Verdict · Fundamentals · Technicals · Announcements · Profile · Competitors</div>',
                        unsafe_allow_html=True)
            subtab_live, subtab_verdict, subtab_fund, subtab_tech, subtab_ann, subtab_profile, subtab_comp = st.tabs(
                ["🔴 LIVE", "📊 VERDICT", "💰 FUNDAMENTALS", "📈 TECHNICALS",
                 "📢 ANNOUNCEMENTS", "🏢 PROFILE", "⚖️ COMPETITORS"]
            )
            with subtab_live:
                st.markdown('<div class="psx-section-eyebrow">INTERACTIVE CHART</div>'
                            '<div class="psx-section-title">Price, Volume & Wyckoff Events</div>',
                            unsafe_allow_html=True)
                with st.container(border=True):
                    ohlc = _get(f"/ohlc/{dss_symbol}", limit=260)
                    if isinstance(ohlc, list) and ohlc:
                        tr = (d.get("wyckoff") or {}).get("trading_range") or {}
                        fig = build_wyckoff_chart(ohlc, wev if wev.get("status") == "ok" else None,
                                                  support=tr.get("support"), resistance=tr.get("resistance"),
                                                  title=f"{dss_symbol} — daily")
                        if fig:
                            st.plotly_chart(fig, use_container_width=True)
                            st.caption("Markers: SC/AR/ST/Spring/Test/SOS/LPS (accumulation, teal) · "
                                       "PSY/BC/UT/SOW/LPSY (distribution, red) — from the same event scan "
                                       "shown in the timeline below. Dotted lines mark the current trading range.")
                    else:
                        st.caption("No stored true-OHLC for this symbol yet — backfill it from the More tab.")

                st.markdown('<div class="psx-section-eyebrow">DAY\'S RANGE</div>'
                            '<div class="psx-section-title">Price Stats</div>', unsafe_allow_html=True)
                with st.container(border=True):
                    day_gauge = _range_gauge_html(q.get("low"), q.get("high"), q.get("price"),
                                                  lo_label="Day Low", hi_label="Day High")
                    if day_gauge:
                        st.markdown(day_gauge, unsafe_allow_html=True)
                    lv1, lv2, lv3, lv4 = st.columns(4)
                    lv1.metric("Volume", _fmt_vol(q.get("volume")))
                    lv2.metric("Open", q.get("open") if q.get("open") is not None else "—")
                    lv3.metric("LDCP", q.get("ldcp") if q.get("ldcp") is not None else "—")
                    chg = q.get("change")
                    lv4.metric("Change", f"{chg:+.2f}" if isinstance(chg, (int, float)) else "—")
                    st.caption("Today's range shown (52-week range not yet tracked)")

            with subtab_verdict:
                st.markdown('<div class="psx-section-eyebrow">OTHER ENGINES\' OPINIONS</div>'
                            '<div class="psx-section-title">Cross-Check: psx_brain Verdict & Blended Decision</div>',
                            unsafe_allow_html=True)
                st.caption("Two independent engines — agreement strengthens conviction, disagreement warrants investigation.")
                colA, colB = st.columns(2)
                with colA, st.container(border=True):
                    st.markdown('<div class="psx-panel-title">🧭 Verdict (psx_brain)</div>', unsafe_allow_html=True)
                    v = _get(f"/verdict/{dss_symbol}")
                    if v.get("status") == "ok":
                        st.markdown(_badge(v["verdict"]) +
                                    f'&nbsp;&nbsp;score **{v["score"]}** · confidence **{v["confidence"]}/100**',
                                    unsafe_allow_html=True)
                        st.caption(f"history: {v.get('history_source')}")
                        l = v.get("levels", {})
                        st.write(f"Trigger {l.get('trigger')} · Stop {l.get('stop')} · "
                                 f"T1 {l.get('t1')} · T2 {l.get('t2')} · T3 {l.get('t3')} · "
                                 f"R:R {l.get('rr')} · size {l.get('size_pct')}%")
                        if v.get("bull"):
                            st.success("\n".join("• " + x for x in v["bull"]))
                        if v.get("bear"):
                            st.error("\n".join("• " + x for x in v["bear"]))
                        if v.get("flags"):
                            st.warning("\n".join("• " + x for x in v["flags"]))
                    else:
                        st.info(v.get("reason", "Verdict unavailable."))
                with colB, st.container(border=True):
                    st.markdown('<div class="psx-panel-title">⚖️ Decision (technical + fundamentals + news + risk)</div>',
                                unsafe_allow_html=True)
                    dres = _get(f"/decision/{dss_symbol}", record=False)
                    if dres.get("status") == "unavailable":
                        st.info(dres.get("reason"))
                    elif "decision" in dres:
                        dec = dres["decision"]
                        st.markdown(_badge(dec.get("signal")) +
                                    f'&nbsp;&nbsp;confidence **{dec.get("confidence")}**', unsafe_allow_html=True)
                        if dec.get("reasons"):
                            st.write("　·　".join(dec["reasons"]))
                        bz1, bz2 = dec.get("buy_zone_low"), dec.get("buy_zone_high")
                        if bz1 is not None:
                            st.caption(f"Buy zone: {bz1} – {bz2}  ·  confluence "
                                       f"{dec.get('confluence')} ({', '.join(dec.get('confluence_dims', []))})")
                    if isinstance(dres.get("engines"), dict):
                        with st.expander("Engine breakdown (technical / fundamentals / regime / shariah / risk)"):
                            for ename, block in dres["engines"].items():
                                st.markdown(f"*{ename}*")
                                st.table(pd.DataFrame(
                                    [(k, bv) for k, bv in block.items() if not isinstance(bv, (dict, list))],
                                    columns=["field", "value"]))

                grade = d.get("confidence_grade", "F")
                grade_cls = "grade-strong" if grade in ("A+", "A") else "grade-weak" if grade in ("D", "F") else "grade-mid"
                action = d.get("final_action", "NEUTRAL")
                with st.container(border=True):
                    sc1, sc2 = st.columns([1, 2])
                    with sc1:
                        st.markdown(
                            f'<div class="psx-score-hero">'
                            f'<div><div class="psx-score-num">{d.get("evidence_score")}<span style="font-size:1.1rem;color:var(--sub);">/100</span></div>'
                            f'<div class="psx-score-sub">Evidence Score · {d.get("score_basis","")}</div></div>'
                            f'</div>', unsafe_allow_html=True)
                        st.markdown(f'<span class="psx-badge {grade_cls}">Grade {grade}</span>&nbsp;&nbsp;'
                                    f'{_badge(action)}', unsafe_allow_html=True)
                        st.caption(f"{d.get('bullish_components')} bullish vs {d.get('bearish_components')} "
                                   "bearish components (of those with real data).")
                    with sc2:
                        r = d.get("risk", {})
                        gauge = _range_gauge_html(r.get("invalidation"), r.get("target_1"), q.get("price"),
                                                  lo_label="Invalidation", hi_label="Target 1")
                        if gauge:
                            st.markdown(gauge, unsafe_allow_html=True)
                            rm3, rm4 = st.columns(2)
                            rm3.metric("Target 2", r.get("target_2") or "—")
                            rm4.metric("R : R", r.get("reward_risk") or "—")
                        else:
                            rm1, rm2, rm3, rm4 = st.columns(4)
                            rm1.metric("Invalidation", r.get("invalidation") or "—")
                            rm2.metric("Target 1", r.get("target_1") or "—")
                            rm3.metric("Target 2", r.get("target_2") or "—")
                            rm4.metric("R : R", r.get("reward_risk") or "—")
                        if not r.get("liquidity_ok"):
                            st.warning("Below the liquidity gate — confidence in every signal here is reduced.")
                        vr = d.get("volatility_regime") or {}
                        if vr.get("status") == "ok":
                            st.caption(f"📊 Volatility regime: **{vr.get('regime')}** "
                                       f"(ATR {vr.get('atr_pct_of_price')}% of price, "
                                       f"{vr.get('percentile_vs_own_history')}th percentile of its own history) "
                                       "— adjust stop distance accordingly, never a fixed -2%/-5%.")

                dq = d.get("data_quality") or {}
                liq = d.get("liquidity") or {}
                ss = d.get("stop_loss_sanity") or {}
                pq = d.get("position_quality") or {}
                with st.container(border=True):
                    st.markdown('<div class="psx-panel-title">🧪 Data Quality, Liquidity & Trade Structure</div>',
                                unsafe_allow_html=True)
                    qc1, qc2, qc3, qc4 = st.columns(4)
                    qc1.metric("Data quality", f"{dq.get('score','—')}/100" if dq.get("score") is not None else "—")
                    qc2.metric("Liquidity tier", liq.get("tier", "—"))
                    qc3.metric("Stop sanity", f"{ss.get('atr_multiple','—')}× ATR" if ss.get("atr_multiple") else "—")
                    qc4.metric("Position quality", f"{pq.get('score','—')}/100" if pq.get("score") is not None else "—")
                    if dq.get("score") is not None and dq["score"] < 90:
                        st.caption(f"⚠️ Data quality {dq['score']}/100 — {dq.get('issues')}")
                    if liq.get("confidence_multiplier", 1.0) < 1.0:
                        st.caption(f"⚠️ {liq.get('tier')} — confidence multiplier {liq.get('confidence_multiplier')}× "
                                   "applied to the evidence score.")
                    if ss.get("status") == "ok":
                        st.caption(f"🛑 {ss.get('verdict')}")
                    if pq.get("breakdown"):
                        bd = pq["breakdown"]
                        st.caption(f"Position quality breakdown — setup {bd.get('setup_quality')}, "
                                   f"stop {bd.get('stop_quality')}, liquidity {bd.get('liquidity_quality')}, "
                                   f"R:R {bd.get('reward_risk_quality')}, market alignment {bd.get('market_alignment_quality')}")

                st.markdown('<div class="psx-section-eyebrow">THREE DIFFERENT NUMBERS</div>'
                            '<div class="psx-section-title">Evidence · Historical Edge · Calibrated Frequency</div>',
                            unsafe_allow_html=True)
                with st.container(border=True):
                    st.caption("These measure three different things — never collapsed into one 'confidence'.")
                    tn1, tn2, tn3 = st.columns(3)
                    with tn1:
                        st.metric("Evidence Score", f"{d.get('evidence_score')}/100")
                        st.caption("How strongly current analytical engines agree — not a probability.")
                    he = d.get("historical_edge")
                    with tn2:
                        st.metric("Historical OOS Edge", f"{he['oos_expectancy_pct']:+.2f}%" if he else "—")
                        st.caption(f"n={he['n']} in held-out test data" if he else
                                   "No matching pattern in the walk-forward cache yet.")
                    cw = d.get("calibrated_win_frequency")
                    with tn3:
                        st.metric("Calibrated Win Frequency", f"{cw['actual_in_test_pct']}%" if cw else "—")
                        st.caption(f"vs {cw['predicted_from_train_pct']}% predicted from train (n={cw['n']})" if cw else
                                   "No calibration bin match yet.")

                    gates = d.get("gates") or {}
                    fired = [k for k in ("structural_veto", "rr_below_1_5", "oos_negative")
                            if gates.get(k)] + (["liquidity_tier:" + gates["liquidity_tier"]]
                                                if gates.get("liquidity_tier") in ("Illiquid", "Very Illiquid") else [])
                    if fired:
                        reasons = []
                        if gates.get("structural_veto"):
                            reasons.append("Wyckoff structure reads distribution/markdown-like, or an Upthrust is "
                                           "confirmed/candidate")
                        if gates.get("rr_below_1_5"):
                            reasons.append("Reward/risk is below 1.5")
                        if gates.get("oos_negative"):
                            reasons.append("This pattern's out-of-sample expectancy is negative in the walk-forward cache")
                        if gates.get("liquidity_tier") in ("Illiquid", "Very Illiquid"):
                            reasons.append(f"Liquidity tier is {gates['liquidity_tier']}")
                        st.warning("**Why not a stronger BUY?** The additive evidence score alone would have "
                                  "claimed more — capped because: " + "; ".join(reasons) + ".")
                    else:
                        st.caption("No gate capped this action — the final action reflects the additive score directly.")

                st.markdown('<div class="psx-section-eyebrow">CONFLUENCE MATRIX</div>'
                            '<div class="psx-section-title">Signal Confluence</div>', unsafe_allow_html=True)
                with st.expander("⚖️ View Raw DSS Scoring"):
                    rows_html = []
                    for c in d.get("confluence_matrix", []):
                        stance = c["stance"]
                        pts = c["signed_points"]
                        if stance == "pending":
                            fill = ""
                            pts_html = '<span style="color:var(--sub);font-style:italic;">pending</span>'
                        else:
                            width = min(50, abs(pts) / max(1, c["weight"]) * 50)
                            fillcls = "bullish" if stance == "bullish" else "bearish" if stance == "bearish" else ""
                            fill = f'<div class="bar-fill {fillcls}" style="width:{width}%"></div>' if fillcls else ""
                            pts_cls = "up" if pts > 0 else "down" if pts < 0 else ""
                            pts_html = f'<span class="comp-pts {pts_cls}">{pts:+.1f}</span>'
                        rows_html.append(
                            f'<div class="psx-conf-row"><div class="bar-track">{fill}</div>'
                            f'<div class="comp-name">{c["component"]} <span style="color:var(--sub);font-weight:400;">'
                            f'(w={c["weight"]})</span></div>{pts_html}'
                            f'<div class="comp-detail">{c["detail"]}</div></div>'
                        )
                    st.markdown("".join(rows_html), unsafe_allow_html=True)

                st.markdown('<div class="psx-section-eyebrow">SCENARIOS</div>'
                            '<div class="psx-section-title">Three-Scenario Analysis</div>', unsafe_allow_html=True)
                with st.container(border=True):
                    ts = d.get("three_scenarios", {})
                    for kind, label in (("bullish", "🟢 Bullish Case"), ("base", "⚪ Base Case"), ("bearish", "🔴 Bearish Case")):
                        sc = ts.get(kind, {})
                        st.markdown(
                            f'<div class="psx-scenario-card {kind}"><b>{label}</b><br>'
                            f'<b>What must happen:</b> {sc.get("what_must_happen","—")}<br>'
                            f'<b>Then:</b> {sc.get("then","—")}</div>', unsafe_allow_html=True)

                ec1, ec2 = st.columns(2)
                with ec1, st.container(border=True):
                    st.markdown('<div class="psx-panel-title">🎯 Entry Engine</div>', unsafe_allow_html=True)
                    ee = d.get("entry_engine", {})
                    for k, label in (("aggressive", "Aggressive"), ("standard", "Standard"), ("conservative", "Conservative")):
                        e = ee.get(k, {})
                        st.markdown(f"**{label}: {e.get('price') or '—'}**  \n{e.get('reason','')}")
                with ec2, st.container(border=True):
                    st.markdown('<div class="psx-panel-title">🧭 Market & Sector Regime</div>', unsafe_allow_html=True)
                    mr = d.get("market_regime") or {}
                    sr = d.get("sector_regime") or {}
                    st.markdown(f"**KSE-100:** {mr.get('label','—')} (breadth {mr.get('breadth_pct','—')}%, "
                                f"avg chg {mr.get('avg_change_pct','—')}%)")
                    if sr:
                        st.markdown(f"**Sector ({sr.get('sector','—')}):** breadth {sr.get('breadth_pct','—')}%, "
                                    f"avg chg {sr.get('avg_change_pct','—')}%, strength {sr.get('strength','—')}")
                    else:
                        st.caption("Sector rotation data unavailable.")

                ws = d.get("weekly_structure") or {}
                if ws.get("status") == "ok":
                    st.caption(f"📅 **Weekly structure** (strategic timeframe, {ws.get('bars')} weeks): "
                               f"{(ws.get('structure') or {}).get('trend','—')}")

            with subtab_tech:
                st.markdown('<div class="psx-section-eyebrow">SUPPORTING DETAIL</div>'
                            '<div class="psx-section-title">Technical Stack & Candlestick Structure</div>',
                            unsafe_allow_html=True)
                _tech_raw_expander = st.expander("🛠️ View Raw Technical Breakdown")
                tcol1, tcol2, tcol3 = _tech_raw_expander.columns(3)
                with tcol1, st.container(border=True):
                    st.markdown('<div class="psx-panel-title">📐 Wyckoff (quick read)</div>', unsafe_allow_html=True)
                    w = _get(f"/wyckoff-pro/{dss_symbol}")
                    if w.get("phase"):
                        st.markdown(_badge(w["phase"]), unsafe_allow_html=True)
                        tr_w = w.get("trading_range", {})
                        if tr_w:
                            st.caption(f"Range: {tr_w.get('support')} – {tr_w.get('resistance')} "
                                       f"({tr_w.get('width_pct')}% wide, {tr_w.get('bars')} bars)")
                        st.write(f"Spring: {w.get('spring', {}).get('status', '—')}  ·  "
                                 f"Upthrust: {w.get('upthrust', {}).get('status', '—')}")
                    else:
                        st.info(w.get("reason") or "Needs ≥50 true-OHLC sessions — backfill from More tab.")
                with tcol2, st.container(border=True):
                    st.markdown('<div class="psx-panel-title">📊 Technical (full V1 stack)</div>', unsafe_allow_html=True)
                    t = _get(f"/technical-pro/{dss_symbol}")
                    if t.get("status") == "ok":
                        tech = t["technical"]
                        st.markdown(_badge(tech.get("classification")) +
                                    f'&nbsp;&nbsp;score **{tech.get("score")}**', unsafe_allow_html=True)
                        rsi_kind, rsi_tag = _rsi_verdict(tech.get("rsi"))
                        adx_kind, adx_tag = _adx_verdict(tech.get("adx_proxy"))
                        st.markdown(
                            '<div class="psx-ind-grid">'
                            + _ind_pill_html("RSI", tech.get("rsi"), rsi_kind, rsi_tag)
                            + _ind_pill_html("ATR%", tech.get("atr_pct"), "neutral", "VOLATILITY")
                            + _ind_pill_html("ADX", tech.get("adx_proxy"), adx_kind, adx_tag)
                            + '</div>', unsafe_allow_html=True)
                        if tech.get("notes"):
                            st.write("\n".join("• " + n for n in tech["notes"]))
                        st.caption(f"Stop {tech.get('stop_loss')} · Target1 {tech.get('target1')} · "
                                   f"Target2 {tech.get('target2')} · R:R {tech.get('risk_reward')} · "
                                   f"source: {tech.get('history_source')}")
                    else:
                        st.info(t.get("reason", "Technical-pro unavailable."))
                with tcol3, st.container(border=True):
                    st.markdown('<div class="psx-panel-title">🕯️ Candlestick patterns</div>', unsafe_allow_html=True)
                    it = _get(f"/intelligence/{dss_symbol}")
                    if it.get("status") == "awaiting_true_ohlcv" or "sessions" not in it:
                        st.info(it.get("message") or
                                "No true OHLC stored for this symbol yet. Backfill it "
                                "from More → Backfill true OHLC.")
                    else:
                        st.caption(f"{it['sessions']} true-OHLC sessions · ATR14 "
                                   f"{it.get('atr14') and round(it['atr14'], 2)}")
                        if it.get("candles"):
                            st.success(", ".join(it["candles"]))
                        else:
                            st.caption("No candlestick pattern on the most recent bar "
                                       "(doji/hammer/engulfing etc. don't fire every day — "
                                       "this is a normal, non-error result).")
                        st.write(f"Structure: {it.get('structure', {}).get('trend', '—')}, "
                                 f"BOS {it.get('structure', {}).get('bos') or 'none'}")

                st.markdown('<div class="psx-section-eyebrow">RELATIVE STRENGTH</div>'
                            '<div class="psx-section-title">Stock vs KSE-100 vs Sector</div>', unsafe_allow_html=True)
                with st.container(border=True):
                    rss = _get(f"/relative-strength-series/{dss_symbol}", lookback=252)
                    if rss.get("status") == "ok" and rss.get("dates"):
                        rsdf = pd.DataFrame({"date": pd.to_datetime(rss["dates"]), dss_symbol: rss["stock"],
                                             "KSE-100": rss["index"], "Sector avg": rss["sector"]})
                        rsfig = go.Figure()
                        rsfig.add_trace(go.Scatter(x=rsdf["date"], y=rsdf[dss_symbol], name=dss_symbol,
                                                   line=dict(color="#0D9488", width=2)))
                        if rsdf["KSE-100"].notna().any():
                            rsfig.add_trace(go.Scatter(x=rsdf["date"], y=rsdf["KSE-100"], name="KSE-100",
                                                       line=dict(color="#64748B", width=1.5, dash="dot")))
                        if rsdf["Sector avg"].notna().any():
                            rsfig.add_trace(go.Scatter(x=rsdf["date"], y=rsdf["Sector avg"], name="Sector avg",
                                                       line=dict(color="#F59E0B", width=1.5, dash="dash")))
                        rsfig.update_layout(height=320, margin=dict(l=10, r=10, t=20, b=10),
                                            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                            legend=dict(orientation="h", y=1.1), font=dict(size=11),
                                            yaxis_title="Rebased to 100")
                        st.plotly_chart(rsfig, use_container_width=True)
                        st.caption(rss.get("note", ""))
                    else:
                        st.caption("Not enough stored true-OHLC to plot relative strength yet.")

            with subtab_tech:
                st.markdown('<div class="psx-section-eyebrow">WYCKOFF DETAIL</div>'
                            '<div class="psx-section-title">Event Timeline & 9 Buying/Selling Tests</div>',
                            unsafe_allow_html=True)
                if wev.get("status") == "ok":
                    wc1, wc2 = st.columns(2)
                    with wc1, st.container(border=True):
                        st.markdown('<div class="psx-panel-title">📈 Accumulation Sequence</div>', unsafe_allow_html=True)
                        accum = wev.get("accumulation", {})
                        if accum.get("events"):
                            st.dataframe(pd.DataFrame(accum["events"]), use_container_width=True, hide_index=True)
                        else:
                            st.caption("No accumulation events detected in the scanned window.")
                        bt = wev.get("buying_tests", {})
                        st.markdown(f"**Buying Tests: {bt.get('passed')}/9 passed**")
                        st.dataframe(pd.DataFrame(bt.get("tests", [])), use_container_width=True, hide_index=True, height=250)
                    with wc2, st.container(border=True):
                        st.markdown('<div class="psx-panel-title">📉 Distribution Sequence</div>', unsafe_allow_html=True)
                        distrib = wev.get("distribution", {})
                        if distrib.get("events"):
                            st.dataframe(pd.DataFrame(distrib["events"]), use_container_width=True, hide_index=True)
                        else:
                            st.caption("No distribution events detected in the scanned window.")
                        st_ = wev.get("selling_tests", {})
                        st.markdown(f"**Selling Tests: {st_.get('passed')}/9 passed**")
                        st.dataframe(pd.DataFrame(st_.get("tests", [])), use_container_width=True, hide_index=True, height=250)
                else:
                    st.caption(wev.get("reason") or "Wyckoff event detail unavailable — needs true-OHLC history.")

                with st.container(border=True):
                    st.markdown('<div class="psx-panel-title">📊 Al Brooks Price Action</div>', unsafe_allow_html=True)
                    pa = _get(f"/price-action/{dss_symbol}")
                    if pa.get("status") == "ok":
                        ts_ = pa.get("trend_strength", {})
                        if ts_.get("status") == "ok":
                            st.markdown(f"**Trend strength score: {ts_.get('score')}/100** "
                                        f"(closes near extreme {ts_.get('closes_near_extreme')}, "
                                        f"follow-through: {ts_.get('follow_through')})")
                        bq = pa.get("breakout_quality", {})
                        if bq.get("status") == "ok":
                            st.markdown(f"**Breakout: {bq.get('grade')} (score {bq.get('score')})** — "
                                        f"vol×avg {bq.get('volume_ratio')}, close position {bq.get('close_position')}, "
                                        f"follow-through confirmed: {bq.get('follow_through_confirmed')}")
                        else:
                            st.caption(bq.get("status", "No breakout in the recent window."))
                        with st.expander("Last 10 bars, Al Brooks classification"):
                            st.dataframe(pd.DataFrame(pa.get("recent_bars", [])), use_container_width=True, hide_index=True)
                    else:
                        st.caption(pa.get("reason") or "Price action detail unavailable.")

            with subtab_fund:
                st.markdown('<div class="psx-section-eyebrow">FUNDAMENTALS</div>'
                            '<div class="psx-section-title">Earnings, Profitability & Valuation</div>',
                            unsafe_allow_html=True)
                with st.container(border=True):
                    st.markdown('<div class="psx-panel-title">💰 Fundamentals — free (PSX company page + sector blend)</div>',
                                unsafe_allow_html=True)
                    fund_engine = (dres.get("engines", {}) or {}).get("fundamentals") if isinstance(dres, dict) else None
                    if fund_engine and fund_engine.get("have"):
                        st.metric("Fundamentals score", fund_engine.get("score"))
                        st.write("\n".join("• " + h for h in fund_engine["have"]))
                        st.caption(f"As of {fund_engine.get('as_of')} — sector-relative blend "
                                   "(fundamentals_analyzer.py, scraped free, no LLM).")
                    else:
                        st.info("No sector-relative blend cached for this symbol yet — "
                                "run Backfill fundamentals (More tab) or POST /backfill-fundamentals.")
                    with st.expander("psxwatch deep engine (53-metric ratios) — needs ANTHROPIC_API_KEY"):
                        fd = _get(f"/fundamentals-deep/{dss_symbol}")
                        if fd.get("status") == "ok":
                            ratios = fd.get("ratios", {})
                            st.caption(f"{fd.get('ticker')} · period ending {fd.get('period_end')} "
                                       f"({fd.get('months')} months) · sector {fd.get('sector')}")
                            st.dataframe(pd.DataFrame(sorted(ratios.items()), columns=["metric", "value"]),
                                        use_container_width=True, height=300)
                        else:
                            st.info(fd.get("reason", "Not available."))
            with subtab_profile:
                st.markdown('<div class="psx-section-eyebrow">COMPANY SNAPSHOT</div>'
                            '<div class="psx-section-title">Profile</div>', unsafe_allow_html=True)
                with st.container(border=True):
                    pv1, pv2, pv3 = st.columns(3)
                    pv1.metric("Sector", q.get("sector") or "—")
                    pv2.metric("Shariah", "Compliant" if q.get("shariah") else "Not verified compliant")
                    pv3.metric("Index membership", (q.get("listed") or "—").split(",")[0])
                    if q.get("shariah_status"):
                        st.caption(q["shariah_status"])
                    fpv = _get(f"/fundamentals/{dss_symbol}")
                    if fpv.get("raw_available"):
                        st.markdown("**Latest scraped financials (PSX company page)**")
                        fp_rows = [(k, v) for k, v in fpv.items() if k not in ("symbol", "source", "raw_available")]
                        st.table(pd.DataFrame(fp_rows, columns=["field", "value"]))
                        st.caption(f"Source: {fpv.get('source')}")
                st.markdown('<div class="psx-section-eyebrow">NEWS & EXPOSURE</div>'
                            '<div class="psx-section-title">News Sentiment & Driver Exposure</div>',
                            unsafe_allow_html=True)
                with st.container(border=True):
                    st.markdown('<div class="psx-panel-title">📰 News — free (deterministic keyword scorer)</div>',
                                unsafe_allow_html=True)
                    nv = _get(f"/news-verdict/{dss_symbol}")
                    if nv.get("status") == "ok":
                        nvv = nv["verdict"]
                        st.markdown(_badge(nvv.get("direction")) +
                                    f'&nbsp;&nbsp;materiality **{nvv.get("materiality")}** · '
                                    f'confidence **{nvv.get("confidence")}**', unsafe_allow_html=True)
                        if nvv.get("headlines"):
                            st.write("\n".join("• " + h for h in nvv["headlines"]))
                        if nvv.get("sources"):
                            st.caption(" · ".join(nvv["sources"][:3]))
                    else:
                        st.info(nv.get("note", "No fresh headline matched this ticker this run."))
                    with st.expander("Driver exposure (psxwatch priors) + evidence-quoted news scores"):
                        ex = _get(f"/exposure/{dss_symbol}")
                        if ex.get("status") == "ok" and ex.get("exposures"):
                            st.dataframe(pd.DataFrame(ex["exposures"]), use_container_width=True)
                            st.caption(ex.get("note", ""))
                        else:
                            st.info(ex.get("reason", "No stored exposure priors."))
                        ni = _get(f"/news-impact/{dss_symbol}")
                        if ni.get("status") == "ok" and ni.get("items"):
                            st.dataframe(pd.DataFrame(ni["items"]), use_container_width=True)
                        else:
                            st.info(ni.get("reason", "No stored news impact scores (needs ANTHROPIC_API_KEY)."))
            with subtab_verdict:
                with st.expander("📜 Audit trail — past snapshots for this symbol"):
                    hist = _get(f"/dss/{dss_symbol}/history")
                    snaps = hist.get("snapshots", [])
                    if snaps:
                        hdf = pd.DataFrame(snaps)
                        st.dataframe(hdf[["saved_at", "evidence_score", "confidence_grade", "final_action",
                                         "wyckoff_phase", "price", "invalidation", "target_1", "reward_risk"]],
                                    use_container_width=True, hide_index=True)
                    else:
                        st.caption("No prior snapshots yet.")

                with st.expander("📄 Formal 16-part stock report (STEP 61)"):
                    rep = _get(f"/dss/{dss_symbol}/report")
                    if rep.get("status") == "ok":
                        st.markdown(rep.get("report_markdown", ""))
                    else:
                        st.caption(rep.get("reason", "Report unavailable."))

                with st.expander("Full raw evidence (Wyckoff / verdict / decision engine outputs)"):
                    st.json({"wyckoff": d.get("wyckoff"), "verdict": d.get("verdict"), "decision": d.get("decision")})

                st.caption(d.get("note", ""))
            with subtab_ann:
                st.markdown('<div class="psx-section-eyebrow">OFFICIAL FILINGS</div>'
                            '<div class="psx-section-title">Announcements</div>', unsafe_allow_html=True)
                ann = _get(f"/announcement-intelligence/{dss_symbol}")
                items = ann.get("items") if isinstance(ann, dict) else None
                if items:
                    st.caption(ann.get("warning", ""))
                    for it in items[:20]:
                        materiality = (it.get("materiality") or "").upper()
                        mcls = "sell" if materiality == "HIGH" else "watch" if materiality == "MEDIUM" else "neutral"
                        st.markdown(
                            f'<div class="psx-card"><div style="display:flex;justify-content:space-between;align-items:flex-start;">'
                            f'<div><b>{it.get("title","")}</b><br>'
                            f'<span style="color:var(--sub);font-size:0.8rem;">{it.get("date","")}</span></div>'
                            f'<span class="psx-badge {mcls}">{materiality or "—"}</span></div>'
                            f'<div style="margin-top:8px;font-size:0.82rem;color:var(--sub);">Assessment: {it.get("direction","")}</div>'
                            f'</div>', unsafe_allow_html=True)
                else:
                    st.info((ann.get("reason") if isinstance(ann, dict) else None) or "No announcement data available for this symbol.")

            with subtab_comp:
                st.markdown('<div class="psx-section-eyebrow">PEER COMPARISON</div>'
                            f'<div class="psx-section-title">{dss_symbol} vs Sector Peers</div>', unsafe_allow_html=True)
                sector_ = q.get("sector")
                if sector_:
                    all_rows = _get("/market", min_volume=0)
                    all_rows = all_rows if isinstance(all_rows, list) else []
                    peers = [r for r in all_rows if isinstance(r, dict) and r.get("sector") == sector_
                             and r.get("symbol") != dss_symbol]
                    peers = sorted(peers, key=lambda r: -(r.get("volume") or 0))[:5]
                    if peers:
                        comp_rows = [{"symbol": dss_symbol, "price": q.get("price"), "chg %": q.get("pct"),
                                      "score": q.get("score"), "setup": q.get("setup")}]
                        for p in peers:
                            comp_rows.append({"symbol": p["symbol"], "price": p.get("price"),
                                              "chg %": p.get("pct"), "score": p.get("score"), "setup": p.get("setup")})
                        cdf = pd.DataFrame(comp_rows)
                        st.dataframe(cdf, use_container_width=True, hide_index=True,
                                    column_config={
                                        "score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.0f"),
                                        "chg %": st.column_config.NumberColumn(format="%.2f%%"),
                                        "price": st.column_config.NumberColumn(format="%.2f")})
                        st.caption(f"Same-sector peers ({sector_}) by traded volume — 'score' here is the same "
                                   "quick price/volume heuristic shown on the Home tab, not the Evidence Score. "
                                   "Type a peer's symbol into the picker above for its full DSS breakdown.")
                    else:
                        st.info("No other symbols found in this sector in today's market data.")
                else:
                    st.info("Sector unavailable for this symbol — can't find peers.")

# ------------------------------------------------------------ Patterns ----
with tab_patterns:
    _regime = _get("/patterns/regime")
    if _regime.get("status") == "ok":
        if _regime["label"] == "BULL":
            st.success("📈 **BULL** — KSE-100 above 200-day MA")
        elif _regime["label"] == "BEAR":
            st.warning("⚠️ **BEAR** — KSE-100 below 200-day MA · elevated pattern failure rates")
        else:
            st.info("➡️ **FLAT** — KSE-100 near its 200-day MA")
    else:
        st.info("Regime data unavailable")

    with st.sidebar:
        # CHANGE 7: regime snapshot card. No 52-week high/low in
        # /patterns/regime's response (only label/current/ma_200) --
        # no progress bar here, since that would be a fabricated range.
        if _regime.get("status") == "ok":
            _rg_label = _regime.get("label")
            _rg_current = _regime.get("current")
            _rg_ma = _regime.get("ma_200")
            _rg_pct = ((_rg_current - _rg_ma) / _rg_ma * 100) if _rg_ma else None
            if _rg_label == "BULL":
                _rg_header, _rg_fg, _rg_bg = "📈 BULL", "rgba(34,197,94,1)", "rgba(34,197,94,0.15)"
            elif _rg_label == "BEAR":
                _rg_header, _rg_fg, _rg_bg = "⚠️ BEAR", "rgba(240,71,91,1)", "rgba(240,71,91,0.15)"
            else:
                _rg_header, _rg_fg, _rg_bg = "➡️ FLAT", "rgba(139,150,163,1)", "rgba(139,150,163,0.15)"
            _rg_pct_line = (f"{abs(_rg_pct):.1f}% {'above' if _rg_pct >= 0 else 'below'} MA"
                             if _rg_pct is not None else "—")
            st.markdown(
                f'<div style="padding:12px;border-radius:8px;background:{_rg_bg};margin-bottom:12px;">'
                f'<div style="font-size:13px;font-weight:700;color:{_rg_fg};margin-bottom:4px;">{_rg_header}</div>'
                f'<div style="font-size:22px;font-weight:700;">{_rg_current:,.0f}</div>'
                f'<div style="font-size:11px;color:#8B96A3;margin-top:4px;">200-day MA: {_rg_ma:,.0f}</div>'
                f'<div style="font-size:11px;color:{_rg_fg};">{_rg_pct_line}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        else:
            st.info("Regime data unavailable")

        st.markdown("### 🕯️ Patterns")
        patterns_force_refresh = st.button(
            "🔄 Force Refresh", type="primary", use_container_width=True,
            key="patterns_force_refresh_all")
        with st.expander("Admin"):
            patterns_admin_token = st.text_input(
                "Token", type="password", key="patterns_sidebar_admin_token",
                label_visibility="collapsed", placeholder="Admin token…")
        st.divider()

    _pat_refresh_params = {}
    if patterns_force_refresh:
        _pat_refresh_params["force"] = "true"
        if patterns_admin_token:
            _pat_refresh_params["token"] = patterns_admin_token

    MOBILE_ROW_CAP = 50

    def _render_pattern_table(df, color_fn, key, column_config, date_col=None, rr_colour_col=None):
        """Shared table renderer for every pattern section below: caps to the
        MOBILE_ROW_CAP most recent rows (a full unlimited signals table --
        e.g. bearish engulfing's 1,600+ backtested-sample scale -- risks a
        silent render failure/blank screen on mobile browsers' DOM), applies
        the row-coloring style (if any), wires row-selection to open that
        symbol in Stock Research, and renders with the given column_config.

        rr_colour_col (Change 4): name of an R:R column to colour green/
        amber/red via _colour_rr. Chained onto the SAME Styler object
        color_fn already created (df.style.apply(...).map(...)) rather
        than a second, conflicting .style call -- a Styler only ever gets
        built once here, whether from row-tinting, R:R colouring, or both."""
        total = len(df)
        if date_col and date_col in df.columns:
            df = df.sort_values(date_col, ascending=False, kind="stable").reset_index(drop=True)
        if total > MOBILE_ROW_CAP:
            df = df.head(MOBILE_ROW_CAP).reset_index(drop=True)
        styled = df.style.apply(color_fn, axis=1) if color_fn else df
        if rr_colour_col and rr_colour_col in df.columns:
            if not hasattr(styled, "map"):  # still a plain DataFrame -- color_fn was None
                styled = styled.style
            styled = styled.map(_colour_rr, subset=[rr_colour_col])
        sel = st.dataframe(
            styled, use_container_width=True, hide_index=True,
            on_select="rerun", selection_mode="single-row", key=key,
            column_config=column_config)
        if total > MOBILE_ROW_CAP:
            st.caption(f"Showing {MOBILE_ROW_CAP} of {total} signals")
        srows = sel.selection.rows if sel and sel.selection else []
        if srows:
            sym_col = "symbol" if "symbol" in df.columns else "Symbol"
            sym = df.iloc[srows[0]][sym_col]
            st.session_state.research_symbol = sym
            st.toast(f"Opened {sym} in Stock Research →", icon="🎯")

    def _scan_status_banner(result, label):
        """Returns True if `result` has real hits to render, after handling
        the forbidden/running/error states every scan endpoint can return."""
        if result.get("status") == "forbidden":
            st.error(result.get("reason"))
            return False
        if result.get("status") == "running":
            st.info(result.get("reason") or "Scan running in the background for the first time — check back shortly.")
            return False
        if result.get("status") != "ok":
            st.warning(result.get("reason") or f"{label} scan unavailable right now.")
            return False
        return True

    RECENT_SIGNAL_DAYS = 14

    def _filter_recent(hits, date_key, checkbox_key):
        """Retail users don't want 2-month-old signals mixed in with today's
        — hide anything older than RECENT_SIGNAL_DAYS by default, with a
        checkbox to see the full history on demand. A hit with no/unparsable
        date is kept rather than silently dropped."""
        show_all = st.checkbox("Show Historical Signals", key=checkbox_key)
        if show_all or not hits:
            return hits, 0
        cutoff = (datetime.now() - timedelta(days=RECENT_SIGNAL_DAYS)).date()

        def _is_recent(h):
            try:
                return datetime.strptime(str(h.get(date_key) or "")[:10], "%Y-%m-%d").date() >= cutoff
            except ValueError:
                return True

        kept = [h for h in hits if _is_recent(h)]
        return kept, len(hits) - len(kept)

    # Fetched once here (not inside either tab) since one scan endpoint
    # returns BOTH BULL and BEAR hits together -- split by "direction"
    # into the Long-Side and Short-Side tabs below.
    _mharris_scan = _get("/patterns/mharris-scan", **_pat_refresh_params)

    def _render_mharris_block(direction, header, action_label, row_color):
        st.markdown('<div class="psx-section-eyebrow">CANDLESTICK PATTERNS</div>'
                    f'<div class="psx-section-title">{header}</div>', unsafe_allow_html=True)
        if not _scan_status_banner(_mharris_scan, "MHarris 5-Bar Reversal"):
            return
        age = _mharris_scan.get("_cache_age_seconds")
        age_str = f"{int(age // 60)} min ago" if isinstance(age, (int, float)) else "—"
        running_note = " · a background refresh is running right now" if _mharris_scan.get("_background_refresh_running") else ""
        all_hits = [h for h in (_mharris_scan.get("hits") or []) if h.get("direction") == direction]
        hits, hidden_n = _filter_recent(all_hits, "pattern_date", f"mharris_{direction.lower()}_hist_checkbox")
        st.caption(f"📦 Scanned {_mharris_scan.get('scanned', 0)} symbols with stored daily history · last run "
                   f"{age_str}{running_note} · {len(hits)} symbol(s) currently showing this reversal"
                   f"{f' ({hidden_n} older than {RECENT_SIGNAL_DAYS}d hidden)' if hidden_n else ''}.")
        if not hits:
            st.info(f"No symbol currently shows an MHarris {direction.title()}ish 5-bar reversal "
                    "on its latest completed daily candles.")
            return
        names_mh = _company_names()
        rows = [{
            "symbol": h["symbol"], "company": names_mh.get(h["symbol"], ""),
            "action": action_label,
            "entry": h.get("entry_price"), "stop": h.get("stop_loss"),
            "target 1": h.get("target_1"), "date": h.get("pattern_date"),
        } for h in hits]
        mhdf = pd.DataFrame(rows)

        def _mh_row_color(row):
            return [f"background-color: {row_color}"] * len(row)

        _render_pattern_table(mhdf, _mh_row_color, f"mharris_{direction.lower()}_scan_table", {
            "symbol": "Symbol", "company": "Company", "action": "Action",
            "entry": st.column_config.NumberColumn("Entry", format="Rs %.2f"),
            "stop": st.column_config.NumberColumn("Stop-Loss (Risk)", format="Rs %.2f"),
            "target 1": st.column_config.NumberColumn("Target (Reward)", format="Rs %.2f"),
            "date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
        }, date_col="date")

        with st.expander("📖 View Rules & Metrics for MHarris 5-Bar Reversal"):
            st.caption("Market-wide scan, on the latest completed daily candles — a contained "
                       "micro-trend snap-back translated 1:1 from a reference systematic-trading "
                       "notebook (5-candle window, indices -4..0 relative to the signal candle). "
                       "3 straight bars of declining/rising lows or highs (a contained downtrend/"
                       "uptrend, not a runaway breakout — the whole move still sits inside the "
                       "range set 4 bars back), then a reversal candle closing beyond the PRIOR "
                       "candle's high/low.")
            st.caption("⚠️ Backtested walk-forward on PSX at the strategy's own stated default "
                       "parameters (SL 4% / TP 2% off the signal candle's close, unoptimized): "
                       "55.8% win rate but **-0.83% average return per trade and a 0.35 profit "
                       "factor** — losses (avg -2.9%) are ~3.5x bigger than wins (avg +0.8%), so "
                       "this loses money at these defaults despite the win rate looking "
                       "reasonable on its own. The bullish side is markedly worse (profit factor "
                       "0.08) than the bearish side (0.55). The source notebook's positive result "
                       "came from a per-instrument grid-search of SL/TP on 7 FX pairs, not these "
                       "defaults — treat this as a documented, tracked signal, not a validated "
                       "PSX edge.")

    _engulfing_star_scan = _get("/patterns/engulfing-star-scan", **_pat_refresh_params)

    def _render_engulfing_star_block(direction, header, action_label, row_color):
        st.markdown('<div class="psx-section-eyebrow">CANDLESTICK PATTERNS</div>'
                    f'<div class="psx-section-title">{header}</div>', unsafe_allow_html=True)
        if not _scan_status_banner(_engulfing_star_scan, "Engulfing + Star Confirmed Reversal"):
            return
        age = _engulfing_star_scan.get("_cache_age_seconds")
        age_str = f"{int(age // 60)} min ago" if isinstance(age, (int, float)) else "—"
        running_note = " · a background refresh is running right now" if _engulfing_star_scan.get("_background_refresh_running") else ""
        all_hits = [h for h in (_engulfing_star_scan.get("hits") or []) if h.get("direction") == direction]
        hits, hidden_n = _filter_recent(all_hits, "pattern_date", f"engulfing_star_{direction.lower()}_hist_checkbox")
        st.caption(f"📦 Scanned {_engulfing_star_scan.get('scanned', 0)} symbols with stored daily history · "
                   f"last run {age_str}{running_note} · {len(hits)} symbol(s) currently showing this reversal"
                   f"{f' ({hidden_n} older than {RECENT_SIGNAL_DAYS}d hidden)' if hidden_n else ''}.")
        if not hits:
            st.info(f"No symbol currently shows an Engulfing+Star {direction.title()}ish reversal "
                    "on its latest completed daily candle.")
            return
        names_es = _company_names()
        rows = [{
            "symbol": h["symbol"], "company": names_es.get(h["symbol"], ""),
            "action": action_label,
            "entry": h.get("entry_price"), "stop": h.get("stop_loss"),
            "target 1": h.get("target_1"), "date": h.get("pattern_date"),
        } for h in hits]
        esdf = pd.DataFrame(rows)

        def _es_row_color(row):
            return [f"background-color: {row_color}"] * len(row)

        _render_pattern_table(esdf, _es_row_color, f"engulfing_star_{direction.lower()}_scan_table", {
            "symbol": "Symbol", "company": "Company", "action": "Action",
            "entry": st.column_config.NumberColumn("Entry", format="Rs %.2f"),
            "stop": st.column_config.NumberColumn("Stop-Loss (Risk)", format="Rs %.2f"),
            "target 1": st.column_config.NumberColumn("Target (Reward)", format="Rs %.2f"),
            "date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
        }, date_col="date")

        with st.expander("📖 View Rules & Metrics for Engulfing + Star Confirmed Reversal"):
            st.caption("Market-wide scan, on the latest completed daily candle — translated from a "
                       "reference systematic-trading notebook. Stricter than a plain engulfing "
                       "pattern: the SAME candle must be both a full engulfing bar over the prior "
                       "candle AND show a dominant wick on the reversal side (upper wick for "
                       "bearish, lower wick for bullish) — two confirmations on one bar, not one.")
            st.caption("The source notebook never defines a trade rule for this pattern (only "
                       "forward-trend labeling to measure hit rate) — entry/stop/target here reuse "
                       "this project's own bullish/bearish engulfing convention instead: stop beyond "
                       "the signal candle's high/low + an ATR buffer, targets a measured move off "
                       "the candle's own high-low range.")
            st.caption("⚠️ Backtested walk-forward on PSX (194 symbols, 168 resolved trades) at "
                       "this geometry-based stop/target rule — **71.4% win rate, +0.34% average "
                       "return per trade, 1.16 profit factor overall**, one of the few net-profitable "
                       "signals this project has backtested. The two directions diverge sharply "
                       "though: bearish signals (123 trades) carry the edge — **76.4% win rate, "
                       "+0.81% avg return, 1.54 profit factor** — while bullish signals (45 trades) "
                       "are a net loser — **57.8% win rate, -0.94% avg return, 0.75 profit factor**. "
                       "Treat the bearish (short) side as the one with real support here; the "
                       "bullish side is currently losing money at these defaults despite a win rate "
                       "over 50%.")

    # Fetched once here for the same reason as the MHarris scan above --
    # one endpoint returns both BULL and BEAR hits together.
    _macdema_scan = _get("/patterns/macdema-scan", **_pat_refresh_params)

    def _render_macdema_block(direction, header, action_label, row_color):
        st.markdown('<div class="psx-section-eyebrow">TREND + MOMENTUM</div>'
                    f'<div class="psx-section-title">{header}</div>', unsafe_allow_html=True)
        if not _scan_status_banner(_macdema_scan, "MACD+EMA200 Trend Resumption"):
            return
        age = _macdema_scan.get("_cache_age_seconds")
        age_str = f"{int(age // 60)} min ago" if isinstance(age, (int, float)) else "—"
        running_note = " · a background refresh is running right now" if _macdema_scan.get("_background_refresh_running") else ""
        all_hits = [h for h in (_macdema_scan.get("hits") or []) if h.get("direction") == direction]
        hits, hidden_n = _filter_recent(all_hits, "pattern_date", f"macdema_{direction.lower()}_hist_checkbox")
        st.caption(f"📦 Scanned {_macdema_scan.get('scanned', 0)} symbols with >= ~217 days of stored "
                   f"daily history (EMA200 needs it) · last run {age_str}{running_note} · "
                   f"{len(hits)} symbol(s) currently showing this signal"
                   f"{f' ({hidden_n} older than {RECENT_SIGNAL_DAYS}d hidden)' if hidden_n else ''}.")
        if not hits:
            st.info(f"No symbol currently shows a {direction.title()}ish MACD+EMA200 trend-resumption "
                    "signal on its latest completed daily candle. Coverage grows as the full-market "
                    "OHLC backfill loads more history per symbol.")
            return
        names_me = _company_names()
        rows = [{
            "symbol": h["symbol"], "company": names_me.get(h["symbol"], ""),
            "action": action_label,
            "entry": h.get("entry_price"), "stop": h.get("stop_loss"),
            "target 1": "Trailing" if h.get("target_1") is None else h.get("target_1"),
            "date": h.get("pattern_date"),
        } for h in hits]
        medf = pd.DataFrame(rows)

        def _me_row_color(row):
            return [f"background-color: {row_color}"] * len(row)

        _render_pattern_table(medf, _me_row_color, f"macdema_{direction.lower()}_scan_table", {
            "symbol": "Symbol", "company": "Company", "action": "Action",
            "entry": st.column_config.NumberColumn("Entry", format="Rs %.2f"),
            "stop": st.column_config.NumberColumn("Initial Stop (ATR trail)", format="Rs %.2f"),
            "target 1": st.column_config.TextColumn("Target"),
            "date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
        }, date_col="date")

        with st.expander("📖 View Rules & Metrics for MACD+EMA200 Trend Resumption"):
            st.caption("Market-wide scan, on the latest completed daily candle — translated from a "
                       "reference systematic-trading notebook. Requires an ALREADY-established trend "
                       "(every bar in a trailing 6-bar window trading fully above/below its EMA200), "
                       "then a MACD line/signal-line cross back through zero while still on the "
                       "trend's side — i.e. buying/selling a pullback WITHIN a confirmed trend, not "
                       "catching a fresh reversal. Needs ~217+ days of daily history per symbol "
                       "before it can evaluate at all (EMA200 dominates that requirement), so "
                       "coverage is partial while the full-market backfill is still loading.")
            st.caption("Exit is a pure ATR(14) trailing stop (atr_mult=2.0, the strategy's own "
                       "stated default, unoptimized) — there is no fixed take-profit target by "
                       "design, so \"Target\" always reads Trailing.")
            st.caption("⚠️ Backtested walk-forward on PSX (180 symbols, 1,299 resolved trades) at "
                       "the strategy's own stated default (ATR trailing stop, atr_mult=2.0, "
                       "unoptimized): **39.3% win rate, -0.71% average return per trade, 0.78 "
                       "profit factor overall** — this loses money at these defaults. Split by "
                       "side: bullish signals are the weaker half (35.3% win rate, -1.31% avg "
                       "return, PF 0.62); bearish signals are close to breakeven (43.6% win rate, "
                       "-0.08% avg return, PF 0.97) but still net negative. Coverage is 180/~750 "
                       "symbols so far (full-market backfill still loading) and will be re-run "
                       "periodically as coverage grows — treat this as a documented, tracked "
                       "signal, not a validated PSX edge.")

    # SHORT-only (see triangle_regression_detector.py's docstring for why
    # the direction is short, not the classical bullish-breakout
    # assumption) -- rendered only in the Short-Side tab below, no bull
    # counterpart to fetch/split here.
    _triangle_reg_scan = _get("/patterns/triangle-regression-scan", **_pat_refresh_params)

    _obv_mfi_scan = _get("/patterns/obv-mfi-scan")

    def _render_obv_mfi_block():
        st.markdown('<div class="psx-section-eyebrow">ACCUMULATION FOOTPRINT</div>'
                    '<div class="psx-section-title">🏦 OBV+MFI Setup with ATR Contraction — 1D</div>',
                    unsafe_allow_html=True)
        if not _scan_status_banner(_obv_mfi_scan, "OBV+MFI Setup"):
            return
        age = _obv_mfi_scan.get("_cache_age_seconds")
        age_str = f"{int(age // 3600)} h ago" if isinstance(age, (int, float)) else "—"
        hits = _obv_mfi_scan.get("hits") or []
        st.caption(f"📦 Scanned {_obv_mfi_scan.get('scanned', 0)} symbols · last run {age_str} · "
                   f"{len(hits)} symbol(s) completing the full sequence today.")
        if not hits:
            st.info("No symbol completes the impulse → quiet-pullback sequence on its latest daily candle.")
            return
        names_om = _company_names()
        omdf = pd.DataFrame([{
            "symbol": h["symbol"], "company": names_om.get(h["symbol"], ""),
            "close": h.get("close"), "day0": h.get("day0_date"),
            "days": h.get("days_since_day0"), "pullback": h.get("pullback_pct"),
            "vol_drought": h.get("vol_drought_pct"), "mfi": h.get("mfi_now"),
            "obv_kept": h.get("obv_retention_pct"), "atr_ratio": h.get("atr_ratio"),
        } for h in hits])
        # Plain DataFrame: Styler.background_gradient needs matplotlib, which
        # the Streamlit Cloud image doesn't install.
        styled = omdf
        st.dataframe(styled, hide_index=True, use_container_width=True,
                     key="obv_mfi_scan_table", column_config={
            "symbol": "Symbol", "company": "Company",
            "close": st.column_config.NumberColumn("Close", format="Rs %.2f"),
            "day0": st.column_config.DateColumn("Day 0 (impulse)", format="MMM DD, YYYY"),
            "days": st.column_config.NumberColumn("Days since", format="%d"),
            "pullback": st.column_config.NumberColumn("Pullback", format="%.1f%%"),
            "vol_drought": st.column_config.NumberColumn("Avg vol vs Day 0", format="%.1f%%"),
            "mfi": st.column_config.NumberColumn("MFI now", format="%.1f"),
            "obv_kept": st.column_config.NumberColumn("OBV kept", format="%.1f%%"),
            "atr_ratio": st.column_config.NumberColumn("ATR now / Day 0", format="%.2f"),
        })
        with st.expander("📖 View Rules for OBV+MFI Setup with ATR Contraction"):
            st.caption("**Day 0 (3–45 sessions ago):** close above the prior 20-day highest close, "
                       "volume > 3× its prior 20-day average, OBV at a new 20-day high, MFI(14) > 80. "
                       "**Today:** close 4–30% below Day 0 but above SMA20; average volume since Day 0 "
                       "< 40% of Day 0's; MFI < 55; OBV within 10% of its Day 0 value; ATR(14) below "
                       "Day 0's. A pattern signal, not yet backtested on PSX — not a probability of profit.")

    def _render_triangle_regression_block():
        st.markdown('<div class="psx-section-eyebrow">CHART PATTERNS</div>'
                    '<div class="psx-section-title">📉 Regression-Channel Triangle Squeeze — 1D</div>',
                    unsafe_allow_html=True)
        if not _scan_status_banner(_triangle_reg_scan, "Regression-Channel Triangle Squeeze"):
            return
        age = _triangle_reg_scan.get("_cache_age_seconds")
        age_str = f"{int(age // 60)} min ago" if isinstance(age, (int, float)) else "—"
        running_note = " · a background refresh is running right now" if _triangle_reg_scan.get("_background_refresh_running") else ""
        all_hits = _triangle_reg_scan.get("hits") or []
        hits, hidden_n = _filter_recent(all_hits, "pattern_date", "triangle_reg_hist_checkbox")
        st.caption(f"📦 Scanned {_triangle_reg_scan.get('scanned', 0)} symbols with stored daily history · "
                   f"last run {age_str}{running_note} · {len(hits)} symbol(s) currently showing this squeeze"
                   f"{f' ({hidden_n} older than {RECENT_SIGNAL_DAYS}d hidden)' if hidden_n else ''}.")
        if not hits:
            st.info("No symbol currently shows a Regression-Channel Triangle Squeeze on its latest "
                    "completed daily candle.")
            return
        names_tr = _company_names()
        rows = [{
            "symbol": h["symbol"], "company": names_tr.get(h["symbol"], ""),
            "action": "🔴 SHORT SIGNAL",
            "entry": h.get("entry_price"), "stop": h.get("stop_loss"),
            "target 1": h.get("target_1"), "date": h.get("pattern_date"),
        } for h in hits]
        trdf = pd.DataFrame(rows)

        def _tr_row_color(row):
            return ["background-color: rgba(220, 53, 69, 0.28)"] * len(row)

        _render_pattern_table(trdf, _tr_row_color, "triangle_regression_scan_table", {
            "symbol": "Symbol", "company": "Company", "action": "Action",
            "entry": st.column_config.NumberColumn("Entry", format="Rs %.2f"),
            "stop": st.column_config.NumberColumn("Stop-Loss (Risk)", format="Rs %.2f"),
            "target 1": st.column_config.NumberColumn("Target (Reward)", format="Rs %.2f"),
            "date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
        }, date_col="date")

        with st.expander("📖 View Rules & Metrics for Regression-Channel Triangle Squeeze"):
            st.caption("Market-wide scan, on the latest completed daily candle — a rolling "
                       "OLS-regression converging-channel detector translated from a reference "
                       "systematic-trading notebook: over a trailing 40-day window, fits a "
                       "regression line through every confirmed pivot high and every confirmed "
                       "pivot low separately, and requires both to be genuinely linear (R² ≥ 0.7) "
                       "with a near-flat/declining resistance rail (≤0.8% total drift) and a "
                       "meaningfully rising support rail (≥2.0% total rise) — a squeeze. Different "
                       "from this app's separate discrete-pivot Ascending Triangle engine "
                       "(currently disabled for insufficient PSX signal density): this is a "
                       "continuous, looser formulation expected to fire far more often.")
            st.caption("⚠️ **SHORT-only, deliberately** — the source notebook backtested SHORTING "
                       "this squeeze (betting on a breakdown), not the classical bullish-breakout "
                       "assumption, on 5-minute gold futures. Entry at the signal candle's own "
                       "close, stop 1% above the signal high, target at 3x that risk (the "
                       "strategy's own stated default, unoptimized).")
            st.caption("⚠️ Backtested walk-forward on PSX (193 symbols, 11,741 resolved trades — by "
                       "far the highest signal density of any pattern on this page, as expected "
                       "from this looser, continuous formulation): **23.3% win rate, -0.58% average "
                       "return per trade, 0.78 profit factor** — with a 3:1 target-to-risk ratio the "
                       "breakeven win rate is ~25%, so this sits just below breakeven and loses "
                       "money at these defaults, same honest verdict as every other pattern here. "
                       "Coverage is 193/~750 symbols so far and will be re-run periodically as the "
                       "full-market backfill grows — treat this as a documented, tracked signal, "
                       "not a validated PSX edge.")

    # Fetched once here -- one endpoint returns both BULL and BEAR hits
    # together, split by direction into the Long-Side and Short-Side tabs
    # below (unlike the SHORT-only Triangle Squeeze above, this strategy
    # trades both directions).
    _level_breakout_scan = _get("/patterns/level-breakout-scan", **_pat_refresh_params)

    def _render_level_breakout_block(direction, header, action_label, row_color):
        st.markdown('<div class="psx-section-eyebrow">CHART PATTERNS</div>'
                    f'<div class="psx-section-title">{header}</div>', unsafe_allow_html=True)
        if not _scan_status_banner(_level_breakout_scan, "Level Break Out"):
            return
        age = _level_breakout_scan.get("_cache_age_seconds")
        age_str = f"{int(age // 60)} min ago" if isinstance(age, (int, float)) else "—"
        running_note = " · a background refresh is running right now" if _level_breakout_scan.get("_background_refresh_running") else ""
        all_hits = [h for h in (_level_breakout_scan.get("hits") or []) if h.get("direction") == direction]
        hits, hidden_n = _filter_recent(all_hits, "pattern_date", f"level_breakout_{direction.lower()}_hist_checkbox")
        st.caption(f"📦 Scanned {_level_breakout_scan.get('scanned', 0)} symbols with stored daily history · "
                   f"last run {age_str}{running_note} · {len(hits)} symbol(s) currently showing this breakout"
                   f"{f' ({hidden_n} older than {RECENT_SIGNAL_DAYS}d hidden)' if hidden_n else ''}.")
        if not hits:
            st.info(f"No symbol currently shows a {'resistance breakout' if direction == 'BULL' else 'support breakdown'} "
                    "on its latest completed daily candle.")
            return
        names_lb = _company_names()
        rows = [{
            "symbol": h["symbol"], "company": names_lb.get(h["symbol"], ""),
            "action": action_label,
            "entry": h.get("entry_price"), "stop": h.get("stop_loss"),
            "target 1": h.get("target_1"), "level": h.get("level_price"),
            "date": h.get("pattern_date"),
        } for h in hits]
        lbdf = pd.DataFrame(rows)

        def _lb_row_color(row):
            return [f"background-color: {row_color}"] * len(row)

        _render_pattern_table(lbdf, _lb_row_color, f"level_breakout_{direction.lower()}_scan_table", {
            "symbol": "Symbol", "company": "Company", "action": "Action",
            "entry": st.column_config.NumberColumn("Entry", format="Rs %.2f"),
            "stop": st.column_config.NumberColumn("Stop-Loss (Risk)", format="Rs %.2f"),
            "target 1": st.column_config.NumberColumn("Target (Reward)", format="Rs %.2f"),
            "level": st.column_config.NumberColumn("Level Broken", format="Rs %.2f"),
            "date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
        }, date_col="date")

        with st.expander("📖 View Rules & Metrics for Level Break Out"):
            st.caption("Market-wide scan, on the latest completed daily candle — a horizontal "
                       "support/resistance breakout translated from a reference systematic-trading "
                       "notebook. Finds the last 3 confirmed pivot lows (or highs) within a trailing "
                       "40-day window that all sit within 1% of each other (a flat horizontal "
                       "level), then signals when the close moves decisively (>2% ) beyond that "
                       "level — classical breakout logic: buy strength on a resistance breakout, "
                       "sell weakness on a support breakdown. This is the OPPOSITE convention from "
                       "the Regression-Channel Triangle Squeeze above, which deliberately shorts its "
                       "geometry instead.")
            st.caption("Fixed 3% stop, 2:1 reward:risk (the strategy's own stated defaults, "
                       "unoptimized), entered at the next bar's open. The notebook's backtest ALSO "
                       "closes an open position early if RSI(14) crosses above 80 (long) or below "
                       "20 (short) — reflected in the walk-forward backtest below, not in this "
                       "table's static target (a live scan has no open position to manage).")
            st.caption("⚠️ On EURUSD daily (2003-2023, 16 years) this fired only 7 times — an "
                       "extremely rare setup even on its native instrument. PSX's larger, more "
                       "volatile universe fires far more often: backtested walk-forward on PSX "
                       "(193 symbols, 190 resolved trades) at the strategy's own default, "
                       "unoptimized rule (3% stop, 2:1 reward:risk, RSI 80/20 early exit) — "
                       "**43.2% win rate, +0.37% average return per trade, 1.22 profit factor "
                       "overall**. The two directions diverge sharply: resistance breakouts "
                       "(109 trades) are profitable at **50.5% win rate, +1.05% avg return, 1.65 "
                       "profit factor**, while support breakdowns (81 trades) are not — **33.3% "
                       "win rate, -0.54% avg return, 0.71 profit factor**. Treat the bullish "
                       "(resistance-breakout) side as the one with real edge here; the bearish "
                       "(support-breakdown) side is currently a net loser at these defaults.")

    _gp_evolved_scan = _get("/patterns/gp-evolved-scan", **_pat_refresh_params)
    _gp_evolved_ranking = _get("/patterns/gp-evolved-ranking")

    def _render_gp_evolved_block(direction, header, action_label, row_color):
        st.markdown('<div class="psx-section-eyebrow">CHART PATTERNS</div>'
                    f'<div class="psx-section-title">{header}</div>', unsafe_allow_html=True)
        classification = "BUY" if direction == "BULL" else "SELL"
        if not _gp_evolved_scan or _gp_evolved_scan.get("status") == "not_trained_yet":
            st.info("No GP-evolved models trained yet — run the 'GP evolution training (manual)' "
                    "GitHub Actions workflow first (long-running, offline, one model per watchlist "
                    "symbol; see backend/run_gp_evolution_training.py).")
            return
        if not _scan_status_banner(_gp_evolved_scan, "GP-Evolved Formula"):
            return
        age = _gp_evolved_scan.get("_cache_age_seconds")
        age_str = f"{int(age // 60)} min ago" if isinstance(age, (int, float)) else "—"
        running_note = " · a background refresh is running right now" if _gp_evolved_scan.get("_background_refresh_running") else ""
        all_hits = [h for h in (_gp_evolved_scan.get("hits") or []) if h.get("classification") == classification]
        st.caption(f"📦 Scanned {_gp_evolved_scan.get('scanned', 0)} trained model(s) · last run {age_str}"
                   f"{running_note} · {len(all_hits)} currently signaling {classification}.")
        if not all_hits:
            st.info(f"No trained model is currently signaling {classification}.")
            return
        names_gp = _company_names()
        rows = [{
            "symbol": h["symbol"], "company": names_gp.get(h["symbol"], ""),
            "action": action_label, "target exposure": h.get("desired_pct"),
            "oos return": (h.get("test_stats") or {}).get("total_return_pct"),
            "oos sharpe": (h.get("test_stats") or {}).get("sharpe"),
            "oos win rate": (h.get("test_stats") or {}).get("win_rate_pct"),
            "oos pf": (h.get("test_stats") or {}).get("profit_factor"),
        } for h in all_hits]
        gpdf = pd.DataFrame(rows).sort_values("target exposure", key=lambda s: s.abs(), ascending=False)

        def _gp_row_color(row):
            return [f"background-color: {row_color}"] * len(row)

        _render_pattern_table(gpdf, _gp_row_color, f"gp_evolved_{direction.lower()}_scan_table", {
            "symbol": "Symbol", "company": "Company", "action": "Action",
            "target exposure": st.column_config.NumberColumn("Target Exposure", format="%.1f%%"),
            "oos return": st.column_config.NumberColumn("Out-of-Sample Return", format="%.2f%%"),
            "oos sharpe": st.column_config.NumberColumn("Out-of-Sample Sharpe", format="%.2f"),
            "oos win rate": st.column_config.NumberColumn("Out-of-Sample Win Rate", format="%.1f%%"),
            "oos pf": st.column_config.NumberColumn("Out-of-Sample Profit Factor", format="%.2f"),
        })

        with st.expander("📖 View Rules & Metrics for GP-Evolved Formula"):
            st.caption("NOT a fixed rule like this project's other detectors — translated from a "
                       "reference genetic-programming (GP) repo (ZiadFrancis/Genetics_Trading_Part_1) "
                       "that EVOLVES a symbolic formula per instrument (via DEAP) mapping OHLC inputs "
                       "to a continuous TARGET position exposure from -100% (max short-bias) to "
                       "+100% (max long-bias), instead of following a fixed textbook pattern.")
            st.caption("PSX adaptation: each watchlist symbol's own daily OHLC is paired with the "
                       "KSE-100 index's own daily OHLC as the formula's 8 inputs (the source used 4 "
                       "correlated FX pairs; PSX has no such basket, so each stock is paired with its "
                       "own benchmark index instead, per explicit direction). All 8 inputs are "
                       "z-scored on a trailing 20-day window before the formula ever sees them — "
                       "raw stock price (Rs) and the KSE-100 index level (tens of thousands) differ "
                       "by orders of magnitude, which made an early, un-normalized version collapse "
                       "onto a constant signal (caught in testing, not shipped).")
            st.caption("Each symbol's formula is evolved on its own trailing 60% of history, the best "
                       "Hall-of-Fame formula is picked on the next 20% (validation), and the exposure "
                       "shown above is that SAME formula's TODAY reading — the 'Out-of-Sample' columns "
                       "are that formula's own performance on the FINAL, never-trained-on 20% of "
                       "history, not a promise about tomorrow. Training runs offline (a long, "
                       "resumable GitHub Actions job, not the daily refresh) — see "
                       "backend/run_gp_evolution_training.py and gp_evolved_detector.py's module "
                       "docstring for the full translation, including the no-lookahead adaptation "
                       "(the source fills orders same-bar; here, a bar's signal only ever applies to "
                       "the NEXT bar's return) and the rescaled commission/trade-count guard.")
            if _gp_evolved_ranking and _gp_evolved_ranking.get("ranked"):
                st.caption(f"{_gp_evolved_ranking.get('symbols_trained', 0)} of the watchlist's ~89 "
                           f"symbols currently have a viable trained model "
                           f"({_gp_evolved_ranking.get('symbols_skipped', 0)} skipped — insufficient "
                           "history/overlap, or no evolved formula cleared the minimum-trade-count "
                           "guard on validation).")

    # ---------------------------------------------- PSX FIRE Engine block ----
    # 1-minute MFI + time-of-day relative volume + compression/absorption ->
    # PRE-FIRE/FIRE, scored 0-100. Reads the last completed daily batch
    # (fire_engine/run_daily_batch.py, its own scheduled job) via
    # /patterns/fire-scan -- NOT computed live here, same cached-scan
    # convention as every other block on this tab. Shown above the Long/
    # Short/Structural sub-tabs since it isn't inherently directional the
    # same way those are, and priority ranking (highest fire_score first)
    # is the point: which stocks are exhibiting the behaviour right now.
    st.markdown('<div class="psx-section-eyebrow">MARKET BEHAVIOUR</div>'
                '<div class="psx-section-title">🔥 PSX FIRE Engine — Priority Setups</div>', unsafe_allow_html=True)
    _fire_scan = _get("/patterns/fire-scan", **_pat_refresh_params)
    if _scan_status_banner(_fire_scan, "PSX FIRE Engine"):
        _fire_hits = _fire_scan.get("hits") or []
        _fire_date = _fire_scan.get("date")
        if not _fire_hits:
            st.info(_fire_scan.get("reason") or
                    "No PRE-FIRE/FIRE setups in the most recent completed daily batch.")
        else:
            st.caption(f"Last completed scan: {_fire_date or '—'} · {_fire_scan.get('scanned', 0)} "
                       "symbol(s) with an active setup, ranked by FIRE score (highest priority first). "
                       "A strength score, not a probability or profitability claim.")
            names_fire = _company_names()
            _fire_rows = [{
                "symbol": h["symbol"], "company": names_fire.get(h["symbol"], ""),
                "status": "🔴 FIRE" if h["classification"] == "FIRE" else "🟡 PRE-FIRE",
                "fire score": h.get("fire_score"),
                "mfi": h.get("mfi_value"),
                "relative volume": h.get("relative_volume"),
                "volume condition": h.get("volume_condition"),
                "time": str(h.get("event_time") or "")[-8:],
                "notes": h.get("notes"),
            } for h in _fire_hits]
            _firedf = pd.DataFrame(_fire_rows)

            def _fire_row_color(row):
                color = "rgba(220, 53, 69, 0.22)" if row["status"] == "🔴 FIRE" else "rgba(255, 193, 7, 0.18)"
                return [f"background-color: {color}"] * len(row)

            _render_pattern_table(_firedf, _fire_row_color, "fire_scan_table", {
                "symbol": "Symbol", "company": "Company", "status": "Status",
                "fire score": st.column_config.NumberColumn("FIRE Score", format="%d"),
                "mfi": st.column_config.NumberColumn("MFI(14)", format="%.1f"),
                "relative volume": st.column_config.NumberColumn("Rel. Volume", format="%.2fx"),
                "volume condition": "Volume", "time": "Time", "notes": "Notes",
            })
        with st.expander("📖 View Rules & Metrics for the FIRE Engine"):
            st.caption("Detects MFI acceleration + time-of-day relative volume (median-based, not "
                       "global) + price compression preceding a volume-confirmed breakout, on real "
                       "1-minute PSX data from SCS (Standard Capital Securities). PRE-FIRE = setup "
                       "forming (score 60-74); FIRE = breakout confirmed (score >=75). Runs once "
                       "per day after market close, not live intraday yet -- see "
                       "fire_engine/run_daily_batch.py.")

    # ---------------------------------- Wyckoff Institutional Accumulation ----
    # Daily consolidation/supply-exhaustion/absorption/OBV-divergence +
    # 4-hour BB compression -> WATCH/READY/EXTREME, scored 0-100. Reads the
    # last completed daily batch (fire_engine/run_wyckoff_batch.py, runs
    # right after the FIRE Engine batch in the same job) via
    # /patterns/wyckoff-scan -- same cached-scan convention as every other
    # block on this tab, ranked by accumulation_score (highest priority
    # first). Once a signal fires, entry timing is a manual 1-hour-chart
    # step -- this scanner never fetches or computes on 1-hour data.
    st.markdown('<div class="psx-section-eyebrow">MARKET BEHAVIOUR</div>'
                '<div class="psx-section-title">📊 Wyckoff Institutional Accumulation</div>',
                unsafe_allow_html=True)
    st.warning("⚠️ **Not a buy signal, and not a prediction.** WATCH/READY/EXTREME describe how "
               "completely a textbook Wyckoff accumulation *pattern* is present right now (tight "
               "range + volume drying up + a high-volume absorption day + OBV/price divergence) -- "
               "not the odds the price actually rises. This pattern fails often in real markets, "
               "and this scanner has never been backtested for hit rate (unlike this project's VCP/ "
               "Flat Base detectors, which were backtested and came back needing rework). Treat a "
               "hit as \"worth a closer look on the 1-hour chart for a real entry trigger (Spring, "
               "absorption spike, etc.),\" never as \"buy this.\"")
    st.caption("💡 Daily + 4-hour data only -- entry timing (Spring, absorption spikes, etc.) is a "
               "manual 1-hour-chart step; this scanner intentionally never fetches or computes on "
               "1-hour data.")
    _wyckoff_scan = _get("/patterns/wyckoff-scan", **_pat_refresh_params)
    if _scan_status_banner(_wyckoff_scan, "Wyckoff Accumulation"):
        _wyckoff_hits = _wyckoff_scan.get("hits") or []
        _wyckoff_date = _wyckoff_scan.get("date")
        if not _wyckoff_hits:
            st.info(_wyckoff_scan.get("reason") or "No WATCH/READY/EXTREME setups in the most "
                    "recent completed daily batch.")
        else:
            st.caption(f"Last completed scan: {_wyckoff_date or '—'} · {_wyckoff_scan.get('scanned', 0)} "
                       "symbol(s) scanned, ranked by accumulation score (highest priority first) -- "
                       "a pattern-strength score, not a probability or profitability claim.")
            names_wyckoff = _company_names()
            _signal_badge = {"EXTREME": "🔴 EXTREME", "READY": "🟡 READY", "WATCH": "🟢 WATCH"}
            _wyckoff_rows = [{
                "symbol": h["symbol"], "company": names_wyckoff.get(h["symbol"], ""),
                "signal": _signal_badge.get(h.get("signal_type"), h.get("signal_type")),
                "score": h.get("accumulation_score"),
                "price": h.get("current_price"),
            } for h in _wyckoff_hits]
            _wyckoffdf = pd.DataFrame(_wyckoff_rows)

            def _wyckoff_row_color(row):
                color = {"🔴 EXTREME": "rgba(220, 53, 69, 0.22)", "🟡 READY": "rgba(255, 193, 7, 0.18)",
                         "🟢 WATCH": "rgba(40, 167, 69, 0.15)"}.get(row["signal"], "")
                return [f"background-color: {color}"] * len(row) if color else [""] * len(row)

            # Fewer columns than the underlying data has, deliberately -- the
            # per-component score breakdown (bb/supply/absorb/obv) duplicates
            # the Component Details expander below (as booleans there) and
            # was making this table too wide to read on a phone without
            # horizontal scrolling; Symbol/Company/Signal/Score/Price is what
            # someone scanning the list actually needs at a glance.
            _render_pattern_table(_wyckoffdf, _wyckoff_row_color, "wyckoff_scan_table", {
                "symbol": "Symbol", "company": "Company", "signal": "Signal",
                "score": st.column_config.NumberColumn("Score", format="%d"),
                "price": st.column_config.NumberColumn("Price", format="%.2f"),
            })
            with st.expander("Component breakdown (why each symbol scored what it did)"):
                # Checklist, not raw JSON -- the JSON dump repeated the exact
                # same 4 booleans the score breakdown line already showed,
                # took several screen-heights per symbol on a phone, and
                # buried the two pass/fail GATES (is_consolidating,
                # macd_confirmation) that aren't shown anywhere else even
                # though both must hold for any signal to fire at all.
                _mark = lambda ok: "✅" if ok else "❌"
                for i, h in enumerate(_wyckoff_hits):
                    try:
                        components = json.loads(h.get("components") or "{}")
                    except (TypeError, ValueError):
                        components = {}
                    if i > 0:
                        st.divider()
                    st.markdown(f"**{h['symbol']}** — {h.get('accumulation_score')}/100, "
                                f"{_signal_badge.get(h.get('signal_type'), h.get('signal_type'))}")
                    st.markdown(
                        f"{_mark(components.get('bb_compression'))} BB Compression "
                        f"— {h.get('bb_width_score')}/20  \n"
                        f"{_mark(components.get('supply_exhaustion'))} Supply Exhaustion "
                        f"— {h.get('dry_supply_score')}/20  \n"
                        f"{_mark(components.get('absorption'))} Absorption "
                        f"— {h.get('absorption_score')}/30  \n"
                        f"{_mark(components.get('obv_divergence'))} OBV Divergence "
                        f"— {h.get('obv_divergence_score')}/30"
                    )
                    st.caption(
                        f"Required gates (both must hold): "
                        f"{_mark(components.get('is_consolidating'))} Consolidating · "
                        f"{_mark(components.get('macd_confirmation'))} MACD Confirmed"
                    )
        with st.expander("📖 View Rules & Metrics for Wyckoff Accumulation"):
            st.caption("Detects consolidation (tight 20-day range, by % or ATR) + supply exhaustion "
                       "(volume drying up) + absorption (high volume, tight spread) + OBV/price "
                       "divergence on daily bars, plus Bollinger Band compression on 4-hour bars "
                       "resampled into the daily score, gated by a daily MACD confirmation. "
                       "WATCH = score 60-69, READY = 70-84, EXTREME = 85+. Runs once per day after "
                       "market close, right after the FIRE Engine batch -- see "
                       "fire_engine/run_wyckoff_batch.py.")

    st.divider()

    tab_long, tab_short, tab_structural, tab_volatility, tab_wyckoff2 = st.tabs(
        ["🟢 Long-Side (Bullish)", "🔴 Short-Side (Bearish)", "📐 Structural Patterns",
         "📊 Volatility Intelligence", "🏛️ Wyckoff Institutional Accumulation"])

    # ---------------------------------------------------- Long-Side tab ----
    with tab_long:
        _render_obv_mfi_block()
        st.divider()
        st.markdown('<div class="psx-section-eyebrow">CANDLESTICK PATTERNS</div>'
                    '<div class="psx-section-title">🕯️ Bullish Engulfing — 1D</div>', unsafe_allow_html=True)
        pr = _get("/patterns/bullish-engulfing-scan", **_pat_refresh_params)
        if _scan_status_banner(pr, "Bullish Engulfing"):
            age = pr.get("_cache_age_seconds")
            age_str = f"{int(age // 60)} min ago" if isinstance(age, (int, float)) else "—"
            running_note = " · a background refresh is running right now" if pr.get("_background_refresh_running") else ""
            hits_all = pr.get("hits") or []
            hits, hidden_n = _filter_recent(hits_all, "pattern_date", "be_bull_hist_checkbox")
            st.caption(f"📦 Scanned {pr.get('scanned', 0)} symbols with stored daily history · last run "
                       f"{age_str}{running_note} · {len(hits)} symbol(s) currently showing engulfing geometry"
                       f"{f' ({hidden_n} older than {RECENT_SIGNAL_DAYS}d hidden)' if hidden_n else ''}.")

            if not hits:
                st.info("No symbol currently shows Bullish Engulfing geometry on its latest completed daily candles.")
            else:
                names_pat = _company_names()
                rows = [{
                    "symbol": h["symbol"],
                    "company": names_pat.get(h["symbol"], ""),
                    "action": "🟢 BUY SIGNAL" if "VALID" in str(h.get("classification") or "") else "⚪ WAIT (No Setup)",
                    "date": h.get("pattern_date"),
                } for h in hits]
                pdf = pd.DataFrame(rows)
                # Bullish Engulfing's hit dict has no entry/stop/target
                # fields (geometry-only detector) -- these three columns
                # are added for a consistent table shape with the other
                # pattern tables, always "—", never a fabricated value.
                pdf["Stop"] = "—"
                pdf["Target"] = "—"
                pdf["R:R"] = "—"

                def _row_color(row):
                    color = "rgba(40, 167, 69, 0.22)" if row["action"] == "🟢 BUY SIGNAL" else "rgba(108, 117, 125, 0.18)"
                    return [f"background-color: {color}"] * len(row)

                _render_pattern_table(pdf, _row_color, "patterns_scan_table", {
                    "symbol": "Symbol", "company": "Company", "action": "Action",
                    "date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
                    "Stop": st.column_config.TextColumn("Stop"),
                    "Target": st.column_config.TextColumn("Target"),
                    "R:R": st.column_config.TextColumn("R:R"),
                }, date_col="date")

            with st.expander("📖 View Rules & Metrics for Bullish Engulfing"):
                st.caption("Market-wide scan, on the latest completed daily candles — real bodies per Steve "
                           "Nison's classical definition, not wicks/shadows. Detection only: no targets, stop "
                           "losses, or indicator filters. 🟢 = geometry confirmed by a preceding downtrend (a "
                           "full, valid reversal signal). 🔴 = engulfing geometry present but with **no "
                           "confirmed prior downtrend** — flagged, not a valid classical signal on its own.")
                st.caption("**Rules used** — Candle 1 (previous) bearish, Candle 2 (latest) bullish, and "
                           "Candle 2's real body engulfs Candle 1's real body (STRICT: open₂<close₁ and "
                           "close₂>open₁; BOUNDARY_MATCH: one boundary equal, the other strictly beyond). "
                           "Prior downtrend (automation-only rule, not from Nison): of the 3 close-to-close "
                           "moves ending at Candle 1's close, at least 2 must be negative, and Candle 1's "
                           "close must be below the close 3 sessions earlier. An unfinished current-day "
                           "candle is always excluded. Refreshed once daily in the background (daily-bar "
                           "geometry doesn't shift within a session) — use the sidebar's Force Market-Wide "
                           "Refresh for an immediate re-run.")

        st.divider()
        st.markdown('<div class="psx-section-eyebrow">CANDLESTICK PATTERNS</div>'
                    '<div class="psx-section-title">🌅 Morning Star — 1D</div>', unsafe_allow_html=True)
        msr = _get("/patterns/morning-star-scan", **_pat_refresh_params)
        if _scan_status_banner(msr, "Morning Star"):
            ms_age = msr.get("_cache_age_seconds")
            ms_age_str = f"{int(ms_age // 60)} min ago" if isinstance(ms_age, (int, float)) else "—"
            ms_running_note = " · a background refresh is running right now" if msr.get("_background_refresh_running") else ""
            ms_hits_all = msr.get("hits") or []
            ms_hits, ms_hidden_n = _filter_recent(ms_hits_all, "date", "be_ms_hist_checkbox")
            st.caption(f"📦 Scanned {msr.get('scanned', 0)} symbols with stored daily history · last run "
                       f"{ms_age_str}{ms_running_note} · {len(ms_hits)} symbol(s) with a Morning Star "
                       f"completing on their latest stored session"
                       f"{f' ({ms_hidden_n} older than {RECENT_SIGNAL_DAYS}d hidden)' if ms_hidden_n else ''}.")

            if not ms_hits:
                st.info("No symbol currently shows a Morning Star completing on its latest stored daily session.")
            else:
                names_ms = _company_names()
                # Every hit here is already a confirmed Morning Star detection
                # (the backend has no geometry-only/failed tier for this
                # pattern) -- so it's always an actionable signal.
                ms_rows = [{
                    "symbol": h["symbol"], "company": names_ms.get(h["symbol"], ""),
                    "action": "🟢 BUY SIGNAL",
                    "entry": h.get("entry_price"), "stop": h.get("stop_loss"),
                    "target 1": h.get("target_1"), "date": h.get("date"),
                } for h in ms_hits]
                msdf = pd.DataFrame(ms_rows)
                msdf["R:R"] = msdf.apply(lambda r: _rr_label(
                    (r["target 1"] - r["entry"]) / (r["entry"] - r["stop"])
                    if r.get("entry") and r.get("stop") and r.get("target 1")
                    and (r["entry"] - r["stop"]) != 0
                    else None
                ), axis=1)

                def _ms_row_color(row):
                    color = "rgba(40, 167, 69, 0.22)"
                    return [f"background-color: {color}"] * len(row)

                _render_pattern_table(msdf, _ms_row_color, "morning_star_scan_table", {
                    "symbol": "Symbol", "company": "Company", "action": "Action",
                    "entry": st.column_config.NumberColumn("Entry", format="Rs %.2f"),
                    "stop": st.column_config.NumberColumn("Stop-Loss (Risk)", format="Rs %.2f"),
                    "target 1": st.column_config.NumberColumn("Target (Reward)", format="Rs %.2f"),
                    "R:R": st.column_config.TextColumn("R:R"),
                    "date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
                }, date_col="date", rr_colour_col="R:R")

            with st.expander("📖 View Rules & Metrics for Morning Star"):
                st.caption("Market-wide scan, on the latest completed daily candles — Thomas Bulkowski's "
                           "empirical 3-candle criteria (50% midpoint penetration, small-star geometry) plus "
                           "Steve Nison's classical description. Two deliberate PSX exceptions: no physical "
                           "gap is required between candles (±10% circuit breakers can prevent one from ever "
                           "printing) and Day 1 volume is never filtered (a lower-circuit lock trades almost "
                           "nothing by definition). 🟢 STRONG = full 4-way confluence (volume >1.5x, Day 2 is "
                           "a doji, >75% penetration, Day 2 RSI(14)<35). 🔵 MODERATE = passes the base "
                           "geometry, 50% midpoint rule, and ≥1.3x volume, but not the full STRONG bar.")
                st.caption("Backtested on 742 PSX signals (2021-2026). Win rate 53.9%, median P&L +2.3%. "
                           "STRONG signals (4 strict conditions) show 55.6% win rate. Target 2 hit rate "
                           "13.7% — highest of all pattern modules.")
                st.caption("**Rules used** — Day 1: bearish, real body larger than its trailing 10-day "
                           "average. Day 2: real body ≤30% of Day 1's, closing in the lower third of Day 1's "
                           "range. Day 3: bullish, closing above the 50% midpoint of Day 1's body (Bulkowski's "
                           "non-negotiable rule). Context: Day 1 close below its SMA10 OR ≥4 lower-lows in "
                           "the preceding 6 days; Day 3 volume ≥1.3x its trailing 20-day average. Stop loss = "
                           "Day 2 low − 0.5×ATR(14); Target 1 = entry + (Day 1 high − Day 2 low); Target 2 = "
                           "Target 1 + 1.0×ATR(14). Refreshed once daily in the background — use the "
                           "sidebar's Force Market-Wide Refresh for an immediate re-run.")

        st.divider()
        st.markdown('<div class="psx-section-eyebrow">CANDLESTICK PATTERNS</div>'
                    '<div class="psx-section-title">🟢 Bullish Three-Line Strike — 1D</div>', unsafe_allow_html=True)
        tlsr = _get("/patterns/three-line-strike-scan", **_pat_refresh_params)
        if _scan_status_banner(tlsr, "Three-Line Strike"):
            tls_age = tlsr.get("_cache_age_seconds")
            tls_age_str = f"{int(tls_age // 60)} min ago" if isinstance(tls_age, (int, float)) else "—"
            tls_running_note = " · a background refresh is running right now" if tlsr.get("_background_refresh_running") else ""
            tls_hits_all = tlsr.get("hits") or []
            tls_hits, tls_hidden_n = _filter_recent(tls_hits_all, "pattern_date", "be_tls_hist_checkbox")
            st.caption(f"📦 Scanned {tlsr.get('scanned', 0)} symbols with stored daily history · last run "
                       f"{tls_age_str}{tls_running_note} · {len(tls_hits)} symbol(s) currently showing a "
                       f"Three-Line Strike on their latest completed 4-candle window"
                       f"{f' ({tls_hidden_n} older than {RECENT_SIGNAL_DAYS}d hidden)' if tls_hidden_n else ''}.")

            st.warning("⚠️ Ultra-rare volatility trap. Target 1 has a 56% historical win rate, but Target 2 "
                       "is structurally unvalidated (0%). Trade with caution. Backtested on only 64 "
                       "resolvable PSX signals (PRODUCTION READY - RARE SIGNAL (MONITORED), not a "
                       "full-confidence module) — low 6.25% timeout rate is the reason this was wired "
                       "despite the thin sample.")

            if not tls_hits:
                st.info("No symbol currently shows a Bullish Three-Line Strike on its latest completed 4-candle window.")
            else:
                names_tls = _company_names()
                tls_rows = [{
                    "symbol": h["symbol"], "company": names_tls.get(h["symbol"], ""),
                    "action": "🟢 BUY SIGNAL" if "VALID" in str(h.get("classification") or "") else "⚪ WAIT (No Setup)",
                    "entry": h.get("entry_price"), "stop": h.get("stop_loss"),
                    "target 1": h.get("target_1"), "date": h.get("pattern_date"),
                } for h in tls_hits]
                tlsdf = pd.DataFrame(tls_rows)

                def _tls_row_color(row):
                    color = "rgba(40, 167, 69, 0.22)" if row["action"] == "🟢 BUY SIGNAL" else "rgba(108, 117, 125, 0.18)"
                    return [f"background-color: {color}"] * len(row)

                _render_pattern_table(tlsdf, _tls_row_color, "three_line_strike_scan_table", {
                    "symbol": "Symbol", "company": "Company", "action": "Action",
                    "entry": st.column_config.NumberColumn("Entry", format="Rs %.2f"),
                    "stop": st.column_config.NumberColumn("Stop-Loss (Risk)", format="Rs %.2f"),
                    "target 1": st.column_config.NumberColumn("Target (Reward)", format="Rs %.2f"),
                    "date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
                }, date_col="date")

            with st.expander("📖 View Rules & Metrics for Bullish Three-Line Strike"):
                st.caption("Market-wide scan, on the latest completed 4-candle window — a rare "
                           "volatility-trap reversal: three consecutive lower closes in a confirmed uptrend, "
                           "fully engulfed by a single bullish strike candle on expanding volume (≥1.3x "
                           "20-day average). Prior trend is the exact literal rule (close 10 sessions ago "
                           "≥5% below Day 1's open), not the OLS heuristic used for the Engulfing detectors. "
                           "🟢 VALID = volume confirmed. ⚪ GEOMETRY_ONLY = the 4-candle pattern and prior "
                           "uptrend both confirmed, but Day 4 volume did not reach 1.3x average — tracked "
                           "for visibility, not an actionable signal.")

        st.divider()
        _render_mharris_block("BULL", "🔁 MHarris 5-Bar Reversal (Bullish) — 1D",
                              "🟢 BUY SIGNAL", "rgba(40, 167, 69, 0.22)")

        st.divider()
        _render_engulfing_star_block("BULL", "🕯️ Engulfing + Star Confirmed Reversal (Bullish) — 1D",
                                     "🟢 BUY SIGNAL", "rgba(40, 167, 69, 0.22)")

        st.divider()
        _render_macdema_block("BULL", "📈 MACD+EMA200 Trend Resumption (Bullish) — 1D",
                              "🟢 BUY SIGNAL", "rgba(40, 167, 69, 0.22)")

        st.divider()
        _render_level_breakout_block("BULL", "🚀 Level Break Out (Resistance Breakout) — 1D",
                                     "🟢 BUY SIGNAL", "rgba(40, 167, 69, 0.22)")

        st.divider()
        _render_gp_evolved_block("BULL", "🧬 GP-Evolved Formula (Long Bias) — 1D",
                                 "🟢 BUY SIGNAL", "rgba(40, 167, 69, 0.22)")

    # --------------------------------------------------- Short-Side tab ----
    with tab_short:
        st.error("Everything in this tab expects price to FALL, not rise. PSX short-selling carries "
                  "different risk/settlement parameters than a long position — confirm your broker/NCCPL "
                  "margin and settlement rules before acting on any of these.", icon="🚨")

        st.markdown('<div class="psx-section-eyebrow">CANDLESTICK PATTERNS · BEARISH</div>'
                    '<div class="psx-section-title">🔻 Bearish Engulfing — 1D</div>', unsafe_allow_html=True)
        ber = _get("/patterns/bearish-engulfing-scan", **_pat_refresh_params)
        if _scan_status_banner(ber, "Bearish Engulfing"):
            be_age = ber.get("_cache_age_seconds")
            be_age_str = f"{int(be_age // 60)} min ago" if isinstance(be_age, (int, float)) else "—"
            be_running_note = " · a background refresh is running right now" if ber.get("_background_refresh_running") else ""
            be_hits_all = ber.get("hits") or []
            be_hits, be_hidden_n = _filter_recent(be_hits_all, "pattern_date", "be_bear_hist_checkbox")
            st.caption(f"📦 Scanned {ber.get('scanned', 0)} symbols with stored daily history · last run "
                       f"{be_age_str}{be_running_note} · {len(be_hits)} symbol(s) currently showing bearish "
                       f"engulfing geometry"
                       f"{f' ({be_hidden_n} older than {RECENT_SIGNAL_DAYS}d hidden)' if be_hidden_n else ''}.")

            if not be_hits:
                st.info("No symbol currently shows Bearish Engulfing geometry on its latest completed daily candles.")
            else:
                names_be = _company_names()
                be_rows = [{
                    "symbol": h["symbol"], "company": names_be.get(h["symbol"], ""),
                    "action": "🔴 SHORT SIGNAL" if "VALID" in str(h.get("classification") or "") else "⚪ WAIT (No Setup)",
                    "entry": h.get("entry_price"), "stop": h.get("stop_loss"),
                    "target 1": h.get("target_1"), "date": h.get("pattern_date"),
                } for h in be_hits]
                bedf = pd.DataFrame(be_rows)
                bedf["R:R"] = bedf.apply(lambda r: _rr_label(
                    (r["target 1"] - r["entry"]) / (r["entry"] - r["stop"])
                    if r.get("entry") and r.get("stop") and r.get("target 1")
                    and (r["entry"] - r["stop"]) != 0
                    else None
                ), axis=1)

                def _be_row_color(row):
                    color = "rgba(220, 53, 69, 0.28)" if row["action"] == "🔴 SHORT SIGNAL" else "rgba(108, 117, 125, 0.18)"
                    return [f"background-color: {color}"] * len(row)

                _render_pattern_table(bedf, _be_row_color, "bearish_engulfing_scan_table", {
                    "symbol": "Symbol", "company": "Company", "action": "Action",
                    "entry": st.column_config.NumberColumn("Entry", format="Rs %.2f"),
                    "stop": st.column_config.NumberColumn("Stop-Loss (Risk)", format="Rs %.2f"),
                    "target 1": st.column_config.NumberColumn("Target (Reward)", format="Rs %.2f"),
                    "R:R": st.column_config.TextColumn("R:R"),
                    "date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
                }, date_col="date", rr_colour_col="R:R")

            with st.expander("📖 View Rules & Metrics for Bearish Engulfing"):
                st.caption("Market-wide scan, on the latest completed daily candles — mirror of Bullish "
                           "Engulfing, inverted. Day 1 bullish, Day 2 bearish and fully engulfing Day 1's "
                           "body, prior uptrend confirmed by the same OLS-regression-slope heuristic Bullish "
                           "Engulfing uses (sign-flipped), plus a volume filter (Day 2 ≥1.3x its 20-day "
                           "average) and a near-resistance filter (Day 1's high within 3% of the trailing "
                           "20-day swing high) that Bullish Engulfing does not have.")
                st.caption("Backtested on the full PSX universe: Target 1 win rate 66.8%, Target 2 win rate "
                           "8.3%, stop-hit rate 31.6% (n=1,620 VALID signals).")

        st.divider()
        st.markdown('<div class="psx-section-eyebrow">CANDLESTICK PATTERNS · BEARISH</div>'
                    '<div class="psx-section-title">🔻 Evening Star — 1D</div>', unsafe_allow_html=True)
        esr = _get("/patterns/evening-star-scan", **_pat_refresh_params)
        if _scan_status_banner(esr, "Evening Star"):
            es_age = esr.get("_cache_age_seconds")
            es_age_str = f"{int(es_age // 60)} min ago" if isinstance(es_age, (int, float)) else "—"
            es_running_note = " · a background refresh is running right now" if esr.get("_background_refresh_running") else ""
            es_hits_all = esr.get("hits") or []
            es_hits, es_hidden_n = _filter_recent(es_hits_all, "date", "be_es_hist_checkbox")
            st.caption(f"📦 Scanned {esr.get('scanned', 0)} symbols with stored daily history · last run "
                       f"{es_age_str}{es_running_note} · {len(es_hits)} symbol(s) with an Evening Star "
                       f"completing on their latest stored session"
                       f"{f' ({es_hidden_n} older than {RECENT_SIGNAL_DAYS}d hidden)' if es_hidden_n else ''}.")

            st.warning("⚠️ Backtested on the full PSX universe: Target 1 win rate 64.1%, stop-hit rate "
                       "30.8% (n=39 — a very thin sample; Target 2 win rate is 0% at this sample size, so "
                       "treat this pattern's edge as unvalidated, not just unbacktested).")

            if not es_hits:
                st.info("No symbol currently shows an Evening Star completing on its latest stored daily session.")
            else:
                names_es = _company_names()
                # Every hit here is already a confirmed Evening Star detection
                # (no geometry-only/failed tier for this pattern) -- always
                # actionable when present.
                es_rows = [{
                    "symbol": h["symbol"], "company": names_es.get(h["symbol"], ""),
                    "action": "🔴 SHORT SIGNAL",
                    "entry": h.get("entry_price"), "stop": h.get("stop_loss"),
                    "target 1": h.get("target_1"), "date": h.get("date"),
                } for h in es_hits]
                esdf = pd.DataFrame(es_rows)

                def _es_row_color(row):
                    color = "rgba(220, 53, 69, 0.28)"
                    return [f"background-color: {color}"] * len(row)

                _render_pattern_table(esdf, _es_row_color, "evening_star_scan_table", {
                    "symbol": "Symbol", "company": "Company", "action": "Action",
                    "entry": st.column_config.NumberColumn("Entry", format="Rs %.2f"),
                    "stop": st.column_config.NumberColumn("Stop-Loss (Risk)", format="Rs %.2f"),
                    "target 1": st.column_config.NumberColumn("Target (Reward)", format="Rs %.2f"),
                    "date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
                }, date_col="date")

            with st.expander("📖 View Rules & Metrics for Evening Star"):
                st.caption("Market-wide scan, on the latest completed daily candles — bearish mirror of "
                           "Morning Star. Day 1 large bullish, Day 2 small body in the UPPER third of Day "
                           "1's range, Day 3 large bearish closing below Day 1's 50% midpoint, Day 3 volume "
                           "≥1.3x its 20-day average.")

        st.divider()
        _render_mharris_block("BEAR", "🔁 MHarris 5-Bar Reversal (Bearish) — 1D",
                              "🔴 SHORT SIGNAL", "rgba(220, 53, 69, 0.28)")

        st.divider()
        _render_engulfing_star_block("BEAR", "🕯️ Engulfing + Star Confirmed Reversal (Bearish) — 1D",
                                     "🔴 SHORT SIGNAL", "rgba(220, 53, 69, 0.28)")

        st.divider()
        _render_macdema_block("BEAR", "📈 MACD+EMA200 Trend Resumption (Bearish) — 1D",
                              "🔴 SHORT SIGNAL", "rgba(220, 53, 69, 0.28)")

        st.divider()
        _render_triangle_regression_block()

        st.divider()
        _render_level_breakout_block("BEAR", "🚀 Level Break Out (Support Breakdown) — 1D",
                                     "🔴 SHORT SIGNAL", "rgba(220, 53, 69, 0.28)")

        st.divider()
        _render_gp_evolved_block("BEAR", "🧬 GP-Evolved Formula (Short Bias) — 1D",
                                 "🔴 SELL SIGNAL", "rgba(220, 53, 69, 0.28)")

    # ----------------------------------------------- Structural Patterns ----
    with tab_structural:
        st.markdown('<div class="psx-section-eyebrow">CHART PATTERNS</div>'
                    '<div class="psx-section-title">📐 Chart Patterns (IHS, Double Bottom & Head/Shoulders)</div>',
                    unsafe_allow_html=True)
        adv = _get("/patterns/advanced-scan", **_pat_refresh_params)
        hst = _get("/patterns/hstop-scan", **_pat_refresh_params)
        if adv.get("status") not in ("ok",) and hst.get("status") not in ("ok",):
            st.info(adv.get("reason") or "Chart pattern scan unavailable right now.")
        else:
            _ADV_PATTERN_LABELS = {"INVERSE_HS": "Inverse Head & Shoulders", "DOUBLE_BOTTOM": "Double Bottom",
                                    "HEAD_SHOULDERS_TOP": "Head & Shoulders Top"}
            adv_hits_all = (adv.get("hits") or []) if adv.get("status") == "ok" else []
            adv_hits_all = adv_hits_all + ((hst.get("hits") or []) if hst.get("status") == "ok" else [])
            adv_filter = st.selectbox(
                "Pattern type", ["All", "Inverse Head & Shoulders", "Double Bottom", "Head & Shoulders Top"],
                key="adv_pattern_filter")
            if adv_filter != "All":
                _adv_filter_raw = {v: k for k, v in _ADV_PATTERN_LABELS.items()}[adv_filter]
                adv_hits_all = [h for h in adv_hits_all if h.get("pattern_type") == _adv_filter_raw]
            adv_hits, adv_hidden_n = _filter_recent(adv_hits_all, "signal_date", "be_adv_hist_checkbox")
            if adv_hidden_n:
                st.caption(f"{adv_hidden_n} signal(s) older than {RECENT_SIGNAL_DAYS}d hidden.")
            if not adv_hits:
                st.info("No Inverse Head & Shoulders, Double Bottom, or Head & Shoulders Top signals right now.")
            else:
                names_adv = _company_names()
                adv_rows = [{
                    "Symbol": h.get("symbol"), "Company": names_adv.get(h.get("symbol"), ""),
                    # Every hit here is already a confirmed detection (no
                    # geometry-only/failed tier for this scanner) -- always
                    # actionable when present.
                    "Pattern": ("⚠️ " if h.get("pattern_type") == "INVERSE_HS" else "")
                               + _ADV_PATTERN_LABELS.get(h.get("pattern_type"), str(h.get("pattern_type"))),
                    "Action": "🔴 SELL SIGNAL" if h.get("pattern_type") == "HEAD_SHOULDERS_TOP" else "🟢 BUY SIGNAL",
                    "Entry": h.get("entry_price"), "Stop": h.get("stop_loss"),
                    "Target": h.get("target_1"),
                    "R:R": _rr_label(h.get("risk_reward_measured")),
                    "Date": h.get("signal_date"),
                } for h in adv_hits]

                def _adv_row_color(row):
                    if row["Action"] == "🟢 BUY SIGNAL":
                        color = "rgba(34,197,94,0.12)"
                    elif row["Action"] == "🔴 SELL SIGNAL":
                        color = "rgba(220,53,69,0.16)"
                    else:
                        color = "rgba(139,150,163,0.06)"
                    return [f"background-color: {color}"] * len(row)

                _render_pattern_table(pd.DataFrame(adv_rows), _adv_row_color, "advanced_pattern_scan_table", {
                    "Date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
                    "Entry": st.column_config.NumberColumn("Entry", format="Rs %.2f"),
                    "Stop": st.column_config.NumberColumn("Stop-Loss (Risk)", format="Rs %.2f"),
                    "Target": st.column_config.NumberColumn("Target (Reward)", format="Rs %.2f"),
                    "R:R": st.column_config.TextColumn("R:R"),
                }, date_col="Date", rr_colour_col="R:R")

            with st.expander("📖 View Rules & Metrics for Chart Patterns (IHS, Double Bottom & Head/Shoulders)"):
                st.caption("⚠️ \"Pattern Quality\" is a deterministic geometric/volume score, NOT a "
                           "validated predictor of trade outcome — backtesting found zero statistically "
                           "significant correlation between this score and win/loss. Use it to understand "
                           "why a pattern matched, not to decide whether to trust it. Higher scores suggest "
                           "larger moves when the pattern succeeds, not higher win probability. Consider "
                           "using for position sizing only. IHS (⚠️) signals have structurally "
                           "underperformed Double Bottom signals in PSX backtesting. \"Regime\" is a "
                           "placeholder pending a KSE-100 index data feed.")
                st.caption("Head & Shoulders Top is the exact bearish mirror of Inverse H&S (same engine, "
                           "same pivot/breakout/confidence machinery, flipped: highs instead of lows, "
                           "requires a PRIOR UPTREND, SHORTS the breakdown below the neckline). It was "
                           "built alongside Inverse H&S but deliberately left unwired pending its own "
                           "walk-forward backtest.")
                st.caption("⚠️ Backtested walk-forward on PSX (202 symbols, only **7 signals** total — "
                           "this is a strict 5-pivot structural pattern, same low signal density as "
                           "Inverse H&S on this market): **42.9% win rate to Target 1, 0% reached "
                           "Target 2, -4.42% average return per trade, 0.63 profit factor** — a small "
                           "loser at these defaults, and n=7 is too thin to treat as a reliable "
                           "estimate either way. Treat this as a documented, tracked signal, not a "
                           "validated PSX edge — and re-run the backtest periodically as more history "
                           "accumulates before trusting the number more than the sample size allows.")

        # Cup & Handle suspended — see CALIBRATION_LOG.md "MARKET STRUCTURE
        # CONCLUSION". Insufficient PSX signal density (2 signals in a 5yr,
        # 443-symbol universe scan) -- rejection-funnel medians sit nowhere
        # near the thresholds, so this isn't a parameter-tuning problem.
        # Re-enable when market structure supports the pattern (see the log
        # entry for the two specific conditions). Code, tests, and the
        # /patterns/cup-handle-scan backend endpoint are untouched and still
        # fully functional -- only this dashboard section is hidden.

        # Ascending Triangle suspended — see CALIBRATION_LOG. Insufficient PSX
        # signal density (5 signals in 5yr universe scan). Re-enable when
        # market structure supports the pattern.

    # ------------------------- Wyckoff Institutional Accumulation (2.0 research) ----
    with tab_wyckoff2:
        try:
            import wyckoff2_ui as _w2_ui
            _w2_ui.render(_get, _company_names)
        except Exception as _e:
            st.warning(f"Wyckoff Institutional Accumulation section unavailable: {type(_e).__name__}: {_e}")

    # ------------------------------------------- Volatility Intelligence ----
    with tab_volatility:
        try:
            import vol_engine_ui as _vol_ui
            _vol_ui.render(_get, _company_names)
        except Exception as _e:
            st.warning(f"Volatility Intelligence Engine unavailable: {type(_e).__name__}: {_e}")

    st.caption("More patterns (Hammer, Piercing Pattern, Harami, Three White Soldiers) will be added to "
               "this tab as separate detectors, each scanned the same way.")


# ----------------------------------------------------------- Breakouts ----
# Phase D Breakout & Shelf Tracker (phase_d_ui.py), its own tab -- reuses the
# Patterns tab's shared table/banner helpers and refresh params defined above,
# without changing anything inside the Patterns tab.
with tab_breakouts:
    try:
        import phase_d_ui as _phase_d_ui
        _phase_d_ui.render_tab(_get, _company_names, _render_pattern_table, _scan_status_banner,
                               _pat_refresh_params)
    except Exception as _e:
        st.warning(f"Breakouts tab unavailable: {type(_e).__name__}: {_e}")


# ---------------------------------------------------------- Chart Patterns ----
# Bulkowski detector (pattern_scanner/bulkowski_detector.py) over daily_ohlc for the
# stocks.universe list in fire_engine/config/fire_config.yaml. READ-ONLY: SELECT statements
# through backend/turso_db.get_connection(), the connection this app already uses. Confluence
# badges join the existing phase_d_signals rows and the analysis_cache 'obv_mfi_scan' result.
CP_START = "2021-09-01"
_CP_COLS = ["Symbol", "Pattern", "State", "Signal Date", "RVOL", "Median20 PKR", "Clear_Runway %",
            "Runway flag", "Suggested Stop", "Breadth %", "Confluence"]


@st.cache_data(ttl=1800, show_spinner=False)
def _chart_pattern_scan():
    """Raises on read failure on purpose (st.cache_data does not cache exceptions).
    The scan itself lives in pattern_scanner/chart_scan.py (shared with the PDF report)."""
    _root = os.path.dirname(os.path.abspath(__file__))
    _bd = os.path.join(_root, "backend")
    if _bd not in sys.path:
        sys.path.insert(0, _bd)
    import turso_db as _tdb
    from pattern_scanner.chart_scan import scan_chart_patterns
    return scan_chart_patterns(_tdb.get_connection(), _root)


with tab_chart_patterns:
    st.markdown('<div class="psx-section-eyebrow">DAILY CHART PATTERNS</div>'
                '<div class="psx-section-title">Chart Patterns</div>', unsafe_allow_html=True)
    _cp = None
    try:
        _cp = _chart_pattern_scan()
    except Exception as _e:
        st.warning(f"Chart pattern data unavailable ({type(_e).__name__}).")
    if _cp is not None:
        st.caption(f"Latest 250 daily bars per symbol · {_cp['scanned']} of {_cp['universe']} universe symbols "
                   f"had bars · 30-min cache · latest Phase D session: {_cp['latest_phase_d'] or 'none'}")
        if _cp["phase_d_error"]:
            st.caption(f"PHASE_D badge blank: phase_d_signals unreadable ({_cp['phase_d_error']}).")
        if _cp["obv_error"]:
            st.caption(f"OBV_MFI badge blank: analysis_cache unreadable ({_cp['obv_error']}).")
        for _state in ("CONFIRMED", "FORMING"):
            st.subheader(_state)
            _rows = [{
                "Symbol": s["symbol"], "Pattern": s["pattern"], "State": s["state"],
                "Signal Date": s["signal_date"], "RVOL": s["rvol"], "Median20 PKR": s["median20_pkr"],
                "Clear_Runway %": s["clear_runway_pct"], "Runway flag": s["runway_flag"],
                "Suggested Stop": s["suggested_stop"], "Breadth %": s["universe_breadth_pct"],
                "Confluence": s["confluence"],
            } for s in _cp["signals"] if s["state"] == _state]
            _df = (pd.DataFrame(_rows, columns=_CP_COLS).sort_values(["Signal Date", "Symbol"],
                                                                     ascending=[False, True])
                   if _rows else pd.DataFrame(columns=_CP_COLS))
            st.dataframe(_df, hide_index=True)


# ------------------------------------------------------ Spring Ignition ----
# Spring Ignition 3-stage scanner (backend/spring_ignition_scanner.py). Sits in the
# Breakouts tab beside the Phase D tracker so the Patterns tab stays unchanged.
@st.cache_data(ttl=3600, show_spinner=False)
def _spring_ignition_scan():
    """Spring Ignition (backend/spring_ignition_scanner.py) on every daily_ohlc symbol.
    SELECT-only via ReadOnlyDB; cached 1 h. Returns the latest-bar candidates."""
    _sbd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend")
    if _sbd not in sys.path:
        sys.path.insert(0, _sbd)
    import turso_db
    import spring_ignition_scanner as _sis
    results = _sis.scan_database(_sis.ReadOnlyDB(turso_db.get_connection()))
    rows = []
    for sym, frame in results.items():
        hit = _sis.latest_status(frame) if frame is not None else None
        if hit:
            rows.append({"symbol": sym, **hit})
    return rows

def _render_spring_ignition_block():
    st.markdown('<div class="psx-section-eyebrow">PRE-BREAKOUT COIL</div>'
                '<div class="psx-section-title">🌀 Spring Ignition — 1D</div>', unsafe_allow_html=True)
    try:
        spring_rows = _spring_ignition_scan()
    except Exception as _e:
        st.info(f"Spring Ignition scan unavailable right now ({type(_e).__name__}).")
        return
    if not spring_rows:
        st.info("No symbol shows a PRE_IGNITION_COIL or IGNITION_BREAKOUT on its latest daily candle.")
    else:
        names_sp = _company_names()
        spdf = pd.DataFrame([{
            "symbol": r["symbol"], "company": names_sp.get(r["symbol"], ""),
            "stage": r["signal"], "date": r["date"], "close": r["close"],
            "kc_upper": r["kc_upper"], "rvi": r["rvi10"], "vol_osc": r["vol_osc"],
            "mfi": r["mfi14"], "stderr_pct": r["stderr_pct"], "poc": r["vpvr_poc"],
        } for r in spring_rows])
        st.dataframe(spdf, hide_index=True, use_container_width=True, key="spring_ignition_table",
                     column_config={
            "symbol": "Symbol", "company": "Company", "stage": "Stage",
            "date": st.column_config.DateColumn("Latest bar", format="MMM DD, YYYY"),
            "close": st.column_config.NumberColumn("Close", format="Rs %.2f"),
            "kc_upper": st.column_config.NumberColumn("KC upper", format="%.2f"),
            "rvi": st.column_config.NumberColumn("RVI(10)", format="%.1f"),
            "vol_osc": st.column_config.NumberColumn("Vol osc", format="%.1f"),
            "mfi": st.column_config.NumberColumn("MFI(14)", format="%.1f"),
            "stderr_pct": st.column_config.NumberColumn("StdErr %", format="%.2f"),
            "poc": st.column_config.NumberColumn("60d POC", format="Rs %.2f"),
        })
    with st.expander("📖 View Rules for Spring Ignition"):
        st.caption("**PRE_IGNITION_COIL:** core gates: 14-bar regression std. error < 2.0% of price "
                   "and MA20/MA50 pinch < 3.5%, plus OBV or PVT 30-bar slope >= 0. Composite coil score "
                   "needs 3 of 5: close near the weekly cloud floor (within 5%), RVI(10) < 30 in the last "
                   "5 sessions, Vol osc < -20 in the last 5, MFI(14) >= 65 in the last 50, KST positive "
                   "or turning up. **IGNITION_BREAKOUT:** a coil 1–7 sessions earlier, and today a close "
                   "above the Keltner upper band and the daily cloud, Vol osc > 25 and PKR 5m traded >= 5M. "
                   "Composite expansion needs 1 of 2: RVI(10) > 55, or std. error expanding >= 2.0x. "
                   "The 60-day volume POC is shown as a quality column, not a gate. "
                   "A pattern signal; its PSX performance is measured in docs/spring_ignition_backtest.md.")

with tab_breakouts:
    st.divider()
    _render_spring_ignition_block()

# ---------------------------------------------------------------- More ----
with tab_more:
    st.markdown('<div class="psx-section-eyebrow">TOOLS & STATUS</div>'
                '<div class="psx-section-title">More</div>', unsafe_allow_html=True)
    with st.expander("Admin"):
        more_token = _admin_token_input("more_admin_token")

    subtab_data, subtab_quant, subtab_status = st.tabs(
        ["\U0001F5C4\uFE0F DATA & BACKFILL", "\U0001F9EA QUANT VALIDATION LAB", "\u2699\uFE0F SYSTEM STATUS"]
    )

    with subtab_data:
        with st.container(border=True):
            st.markdown('<div class="psx-panel-title">🗄️ Backfill True OHLC</div>', unsafe_allow_html=True)
            st.caption("Pull true OHLCV from Yahoo Finance · already-backfilled symbols auto-update daily")
            bf1, bf2 = st.columns(2)
            with bf1:
                bf_symbol = st.text_input("Symbol to backfill", value="OGDC", key="bf_sym").strip().upper()
                if st.button("Backfill this symbol", type="primary"):
                    with st.spinner(f"Backfilling {bf_symbol}..."):
                        r = _post(f"/backfill-ohlc/{bf_symbol}")
                    st.json(r)
            with bf2:
                bf_limit = st.number_input("Bulk: top-N most liquid", step=5, key="bf_limit",
                                            on_change=_sync_cb("limit", "bf_limit"))
                if st.button("Backfill bulk"):
                    params = {"limit": bf_limit}
                    if more_token:
                        params["token"] = more_token
                    with st.spinner("Backfilling bulk (this can take a minute)..."):
                        r = requests.post(f"{BACKEND}/backfill-ohlc-bulk", params=params, timeout=180).json()
                    st.json(r)

        with st.container(border=True):
            st.markdown('<div class="psx-panel-title">⬇️ Export</div>', unsafe_allow_html=True)
            st.markdown(f"[Download full market export (.xlsx)]({BACKEND}/export.xlsx)")

    with subtab_quant:
        bt_status = _get("/backtest/status")
        _regime_for_ai = _get("/patterns/regime")
        with st.spinner("Generating AI Edge Analysis..."):
            try:
                _ai_edge_resp = requests.post(
                    f"{BACKEND}/ai/edge-analysis-summary",
                    json={
                        "backtest_metrics": bt_status.get("patterns") if bt_status.get("status") == "ok" else None,
                        "regime_status": _regime_for_ai.get("label") if _regime_for_ai.get("status") == "ok" else None,
                    },
                    timeout=30,
                ).json()
                _ai_edge_summary = _ai_edge_resp.get("summary", "AI summary unavailable.")
            except Exception:
                _ai_edge_summary = ("AI Edge Analysis unavailable right now — the backend's "
                                     "/ai/edge-analysis-summary endpoint could not be reached.")
        st.info(f"**AI Edge Analysis**\n\n{_ai_edge_summary}", icon="🤖")

        st.caption("Five tools, one question each: does a pattern beat random chance, does "
                   "its edge survive data it never trained on, does it hold across bull/bear "
                   "regimes, is there a genuine PSX-specific combination worth tracking, and "
                   "are past BUY signals grading out as real wins or losses in hindsight?")

        with st.container(border=True):
            st.markdown('<div class="psx-panel-title">🧪 Pattern Backtest Lab</div>', unsafe_allow_html=True)
            st.caption("Real walk-forward backtest over every symbol with stored true-OHLC (daily_ohlc) — "
                       "candlesticks, Spring/Upthrust, breakouts, plus Spring+candlestick combos. Feeds the "
                       "Decision Support tab's Historical Stats and Quant Validation components with genuine "
                       "numbers instead of PENDING. No win-rate is fabricated; sample sizes are always shown. "
                       "Auto-refreshes once a day in the background (pattern stats come from daily bars that "
                       "don't shift within a day) — no click needed for routine use.")
            if bt_status.get("status") == "ok":
                run = bt_status["run"]
                st.caption(f"Last run: {run.get('run_at')} · {run.get('universe_symbols')} symbols · "
                           f"{run.get('universe_bars')} bars · horizon {bt_status.get('horizon')}d")
                if bt_status.get("patterns"):
                    bdf = pd.DataFrame(bt_status["patterns"]).sort_values("expectancy", ascending=False)
                    st.dataframe(bdf[["pattern", "n", "win_rate", "avg_return", "median_return", "expectancy", "low_sample"]],
                                use_container_width=True, hide_index=True, height=300)
                else:
                    st.caption("No patterns recorded in this run.")
                if bt_status.get("baselines"):
                    st.markdown("**Baselines (Grimes-style — does any pattern above actually beat these?)**")
                    base_df = pd.DataFrame(bt_status["baselines"])
                    st.dataframe(base_df[["baseline", "n", "win_rate", "avg_return", "expectancy"]],
                                use_container_width=True, hide_index=True)
            else:
                st.info(bt_status.get("reason", "No backtest run yet — the background scheduler runs one "
                                                "automatically within its first cycle after startup."))
            if st.button("Force re-run now", type="secondary"):
                params = {"force": "true"}
                if more_token:
                    params["token"] = more_token
                # Backend always returns the last cached result instantly (even
                # while a force-triggered recompute runs in the background) — no
                # blocking wait here.
                r = requests.post(f"{BACKEND}/backtest/run", params=params, timeout=30).json()
                if r.get("status") == "ok":
                    note = " (refresh running in background — reload shortly for the new result)" \
                        if r.get("_background_refresh_running") else ""
                    st.success(f"Backtest: {r['universe_symbols']} symbols, {r['universe_bars']} bars, "
                               f"{len(r['patterns_found'])} patterns detected.{note}")
                    st.rerun()
                else:
                    st.error(r.get("reason", "Backtest failed."))

        with st.container(border=True):
            st.markdown('<div class="psx-panel-title">🔍 Failure Analysis — Audit Trail</div>', unsafe_allow_html=True)
            st.caption("Retroactively grades every past BUY-leaning Decision Support snapshot at least N days "
                       "old against what the stored true-OHLC actually did next — target hit first (win), "
                       "invalidation hit first (loss), or still pending. Losses are cited with the exact "
                       "recorded conditions at signal time (weak R:R, weak grade, unresolved Wyckoff phase, "
                       "high event risk), never a guess. Auto-refreshes daily for the default 20-day window.")

            def _render_failure_analysis(fa):
                if fa.get("status") == "ok":
                    if "_cache_age_seconds" in fa:
                        st.caption(f"Cached {fa['_cache_age_seconds']}s ago")
                    st.metric("Win rate", f"{fa['win_rate']}%" if fa.get("win_rate") is not None else "—")
                    m1, m2, m3 = st.columns(3)
                    m1.metric("Wins", fa.get("wins", 0))
                    m2.metric("Losses", fa.get("losses", 0))
                    m3.metric("Pending", fa.get("pending", 0))
                    if fa.get("graded"):
                        gdf = pd.DataFrame(fa["graded"])
                        st.dataframe(gdf, use_container_width=True, hide_index=True)
                    else:
                        st.info("No snapshots old enough yet to grade — the audit trail needs time to accumulate. "
                                "Every /dss/{symbol} call saves a snapshot automatically.")
                    st.caption(fa.get("note", ""))
                else:
                    st.error(fa.get("reason", "Failure analysis unavailable."))

            _render_failure_analysis(_session_cache(
                "failure_analysis_result", lambda: _get("/audit/failure-analysis"), ttl=600))

            with st.expander("Custom window (runs live, not cached)"):
                fa1, fa2 = st.columns(2)
                with fa1:
                    fa_min_age = st.number_input("Min snapshot age (days)", value=20, step=5, key="fa_min_age")
                with fa2:
                    fa_horizon = st.number_input("Outcome horizon (trading days)", value=20, step=5, key="fa_horizon")
                if st.button("Run custom failure analysis"):
                    with st.spinner("Grading past snapshots against real subsequent price action..."):
                        fa = requests.get(f"{BACKEND}/audit/failure-analysis",
                                          params={"min_age_days": fa_min_age, "horizon_days": fa_horizon, "force": "true"},
                                          timeout=60).json()
                    _render_failure_analysis(fa)

        with st.container(border=True):
            st.markdown('<div class="psx-panel-title">🔬 Walk-Forward Validation Lab</div>', unsafe_allow_html=True)
            st.caption("Chronological train (60%) / validation (20%) / test (20%) split per symbol — never "
                       "shuffled, so 'test' is genuinely unseen future data. Shows whether a pattern's train-set "
                       "edge actually holds out-of-sample, net-of-transaction-cost expectancy, correlation-based "
                       "feature importance, and empirical calibration. Auto-refreshes daily for the default "
                       "parameters — no click needed for routine use.")
            if st.button("Force re-run walk-forward now", type="secondary"):
                params = {"force": "true"}
                if more_token:
                    params["token"] = more_token
                # Instant — backend serves the last cached result while the force
                # recompute runs in the background.
                wf = requests.post(f"{BACKEND}/backtest/walkforward", params=params, timeout=30).json()
                if wf.get("status") == "ok":
                    st.session_state["wf_result"] = wf
                    if wf.get("_background_refresh_running"):
                        st.toast("Recompute running in the background — showing last known result; "
                                 "re-run this in a bit for the fresh one.", icon="🔄")
                else:
                    st.error(wf.get("reason", "Walk-forward validation failed."))
            def _fetch_wf():
                try:
                    r = requests.post(f"{BACKEND}/backtest/walkforward", timeout=15).json()
                    return r if r.get("status") == "ok" else None
                except requests.exceptions.Timeout:
                    return None
            _session_cache("wf_result", _fetch_wf, ttl=600)
            if st.session_state.get("wf_result") is None:
                st.caption("⏳ Still computing in the background (first run after startup) — check back shortly.")
            wf = st.session_state.get("wf_result")
            if wf:
                if "_cache_age_seconds" in wf:
                    st.caption(f"Cached {wf['_cache_age_seconds']}s ago")
                st.caption(f"{wf['universe_symbols']} symbols · train {wf['counts']['train']} signals · "
                           f"validation {wf['counts']['validation']} · test {wf['counts']['test']} · "
                           f"cost {wf['cost_pct_per_round_trip']}% round-trip · horizon {wf['horizon']}d")

                st.markdown("**Out-of-sample check — does the train-set edge survive on unseen test data?**")
                oos = wf.get("out_of_sample_check", [])
                if oos:
                    odf = pd.DataFrame(oos)
                    odf["direction_holds_out_of_sample"] = odf["direction_holds_out_of_sample"].map(
                        {True: "✅ holds", False: "❌ reverses"})
                    st.dataframe(odf, use_container_width=True, hide_index=True, height=320)
                    reversed_n = sum(1 for r in oos if not r["direction_holds_out_of_sample"])
                    st.caption(f"{reversed_n}/{len(oos)} patterns reverse direction out-of-sample — "
                               "the honest reason not to trust a single train-only backtest.")
                else:
                    st.info("No patterns had enough sample in both train and test to compare.")

                st.markdown("**Calibration — TRAIN-predicted win rate vs ACTUAL win rate in held-out TEST**")
                calib = wf.get("calibration", [])
                if calib:
                    cdf = pd.DataFrame(calib)
                    st.dataframe(cdf[["bin", "predicted_win_rate_from_train", "actual_win_rate_in_test",
                                      "calibration_gap", "test_n", "patterns"]],
                                use_container_width=True, hide_index=True)
                    st.caption("A well-calibrated system has actual ≈ predicted with small gaps. Large gaps "
                               "(especially in the highest-predicted bin) mean the score should NOT be read "
                               "as a literal probability yet.")
                else:
                    st.caption("Not enough patterns with both train and test samples to build calibration bins.")

                st.markdown("**Feature importance — correlation with forward-win outcome (TRAIN only)**")
                fi = wf.get("feature_importance", {})
                if fi.get("status") == "ok":
                    fidf = pd.DataFrame(fi["ranked"])
                    st.dataframe(fidf, use_container_width=True, hide_index=True)
                    st.caption(fi.get("note", ""))
                else:
                    st.caption(fi.get("status", "Feature importance unavailable."))

                st.caption(wf.get("note", ""))

        with st.container(border=True):
            st.markdown('<div class="psx-panel-title">🌦️ Regime-Split Backtest</div>', unsafe_allow_html=True)
            st.caption("Splits every real detected signal by KSE-100-derived market regime (Bull/Bear/Range) "
                       "and by each stock's own trailing volatility regime — does a pattern's edge actually "
                       "hold across regimes, or does the pooled number hide that it only works in bull markets? "
                       "Auto-refreshes daily — no click needed for routine use.")
            if st.button("Force re-run regime-split now", type="secondary"):
                params = {"force": "true"}
                if more_token:
                    params["token"] = more_token
                rg = requests.post(f"{BACKEND}/backtest/regime-split", params=params, timeout=30).json()
                if rg.get("status") == "ok":
                    st.session_state["regime_result"] = rg
                    if rg.get("_background_refresh_running"):
                        st.toast("Recompute running in the background — showing last known result.", icon="🔄")
                else:
                    st.error(rg.get("reason", "Regime-split backtest failed."))
            def _fetch_regime():
                try:
                    r = requests.post(f"{BACKEND}/backtest/regime-split", timeout=15).json()
                    return r if r.get("status") == "ok" else None
                except requests.exceptions.Timeout:
                    return None
            _session_cache("regime_result", _fetch_regime, ttl=600)
            if st.session_state.get("regime_result") is None:
                st.caption("⏳ Still computing in the background (first run after startup) — check back shortly.")
            rg = st.session_state.get("regime_result")
            if rg:
                if "_cache_age_seconds" in rg:
                    st.caption(f"Cached {rg['_cache_age_seconds']}s ago")
                st.caption(f"{rg['universe_symbols']} symbols · signal counts by market regime: "
                           f"{rg['counts']['market_regime']}")
                st.markdown("**Pattern performance shift across market regimes** (only patterns with a real "
                            "sample in 2+ regimes)")
                shift_rows = []
                for pat, regs in rg.get("pattern_regime_shift", {}).items():
                    row = {"pattern": pat}
                    for reg_name in ("Bull", "Bear", "Range"):
                        v = regs.get(reg_name)
                        row[f"{reg_name}_n"] = v["n"] if v else None
                        row[f"{reg_name}_win%"] = v["win_rate"] if v else None
                        row[f"{reg_name}_exp%"] = v["expectancy"] if v else None
                    shift_rows.append(row)
                if shift_rows:
                    st.dataframe(pd.DataFrame(shift_rows), use_container_width=True, hide_index=True, height=350)
                st.caption(rg.get("note", ""))

        with st.container(border=True):
            st.markdown('<div class="psx-panel-title">🧭 PSX-Specific Edge Discovery</div>', unsafe_allow_html=True)
            st.caption("Tests combinations beyond the fixed textbook pattern library — RVOL>90th-percentile "
                       "breakout + successful 3-day retest, and a low-volume Spring test — with the identical "
                       "walk-forward machinery every other pattern is held to, so any 'edge' claim is honest. "
                       "Auto-refreshes daily — no click needed for routine use.")
            if st.button("Force re-run edge discovery now", type="secondary"):
                params = {"force": "true"}
                if more_token:
                    params["token"] = more_token
                ed = requests.post(f"{BACKEND}/backtest/discover-edges", params=params, timeout=30).json()
                if ed.get("status") == "ok":
                    st.session_state["edge_result"] = ed
                    if ed.get("_background_refresh_running"):
                        st.toast("Recompute running in the background — showing last known result.", icon="🔄")
                else:
                    st.error(ed.get("reason", "Edge discovery failed."))
            def _fetch_edge():
                try:
                    r = requests.post(f"{BACKEND}/backtest/discover-edges", timeout=15).json()
                    return r if r.get("status") == "ok" else None
                except requests.exceptions.Timeout:
                    return None
            _session_cache("edge_result", _fetch_edge, ttl=600)
            if st.session_state.get("edge_result") is None:
                st.caption("⏳ Still computing in the background (first run after startup) — check back shortly.")
            ed = st.session_state.get("edge_result")
            if ed:
                if "_cache_age_seconds" in ed:
                    st.caption(f"Cached {ed['_cache_age_seconds']}s ago")
                for key in ("edge_a", "edge_b"):
                    e = ed.get(key, {})
                    st.markdown(f"**{e.get('name')}** — {e.get('n_signals')} signals")
                    st20 = (e.get("stats_by_horizon") or {}).get("20") or (e.get("stats_by_horizon") or {}).get(20)
                    if st20:
                        st.dataframe(pd.DataFrame([st20]), use_container_width=True, hide_index=True)
                st.caption(ed.get("note", ""))
                st.info("Compare the expectancy above against /backtest/status's textbook patterns and the "
                        "random_entry baseline (Backtest Lab panel above) to judge honestly whether either "
                        "combination is worth tracking as a real PSX-specific edge.")

    with subtab_status:
        with st.container(border=True):
            st.markdown('<div class="psx-panel-title">🌐 Live Indices (psxterminal.com)</div>', unsafe_allow_html=True)
            st.caption("Per-stock live data is gated (403) on psxterminal.com's current "
                       "API — see backend/psx_live.py. Index-level data below is real "
                       "and confirmed working.")
            lm = _get("/live-market")
            if lm.get("status") == "ok":
                if lm.get("index_report"):
                    st.text(lm["index_report"])
                if lm.get("indices"):
                    st.dataframe(pd.DataFrame(lm["indices"]).T, use_container_width=True)
            else:
                st.info(lm.get("reason", "Live market unavailable."))

        with st.container(border=True):
            st.markdown('<div class="psx-panel-title">🎓 Learning Status</div>', unsafe_allow_html=True)
            ls = _get("/learning-status")
            if "runs_stored" in ls:
                m1, m2, m3 = st.columns(3)
                m1.metric("Runs stored", ls.get("runs_stored"))
                m2.metric("Strictly graded", ls.get("strictly_graded"))
                m3.metric("Win rate", f"{ls['win_rate']}%" if ls.get("win_rate") is not None else "—")
                st.caption(ls.get("confidence_effect", ""))
                st.caption(ls.get("note", ""))
            else:
                st.info(ls.get("reason", "Learning status unavailable."))

        with st.container(border=True):
            st.markdown('<div class="psx-panel-title">📋 PSX Announcements</div>', unsafe_allow_html=True)
            st.markdown("[Open PSX announcements portal](https://dps.psx.com.pk/announcements/companies)")

        with st.container(border=True):
            st.markdown('<div class="psx-panel-title">💓 Backend Health</div>', unsafe_allow_html=True)
            h = _get("/health")
            if h.get("status") == "error":
                st.error(f"Backend unreachable: {h.get('reason')}")
            else:
                db_info = h.get("database", {})
                if db_info.get("on_local_fallback"):
                    st.error("⚠️ Turso is configured but UNREACHABLE right now — serving an "
                              "empty, non-persistent local SQLite file instead. Every pattern/"
                              "scan tab will show 'no data' until this clears (auto-retries "
                              "Turso every 30s). "
                              f"Last error: {db_info.get('init_error')}")
                elif not db_info.get("using_turso_configured"):
                    st.warning("⚠️ Turso is NOT configured for this deployment (LIBSQL_URL/"
                                "LIBSQL_AUTH_TOKEN missing) — running on local SQLite, which "
                                "does not persist across restarts on Streamlit Cloud.")
                elif h.get("ok"):
                    st.success(f"Backend OK · connected to Turso · {h.get('market_data')} · {h.get('freshness')}")
                else:
                    st.warning("Backend up but database check failed — see details below.")
                st.caption(f"Database backend: `{db_info.get('backend')}` · connected: "
                            f"{db_info.get('connected')}")
                st.caption(f"Checked {h.get('time')}")
                st.caption(h.get("policy", ""))
