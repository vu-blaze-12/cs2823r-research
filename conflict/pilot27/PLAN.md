# Pilot 27: is it unfamiliarity or fake-looking names? (pre-registered)

Written 2026-11-26 07:30 UTC, before any Pilot 27 response.

**Why.** Pilot 26 showed that an invented name alone ("Edrin Sallowmere") raises Opus's slope from 1.66 to 2.39 on the same persons, with no gain in accuracy. Two explanations predict this:
- **(a) Identity:** the model's confidence rests on the record matching the person it is about (a real person, even one it cannot recall).
- **(b) Fiction cue:** invented names look fictional, so the model treats the records as less trustworthy.

**Design.** A *swapped real name* arm separates them.
- Each person gets the real name of another person among the 131 (a seeded derangement with no shared name tokens). The name looks realistic but is the wrong person's.
- Substitution is exactly as in Pilot 26: document order unchanged, and source labels containing the person's own name tokens are relabelled.
- The description (shown for 35 persons) is removed so it cannot contradict the borrowed name. Pilot 26 found description removal had no effect.
- Opus 5.5, 2 samples per prompt (524 prompts), audited relay. Only transcripts started after T0 = 2026-11-26T07:27:12Z count.
- Caveat fixed now: borrowed names may not match the sources' nationality (for example an English name on Italian sources). This mismatch is part of the manipulation.

**Comparisons** (all 2-sample logit means on the same 131 persons):
- named: Pilot 23 r1, r2;
- invented: Pilot 26 noname, n1, n2;
- swapped: this pilot, w1, w2.

**Confirmatory tests** (2; Holm within this study; paired person bootstrap, 4,000 draws, one-sided):
1. **Identity test:** slope(swapped) − slope(named) > 0.
2. **Fiction-cue test:** slope(invented) − slope(swapped) > 0.

**Interpretation, fixed in advance.**
- 1 yes, 2 no: a realistic but wrong name has the same effect as an invented one. Confidence rests on the record being about the named person (identity), not on the name looking real.
- 1 no, 2 yes: only fake-looking names lower confidence. The effect is a fiction or plausibility cue.
- Both yes: both contribute.
- Neither: the swapped arm is intermediate and the paper reports that the explanation is not resolved.

**Descriptive.** Confidence and hit rate per arm, and the swapped slope's CI.

`analyze.py` is written before data and dry-run only on simulated data.

## Results (analysis run once, after collection was complete)
- Coverage: 524/524 (2 per prompt). Audit failures 0, parse failures 0, no re-queue needed.

| Test | Result | p (one-sided) | Holm (2 tests) |
|---|---|---|---|
| 1. Identity: slope(swapped) − slope(named) | 1.98 − 1.66 = +0.32 [−0.46, +1.10] | .20 | .20, not supported |
| 2. Fiction cue: slope(invented) − slope(swapped) | 2.39 − 1.98 = +0.40 [−0.10, +1.02] | .062 | .12, not supported |

**Descriptive (2-sample means, 131 persons).**

| Arm | Slope [95% CI] | Hit rate | Mean confidence |
|---|---|---|---|
| Named | 1.66 [1.16, 2.43] | 79.7% | 0.705 |
| Invented name | 2.39 [1.76, 3.33] | 77.3% | 0.667 |
| Swapped real name | 1.98 [1.38, 2.86] | **72.1%** | **0.662** |

**Interpretation, using the rule fixed in advance.**
- Neither test is supported. The swapped arm is intermediate, and **the explanation (identity vs fiction cue) is not resolved**.
- Exploratory, not tested: with a borrowed real name, confidence drops exactly as much as with an invented name (0.66 vs 0.67). But accuracy also falls (72% vs 77–80%), and that pulls the slope down.
- A plausible reading is that a wrong name that mismatches the sources (for example an English name on Italian archives) misleads Opus about which source to trust. It also stops trusting its documents as much.
- So the slope alone cannot separate the two explanations here.
