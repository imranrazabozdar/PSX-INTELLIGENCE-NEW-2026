# Factor data availability check (PSX)

Date: 2026-12-04. Scope: data availability only. No backtests, no bulk downloads, no factor tests.
Not committed (owner will commit). Scratch samples: `/tmp/claude-0/-home-user-PSX-INTELLIGENCE-NEW-2026/5902a80b-3ad6-571c-8ce7-f8425445f905/scratchpad/jkp_sample/`.

## 1. Factor-by-factor status

Local data available: daily OHLCV for 538 symbols, 2021-09-20 to 2026-12-03, 531,441 rows, no duplicates, 0.35% zero-volume rows (`data/rotation/prices_full_universe.csv.gz`, verified). No shares outstanding, book equity, total assets, net income or revenue in the price file. Price-only factors need a market proxy (none is in the price file; an equal-weighted universe return can be built from it).

| # | Factor (JKP name) | Status | Inputs needed (per JKP definition) | Reason |
|---|---|---|---|---|
| 1 | Momentum 12-1 (`ret_12_1`) | Testable now | Monthly returns | Price only. Defined in JKP docs. |
| 2 | Short-term reversal (`ret_1_0`) | Testable now | 1-month return | Price only. |
| 3 | Low volatility (`rvol_21d`) | Testable now | Daily returns | Price only. |
| 4 | Low beta (`beta_60m`, `betabab_1260d`) | Testable now, with market proxy | Daily or monthly returns, market return | Needs an equal-weighted universe proxy (or KSE-100 history). |
| 5 | Idiosyncratic vol (`ivol_capm_21d`) | Testable now, with market proxy | Daily returns, market return | As for 4. |
| 6 | MAX (`rmax5_21d`, `rmax1_21d`) | Testable now | Daily returns | Price only. |
| 7 | 52-week high (`prc_highprc_252d`) | Testable now | Daily high, close | Price only (high column present). |
| 8 | Amihud illiquidity (`ami_126d`) | Testable now | Daily return, dollar volume | close x volume present. |
| 9 | Size (`market_equity`) | Testable after filling gap | Shares outstanding x price | No shares data. |
| 10 | E/P (`ni_me`) | Testable after filling gap | Net income, market equity | Partial proxy possible: TTM EPS / price (see gaps). |
| 11 | B/M (`be_me`) | Not testable | Book equity, market equity | No balance sheet. |
| 12 | Dividend yield (`div12m_me`) | Testable after filling gap | 12m dividends, market equity | Dividend field too sparse (see gaps). |
| 13 | Earnings surprise (`niq_su`, SUE) | Testable after filling gap | 8+ quarters of quarterly net income | EPS history partly present (see gaps); needs validation. |
| 14 | Revenue surprise (`saleq_su`), variant of row 13 | Not testable | Quarterly revenue | No revenue data. |
| 15 | ROE (`ni_be`) | Not testable | Net income, book equity | No book equity. |
| 16 | Asset growth (`at_gr1`) | Not testable | Total assets (1y change) | No balance sheet. |

Count, for the 15 factors in the brief (row 14 is a variant of row 13, not counted separately): 8 testable now (rows 1-8), 4 after a data gap (size, E/P, dividend yield, SUE), 3 not testable (B/M, ROE, asset growth).

JKP name checks: all 18 JKP names used above were confirmed in `factor_details.xlsx` (sheet `details`, column `abr_jkp`), and all 18 appear in the Pakistan (`pak`) file list in `availability.json`.

## 2. JKP Pakistan answer

**Yes, Pakistan is included.** Region code `pak`, classed as MSCI frontier.

Evidence (URLs actually read):
- https://data.jkpfactors.com/documents/Documentation.pdf: Pakistan / PAK / frontier in the country table (text p. 48 of the document).
- https://jkpfactors.com/ and /data: homepage describes 153 characteristics, 93 countries. The data page loads `public/availability.json`.
- https://data.jkpfactors.com/public/availability.json: `pak` has 156 factor files (`factors`), 141 portfolio files (`portfolios`), and `industry` gics.

