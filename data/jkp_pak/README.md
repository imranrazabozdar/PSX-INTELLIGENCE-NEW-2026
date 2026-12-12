# JKP Pakistan factor data (monthly, capped value weight)

Downloaded: 2026-12-04 (personal, non-commercial research).

## Source and licence
- Data: Jensen, Kelly and Pedersen, Global Factor Data, https://jkpfactors.com (public files at https://data.jkpfactors.com/public/).
- Licence: CC BY-NC 4.0 (https://creativecommons.org/licenses/by-nc/4.0/). Personal, non-commercial research only.
- Citation: Jensen, T. I., Kelly, B., and Pedersen, L. H. (2023). "Is There a Replication Crisis in Finance?" Journal of Finance.
- Manifest: https://data.jkpfactors.com/public/availability.json

## What is here
| Folder | Files | Content |
|---|---|---|
| `factors/` | 156 | Pakistan factor return series (`pak_<name>_monthly_vw_cap.parquet`), incl. `mkt`, `all_factors`, `all_themes` and the 13 theme files |
| `portfolios/` | 141 | Tercile portfolio returns (`pak_<name>_monthly_vw_cap.parquet`, column `pf` 1-3 = low/mid/high) |
| `factor_details.xlsx` | 1 | Factor metadata (ReplicationCrisis repo, see below) |
| `factor_theme_map.csv` | 1 | Factor-to-theme map and documented sign (derived, see below) |

Total size of the 297 parquet files: 3.85 MB (under the 50 MB threshold, so no .gitignore change).

Weighting chosen: `vw_cap` (capped value weight), monthly. Not downloaded, but confirmed available on the server: `vw` and `ew` (monthly), and `vw_cap`, `vw`, `ew` (daily). Combined size of those variants is about 162 MB.

## URL pattern (taken from the jkpfactors.com data page script)
- Factor: `https://data.jkpfactors.com/public/[pak]_[<name>]_[monthly]_[vw_cap].parquet`
- Portfolio: `https://data.jkpfactors.com/public/portfolios/[pak]_[<name>]_[monthly]_[vw_cap].parquet`
- Brackets are percent-encoded in the URL and stripped from local file names.

## Columns
- Factor files (142 with signed-return schema): `location, name, freq, weighting, direction, n_stocks, n_stocks_min, date, ret`
- Theme files (14, `all_themes` and the 13 themes): `location, name, freq, weighting, n_factors, date, ret` (no `direction`)
- Portfolio files: `location, name, pf, n, freq, weighting, date, ret`. **No turnover column** in any of the 141 portfolio files.

## Coverage (monthly, vw_cap)
- `mkt`: 1992-09 to 2025-12, 400 consecutive months, 400 rows.
- `be_me` factor: 2006-08 to 2025-12, 228 months (233-month span, a few gaps).
- `ret_12_1` factor: 1994-02 to 2025-12, 250 distinct months (383-month span, so about 133 months are missing, mostly before 2007).
- Portfolio files: most start 1994-01 to 2015-02 and end 2025-12. `ret_12_1` portfolios: 250 months per portfolio (pf 1-3).
- Stocks per month (factor files): `mkt` median 309.5, max 460, min 1.

## Factor direction and theme
- `factor_theme_map.csv`: 140 single factors mapped to the 13 JKP themes, with the documented original sign.
- Theme mapping was read from Table 9 of the JKP Documentation (`doc.txt` text extracted from Documentation.pdf). Parsing is from text layout, so the map is best effort: 4 rows were corrected or placed by hand, and the `mapping_method` column marks them.
- Sign discrepancies to check against Documentation.pdf: `seas_16_20na` (doc sign 1, file direction -1) and `seas_16_20an` (doc sign -1, file direction 1).
- `factor_details.xlsx` (ReplicationCrisis repo, Factor Details.xlsx) has its own `group` taxonomy (INTANGIBLES, Profitability, TRADING FRICTIONS, VALUE, INVESTMENT, Momentum, NEW), not the JKP 13 themes. Its `direction` column matches JKP's `abr_jkp` names for 153 factors.

## Sources not reached
- `jkp-data` GitHub repo (`factor_details.xlsx` under `src/jkp/data/resources/`) is not attached to this session (403). The ReplicationCrisis copy was used instead.
