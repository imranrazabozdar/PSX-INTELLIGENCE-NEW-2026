"""Builds docs/PSX_Research_Report_2026-12-01.pdf - full write-up of the Dec-2026 research session."""
import os
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "PSX_Research_Report_2026-12-01.pdf")
NAVY, TEAL, GREY, LIGHT = colors.HexColor("#0f172a"), colors.HexColor("#0d9488"), colors.HexColor("#475569"), colors.HexColor("#f1f5f9")
GOOD, BAD, WARN = colors.HexColor("#dcfce7"), colors.HexColor("#fee2e2"), colors.HexColor("#fef9c3")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], textColor=NAVY, fontSize=17, spaceAfter=6, spaceBefore=4)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], textColor=TEAL, fontSize=12.5, spaceAfter=4, spaceBefore=8)
B = ParagraphStyle("B", parent=ss["BodyText"], fontSize=9.2, leading=12.4, alignment=TA_LEFT, spaceAfter=4)
SM = ParagraphStyle("SM", parent=B, fontSize=7.8, leading=10, textColor=GREY)
BL = ParagraphStyle("BL", parent=B, leftIndent=10, bulletIndent=0)
CELL = ParagraphStyle("CELL", parent=B, fontSize=7.6, leading=9.4, spaceAfter=0)
CELLB = ParagraphStyle("CELLB", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)

story = []
P = lambda t, s=B: story.append(Paragraph(t, s))
def bullets(items):
    for t in items: story.append(Paragraph(t, BL, bulletText="•"))
