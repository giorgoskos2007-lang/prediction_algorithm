# Blind event search

Predeclare 200 independent families, seeds 900–1099, with 1,000 bits per stream. Use seeds 100–109 for regression. This is a simulated fair-noise test, with no external data.

Each family contains six independent streams. Following eight fair draws, three follow a noisy rule with probability 0.7 of a match (copy lag one, XOR lags one and two, or copy lag seven). Three remain fair independent controls. Only bits reach the search. Source and seed choose distinct Random streams.

For each stream ask 36 questions. Does the next bit equal one of the last eight bits, or the XOR of any two? Learn each event's match probability on positions 8–599 and convert it into the corresponding forecast of one. Select by minimum Brier on positions 600–799, breaking ties in lag order, singles first. Store every proposal. Freeze all six choices before scoring positions 800–999. All candidates use the same observations. No cases are missing.

Under a fair independent null, the bit at time t is fair conditional on all previous bits. So is its match with any frozen rule applied to those bits. The number of test matches is therefore binomial with n=200 and p=½ even though lag windows overlap. Require a two-sided exact p-value at most 0.05/6 **and** test Brier below 0.25. Only six rules touch each family's holdout. Bonferroni bounds the probability of one or more false confirmations per family by 5% under these nulls. This does not control errors across all 200 families, or cover biased independent inputs. Retesting or redesigning on these observations would invalidate the procedure.

## Results

Python 3.12.14 evaluated 43,200 proposals, froze 1,200 choices and issued 240,000 held-out forecasts. An exact replay in a separate process reproduced the batch. Each row includes 200 streams and 40,000 test cases. The benchmark Brier was 0.25 throughout.

| Simulated source | Confirmations | Mean test Brier | Across-seed SE |
| --- | ---: | ---: | ---: |
| Repeat | 200 | 0.2099415 | 0.0008783 |
| Two-bit XOR | 199 | 0.2122157 | 0.0009463 |
| Seven-bit lag | 200 | 0.2107696 | 0.0008565 |
| Fair control A | 0 | 0.2511293 | 0.0001547 |
| Fair control B | 0 | 0.2508843 | 0.0001593 |
| Fair control C | 2 | 0.2507381 | 0.0001592 |

All 599 confirmed signal rules matched their planted lags. In one XOR trial the validation winner used lag three and failed confirmation. Two of 200 families had at least one false confirmation. The observed 1% family error rate is sample-specific. On all three controls, the selected rule scored worse on average than a constant fair forecast. The scores include failures, before any filtering by test results.
