# Pre-registered plan: JKP Pakistan factor study

Frozen 2026-12-04, committed BEFORE any factor result was computed. Nothing here changes after results are seen.

## Data
- JKP Pakistan monthly files, capped value weight (`vw_cap`), downloaded 2026-12-04 to `data/jkp_pak/` (CC BY-NC 4.0, personal research).
- Portfolio files hold terciles: pf 1 = low characteristic, pf 3 = high characteristic. Returns are JKP's (USD); the market factor
  `pak_mkt` is used in the same units, so the long-minus-market difference is roughly currency-neutral.
- Holdout: the owner's local PSX data, Jan-Dec 2026, untouched until the end (step 5).

## Data-quality thresholds
- A portfolio-month counts only if the long-leg portfolio has n >= 30 stocks; otherwise that month is missing (not filled).
- A factor is included only if it has >= 60 valid discovery months AND >= 60 valid confirmation months.
- The report states how many factors drop out at each threshold.

## Periods
- Discovery: Jan 2007 - Dec 2016. Confirmation: Jan 2017 - Dec 2025.
- 1994-2006 months (with the same n >= 30 rule) are shown only as a robustness view, never used for pass/fail.

## Direction and long leg
- Published direction = the `direction` field in JKP's factor files. Long leg = pf 3 if direction = +1, pf 1 if direction = -1.
- seas_16_20an and seas_16_20na: JKP's Documentation Table 9 lists signs (-1 and +1) opposite to the factor files (+1 and -1).
  The file signs match Heston and Sadka (2008) (same-calendar-month lags predict positively, other lags negatively), so the
  Table 9 signs look swapped; the file directions are used.

## Metric
- Monthly gross excess = long-leg return - `pak_mkt` return.
- Cost haircut per month = 0.6% x assumed one-way turnover per rebalance (monthly rebalance; JKP files have no turnover column):
  - momentum, short_term_reversal, seasonality: 60%/month (cost 0.36%/month)
  - low_risk: 25%/month (0.15%)
  - value, quality, profitability, investment, accruals, size: 15%/month (0.09%)
  - others (debt_issuance, low_leverage, profit_growth, unmapped): 30%/month (0.18%)
- Net excess = gross excess - cost. Also reported: break-even turnover = mean gross excess / 0.6% (the turnover at which net excess = 0).
- t-statistics: Newey-West, 6 lags, on monthly net excess.

## Pass rules
- Discovery pass: NW t > 2 on net excess (so the long leg beats the market in the published direction), positive net excess in
  >= 60% of calendar years (years with >= 6 valid months), and significant after Benjamini-Hochberg at FDR 10% across all
  included factors (one-sided p from the NW t, normal approximation).
- Confirmation pass: a discovery-pass factor whose confirmation-period net excess has the same sign with NW t > 1.5.
- Hansen's SPA (stationary bootstrap, mean block 6 months, 2,000 draws) on the family of included factors, separately for
  discovery and confirmation.

## Themes
- JKP's 13 clusters from Table 9 (`data/jkp_pak/factor_theme_map.csv`). Theme return each month = equal-weight average of
  member factors' net excess (members with a valid month). Same tests as factors.
- Five factors were placed by hand and then checked against Table 9 (earnings_variability -> low_risk, mispricing_mgmt ->
  investment, prc -> size, prc_highprc_252d -> momentum, turnover_var_126d -> profitability). They are marked in all tables,
  and theme results are shown with and without them.

## Stability
- Mean net excess by period: 1994-2006 (robustness only), 2007-2016, 2017-2025; and 2007-2015 vs 2016-2025 to test weakening after 2015.

## Later steps (frozen now, run later)
- Step 4: the 8 price-only factors rebuilt locally (Sep 2021 - Dec 2026, equal-weighted market proxy); cross-check vs JKP pak 2022-2025
  (correlation of monthly returns and sign agreement).
- Step 5 (holdout): confirmation-pass factors that can be built locally are tested on Jan-Dec 2026 local data with the same metric;
  fundamental factors that passed are listed as "passed historically; needs the fundamentals data project to trade".
