# Pilot 41: is the decisions-vs-words gap caution, or a difference of target? (pre-registered)

Written 2026-11-27 13:25 UTC, before any Pilot 41 response.

**Why.** In Pilots 39 and 40, models' granular answers about the *true* birth year score well below the answers their stated probabilities about the *editors' kept year* imply (Opus +0.095 and +0.175; Sonnet +0.107). Two readings:
- **Caution:** decisions hedge beyond beliefs.
- **Target:** a model can coherently be less sure of the truth than of the editors' verdict.

This pilot holds the target fixed.

**Design.**
- Pilot 39's 341 persons, documents and λ ∈ {1, 4} (682 prompts, `make_prompts.py`).
- The granular question asks which birth year the **editors kept**, and the scoring line says an answer is correct if the year the editors kept lies in it. Everything else is byte-identical in form to Pilot 39.
- Opus 5.5, 1 sample, clean channel as in Pilots 28–40. Only transcripts started after T0 = 2026-11-27T13:25:12Z count.

**Confirmatory tests** (2; Holm over the 2; paired person bootstrap over person-λ pairs, 4,000 draws, one-sided):
- **T1:** C − A > 0, where C is the λ-optimal node from Opus's stated editor probability (Pilots 36/38) and A is its actual editor-targeted answer. Same target, so a positive gap is caution.
- **T2:** A(Pilot 41) − A(Pilot 39) > 0, on the same person-λ pairs, scored against the editors' year. Asking about the editors' year improves Opus's answers, so the target accounts for part of the earlier gap.

**Descriptive.** Per λ: the scores of A, C, B (recalibrated) and Pilot 39's A, and the hedge rate of A.

**Interpretation, fixed in advance.**
- **T1 supported:** decisions hedge beyond stated beliefs even with the same target. The paper calls the gap caution.
- **T1 not supported:** the paper attributes the Pilot 39/40 gap mainly to the difference in target and drops "decisions are more cautious than words" for granular answers.
- **T2:** reported as the size of the target effect.

`analyze.py` was dry-run on simulated Pilot 41 answers only. Its T2 code read Pilot 39's already-analysed data.

**Deviation (recorded before any analysis).** One relay reported copying p41-Q21682567-L1 with an extra blank line. The byte-identity audit excludes that transcript, and the prompt will be re-queued once in the same clean channel.
- Re-queued prompt kept; collection closed at 682/682.

## Results (analysis run once, after collection was complete)
- Coverage: 682/682 clean transcripts. 0 unclean, 0 audit failures, 0 unparsed. Pairs: 682 on 341 persons. 681 pairs are matched to Pilot 39 (one Pilot 39 answer was unparsed).

| | λ = 1 | λ = 4 |
|---|---|---|
| A: actual answers, editor target (this pilot) | 0.650 | 0.482 |
| A, true-year target (Pilot 39) | 0.595 | 0.369 |
| C: λ-optimal from stated editor beliefs | 0.676 | 0.478 |
| B: recalibrated beliefs (cross-fitted) | 0.689 | 0.554 |
| Hedge rate of A: this pilot vs Pilot 39 | 32.3% vs 45.7% | 57.2% vs 70.9% |

- **T1:** C − A = +0.011 [−0.037, +0.062], p = .34, Holm .34. **Not supported.** By λ: +0.026, −0.004.
- **T2:** A(Pilot 41) − A(Pilot 39) = **+0.084 [+0.017, +0.150]**, p = .007, Holm .014. **Supported.**
- Descriptive: B − A = +0.055 [+0.011, +0.102].

**Interpretation, using the rule fixed in advance.**
- With the target held fixed, Opus's granular decisions match its stated beliefs. The gap in Pilots 39 and 40 is mainly a difference of target: asked about the true year, Opus hedges more than when asked about the editors' verdict. This is coherent if it trusts the editors' verdict more than any single claim about the truth (Proposition 8).
- The paper drops "decisions are more cautious than words" for granular answers.
- What remains of the cost is the beliefs' underconfidence: answering from recalibrated beliefs still scores +0.055 per question more than Opus's own matched-target answers (descriptive).
