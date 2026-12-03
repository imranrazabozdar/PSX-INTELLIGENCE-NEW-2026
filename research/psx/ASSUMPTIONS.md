# PSX research – timing and data assumptions

1. **Point-in-time.** Announcements, news and board-meeting results carry a date only, so they are treated as released after the close and usable from the **next session's open**. Signal on day t, entry at the open of t+1.
2. **MTS / MFS / FIPI-LIPI / off-market.** The file dated D is published after D's session, so it is usable from D+1. Stale re-posted days (more than 80% of rows equal to the prior day) are dropped (`analysis/mts_leverage.drop_stale_days`).
3. **Follower / partial / contrarian buckets.**
   - Recomputed on the 1st of each month from the previous 250 sessions only (`results/psx/buckets_rolling.csv`, column `valid_from`).
   - FOLLOWER: correlation ≥ 0.6.
   - CONTRARIAN: up on ≥ 35% of KSE-100 −1% days.
   - INDEPENDENT: correlation < 0.25.
   - PARTIAL: everything else.
   - At least 150 overlapping days are required.
4. **Corporate actions.**
   - Daily prices are a mix of adjusted and unadjusted: about half of the bonus ex-dates show the full theoretical drop.
   - Planned fix: back-adjust from the board-meetings bonus % and right %. Ex-dates are excluded from event and pattern tests.
   - Moves beyond ±30% are excluded.
5. **Circuit limit.** The larger of the % band (7.5% before 2025-01-01, 10% after) and Rs1. A locked bar is open = high = low at the limit.
6. **Survivorship.** The 238-symbol universe was built from symbols covered in late 2026. Delisted and defaulted names from 2021–2025 are mostly missing, so results are biased upward and are reported with that caveat.
7. **Off-market deals.** Only market-level totals by participant type exist (FIPI/LIPI "OMKT"/"OFF-MARKET"). There is **no per-stock block-deal data**, so S4 can only be tested at market or sector level unless a new source is approved.
8. **Major events.** No events dataset exists. One will be built from a hand-curated list of dated events (wars, IMF reviews, budgets, elections, SBP surprises), each using only its public date.
9. **Announcement categories.** Titles are available from Jul-2025 only (Investify). Before that, only the board-meetings calendar is available (results EPS, dividend, bonus, right, ex-date, 2021+).
10. **Holdout.** The last 12 months (2025-12-01 to 2026-12-01) are reserved and are not to be touched until step 5.
