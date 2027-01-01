# Follow-up decision rule

The first expedition suggested that a formula mixture helped mainly on complex interactions. Before generating follow-up outcomes, fix the following comparison.

- Use the original 24 simulation families plus four new families, 16 independent seeds 95000–95015 per family. Score the same 200 target positions and retain the same missing-value policy. No changes to the prior learner, combined engine, formula search or mixture coefficients.
- Use the formula mixture only when the chosen expression is a majority, three-input parity or conditional expression, and its validation Brier beats the best single lag or constant by more than .01. Otherwise forecast with Combined. This decision uses only positions before 800.
- Primary outcome is mean paired Brier gain versus Combined, weighting tasks equally. Report a stratified standard error, performance on the four new families separately, admission counts, the unconditional formula mixture and all losses.
- Retain the gated method for further investigation if mean gain exceeds twice its standard error and none of the five independent controls loses more than .0001 mean Brier. Report generalization separately. Passing does not authorize deployment.