def table(rows, widths=None, shade=None, note=None):
    data = [[Paragraph(str(c), CELLB if i == 0 else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
          ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    for r, c in (shade or {}).items():
        st.append(("BACKGROUND", (0, r), (-1, r), {"g": GOOD, "b": BAD, "w": WARN}[c]))
    t.setStyle(TableStyle(st))
    story.append(t)
    if note: story.append(Paragraph(note, SM))
    story.append(Spacer(1, 5))

def footer(c, doc):
    c.saveState(); c.setFont("Helvetica", 7); c.setFillColor(GREY)
    c.drawString(15 * mm, 10 * mm, "PSX Intelligence - Backtesting & Reverse-Engineering Research Report - 1 Dec 2026")
    c.drawRightString(195 * mm, 10 * mm, f"Page {doc.page}"); c.restoreState()

# ---------------------------------------------------------------- title + executive summary
P("PSX Backtesting &amp; Reverse-Engineering Research Report", ParagraphStyle("T", parent=H1, fontSize=21))
P("Session date 1 December 2026 &middot; Universe: 238 PSX stocks (231 evaluated at Rs 0.5M liquidity) &middot; "
  "Data: 5 years daily (Nov-2021 to Dec-2026), 2 years hourly (Sep-2024 to Dec-2026), KSE-100/KMI-30/All-Share, "
  "10,453 board meetings, 23,639 announcements, Brent, SBP policy decisions.", SM)
P("1. Executive summary", H1)
P("We reverse-engineered what preceded big PSX moves, then tested every idea - our own fingerprints, the 12 scanners "
  "already automated in the app, support zones, announcements, results, index, sector, oil, interest rates and war/crisis "
  "periods - with <b>realistic trades</b> (next-day open, 0.35% round-trip cost, locked upper-circuit entries skipped, "
  "dividends credited), <b>noise removed</b> (KSE-100 bear regime, results meetings, ex-dates, PSX inquiries) and an "
  "<b>out-of-sample check</b> (rules chosen on 2022-24, judged on 2025-26).")
P("<b>Headline findings</b>")
bullets([
 "<b>No combination is 'perfect'.</b> The best realistic setups win 55-67% of trades and make +4% to +7% per trade after costs; their edge comes from winners being larger than losers.",
 "<b>Best single strategy: SQUEEZE BREAKOUT</b> (ATR contracting + close above 40-day high + 5%+ day), avoiding ex-dates and results week: <b>67% win, +7.0%/trade, profit factor 3.41</b> in 2025-26 (39 trades, 224 stocks).",
 "<b>Best use of the app's own scanners is in PAIRS</b>: Wyckoff 1.0 READY + Phase D A+ PRIME within 5 days: <b>57% win, +4.6-5.6%/trade, +3.6-4.1% out-of-sample</b>. Most scanners alone are close to noise (+0.7%/trade, 44% win).",
 "<b>Strongest filters</b>: do not buy in a KSE-100 BEAR regime (10/10 trades lost, -9.1%); do not enter in the 7 days before results (23-28% win); avoid stocks with a PSX unusual-movement inquiry in the last 30 days (18% win, -6.4%).",
 "<b>'This stock follows technicals' does not persist</b> (correlation 0.01 between periods). What persists is a stock's link to its sector (0.83), the KSE-100 (0.60) and results (0.51).",
 "<b>Support zones</b>: buying directly at support below EMA50 loses (-0.2 to -1.1%/trade). Waiting for a <b>daily close back above EMA50</b> after support turns it positive (<b>54% win, +2.4%; +3.9-4.4% when support tested 2+ times</b>) - but this edge faded after Jul-2025.",
 "<b>Benchmark honesty</b>: buy-and-hold KSE-100 returned ~+37%/yr since mid-2022 and ~+25%/yr in 2025-26. Only the squeeze strategy (5-slot portfolio +32%/yr, max drawdown -3%) clearly beat it on a risk-adjusted basis. Use the system as risk-controlled stock selection <i>alongside</i> an index core.",
])

P("2. Cleanest recommendations (the playbook)", H1)
table([
 ["#", "Rule / strategy", "Evidence (noise removed, after costs)", "Use"],
 ["1", "<b>SQUEEZE BREAKOUT</b>: ATR(14) &lt; 0.8x its value 10 days ago + close &gt; prior 40-day high + day &gt;= +5%. Skip if ex-date within 28d or results meeting within 7d.", "2025-26: 39 trades, <b>67% win, +7.0%</b>, PF 3.41; 5-slot portfolio +32%/yr, maxDD -3%. 2022-24 train: 52% win, +5.1%.", "<b>Core BUY</b>"],
 ["2", "<b>SCANNER PAIR</b>: Wyckoff 1.0 READY + Phase D A+ PRIME on the same stock within 5 days.", "61-89 trades, 57% win, +4.6-5.6%; 2025-26 +3.6-4.1%.", "<b>BUY</b>"],
 ["3", "<b>INSIDE-DAY CONTINUATION</b>: higher low + 5% day + inside day; KSE not bear; sector lagging KSE.", "2025-26: 34 trades, 47% win, +3.6%, PF 1.70 (2,000-day avg 50-53% win, +4.0-4.6%).", "BUY (secondary)"],
 ["4", "<b>RELIEF DAY</b>: &gt;=90% of liquid stocks up after a &gt;=10% 10-day market fall; buy liquid index-followers (cement, banks, E&amp;P).", "26 signals, 73% win, +8.1% (5y); 2025-26 unfiltered 57% win, +4.8%. Rare (e.g. 12-May-2025 ceasefire).", "BUY (event)"],
 ["5", "<b>SUPPORT -&gt; DAILY EMA50 RECLAIM</b>: stock on tested support in prior 10 sessions, closes back above daily EMA50; stop = support low -1%.", "209 trades, 54% win, +2.4% (+3.9-4.4% if 2+ tests). Weak since Jul-2025 (-1.1%).", "BUY (regime-dependent)"],
 ["6", "<b>FILTERS</b>: no longs in KSE-100 BEAR regime; no entry within 7 days before results; no entry with PSX inquiry in last 30 days; avoid ex-date inside the hold.", "Bear: 31% win, -2.2% (my setups) / 0% win, -9.1% (10 trades). Pre-results: 23-28% win, -2.4 to -3.5%. Inquiry: 18% win, -6.4%.", "<b>Mandatory</b>"],
 ["7", "<b>EXIT / AVOID alerts</b>: Bearish Engulfing, Bearish Expansion Breakdown, MACD+EMA200 Bearish, Evening Star; close below a 2+-tested support.", "Stock lags KSE-100 over next 20 days in 58-72% of cases, by -1.4% to -3.6%.", "SELL / avoid"],
 ["8", "<b>Results</b>: never buy after a results-day jump; treat a big results drop as sell.", "After +5% reaction: -2.6% vs KSE in 20d; after -5%: -1.8% (keeps falling).", "Avoid chasing"],
 ["9", "<b>Downgrade</b> stand-alone: Bullish Engulfing, Level Break Out, High Tight Flag, OBV+MFI, Phase D, Spring, PASL-type volume dry-up.", "2025-26: -0.7%, -7.5%, -3.4%, 0.0%, -1.1 to -1.6%, -2.8%, 0.0% per trade.", "Context only"],
 ["10", "<b>Stock selection</b> by persistent traits (sector, index link, results sensitivity), not by 'follows technicals'. Prefer breakouts in stocks whose sector lags a healthy KSE-100.", "Sector-lag 51% win, +4.2% vs sector-leading 36%, +0.4%. Index-followers poor for patterns (+0.5%).", "Selection"],
], widths=[8 * mm, 58 * mm, 76 * mm, 28 * mm], shade={1: "g", 2: "g", 6: "w", 9: "b"})

story.append(PageBreak())
# ---------------------------------------------------------------- method
P("3. Data, universe and method", H1)
table([
 ["Item", "Detail"],
 ["Daily prices", "SCS chart feed (chart.scstrade.com), 238 symbols, 30-Nov-2021 to 01-Dec-2026, 251,243 bars. Archived compressed in Turso psx-data-capture.research_archive."],
 ["Hourly prices", "SCS 60-min bars, 216 symbols, Sep-2024 to Dec-2026, 768,358 bars; 4h bars built as 2 per session."],
 ["Indices", "KSE 100, KMI 30, KSE ALL (SCS), 5 years."],
 ["Corporate calendar", "SCS board meetings: 10,453 rows / 230 symbols with period, EPS, dividend, bonus, right, ex-date, PSX sector."],
 ["Announcements", "Investify sitemaps: 23,639 announcement URLs (Jul-2025 to Dec-2026); 913 titles categorised (62 PSX inquiries, 46 material information, 97 insider, 177 results...). Facts only, research use (logged in docs/SOURCE_PERMISSION_LOG.md)."],
 ["Macro", "Brent crude (FRED DCOILBRENTEU); SBP MPC decisions 2022-26 (2025-Apr 2026 verified, earlier from memory)."],
 ["Liquidity", "Final runs: 60-day median turnover &gt;= Rs 0.5M at signal time (231 stocks); earlier runs Rs 2M (138 stocks)."],
 ["Trade simulation", "Entry next open; skip if locked at +10% upper circuit; stop -10%, target +20%, max 20 sessions (stop checked first); 0.35% round-trip cost; cash dividends paid in the hold credited (face value Rs 10)."],
 ["Noise removal", "KSE-100 BEAR (close &lt; EMA50 &lt; EMA200); results board meeting in next 7 days; announced ex-date in next 28 days; PSX unusual-movement inquiry in prior 30 days (Jul-2025+). Only information known at the signal close is used."],
 ["Out-of-sample", "Filter combinations chosen on 2022-24 (train), reported once on 2025-26 (test). Per-stock traits compared 2022-24 vs 2025-26."],
], widths=[32 * mm, 138 * mm])
P("Definitions used throughout: <b>win</b> = trade closed with net profit; <b>avg/trade</b> = mean net return per trade after costs; "
  "<b>PF</b> (profit factor) = gross gains / gross losses; <b>vs KSE</b> = stock return minus KSE-100 return over the same days.", SM)

# ---------------------------------------------------------------- PASL / 6-month fingerprints
P("4. Starting point: daily report review and the PASL post-mortem", H1)
P("The 1-Dec daily report's top bullish names (DLL, AKBL, BAFL, FCCL...) were reviewed against live charts. DLL: Wyckoff accumulation "
  "valid, but 'Bullish Expansion Confirmed Breakout' premature (still under 47-48 resistance). Report issues noted: empty page 4, stale "
  "June CONFIRMED chart patterns, PTC duplicated, all Wyckoff READY scores fixed at 70.")
P("PASL (2.4 to 14 in six weeks, Oct-Nov 2026): visible before the move - year-long base, Bollinger/Keltner squeeze, spring below the base "
  "low (10-13 Oct), volume dry-up. At the breakout (14-15 Oct): 41x relative volume, CMF flip, Aroon 100. Money-flow oscillators (CMF/MFI/EFI) "
  "lagged. PASL is a NON-COMPLIANT stock and may sit outside the scan universe.")
table([
 ["Test", "Result"],
 ["Squeeze + spring + volume-surge breakout (Jun-Nov 2026, 238 stocks)", "Full pattern: 9 scored trades, 44% win, +28.7% avg (PASL +263%, TPLT +28%) - fat-tailed, median trade negative."],
 ["Fingerprint miner, 6 months, +30%/20d target", "Top rules (gap-up + EMA stack + upper circuit) hit 70-80% in test window; 89/100 'survived' = regime artefact (Oct-2026 small-cap rally)."],
 ["Same, +20% target", "Best: gap-up + EMA stack + 5% day 80% hit, 86% trade win, +15.7% (7 trades). 'Volume dry-up + ROC5&gt;10% + price&lt;10' caught PASL (85% hit, 6 trades)."],
 ["Full Jun-Nov period for the '80%' rules", "Win rates fell to 36-64%; losses clustered 2-25 Sep 2026 during a -7% market selloff (breadth 24%)."],
], widths=[62 * mm, 108 * mm], shade={4: "b"})

# ---------------------------------------------------------------- 5-year fingerprints
P("5. Five-year fingerprint miner (train 2022-24, test 2025-26)", H1)
P("Base rate: 19% of liquid stock-days rise 20% within 20 days. 40 boolean signs, all 1-3 sign combinations searched on train, re-scored on test.")
table([
 ["Fingerprint", "Trades", "Win", "Avg/trade", "Verdict"],
 ["Squeeze breakout (ATR contracting + 40d high + 5% day)", "69", "55%", "+4.6%", "Best long-run fingerprint"],
 ["Inside-day continuation (higher low + 5% day + inside day)", "109", "50%", "+4.0%", "Works except in selloffs"],
 ["Ignition (gap up + EMA stack + upper circuit)", "373", "42%", "+1.7%", "Reaches +20% often but reverses"],
 ["PASL-type (volume dry-up + ROC5&gt;10% + price &lt; Rs10)", "301", "36%", "0.0%", "No edge - PASL was a one-off"],
], widths=[78 * mm, 18 * mm, 16 * mm, 22 * mm, 36 * mm], shade={1: "g", 4: "b"})

# ---------------------------------------------------------------- integrated backtest
P("6. Integrated realistic backtest of our own setups", H1)
P("Five entry fingerprints x six context filters. Filter combination chosen on 2022-24, reported on 2025-26. Final run at Rs 0.5M liquidity (224 stocks, 1,252 executable trades).")
table([
 ["Setup", "Filters chosen on train", "Train (2022-24)", "Test no filter", "<b>Test with filters</b>", "PF", "5-slot CAGR / maxDD"],
 ["SQUEEZE", "no ex-date + no results", "33 tr, 52%, +5.1%", "40 tr, 68%, +7.4%", "<b>39 tr, 67%, +7.0%</b>", "3.41", "+32% / -3%"],
 ["INSIDE", "KSE ok + sector lag", "33 tr, 67%, +7.6%", "53 tr, 43%, +2.4%", "<b>34 tr, 47%, +3.6%</b>", "1.70", "+14% / -8%"],
 ["IGNITION", "KSE ok + sector lag + no results", "64 tr, 44%, +2.1%", "290 tr, 39%, +0.5%", "<b>133 tr, 47%, +2.5%</b>", "1.49", "+31% / -18%"],
 ["RELIEF", "sector lag + independent", "18 tr, 44%, -1.1%", "147 tr, 57%, +4.8%", "18 tr, 44%, +2.0%", "1.34", "+10% / -15%"],
 ["SPRING", "KSE ok + no results + indep.", "77 tr, 60%, +4.8%", "172 tr, 34%, -1.7%", "<b>55 tr, 27%, -2.8%</b>", "0.60", "-16% / -32%"],
], widths=[18 * mm, 34 * mm, 26 * mm, 25 * mm, 27 * mm, 12 * mm, 28 * mm], shade={1: "g", 5: "b"},
 note="Earlier Rs 2M run (204 stocks): SQUEEZE 61% / +4.6% PF 2.41; INSIDE 52% / +5.8% PF 2.30; IGNITION 43% / +1.8%; SPRING 36% / -0.9%. Portfolio simulation is simplified - treat CAGR as indicative.")
table([
 ["Single filter (all setups pooled, 2022-26)", "Pass: win / avg", "Fail: win / avg"],
 ["KSE-100 not BEAR", "43% / +1.4%", "<b>30% / -2.4%</b>"],
 ["Sector lagging KSE-100 by &gt;=3% (20d)", "45% / +1.7%", "41% / +0.8%"],
 ["No announced ex-date in next 28 days", "43% / +1.3%", "38% / 0.0%"],
 ["No results meeting in next 7 days (Rs 2M run)", "46% / +1.9%", "<b>28% / -2.4%</b> (watchlist 23% / -3.5%)"],
 ["Stock correlation to market &lt; 0.5", "45% / +2.1%", "44% / +1.4%"],
], widths=[80 * mm, 45 * mm, 45 * mm])

story.append(PageBreak())
# ---------------------------------------------------------------- market / sector / macro
P("7. Market, sector, oil, interest rates and crisis periods", H1)
P("7.1 KSE-100 regime (real index, 5 years)", H2)
table([
 ["KSE-100 at signal", "Share of days", "Trades", "Win", "Avg/trade"],
 ["BULL (close &gt; EMA50 &gt; EMA200)", "62%", "493", "46%", "+2.8%"],
 ["CHOP", "22%", "48", "42%", "+2.0%"],
 ["BEAR (close &lt; EMA50 &lt; EMA200)", "16%", "10", "<b>0%</b>", "<b>-9.1%</b>"],
], widths=[60 * mm, 25 * mm, 25 * mm, 25 * mm, 35 * mm], shade={3: "b"})
P("Market-stress blocking (2+ days in a week with &lt;15% of stocks up) did <b>not</b> help: signals during stress won 57% (+3.3%) vs 44% normal. "
  "A stock breaking out while the market is falling shows genuine strength.", B)
P("7.2 Sector vs index", H2)
table([
 ["Stock's sector vs KSE-100 over prior 20 days", "Trades", "Win", "Avg/trade"],
 ["Sector LAGGING by 3%+", "278", "51%", "+4.2%"],
 ["In line", "185", "40%", "+1.0%"],
 ["Sector LEADING by 3%+", "88", "36%", "+0.4%"],
], widths=[85 * mm, 25 * mm, 25 * mm, 35 * mm], shade={1: "g", 3: "b"})
P("Best combined filter (KSE not bear + sector lagging + no ex-date): SQUEEZE 24 trades 62% / +7.4% (2025: 89% win, 8/9); INSIDE 56 trades 62% / +7.5%; IGNITION 185 trades 49% / +3.5% - improvement held 2024, 2025, 2026.", SM)
P("7.3 Sectors confirmed by price behaviour (excess-return correlation within sector)", H2)
P("Refinery 0.55 (ATRL, NRL, PRL, CNERGY); Steel 0.27; Pharma 0.25; E&amp;P 0.24; Cement 0.22; Textile 0.19; Bank 0.17; Tech 0.14; Fertilizer 0.13; Power/OMC 0.10-0.11; Autos 0.01 (not a real group in this data).", B)
P("7.4 Oil (Brent)", H2)
P("Next-day sensitivity to +1% Brent: Cement -0.053%, Steel -0.045%, E&amp;P +0.048% vs market. Priced in within one session - "
  "a 10-day Brent move does not predict the next 10 days (correlation ~0). Background context only, not a trigger.", B)
P("7.5 SBP monetary-policy decisions (35 decisions: 8 cuts, 9 hikes, 18 holds)", H2)
table([
 ["Sector (vs market)", "5 days BEFORE a cut", "10 days AFTER a cut", "10 days AFTER a hike"],
 ["Banks", "-0.6%", "<b>+3.9%</b>", "+0.9%"],
 ["Cement", "<b>+2.0%</b> (front-runs)", "+0.5%", "-1.2% (before hike)"],
 ["Pharma / Chemicals / Textile", "+2.1% to +4.3%", "mixed", "-"],
 ["Refinery / E&amp;P", "-", "+3.6% to +5.0%", "+2.9% to +5.2%"],
], widths=[50 * mm, 40 * mm, 40 * mm, 40 * mm],
 note="Banks rose after cuts (bond gains + market lift outweigh margin squeeze). Signals within 7 days of an MPC decision did slightly worse (squeeze 48% vs 58% win). 2022-24 decision dates are unverified.")
P("7.6 India-Pakistan crisis, Apr-May 2025", H2)
table([
 ["Date", "Event", "Market (liquid median)", "Stocks up"],
 ["22 Apr 2025", "Pahalgam attack", "+0.2%", "53%"],
 ["24-30 Apr", "Escalation", "-2.6%, -3.4%, -3.6%", "3-15%"],
 ["7-8 May", "Strikes / exchanges", "-5.2%, -9.3%", "0%"],
 ["12 May", "First session after ceasefire", "<b>+10.0%</b>", "100%"],
], widths=[28 * mm, 52 * mm, 50 * mm, 40 * mm])
P("Signals in the build-up (10 Apr-2 May): 3 wins / 6 losses (SSGC, EPQL, PAEL, SNGP, NML, MACTER). Ceasefire-day ignitions: 15 signals, 8 hit +20% "
  "(MLCF, DGKC, DCL, PIL, NBP, NATF, BAPL) - led by index-followers. This is the origin of the RELIEF-DAY rule.", B)

story.append(PageBreak())
# ---------------------------------------------------------------- events
P("8. Company events: results, ex-dates and announcements", H1)
P("8.1 Calendar events inside the holding window (551 trades, 5 years)", H2)
table([
 ["Event in the 20-day hold", "Trades", "Win", "Avg/trade"],
 ["None", "409", "47%", "+2.9%"],
 ["Results, EPS better than last year", "56", "45%", "+2.6%"],
 ["Results, EPS not comparable", "31", "39%", "+1.8%"],
 ["Results, EPS worse", "29", "38%", "+0.4%"],
 ["Ex-date (dividend / bonus / right) - unadjusted prices", "23", "<b>26%</b>", "<b>-1.7%</b> (ignition 15%, -4.1%)"],
], widths=[85 * mm, 25 * mm, 25 * mm, 35 * mm])
P("Confirmed: EPQL -26% on 25-Apr-2025 = ex-date of a 75% cash dividend; CSIL -11% on 19-Jan-2026 = 38% rights ex-date. Several crashes came on <b>good</b> results days (ALTN, PREMA, AKDSL, SSGC) - sell the news.", SM)
P("8.2 Announcements before the signal (Investify titles, our setups, Jul-2025+, 415 trades)", H2)
table([
 ["In the 30 days before the signal", "Trades", "Win", "Avg/trade"],
 ["PSX unusual-movement inquiry", "11", "<b>18%</b>", "<b>-6.4%</b>"],
 ["Material information", "11", "45%", "+5.3%"],
 ["Results already announced", "29", "48%", "+4.0%"],
 ["Insider transactions", "17", "35%", "-2.0%"],
 ["None of these", "~386-404", "37-39%", "0.0 to +0.5%"],
], widths=[85 * mm, 25 * mm, 25 * mm, 35 * mm], shade={1: "b", 2: "g", 3: "g"})
P("Breakouts with zero announcements during the hold won only 28% (-2.0%) vs 49-51% (+3.6 to +4.8%) when company news followed - moves without a reason tend to fail.", SM)
P("8.3 Failed trades checked against your snapshots", H2)
table([
 ["Stock", "Crash", "Cause found", "Type"],
 ["ASTL", "25-Sep-2025 -10%", "FY25 loss, revenue -58.5% (24-Sep)", "Bad results"],
 ["SNBL", "22-Oct-2025 -9.1%", "Q3 EPS -47.9% same day", "Bad results"],
 ["TRG", "13-May-2026 -7.4%", "Supreme Court dismissed appeals (12-May)", "Legal"],
 ["KEL", "10-Feb-2026 -8.4%", "CEO resigned 6-Feb; insider sell", "Management"],
 ["AGL", "29-Jan-2025 -7.9%", "Signal on M&amp;A news (24-Jan), faded", "Sell the news"],
 ["SSGC", "6-May-2025 -9.9%", "Results meeting notice + war week", "Pre-results + market"],
 ["PIM / MDTL / 786", "Sep-2026 / Apr-2026 -10%", "PSX inquiry then results meeting", "Inquiry"],
 ["EPQL", "25-Apr-2025 -26%", "75% cash dividend ex-date", "Ex-dividend (not a real loss)"],
 ["JSBL", "8-Jul-2025 -7.1%", "No announcement found", "Unexplained"],
], widths=[28 * mm, 36 * mm, 70 * mm, 36 * mm])
P("8.4 Results event study (2,677 meetings daily; 1,538 hourly)", H2)
table([
 ["Measure before results", "Big +reaction", "Big -reaction", "Neutral"],
 ["10-day abnormal return", "+2.2%", "+1.5%", "-0.2%"],
 ["5-day volume vs normal", "1.15x", "1.09x", "0.89x"],
 ["Day -1 abnormal (hourly)", "+0.9%", "+0.3%", "+0.2%"],
], widths=[60 * mm, 37 * mm, 37 * mm, 36 * mm])
P("A pre-results run-up with volume predicts a big move, not its direction. Small directional leak: EPS-better stocks rose +0.9% vs market in the prior 10 days, EPS-worse fell -0.5%. "
  "Post-results: buying the next open after a +5% reaction lost -2.6% vs KSE in 20 days; after -5% the stock fell a further -1.8%.", SM)

story.append(PageBreak())
# ---------------------------------------------------------------- live scanners
P("9. The app's 12 automated scanners (replayed 5 years, 231 stocks)", H1)
P("Replayed point-in-time (23,146 signals). GP-Evolved not testable (trained models live in the DB). Wyckoff 1.0 uses a daily-BB proxy for the live 4h component; Wyckoff 2.0 thresholds were fitted on data to Jan-2025.", SM)
table([
 ["Scanner (BULL)", "2022-24 avg (n)", "<b>2025-26 avg (n)</b>", "2025-26 win", "Verdict"],
 ["Wyckoff 1.0 READY", "+1.2% (361)", "<b>+1.5%</b> (459)", "46%", "Best single"],
 ["Morning Star", "+0.1% (138)", "+1.1% (164)", "43%", "Weak +"],
 ["Wyckoff 2.0 Potential Breakout", "+1.1% (57)", "+0.9% (61)", "54%", "Weak +"],
 ["Wyckoff 2.0 Advanced Accumulation", "0.0% (92)", "+0.9% (137)", "47%", "Weak +"],
 ["MACD+EMA200 Bullish", "+1.4% (153)", "+0.7% (349)", "46%", "Weak +"],
 ["Bullish Expansion Confirmed Breakout", "+3.1% (335)", "+0.7% (418)", "42%", "Decayed"],
 ["OBV+MFI BUY", "+2.3% (130)", "0.0% (187)", "45%", "No edge now"],
 ["Wyckoff 2.0 Strong Accumulation", "+0.7% (390)", "-0.5% (461)", "39%", "No"],
 ["Phase D A+ PRIME / STANDARD", "+1.2 / +1.7%", "-1.1 / -1.6%", "33-36%", "No (alone)"],
 ["Bullish Engulfing BUY", "+0.2% (808)", "<b>-0.7%</b> (874)", "38%", "No"],
 ["Bulkowski High Tight Flag", "+2.3% (23)", "-3.4% (27)", "33%", "No"],
 ["Level Break Out (resistance)", "-1.9% (7)", "<b>-7.5%</b> (7)", "14%", "No"],
 ["Cup w/ Handle, Pipe/Broadening Bottom, 3-Line Strike, Engulfing+Star", "small n", "small n", "-", "Insufficient data"],
], widths=[62 * mm, 28 * mm, 28 * mm, 20 * mm, 32 * mm], shade={1: "g", 10: "b", 12: "b"},
 note="All BULL signals pooled: +0.7%/trade, 44% win (Rs 0.5M universe). Noise effect pooled: KSE ok +0.8% vs -0.4%; PSX inquiry fail 18% win, -5.7%.")
table([
 ["Scanner PAIR (same stock, &lt;=5 days, clean)", "Trades", "Win", "Avg", "<b>2025-26 avg</b>"],
 ["Phase D A+ PRIME + Wyckoff 1.0 READY", "61-89", "57%", "+4.6 to +5.6%", "<b>+3.6 to +4.1%</b>"],
 ["MACD+EMA200 + Wyckoff 1.0 READY (Rs 2M)", "121", "56%", "+3.2%", "+2.9%"],
 ["Morning Star + Wyckoff 1.0 READY (Rs 2M)", "56", "50%", "+2.6%", "+3.7%"],
 ["MACD+EMA200 + Morning Star", "21", "48%", "+4.1%", "+2.7%"],
 ["Phase D STANDARD + Wyckoff 1.0 READY", "11", "64%", "+5.4%", "+2.4%"],
 ["Any pair including Bullish Engulfing", "-", "34-48%", "-1 to -4%", "mostly negative"],
 ["Phase D + Wyckoff 2.0; Expansion + Morning Star / Level Break", "-", "14-25%", "-3 to -5%", "negative"],
], widths=[72 * mm, 18 * mm, 16 * mm, 30 * mm, 34 * mm], shade={1: "g", 6: "b", 7: "b"})
table([
 ["BEAR scanner (exit/avoid)", "Lags KSE-100 next 20d", "Avg vs KSE"],
 ["Bearish Engulfing SHORT", "63-64%", "-3.6% raw / -0.5% clean"],
 ["Bearish Expansion Confirmed Breakdown", "59-69%", "-2.8% / -1.1%"],
 ["MACD+EMA200 Bearish", "64-66%", "-1.4% / -2.5%"],
 ["Evening Star", "57-68%", "-2.4%"],
 ["Wyckoff 2.0 Failed Accumulation", "57-58%", "-0.8% / +0.4% (not useful)"],
], widths=[70 * mm, 50 * mm, 50 * mm])

# ---------------------------------------------------------------- stock profiles
P("10. Stock behaviour profiles and within-stock consistency", H1)
table([
 ["Trait (2022-24 vs 2025-26 rank correlation)", "Persistence", "Use"],
 ["Follows its sector", "<b>0.83</b>", "Yes"],
 ["Follows the KSE-100", "<b>0.60</b>", "Yes"],
 ["Reacts strongly to results", "<b>0.51</b>", "Yes"],
 ["Rises on KSE down-days", "0.33", "Weak"],
 ["Trend-signal follow-through / RSI reversion", "0.01 / 0.15", "<b>No</b>"],
 ["Same stock + same live scanner (1,061 pairs)", "+0.01", "<b>No</b>"],
 ["Same stock, all scanners (171 stocks)", "-0.10", "<b>No</b>"],
], widths=[95 * mm, 35 * mm, 40 * mm], shade={5: "b", 6: "b", 7: "b"})
table([
 ["Group (by 2022-24 scanner results)", "Stocks", "2022-24 avg", "2025-26 avg"],
 ["Best 20% ('followed technicals')", "26", "+5.9%", "+0.6%"],
 ["Middle", "25", "+1.3%", "+0.4%"],
 ["Worst 20% ('did not follow')", "26", "-3.5%", "+0.3%"],
], widths=[80 * mm, 25 * mm, 32 * mm, 33 * mm])
table([
 ["Profile", "Stocks"],
 ["Follow KSE-100 (rise on only 3-9% of index down-days)", "LUCK, DGKC, MLCF, FCCL, CHCC (cement); PSO, PPL, OGDC (oil &amp; gas); MUGHAL, NML"],
 ["Move against the index (up on 27-37% of index down-days)", "STL, BLUEX, TPLT, TRSM, CWHC, SBL, SITC, KML, SAIF, DSIL, ZUMA, QTECH"],
 ["Strict sector followers", "PRL, NRL, ATRL (refinery); OGDC, PPL (E&amp;P); PACE, LOADS, TBL, WAVESAPP"],
 ["Own path (ignore sector)", "ENGROH, AKDSL, STL, KEL, TPLT, PTC, SBL, IMS, JSBL, BML, CWHC, SYS"],
 ["Results-driven (2-2.5x normal move)", "FCL, EPQL, TGL, FCEPL, AGTL, NCPL, NPL, SPEL, GLAXO, AKBL, NATF, KEL"],
 ["Results-quiet", "ALAC, QTECH, OGDC, DFML, MCB, UNITY, DFSM, FDPL, STPL, IMS, PASL, PIAHCLA"],
 ["Scanners worked in BOTH periods (sector-driven)", "Banks: UBL (+10.4%), BOP, AKBL, MCB, NBP, SNBL, BAHL, ABL; Fertilizer: FFC, AGL; PNSC, TGL, DSIL, BCL"],
 ["Scanners failed in BOTH periods", "Tech: TRG, QTECH, TELE, OCTOPUS; Steel: AGHA; small caps CJPL, DWSM, OBOY, BBFL, CLOV, KOHE, MIRKS"],
], widths=[62 * mm, 108 * mm])

story.append(PageBreak())
# ---------------------------------------------------------------- support zones
P("11. Support-zone research (your 1h / 4h / daily setup)", H1)
P("<b>Corrected definition (v2)</b>: close below EMA50 on the timeframe; close in the bottom 35% of its 3-month low-high range; price inside "
  "accumulation zones = runs of &gt;=10 consecutive closes within a 2% band, ended 3+ sessions ago within 90 days; tested &gt;=2 times (zones &gt;=5 days apart; daily &gt;=1). "
  "v1 (any cluster) wrongly marked PSO/UBL (mid-range, 49-63%) - their true support is lower (PSO 340-348, UBL 400-415); KOHE (26%, 5 tests) and SNGP (16-21%, 4 tests) are genuine.", B)
table([
 ["Buy directly at support (noise removed)", "Events", "Trade win", "Avg/trade", "vs KSE 20d"],
 ["1h support (2+ tests)", "853", "42%", "<b>-0.35%</b>", "-1.5%"],
 ["4h support (2+ tests)", "166", "37%", "<b>-1.09%</b>", "-2.3%"],
 ["1d support (2+ tests)", "43", "42%", "-0.62%", "-1.8%"],
 ["Comparison: below EMA50, mid-range (1h / 4h / 1d)", "1,468 / 1,564 / 2,279", "46-48%", "+1.3% / +1.6% / +0.6%", "~0%"],
 ["Multi-TF confluence 1h+4h / all three", "92 / 7", "38% / 0%", "-2.0% / -7.6%", "-2.1% / -2.9%"],
 ["+ Phase D PRIME / OBV+MFI / MACD (best partners)", "9 / 17 / 59", "41-56%", "+1.2% / +0.9% / +0.7%", "-"],
], widths=[62 * mm, 30 * mm, 22 * mm, 32 * mm, 24 * mm], shade={1: "b", 2: "b", 5: "b"})
table([
 ["Support + CONFIRMATION (entry next open)", "Trades", "Win (-10% stop)", "<b>Avg (-10% stop)</b>", "Avg (stop = support -1%)", "Same trigger, no support"],
 ["Daily close back above EMA50", "209", "54%", "<b>+2.4%</b>", "+2.3%", "+0.1% / +0.5%"],
 ["  ... support tested 2+ times", "23", "52%", "<b>+3.9%</b>", "<b>+4.4%</b>", "-"],
 ["Close above 20-day high", "485", "48%", "+1.3%", "<b>+2.2%</b> (52% win)", "+0.9% / +1.5%"],
 ["4h close back above EMA50", "362", "45%", "+1.0%", "+1.2%", "+0.8% / +1.3%"],
 ["1h close back above EMA50", "1,204", "41%", "-0.2%", "-0.5%", "+0.8% / +1.4%"],
 ["Squeeze breakout from the zone", "3", "-", "-", "-", "too rare"],
], widths=[50 * mm, 15 * mm, 22 * mm, 25 * mm, 30 * mm, 28 * mm], shade={1: "g", 2: "g", 5: "b"})
table([
 ["Period", "Daily EMA50 reclaim", "20d breakout (support stop)", "4h reclaim"],
 ["2022 - Jun 2025", "+4.0% (142)", "+4.1% (222)", "+3.2% (106)"],
 ["Jul 2025 - Nov 2026", "<b>-1.1%</b> (67)", "+0.6% (263)", "+0.1% (256)"],
], widths=[45 * mm, 42 * mm, 45 * mm, 38 * mm], shade={2: "w"},
 note="Support-based setups are regime-dependent: they worked when markets mean-reverted from lows, and faded in the momentum-led market since mid-2025.")

# ---------------------------------------------------------------- benchmark + current
P("12. Benchmark and portfolio reality check", H1)
table([
 ["Strategy", "Period", "CAGR", "Max drawdown"],
 ["KSE-100 buy &amp; hold", "Jun-2022 to Dec-2026", "+37%", "-23%"],
 ["KSE-100 buy &amp; hold", "2025-26", "+25%", "-23%"],
 ["Top-10 index-follower basket, hold", "2025-26", "+19%", "-33%"],
 ["Same basket only in KSE BULL regime", "2025-26", "-3%", "-30%"],
 ["SQUEEZE, 5 slots (filtered)", "2025-26", "<b>+32%</b>", "<b>-3%</b>"],
 ["IGNITION, 5 slots (filtered)", "2025-26", "+31%", "-18%"],
 ["INSIDE, 5 slots (filtered)", "2025-26", "+14%", "-8%"],
], widths=[70 * mm, 45 * mm, 25 * mm, 30 * mm], shade={5: "g", 4: "b"})

P("13. Live outputs on 1 December 2026", H1)
bullets([
 "<b>Validated strategies scan</b>: SQUEEZE breakout - <b>SLGL</b> (16.34, +9.5%); IGNITION - FEM (15.73, +10%). Both also topped the app's daily report. No scanner pairs in the last 5 sessions. Exit/avoid alerts: ALTN, HIFA, PAEL, STCL, TRSM, UNITY (MACD bearish); DCL, LSECL, PASM (Bearish Engulfing).",
 "<b>Support Setup 2 (confirmed, buy candidates)</b>: NATF (daily EMA50 reclaim, stop 322.98, risk -3.2%); ITTEFAQ (reclaim, risk -5.9%); QUICE (20d breakout, stop too wide - skip or -10%).",
 "<b>Support Setup 1 (watchlist)</b>: KOHE, PREMA, GCWL, TOWL, SNGP, GDL, IMAGE (1h); POL, SNGP, KOHE (4h); IMAGE, POL, SNGP (daily). Wait for a daily close above EMA50.",
 "Fingerprint hot list (6-month model): FEM, SLGL, 786, LSECL, PIAHCLA, IMS - 4 of 10 report favourites confirmed.",
])

story.append(PageBreak())
P("14. Caveats and limits", H1)
bullets([
 "Sample sizes for the best rules are modest (20-90 trades in the test period). Keep validating as data accrues; do not size positions on any single rule.",
 "2022-23 were mostly bear/chop years - few signals from that period; 2024-26 was a strong bull market. Results may differ in a prolonged bear.",
 "Prices are not adjusted for dividends/bonus/rights; ex-date effects were handled by crediting cash dividends and by the ex-date filter. A fully adjusted price series would sharpen every test.",
 "Announcement coverage starts Jul-2025 and titles were collected only inside trade windows (913 of 23,639); pre-2025 inquiries/material news are not filtered.",
 "Wyckoff 1.0 lacked historical 4h bars (daily proxy); Wyckoff 2.0 thresholds saw data to Jan-2025; GP-Evolved untested; 2022-24 SBP dates unverified.",
 "Not modelled: FIPI/LIPI flows, broker/operator activity, IMF/budget events, short selling constraints, slippage beyond 0.35%.",
 "Portfolio CAGR figures use a simplified 5-slot simulation and are indicative only.",
])
P("15. Recommended next steps", H1)
bullets([
 "Merge branch claude/hy-caukfq so the new <b>Support Setups</b> section runs in the daily email; add a <b>Validated Strategies</b> section (squeeze, scanner pair, relief day, filters, exit alerts) from analysis/live_strategy_scan.py.",
 "Mark weak scanners as low-confidence in the daily report; promote Wyckoff 1.0 READY + Phase D PRIME pairs.",
 "Add a daily Investify announcement ingest (already approved script) so the PSX-inquiry filter works live.",
 "Build dividend/bonus-adjusted price history from the SCS calendar, then re-run all tests.",
 "Add FIPI/LIPI (SCS page available) as a market-regime input; run a parameter sweep for support zones; model broken support as resistance / sell signal.",
])
P("16. Files and reproducibility (branch claude/hy-caukfq)", H1)
table([
 ["Script / file", "Purpose"],
 ["analysis/fingerprint_miner.py", "Rule mining over 40 signs with walk-forward check"],
 ["analysis/integrated_backtest.py", "Realistic backtest of own setups x filters, train/test, portfolio"],
 ["analysis/scanner_signals.py, scanner_eval.py", "Point-in-time replay of 12 app scanners; noise/out-of-sample/combos/within-stock"],
 ["analysis/stock_profiles.py", "Per-stock index/sector/results/technical profiles"],
 ["analysis/support_zone_backtest.py, support_confirmation_test.py", "Support-zone tests (raw and confirmed)"],
 ["analysis/support_setups.py + daily_report_pdf.py", "Automated Support Setups section in the daily PDF"],
 ["analysis/live_strategy_scan.py", "Validated strategies on the latest session"],
 ["backend/scs_announcements.py", "SCS board-meeting/results/ex-date calendar fetcher"],
 ["analysis/research_archive.py", "Turso research_archive save/load (psx-data-capture)"],
 ["analysis/*_2026-12-01.csv / .txt", "Result tables referenced in this report"],
], widths=[75 * mm, 95 * mm])
P("All findings are statistical tendencies from historical data, not guarantees; they are research inputs for decision-making, not investment advice.", SM)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
SimpleDocTemplate(OUT, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=16 * mm,
                  title="PSX Backtesting Research Report", author="PSX Intelligence").build(story, onFirstPage=footer, onLaterPages=footer)
print("written", os.path.abspath(OUT))
