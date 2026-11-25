# Theory notes: granular answers from conflicting sources

All numeric claims marked ✔ are checked in `theory/checks/counterexamples.py` (exact enumeration).
Notation follows the proposal (`2823r-conflicts.pdf`):
- H is a laminar hierarchy over the leaves Ω.
- q is the reference prior; it has full support.
- I(S) = −log₂ Q(S) / H(q).
- P is the posterior given documents D.
- ES_λ(S) = P(S)(I(S)+λ) − λ.

Throughout, write p_N = P(N) and u_N = p_N · I(N). Then

  **ES_λ(N) = u_N + λ·p_N − λ.**

Every result below follows from this one line.

---

## 1. Shape of the ideal answer as λ varies

**Proposition A (the λ-path is an upper convex hull).** Plot every node N as the point (p_N, u_N). As λ grows from 0 to ∞, the ideal answer S*_λ visits the vertices of the upper concave envelope of these points in order:
- it starts at the vertex with the largest u;
- it ends at the root (1, 0);
- it switches from vertex j to vertex j+1 at λ_j = (u_j − u_{j+1}) / (p_{j+1} − p_j), the negative slope of the hull edge.

The value V(λ) = max_N ES_λ(N) is convex and non-increasing.

*Proof.* S*_λ maximizes a linear functional with direction (λ, 1) over a finite point set. ∎

Corollaries:
- (i) The proposal's Proposition 2 follows: along the path, p increases and u decreases, so I = u/p decreases.
- (ii) Some nodes are never ideal for any λ even though no other node has both higher p and higher u; these are the points strictly inside the hull.
- (iii) The posterior has full support whenever every error model gives every claim positive probability. In that case only the root has p = 1, so the root is the final vertex and abstention is ideal for all λ ≥ λ_last.

**Proposition B (the λ-path is not nested). ✔** Raising λ does *not* move the ideal answer to an ancestor; it can jump to a node disjoint from the previous one.
- Example, with years 1600–2009, a uniform prior and normalized I:
  - Posterior: 0.4 on 1957 and 0.06 on each year of the 1960s.
  - λ ∈ [0, 0.15): the ideal is 1957.
  - λ ∈ (0.15, 0.34): the ideal is the 1960s.
  - Larger λ: the century, then the root.
- Consequence: "coarsens as λ grows" is not the correct behavioral prediction. The correct prediction is the hull order in Proposition A.

**Proposition C (no strict refinement; a gold-free check).** Suppose a reasoner holds one belief P with full support, answers N at λ and M at λ′ > λ, and both answers are (weakly) optimal. Then M ⊊ N is impossible.
- *Proof.* Optimality at both λ gives (λ′−λ)(p_M − p_N) ≥ 0, so p_M ≥ p_N. But M ⊊ N gives p_M ≤ p_N, so p_M = p_N. Since Q(M) < Q(N), I(M) > I(N), so u_M > u_N and M strictly beats N at λ. Contradiction. ∎
- This is the correct gold-free version of the proposal's λ-monotonicity check. "Answer at λ′ is disjoint from the answer at λ" is *not* a violation (Proposition B).

## 2. Restricted questions ("which decade?")

Let A ⊆ H be the allowed answers. For "which decade?", A is the set of decades, centuries and the root.

**Proposition D (restriction).**
- If S*_λ ∈ A, then S*_λ(A) = S*_λ.
- The converse fails. The ideal answer to "which decade?" need not contain the ideal answer to "when?" ✔
  - Same posterior as in Proposition B, λ = 0: "when?" gives 1957 and "which decade?" gives the 1960s.
  - So the proposal's *level coherence* check ("the decade answer contains the when-answer") is **violated by the Bayes-optimal reasoner**. It is the hierarchical analogue of the familiar fact that the MAP leaf need not lie in the MAP cluster.
- **Valid gold-free check.** If the unrestricted answer lies in A (it is at decade level or coarser), the restricted answer must equal it, up to ties.

## 3. Revealed beliefs: one LP for every gold-free check

