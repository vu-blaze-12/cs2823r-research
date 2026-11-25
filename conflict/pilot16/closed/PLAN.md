# Pilot 16 memorization check: Opus closed-book (pre-registered)

Written 2026-11-25, before any response.

**Why.** The 135 persons were screened as non-memorized using *Sonnet's* closed-book answers (Pilot 9). Opus may know some of the birth years. The prompts say to use only the documents. Opus could therefore *pick* the right side from memory while stating document-based probabilities, which would look like underconfidence (and like extra accuracy) but would mean something different.

**Design.**
- Pilot 9's byte-identical closed-book prompt (λ = 0) for all 135 persons, given to Opus 5.5. 1 sample, audited channel.
- **Known** = the closed-book answer is the accepted year, at year level.

**Analyses** (fixed now; nothing here is a significance test of a new hypothesis):
1. The number of Opus-known persons.
2. Pilot 16 Opus re-run on the non-known persons: slope with CI, and hit-rate − confidence gap with CI.
3. Opus's hit rate on known vs non-known persons.

**Decision rule.**
- Opus's compression (slope > 1, gap > 0) is attributed to memory if, on the non-known persons, the slope CI includes 1 *and* the gap CI includes 0.
- Otherwise the paper reports that the compression survives excluding memorized persons, with the new estimates.

## Results (analysis run once, after collection was complete)
- Coverage: 135/135, 0 audit failures, 0 parse failures. **Opus knows 13/135 persons closed-book** (gives the accepted year).

| Opus, Pilot 16 editor question | n | Slope [95% CI] | Hit rate | Hit − confidence [95% CI] |
|---|---|---|---|---|
| All persons | 135 | 2.97 [2.24, 4.23] | 86.4% | +14.7 pp [+9.2, +19.9] |
| **Not known closed-book** | **122** | **3.25 [2.49, 4.50]** | 85.7% | **+15.3 pp [+9.7, +20.7]** |
| Known closed-book | 13 | 1.54 [0.80, 27.8] | 92.3% | +9.8 pp |

- **Decision, by the rule fixed in advance:** the compression survives excluding Opus-memorized persons.
- Opus's excess accuracy and underconfidence do not come from remembered birth years.
