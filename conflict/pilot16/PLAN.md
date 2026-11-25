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
