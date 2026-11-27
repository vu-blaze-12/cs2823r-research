# Pilot 42: matched-target control for Sonnet (pre-registered)

Written 2026-11-27 14:05 UTC, before any Pilot 42 response.

**Why.** In Pilot 40, Sonnet's granular answers about the *true* year scored +0.107 below the answers its stated *editor* probabilities imply. For Opus, Pilot 41 showed that most of such a gap is the change of target. A review (round 5) noted that Sonnet's gap is unresolved. This pilot runs the same control for Sonnet.

**Design.**
- Pilot 40's 131 persons and documents, at λ ∈ {1, 4} (262 prompts).
- The granular question asks which year the **editors kept**, with wording copied from Pilot 41.
- Sonnet 5.5, 1 sample, clean channel as in Pilots 28–41. Only transcripts started after T0 = 2026-11-27T14:05:29Z count.
- Stated beliefs: Sonnet's clean Pilot 28 editor probabilities, as in Pilot 40.

**Confirmatory tests** (2; Holm over the 2; paired person bootstrap, 4,000 draws, one-sided):
- **T1:** C − A > 0 with the matched target (Sonnet's decisions vs its stated beliefs).
- **T2:** A(Pilot 42) − A(Pilot 40, Sonnet) > 0 on the same person-λ pairs (the target effect). These are separate sessions, as in Pilot 41.

**Interpretation, fixed in advance.**
- **T1 not supported:** Sonnet, like Opus, follows its stated beliefs once the target is matched, and the paper says the Pilot 40 gap is a target effect for both models.
- **T1 supported:** Sonnet's decisions hedge beyond its beliefs even with a matched target (a genuine words–decisions offset), consistent with its menu offset in Pilots 21 and 33.

`analyze.py` was dry-run on simulated Pilot 42 answers. Its T2 code read Pilot 40's already-analysed data.
