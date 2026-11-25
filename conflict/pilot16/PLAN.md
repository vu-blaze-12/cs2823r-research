# Pilot 16: predicting the editors' decision instead of the truth (pre-registered)

Written 2026-11-25, before any Pilot 16 response was collected.

**Why.** Against Wikidata editors, the models' probabilities on real conflicts are compressed (slope ≈ 2.4 for Opus, replicated in Pilot 15). Proposition 9(b) shows that a calibrated forecaster of the *truth* can look compressed against editors who *commit* to one value from overlapping evidence. This pilot removes the proxy: it asks the models for the probability that **the editors kept** each year. For that question, the editors' recorded decision is exact gold.
- If the models are still compressed, they are underconfident about a target that is measured exactly.
- If not, they are calibrated about editors' decisions. Their truth-question compression is then consistent with editors who commit.

**Items** (`make_prompts.py`, seed 20261126).
- All 135 eligible Pilot 9 persons: the 40 Pilot 11 persons plus the 95 Pilot 15 persons. Both claims each, 270 prompts.
- Documents are byte-identical to Pilot 11 / 15 "plain". Only the question changes: "Wikidata's editors reviewed these conflicting records about X. They kept one of the two birth years as the accepted value and marked the other as deprecated. What is the probability that the editors kept Y?"
- The question states that exactly one year was kept. Pair sums of 1 are expected; any departure is reported.

**Subjects.** Sonnet 5.5 and Opus 5.5, 1 sample each, through the audited relay channel. Strict `PROB:` parse; unparseable answers count as missing. Duplicates: keep the earliest completed transcript.

**Measures.**
- Renormalised q = P(acc) / (P(acc) + P(dep)), clipped to [0.02, 0.98].
- y = 1 for the accepted claim.
- Symmetric logistic recalibration slope without intercept (`pilot15/analyze.py` functions).

**Confirmatory tests** (per model, 4 tests; Holm within this study):
1. **Compression against an exactly measured target.** Slope > 1. The parametric null is exact here: under calibration, E ~ Bernoulli(q). Monte Carlo, one-sided.
2. **Editor question vs truth question.** On the same persons, the slope for the editor question minus the slope for the truth question (Pilot 11 verbal for 40 persons, Pilot 15 plain for 95). Person bootstrap, two-sided.
   - Under the committing-editor account, a forecaster that understands editors commit should give a *steeper* editor-question forecast, so its slope against editors falls: difference < 0.
   - Power for test 2 is low: in a dry run on simulated data, the CI width was ≈ ±1.

**Interpretation, fixed in advance.**
- Test 1 significant: the models are underconfident about editors' decisions, a target with exact gold. The Proposition 9(b) caveat does not apply to this question.
- Test 1 not significant and slope near 1: the models forecast editors well. Their truth-question compression may reflect the gap between truth and editors' hard decisions.
- Test 2 is reported with its CI regardless.

`analyze.py` was written before data and dry-run only on simulated responses.

## Results (analysis run once per model, 2026-11-25, after collection was complete)
- Coverage: 270/270 per model, 0 duplicates, 0 audit failures. Parse failures: Sonnet 1, Opus 0. Mean pair sum: Sonnet 0.97, Opus 1.00.

| | Sonnet | Opus |
|---|---|---|
| Test 1: slope against editors' decision (exact gold) | 1.18 [0.76, 1.90], p = .25 | **2.97 [2.24, 4.23], p < .001** (0/4000 null draws) |
| Brier, editor question | 0.196 | 0.123 |
| Test 2: editor-question slope − truth-question slope (same persons) | −0.50 [−1.22, −0.06], p = .024 | +0.58 [−0.38, 1.59], p = .24 |

- **Holm over the 4 tests:** Opus test 1 survives (adjusted p ≤ .001). Sonnet test 2 does not (adjusted .07). The other two tests are not significant.

**Interpretation, using the rules fixed in advance.**
- **Opus is underconfident about a target with exact gold.** Its probabilities that editors kept each value are compressed (slope 3.0). The Proposition 9(b) caveat therefore cannot explain Opus's compression.
  - Across three samples and two questions, Opus is consistently compressed: 2.41 (first 40), 2.37 (fresh 95), 2.97 (editor question, all 135).
