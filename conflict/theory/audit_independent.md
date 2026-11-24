# Independent mathematical audit of Section 3 (2823r-conflicts.pdf)

Scripts: `theory/audit_scripts/` (run with `../../.venv/bin/python <script>` from that folder).
`common.py` holds shared helpers: tiny exact (Fraction) hierarchies and the real date hierarchy
1600-01-01..2010-12-31 (150,115 days; levels day/month/year/decade/century/root; uniform q).
Unless noted, the error model is the paper's: with probability α a near miss (adjacent node at the
source's level), otherwise the node of a leaf drawn from q.

Summary table

| # | Claim | Verdict |
|---|---|---|
| 1 | Cover ⌈A⌉ unique (nodes containing A form a chain) | TRUE with assumptions (A ≠ ∅, H finite) |
| 2 | Posterior formula for independent sources | TRUE with assumptions (levels fixed/known or reliability-independent; E is a claim pmf; off-grid claims need the model extended) |
| 3 | Copy trees and corrections marginalize in closed form | TRUE with assumptions (corrections independent of the corrector's own claim, or a joint sum over coupled reliabilities) |
| 4 | O(n\|Ω\|) per item | TRUE with assumptions (O(1) factors, correction graph a forest; excludes the robust-gold filter) |
| 5 | E[TS\|D] = ES | TRUE with assumptions (a* drawn from the same posterior used for ES; item selection D-measurable). FALSE in R2b and in E3 as designed |
| 6 | ES has lower variance | TRUE in the weak sense (≤) |
| 7 | Four-way classification | TRUE as set theory; ill-defined when S*_λ is not unique, which T7 creates by design |
| 8 | Prop 1, concentration on lexicographic minimizers | TRUE (needs q(a) > 0, which the mass floor gives) |
| 9 | Prop 1, "This set equals L" | FALSE (only M ⊆ L holds) |
| 10 | Prop 2 (λ-monotonicity) and its proof | TRUE (needs λ ≥ 0). The ideal answer is NOT nested: it can jump to a disjoint node |
| 11 | Prop 3 (corroboration) | TRUE as stated; FALSE under the paper's own near-miss error model |
| 12 | Six gold-free checks satisfied by the ideal reasoner | 2 of 6 hold unconditionally; see §12 |
| 13 | Robust-gold filter | Leaves E[TS\|D]=ES intact, but biases the populations behind E1, E2 and E7 |
| 14 | Other | Intro tie example; N_L vs S*_λ order of limits; lower-tier corrections; I can exceed 1 |

---

## 1. Cover uniqueness

**Verdict: TRUE with unstated assumptions: A ≠ ∅ and H finite.**

If A ≠ ∅, any two nodes containing A intersect, so by laminarity they are nested. The nodes containing
A therefore form a chain, which is finite and contains Ω, so it has a least element. For A = ∅ every
node contains A and the nodes do not form a chain. In H = {{1},{2},{3},{1,2},Ω}, ⌈∅⌉ could be {1}, {2}
or {3}. This matters only if L can be empty. It cannot, provided "consistent" means a nonempty
intersection, so the fix is just "for nonempty A".
Script: `a01_cover.py`. Random laminar families give 0 nonempty A with a non-unique cover. The A = ∅
case returns three candidates.

## 2. Posterior formula for independent sources

**Verdict: TRUE with unstated assumptions.**

1. Sources are conditionally independent given a*.
2. Each source's level g_i is fixed and observed, or drawn independently of both a* and its
   reliability, and each level is a partition of Ω. Then the reliable likelihood is
   1[C_i = node_{g_i}(a)] = 1[a ∈ C_i].
3. E_i(C | a) is the probability that the error process *emits the claim* C, not the E-mass of the
   set C.
4. Off-grid claims. As written, step 2 says a reliable source reports "the node at its granularity
   level", so a reliable source can never say "born in March" (T1). For the formula to apply, the
   model must let g_i range over extra partitions, such as "month of year", that are not in H.

With these, enumerating the latent variables of the generator (reliable or not, near miss or not,
which neighbour, b ~ q) matches the formula exactly in Fractions. The check includes an off-grid
"parity" partition level.
Counterexample to dropping assumption 2: suppose reliable sources report at leaf level with
probability 9/10 and unreliable ones with probability 1/10. With r = 1/2 and a leaf claim {5}, the
exact P(5 | D) = 109/120 ≈ 0.908, but the formula gives 13/24 ≈ 0.542.
Script: `a02_posterior.py` (parts 1 and 1b).

Minimal restatement: "If sources are conditionally independent given a*, each source's level is known
(or chosen independently of a* and of its reliability), and E_i(C|a) is the probability that an
unreliable source emits claim C, then P(a|D) ∝ q(a)∏_i[r_i 1[a∈C_i] + (1−r_i)E_i(C_i|a)]. Off-grid
claims are emitted by sources whose level is an off-grid partition."

## 3. "Copy trees and corrections add factors that marginalize in closed form"

**Verdict: TRUE with unstated assumptions.**

- **Copier j of an observed parent p.** The exact factor is
  c_j 1[C_j = C_p] + (1−c_j)[r_j 1[a∈C_j] + (1−r_j)E_j(C_j|a)]. This matches enumeration exactly
  (`a02` part 2). If the parent is unobserved, one sums over its claim, which is still closed form.
  Treating the copier as independent instead is materially wrong: with c = 1/2, P(C_p | D) = 0.694
  exactly, versus 0.876 under the naive independence treatment.
- **Correction from k about i, depending only on Z_i (whether i is reliable).** The factor for i
  becomes r_i(1−r_k)1[a∈C_i] + (1−r_i)r_k E_i(C_i|a). This matches enumeration exactly (`a02` part 3).
- **Unstated assumption 1.** The paper uses one symbol, r_k, both for k's reliability as a claimant
  and for its accuracy as a corrector. If k also makes a claim and both are driven by the same latent
  Z_k, the factors do not separate: P(C_i|D) is 0.368 under the exact joint and 0.084 under the
  product of per-source factors (`a02` part 3b). The joint is still a finite closed-form sum over
  (Z_i, Z_k). In general, the sum is exponential in the treewidth of the "corrects" graph.
- **Unstated assumption 2.** Whether a correction exists at all must not depend on Z_i, or the
  generator's P(correction issued | Z_i) must be included. That also covers the evidence carried by
  the *absence* of corrections.

Restatement: "Declared copies with observed parents contribute the factor above. A correction whose
accuracy is independent of the corrector's own claim contributes the factor above. When a corrector
also makes a claim with the same latent reliability, the factors couple and are summed jointly. This
is exact, and costs O(n|Ω|) when the correction graph is a forest."

## 4. O(n|Ω|) per item

**Verdict: TRUE with unstated assumptions.**

The leaf posterior is n factors per leaf. All node masses follow from one bottom-up pass over a
laminar family with at most 2|Ω|−1 nodes, so argmax over H is O(|Ω|). This needs:

- O(1) evaluation of each E_i(C_i|a), using precomputed Q and node indices;
- observed copy parents;
- a correction graph that is a forest (§3).

It is per λ, and it excludes the robust-gold filter. The filter multiplies the cost by
3 priors × (number of r-perturbations) × |λ grid|. If "±0.05 to every r_i" means all sign patterns,
that factor is 2^n. Use log-space to avoid underflow. The figure of 1.5 × 10^5 days for 1600–2010 is
correct (150,115).

## 5. E[TS_λ(S) | D] = ES_λ(S)

**Verdict: TRUE with unstated assumptions. FALSE for two of the paper's own runs.**

TS = I(S) if a* ∈ S and −λ otherwise. So E[TS|D] = P(S|D)I(S) − λ(1−P(S|D)), which is ES, provided:

1. the expectation is over a* ~ P(·|D), the *same* posterior used to compute ES;
2. S depends on a* only through D;
3. which items enter the evaluation depends only on D.

The identity checks to machine precision (`a03` part a). Two failures:

- **R2b.** Answers are "scored under a convention set by a human survey" while a* comes from the
  generator, so ES under the convention ≠ E[TS|D]. Example: generator reliabilities (0.9, 0.6) and
  convention reliabilities (0.6, 0.9), with λ = 0.7. For S = {0,1}, E[TS|D] = 0.384 but
  ES_conv = −0.507 (`a03` part c).
- **E3 ("k copies of one *wrong* source added").** Choosing which source to copy, and admitting only
  items that have a wrong source, are events that depend on a*. Under the E3 protocol the true
  conditional mass on the copied claim is 0, while the model posterior puts 0.466 there on average.
  With λ = 0.7, E[ES(S*)] = 0.185 but E[TS(S*)] = 0.068 (`a03` part d). The same gap appears in the
  k = 0 arm because of the selection alone (part d0).

So "TS and ES must agree within bootstrap error" will fail in E3 and R2b. That is expected
behaviour, not a bug in the models. Fix: build E3 by adding k copies of a source chosen without
looking at a* (for example, uniformly at random, or the source the model currently disagrees with),
or state that the TS/ES agreement check is not applied to E3 and R2b.

## 6. "ES has the same expectation as TS but lower variance"

**Verdict: TRUE in the weak sense.**

Across items, Var(ES) = Var(E[TS|D]) ≤ Var(TS) by the law of total variance. Equality holds iff TS is
D-measurable, that is, P(S|D) ∈ {0,1} for almost every item. In simulation the variances are
0.147 (TS) and 0.045 (ES), with means 0.320 and 0.321 (`a03` part b). Say "no higher (and strictly
lower unless every response is certain under the posterior)". The same caveats as §5 apply.

