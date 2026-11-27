# Pilot 40: do models' granular decisions hedge beyond their own stated beliefs? (pre-registered)

Written 2026-11-27 13:06 UTC, before any Pilot 40 response.

**Why.** In Pilot 39, Opus's own granular answers scored 0.095 per question below the answers its *uncorrected* stated editor probabilities imply (C − A), p = .0005. That comparison was descriptive. This pilot tests the decisions-vs-words gap, pre-registered:
- on a different person set (Pilot 19's 131 screened persons, pre-1900);
- for Opus and for Sonnet.

**Design.**
- Prompts (`make_prompts.py`, 262): documents byte-identical to each person's Pilot 19 editor prompt; Pilot 9/19's granular question at λ = 1 and λ = 4.
- Opus 5.5 and Sonnet 5.5, 1 sample each (524 transcripts), clean channel as in Pilots 28–39. Only transcripts started after T0 = 2026-11-27T13:06:14Z count.
- **Stated beliefs:** each model's clean editor-question probabilities from Pilot 28's named arm (Opus: mean logit of its 2 samples; Sonnet: 1 sample).
- **Truth:** the editors' accepted year, as in Pilot 39.

**Confirmatory tests** (2; Holm over the 2; paired person bootstrap over person-λ pairs, 4,000 draws, one-sided, α = .05):
- **T1 (Opus):** mean realised score of C (the λ-optimal node from the model's stated probability) minus A (its actual answer) > 0.
- **T2 (Sonnet):** the same.
- Pairs whose answer is missing, unparsed or audit-failed are excluded and counted.

**Descriptive.** Per λ: the scores of A and C, and A's hedge rate. B (cross-fitted recalibrated beliefs) − C, and B − A.

**Interpretation, fixed in advance.**
- **T1 supported:** Opus's decisions-vs-words gap replicates on a second person set, and the paper states it as a confirmed finding.
- **T1 not supported:** the paper reports it as seen in one set only.
- **T2:** whether the gap extends to Sonnet.

`analyze.py` (run with `P40_MODEL=opus` and `P40_MODEL=sonnet`) was dry-run only on simulated data.

## Results (analysis run once per model, after collection was complete)
- Coverage: 262/262 clean transcripts per model. 0 unclean, 0 audit failures.
- Unparsed or excluded pairs: Opus 0; Sonnet 7 (6 on persons with stated beliefs, and 1 Sonnet person lacks complete stated beliefs from Pilot 28).
- Pairs analysed: Opus 262 (131 persons), Sonnet 255 (130).

| | Opus λ = 1 | Opus λ = 4 | Sonnet λ = 1 | Sonnet λ = 4 |
|---|---|---|---|---|
| A: actual answers | 0.520 | 0.204 | 0.540 | 0.294 |
| C: λ-optimal from stated beliefs | 0.596 | 0.477 | 0.584 | 0.463 |
| B: recalibrated (cross-fitted) | 0.626 | 0.487 | 0.586 | 0.462 |
| Hedge rate of A | 58.8% | 83.2% | 59.1% | 86.7% |

- **T1 (Opus):** C − A = **+0.175 [+0.075, +0.291]**, p = .0003, Holm .0006. **Supported.**
- **T2 (Sonnet):** C − A = **+0.107 [+0.023, +0.208]**, p = .0035, Holm .0035. **Supported.**
- Descriptive: B − C is about 0 here (Opus +0.020 [−0.045, +0.075]; Sonnet +0.000). On this set the cost is almost entirely decisions vs stated beliefs.

**Interpretation, using the rule fixed in advance.**
- The decisions-vs-words gap replicates on a second person set for Opus, and extends to Sonnet: both models' granular answers hedge far more than their own stated probabilities warrant.
- **Caveat noted at analysis (applies to Pilot 39 too).** The stated probabilities answer "which year did the *editors* keep?", while the granular question asks for the *true* year. A model may coherently be less sure of the truth than of the editors' verdict. So the gap mixes caution with a difference in target. Pilot 41 is planned to separate them by asking for granular answers about the editors' kept year.
