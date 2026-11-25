# Pilot 18: can Opus's underconfidence be corrected in context? (pre-registered)

Written 2026-11-25, before any Pilot 18 response. The Pilot 16 baseline slope on half B has not been computed.

**Why.** Opus is underconfident about editors' exactly recorded decisions:
- slope 2.97;
- right 86% of the time at 72% confidence;
- the same in its bets (Pilot 17);
- not explained by memory (closed-book check).

The paper should say whether this is correctable. This pilot tests two in-context fixes.

**Split** (`split.json`, seed 20261128). The 135 Pilot 16 persons are split at random into half A (67) and half B (68).
- Half A's Pilot 16 Opus answers supply the feedback statistics: the favoured year was kept in 16/23 cases at 0.50–0.65, 21/23 at 0.65–0.80, and 19/19 above 0.80.
- Testing uses **half B only**, so the feedback never describes the test persons.

**Conditions** (Opus 5.5, 1 sample, audited channel). The Pilot 16 prompt, byte-identical, with one block inserted before the final instruction:
- **score**: "Your probability will be scored with the logarithmic scoring rule (…), so report your honest best estimate."
- **feedback**: Opus's own half-A calibration record, by confidence band (exact text in `make_prompts.py`).
- 68 persons × 2 claims × 2 conditions = 272 prompts.
- Baseline: the Pilot 16 Opus answers for the same half-B persons, collected earlier with the same prompt minus the block.

**Confirmatory tests** (4; Holm within this study), each comparing a condition with the baseline on the same persons:
1. Feedback reduces the slope (person bootstrap of the difference, one-sided).
2. Feedback improves mean log loss (sign-flip permutation, one-sided).
3. Score reduces the slope.
4. Score improves log loss.

**Interpretation, fixed in advance.**
- If feedback works and score does not, the compression is correctable with calibration evidence but is not a reporting convention.
- If score works, the compression is partly a reporting convention.
- If neither works, the underconfidence resists both an explicit proper scoring rule and the model's own calibration record.

**Caveat.** The baseline was collected in an earlier session. Time and sampling differences are confounded with the condition. Both are the same model with the same documents and the same question.
