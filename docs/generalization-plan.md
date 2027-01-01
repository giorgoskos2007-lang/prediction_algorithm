# Frozen external checks

Run the existing validation rule without modification against Combined on six independently written simulation families, seeds 101000–101031. Use the existing 800-position prefix and 200-position test protocol, the same practice snapshot, and one-step binary Brier loss. Primary comparison is mean gain with equal weight per family. Report each family, admissions, losses and ties. Preserve all trials. No additional tuning.

For an independent precipitation archive with at least 1,400 consecutive daily observations, evaluate the last 600 days. Keep the Seattle seasonal model and calendar month benchmark unchanged, using the preceding 800 days. Run the existing one-day and two-day availability assumptions. Compare Brier scores, log losses and descriptive circular block ranges using the Seattle settings. Report retrospective results only. Reject the archive if a date gap or invalid precipitation enters the evaluation or training windows.

Record the historical replay in a separate ledger with simulated UTC timestamps. The demonstration assumes the previous day's value is available at midnight UTC for the one-day scenario. Time conventions are illustrative. No live forecasts are issued by this study.
