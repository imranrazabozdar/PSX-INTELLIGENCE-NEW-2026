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
5. **Circuit limit (verified).** The PSX notice of 20-May-2024 phased the band from 7.5% to 10% in +0.5% steps on 27 May, 10 Jun, 24 Jun, 8 Jul and 22 Jul 2024. The limit is the larger of the band and Rs1; the Rs1 minimum is still an assumption. A flat 10% band (or Rs1) is run as a sensitivity check. A locked day has high = low at the limit.
6. **Survivorship.** The 238-symbol universe was built from symbols covered in late 2026. Delisted and defaulted names from 2021–2025 are mostly missing, so results are biased upward and are reported with that caveat.
7. **Off-market deals.** Only market-level totals by participant type exist (FIPI/LIPI "OMKT"/"OFF-MARKET"). There is **no per-stock block-deal data**, so S4 can only be tested at market or sector level unless a new source is approved.
8. **Major events.** No events dataset exists. One will be built from a hand-curated list of dated events (wars, IMF reviews, budgets, elections, SBP surprises), each using only its public date.
9. **Announcement categories.** Titles are available from Jul-2025 only (Investify). Before that, only the board-meetings calendar is available (results EPS, dividend, bonus, right, ex-date, 2021+).
10. **Holdout.** The last 12 months (2025-12-01 to 2026-12-01) are reserved and are not to be touched until step 5.
11. **Corporate-action adjustment.** Bonus and right ex-dates whose open gap shows the unadjusted drop are back-adjusted. Rights are priced at par (Rs10), because the subscription price is not in the calendar. Cash-dividend ex-days, all other ex-days and moves beyond ±30% are flagged `event_day` and excluded from the mean-reversion and volume tests.
12. **Events.** `research/psx/events.csv` has a type (scheduled or unscheduled) and a `usable_from` date: the next session when only the day is known, the same session when the news broke before the open. MPC decisions come from `analysis/sbp_mpc_dates.py` plus 2026 decisions found by web search. `verified` = True only where confirmed by search. Surprise versus expected is unknown, because no consensus data is available.
13. **Off-market flows.** Market-level OMKT/OFF-MARKET totals exist for 2024-01 to 2025-04 only (327 days).
14. **Survivorship.** PMPK, PHDL, GLPL and SCL (PSX delisted or winding-up) were added with their SCS history. Other delisted names (PSMC, WYETH, JOPP, PDGH) have no history in the feed.
15. **Walk-forward.** 2-year training, 6-month test, rolling every 6 months. That gives 4 out-of-sample windows before the holdout.

## Step 3 additions
16. MPC dates not verifiable against sbp.org.pk (403 from this environment) are excluded from all tests; the KIBOR/T-bill surprise proxy could not be built (no reachable series).
17. Non-MPC events remain unverified; used only as a labelled sensitivity leg of the deterioration test.
18. S2 entry = open of first session after meeting date; S5 entry = next open after the drop day. Exit on a locked-down bar fills at the next open.
19. Random benchmark: random days in the same stocks and regimes with the same exit rule; for S5 stop rules the random stop sits near the prior low, so "beat random" is generous for stop variants.
20. Foreign-flow overlay needs FIPI data (from Jan-2024), so it is only testable in W3 and W4.
