# Tier 6: deeper dependencies at fixed length; does Sonnet show the distance effect? (pre-registered)

Written 2026-11-24, before any Tier 6 response. Motivation: on Tier 3, Sonnet shows no long-context cost (long 34/40 vs short 31/40; PLAN5). Its residual errors are near-tie overclaims in both conditions. Tier 6 removes near-ties and deepens the long-range dependencies instead.

## Items (`gen_long6.py`, seed 20261126; 20 accepted of 14,438)
- **Reference chains up to depth 4.** 14 of 20 items cite a depth-4 volume.
- **Withdrawals.** A dated withdrawal cites an amendment's identifier, and the latest *non-withdrawn* amendment applies. This is a new hop: entry → volume → reference chain → amendments → withdrawals.
- **Hard volumes cited preferentially.** 60% of target entries cite a volume of depth ≥ 2 or with a withdrawn amendment.
- **No near-ties.** The λ = 0 margin is ≥ 0.08 (median 0.149), so arithmetic precision is not the bottleneck.
- **Traps.** Each item has ≥ 2 answer-flipping reliability traps and ≥ 4 traps in total. Every trap is recomputed from each rendered file's actual line order (Tier 3 erratum). The parser's "correct" rule is asserted to reproduce gold on every archive.

## Conditions (`make_prompts6.py`)
- λ = 0 only.
- 20 items × {scattered (~123k tokens), clustered (identical lines, asserted, with the target blocks contiguous), short (~160 lines)} = 60 prompts.

## Subjects
- Primary: Sonnet 5.5, 1 sample.
- Secondary, if quota allows: Haiku 5.5.
- Same audited channel; earliest transcript kept if duplicated.

## Confirmatory tests (Sonnet)
1. **Scattered < short.** Paired McNemar, one-sided.
2. **Scattered < clustered.** Paired McNemar, one-sided.

## Interpretation rules, fixed in advance
- If short ≤ 10/20, the rules themselves are too hard for Sonnet. Then tests 1–2 are reported but not interpreted as a distance effect.
- If short ≥ 15/20 and test 2 holds, the distance effect generalises to Sonnet at a deeper dependency depth.

## Exploratory
- File-order trap captures by condition.
- Error-rule matching as in `error_rules.py`.

## Interruption (recorded during collection, before any analysis of this run)
- **What happened.** All coordinators stopped when the account hit its 5-hour usage limit (reset 06:40 ET, 2026-11-24).
- **How the run resumed.** Following the Pilot 9 precedent, the resume list holds every prompt without a completed transcript, meaning one with a non-empty final response (`todo*_resume_*.json`).
  - A transcript cut off by the limit has an empty response, so its prompt is re-run.
  - A completed but invalid answer is *not* re-run.
- **Duplicates** from the resume are resolved by the earliest *completed* transcript.

## Result: Sonnet (as pre-registered)
**Data.** n = 60, 0 audit failures, 0 invalid answers. Two clustered subjects stopped reading early (30% and 45% coverage); they are kept, as in all tiers.

| Condition | Ideal |
|---|---|
| scattered (~123k) | 13/20 |
| clustered (identical lines) | 12/20 |
| short (~160 lines) | 14/20 |

| Test | Result | Verdict |
|---|---|---|
| 1. Scattered < short | short-only 4, scattered-only 3; p = .50 | **Not supported** |
| 2. Scattered < clustered | clustered-only 5, scattered-only 6; p = .73 | **Not supported** |

**Interpretation rules.**
- Short = 14/20 falls between the two pre-set cut-offs (≤ 10: rules too hard; ≥ 15: a distance test is meaningful).
- **Tier 6 did make the task hard for Sonnet**: 30–40% errors, against 5–15% on Tier 3. But the difficulty is the *same* at 160 lines and at 123k tokens, scattered or clustered.
- At ~65–70% accuracy there is room to detect a distance cost, and none appears. Sonnet's errors are rule-application errors, not failures to integrate distant facts.

**Exploratory: errors matched to a mis-resolution rule.** They are spread over shallow reference resolution, first- and last-in-file amendments, ignored amendments and missed aliases, in every condition. No category is specific to the long conditions. Withdrawals were almost always respected (scattered 0/14 captures).

**Scale reading, across Tiers 3–6.**
- For Haiku, *dispersion* of dependent facts is the bottleneck: clustered beats scattered, with a dose–response in K.
- For Sonnet, dispersion costs nothing measurable at either difficulty. Its accuracy is set by the depth of the rules (Tier 3: ~85–95%; Tier 6: ~65%).
- A tempting reading is that the failure mode changes with scale, from *gathering* to *reasoning*. **But:** Sonnet's pooled clustering benefit is +5 pp (95% CI [−10, +19]) vs Haiku's +23 pp [+3, +44]. Pooled over Tiers 3 and 6, Haiku's benefit is +22 pp [+5, +39] and the model × arrangement interaction is **not established** (+17 pp, CI [−6, +39]; `longctx/pooled_dispersion.py`, exploratory). What is established is narrower: Sonnet has no detectable dispersion cost, and on Tier 6 its errors are equally frequent at 160 lines.

