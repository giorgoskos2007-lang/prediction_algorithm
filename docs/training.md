# First training experiment

Can a model learn a known probability from past observations while staying near chance on independent data?

## Protocol

The default batch uses seeds 0 through 19 for each of two simulated sources. Each source and seed has a separate random stream. The repeat source begins with a fair bit and repeats the previous bit 80% of the time. The noise source makes independent fair draws. Only the observations reach the fitting and selection functions.

For each 10,000-bit sequence, predict whether the next bit equals one. Split in time order, without shuffling.

| Zero-based target positions | Role | What can change |
| --- | --- | --- |
| 0–5,999 | Training | Estimate the fraction of ones after each observed one-bit or two-bit context |
| 6,000–7,999 | Validation | Choose the lowest Brier score among the constant 50% benchmark and both fitted tables |
| 8,000–9,999 | Test | Keep the winner and its parameters fixed. Reveal each outcome only after its forecast |

On ties, prefer shorter contexts, with the benchmark first. Unseen contexts receive 50%. The first test prediction uses the last available validation observations. Each subsequent prediction can use preceding test outcomes, as they are now known. This is a sequence of one-step forecasts.

The Brier score averages the squared difference between each predicted probability and its binary outcome. Lower is better. A constant 50% forecast always scores 0.25 here. For a perfectly estimated 80% repeat process the expected score is 0.16.

## First batch results

The default run used Python 3.12.14. A separate process replayed the same experiment exactly. The replay adds no independent evidence.

| Simulated source | Test forecasts | Mean Brier | Standard error | Wins on validation, constant / one bit / two bits |
| --- | ---: | ---: | ---: | ---: |
| 80% repeat | 40,000 | 0.1601346 | 0.0014925 | 0 / 16 / 4 |
| Independent fair draws | 40,000 | 0.2500120 | 0.0000113 | 15 / 3 / 2 |

Standard errors use the sample standard deviation of the 20 trial scores divided by the square root of 20. The terminal report also groups forecasts into ten percentage point ranges and compares their average probabilities with observed frequencies. Ranges include the lower edge and exclude the upper edge except for 100%. Groups with fewer than 100 forecasts are flagged as sparse.

| Source and preceding value | Count | Mean forecast of one | Observed ones |
| --- | ---: | ---: | ---: |
| Repeat, after zero | 20,098 | 20.12% | 19.91% |
| Repeat, after one | 19,902 | 80.11% | 79.90% |
| Noise, after zero | 19,979 | 50.03% | 50.62% |
| Noise, after one | 20,021 | 50.02% | 49.49% |

The fitted probabilities tracked the repeat process closely. A fitted model beat the benchmark on validation in five noise trials, yet the overall held-out noise score showed no improvement. This is why validation wins alone are insufficient evidence of a discovery.

## Limits and next tests

This exercise tests a small, predefined family of models on synthetic data. It does not establish performance on weather or markets. The 50% benchmark is appropriate for these balanced generators. Add a training-only base rate before testing biased data. Keep seeds 0–19 for reproducing this report and 100–109 for regression tests. Reserve new seeds for evaluating design changes.
