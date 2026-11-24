# Paper outline (working draft)

**Working title:** *What Do Language Models Believe About Their Sources? Bayes-Optimal Granular Answers and Revealed Beliefs Under Conflicting Evidence*

## Thesis
When documents conflict, the right answer is the most specific claim the evidence justifies. We make that exact with an ideal reasoner over a hierarchy of answers. Our results:
1. **Frontier models already compute the ideal answer when the evidence process is stated.**
2. **What remains is what models *assume* about sources when it is not stated.**
3. **Those assumptions can be measured from answers alone,** with gold-free bounds and clear identification limits.

## Contributions
1. **Theory of the target.**
   - ES = p·I + λ(p − 1) is linear in λ and in the belief.
   - The λ-path is an upper convex hull and is not nested; restricted questions need not cohere (Propositions A–D).
   - The logical (annotator) standard is an order-of-limits corner of the Bayes target (Proposition F).
   - Corrections to the natural "consistency checks" that the Bayes reasoner itself violates.
2. **Revealed-belief measurement.**
   - An LP over beliefs.
   - Θ-regret: nested gold-free lower bounds, and a three-way regret decomposition.
   - Identification limits: overconfidence ≡ credulity (Proposition G); λ-blindness ≡ certainty (§3d).
   - Binary-menu elicitation.
   - Power study on simulated policies.
3. **Empirical findings** (exact gold, pre-registered pilots):
   - R1 saturation: Sonnet is ideal on 71/72 contested items with up to 10 sources. *(Needs more models.)*
   - Dependence: copies are never counted; independent corroboration is under-weighted (v ≈ 0–0.25).
   - Revealed credibility scale: coherent but compressed.
   - Scale (Haiku): compliance and coherence fail first.
   - No reading cost with distractor-laden documents of about 1.7k tokens (Pilot 5).
   - No margin effect: ideal on 29/30 at margins < 0.01 (Pilot 6, pre-registered). This is a *failed replication* of an exploratory pattern and is reported as such.
   - Real conflicts (Wikidata census, Pilot 9, pre-registered): on unknown people the model sides with the editor-accepted value 59 vs 21, matches a public-track-record rule (75% vs 72%), and backs off under penalty. The earlier small-sample Pilot 7 "chance" result did not replicate.
   - Revealed trust in real source names tracks the editor-adjudication record (Pilot 8; ρ = +0.75, n = 8 sources). Unconditional deprecation rates are not a valid reliability proxy.
   - **Long context (exact gold, ~51k–123k tokens).** The stated-process task stays saturated through multi-hop traps at 83k tokens. It breaks only when dependent facts (catalogue values, dated amendments, references) are *far apart*. Same lines placed together: recovered (p = .035). Dose–response in the number of regions: flat to ~8, then declining. This is what keeps the R1 arm informative at the frontier. Scale comparison: Tier 5 (Sonnet; `longctx/PLAN5.md`).
4. **Benchmark design lessons:**
   - the robust-gold filter destroys λ-sensitivity;
   - E3's selection bias;
   - heuristic-solvable conflict types;
   - namesakes that need to be adversarial.

## Figures
1. **λ-path hull.** Points (p_N, u_N) with the hull path, illustrating the "1957 → 1960s" jump.
2. **Bound ladder** (`figs/ladder.png`, `fig_ladder.py`; done, Appendix B). True ≥ charitable ≥ ε* on simulated policies, with detection rates. A ladder for the real models still needs batteries with stated gold.
3. **Copies vs independent corroboration** (`figs/copies.png`, `fig_copies.py`; done). (a) Rate at which answers move toward the repeated claim, by arm. (b) Charitable regret vs assumed weight; the revealed weight is ≈ 0 for copies (normative 0) and ≈ 0–0.25 for independent papers (normative 1).
4. **Revealed credibility matrix** (`figs/credibility.png`, `fig_credibility.py`; done). Pairwise revealed P(row right), ordered but compressed (max 0.88). The Bradley–Terry magnitudes are degenerate under perfect separation, so the matrix is shown instead. The human comparison still needs the survey.
5. **Complexity, reading and margin curves.** Pilots 3, 5 and 6, all flat at the frontier, with Haiku for contrast.
6. **Real conflicts.** Side-taking with and without memorized items (Pilot 9). Revealed trust vs editor adjudication (Pilot 8).
8. **Beliefs from decisions** (`figs/beliefs.png`, `fig_beliefs.py`).
   - (a) Pilot 10: revealed and stated probabilities against the exact posterior; both lie on the diagonal.
   - (b) Pilot 11: calibration against the editor-accepted value on real conflicts. Both curves are steeper than the diagonal, i.e. underconfident.
7. **Long-context dispersion curve.** Ideal rate vs number of regions holding the dependent facts (K = 1 … ~95), per model, with the short-control level as a reference line.

## Gaps before submission
- **Models.** ≥ 3 frontier/API models plus ≥ 2 open-weight models, run through APIs (Inspect), not Claude subagents. This also removes the harness caveat.
- **Samples and n.** Pilots use 1–2 samples. Need ≥ 5 samples and ≥ 100 items per cell for the confirmatory claims.
- **Human credibility survey** for Figure 4. It needs an IRB check.
- **Natural documents (E7).** Wikidata deprecated-rank statements with reasons; ConfRAG items mapped to the hierarchy. Gold-free bounds only.
- **Binary-menu elicitation**, implemented and validated on synthetic items before natural ones.
- **Adversarial R1 items** that keep the stated-process arm informative: near-boundary posteriors, near-miss namesakes, many-source copy trees with c < 1.
