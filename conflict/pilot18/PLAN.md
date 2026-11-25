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

## Results (analysis run once, after collection was complete)
- Coverage: 272/272, 0 duplicates, 0 audit failures, 0 parse failures. Baseline (Pilot 16, half B) slope: 3.19.

| Condition | Slope | Change vs baseline [95% CI] | p (slope) | Log loss (baseline 0.414) | p (log loss) |
|---|---|---|---|---|---|
| feedback | **1.65** | **−1.54 [−3.17, −0.74]** | < .001 | 0.391 | .22 |
| score | 2.81 | −0.38 [−1.72, +1.77] | .33 | 0.401 | .20 |

- **Holm over the 4 tests:** only "feedback reduces the slope" survives (adjusted p ≤ .001).
- Descriptive:

  | | Hit rate | Mean confidence |
  |---|---|---|
  | baseline | 86.6% | 0.706 |
  | feedback | 81.8% | 0.773 |
  | score | 87.7% | 0.726 |

  - Feedback changed the favoured side for 6/68 persons. The hit − confidence gap fell from +16 to +4.5 pp.

**Interpretation, using the rule fixed in advance.**
- Opus's compression is **correctable with its own calibration evidence** (the slope halves) and is **not a reporting convention**: an explicit proper scoring rule has no effect.
- The log-loss gain from feedback is small and not significant. Feedback raised confidence by about 7 pp but cost about 5 pp of accuracy (side flips), so better calibration did not translate into reliably better scores.
