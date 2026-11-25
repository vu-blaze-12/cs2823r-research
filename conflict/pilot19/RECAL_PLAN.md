# Out-of-sample recalibration transfer, Pilot 16 → Pilot 19 (pre-specified before computing)

Written 2026-11-25, before any recalibration of Pilot 19 data. Prompted by a mock review: is Opus's underconfidence *exploitable* out of sample?

- **Method.** For each model, fit the one-parameter stretch k (P = σ(k·logit q), symmetric, renormalised q clipped to [0.02, 0.98]) on that model's Pilot 16 editor-question forecasts (all persons). Apply the fixed k to the same model's Pilot 19 forecasts (131 fresh, screened persons).
- **Primary test (Opus).** Mean per-person log loss falls after recalibration. Sign-flip permutation on the mean difference, one-sided, α = .05.
- **Secondary.** The same for Sonnet and Haiku (expected k ≈ 1, so little change), and Brier for all three. Reported descriptively.
- **Interpretation, fixed now.**
  - If Opus's log loss improves significantly, its underconfidence is decision-relevant and correctable with a stretch learned on other persons.
  - If not, the compression is real (slope > 1) but too unstable in size to exploit with a fixed correction. The paper then says so.