## 7. Four-way classification relative to S*_λ

**Verdict: TRUE as set theory, given that S and S*_λ are nonempty nodes. FALSE as a definition when the
argmax is not unique, which T7 produces by design.**

Take two equally reliable year sources (r = 0.8) claiming 1969 and 1970 on the real hierarchy. For
λ ∈ {0, 0.1, 0.2} the argmax is exactly {year 1969, year 1970}, each with P = 0.4997. The response
"1969" is then *ideal* relative to one maximizer and a *misresolution* relative to the other
(`a04_ties.py`). Unparseable responses are outside the four classes, which is consistent with logging
them separately.

Restatement: define S*_λ as the argmax *set*. Call S ideal iff S ∈ argmax. Otherwise classify S
against a fixed tie-break, such as the cover of the argmax set, which equals the century in this
example. Alternatively, report ties as their own class.

## 8. Proposition 1, first claim (concentration)

**Verdict: TRUE** under the stated hypotheses plus q(a) > 0 (the mass floor) and q independent of δ.

A violated tier-t claim contributes a factor in [ηδ^{w_t}, δ^{w_t}]. A satisfied claim contributes a
factor in [1−δ^{w_t}, 1]. Since |v_s(a) − v_s(b)| ≤ n_s, the condition w_t > Σ_{s>t} n_s w_s turns
the weighted-sum order into the lexicographic order. Random check: with weights satisfying the
condition and δ = 10^{-4}, the largest posterior mass outside the lexicographic-minimizer set M is
0.006, and it falls as δ → 0 (`a05_prop1.py`).