## Follow-up 6b (pre-registered before collection): a reasoning ladder on Tier 6 short
- **Motivation.** Sonnet's Tier 6 errors are equally frequent in the 160-line short version, so they are rule-application (reasoning) errors.
- **Design.** Claude Opus 5.5 on the 20 Tier 6 *short* prompts (byte-identical), λ = 0, 1 sample. Same audit.
- **Test.** Opus short > Sonnet short (14/20). Paired McNemar, one-sided.
- **Exploratory.**
  - The three-model ladder: Haiku, Sonnet and Opus on Tier 6 short.
  - Error-rule matching.

## Follow-up 6b result (as pre-registered)
**Data.** Opus: 20/20 matched, 0 audit failures, 0 parse failures.

| Model, Tier 6 short | Ideal |
|---|---|
| Haiku | 14/19 (provisional: Haiku run still completing) |
| Sonnet | 14/20 |
| **Opus** | **20/20** |

**Test.** Opus > Sonnet: Opus-only 6, Sonnet-only 0, one-sided p = **.016**. **Supported.**

**Reading.**
- The rule-application errors that cap Sonnet on Tier 6 (shallow references, amendment mis-resolution, missed aliases) vanish at Opus scale.
- Haiku and Sonnet are level on the short version. The ladder is not smooth: the step is between Sonnet and Opus.
- Open: whether Opus keeps 100% on the 123k-token scattered version. That would be 20 long reads.

## Follow-up 6c (pre-registered before collection): Opus on Tier 6 scattered
- **Motivation.** Opus solves the short version (20/20), so reasoning no longer limits it. Any loss on the identical-content 123k-token scattered version is therefore attributable to length × dispersion.
- **Design.** Opus on the 20 Tier 6 *scattered* prompts (byte-identical), λ = 0, 1 sample.
- **Test.** Scattered < short. Paired McNemar, one-sided.
- **Interpretation.** With short at 20/20, scattered ≤ 15/20 is a clear dispersion and length cost at Opus scale. Scattered ≥ 19/20 means the full task is solved at that scale.

## Result: Haiku (pre-specified secondary)
**Data.** n = 60, 0 audit failures, full coverage. 7 invalid answers (missing answer line): 4 short, 2 scattered, 1 clustered.

| Condition | Ideal |
|---|---|
| scattered | 14/20 |
| clustered | 18/20 |
| short | 16/20 (all 4 misses are invalid; 16/16 valid answers ideal) |

| Test | Result |
|---|---|
| 1. Scattered < short | p = .36 |
| 2. Scattered < clustered | clustered-only 6, scattered-only 2; p = .14 |

**Errors by condition (exploratory).** Substantive errors occur only in the long conditions:
- scattered: 3 match the first-in-file amendment rule, 1 is a missed alias;
- clustered: 1 matches the earliest-dated rule.

**Pooled dispersion effect, clustered − scattered** (`pooled_dispersion.py`; exploratory, item-cluster bootstrap):

| Model | Tier 3/3c | Tier 6 | Pooled |
|---|---|---|---|
| Haiku | +0.23 | +0.20 | **+0.22, 95% CI [+0.05, +0.39]** |
| Sonnet | +0.10 | −0.05 | +0.05 [−0.10, +0.19] |

- Interaction (Haiku − Sonnet), pooled: +0.17 [−0.06, +0.39], **still not established**.

**Three-model reading on Tier 6, short version (valid answers ideal).**

| Model | Short version |
|---|---|
| Haiku | 16/16 (plus 4 invalid) |
| Sonnet | 14/20 (0 invalid) |
| Opus | 20/20 |

- The ladder is not monotone in rule-application accuracy: on these 20 items, Sonnet makes substantive reasoning errors that Haiku does not. n is small, so this is not interpreted further.
- What does replicate across tiers is Haiku's dispersion cost.

## Follow-up 6c result (as pre-registered)
**Data.** Opus: 20/20 matched, 0 audit failures, full coverage on every read, 0 invalid answers.

| Opus | Ideal |
|---|---|
| scattered (~123k tokens) | **20/20** |
| short | 20/20 |

**Test.** No discordant pairs, so the test is undefined. Per the pre-set rule (scattered ≥ 19/20), **the full Tier 6 task is solved at Opus scale.**

**Three-model ladder on the identical Tier 6 items.**

| Model | Limited by | Scattered | Clustered | Short |
|---|---|---|---|---|
| Haiku | dispersion (and format compliance) | 14 | 18 | 16 (all misses invalid) |
| Sonnet | rule application, equally at 160 lines and 123k tokens | 13 | 12 | 14 |
| Opus | nothing detectable | 20 | — | 20 |

**Implication.** To stay informative at the frontier, the benchmark needs a harder tier, e.g. greater depth, more entries, or longer archives. Its current value is diagnostic: it separates *gathering* failures from *reasoning* failures with identical content.
