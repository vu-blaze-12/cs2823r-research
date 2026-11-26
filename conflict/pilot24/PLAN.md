# Pilot 24: does anonymisation increase Opus's compression? (pre-registered)

Written 2026-11-26 06:35 UTC, before any Pilot 24 response.

**Why.** The same 131 persons (Pilot 19's screened set) give these Opus editor-question slopes:
- With real names: 1.59 (Pilot 19), and 1.50–1.70 across four samples (Pilot 23; slope of the 4-sample mean 1.65).
- Anonymised: 2.44 (Pilot 20, one sample, exploratory comparison).

The anonymised slope lies outside the range of the named resamples. That suggests identity cues make Opus *more confident* without making it more accurate (Pilot 20: 80% vs 79%). This comparison is post hoc, so this pilot tests it on new samples.

"Anonymised" means Pilot 20's manipulation: an invented name, no description, and source labels containing a name token replaced by "a biographical dictionary". The effect cannot be attributed to the name alone.

**Design.**
- Pilot 20's 262 byte-identical anonymised prompts (`pilot20/prompts.json`, ids ending `-anon`).
- Opus 5.5, **2 new samples per prompt** (524 prompts), audited relay channel, strict parse.
- Replicates a1 and a2 are assigned per prompt by transcript start order; extras are dropped. Transcripts started after T0 = 2026-11-26T06:34:05Z.

**Measures.** As in Pilots 19 and 23:
- renormalised q per person, clipped to [0.02, 0.98];
- symmetric slope with no intercept;
- multi-sample means averaged in logit space over available samples.

**Confirmatory tests** (2; Holm within this study):
1. **Primary.** Slope of the mean *new* anonymised forecast (a1, a2) minus slope of the mean named forecast (Pilot 19 + Pilot 23, 4 samples), on the same persons, is > 0. Paired person bootstrap (4,000 draws), one-sided. Pilot 20's anonymised sample is excluded from this test, so it is a replication on new data.
2. Slope of the mean new anonymised forecast > 1. Exact parametric null, one-sided.

**Descriptive.**
- Per-sample anonymised slopes (Pilot 20, a1, a2).
- Anonymised test–retest r.
- Hit rate and mean confidence, anonymised vs named.
- The 3-sample anonymised mean (including Pilot 20).

**Interpretation, fixed in advance.**
- Test 1 supported: removing identity cues makes Opus more compressed on the same persons. Its confidence, not its accuracy, depends on recognising who the record is about. The paper reports the effect as a confirmed prompt effect on the size of the compression.
- Test 1 not supported: Pilot 20's 2.44 is treated as within sample or session variation. The paper then says that anonymisation does not detectably change the compression.

`analyze.py` is written before data and dry-run only on simulated responses.

**Dry run (simulated data only).** True anonymised stretch 2.3 vs 1.65 named. Observed difference +0.48 [0.24, 0.79]; paired bootstrap p < .001. Queues: `todo_a_00..11.json` (44 prompts each, shuffled, seed 24). They are local only and regenerable.

## Results (analysis run once, after collection was complete)
- Coverage: 524/524 (2 per prompt). Audit failures 0, parse failures 0, no re-queue needed. All 131 persons are complete in every sample.

| Test | Result | p (one-sided) | Holm (2 tests) |
|---|---|---|---|
| 1. Slope (new anonymised mean) − slope (named mean) > 0 | 2.38 − 1.65 = **+0.73 [+0.02, +1.53]** | .023 | **.023, supported** |
| 2. Slope of the new anonymised mean > 1 | **2.38 [1.75, 3.29]** | < .00025 (0/4000) | **supported** |

**Per sample (descriptive).**

| | Slope | Hit rate | Mean confidence |
|---|---|---|---|
| Named, r0–r3 | 1.59, 1.70, 1.53, 1.50 | 76–81% | 0.704–0.710 |
| Anonymised, a0 (Pilot 20), a1, a2 | 2.44, 2.45, 2.21 | 78–80% | 0.667–0.668 |
| Means (4 named / 3 anonymised) | 1.65 / 2.42 | 79.1% / 77.5% | 0.706 / 0.666 |

- Anonymised test–retest r: 0.96, 0.97, 0.96.

**Interpretation, using the rule fixed in advance.**
- Test 1 supported: removing identity cues (invented name, no description, relabelled name-bearing sources) makes Opus more compressed on the same persons.
- Its confidence drops by about 4 points; its accuracy is essentially unchanged.
- So Opus's confidence, but not its accuracy, depends on recognising who the record is about, even for persons no model recalls closed-book.
- Caveat: the CI's lower bound is close to 0 (+0.02). The effect's size is uncertain, though its sign replicates on new data, and every anonymised sample is above every named sample.

## Post hoc robustness check (2026-11-26, after the analysis; prompted by the Pilot 26 dry run)
The primary test compared 2 anonymised samples with 4 named samples. Averaging more samples can lower a slope by reducing forecast noise, so `sensitivity_2v2.py` repeats the contrast with 2 named samples, for each of the 6 named pairs.
- Results (`sensitivity_2v2.json`): the difference is +0.68 to +0.81 in all six pairs, one-sided p = .009–.043. Named 2-sample means are 1.57–1.70.
- In these data, averaging barely changes the slope, and the conclusion does not depend on the sample-count asymmetry.
