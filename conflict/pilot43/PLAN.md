# Pilot 43: does the name cue replicate for Sonnet on a second screened set? (pre-registered)

Written 2026-11-27 14:25 UTC, before any Pilot 43 response.

**Why.** Sonnet's name-cue evidence rests on one person set: Pilot 28, +0.50 [−0.04, +1.28], one-sided p = .032. Reviews flagged that no name-cue contrast survives global Holm. Opus was replicated on a fresh screened set (Pilot 36: +0.66, p = .007); Sonnet never was.

**Design.**
- Pilot 36's stage-2 prompts, byte-identical: 170 fresh persons neither model knows closed-book, named and invented, 680 prompts. Arms are interleaved in every batch.
- Sonnet 5.5, 1 sample, clean channel as in Pilots 28–42. Only transcripts started after T0 = 2026-11-27T14:25:27Z count.

**Confirmatory test** (1):
- **T1:** slope(invented) − slope(named) > 0, on persons complete in both arms. Paired person bootstrap, 4,000 draws, one-sided, α = .05, with Pilot 36's estimator.

**Descriptive.** Named slope (parametric-null p), and confidence, hit rate and log loss per arm.

**Interpretation, fixed in advance.**
- **T1 supported:** Sonnet's name cue replicates on a second screened set. The paper states it for both models on two sets each.
- **Not supported:** the paper says Sonnet's effect is shown on one set only.

`analyze.py` was dry-run only on simulated data.

**Stopped (recorded before any analysis), 2026-11-27.**
- The 5-hour usage limit interrupted collection at 150 of 680 transcripts. The user then ended the research loop.
- Pilot 43 was **not completed and was not analysed**. No response was examined, and no result is reported.
- The paper keeps its statement that Sonnet's name cue is shown on one person set only (Pilot 28).
- The partial raw file is kept for the record. Re-running the remaining prompts with `collect.py`'s resume queue would complete the pre-registered design.