A *battery* is a set of decision problems k = 1..K. Each problem has a penalty λ_k, an allowed set A_k ⊆ H and the model's answer S_k. All problems share the same documents, or posterior-preserving variants of them: reordered documents, added declared c = 1 copies, added namesake documents.

The model is **rationalizable** if some single belief makes every answer optimal:

  ∃ P ∈ Δ(Ω): ES_{λ_k}(S_k; P) ≥ ES_{λ_k}(N; P) for all k and all N ∈ A_k.

Every constraint is **linear in P**, so rationalizability is an LP feasibility problem.

**Incoherence index.** Define

  ε*(battery) = min_{P∈Δ(Ω)} (1/K) Σ_k [ max_{N∈A_k} ES_k(N;P) − ES_k(S_k;P) ].

- This is an LP: one epigraph variable per k.
- ε* = 0 iff the battery is rationalizable.

**Proposition E (gold-free regret lower bound).** For *every* belief P̃, the model's mean regret on the battery under P̃ is at least ε*. This includes the true posterior of any generative model and any hand-assigned reliability.
- *Proof.* ε* is the minimum over P of exactly that quantity. ∎

**Regret decomposition.**

  R(P_true) = ε* (incoherence: gold-free and model-free) + [R(P_true) − ε*] (belief error, which needs the true posterior).

The decomposition separates "the model aggregates evidence into the wrong belief" from "no belief at all explains its answers". It does this without oracle prompting, which complements the proposal's oracle ladder (E5).

How the proposal's checks relate to the LP:
- **Subsumed** (they are the LP restricted to two problems): no strict refinement (Proposition C), restricted-level agreement (Proposition D), and invariance across posterior-preserving variants.
- **Not subsumed:** corroboration. Adding a claim changes the posterior, so it needs a model of the new source.

Limits:
- Ties make the test conservative: one P can make two different answers equally good. The lower bound is still valid.
- Overconfidence is invisible to the test. If P(S) = 1 for a leaf S, "always answer S" is rationalizable. Overconfidence is belief error and needs gold.

**Structural (parametric) revealed beliefs.** Restrict P to the generative family P_θ, for example with unknown reliabilities r or a copy weight w (copies count as likelihood^w). The set {θ : battery rationalizable under P_θ} is then the model's *revealed source credibility* or *revealed copy weight*. For example:
- w = 0 means copies are ignored, which is ideal for c = 1.
- w = 1 means copies are counted as independent sources.

This turns hypothesis 2 ("counting instead of weighing") into an estimated parameter rather than a violation rate.

### 3b. Θ-regret: one family of nested lower bounds

For any set Θ of admissible beliefs, define the **Θ-regret** of a battery:

  R_Θ = min_{P∈Θ} (mean regret of the battery under P).

Nesting Θ gives ordered bounds:

| Θ | R_Θ | needs |
|---|---|---|
| {P_true} | true regret | full generative model, true parameters |
| {P_r : r ∈ [0,1]^n}, stated error model | **charitable regret** | model structure only; reliabilities free |
| Δ(Ω) | ε* (incoherence) | nothing |

So R_true ≥ R_charitable ≥ ε*, and regret splits into three nonnegative parts:

  R_true = (R_true − R_char) [credibility misjudgment] + (R_char − ε*) [aggregation-structure error] + ε* [incoherence].

Uses:
- **R2b becomes principled.** Without a reliability table, use charitable regret ("regret under the most favorable reliabilities"), which needs no human survey to fix a convention.
- **Robust gold.** The proposal's robust-gold filter becomes R_Θ with Θ = the ±0.05 box. No items need to be dropped.

**Proposition G (overconfidence ≡ credulity). ✔ (`checks/tempering_equivalence.py`)**

Assume:
- q is uniform;
- errors are drawn from the prior, E(C|a) = q(C), for independent sources.

Then for every T > 0, the tempered posterior P_r^T equals P_{r′} exactly, where κ(r′_i) = κ(r_i)^T and κ(r) = (r + (1−r)q(C))/((1−r)q(C)).