## 9. Proposition 1, final sentence "This set equals L"

**Verdict: FALSE as literally written. Only M ⊆ L holds.**

Step 2 maximizes cardinality tier by tier *within each branch*. The lexicographic order compares
*across* branches, so a branch that loses at tier 2 still contributes to L.

Counterexample (years; q uniform; error E = 1/4; w_1 = 3, w_2 = 1). Tier 1 has two sources, claiming
1962 and 1963. Tier 2 has two sources, both claiming 1963.

- Step 2 has two branches, Σ = {1962} (no tier-2 claim is consistent with it) and
  Σ = {1963, 1963, 1963}. So L = {1962, 1963}, and N_L is the 1960s decade.
- The violation vectors are v(1962) = (1,2) and v(1963) = (1,0), so M = {1963}.
- Exact posterior: P(1962) = 7.3e-4, 6.3e-6 and 6.3e-8 at δ = 10^{-1}, 10^{-2} and 10^{-3}.

This is the most basic tie-breaking case: tier-1 disagreement settled by lower-tier corroboration.
Random instances give M ⊆ L in all 3000 cases, but M ≠ L in 371 of them. The proof sketch's last line
proves only M ⊆ L.

Minimal restatement: replace step 2 with "Σ ranges over the consistent subsets that lexicographically
maximize (|Σ∩T_1|, |Σ∩T_2|, …) among *all* consistent subsets". Then L = M exactly: a ∈ M iff the set
of claims a satisfies is such a Σ. This version disagreed with M in 0 of 1500 random instances
(`a05`). Alternatively, keep the annotator procedure and weaken the proposition to "the limit set is
contained in L".

Related gaps:

- **Order of limits.** N_L is lim_{λ→∞} lim_{δ→0} S*_λ, not S*_λ at the evaluated λ. Tier-1 sources
  1969 and 1970 give L = {1969, 1970} and N_L = the century. Yet lim_{δ→0} S*_{0.1} is a tied single
  year. For fixed δ > 0, S*_λ = Ω once λ is large enough, for example λ = 10^9 at δ = 10^{-2}
  (`a10_misc.py`). Validating annotators against N_L therefore validates the λ → ∞ answer only.
- **Lower-tier corrections.** Step 1 ignores corrections from a lower tier, but the probabilistic
  limit does not. Take tier-2 sources claiming 1962 and 1963, and a tier-3 source that corrects the
  1962 source. L = {1962, 1963}, while the posterior concentrates on 1963 (P(1962) = δ). See `a05`,
  last block. Step 1's treatment of copies (collapse) and of equal- or higher-tier corrections (drop)
  does agree with the δ-limit when c is fixed.

