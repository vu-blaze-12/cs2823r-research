# Pilot 12: does stating sources' public track records fix calibration? (pre-registered)

Written 2026-11-24, before any Pilot 12 response.

**Motivation.**
- Pilots 11/11b: on real conflicts, Haiku, Sonnet and Opus discriminate the editor-accepted value but are underconfident relative to editors (slope ≈ 2).
- Their confidence does not track the sources' public editorial track record (Spearman ≈ 0).
- So: does *stating* that track record (an R2a-style intervention with real, leave-one-out statistics) change calibration and accuracy?

**Design.**
- The 80 Pilot 11 verbal prompts, identical except that each source line carries its track record: "kept in a of n other disputes" (leave-one-out over the v1 + v2 Wikidata pulls, excluding this person), or "no other disputes on record". A one-sentence note explains the statistic.
- Models: Sonnet and Opus, 1 sample each.
- Comparison: paired with the same model's Pilot 11/11b verbal answers.

**Confirmatory (per model, two-sided).**
1. **Brier.** Paired Wilcoxon on per-claim squared error, Pilot 12 vs Pilot 11.
2. **Use of the track record.** Spearman(track-record margin, P(A) − P(D)) in Pilot 12, against its Pilot 11 value of ≈ 0. Tested as > 0, one-sided.
3. **Recalibration slope.** Reported with a person-cluster bootstrap CI. Descriptive: does the CI still exclude 1?

**Caveat.** Track records are the editors' own past decisions, so they partly encode the proxy, though always on *other* persons. Improvement measures how far models can exploit public provenance statistics, not truth.

## Result (as pre-registered)
**Data.** 80/80 per model, 0 audit failures. Sonnet: 1 parse failure, so 79 paired claims.

| | Sonnet P11 → P12 | Opus P11 → P12 |
|---|---|---|
| 1. Brier | 0.161 → **0.118**, p = .002 | 0.137 → **0.102**, p = .008 |
| 2. Spearman(track-record margin, P(A) − P(D)) | −0.03 → **+0.76** (one-sided p < .0001) | −0.07 → **+0.74** (p < .0001) |
| 3. Recalibration slope [95% CI] | 2.25 → 2.39 [1.66, 4.52] | 2.39 → 2.16 [1.56, 4.06] |

**Reading.**
1. **Models do not seek out provenance, but they use it when it is stated.** Correlation with the track record goes from ≈ 0 to ≈ 0.75, and Brier improves by about 25% for both models.
2. **The underconfidence does not move.** Slopes stay at ≈ 2.2–2.4 with CIs excluding 1, even with decisive statistics in the prompt. Compression is a stable property of how these models commit under conflict, not a lack of information.
3. **Caveat.** Track records are editors' decisions on *other* persons. Part of the gain is the model learning the proxy's own regularities, which is exactly the provenance signal a RAG system could expose.

## Follow-up (exploratory, post hoc, 2026-11-25; no new data)
- **Count-implied reader q\*.** Each stated count gives a Laplace win rate. Sources are combined as independent pairwise odds (`followup/implied.py`).
  - q\* is calibrated against editors: slope 0.77 [0.43, 1.34] (Sonnet items) and 0.79 [0.44, 1.40] (Opus).
  - So a document-only reader of the counts is *not* underconfident relative to editors.
  - The editor proxy does not make every forecaster look compressed.
- **The models are better than q\* but encompass it.** Brier is 0.117 (Sonnet) and 0.099 (Opus) vs 0.18–0.19 for q\*.
  - In logit P(accepted) = b1·logit(model) + b2·logit(q\*), b2 is −0.79 [−4.5, 0.38] (Sonnet) and −1.23 [−3.7, 0.04] (Opus).
  - The counts add no information beyond the model's forecast. The models are not under-using the track records.
  - A naive regression of the model on q\* (slope ≈ 0.4) would wrongly suggest under-reaction. q\* is an imperfect predictor, so shrinking toward it is rational.
- **Pure scale defect.** A one-parameter logit stretch fit leave-one-person-out (`followup/loo_recal.py`) gives:

  | Data | Stretch k | Log loss |
  |---|---|---|
  | Pilot 12 Sonnet | 2.3 | 0.381 → 0.324 |
  | Pilot 12 Opus | 2.2 | 0.325 → 0.280 |
  | Pilot 11 Sonnet | 2.1 | 0.467 → 0.436 |
  | Pilot 11 Opus | 2.4 | 0.427 → 0.374 |
  | Pilot 11 Haiku | 1.9 | 0.546 → 0.553 (no gain) |

  - Brier changes by ≤ 0.005.
  - Reading: the real-conflict compression is a global confidence scale, not a failure to use provenance information.

## Note added 2026-11-25 (superseded claims)
Statements in this file that stated track records leave the real-conflict compression unchanged (or that it is a stable property or a pure scale defect) rest on the 40 Pilot 11 persons. They **did not replicate** on 95 fresh persons in the pre-registered Pilot 15 (`pilot15/PLAN.md`). With track records stated, slopes were 1.08 (Sonnet) and 1.38 (Opus), neither significant, and a fixed stretch factor did not transfer.
