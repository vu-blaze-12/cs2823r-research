# Pilot 26: which identity cue raises Opus's confidence? (pre-registered)

Written 2026-11-26 07:10 UTC, before any Pilot 26 response.

**Why.** Pilots 24 and 25 show that anonymising the editor-question prompts makes Opus and Sonnet more compressed: confidence falls and accuracy does not. Pilot 20's anonymisation bundled four changes:
1. the real name was replaced by an invented one;
2. the description was dropped (it is shown in the question for only 35 of the 131 persons; the rest have no description, or one with dates that was never shown);
3. source labels containing a name token were relabelled (6 persons);
4. the documents were re-shuffled.

This pilot separates the name from document order, and gives a descriptive look at the description.

**Arms** (`make_prompts.py`). Exact text substitution on Pilot 19's named prompts, so document order is unchanged:
- **noname:** the real name becomes Pilot 20's invented name for that person, everywhere. Name-bearing source labels become "a biographical dictionary", as in Pilot 20. The description is kept. 262 prompts, **2 samples each**.
- **nodesc:** the description is removed from the question; the real name is kept. Only the 35 persons whose question shows a description (70 prompts), 1 sample each.
- Opus 5.5, audited relay, strict parse, transcripts started after T0 = 2026-11-26T07:05:19Z. Replicates are assigned by start order. 594 prompts, shuffled.

**Confirmatory tests** (2; Holm within this study):
1. **Primary (the name alone).** Slope(noname, logit mean of 2 samples) − slope(named, logit mean of Pilot 23's first 2 samples, r1 and r2) > 0, on the same persons. Paired person bootstrap, 4,000 draws, one-sided.
2. Slope(noname mean) > 1. Exact parametric null.

**Descriptive.**
- noname vs Pilot 24's anonymised mean, on the same persons. This contrast captures document order plus, for 35 persons, the description. Bootstrap CI only.
- nodesc vs named on the 35 persons: slope, confidence.
- Confidence and hit rate per arm.

**Interpretation, fixed in advance.**
- Test 1 supported, with noname close to Pilot 24's anonymised slope: the invented name alone carries the effect. Recognisable naming, not document order or extra description, raises confidence.
- Test 1 not supported: the name alone does not detectably drive it. Document order or the other bundled changes may matter; the paper says the cue is not isolated.

`analyze.py` is written before data and dry-run only on simulated data.

**Amendment before data (07:20 UTC).** The dry run showed that averaging more samples reduces forecast noise and so lowers the slope. Comparing a 2-sample arm with a 4-sample mean would favour finding an effect. The named reference is therefore the mean of exactly 2 samples (Pilot 23 r1, r2), matching noname.
- Pilot 24's primary test used 2 anonymised vs 4 named samples. Its per-sample slopes are reported, and every anonymised single-sample slope (2.21–2.45) exceeds every named one (1.50–1.70). The paper notes this.

## Results (analysis run once, after collection was complete)
- Coverage: 594/594 (noname 2 × 262, nodesc 70). Audit failures 0, parse failures 0, no re-queue needed.

| Test | Result | p (one-sided) | Holm (2 tests) |
|---|---|---|---|
| 1. Slope(noname, 2-sample mean) − slope(named, Pilot 23 r1+r2) | 2.39 − 1.66 = **+0.72 [−0.07, +1.64]** | .035 | **.035, supported** (one-sided α = .05) |
| 2. Slope(noname mean) > 1 | **2.39 [1.76, 3.33]** | < .00025 | **supported** |

**Descriptive.**

| Arm (131 persons) | Slope | Hit rate | Mean confidence |
|---|---|---|---|
| Named (2 samples) | 1.66 | 79.7% | 0.705 |
| Invented name only, original document order | 2.39 | 77.3% | 0.667 |
| Full anonymisation (Pilot 24) | 2.38 | 78.3% | 0.666 |

- Full anonymisation − name only: **−0.01 [−0.28, +0.24]**.
- Description removed, real name kept (35 persons): slope 1.71 vs 1.90 named on the same persons; confidence 0.701 vs 0.702. No sign of an effect.

**Interpretation, using the rule fixed in advance.**
- Test 1 is supported, and the name-only arm reproduces the full anonymisation almost exactly. **The invented name alone carries the identity-cue effect.** Document order, the description and relabelled sources add nothing detectable.
- With an unfamiliar name, Opus becomes less confident (0.705 → 0.667) without becoming more accurate. This holds even though no model recalls these persons' birth years closed-book.
- Caveat: the 95% CI for Test 1 just includes 0. The one-sided test passes at .035. The effect's size matches Pilot 24's (+0.73) in a new sample.
