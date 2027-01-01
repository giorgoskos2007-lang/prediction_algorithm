# Blind event search

Predeclare 200 independent families, seeds 900–1099, with 1,000 bits per stream. Use seeds 100–109 for regression. This is a simulated fair-noise test, with no external data.

Each family contains six independent streams. Following eight fair draws, three follow a noisy rule with probability 0.7 of a match (copy lag one, XOR lags one and two, or copy lag seven). Three remain fair independent controls. Only bits reach the search. Source and seed choose distinct Random streams.

For each stream ask 36 questions. Does the next bit equal one of the last eight bits, or the XOR of any two? Learn each event's match probability on positions 8–599 and convert it into the corresponding forecast of one. Select by minimum Brier on positions 600–799, breaking ties in lag order, singles first. Store every proposal. Freeze all six choices before scoring positions 800–999. All candidates use the same observations. No cases are missing.

Under a fair independent null, the bit at time t is fair conditional on all previous bits. So is its match with any frozen rule applied to those bits. The number of test matches is therefore binomial with n=200 and p=½ even though lag windows overlap. Require a two-sided exact p-value at most 0.05/6 **and** test Brier below 0.25. Only six rules touch each family's holdout. Bonferroni bounds the probability of one or more false confirmations per family by 5% under these nulls. This does not control errors across all 200 families, or cover biased independent inputs. Retesting or redesigning on these observations would invalidate the procedure.
