# Pilot 39: does Opus's underconfidence cost it in its own granular answers? (pre-registered)

Written 2026-11-27 09:13 UTC, before any Pilot 39 response.

**Why.** An exploratory analysis (`paper/decision_cost.py`, 2026-11-27) found that the λ-optimal answers implied by Opus's cross-fitted *recalibrated* editor-question probabilities score higher than those implied by its stated probabilities. The gain was +0.036 per question at λ = 1 and +0.073 at λ = 4, on 607 persons, and every changed answer was a year instead of a hedge. That analysis inferred decisions from stated probabilities. This pilot asks Opus for the decisions themselves.

**Design.**
- Persons: the 341 whose clean editor-question probabilities exist (Pilot 36's 170 fresh screened persons, named arm; Pilot 38's 171).
- Prompts (`make_prompts.py`, 682):
  - documents byte-identical to each person's editor prompt;
  - Pilot 9/19's granular question ("In what year was X born?", year / decade / century / ABSTAIN);
  - the scoring rule at λ = 1 and λ = 4.
- Opus 5.5, 1 sample, clean channel as in Pilots 28–38. Only transcripts started after T0 = 2026-11-27T09:13:34Z count.

**Truth.** The editors' accepted year. This is a proxy for the true birth year (Proposition 8), and it is the same target the stated probabilities were elicited for.

**Confirmatory test** (1):
- **T1:** mean realised score of policy B minus Opus's actual answers (A) > 0, over person-λ pairs.
  - **B:** the λ-optimal node from Opus's stated editor-question probability, recalibrated by the slope fitted on the other half of persons (2-fold, 200 splits).
  - Paired person bootstrap, 4,000 draws, one-sided, α = .05.
  - Pairs whose actual answer is missing, unparsed or audit-failed are excluded, and the count is reported.

**Descriptive.**
- Per λ: the scores of A, B and C, where C is the λ-optimal node from the *un-recalibrated* stated probability.
- The hedge rates (non-year answers) of A and B.
- B − A per λ, and C − A (do decisions match words?).

**Interpretation, fixed in advance.**
- **T1 supported:** Opus's own granular answers leave score on the table that a reader of its recalibrated beliefs would collect. The underconfidence has a downstream cost in the paper's task.
- **Not supported:** the paper reports the cost only as inferred from stated probabilities (exploratory) and says that Opus's actual decisions do not show it.

`analyze.py` was dry-run only on simulated data.

**Interruption (recorded before any analysis).**
- The 5-hour usage limit stopped the last two relay batches (g_09, g_10) at about 04:37 ET on 2026-11-27. The limit reset at 07:50 ET.
- The remaining prompts were re-queued from `todo_resume_opus.json`, in the same clean channel.
- No Pilot 39 response has been examined.

## Results (analysis run once, after collection was complete)
- Coverage: 682/682 clean transcripts. 0 unclean, 0 audit failures. Unparsed: 1 (excluded, as fixed above). Pairs analysed: 681 on 341 persons.

| | λ = 1 | λ = 4 |
|---|---|---|
| A: Opus's actual answers (mean realised score) | 0.595 | 0.369 |
| B: recalibrated stated beliefs (cross-fitted) | 0.689 | 0.553 |
| C: stated beliefs, not recalibrated | 0.676 | 0.478 |
| Hedge rate (decade / century / abstain): A vs B | 45.7% vs 19.1% | 70.9% vs 52.9% |
| B − A [95% CI] | +0.095 [+0.033, +0.151] | +0.184 [+0.088, +0.289] |

- **T1:** B − A = **+0.139 [+0.076, +0.206]** per question, one-sided p < .00025 (0 of 4,000 draws). **Supported.**
- Descriptive: C − A = +0.095 [+0.043, +0.150] (p = .0005). Even Opus's *uncorrected* stated probabilities imply better answers than it gives.

**Interpretation, using the rule fixed in advance.**
- T1 supported: Opus's own granular answers leave score that a reader of its recalibrated beliefs would collect. The underconfidence has a downstream cost in the paper's task.
- The cost comes from hedging: Opus answers a decade, a century or ABSTAIN far more often than its beliefs warrant.
- Its decisions are also more cautious than its own words (C > A), matching the cautious decisions-vs-words offset seen elsewhere.
- Truth here is the editors' accepted year: a proxy for the true year, and exact for what editors kept.

**Exploratory decomposition** (`decompose.py`, run after the confirmatory analysis; asked by review round 4). B − A = (C − A) + (B − C):
- **C − A (decisions vs Opus's own stated beliefs):** +0.095 [+0.043, +0.152]. By λ: +0.081 (λ = 1), +0.109 (λ = 4).
- **B − C (recalibrating the beliefs):** +0.044 [+0.005, +0.079]. By λ: +0.013 [−0.022, +0.047] (λ = 1), +0.076 [+0.016, +0.131] (λ = 4).
- So about two thirds of the cost of Opus's own answers comes from decisions that hedge beyond its stated beliefs. The rest, mainly at λ = 4, comes from the beliefs' underconfidence.
