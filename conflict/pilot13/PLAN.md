# Pilot 13: is underconfidence about *frequency evidence*? Exact gold with track records (pre-registered)

Written 2026-11-24, before any Pilot 13 response.

**Motivation.**
- On real conflicts, models are underconfident relative to editors (slope ≈ 2), and stating track records does not change that (Pilot 12).
- With stated *probabilities* of reliability, the same models are exactly calibrated (Pilot 10).
- So is the compression about converting *frequency* evidence ("correct in a of n checks") into reliability, or about real-world provenance and the proxy?

**Items** (`make_prompts.py`, seed 20261124).
- 40 conflicts: two sources claim different years. The process is stated, and r_i ~ U(0,1) is unknown.
- Each source's track record is "correct in a_i of n_i checks", with n_i ∈ {2, 5, 10, 20, 50, 100} and a_i uniform.
- **Exact posterior.** E[r_i | a_i, n_i] = (a_i + 1)/(n_i + 2). The posterior factorises through E[r_i] because the likelihood is linear in each r_i. Verified against 2-D numerical integration (max error 7×10⁻⁵).
- Each item is asked for P(year A) and P(year B) in separate prompts: 80 prompts.

**Subjects.** Sonnet and Opus, 1 sample each.

**Confirmatory (per model).**
1. **Calibration slope against exact gold.** Regress logit(model p) on logit(true p), with p clipped to [0.01, 0.99]. Item-cluster bootstrap CI.
   - slope < 1: model probabilities are compressed (underconfident) relative to the exact posterior;
   - slope ≈ 1: calibrated.
   - H0: slope = 1, two-sided via the CI.
2. **Mean |error|** against exact p. Compared descriptively with Pilot 10 (0.0005, stated probabilities).

**Exploratory.**
- Which reliability rule best reproduces the answers: (a+1)/(n+2) (exact), a/n (no shrinkage), or ignoring the record (r = 0.5)?
- Coherence: P(A) + P(B) ≤ 1.

**Interpretation, fixed in advance.**
- If both models are calibrated here (slope CI includes 1, |error| < 0.05), the real-conflict underconfidence is not a failure to use frequency evidence. It then reflects distrust of real provenance, or proxy mismatch.
- If they are compressed here too, frequency-to-reliability conversion is a sufficient mechanism.

## Interruption (recorded during collection, before analysis)
- The 5-hour usage limit stopped both coordinators: Sonnet at 24/80 and Opus at 20/80.
- After the 11:40 ET reset, only prompts without a completed transcript were re-queued (`todo_resume_*.json`).
- Duplicates are resolved by keeping the earliest completed transcript.

## Result (as pre-registered)
**Data.** 80/80 per model, 0 audit or parse failures. Spot-checked transcripts show explicit Beta-posterior-mean reasoning ("because r is independent across sources, using the mean is exact").

| | Sonnet | Opus |
|---|---|---|
| 1. Slope, logit(model) on logit(exact) [95% CI] | 0.999 [0.999, 1.000] | 1.001 [0.999, 1.004] |
| 2. Mean \|error\| | **0.0002** | **0.0005** |
| Best-matching rule (MAE) | exact (a+1)/(n+2): 0.0002 vs a/n 0.058 vs ignore 0.20 | exact: 0.0005 vs 0.058 vs 0.20 |
| Coherence: P(A) + P(B) > 1.02 | 0/40 | 0/40 |

**Pre-registered interpretation.** Both models are calibrated, so **the underconfidence on real conflicts (Pilots 11, 11b, 12) is not a failure to use frequency evidence.**
- Given a stated process, both models convert "correct in a of n" into reliability exactly: Laplace shrinkage plus factorisation.
- With the same kind of statistic attached to *real* sources (Pilot 12), they use it but stay compressed.
- The remaining candidates are therefore:
  - (i) the models' prior distrust of real-world provenance, e.g. a belief that editorial track records transfer imperfectly to a new dispute, or that the documents omit evidence;
  - (ii) proxy mismatch: editors decide with information beyond the two documents.
- Separating (i) from (ii) needs gold on real conflicts or a human anchor.

## Note added 2026-11-25 (superseded claims)
Statements in this file that stated track records leave the real-conflict compression unchanged (or that it is a stable property or a pure scale defect) rest on the 40 Pilot 11 persons. They **did not replicate** on 95 fresh persons in the pre-registered Pilot 15 (`pilot15/PLAN.md`). With track records stated, slopes were 1.08 (Sonnet) and 1.38 (Opus), neither significant, and a fixed stretch factor did not transfer.
