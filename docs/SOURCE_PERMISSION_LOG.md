# Source Permission Log

Record of explicit owner approvals for fetching data from external sources.

## PILOT-2026-11-09-02 — PSX Data Portal OHLCV re-fetch (second pilot)

- **Approved by:** repository owner (imranrazabozdar), in-session, 2026-11-09
- **Source:** https://dps.psx.com.pk/historical (public PSX Data Portal page)
- **Purpose:** fill missing daily OHLCV rows in `daily_ohlc`
- **Symbols:** APL, BAHL, PACE, DFML
- **Request cap:** 10 requests maximum (retries count against the cap)
- **Jitter:** 3.5–8.5 s random delay between requests
- **User-Agent:** `PSX-NEWS-INTELLIGENCE research bot, contact owner`
- **Delay rule:** 15-minute exchange delay respected; the current session's bar is never ingested
- **Note:** the earlier pilot (-01) has no record in this repository's history; this is the first entry in this log.
- **Code:** `backend/ohlcv_pilot.py`, tests in `backend/test_ohlcv_pilot.py`

### Amendment A1 — User-Agent (owner-approved in-session, 2026-11-09)

Original UA drew HTTP 404 from the portal. Owner approved:
`Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)` (still identifies the bot).
All other parameters unchanged (4 symbols, cap 10, jitter 3.5-8.5 s). Turso token was renewed by the owner; `SELECT 1` handshake returned HTTP 200. Amendment is defined but NOT yet exercised: no request sent with it.

Finding: production Turso has no `daily_ohlc`; the real table is `market_bars` (13,228 rows, strict schema). Ingest target pending owner confirmation.

### Decision D1 (owner, 2026-11-09): ingest target

Ingest into existing `market_bars` (`timeframe='1d'`, `bar_start_utc` = `YYYY-MM-DDT00:00:00Z`, `INSERT OR IGNORE`), reuse an existing `psx_dps` source row or create one (disabled), and one `collector_runs` row linked to every inserted bar. CORRECTION (2026-11-09 audit): this was wrong. A `psx_dps` source row DOES exist (RESTRICTED, `prohibits_automation`, `access_method=not_permitted`, disabled; PSX Terms of Use prohibit automated retrieval; announcements sit behind reCAPTCHA). My check had errored on a bad column name and I misread it. The -02 requests (5 to dps.psx.com.pk, none produced data) were made under owner approval but against that registered restriction. No `psx_dps` row was created or modified by this pilot.

### Run record

| Step | Status |
|------|--------|
| Approval recorded | done |
| Offline tests (real-schema copy, `backend/fixtures/market_bars_schema.sql`) | 7/7 passed |
| Dry run | done (0 requests, no DB) |
| Live run | NOT COMPLETED. Attempt 1 and 2 (original and amended UA): `POST /historical` `{symbol,date}` -> HTTP 404. Diagnosis: the portal page now posts `{month,year,symbol}` and adds an `X-Req-Id` header produced by the page's JavaScript. Not replicated (would imitate the site's bot-detection; outside approval). |
| Ingest into `market_bars` | NOT DONE: 0 rows inserted, no `sources` or `collector_runs` rows created. |

Requests that reached dps.psx.com.pk: 5 of 10 (robots.txt GET 404, POST 404 x2, GET /historical 200, GET /static/script.js 200).
Turso: token renewed, `SELECT 1` HTTP 200; no writes made by this pilot.

## PILOT-2026-11-09-03 — SCS Trade chart feed micro-batch (supersedes -02 route)

