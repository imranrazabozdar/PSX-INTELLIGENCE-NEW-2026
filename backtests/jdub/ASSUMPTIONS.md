# Jdub backtest – assumptions and data notes

## Data (no silent fixes)
| Item | Value |
|---|---|
| Execution data | SCS chart feed 5-minute bars, 216 PSX symbols, 2024-06-20 .. 2026-12-02 (`m5/*.pkl`, collected for analysis/intraday_m5_footprint.py) |
| Timezone / stamp | Asia/Karachi, timestamp = bar **open** (feed UTC +5h) |
| Session | Mon–Thu 09:30–15:30, Fri 09:15–16:30 incl. the Friday prayer break (the feed simply has no bars then). No pre-open bars exist in the feed. |
| Higher TFs | 15m and 1H resampled from 5m inside each session; a bar is usable only after its `end` time. |
| Daily | `prices_5y.csv` (trend, EMAs, 20-day traded value); KSE-100 daily from `indices.csv`; KSE-100 5m fetched from the same SCS feed (relative strength). |
| 1-minute data | Not available, so stack **A3 is not run**. |

Audit (`results/jdub/data_audit.csv`):
- Duplicate timestamps 0; impossible prices 0.
- Zero-volume 5m bars average 24% per symbol (up to 64% in illiquid names). The liquidity filter (PKR 50m 20-day average traded value) removes most of these names.
- 115 symbols show at least one session-open gap above 11% (886 in total). PSX circuits are ±10%, so these are either missing sessions in the feed (most of them are illiquid names with many short or missing days) or unadjusted corporate actions. **Whether the SCS intraday feed is adjusted for bonus, rights or dividends is unknown. It is NOT corrected here.** The intraday rules use same-day levels, so the main exposure is PDH/PDL/PDC on ex-dates and the 5-day hold variant.

## Rule interpretations
1. **Break** = first execution bar of the session that closes above the level while the previous close was at or below it. One setup per level per session, so there is no re-entry on the same level that day.
2. **Retest invalidation**: a close below level − tolerance (0.25 × ATR14 of the execution TF) before the entry pattern completes kills the setup. Window = 20 execution bars, capped at the session end.
3. **Displacement** is recorded on every setup (`disp` = breaking body ÷ 20-bar average body). It is used as the "no displacement" conservative tag (< 1.5×); it is not a hard filter, because Strategies A and B define the break as a close beyond the level.
4. **Strategy A pattern**: Bar 1 = first bar after the break reaching the zone (low ≤ level + tolerance). If Bar 2 or Bar 3 fails without invalidating, scanning continues with the next bar as Bar 1.
5. **E1 HOD rule**: if Bar 3 closes within 0.1 × ATR of the running high of day, the next bar must close above Bar 3's high; entry is at that close, otherwise no trade.
6. **E3** (buy-stop at Bar 2 high + 1 tick, during Bar 3): the stop is the low of Bars 1–2 − 1 tick, because Bar 3's low is not known at fill time. The fill bar is checked for the stop (stop first).
7. **Targets A**:
   - T1 = 2R.
   - T2 = 50% at the HOD at entry, then stop moved to breakeven and the rest exits at EOD (or day 5).
   - T3 = next key level above entry (EOD if none).
8. **Model 1 stop** = last execution-TF swing low (k=2) confirmed at or before the break bar. Skip if it is not below the level. The limit fills at min(level, bar open) when the bar trades **through** (low < level).
9. **Model 3 R:R filter**: a confirmed entry with (HOD − entry) ÷ R < 1 is removed from **both** target versions. The removed count is shown in the report.
10. **HOD target**: if HOD ≤ entry at entry time there is no target, so the trade exits at stop or EOD.
11. **Direction**:
    - Daily trend comes from the last 30 completed daily bars, k=2.
    - Variant **a** = clear daily trend only.
    - Variant **b** = also trades when the daily trend is neutral and the 1H trend (last 30 completed 1H bars) agrees.
12. **Shorts** run the identical long code on mirrored prices (−price, high/low swapped). They are reported separately as theoretical: PSX regular-market shorting is restricted.
13. **Context tags**:
    - **High-volume day** = cumulative volume up to entry > 20-day average daily volume. Using the full-day volume (> 2×) would look ahead.
    - **Relative strength** = stock % change since the open > KSE-100 % change since the open at the same bar.
    - **Inside day** = the running high/low at entry is inside PDH/PDL.
    - EMA9/21 are from the previous daily close.
14. **Combined ("as Jdub trades it")**: M1 if any aggressive tag (EMA trend, RS, high volume, short); else M3 if any conservative tag (fallback trend, inside, no displacement); else M2.
15. **Circuit**:
    - Limit = ±10% of the previous session close (the Rs1 minimum band is ignored).
    - A locked bar has high = low at the limit. No entries on a bar locked at the upper limit.
    - A stop inside a lower-locked bar is filled at the next tradable bar (counted as `locks`).
16. **Costs**:
    - 0.15% per side, plus 1 tick (Rs0.01 for all price bands) slippage on market entries, stop exits and EOD exits.
    - None on limit and target fills.
    - Net R = gross R − costs ÷ R. Gross and net are both reported; the sensitivity covers 0.10–0.30%.
17. **Sizing / equity**:
    - R-based results.
    - The equity curve compounds 1% risk per trade on PKR 1m.
    - Whole-share rounding and the no-leverage cap are not modelled: one position per symbol per line.
18. **Optional index filter** (index above its own OR high or PDH) was not built separately. Relative strength vs KSE-100 is reported as a tag instead.
19. **Minimum risk**: trades whose stop is closer than 2 ticks (Rs0.02) to the entry are dropped as untradeable. Without this, Model 1 limit fills at the level with a stop one tick away produce near-zero R and meaningless R multiples.
20. **E2 / E3 use Bars 1–2 only** (`signals.two_bar`). They act before Bar 3 is known, so they are not conditioned on Bar 3 confirming (that would look ahead). E3 fills whenever the next bar's high reaches Bar 2's high + 1 tick.
21. **Fixed-% stop variant** (`--stop-pct 0.02`): stop = entry − 2%, so the 1:2 target = +4%. Run on the 57 liquid stocks; comparison in results/jdub/stop2pct_compare.csv.