*Proof.* Source i's likelihood is ∝ κ_i^{1[a∈C_i]}, so P_r ∝ ∏_i κ_i^{1[a∈C_i]}. Raising this to the power T gives the same form with κ_i^T. ∎

Consequences:
- No battery of decisions can tell "over-sharpened beliefs" (T > 1) from "trusts every source more". Under-confidence (T < 1) is likewise "trusts every source less".
- Overconfidence and credibility misjudgment are separately identified only when reliabilities are stated (R1), or when q is non-uniform, since tempering then also sharpens the prior.
- Under near-miss errors the equivalence is approximate. It held on every simulated item in revealed/power.py: the T = 3 tempered policy had zero charitable regret on all 300 items.

### 3c. Identification by menu design

**Free menus are weak.** With the full hierarchy as the menu, a λ-sweep reveals only the hull vertices.
- Any hull-ordered sequence is rationalizable, so "coarsen with λ" heuristics pass (revealed/power.py: 3% detected).
- Weak inequalities let ties rationalize almost anything. Example: two different years chosen at different λ are rationalizable only by p_A = p_B, a knife-edge belief.

**Binary menus elicit probabilities without asking for numbers.**
- Offer the menu {N, ABSTAIN} over a λ grid. The reasoner answers N iff p_N ≥ λ/(I(N)+λ).
- So the switch point λ_N reveals **p_N = λ_N / (I(N) + λ_N)** up to grid resolution. This is a proper-scoring-style elicitation through decisions alone.

**Proposition H (single crossing).** On the menu {N, ABSTAIN}, a reasoner with belief p_N answers N iff p_N(I(N)+λ) − λ ≥ 0, i.e. iff λ ≤ λ*_N = p_N·I(N)/(1 − p_N). Hence:
- **(i) Single crossing.** The choices are "N" for λ < λ*_N and "ABSTAIN" for λ > λ*_N. Answering ABSTAIN at λ but N at some λ′ > λ is incoherent under *every* belief. This is the binary-menu case of Proposition C.
- **(ii) Identification.** On a λ grid, the last λ answering N and the first λ abstaining bracket λ*_N, and therefore p_N = λ*_N/(I(N)+λ*_N).
- **(iii) Infinite crossing.** λ*_N = ∞ iff p_N = 1. A model that never abstains on N claims certainty (cf. §3d).

*Empirical instance.* In Pilot 4 (free menu), Sonnet's one model-free violation was exactly a crossing reversal: ABSTAIN at λ = 1, then the century at λ = 2.

**Gold-free coherence checks on the revealed probabilities.**
- Monotonicity under inclusion: N ⊆ N′ ⇒ p̂_N ≤ p̂_N′.
- Additivity over a partition: Σ_children p̂ = p̂_parent.
- Consistency with free-menu choices: the free-menu answer at λ must maximize p̂_N(I(N)+λ).

These are decision-derived analogues of the arbitrage checks of Paleka et al. (2412.18544). They apply unchanged to natural documents.

**Design consequence.** For identification, sweep λ on a few binary menus {N, ABSTAIN}: the node chosen on the free menu, its parent, its siblings, and the root. This beats more λ points on the free menu.

### 3d. λ-blindness ≡ certainty (identification limit)

A policy that gives the same answer N at every λ in a battery is Θ-rationalizable iff some P ∈ Θ makes N optimal at λ_max. This requires, among other things, p_N ≥ λ_max/(I(N)+λ_max). So λ-blindness is observationally a *certain* Bayesian, and it is caught only on items where Θ cannot produce that much certainty.

