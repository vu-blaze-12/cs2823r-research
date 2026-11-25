# Out-of-sample recalibration transfer, Pilot 16 → Pilot 19 (pre-specified before computing)

Written 2026-11-25, before any recalibration of Pilot 19 data. Prompted by a mock review: is Opus's underconfidence *exploitable* out of sample?

- **Method.** For each model, fit the one-parameter stretch k (P = σ(k·logit q), symmetric, renormalised q clipped to [0.02, 0.98]) on that model's Pilot 16 editor-question forecasts (all persons). Apply the fixed k to the same model's Pilot 19 forecasts (131 fresh, screened persons).
- **Primary test (Opus).** Mean per-person log loss falls after recalibration. Sign-flip permutation on the mean difference, one-sided, α = .05.
- **Secondary.** The same for Sonnet and Haiku (expected k ≈ 1, so little change), and Brier for all three. Reported descriptively.
- **Interpretation, fixed now.**
  - If Opus's log loss improves significantly, its underconfidence is decision-relevant and correctable with a stretch learned on other persons.
  - If not, the compression is real (slope > 1) but too unstable in size to exploit with a fixed correction. The paper then says so.

## Result (`recal_transfer.py`, `recal_transfer.json`)

| | k fitted on Pilot 16 | Best k on Pilot 19 | Log loss raw → recalibrated | p | Brier |
|---|---|---|---|---|---|
| Opus | 2.97 | 1.59 | 0.488 → **0.529 (worse)** | .74 | unchanged (0.157) |
| Sonnet | 1.18 | 1.34 | 0.547 → 0.541 | .17 | 0.183 → 0.180 |
| Haiku | 1.20 | 1.04 | 0.560 → 0.562 | — | — |

**Interpretation, using the rule fixed before computing.** Opus's compression is real (slope > 1 on both samples) but its size varies too much across samples (2.97 vs 1.59) to exploit with a fixed correction learned elsewhere. This matches Pilot 15's fixed-k result.
