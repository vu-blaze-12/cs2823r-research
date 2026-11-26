# Pilot 34: does the name cue reach Haiku? (pre-registered)

Written 2026-11-26 22:50 UTC, before any Pilot 34 response.

**Why.** In a clean, concurrent design an invented name lowers Opus's and Sonnet's confidence without changing accuracy: slopes +0.81 and +0.50 (Pilot 28). This pilot asks whether the effect extends to the smallest model, Haiku, so the finding covers all three model sizes tested.

**Design.**
- The Pilot 28 prompts: Pilot 19's named editor prompts plus Pilot 26's invented-name prompts, 262 each, byte-identical. Haiku 5.5 answers each once (524 prompts, shuffled together).
- Clean channel as in Pilots 28–33. Only transcripts started after T0 = 2026-11-26T22:45:47Z count.
- Fixed caveat: Haiku used web search in Pilot 19's screen. Any tool use fails the audit, and the transcript is excluded, not retried. The number excluded will be reported.

**Confirmatory test** (1):
- **T1:** slope(invented) − slope(named) > 0, on persons complete in both arms. Paired person bootstrap, 4,000 draws, one-sided, α = .05.

**Descriptive.**
- Haiku's named slope with its parametric-null p-value. (Haiku was not significantly compressed in Pilots 16 and 19.)
- Confidence, hit rate and log loss per arm.

**Interpretation, fixed in advance.**
- T1 supported: the name cue reaches all three models.
- Not supported: the effect is shown for Opus and Sonnet only. The paper says so. If Haiku's named slope is near 1, the paper adds that a model that is not compressed may have little confidence left to lose.

`analyze.py` is Pilot 28's analysis restricted to Haiku with one sample per arm. It was dry-run only on simulated data.
