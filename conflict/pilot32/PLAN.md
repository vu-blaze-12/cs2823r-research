# Pilot 32: clean-channel re-run of Pilot 18 (can Opus's compression be corrected in context?) (pre-registered)

Written 2026-11-26 22:05 UTC, before any Pilot 32 response.

**Why.** Pilot 18 ran in the exposed channel. There, Opus's own calibration record (feedback) halved its slope, from 3.19 to 1.65, while a stated log scoring rule did not detectably change it. Its baseline also came from an earlier session.

This pilot re-runs both conditions in the clean channel. The baseline is now Pilot 30's clean Opus answers to the same prompts, collected the same day in the same channel. That removes the session confound noted in Pilot 18.

**Design.**
- Pilot 18's 272 byte-identical prompts: half-B persons (68) × 2 claims × {feedback, score}.
- The feedback block is unchanged: its statistics come from the original Pilot 16 half-A answers and are part of the stimulus.
- Opus 5.5, 1 sample, clean channel as in Pilots 28–31. Only transcripts started after T0 = 2026-11-26T21:58:17Z count.

**Analysis.** `analyze.py` is Pilot 18's analysis with only its paths changed:
- the split comes from Pilot 18;
- condition responses come from this pilot;
- the baseline comes from Pilot 30's clean answers.

It was checked to run on Pilot 18's existing data before any Pilot 32 response.

**Confirmatory tests** (as Pilot 18; 4, Holm within this study):
1. Feedback reduces the slope vs baseline.
2. Feedback improves mean log loss.
3. Score reduces the slope.
4. Score improves log loss.

**Interpretation, fixed in advance.** As in Pilot 18:
- feedback works and score does not: the compression is correctable with calibration evidence but is not a reporting convention;
- score works: the compression is partly a reporting convention;
- neither works: the compression resists both.

A clean result that differs from Pilot 18 is reported as such, and the paper follows the clean result.
