# Pre-registered rules: rotation study

Frozen 2026-12-03. **None.** 66 rule variants (small-stock gainers on KSE-100 down days of <= -1% / -1.5%, day gain +5% / +7.5% /
upper lock, holds 1-10d; large-cap gainers on Bull up-days, holds 5-20d; all large caps in Bull; each with and without a
fundamental proxy) were tested on stock half A. Two passed discovery (BH FDR 10%, positive excess, >= 30 independent cases):
- DOWN: KSE <= -1%, Small, day >= +7.5%, hold 10d (no fundamental filter)
- BULL: Bull regime, KSE up day, Large, day >= +3%, hold 20d (no fundamental filter)
Both failed the frozen test on half B (one-sided Wilcoxon p 1.00 and 0.97; bootstrap CIs include zero; not positive in every year).
Nothing to paper-trade as a rule. See rotation_study.md.
