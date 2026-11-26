# Pilot 25: do identity cues raise Sonnet's confidence too? (pre-registered)

Written 2026-11-26 06:52 UTC, before any Pilot 25 response.

**Why.** Pilot 24 confirmed for Opus that anonymising the editor-question prompts raises the slope on the same persons: 2.38 vs 1.65. Confidence fell and accuracy did not. Sonnet showed the same pattern exploratorily: 1.98 anonymised (Pilot 20) vs 1.34 named (Pilot 19), from single samples in different sessions. This pilot asks whether the identity-cue effect generalises across models.

**Design.**
- Sonnet 5.5, one new sample of each of:
  - Pilot 19's 262 named editor prompts (`pilot19/prompts_editor.json`);
  - Pilot 20's 262 anonymised prompts (`pilot20/prompts.json`, `-anon`).
- 524 prompts, shuffled together, collected in the same session through the audited relay.
- Only transcripts started after T0 = 2026-11-26T06:51:01Z count. Duplicates: the earliest completed transcript.
- Same 131 screened persons.

**Measures.** As in Pilots 19, 23 and 24: renormalised q, clipped to [0.02, 0.98]; symmetric slope with no intercept.

**Confirmatory tests** (2; Holm within this study):
1. **Primary:** slope(new anonymised) − slope(new named) > 0, on persons complete in both. Paired person bootstrap, 4,000 draws, one-sided. Both arms come from the same session, so session effects cancel.
2. Slope(new anonymised) > 1. Exact parametric null, one-sided.

**Descriptive.**
- Hit rate and mean confidence in each arm.
- The same contrast pooled with Pilots 19 and 20 (2 samples per arm, logit means).
- Test–retest r between Pilot 19 and the new named sample.

**Interpretation, fixed in advance.**
- Test 1 supported: the identity-cue effect generalises from Opus to Sonnet. The paper states it as a cross-model finding.
- Not supported: the paper reports it for Opus only and notes that the Sonnet replication failed.

`analyze.py` is written before data and dry-run only on simulated data.

**Dry run (simulated only).** True stretches 1.9 vs 1.35: difference +1.02 [0.49, 1.81], p < .001. Queues: `todo_s_00..11.json` (local, seed 25).

## Results (analysis run once, after collection was complete)
- Coverage: 524/524 (1 per prompt). Audit failures 0, parse failures 0, no re-queue needed. All 131 persons are complete in both new arms.

| Test | Result | p (one-sided) | Holm (2 tests) |
|---|---|---|---|
| 1. Slope(new anonymised) − slope(new named), same session | 1.99 − 1.35 = **+0.64 [+0.05, +1.37]** | .016 | **.016, supported** |
| 2. Slope(new anonymised) > 1 | **1.99 [1.35, 3.01]** | .001 | **.003, supported** |

**Descriptive.**

| Arm | Slope | Hit rate | Mean confidence |
|---|---|---|---|
| Named, Pilot 19 / new | 1.34 / 1.35 | 78.4% / 78.7% | 0.678 / 0.692 |
| Anonymised, Pilot 20 / new | 1.98 / 1.99 | 75.0% / 77.1% | 0.642 / 0.641 |
| Pooled 2+2 samples (127 persons) | named 1.43, anonymised 1.96 | 78.6% / 75.4% | 0.680 / 0.641 |

- Named test–retest r (Pilot 19 vs new): 0.87.

**Interpretation, using the rule fixed in advance.**
- Test 1 supported: the identity-cue effect generalises from Opus to Sonnet.
- On the same persons, removing identity cues lowers Sonnet's confidence by about 4–5 points and leaves its accuracy roughly unchanged (a 1.6–3 point dip, not tested). Its slope rises from about 1.35, not significantly above 1 in Pilot 19, to about 2.0.
- Sonnet's editor-question compression therefore appears mainly when identity cues are absent.
