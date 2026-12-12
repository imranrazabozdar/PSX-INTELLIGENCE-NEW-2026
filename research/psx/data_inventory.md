# PSX research - data inventory (step 1)

| dataset                                  | location                                                            | schema                                                                           | range                            | coverage                                     | time precision            |
|:-----------------------------------------|:--------------------------------------------------------------------|:---------------------------------------------------------------------------------|:---------------------------------|:---------------------------------------------|:--------------------------|
| Daily OHLCV                              | scratchpad/prices_5y.csv (SCS chart feed)                           | symbol,date,OHLCV                                                                | 2021-11-30..2026-12-01           | 238 symbols, median 1229 days                | date                      |
| KSE-100 / KMI-30 / KSE-ALL               | scratchpad/indices.csv                                              | symbol,date,OHLCV                                                                | 2021-11-30..2026-12-01           | 3 indices                                    | date                      |
| 5-min bars                               | scratchpad/m5/*.pkl                                                 | ts(PKT, bar open),OHLCV                                                          | 2024-06-20..2026-12-02           | 216 symbols                                  | 5 min                     |
| Board meetings / results / payouts       | scratchpad/board_meetings.csv (SCS calendar)                        | symbol,sector,meeting_date,period,eps_q,eps_cum,dividend,bonus,right,ex_date,pdf | 1900-01-01..2026-11-30           | 230 symbols, 10453 rows                      | date only                 |
| Announcement index                       | scratchpad/inv/ann_urls.csv (Investify sitemap)                     | loc,lastmod,symbol,date                                                          | 2025-07-01..2026-12-01           | 517 symbols, 23639 items                     | date only                 |
| Announcement titles+category             | scratchpad/inv/ann_titles.csv                                       | loc,symbol,date,title,category                                                   | 2025-07-01..2026-11-27           | 913 items (signal-window sample only)        | date only                 |
| MTS open positions (NCCPL via KHistocks) | data/nccpl/mts_open/                                                | symbol,date,...,net_open_mts_vol,weighted_avg_rate                               | 722 files 2024-01-01..2026-11-30 | ~79 MTS-eligible symbols                     | date (published next day) |
| MFS open positions                       | data/nccpl/mfs_open/                                                | per symbol                                                                       | 721 files 2024-01-01..2026-11-30 | MFS symbols                                  | date                      |
| FIPI/LIPI by sector & participant        | data/nccpl/fipi_lipi/ (SCS)                                         | date,sector,participant,buy/sell                                                 | 722 files 2024-01-01..2026-11-30 | market/sector level                          | date                      |
| FIPI/LIPI totals incl. off-market        | data/nccpl/fipi_lipi_totals/                                        | date,side,participant,market(REG/FUT/OMKT/OFF-MARKET)                            | 722 files 2024-01-01..2026-11-30 | MARKET-LEVEL only - no per-stock block deals | date                      |
| Major events (war/IMF/politics)          | none as a dataset (dates were hard-coded in earlier ad-hoc studies) | -                                                                                | -                                | MISSING                                      | -                         |
| Follower/contrarian classification       | analysis/premium_setups.profiles() / index_links()                  | computed on demand                                                               | last 250 sessions at run time    | live only                                    | -                         |

## Corporate actions
- Bonus/right ex-dates matched to prices: 79; with bonus >= 5%: 46; open gap looks UNADJUSTED (gap < 60% of the theoretical bonus drop): 23.
- Daily moves beyond +-11% (outside the circuit): 3463 in 156 symbols - candidates for unadjusted actions or data gaps.

## Survivorship
- Universe = 238 symbols. 1 stop trading >30 days before 2026-12-01 (delisted/suspended/feed gaps): SPAC1.
- 32 symbols start later than the first date (new listings / feed coverage).
- The list was built from currently-covered symbols, so defaulted/delisted companies before 2026 are largely missing: results carry survivorship bias.

## Follower / contrarian buckets
- Existing classification (premium_setups.index_links) uses the last 250 sessions at run time: past-only when used live, but any backtest that applied today's label to past dates would leak. Recomputed monthly on past-only 250-day windows.
- Latest rolling bucket counts: {'PARTIAL': 100, 'FOLLOWER': 95, 'INDEPENDENT': 20, 'CONTRARIAN': 16}.
- Agreement between full-period (leaky) and latest rolling label: 54%. Median bucket changes per stock over the period: 3 (max 13).

## Follow-up on moves beyond ±11%
- 3,463 cases. 91% are on consecutive sessions and 68% are up moves; the median absolute move is about 12–16%.
- Most are legitimate **Rs1 circuit moves in low-priced stocks**. The PSX limit is the larger of the % band and Rs1, and the band was 7.5% before the 2025 change to 10%.
- 108 moves exceed ±30%. These are corporate actions or data errors and must be reviewed or dropped.
- **Decision:** circuit limit = max(band %, Rs1), with band 7.5% before 2025-01-01 and 10% after (to be confirmed against PSX notices). Bonus/right ex-dates where the gap looks unadjusted (23 of 46) will be back-adjusted from the board-meetings bonus/right %. Any other single-day move beyond ±30% is excluded as an event day.