Direct files downloaded and read (`python -I` with pyarrow in a scratch venv):

| File | Rows | Date range | Notes |
|---|---|---|---|
| `[pak]_[mkt]_[monthly]_[vw_cap].parquet` | 400 | 1992-09-30 to 2025-12-31 | n_stocks min 1, median 310, max 460; 455 in 2025-12 |
| `[pak]_[mkt]_[daily]_[vw_cap].parquet` | 7,976 | 1992-08-06 to 2025-12-31 | Daily market factor |
| `portfolios/[pak]_[ret_12_1]_[monthly]_[vw_cap].parquet` | 750 | 1994-02-28 to 2025-12-31 | Monthly |
| `portfolios/[pak]_[be_me]_[monthly]_[vw_cap].parquet` | 684 | 2006-08-31 to 2025-12-31 | Monthly |

Key limits:
- **Data ends 2025-12-31.** That is about 11 months before today, and before the local 2026 price window.
- **Free access, no WRDS needed** for the pre-computed files (homepage and `jkp-data` README). Rebuilding from source needs a WRDS subscription (`jkp-data` README).
- **License:** CC BY-NC 4.0 (link in the homepage footer). Non-commercial use only.
- Monthly and daily frequencies both exist for `pak`. Market and portfolio files are small (about 10-12 KB each).

Files were not used beyond reading their structure and coverage.

## 3. Repo fundamentals

- `backend/fundamentals.json`: a single snapshot (as_of 2026-08-30, source stockanalysis.com). Fields: pe, roe, div_yield, eps_growth. No history. Not usable for point-in-time factors.
- `board_meetings.csv` (scratchpad, SCS calendar, 10,453 rows, 230 symbols). Rows with meeting_date >= 2021: 5,046 (230 symbols, 811-889 per year).
  - Non-missing: eps_q 90.7%, eps_cum 90.8%, dividend 18.1%, ex_date 19.7%, pdf 30.9%, bonus 1.4%, right 0.8%.
  - Duplicates: 57 duplicate (symbol, period) rows; 5 exact duplicates of (symbol, meeting_date, period). Some rows are dated 1900 (outside the 2021+ filter).
  - Whether values are as-first-reported or revised: not verified. One row per announcement is the intent; the duplicates suggest revisions or errors.
- Turso, `psx-library-turso202601` (SELECT on sqlite_master, read-only): 14 tables: company_link, fetch_control, fetch_log, fetch_progress, library_probe, llm_quota_call, news_item, news_progress, news_rollup, price_daily, research_fact, sqlite_sequence, video_dating, video_source. **No financial tables.**
- Turso, `psx-data-capture-turso202601` (same query): one table, `research_archive`. **No financial tables.**
- `fundamental_engine/migrations/0010_baseline_snapshot.sql` defines the target design: `companies`, `source_items`, `financial_metrics` (period_end, period_type, metric, value, basis = reported/restated/calculated/estimated, source_item_id, recorded_at_utc). This is point-in-time capable by design. **Its row population was not checked** (not in either queried DB).
- `docs/COMPANY_MASTER_EXPANSION_PLAN.md` (doc-reported, not re-verified): company master of 67 companies in Turso (as of 2026-11-09), 0 ISINs, identifiers and aliases only, no fundamentals. The master lives in a Turso host not named in this brief (`scripts/migrate_to_turso.py` references a different libsql host). **Not queried.**
- Conclusion: no shares outstanding, book equity, total assets, revenue or net income history was found in the queried DBs or files.

## 4. Public PSX tools