## 10. Proposition 2 (λ-monotonicity) and nesting

**Verdict: TRUE as stated, for λ, λ' ≥ 0. The proof sketch is correct and does not depend on how ties
are broken.**

Let N = S*_λ and M = S*_λ', with λ' > λ. The difference ES_λ'(M) − ES_λ'(N) equals
[ES_λ(M) − ES_λ(N)] + (λ'−λ)(P(M) − P(N)). It is ≥ 0, and the bracketed term is ≤ 0, so P(M) ≥ P(N).
Then P(N)(I(N)+λ) ≥ P(M)(I(M)+λ) ≥ P(N)(I(M)+λ). This gives I(N) ≥ I(M), because P(N) > 0 (for
λ > 0, any node with P = 0 is beaten by abstention). The step needs I(M) + λ ≥ 0, which holds for
λ ≥ 0. Random check: 0 violations of either inequality.

**Nesting is FALSE.** In the random check, 28 of 2269 changes of S* moved to a node that does not
contain the old one. Clean counterexample (`a06_prop2.py`): 100 uniform leaves in 10 blocks of 10,
so I(leaf) = 1 and I(block) = 0.5. Posterior: P(leaf 0) = 0.34, block B = {10..19} has 0.60 spread
evenly, and 0.06 lies elsewhere. Then S* = {0} for λ ≤ 0.15, S* = B for 0.16 ≤ λ < 1, and S* = Ω
at λ = 1.
In date terms, as λ grows the answer can jump from a sharp day in the 1960s to the 1970s decade.

Consequences:

- "Coarsening" means only that P rises and I falls, not that the answer moves to an ancestor. If E2
  or the battery scores "the answer at λ' contains the answer at λ", the ideal reasoner fails.
- The P-half of the check needs the posterior, which natural items do not have. On natural documents
  only I(S_λ') ≤ I(S_λ) can be checked, and even that needs a reference q.

## 11. Proposition 3 (corroboration)

**Verdict: TRUE as stated. It does NOT survive the paper's own near-miss error model.**

Proof: the new factor is a constant k > 1 on C and 1 off C. Let Z = 1+(k−1)P(C). For X disjoint
from C, ES'(X) = P(X)(I_X+λ)/Z − λ. For the old optimum N, which meets C,
ES'(N) ≥ P(N)(I_N+λ)/Z − λ. Hence ES'(N) ≥ ES'(X). The sketch's phrase "no node disjoint from C
gains share relative to the old optimum" is slightly off, since N can lose share too, but the
conclusion holds. Random check: 0 failures in 1617 instances (`a07_prop3.py`).

The hypothesis is needed only for the *new* source. It can be weakened to "the new source's
likelihood is constant on Ω∖C and at least that constant on C". This version also had 0 failures in
1674 instances.

**Failure under near misses.** In the paper's model an unreliable source reports an adjacent year with
probability α, so a weak source claiming 1969 is evidence for 1968 and 1970. Setup: sources claim
1969 (r = 0.7) and 1970 (r = 0.6), and λ = 0.1, so S* = year 1969 with P = 0.608. Add a source
claiming 1969 with r = 0.1 and near-miss share 0.9. The new S* is year 1970 (P = 0.722), which is
disjoint from C (`a07`). The failure needs roughly r < α(1−r)/2 for the new source. With r = 0.25 it
does not occur in this example.

Restatement for the battery: insert corroborating sources whose error model is a-independent off C
(pure q-draws), or with r large enough that min_{c∈C} f(c) ≥ max_{a∉C} f(a).

## 12. The six gold-free checks, for the exact Bayes-optimal reasoner

| Check | Holds? | Condition or counterexample |
|---|---|---|
| Order invariance | TRUE with an assumption | The posterior is a symmetric product, so only tie-breaking can depend on order. T7 ties (§7) make any order-dependent tie-break, such as "first listed", violate it. Require an order-free tie-break and don't count switches among tied maximizers as violations. |
| Copy invariance | TRUE only for c_j = 1 | With c_j < 1 a copier that repeats its parent is partly independent confirmation. Sources 1969 (r = .6) and 1970 (r = .65), λ = 0.1: S* = 1970 (P = .552). Adding a declared copier of the 1969 source gives S* = 1970 (P = .524) at c = 0.8 and S* = 1969 (P = .54) at c = 0.5. At c = 1 nothing changes (`a08_checks.py`). The same applies to E3: "S* does not move" holds only for c = 1. |
| Irrelevance invariance | TRUE with an assumption | Needs the namesake's attributes drawn independently of a*. If the generator makes distractors confusable (namesake year = a* ± 1), a namesake saying 1971 moves S* from 1970 at P = .552 to 1970 at P = 1.0, ruling out 1969 (`a08`). |
| λ-monotonicity | TRUE (Prop 2) | It is not a nesting property (§10). The P-half cannot be computed on natural documents. |
| Level coherence | **FALSE** | Sources claim '1962' (year level, r = .50) and '1970s' (decade level, r = .55); q-draw errors; λ = 0. The ideal answer to "when?" is year 1962 (P = .311). The ideal answer to "which decade?" is the 1970s (P = .387), not the 1960s (`a08`). The year answer wins on informativeness; the decade answer wins on mass. When the "when?" answer is coarser than a decade, "the decade containing it" is also undefined. |
| Corroboration | TRUE only for a-independent errors | It fails under near misses (§11). It also needs the inserted source's reliability to be stated. |

**How "which decade?" must be scored.** The restricted problem is the argmax of the *same*
ES_λ = P(I+λ)−λ, with the same q, the same normalizer H(q) and the same λ, over the restricted node
set (decades, or decades and coarser nodes). Under that scoring, the only valid coherence statement is
the restriction property: *if S*_when is a decade or a coarser node, the restricted answer equals
S*_when.* Even this breaks if the restricted question normalizes I by the decade-level entropy
H(q_dec), which multiplies I by 3.20 for dates. Example (`a08` last block): P = 0.58 spread over the
1960s, P = 0.42 on 2010 (the 2010s "decade" has one year), λ = 0.3. The answer to "when?" is the
1960s decade, but the rescaled "which decade?" answer is the 2010s.

Also, "the other five apply unchanged to natural documents" overstates it. Copy invariance and
irrelevance invariance need documents we insert ourselves, and λ-monotonicity's P-half needs a
posterior. Only order invariance, the I-half of λ-monotonicity (given a q), and the restriction form
of level coherence are fully gold-free on natural documents.

## 13. Robust-gold filter

**Verdict: no effect on E[TS|D] = ES, because the filter is a function of D. It does bias several
hypotheses.** Simulation: `a09_filter.py`.

*(Filled in by the main session from `a09_filter.out` after the audit agent was interrupted.)*

The filter keeps 46% of items overall (n = 600) and 53% of T7 items.

**It removes almost every λ-sensitive item.** "Distinct S* over the λ grid" counts how many different ideal answers an item has across λ ∈ {0.1, …, 2}.

| Item set | 1 distinct S* | 2 distinct S* |
|---|---|---|
| T7 | 95% kept (n = 110) | 0% kept (n = 90) |
| random | 74% kept (n = 228) | 2% kept (n = 171) |

- **E2 (λ sweep) becomes nearly vacuous on filtered items.** E2 needs items whose ideal answer moves with λ, and the filter removes them.
- **The hypotheses about T7 are biased.**
  - T7 items whose S* at λ = 0.1 is a single year survive at 25%; those with a coarser S* survive at 100%.
  - So the filtered T7 set is enriched for items where backing off is ideal, which inflates measured overclaiming.
- **The random items' level mix at λ = 0.1 barely changes.**

  | Level | Before (n = 400) | After (n = 172) |
  |---|---|---|
  | day | 44% | 47% |
  | month | 34% | 34% |
  | year | 17% | 14% |
  | decade | 5% | 5% |

  So the main distortion is the removal of λ-sensitive items, not a shift in levels.

## 14. Other issues

- **Intro, "If two equally credible sources disagree on the year, the justified answer is the
  decade."** This holds only if both years lie in the same decade. For 1962 vs 1963 (r = 0.8) S* is
  the decade at every λ in [0, 2]. For 1969 vs 1970, S* is a tied single year when λ ≤ 0.2 and the
  *century* when λ ≥ 0.3 (`a04`).
- **"Informativeness" can exceed 1.** For non-uniform q, I(rare leaf) = −log2 q(a)/H(q) can be large:
  27.5 for q = (.97,.01,.01,.01) (`a10`). The mass floor keeps I finite but not bounded by 1, so very
  low-prior leaves become attractive guesses. State the range, or cap it.
- **The filter's "three priors" changes q, and q also defines I.** Say whether the perturbation
  changes the posterior only, or the scoring too.
- **Prop 1's regime is incompatible with the filter.** Prop 1 uses r = 1−δ^w with δ → 0, but the
  filter perturbs every r by ±0.05, which pushes r above 1 for r > 0.95.
- **E3 with c < 1.** "S* does not move" fails (§12, copy invariance). Fix c = 1 for E3 copies, or
  say so.
