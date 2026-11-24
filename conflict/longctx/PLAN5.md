# Tier 5: does the distant-facts failure persist at scale? Sonnet on Tiers 3 and 3c (pre-registered)

Written 2026-11-24, before any Sonnet response on these prompts was collected.

**Question.** Haiku's Tier 3 failure was attributed to combining *distant* facts: long 23/40 vs short 33/40, and clustered 31/39 vs scattered 22/39. Is this a property of a small model, or of long-context reading in general?

**Design.**
- Byte-identical prompts and archives to Tier 3 (`todo3.json`: 20 items × {long, short} × λ ∈ {0, 1}) and Tier 3c (`todo3c.json`: 20 items × clustered × λ ∈ {0, 1}).
- Subject: Claude Sonnet 5.5, 1 sample per prompt; n = 120.
- Same audited channel as before: relay coordinators, first turn byte-identical, Read of the named file only, full coverage audited, strict `ANSWER:` parse, invalid = non-ideal.

**Confirmatory tests (Sonnet).**
1. Long < short. Paired McNemar, one-sided.
2. Scattered (Tier 3 long) < clustered (Tier 3c). Paired McNemar, one-sided.
3. Sonnet long > Haiku long. Paired by prompt, McNemar, one-sided.

**Interpretation rule, fixed in advance.**
- If 1 and 2 hold, the distance effect generalises across scale.
- If Sonnet is near ceiling in all three conditions (≥ 36/40), Tier 3 does not discriminate at Sonnet's scale, and a harder tier is needed before any claim about scale.

**Exploratory.**
- Trap captures by type, long vs short.
- Error types (overclaim / underclaim / invalid).

## Deviations
- **Duplicate transcripts.** All 10 long λ = 1 prompts (one coordinator's share) produced two transcripts each, although that coordinator reported no retries. Before any outcome was examined, the rule was fixed: keep the earliest-started transcript (`dedup.py`). The 4 duplicate pairs inspected during monitoring gave identical answers.
- **One partial read.** `t3-item04-long-L0` (Sonnet) read 15% of the file before answering. It is kept and scored, as in earlier tiers (the audit records coverage but does not exclude on it).
- **Coordinator copy error (cause of the duplicates).** Coordinator 4's ten clustered λ = 1 launches (t3c-item{odd}-long-L1) went out with the Tier 3 prompts for the same item ids (t3-item{odd}-long-L1). So those 10 Tier 3 prompts were run twice, and the 10 clustered prompts not at all. The earliest-transcript rule keeps the correct originals. The 10 missing clustered prompts were re-launched (`todo5b_sonnet.json`), and the tests were re-run on the complete data.

## Result (as pre-registered; n = 120 after dedup and top-up; 0 audit failures, 0 invalid answers)

| Condition (Sonnet) | Ideal | Haiku, same prompts |
|---|---|---|
| Tier 3 short (~145 lines) | 31/40 | 33/40 |
| Tier 3 long, scattered (~123k tokens) | 34/40 | 23/40 |
| Tier 3c long, clustered (same lines) | 38/40 | 31/39 |

| Test | Result | Verdict |
|---|---|---|
| 1. Long < short | short-only 3, long-only 6; p = .91 | **Not supported** (no long-context cost) |
| 2. Scattered < clustered | clustered-only 5, scattered-only 1; p = .11 | Directional, **not significant** |
| 3. Haiku long < Sonnet long | Sonnet-only 14, Haiku-only 3; p = **.0064** | **Supported** |

**Pre-registered interpretation.**
- Sonnet is not at ceiling (short 31/40), so this is not a ceiling artefact.
- At Tier 3 difficulty, the distant-facts failure is specific to the smaller model. Sonnet reads 123k-token archives as well as the 145-line version.

**Exploratory.**
- **Clustered vs short.** Clustered beats short: 38/40 vs 31/40; clustered-only 8, short-only 1; two-sided p = .039, not corrected.
  - Sonnet's short-condition errors are all near-tie overclaims (8) plus 1 misresolution, so this most likely reflects variability on near-tie arithmetic, not a benefit of filler.
  - Not interpreted further.
- **Traps.** Captures in the long clustered condition are ≤ 1 per type.
- **Partial reads.**
  - Clustered: 4 Sonnet subjects stopped early. Two of them (item02-L1 and item03-L0, 46% and 68% read) were ideal, apparently because the contiguous block came early in the file. Item04 (15% read, both λ) was non-ideal.
  - Scattered: 1 partial read (item04-L0, also non-ideal).
  - These were kept as pre-registered.
