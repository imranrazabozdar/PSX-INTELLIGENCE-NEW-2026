# PSX lead-lag study: results

Pre-registered in `PLAN.md`. Code: `leadlag.py`. Full tables: `output.md`. Per-test rows: `registry.csv`.

## Verdict

**FAIL for all three leaders. 0 of 12 tests pass the pre-registered rule.**

- **L1 (KSE-100 day-t return): FAIL.** Development slopes are near zero and insignificant. OOS slopes are negative in all four L1 tests, with t between -1.6 and -3.1. The tradable variants do not beat zero net of costs with DSR > 0.95.
- **L2 (top-20 turnover peers): FAIL.** Same pattern as L1. OOS slopes are negative in all four L2 tests. The best tradable variant (bottom liquidity, 3-day hold, close entry) has positive OOS mean net return, but DSR is about 0.0003.
- **L3 (sector peers): FAIL.** Weakest leader. OOS slopes are small and negative (-0.08 to -0.12). The best tradable variant (bottom liquidity, 3-day hold, close entry) has positive OOS mean net return, but DSR is about 0.

The hypothesized direction (positive leader slope: followers catch up to leaders) is not supported. All 12 OOS slopes are negative. The DEV slopes are not significant. The OOS negative slopes are not what the hypothesis predicts. They suggest that, in OOS, followers tend to move against the leader after controlling for their own day-t return. This is a reversal pattern, not lead-lag, and it was not pre-registered as a hypothesis.

## Key numbers

**Pooled slope tests (target ~ leader + own_ret; SE clustered by date).**

| Test | DEV coef (t) | OOS coef (t, p) | OOS sign = DEV | BH pass (q=0.10) |
|---|---|---|---|---|
| L1 h1 bottom | +0.041 (0.49) | -0.248 (-3.14, 0.002) | no | yes |
| L1 h1 top | +0.048 (0.59) | -0.121 (-1.59, 0.111) | no | no |
| L1 h3 bottom | -0.090 (-0.62) | -0.276 (-1.77, 0.076) | yes | yes |
| L1 h3 top | -0.056 (-0.34) | -0.214 (-1.97, 0.049) | yes | yes |
| L2 h1 bottom | +0.012 (0.24) | -0.214 (-3.39, 0.001) | no | yes |
| L2 h1 top | +0.005 (0.10) | -0.131 (-2.25, 0.025) | no | yes |
| L2 h3 bottom | -0.050 (-0.54) | -0.230 (-1.78, 0.075) | yes | yes |
| L2 h3 top | -0.063 (-0.66) | -0.229 (-2.43, 0.015) | yes | yes |
| L3 h1 bottom | +0.036 (1.08) | -0.076 (-1.77, 0.077) | no | yes |
| L3 h1 top | -0.017 (-0.49) | -0.075 (-1.74, 0.082) | yes | yes |
| L3 h3 bottom | -0.019 (-0.34) | -0.080 (-1.03, 0.305) | yes | no |
| L3 h3 top | -0.064 (-0.91) | -0.122 (-1.99, 0.047) | yes | yes |

Ten of 12 OOS tests pass BH at q = 0.10. That is a statistical result, not an economic one. The 12 tests share the same stock-days and leaders, so their p-values are strongly correlated. BH assumes independence or positive dependence, and the reversal pattern is common to all of them, so the ten BH passes are not ten independent findings.

**Trading translation (net of 0.5% round trip; tradable entry chosen by DEV mean).**

- Every open-entry variant (open t+1, exit close) has a negative OOS mean. The 0.5% cost is large relative to a 1-day move.
- Close-entry variants with positive OOS mean: L1 h3 bottom (+0.52%, n=2858), L2 h3 bottom (+0.27%, n=2142), L3 h3 bottom (+0.49%, n=2601). All fail DSR > 0.95 and the sign rule.
- Benchmark: random usable stock-days from the same liquidity group on the same dates, with the same trade count (200 draws), do about as well as the signal. For L1 h3 bottom OOS, 57% of random draws match or beat the strategy mean. The laggard selection adds little over random picks in the same group.

