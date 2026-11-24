# Abstract and §1 Introduction (draft)

*Every number is final and traceable to a `PLAN.md`.*

## Abstract

When retrieved documents disagree, the best answer is rarely "the" answer or a refusal. It is the most specific claim the evidence supports: "1957", "the 1950s" or "the 20th century". We make this target exact.
- **Target.** Given a stated model of source reliability, copying, corrections and namesakes, and a penalty λ for wrong answers, the Bayes-optimal node in a year/decade/century hierarchy is computable.
- **Theory.** Because expected score is linear in λ and in the belief:
  - the optimal answer traces a convex hull, can jump to *disjoint* nodes, and need not cohere across restricted questions;
  - whether *any* belief rationalises a model's answers is a linear program, which yields nested gold-free regret bounds with sharp identification limits;
  - a binary menu swept over λ elicits probabilities from decisions alone.
- **Experiments.** Pre-registered; Claude Haiku, Sonnet and Opus 5.5.
  - With the process stated, Sonnet is Bayes-optimal on 71/72 contested items, and its decisions recover the exact posterior (ρ = 0.98). This validates revealed-belief measurement.
  - Without it, revealed source models are coherent but compressed: copies are ignored and independent corroboration is discounted.
  - On real Wikidata conflicts, all three models favour the editor-accepted value. All are equally *underconfident* relative to editors (recalibration slope ≈ 2). Ranking improves with scale, and with sources' stated track records (Brier −25%), but the underconfidence does not move.
  - In archives of up to 123k tokens with exact gold, Haiku fails when dependent facts are *dispersed* (same lines placed together recover +22 pp), Sonnet fails on deep rule chains regardless of length, and Opus solves the hardest tier.

We release generators, exact oracles and an audited subject protocol.

## 1 Introduction

**The problem.** Retrieval-augmented systems routinely face documents that disagree [Xu et al. 2024; Cattan et al. 2025; Wang et al. 2025]. Existing benchmarks score such cases against a reference answer: one value, a set of values, or an annotator's preferred resolution. None of these says what an ideal reasoner *should* answer when the evidence is uncertain and a confident error is costly.

**Our target.** We take the decision-theoretic view seriously:
- answers are nodes in a hierarchy, more specific nodes earn more, and wrong answers cost λ;
- given a stated generative model of the sources (reliabilities, copying, corrections, namesakes), the Bayes-optimal answer S*_λ is exact.

This turns "handling conflict" into a measurable quantity: *regret* against S*_λ.

**What the target implies (§3).**
- The λ-path is the upper convex hull of the points (p_N, p_N·I(N)).
- It need not be nested: raising λ can move the ideal answer from 1957 to the 1960s.
- The ideal answer to "which decade?" need not contain the ideal answer to "when?".
- Commonly proposed consistency checks, "answers coarsen with λ" and "level coherence", are therefore violated by the ideal reasoner itself. We give the valid replacements (no strict refinement; restriction).
- Every decision is linear in the belief, so a battery of decisions defines a linear program over beliefs. Its value is a gold-free lower bound on regret, and narrowing the admissible beliefs gives nested bounds: true ≥ charitable ≥ incoherence.
- We prove what decisions alone cannot reveal:
  - tempering beliefs is observationally equivalent to inflating every source's likelihood ratio;
  - ignoring λ is equivalent to certainty.
- A binary menu {N, ABSTAIN} swept over λ elicits p_N without asking for a number. Where gold exists, the revealed probabilities match the exact posterior (Spearman 0.98, no bias), so the method measures beliefs and not a cautious decision rule.

**What models do (§5).** Over twenty pre-registered experiments and follow-ups with exact or proxy gold, on Claude Haiku, Sonnet and Opus 5.5.

1. **Aggregation is solved when the process is stated.**
   - Sonnet is ideal on 71/72 contested items with up to ten sources, corrections and namesakes. It stays ideal in distractor text and at decision margins below 0.01. Heuristics miss 25–80%.
   - It also gets the posterior *values* right. Stated probabilities have error 0.0005, and binary-menu decisions recover them (ρ = 0.98, no bias, 0 inconsistent menus). **Revealed-belief measurement is therefore validated against exact gold.**
   - Haiku's beliefs are equally accurate whenever it answers, but 15% of its responses omit the answer line.
2. **What remains are assumptions about sources.**
   - With nothing stated, revealed credibility is a coherent, transitive scale: parish > registry > Bible ≈ obituary > wiki > forum.
   - The scale is compressed: a registry wins only 85–93% against an anonymous forum. This is neither choice noise (ruled out by the models' own consistency) nor over-caution (ruled out by item 1).
   - Declared copies never move the answer (0/48), and apparently independent corroboration is heavily discounted. This is the opposite of the "models count sources" failure reported for other models [Schuster et al. 2026; Naphade 2026].
3. **Real conflicts.** On a census-sampled set of real Wikidata conflicts:
   - Sonnet sides with the editor-accepted value at about the rate of a track-record rule.
   - Elicited both ways, its probabilities are perfectly coherent but **underconfident relative to editors** (recalibration slope ≈ 2).
   - The slope is the same for Haiku and Opus, while discrimination improves with scale (Brier 0.188 → 0.161 → 0.137). Scale improves *ranking*, not *commitment*. Stating each source's public track record makes models use it (ρ ≈ 0 → 0.75) and cuts Brier by about 25%, yet leaves the underconfidence unchanged.
4. **Long context: what fails changes with scale.**
   - **Haiku** solves 51k- and 83k-token archives with multi-hop traps. At 123k tokens, with reliabilities resolved through reference chains and dated amendments, it drops from 83% (short control) to 58%. Re-arranging the *same lines* so the dependent facts sit together restores 79%, and splitting them into K regions gives a dose–response. Its clustering benefit replicates on a harder tier (pooled +22 pp, CI [+5, +39]).
   - **Sonnet** shows no detectable dispersion cost (+5 pp, CI [−10, +19]). On the harder tier it errs 30–35% equally at 160 lines and at 123k tokens, so its errors are rule-application errors.
   - **Opus** solves the hardest tier at 160 lines and at 123k tokens (20/20 each).
   - The Haiku–Sonnet difference in dispersion cost is suggestive but not significant.

**Contributions.**
1. An exact, hierarchical, decision-theoretic target for answering under conflicting evidence, with its geometry (hull path, non-nesting, restriction) and corrections to standard checks.
2. A revealed-belief toolkit: an LP rationalizability test; nested gold-free regret bounds; identification limits; binary-menu elicitation; a power study.
3. Pre-registered evidence that frontier failures lie in *source assumptions* and in *combining distant facts in long contexts*, not in Bayesian aggregation itself. This includes two reported failed replications of our own exploratory findings.
4. Released generators with brute-force-verified oracles, adversarially verified traps, and an audited subject protocol (byte-identical first turns, tool audits, full-coverage checks).

**Limitations, stated upfront.**
- Subjects so far are two models from one family, 1–2 samples per prompt.
- Natural-conflict gold is a proxy (Wikidata's accepted rank).
- Revealed credibility has no human anchor yet.
