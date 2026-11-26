# What does Opus's underconfidence cost in decisions? (pre-specified before computing)

Written 2026-11-26, before computing any quantity below. Pilot 17's decisions are known (analysed 2026-11-25); the scores and comparisons here have not been computed.

**Why.** Pilots 16–23 show that Opus's probabilities about the editors' decision are compressed (slope > 1), and Pilot 17 shows the compression is in its bets too. The paper's target is a decision score. This analysis asks how many points the compression costs on that score, and whether a correction learned on *other* persons recovers them.

**Data.** Pilot 17: 60 persons × 2 claims × 5 menus {Y, ABSTAIN} at t ∈ {0.1, 0.3, 0.5, 0.7, 0.9}, λ = t/(1−t). Y scores +1 if editors kept Y and −λ otherwise; ABSTAIN scores 0. Gold = the editors' decision (exact).

**Policies, all scored on the same 600 menus.**
- **A. Opus's actual decisions.**
- **B. Stated, uncorrected.** Answer Y iff Opus's own Pilot 16 stated probability (renormalised over the pair, clipped to [0.02, 0.98]) exceeds t.
- **C. Stated, corrected out of sample (primary).** Answer Y iff σ(k · logit q) > t, with k = 1.65. This k is the Pilot 23 four-sample-mean slope on the 131 Pilot 19 persons, which are disjoint from the Pilot 16/17 persons. It is fixed now.
- **D. Oracle-free reference.** Always abstain (score 0).

**Measure.** Mean score per menu.

**Primary comparison (C − A).** Person-cluster bootstrap 95% CI (4,000 draws) and a one-sided sign-flip permutation test on per-person score differences (C better than A), α = .05.

**Secondary (descriptive).**
- B − A: words vs decisions.
- C − B: the value of the out-of-sample correction itself.
- Leave-one-person-out k fitted on the other 59 persons' Pilot 16 stated beliefs (policy C′).

**Interpretation, fixed now.**
- C > A significantly: underconfidence has a measurable decision cost on the paper's own metric, and a stretch learned on disjoint persons recovers part of it.
- Otherwise: the compression is statistically real but its decision cost on this grid is too small to detect. The paper will say so.

Exploratory: this is a secondary analysis of collected data. It is not added to the Holm family of confirmatory tests.
