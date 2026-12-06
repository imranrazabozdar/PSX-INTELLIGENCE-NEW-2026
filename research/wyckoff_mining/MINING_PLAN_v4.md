# Wyckoff mining v4: v3 rerun with the 250-day volume-ratio bug fixed (frozen plan)

Frozen 2026-12-06 before running. Identical to MINING_PLAN_v3.md (v2 features and windows; labels FAIL = a close < 95% of the
breakout level or <= -10% from entry within 20 sessions, WIN = +20% from entry first, else NEUTRAL; KSE regime splits; plain and
monthly block-bootstrap placebos; same selection, validation, model and V3 comparison), with one fix:
- Bug: `vol_mean_vs250[250]` divided the 250-day mean volume by itself (always 1). Fix: the 250-day window is dropped from that family
  (windows 10-120 kept), because a 250-day mean cannot be compared with a 250-day baseline.
Added report item: the watch candidate "upper-half share > 45% over 250 days" (upper_half_share[250], top development bin) is
reported under the new labels in development and out of sample, by regime, whether or not selection keeps it.
Outputs use the suffix `_v4`.
