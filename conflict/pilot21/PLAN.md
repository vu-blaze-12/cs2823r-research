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

## Results (analysis run once per model, after collection was complete)

| | Sonnet | Opus |
|---|---|---|
| Coverage | 400/400; 11 parse failures; 69/80 claims complete | 400/400; 0 parse failures; 80/80 claims complete |
| Non-monotone sweeps | 1 | 3 |
| **A:** revealed bin above / below exact | **28 / 1** (40 same), p = 5.6e-8 | **32 / 0** (48 same), p = 2.3e-10 |
| Spearman(revealed, exact) | 0.95 | 0.95 |
| **B:** revealed above / below verbal | 3 / **20** (46 same), p = .0005 | 4 / **14** (61 same), p = .031 |
| Context: verbal above / below exact | 38 / 1 | 36 / 0 |

- **Holm over the 4 tests:** all survive (largest adjusted p = .031).

**Interpretation, using the rules fixed in advance.**
- **A supported for both models.** With no stated posterior, menu decisions reveal the same closed-world overconfidence that the verbal answers show. They track the exact posterior's ordering (ρ = 0.95). This validates menus as a belief measure where gold is absent.
- **B significant for both models, in the same direction.** Decisions sit slightly *below* words: the decisions are biased like the words but less so. This matches Pilot 11's real-data pattern, where decisions were below words 22 vs 10. The paper should therefore say that menus reveal beliefs with a small, consistent cautious offset relative to stated probabilities.
