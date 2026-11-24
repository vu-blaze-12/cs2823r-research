# Pilot 6: decision margin and frontier errors (R1, pre-registered)

Written before any response was collected.

## Question
In Pilots 1 and 3, Sonnet's misses sit at small decision margins (exploratory, `paper/margin.py`). Is this a reliable relationship?

## Items
- Pilot 3 generator and rendering, with 3–6 sources (40% with a correction) and λ ∈ {0, 1, 4} drawn at random per item.
- Rejection-sampled into four margin bands, 15 items each: [0, 0.01), [0.01, 0.03), [0.03, 0.1), [0.1, 0.3).
- Margin = ES(ideal) − ES(best non-ideal node) under the exact posterior. Items with tied ideals are excluded.
- 60 prompts × 2 samples, Sonnet only.

## Confirmatory analyses
1. **Logistic regression** of "ideal" on log10(margin), with a cluster bootstrap over items for the CI. Prediction: positive slope.
2. **Ideal rate per band.** Prediction: monotone increasing.
3. **Regret given a miss:** mean regret of non-ideal answers per band. Prediction: misses at small margins are cheap.

## Result (recorded after analysis)
- **Not supported.** Logistic slope −0.205, 95% CI [−1.94, 1.00].
- **Ideal rate by band:** 29/30, 28/30, 29/30, 28/30.
- **Misses:** 6 in total (114/120 ideal), of which 2 are invalid (unparseable) answers. *(Corrected 2026-11-24: earlier text said 7.)*
