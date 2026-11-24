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
