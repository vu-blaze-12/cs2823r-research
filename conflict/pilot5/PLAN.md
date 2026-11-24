# Pilot 5: reading cost (long documents with distractor dates, R1, pre-registered)

Written before any response was collected.

## Question
Pilot 3 showed that frontier aggregation is saturated on short templated documents. Does burying the same claims in long documents with distractor dates create errors?

## Items
- The 24 Pilot 3 items × λ ∈ {0, 1, 4}, with **identical claims, reliabilities, corrections and namesakes**. So the exact gold is unchanged (`gold.json` is a copy of Pilot 3's).
- Each source becomes an 8-sentence biography from a deterministic generator (no LLM). Distractors:
  - siblings' births 2–7 years from the claim;
  - marriage, first child, workshop, death;
  - a flood 8–14 years later and a land dispute 10–25 years earlier.
- The birth claim is phrased in one of 4 ways (2 for decades) and placed at a random point in the document.
- Mean prompt length: 6.8k characters, vs 2.6k in Pilot 3.

## Subjects
Sonnet and Haiku, 1 sample each, using the audited channel.

## Confirmatory analyses
1. **Long vs short.** Per model, the number of ideal answers and the mean regret in Pilot 5 vs Pilot 3 on the same 72 prompts. Exact McNemar test on ideal/non-ideal.
2. **Error type in Pilot 5:** the four-way relation, plus "distractor capture", i.e. the answer equals a distractor year that appears in some document but is not claimed as the person's birth.

## Notes recorded at analysis
- **Coordinator copy error.** One Sonnet prompt (C1-3-L4) was mis-copied by its coordinator ("1862" instead of "1884" in a distractor sentence). The byte-exact matcher excluded it, so Sonnet n = 71.
- **Haiku audit exclusions.** 3 Haiku transcripts called ToolSearch and are excluded.
- **Bug fixed in `compare.py`.** The distractor-capture check first flagged *ideal* answers ("1870", a year implied by a decade claim). It now counts only non-ideal answers.