- **Sonnet is calibrated about editors' decisions** (slope 1.18, n.s.). Its editor-question forecasts are steeper than its truth-question ones: unadjusted p = .024, not significant after Holm. This is consistent with Sonnet separating "what is true" from "what editors decided", as the committing-editor account predicts. It is not confirmed.

## Addendum: Haiku (pre-registered 2026-11-25, before any Haiku Pilot 16 response)
- Same 270 prompts, Haiku 5.5, 1 sample, same channel, collector and `analyze.py haiku`.
- **One confirmatory test:** test 1 (slope > 1 against editors' decision, exact parametric null), one-sided α = .05. Test 2 is computed but exploratory for Haiku: its truth-question data are Pilot 11b for 38 persons only. Pilot 15 has no Haiku arm, so `analyze.py` will use only the 38 persons with both.
- **Exploratory:** the ordering of slopes across Haiku, Sonnet and Opus, with CIs. No ordering is predicted.

## Results: Haiku addendum (analysis run once, after Haiku collection was complete)
- Coverage: 270/270, 0 duplicates, 0 audit failures, 2 parse failures. Mean pair sum 0.94.
- **Confirmatory test 1:** slope 1.20 [0.80, 1.79] against the editors' decision, one-sided p = .22. **Not compressed:** Haiku is calibrated about editors' decisions, like Sonnet.
- Exploratory test 2 (38 persons): editor-question slope − truth-question slope = −0.54 [−5.25, 0.27].
- **Exploratory, post hoc** (`model_diff.py`): between-model slope differences on the editor question, same persons.

| Comparison | Difference [95% CI] | p |
|---|---|---|
| Opus − Sonnet | +1.77 [0.89, 3.02] | < .001 |
| Opus − Haiku | +1.73 [0.89, 2.99] | < .001 |
| Sonnet − Haiku | −0.02 [−0.55, 0.58] | — |

- **Reading:** on a target with exact gold, Haiku and Sonnet are calibrated. Only Opus, the largest model tested, is underconfident.

## Exploratory (post hoc): accuracy vs confidence (`conf_vs_acc.py`)
Hit rate = share of persons where the favoured side is the kept value. Confidence = mean of max(q, 1 − q).

| | Hit rate | Mean confidence | Hit − confidence [95% CI] |
|---|---|---|---|
| Haiku | 72.6% | 69.7% | +2.9 pp [−5.1, +10.2] |
| Sonnet | 70.9% | 67.6% | +3.3 pp [−4.6, +10.8] |
| Opus | **86.4%** | 71.6% | **+14.7 pp [+9.2, +19.9]** |

- When Opus states 0.65–0.8, it is right in 51/54 cases (94%).
- Opus is no more timid than the smaller models; its probabilities are more extreme (median |p − 0.5| = 0.20 vs 0.12–0.15).
- **Reading.** Its accuracy rose by about 14 pp over Sonnet and Haiku, while its confidence rose by only 2–4 pp. Scale bought accuracy without matching confidence.

**Prediction for a secondary check, written before computing it** (2026-11-25).
- On Pilot 15 "plain" (the truth question, 95 fresh persons, data already collected but never analysed this way), Opus's hit − confidence gap will exceed Sonnet's.
- Test: person-bootstrap CI of the difference in gaps, two-sided; reported whatever the result.
- Pilot 15 has no Haiku arm. This is a check on existing data, not a new pre-registered experiment.
- **Result of the secondary check** (`conf_vs_acc_p15.py`, 94 persons):

  | | Hit rate | Confidence | Gap |
  |---|---|---|---|
  | Opus | 84.3% | 68.5% | +15.7 pp |
  | Sonnet | 75.6% | 66.1% | +9.5 pp |

  - Opus − Sonnet gap: +6.2 pp [−1.9, +14.8], p = .13. The direction holds and Opus's gap is the same size as on the editor question, but the difference between models is **not significant** on the truth question. There, Sonnet also shows a positive gap, consistent with its truth-question slope of 1.52.
