# Scale check: Haiku on the Pilot 1 and Pilot 2 prompts (exploratory)

- **Same prompts:** the Pilot 1 and Pilot 2 prompts, unchanged.
- **Same channel and parse rule:** as in the pilots.
- **Model:** `haiku` (claude-haiku-5-5), 1 sample per prompt, 132 subjects in total.
- **Same analyses** as the pilots: regret, revealed copy weight, the counting and weighing tests, and tie overclaiming.
- **Question (E8):** do the counting and overclaiming failures that Sonnet does not show appear in a smaller model?

## Notes recorded at analysis
- **Off-menu answers** (e.g. a single year to the decade question) are invalid and scored as wrong (−λ), like parse failures. They are excluded from the belief batteries.
  - This rule was added to `pilot/analyze.py` and `pilot2/analyze.py` when Haiku produced such answers.
  - Sonnet produced none, so its results are unchanged.
- **3 Haiku transcripts called ToolSearch** (apparently looking for the hand-back tool). They are excluded by the pre-registered audit rule.