**Best variant.**

- By DEV Sharpe (pre-registered choice): L2 h3 bottom, close entry. DEV Sharpe 0.40. OOS Sharpe 0.55. OOS mean net +0.27% (n=2142). OOS daily T=357, skew -2.46, kurtosis 37.1. **DSR = 0.0003.**
- Post-hoc label only (highest OOS Sharpe): L1 h3 bottom, close entry. DEV Sharpe -0.05, OOS Sharpe 1.30, OOS mean net +0.52%. **DSR = 0.005.**
- Trial-variance SR0 (daily) = 0.227, computed across N = 24 trading variants.

## Caveats

1. **Unadjusted prices.** Corporate actions are only removed when a daily close-to-close return exceeds 40%. Smaller unadjusted events stay in the sample. 35 daily returns were filtered.
2. **Survivorship.** The universe is today's listed stocks, so delisted names are absent. This biases results toward stocks that survived.
3. **Costs and tradability.** Close-to-close signals are not tradable and are not reported as trades. Only the open-entry and close-entry variants are tradable. Costs are a flat 0.5% round trip with no market impact or borrow.
4. **Standard errors.** Clustered by date using a CR1 small-sample correction. P-values use the normal approximation (scipy is not installed). With about 900 DEV dates and about 350 OOS dates this is close, but not exact.
5. **Overlapping holds.** Three-day holds are treated as independent trades. The daily portfolio is the mean of trades entered that day, with zeros on days with no entries. This is an approximation.
6. **DSR.** Computed on the daily OOS series, with zeros on no-trade days. The trial count (N = 24) counts all trading variants. The trial variance is dominated by the cost-killed open-entry variants, which makes SR0 harder to beat. I did not run a sensitivity check on N; the strongest variant's DSR is 0.0003 at N = 24, far below 0.95.
7. **Multiple testing.** BH is valid under independence or positive dependence. These tests are strongly correlated, so BH passes overstate the evidence.
8. **Period choice.** The OOS window (2025-07 to 2026-12) is one regime. The negative OOS slopes could be regime-specific. Nothing in this study shows that they persist.

## Implementation choices not fixed in PLAN.md

These are clarifications made while implementing the plan. They do not change the pre-registered design, but a reader should know them.

- **L2 peers.** Top 20 by trailing turnover as of t-1, excluding the follower. If the follower is in the top 20, the top 21 minus the follower is used. A minimum of 10 valid peers is required. Peers with no valid day-t return are dropped.
- **L3 peers.** At least 3 valid sector peers. 239 of 240 symbols have a sector string, spread over 35 sectors. The largest sector holds 20 symbols.
- **80th-percentile thresholds.** L1 uses the DEV distribution of daily KSE-100 returns. L2 and L3 use the DEV distribution of usable stock-days, pooled over both liquidity groups.
- **Tradable entry per test.** Chosen by DEV mean net return, between the open and close variants. The pass rule uses that variant's OOS result.
- **Exit horizons.** Open variant: open(t+1) to close(t+h). Close variant: close(t+1) to close(t+1+h), so h=3 means exit at close(t+4).
- **Corporate-action filter.** Applied to every return inside a trade or target window. Any window containing a filtered return is dropped.
- **Benchmark.** 200 draws, sampling without replacement within each date, for the tradable variant of each test.
- **Registry.** Includes a `trade_mode` column. It has one row per test per period (24 rows). The DEV rows carry status "DEV screen only".

## Conclusion

On the pre-registered rule, no lead-lag effect survives. The DEV period shows no significant lead-lag slopes. The OOS period shows negative leader slopes that run against the hypothesis, and close-entry variants that look positive in OOS do not clear DSR > 0.95. This is a negative result for the hypothesis as specified. It is not evidence that the market has no predictable structure. The reversal pattern in OOS is the one feature worth a separate, pre-registered follow-up. That follow-up would need a new plan and a new out-of-sample period.
