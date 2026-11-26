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
