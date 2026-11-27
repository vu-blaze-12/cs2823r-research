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
