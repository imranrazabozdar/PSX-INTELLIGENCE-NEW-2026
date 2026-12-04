# Model routing log
| Step | Task | Model | Note |
|---|---|---|---|
| 1 | Inventory, adjustment check, survivorship check, rolling buckets | main session, one script | Run as a single deterministic script (`step1_audit.py`). No sub-agent was used, because spawning one would have cost more than writing the script. No escalation. |
| 2 | Adjustment, circuit model, regime layer, flows test, bucket x regime | main session, one script | Two web searches (circuit history, delisted list, 2026 MPC) and three runtime fixes (duplicate dates, scipy missing). No escalation. |
| 3 | S2 drift, S5 mean reversion, profit-taking test, flow overlay, grids | main session, single script (step3_drift_meanrev.py) | SBP/KIBOR sources blocked (403); MPC tests dropped |
| 4 | S3 MTS only (crowding, unwinding, filter on 4 candidates) | main session, one script (step4_mts.py) | S6 skipped per user; no escalation |
| 5 | Grids, plateau checks, S5-Q tail risk, Monte Carlo sizing | main session, one script (step5_grids.py) + capped-sizing check | no escalation |
| 5b/6 | Frozen rules, bear check, pattern mining (116 tests, BH + placebo) | main session, scripts rules.py, step5b_bear*.py, step6_patterns.py | addendum file not available; topics from user message |
| 6b | Intraday/rollover/VWAP/do-not-trade tests (93, BH + placebo) | main session, step6b_intraday.py | addendum file not in repo; m5 rescaled to adjusted prices after a first run showed scale mismatch |
| 7-8 | Holdout run once; verdict and paper sheet | main session, step7_holdout.py | all rules failed the holdout |
| factors 0-3 | Verify, download JKP pak, freeze plan, discovery/confirmation | Haiku agents (checks, download); main session (analysis script step3_jkp_pak.py) | no escalation |