- **psxdata 1.2.0** (PyPI, uploaded 2026-09-30; source read from the sdist, nothing installed or run). `psxdata.fundamentals()` returns only the financial-report **filing list** (symbol, year, type, period_ended, posting_date, document link) from `dps.psx.com.pk/financial-reports-list`. **No balance-sheet figures.** Every endpoint it uses is on dps.psx.com.pk.
- **psx-dashboard**: not on PyPI (404). Its GitHub repo was not located. Not verified.
- **pypsx**: not used, installed or tested. Only its PyPI metadata was read (proprietary license, `pypsx.com`). Observation: PyPI reports version 2.9.0 as not yanked, which may conflict with the "release pulled" note; not verified.
- **Live test: not run.** The repo's `docs/SOURCE_PERMISSION_LOG.md` records dps.psx.com.pk as RESTRICTED / `prohibits_automation` with access_method `not_permitted`, and PDFs there must not be fetched automatically. Per that record, no requests were sent to DPS for OGDC or LUCK. Owner approval would be needed first.

## Gaps and cheapest fills

| Gap | Blocks | Cheapest fill | Caveat |
|---|---|---|---|
| Shares outstanding history | Size, E/P, div yield | Annual report / half-year extraction from DPS PDFs (`board_meetings.csv` pdf links) | DPS restricted; needs owner approval. |
| Dividend history | Div yield | `board_meetings.dividend` (18% filled) plus manual check | Too sparse; verify. |
| Quarterly EPS history | SUE, E/P proxy | `board_meetings.eps_q` (91% filled, 2021+) | EPS, not net income; dedupe 57 rows; check revisions. |
| Book equity, total assets, net income, revenue | B/M, ROE, asset growth, revenue SUE | `financial_metrics` (schema exists) if populated, else statement extraction | Population not verified. |
| Market proxy | Beta, ivol | Equal-weighted universe from `prices_full_universe.csv.gz` (buildable now) | KSE-100 history via SCS chart is an approved source (permission log), not pulled here. |

## Recommendation

Start with the 8 price-only factors (rows 1-8), using the local 2021-09 to 2026-12 prices and an equal-weighted universe as the market proxy. Those factors need no new data. Cross-check monthly momentum and beta constructions against JKP's `pak` momentum and market files over the overlap (2022 to 2025), noting that JKP's universe and dates differ and JKP ends 2025-12-31. Do not use JKP data as the research dataset: it is about a year stale, non-commercial, and lacks any 2026 window. Treat the four gap factors (size, E/P, dividend yield, SUE) as a single data project. Its first step is owner approval on a source for shares outstanding and annual statements, since the cheapest route runs through DPS, which is restricted.

## Sources / what failed

Read or verified:
- https://jkpfactors.com/ (200), https://jkpfactors.com/data (200)
- https://data.jkpfactors.com/documents/Documentation.pdf (200)
- https://data.jkpfactors.com/public/availability.json (200)
- https://data.jkpfactors.com/public/[pak]_[mkt]_[monthly|daily]_[vw_cap].parquet (200)
- https://data.jkpfactors.com/public/portfolios/[pak]_[ret_12_1|be_me]_[monthly]_[vw_cap].parquet (200)
- https://raw.githubusercontent.com/bkelly-lab/jkp-data/main/README.md (200)
- https://raw.githubusercontent.com/bkelly-lab/jkp-data/main/src/jkp/data/resources/factor_details.xlsx (200)
- Turso: psx-library-turso202601 and psx-data-capture-turso202601, `SELECT name FROM sqlite_master` (200 each)
- PyPI JSON for psxdata (read) and pypsx (metadata only); psxdata sdist read, not executed
- Repo: docs/SOURCE_PERMISSION_LOG.md, docs/COMPANY_MASTER_EXPANSION_PLAN.md, fundamental_engine/migrations/0010_baseline_snapshot.sql, backend/fundamentals.json, data/rotation/prices_full_universe.csv.gz

Failed or skipped:
- github.com/bkelly-lab/jkp-data and github.com/.../raw/main/... returned 403 via the proxy. The raw.githubusercontent.com host worked.
- psx-dashboard: not on PyPI; GitHub repo not located.
- dps.psx.com.pk: not contacted (restricted per permission log).
- Turso host for the company master: not in brief, not queried.
- factor_details.xlsx: obtained only from raw.githubusercontent.com.
- Not verified: JKP Pakistan universe rules, whether `financial_metrics` is populated, whether board_meetings values are revised.