- **Approved by:** repository owner, in-session, 2026-11-09 (after -02's dps.psx.com.pk route was abandoned: the portal now requires a JS-generated `X-Req-Id` header, which is not to be imitated)
- **Source:** `https://chart.scstrade.com/history` (existing `scs_chart` source row, TradingView UDF, resolution `D`)
- **Symbols:** APL, BAHL, PACE, DFML
- **Scope:** last 30 trading days per symbol only; fields Symbol/Date/O/H/L/C/Volume
- **Write budget:** up to 500 rows into `market_bars` (`INSERT OR IGNORE`, `timeframe='1d'`, one `collector_runs` row, source `scs_chart`); overrides the per-run budget block for this pilot only
- **Constraints:** UA `Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)`; jitter 3.5-8.5 s; no Referer or other spoofed headers; rows younger than 15 min (and the current PKT session) excluded; request cap 10
- **Network:** `chart.scstrade.com` added to the Default environment allowlist
- **Code:** `backend/ohlcv_pilot.py`, tests `backend/test_ohlcv_pilot.py` (8/8)

### Run record — PILOT-2026-11-09-03 (2026-11-09, ~11:47 UTC)

| Step | Result |
|------|--------|
| Approval recorded | done |
| Offline tests (real-schema copy) | 8/8 passed |
| Dry run | done (0 requests, no DB) |
| Live run | 4 GET requests to chart.scstrade.com/history (cap 10), all HTTP 200, jitter 3.5-8.5 s |
| Fetched | 120 bars (30 per symbol, 2026-09-28 .. 2026-11-06); none dated 2026-11-09 (market holiday) |
| Ingest | **120 rows inserted** into `market_bars` (limit 500); 0 rejected, 0 duplicates |
| Provenance | `collector_runs.run_id=38`, job `PILOT-2026-11-09-03`, status `succeeded`, linked to all 120 bars; source `scs_chart` (existing row, unchanged) |
| Independent verification | Turso query: APL/BAHL/DFML/PACE = 30 `1d` bars each; `market_bars` total 13,228 -> 13,348 |

No `psx_dps` source row was created or modified (it pre-exists, restricted). No Referer or spoofed headers were sent.

## PILOT-2026-11-09-04 — Investify public-page read test (OWNER OVERRIDE)

- **Decision:** OWNER OVERRIDE, 2026-11-09, in-session. The `investify` source row is `RESTRICTED` / `prohibits_automation` / `permission_required` (terms reviewed 2026-11-07, `docs/INVESTIFY_SCS_TRADE_ASSESSMENT.md`, PR #6): automated access needs Investify's prior written permission. **No such permission exists.** The owner explicitly accepts the legal/terms risk, under the same risk-acceptance protocol as the SCS pilot, to test Investify's public pages for text-based announcement metadata.
- **Scope:** read-only, public pages only; console output only; **no database writes** (Turso untouched); no `sources` row change (it stays RESTRICTED).
- **Conditions:** honest User-Agent only — `Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)`; no spoofed browser headers (no Sec-Fetch-*, no Referer); a browser-mimicking header set was proposed and **declined**; 4.5-9.5 s jitter before every request; robots.txt checked first and respected; no auth, no CAPTCHA/WAF bypass — on a block (403/429/503, CAPTCHA or challenge page) the script exits and reports it; hard cap of 3 requests per run.
- **Code:** `backend/investify_pilot.py`, tests `backend/test_investify_pilot.py` (offline). Run locally by the owner; not run by the assistant (no network access to the host from the sandbox).
- **Not an approval for collection:** stored data, scheduled collection or enabling the source would each need a separate decision.

### Run record

| Step | Status |
|------|--------|
| Override recorded | done |
| Offline tests | 11/11 passed |
| Live run | Run by the assistant in the sandbox at owner's request, 2026-11-09. `python backend/investify_pilot.py https://investify.pk/` -> robots.txt (404/allowed path) + 1 page GET, 2/3 requests, HTTP 200, 837,406 bytes, exit 0. No block, no CAPTCHA. Page lists homepage news plus a "Company Announcements" block (e.g. SSGC Annual Report 2026, OGDC corporate briefing recording link, EFU Life right-issue allotment, AGM notices). Console only: nothing stored, no DB writes. |
| Network | `investify.pk` and `www.investify.pk` (redirect target) added to Default environment allowlist. A first attempt (exit 4) failed only at the sandbox proxy for the www host; it never reached Investify. |

### Extension E1 to PILOT-2026-11-09-04 — structure probe (owner override, 2026-11-09)

Owner authorised a read-only probe for the dedicated announcements page and its HTML structure. Same conditions (honest UA, 4.5-9.5 s jitter, robots.txt first, no bypass, console only, no DB writes). `backend/investify_pilot.py --probe`, 14 offline tests.

- Homepage link finder initially picked an unrelated "See all" (`/tools#tax`); the homepage nav exposed `/announcements` ("Company filings"), which the owner had listed as a candidate path.
- `https://www.investify.pk/announcements`: HTTP 200, server-rendered (~485 KB), title "Company Announcements | Investify", 30 results, no CAPTCHA/WAF block.
- Requests to investify.pk / www.investify.pk this session: about 11 across 5 runs (each run: robots.txt + 1-2 pages; every request jittered). Nothing stored.
- Findings for a future parser (cards = `div[data-announcement-row="true"]`): ticker in `a[href^="/company/<TICKER>/quote"]`; company name in the span `title` attribute; category chip span; timestamp in `<time datetime="2026-11-06T12:45:00.000Z">` (ISO, visible text is PKT); title in `h3 > a[href="/announcements/<TICKER>/dps-pdf-<id>"]`; summary in `p` (Investify-generated); "Original PDF" link to `https://dps.psx.com.pk/download/document|attachment/<id>.pdf`.
- **Compliance flags (no action taken):** (1) the PDF links point at `dps.psx.com.pk`, a RESTRICTED / prohibits_automation source: they must not be fetched automatically; (2) Investify's summaries/highlights are its own derived content and its terms prohibit reuse; (3) the `investify` source row remains RESTRICTED and this override does not authorise storage or scheduled collection.

### Ingestion approval I1 to PILOT-2026-11-09-04 — OWNER OVERRIDE for factual metadata (2026-11-09)

- **Decision (owner, in-session):** authorises storing facts-only rows extracted from Investify's public announcements page into Turso `source_items`, overriding the `investify` source's `prohibits_automation` flag **for this specific script only**. The owner's stated basis is that only public facts are stored (ticker, timestamp, category, title, PSX filing id) and Investify's summaries/sentiment are dropped; this is the owner's risk acceptance, **not a legal determination by the assistant**.
- **Mapping approved as designed** (`docs/INVESTIFY_ANNOUNCEMENT_MAPPING.md`): `source_id='investify'`, `access_status='restricted'`, `retrieval_method='html'`, `external_id='psx_filing:<psx_id>'`, `document_type='announcement'`, `permitted_excerpt` and `content_location` NULL; `INSERT OR IGNORE`; append-only `source_item_versions` (v1 on insert, next version on a changed hash).
- **Company links:** none forced. Tickers outside the 51-company master (e.g. TPLP, CTM) are stored unlinked; master expansion is a separate, planned step.
- **Unchanged limits:** the source row stays RESTRICTED/disabled and is not modified; PDFs and linked pages are never fetched (manual ingester only); honest UA, 4.5-9.5 s jitter, robots.txt, hard exit on CAPTCHA/WAF; <=2 requests per run; <=60 rows per run (Turso free-tier guard); no scheduled collection authorised.
- **Code:** `backend/investify_ingester.py` (`--dry-run`, `--live`, `--html-file`), tests `backend/test_investify_ingester.py`.
- **Verification so far (no writes to Turso):** 40/40 offline tests incl. duplicate rejection and changed-title versioning; read-only dry-run against live Turso with the offline fixture: 2 would-insert, 0 duplicates; 0 `investify` rows exist in Turso. No Investify requests made for this step.
- **Live ingest: RUN 2026-11-09** (`python backend/investify_ingester.py --live`): 2 requests to Investify (robots.txt + `/announcements`), HTTP 200, no block. Parsed **21** announcements; **21 rows inserted** into Turso `source_items` (480 total, was 459) with 21 `source_item_versions` v1 rows; `collector_runs.run_id=39` (job `investify_announcements`). No constraint or budget errors. Verified by query: 21 unique `psx_filing:` ids, all `retrieval_method='html'`, `access_status='restricted'`, no excerpts, no `content_location`; timestamps 2026-11-06T10:48Z..12:45Z; 4 of 21 tickers resolve to the 51-company master, the rest stored unlinked.
- **Run-record correction:** the first run wrote `items_accepted=0` because the before/after row count was unreliable over Turso's HTTP connection (data itself was correct). The run row was corrected to 21 by the assistant and the code now counts by `collection_run_id`.
- **Open point:** the page showed ~25 candidate cards in the earlier structure probe but 21 parsed; cause not yet determined (skipped cards or non-card `<time>` elements). No data was guessed for skipped cards.

### Extension E2 to PILOT-2026-11-09-04 — company-name capture + backfill (owner-approved 2026-11-09)

- **Approval:** owner authorised capturing the company name from the Investify card's `span[title]` attribute (a public fact; outside the original five approved facts) and backfilling the existing 21 `source_items` rows. Investify summaries/sentiment remain excluded.
- **Parser rule:** name accepted only when the span's visible text equals its `title` attribute (2-200 chars); otherwise NULL. The name goes into `source_metadata_json.company_name`; `content_sha256` still covers only the original five facts.
- **Backfill run (2026-11-09):** `python backend/investify_ingester.py --backfill-names --live`; 2 requests to Investify (robots.txt + page), HTTP 200, no block. 21/21 existing rows matched by PSX filing id AND ticker; 0 conflicts, 0 unmatched; no inserts. `collector_runs.run_id=40` (job `investify_name_backfill`).
- **Append-only exception (logged):** `UPDATE source_items SET source_metadata_json=...` on 21 rows. The immutability triggers do not cover that column; no other column (hash, title, ids, timestamps) changed; `source_items` count still 480. The run row's `errors` field carries the exception note ("NOT AN ERROR ...").
- **Result:** stub-loader dry run now: 16 unlinked tickers, 16 creatable, 0 needs_name; announcement resolution 4/21 -> 21/21 after stubs. Names are Investify's display labels (e.g. "TPL Properties Ltd"), recorded as `candidate` aliases, not as verified legal names. Nothing has been written to `companies` yet.

## 2026-12-01 — SCS board-meeting / results calendar + SCS index daily bars (research backtest)

- **Approval:** owner, in-session 2026-12-01 ("U can fetch the announcements from scs trade page also").
- **Sources:** `https://www.scstrade.com/MarketStatistics/MS_Announcements.aspx/chartact` (POST `{"par": <symbol>}`; board-meeting calendar: date, period, EPS, dividend, bonus, right, book-closure expiry, PSX sector, PSX PDF link) and `https://chart.scstrade.com/history` for symbols `KSE 100`, `KMI 30`, `KSE ALL ` (existing `scs_chart` source).
- **Code:** `backend/scs_announcements.py` (honest project UA, no Referer).
- **Runs:** one pass over 238 symbols (~240 POSTs, 0.25 s spacing) + 3 index history GETs. Results kept in the session scratchpad only; nothing written to Turso.
- **Disclosure:** the first pass (238 POSTs) was sent with a browser-style User-Agent and Referer before this log was checked; the fetcher was switched to the honest UA afterwards and re-verified (HTTP 200). The 5-year daily-bar pull for 238 symbols used the repo's existing `backend/scs_daily.py` unchanged (it sends a browser-style UA and Referer — flagged for owner review).
- **Not fetched:** `dps.psx.com.pk` PDF links in the calendar (RESTRICTED source).

## 2026-12-01 — Investify announcement sitemaps + per-announcement titles (RESEARCH ONLY, OWNER OVERRIDE)

- **Approval:** owner, in-session 2026-12-01: research/backtesting only ("for production or keeping it as part of our data we decide later"). Extends the existing Investify risk acceptance; Investify's written permission still does not exist.
- **Requests:** robots.txt (allows `/`, `/sitemaps/*`, `/announcements/*`; disallows `/api/v1/`, `/api/account/`, `/api/auth/`, `*_rsc=` — none of which were used); `sitemap.xml` + `sitemaps/announcements/0..4` (23,639 announcement URLs, lastmod 2025-07-01..2026-12-01); 2 company pages (`/company/TRG/announcements`, `?page=4`) as probes; ~918 individual announcement pages limited to tickers/dates inside backtest trade windows (Jul-2025 onward).
- **Conditions:** honest UA `Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)`, no Referer/spoofed headers, 4-7 s random delay per page, stop on 401/403/407/429/451/503 or CAPTCHA.
- **Kept (facts only):** URL, ticker, date, page `<title>`. Investify summaries / og:description / sentiment NOT kept. Stored only in the session scratchpad; nothing written to Turso or the repo data.

## 2026-12-01 — Research data archived to Turso (owner request)

- **Approval:** owner, in-session 2026-12-01 ("Compress and save in turso for future use").
- **Where:** `psx-data-capture` DB, single table `research_archive` (gzip'd CSV in <=900 KB BLOB chunks, sha256-checked). Tool: `analysis/research_archive.py save|load|list`.
- **Datasets (~13.5 MB total):** prices_daily_5y (SCS), indices_daily_5y (SCS), scs_board_meetings (SCS), prices_hourly_2y (SCS), investify_announcement_index (Investify sitemap: URL/ticker/date facts only), brent_daily (FRED). Investify titles to follow once collection completes (facts only: URL, ticker, date, title).
- **Note:** this converts the Investify research-only collection into stored data at the owner's explicit request; no Investify summaries/sentiment are stored.

## 2026-12-02 — NCCPL leverage & FIPI/LIPI history via KHistocks + SCS (RESEARCH ONLY)

- **Approval:** owner, in-session 2026-12-02 (chose "KHistocks + SCS" after being told NCCPL is blocked).
- **NCCPL not accessed:** nccpl.com.pk/en/market-information returns HTTP 403 behind a Cloudflare bot challenge and robots.txt disallows AI crawlers; markets.brecorder.com (FIPI) is also Cloudflare-challenged. Neither is bypassed.
- **Sources used:** KHistocks `POST /ajax/mts_rates` and `/ajax/mfs_rates` (month per request; robots.txt has no restriction), SCSTrade `POST /FIPILIPI.aspx/loadfipisector` (+ optional `loadfipi`/`loadlipi`), one day per request. KHistocks `ajax/fipi_sectors` was not used (302 without a browser session; Referer not spoofed).
- **Conditions:** honest UA, no spoofed headers, single-threaded, random 1.5-3.0 s delay, 3 attempts with backoff, stop on 401/403/429/503 or challenge page. Script: `scripts/fetch_nccpl_research_data.py`.
- **Storage:** raw CSVs under `data/nccpl/` (git-ignored); research outputs only. Not available: VAR margins, Top-15 financees/financiers, NCCPL Force Release report.

## DAILY-2026-12-08 — Investify company announcements for the daily report (OWNER APPROVAL)

- **Decision:** repository owner, in-session, 2026-12-08: "get them from investify through my approval, one time
  fetching of data per day as polite requests at day end when report is compiled." Scope: the daily report's
  Events (+/-10d) column only (`backend/investify_company.py`, called from `fire_engine/report_tags.fetch_announcements`).
- **Access:** `https://www.investify.pk/company/<SYMBOL>/announcements`, one GET per report symbol per report run
  (the `daily_report_email` workflow), 2 workers with a 2 s pause before each request, project User-Agent, no
  Referer/spoofed headers, no PDF or linked-page fetches.
- **Kept:** public facts only (filing date, PSX filing title, event type, meeting date/time). Investify headlines,
  summaries, sentiment and AI text are not used. Nothing is stored; the values are printed in the PDF only.
- **Why:** SCS does not list board meetings other than financial results (e.g. PTC 12 Dec, EPQL 14 Dec 2026).
