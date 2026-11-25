# Pilot 14: what produces the real-world compression? A 2×2 on identical items (pre-registered)

Written 2026-11-24, before any Pilot 14 response.

**Background.**
- Pilot 13 (process stated, generic source types): Sonnet and Opus are exact (slope 1.00).
- Pilot 12 (process unstated, real Wikidata sources): compressed (slope ≈ 2.2–2.4 against editors).
- Two factors differ between them. This pilot fills the other two cells on the **identical Pilot 13 items**: same persons, claims and track-record counts.

| | Generic source types | Real reference-work names |
|---|---|---|
| Process stated | Pilot 13: exact | **14r** (new) |
| Process unstated | **14u** (new) | ~ Pilot 12, real data |

- **14u.** No generative description. One sentence explains the track record. Same documents as Pilot 13.
- **14r.** Pilot 13's full stated process, but the two source types are replaced by real reference works (the 8 from Pilot 8, randomly paired per item).
- 160 prompts (80 per cell). Sonnet and Opus, 1 sample each.

**Gold.** The exact posterior under the process that generated the data (Pilot 13's).
- For 14r this is the normatively correct answer.
- For 14u it is the answer under the true generator. That generator is not stated, so a divergence measures the model's *default* assumptions (e.g. near-miss errors, a prior over reliability) rather than an error.

**Confirmatory (per model, per cell).**
1. Slope of logit(model p) on logit(exact p), with an item-cluster bootstrap CI. Slope < 1 means compression.
2. Paired per-claim |error|, cell vs Pilot 13. Wilcoxon, two-sided.

**Interpretation, fixed in advance.**
- 14u compressed and 14r exact: the compression comes from *not having a stated process* (default caution about unknown error structure), not from real names.
- 14r compressed: real source names override a stated model.
- Both exact: neither factor alone produces compression. The real-conflict compression would then need real data (provenance plus proxy).

## Result (as pre-registered)
**Data.**
- Sonnet: 160/160, 1 parse failure.
- Opus: 159/160. p14u-item31-B was never launched: its first launch hit a transient error, and the retry was blocked by the session's permission classifier. It was not worked around and is recorded as missing.
- 0 audit failures.

| Cell | Model | Slope vs exact [95% CI] | \|error\| | Same claims in Pilot 13 | Mean logit shift |
|---|---|---|---|---|---|
| 14r: stated, real names | Sonnet | 1.000 [0.999, 1.004] | 0.0009 | 0.0002 | +0.00 |
| 14r: stated, real names | Opus | 0.989 [0.962, 1.000] | 0.0006 | 0.0005 | +0.01 |
| 14u: unstated, generic | Sonnet | **1.235** [1.14, 1.36] | 0.136 | 0.0002 (p < .001) | **+0.70** |
| 14u: unstated, generic | Opus | **1.123** [1.06, 1.19] | 0.097 | 0.0005 (p < .001) | **+0.51** |

**Pre-registered interpretation.** Neither factor alone produces the compression seen on real data.
- **Real names do not override a stated model.** 14r is exact for both models.
- **An unstated process produces the *opposite* deviation.**
  - Probabilities rise above the generator's posterior and the slope exceeds 1.
  - Exploratory diagnosis: without a stated process, models assume one of the two claims is true and under-weight "both wrong".
  - Mean P(A) + P(B) is 0.95 (Sonnet) and 0.87 (Opus), against 0.69 under the generator.
  - Answers sit closer to the two-claim renormalised posterior (MAE 0.056 and 0.079) than to the true one (0.119 and 0.102).
  - Some transcripts do reason about "both wrong", so this is a default, not a rule.
- **Consequence.** The underconfidence on real conflicts (Pilots 11, 11b, 12) is not explained by an unstated process, by real source names, or by frequency evidence (Pilot 13). It requires real data: the models' distrust of real-world provenance, or editors using evidence beyond the documents.

## Note added 2026-11-25 (superseded claims)
Statements in this file that stated track records leave the real-conflict compression unchanged (or that it is a stable property or a pure scale defect) rest on the 40 Pilot 11 persons. They **did not replicate** on 95 fresh persons in the pre-registered Pilot 15 (`pilot15/PLAN.md`). With track records stated, slopes were 1.08 (Sonnet) and 1.38 (Opus), neither significant, and a fixed stretch factor did not transfer.
