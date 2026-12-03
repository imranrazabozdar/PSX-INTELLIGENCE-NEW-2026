# Model routing log
| Step | Task | Model | Note |
|---|---|---|---|
| 1 | Inventory, adjustment check, survivorship check, rolling buckets | main session, one script | Run as a single deterministic script (`step1_audit.py`). No sub-agent was used, because spawning one would have cost more than writing the script. No escalation. |
| 2 | Adjustment, circuit model, regime layer, flows test, bucket x regime | main session, one script | Two web searches (circuit history, delisted list, 2026 MPC) and three runtime fixes (duplicate dates, scipy missing). No escalation. |
