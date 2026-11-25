# Pilot 19: confirmatory cross-model replication on fresh persons (pre-registered)

Written 2026-11-25, before any Pilot 19 response.

**Why.** On the exact-gold editor question (Pilot 16, 135 persons), Opus was compressed (slope 2.97), while Sonnet (1.18) and Haiku (1.20) were not significantly so. The claims that Opus differs from the other two, and that Opus is more accurate without being more confident, rest on post hoc comparisons. This pilot tests them, pre-registered, on persons never used before, after removing anyone *any* model knows closed-book.

**Persons** (`make_prompts.py`, seed 20261129).
- Pool: the 390 census persons that pass Pilot 9's filters, were not used in Pilots 7 or 9, and have exactly one deprecated year. A random 160 are sampled.
- Documents are rendered with Pilot 9's code.

**Stage 1 (screen).**
- Pilot 9's closed-book prompt (λ = 0) for each of the 160 persons, given to Haiku, Sonnet and Opus 5.5 (480 prompts).
- A person is *known* if any model's closed-book answer is the accepted year; known persons are excluded.
- `analyze.py screen` writes `prompts_editor.json`.

**Stage 2 (editor question).**
- Pilot 16's editor question for both claims of every remaining person, for all three models.
- 1 sample each, audited relay channel, strict parse, earliest completed transcript.

**Measures.**
- Renormalised q, clipped to [0.02, 0.98].
- Symmetric slope without intercept.
- Gap = hit rate − mean confidence, excluding ties at 0.5.

**Confirmatory tests** (4; Holm within this study):
1. Opus slope > 1. Exact parametric null (E ~ Bernoulli(q)), one-sided.
2. Opus slope − Sonnet slope > 0. Person bootstrap, one-sided.
3. Opus slope − Haiku slope > 0. Person bootstrap, one-sided.
4. Opus gap − Sonnet gap > 0. Person bootstrap, one-sided.

The Opus − Haiku gap is exploratory.

**Power.** A dry run on simulated data with n ≈ 145 gave CIs of about ±0.8 on slope differences. Pilot 16's observed differences were +1.7 to +1.8.

**Interpretation, fixed in advance.**
- Tests 1–3 significant: "only Opus is compressed about editors' decisions" becomes a confirmatory, replicated claim on fresh persons.
- Test 4 significant: "Opus is more accurate than Sonnet without being correspondingly more confident" is confirmed.
- Any failure is reported as a failed replication in §5.5.

## Stage 1 result and deviation (recorded before stage 2 was launched)
- Coverage: 160/160 transcripts per model.
- **Deviation:** **Haiku called WebSearch in 135/160 closed-book transcripts.** The audit excludes these, so Haiku's memorization screen covers only 25 persons. They were not re-run: the protocol does not retry, and re-runs would likely search again.
  - Sonnet and Opus had 0 audit failures. Haiku used no tools in Pilot 16's editor question, where documents are supplied.
  - Consequence: persons Haiku knows may remain in stage 2. Haiku knew 2 of its 25 valid answers.
- **Known closed-book:** Opus 26, Sonnet 14, Haiku 2 (of 25 valid); known by any model: 29. **Kept: 131 persons (262 editor prompts per model).**
- Parse failures (counted as not known): Haiku 6, Sonnet 8+, Opus 0.

**Interruption (recorded before any analysis).** The 5-hour usage limit stopped stage 2 (reset 10:50 ET, 2026-11-25). Completed so far: Haiku 46, Sonnet 49, Opus 44 of 262 each. Prompts without a completed transcript are re-queued per model (`todo_resume_{model}_*.json`). Duplicates are resolved by the earliest completed transcript.

## Results (analysis run once, after collection was complete)
- Coverage (stage 2): 262/262 per model.
  - Audit failures: Haiku 2 (stray tool calls), Sonnet 0, Opus 0.
  - Parse failures: Haiku 7, Sonnet 2, Opus 0.
  - Persons with both claims: Haiku 122, Sonnet 129, Opus 131.

| Test | Result | p (one-sided) | Holm (4 tests) |
|---|---|---|---|
| 1. Opus slope > 1 | **1.59** | .010 | **.040, supported** |
| 2. Opus − Sonnet slope > 0 | +0.24 [−0.26, +0.78] | .16 | not supported |
| 3. Opus − Haiku slope > 0 | +0.49 [−0.01, +1.14] | .027 | .080, not supported |
| 4. Opus − Sonnet gap > 0 | −0.008 [−0.083, +0.067] | .60 | not supported |

- Descriptive:

  | | Hit rate | Mean confidence | Gap |
  |---|---|---|---|
  | Haiku | 76.1% | 69.8% | +4.8 pp |
  | Sonnet | 78.4% | 67.8% | +10.0 pp |
  | Opus | 80.6% | 70.6% | +9.7 pp |

- Exploratory (`explore_null.py`, post hoc) slopes:
  - Haiku 1.04 [0.66, 1.63], p(> 1) = .45;
  - Sonnet 1.34 [0.86, 2.15], p = .10;
  - Opus 1.59 [1.09, 2.36], p = .01.

**Interpretation, using the rules fixed in advance.**
- **Opus's compression about editors' decisions replicates on fresh, unmemorized persons**, though at a smaller size than in Pilot 16 (1.59 vs 2.97).
- **Neither the claim that Opus differs from Sonnet and Haiku nor the claim that Opus is more accurate without being more confident is confirmed.** Sonnet's gap equals Opus's here, and the ordering Haiku < Sonnet < Opus is not significant.
- Both cross-model claims are reported as failed replications. The Pilot 16 between-model differences were partly sample-specific.