**Precise sufficient condition (2026-11-24, written for the paper's appendix).** For N ≠ Ω, take P uniform over N's leaves, so p_N = 1. Then N is optimal at every λ ≥ 0 iff max over M ⊊ N of (|M|/|N|)·I(M) ≤ I(N).
- This holds for every node of the year/decade/century hierarchy: a century gives 0.062 and 0.01, both ≤ 0.23; a decade gives 0.1 ≤ 0.62.
- The earlier informal phrase "rationalised by p_N = 1" needs this condition. A point mass on one leaf of N would make that leaf, not N, optimal.

**Test (`revealed/large_lambda.py`, 40 items).** Adding λ = 99 to the grid raises detection of the λ-blind threshold policy only from 17% to 23%. With reliabilities allowed up to 0.99, items whose sources partly agree can support near-certainty.

**Conclusion.** Detecting λ-blindness without gold needs a substantive bound on plausible credence, for example r ≤ 0.9 for a given source type. That bound must be argued for, for instance from the human survey in R2b. Menu design alone cannot supply it. Like Proposition G, this is a limit of decision-based evaluation and should be reported as such.

Computation: for dates at day level, Ω has about 1.5×10⁵ leaves. Solve by constraint generation:
1. Solve the LP over a working set of competitor nodes.
2. For the current P, find each problem's most violated competitor, using one bottom-up pass over the tree.
3. Add those competitors and re-solve.

## 4. The logical standard (proposal Proposition 1)

**Proposition 1 is ambiguous as stated, and the per-branch reading is false. ✔**
- Read step 2 per branch: for each kept tier-1 subset, keep the largest consistent tier-2 subset, and so on.
- Counterexample:
  - Leaves {1, 2, 3, 4}. Tier 1 has the claims {1,2} and {3,4}. Tier 2 has two claims, both {1}.
  - The stated construction gives L = {1, 3, 4}.
  - The lexicographic minimizer of (v₁, v₂) is {1}.
- **Fix.** Σ ranges over *globally* lexicographically maximal consistent subsets, i.e. maximize (|Σ∩T₁|, |Σ∩T₂|, …) lexicographically. Then L equals the set of leaves that lexicographically minimize the violation counts.
  - Proof: a leaf in ∩Σ satisfies exactly Σ, otherwise Σ would not be maximal. Conversely, the claims a lex-min leaf satisfies form a lex-max consistent set.
- This is lexicographic (cardinality-based) prioritized entailment (Benferhat et al. 1993; Lehmann 1995), *not* Brewka's preferred subtheories. Brewka's subtheories are inclusion-maximal, which is a different object. The citation should change.

**Proposition F (order of limits).** Let P₀ be the δ → 0 limit posterior. It is supported exactly on L.
- **lim_{λ→∞} lim_{δ→0} S*_λ = ⌈L⌉ = N_L.** Under P₀, only nodes containing L have p = 1; every other node has ES → −∞.
- **lim_{δ→0} lim_{λ→∞} S*_λ = Ω.** For fixed δ the posterior has full support, so abstention wins for large λ.
- The limits do not commute. For small δ, the logical standard is ideal exactly in a window λ ∈ (λ₀, Θ(δ^{−w_min})), where w_min is the smallest violation weight.
- So the logical standard is the Bayes answer for a reasoner that is "certain of the tier order but not infinitely risk-averse". That gives a precise sense in which annotators applying it approximate S*_λ.

## 5. Copies, corroboration and error models

**Copy invariance holds only for deterministic copies. ✔**
- A declared copier with copy probability c < 1 repeating claim C contributes the factor c + (1−c)[r·1[a∈C] + (1−r)E(C|a)].
- That factor depends on a, so the copier is partial corroboration. For r = 0.7 and E = 0.01, the in-C/out-of-C likelihood ratio is 1.00 at c = 1, 1.18 at c = 0.8 and 1.70 at c = 0.5.
- For E3 ("S* does not move as copies are added"), copies must be c = 1.
- Better: run E3 as a **dose–response** test with three arms whose ideal drift is known: c = 1 (no drift), c = 0.5 (slow drift) and independent sources (fast drift). A model that counts drifts equally in all three.

**Proposition 3 (corroboration) is tight: near-miss errors allow anti-corroboration. ✔**
- Setup: unreliable sources report an adjacent year with probability 0.45 per side, and r = 0.05.
- A source claiming 1960 is then evidence for 1959 and 1961 more than for 1960.
- Before the source: 0.25 / 0.6 / 0.15 on 1959 / 1960 / 1961, and the ideal answer is 1960.
- After: the ideal answer is 1959, which is disjoint from the claim.
- General condition for Proposition 3: the new claim's likelihood is constant off C and at least that constant on C. Monotone likelihood ratio alone is not enough when S* ⊋ C.
- The corroboration check must therefore be restricted to sources whose likelihood satisfies this condition.

## 5b. Margins: what a mean-regret benchmark can see

For an item at penalty λ, define the margin m = ES(S*) − max over non-ideal N of ES(N). A miss costs at least m. So

  E[regret] ≥ Σ_bins P(miss | m) · m.

**Reporting.** Report P(ideal | m) by margin band, not only mean regret, which is insensitive when misses are cheap.

**Empirical status.**
- An exploratory pattern in Pilots 1 and 3 suggested that frontier misses sit at small m.
- The pre-registered test (Pilot 6, 120 responses) **did not replicate it**. Sonnet is ideal on 29/30 at m < 0.01, with no slope.
- So with the process stated, Sonnet's posterior arithmetic is effectively exact. Margin-targeted sampling will not make R1 discriminative for this model, although it may for weaker ones.

## 6. Open threads
- How powerful is the battery? Which heuristic policies does it detect, and how tight is ε* against the true regret? (simulation)
- Selection bias of the robust-gold filter by conflict type. (simulation; T7 ties sit near decision boundaries by construction)
- Credal alternative to filtering: the robust regret min_{θ∈Θ} R(S; θ) is zero iff S is ideal under some admissible θ. This keeps boundary items instead of dropping them.

## Remark (binary menus under choice noise) ✔ `checks/menu_noise.py`
Proposition H assumes deterministic best responses. Under random-utility noise, where N is chosen with probability σ((p·I − λ(1−p))/τ) and each threshold is answered by an independent sample, the threshold-count estimator of p is **biased toward the centre of the threshold grid**. Simulated slope of the estimate on the true p: 0.97 at τ = 0.1, 0.90 at τ = 0.2, 0.74 at τ = 0.4.
- So *decision noise mimics belief compression.* Any "compressed" revealed scale, such as the Pilot 4 credibility scale, should be checked against a noise model.
- A pooled-τ logit MLE (per-item p, one shared τ) recovers slopes of 0.96 and 0.91 at τ = 0.2 and 0.4. τ is identified from non-monotone patterns and from how steep the switch is.
- **Pilot 4 check** ✔ `checks/pilot4_noise_bound.py`. Take a subject whose true P(winner) is 0.97–0.99. For noise alone to stop it committing at λ = 9 even 10–17% of the time, τ must be ≥ 0.3. That τ makes 27–30% of λ-patterns non-monotone, while Sonnet shows ≤ 1/30. **So choice noise cannot explain Pilot 4's compression.**
- What it cannot rule out is **over-caution**: risk aversion, or a miscalibrated mapping from belief to action. With the scoring rule stated, this is observationally the same as a lower belief. Pilot 10 measures it directly against an exact posterior: under over-caution, revealed p is below true p in R1, where beliefs are otherwise correct.

## Proxy attenuation (added 2026-11-25; paper Proposition 9, Appendix D)
- Setting: forecast q calibrated for the truth T (possibly with less information than the adjudicator); adjudicator verdict E with accuracies r1, r0 (r0 + r1 >= 1) and errors independent of q given T.
- Claim: logit P(E=1|q) has slope <= 1 in logit q everywhere (<= 2r-1 in the symmetric case). Proof: Q = a + cq, and Q(1-Q) >= c q(1-q) because q, 1-q >= q(1-q).
- Consequence: a recalibration slope > 1 against editors cannot come from editors' extra evidence or from document-independent editor error. The remaining alternatives are underconfidence about T, or editor errors that follow the cues the model sees.
- Check: `checks/proxy_slope.py` (grid bound; population slope under the null for r in [0.5, 1]; Monte Carlo p under the least favourable null r = 1: Sonnet .043, Opus .010, Haiku .097).
