# Pilot 33: clean-channel re-run of Pilot 21 (do menus reveal beliefs with no stated posterior?) (pre-registered)

Written 2026-11-26 22:10 UTC, before any Pilot 33 response.

**Why.** Pilot 21 found two things, and it ran in the exposed channel:
- With no generative process stated, binary-menu decisions show the same closed-world overconfidence as the models' words (Sonnet 28 vs 1, Opus 32 vs 0).
- Decisions sit slightly below words (said vs done 3 vs 20 and 4 vs 14).

This is the last exposed result the paper relies on that has not been re-run.

**Design.**
- Pilot 21's 400 byte-identical menu prompts (80 claims × 5 thresholds), for Sonnet 5.5 and Opus 5.5 (800 prompts), 1 sample each.
- Clean channel as in Pilots 28–32. Only transcripts started after T0 = 2026-11-26T22:05:17Z count.

**Analysis.** `analyze.py` is Pilot 21's analysis with only its paths changed. Gold comes from Pilot 21 and responses from this pilot. Verbal probabilities for test B still come from Pilot 14, which predates the commit-message exposure. The code was checked on Pilot 21's existing data before any Pilot 33 response.

**Confirmatory tests** (as Pilot 21; per model; Holm over the 4):
- **A:** the revealed bin is above the exact bin more often than below (one-sided sign test).
- **B:** revealed vs verbal bin (two-sided sign test).

**Interpretation, fixed in advance.** As in Pilot 21. The paper follows the clean result where it differs.

## Results (analysis run once per model, after collection was complete)
- Coverage: 400/400 clean transcripts per model. 0 unclean, 0 audit failures. Unparsed menu answers: Sonnet 5, so 76/80 claims are complete; Opus 0, so 80/80. Non-monotone sweeps: 2 each.

| | Sonnet (clean) | Sonnet (Pilot 21) | Opus (clean) | Opus (Pilot 21) |
|---|---|---|---|---|
| **A:** revealed above / below exact | **27 / 2**, p = 8e-7 | 28 / 1 | **33 / 0**, p = 1e-10 | 32 / 0 |
| Spearman(revealed, exact) | 0.93 | 0.95 | 0.95 | 0.95 |
| **B:** revealed above / below verbal | 2 / **25**, p = 6e-6 | 3 / 20 | 6 / 14, p = .12 | 4 / 14 (p = .031) |

- Holm over the 4 tests: A (both models) and B (Sonnet) supported. B (Opus) is not significant.

**Interpretation, using the rule fixed in advance.**
- Without a stated posterior, decisions reveal the same closed-world bias as words, for both models. This replicates in the clean channel.
- Sonnet's decisions sit below its words, which replicates.
- Opus's offset points the same way but is not significant in the clean run, so the paper reports a cautious offset for Sonnet and only a non-significant tendency for Opus.
