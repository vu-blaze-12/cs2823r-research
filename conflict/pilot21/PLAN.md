# Pilot 21: do menu decisions reveal beliefs when no posterior is stated? (pre-registered)

Written 2026-11-25, before any Pilot 21 response. Prompted by a mock review (W4).
- Menus were validated only where the model had computed an explicit posterior (Pilot 10).
- They are used to interpret settings where none is stated.

**Items.** Pilot 14's 80 "unstated process" claims (14u):
- fictional persons;
- track-record counts per source;
- no generative description.

The exact generator posterior is known, and Pilot 14 found that *stated* probabilities sit above it (a closed-world default: logit shift +0.70 for Sonnet, +0.51 for Opus).

**Design.**
- The 14u prompt up to "Question:" is kept byte-identical. The verbal question is replaced by Pilot 11's binary menu: {Y, ABSTAIN} at t ∈ {0.1, 0.3, 0.5, 0.7, 0.9}, λ = t/(1−t).
- 400 prompts per model; Sonnet 5.5 and Opus 5.5, 1 sample each, audited relay channel.
- Revealed belief = the threshold bin implied by the number of Y answers (Pilot 11 estimator). Non-monotone sweeps are reported.

**Confirmatory tests** (per model; Holm over the 4):
- **A. Decisions show the known bias.** Revealed bin minus exact bin, per claim. One-sided sign test: more claims above than below.
  - If decisions measure the same beliefs as words, they should show the closed-world overconfidence that the verbal answers did.
- **B. Said vs done.** Revealed bin vs the bin of the model's own Pilot 14 verbal probability for the same claim. Two-sided sign test on discordant claims.

**Interpretation, fixed in advance.**
- A supported and B not: decisions reveal the same (biased) beliefs that words state, even with no stated posterior. This validates menus as a belief measure where gold is absent.
- A not supported: decisions do not show the bias that words show. Words and decisions dissociate, and revealed-belief conclusions in unstated settings need caution.
- B significant: there is a systematic offset between decisions and words. Its direction is reported.

**Interruption (recorded before any analysis).** The 5-hour usage limit stopped collection (reset 15:50 ET, 2026-11-25). Prompts without a completed transcript are re-queued (`todo_resume_{model}_*.json`). Duplicates are resolved by the earliest completed transcript.
