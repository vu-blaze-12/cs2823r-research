# Theory notes: discovery distance as surprisal (v2)

v2 incorporates the adversarial review in [`theory_review.md`](theory_review.md). v1's claim (c), Corollary 1's "at most", the estimator in Eq. (3), and "T2 is a splitting product" were wrong and are corrected below. Labels: **[known]** means a restatement to cite, not to claim; **[ours]** means a candidate contribution.

## 0. Setup

- `M` is the full **sampling process**:
  - weights;
  - chat template;
  - decoding policy (T = 1, no truncation, unless stated);
  - reasoning-token budget (forced hint tokens count against it);
  - answer protocol.

  Every distance is relative to `M` in this sense.
- `M` samples a trajectory `z` given a question `q`.
- A discovery `D` is a verifier-checked event on trajectories, and `S(·) = −log2 P(·)`.
- A **hint** is a *token sequence* `t`. It is obtained by tokenising `template ⊕ q ⊕ opener ⊕ h` jointly and slicing, and it ends at a hard boundary such as `".\n\n"`.
  - `E_t` is the event `z_{1:m} = t`, and `P(D|q,t) := P(D|q,E_t)`.
  - Under independent per-step sampling noise, conditioning on a **prefix** equals intervening on it. This is false for non-prefix positions, and false with shared latent randomness (personas, tool state).
- An **idea** `X` is a semantic event, e.g. "the trajectory states X somewhere".

## 1. Exact identities [known: Bayes, total probability, telescoping]

- **T1.** For any event `E`: `V(E) := S(D|q) − S(D|q,E) = S(E|q) − S(E|q,D)` (PMI). Hence `V(E) ≤ min(S(E|q), S(D|q))`, and `V` can be negative.
- **T2.** For nested token prefixes: `S(D|q) = Σ_l V(h_l|h_{l−1}) + S(D|q,h_L)`.
  - The attribution depends on order; report both orders or Shapley values.
- **String vs semantic.** For a written sentence, `S(t|q) ~ 10²–10³` bits, and string-level necessity `ν(t) = P(E_t|q,D) = 2^{V−S(t|q)} ≈ 2^{−hundreds}`.
  - So string-level bounds and "bottleneck" talk are vacuous **for sentence-length or non-native hints**.
  - *Empirical qualifier (Countdown):* for a short hint in the model's own register, `S_string − S_sem ≈ 0.56` bits and string-level ν ≈ 0.38. There the string bound is nearly tight. A non-native paraphrase ("First, …") pays about 30 extra style bits yet has the same value.
  - `V` itself is semantic: style bits cancel between `S(t|q)` and `S(t|q,D)`.
  - The meaningful necessity is **semantic necessity** `ν(X) := P(X | q, D)`, the fraction of the model's successful trajectories that use idea X.

## 2. The bridge from hints to ideas [ours: Lemma A]

**Lemma A.** For any hint `t` and any event `E` with `P(E|q) > 0`:

    V(t) ≤ S(E|q) + log2[ P(D|q,t) / P(D|q,E) ].

Hence `V(t) ≤ S(E|q)` for every `E` that is **at least as useful** as `t`, i.e. `P(D|q,E) ≥ P(D|q,t)`.

*Proof.* `P(D|q) ≥ P(E|q) P(D|q,E)`. ∎

Reading: **a measured hint value certifies that every route the model could take that is at least as useful as the hint costs it at least V bits.** This is the correct form of v1's claim (c), which was false: the review's counterexample has a specific phrasing worth 61 bits whose paraphrase class costs about 1 bit.

Usable instances:

- `E = [t]`, the paraphrase class. The condition needed is *one-sided* dominance, `f(t) ≤ E_{w∝π} f(t')`.
  - Without any assumption, use the **least useful paraphrase**: `V_min ≤ S([t]|q)`.
  - Report the slack `Δ̂ = log2 f(t)/Ê_w f` from paraphrases sampled from M.
- `E = {X occurs anywhere}`. This needs **forcing dominance**: `P(D|q, X observed) ≥ P(D|q, do(X at start))`. That is checkable when X is not too rare.

## 3. Hint–compute exchange for outcome-only best-of-N [known formula; corrected]

- Exact: `log2 N_{1/2} = S − 0.529 − δ(p)`, with `δ(p) = log2[−ln(1−p)/p] ∈ [0, 0.47]` for `p ≤ 1/2`.
- Exactly, `Δ log2 N_{1/2} = V + δ(p_h) − δ(p)`. When unsaturated (`p, p_h ≤ 1/2`), `|Δ log2 N_{1/2} − V| ≤ 0.471`, and the sign of the error follows the sign of V:
  - a helpful hint (V ≥ 0) saves **at least** V doublings;
  - a harmful hint (V < 0) costs **at least** |V| doublings.
  - Verified on 96/96 and 13/13 Countdown hints.
- This applies only to outcome-only best-of-N. Search with checkers can do better (§5, T-B).

## 4. Taxonomy, with corrected definitions [proposal's, fixed]

Notation:

- `A = H_avail`, `N = H_new`.
- The residual is `R = S(D|q,A)`.
- `c = log2(1/ln 2) ≈ 0.53` converts a budget `N_max` into a threshold for median success.
- `ε = log2 N_max`.

All inequalities are tested at stated confidence (censored intervals), and there is a fourth class, *undetermined*.

- **Combinational:** `S(D|q) > ε + c ≥ R + c`.
- **Conceptual gap:** `R > ε + c ≥ S(D|q,A,N) + c`.
  - **Process-relative definition (preferred in the paper).** D is a *snapshot gap* if `P_*(D|q,A) = 0`: every success needs a step that the snapshot's own process never takes. This is a property of the snapshot, not of M.
  - It ties the taxonomy to T-A: the operational classes above are M's view, and the snapshot-gap definition is the ground truth they should recover.
  - It does **not** require a new *kind* of object. A novel composition of known parts counts if the snapshot never makes it. That avoids the Boden-style objection that "new concepts are just recombinations".
- **Leakage.** `V ≤ min(S(h|q), S(D|q))`: a hint that *contains* D attains the maximum value. No single-item statistic separates "concept" from "leak". Two remedies:
  - **Structurally:** in the synthetic world, N's definition must be consistent with ≥ 2 different answers.
  - **Statistically:** use cross-item reuse (below).

**Breadth detector (an empirical hypothesis, not a theorem).** A new concept is a reusable primitive. Its definition should raise many items' success, so the item × hint value matrix has heavy *columns* (column sparsity, i.e. block structure), not merely low rank.

- Statistic: breadth `b_j = #{i : V̂[i,j] > τ at confidence}`.
- Controls:
  - generic method hints ("use induction") have high breadth without being concepts;
  - placebo definitions (well-formed, irrelevant) should have low breadth.
- Falsifiers: definitions have breadth ≈ 1; references have breadth comparable to definitions; or breadth fails a pre-registered AUC against ground-truth gap labels.

## 5. Theorems to aim for

### T-A. Imitation sandwich: the snapshot's own distance is the limit of imitation [ours; two-line proof]

Let `P_*` be the snapshot's reference reasoner, e.g. the generative process of the synthetic corpus applied to new questions. By Jensen applied to `P_M(D) = E_{P_*(·|D)}[P_M(z)/P_*(z|D)]`, and symmetrically:

    S_* − E_{P_M(·|D)}[log2 P_M(z)/P_*(z)]  ≤  S_M(D|q)  ≤  S_* + E_{P_*(·|D)}[log2 P_*(z)/P_M(z)].

Each slack is the excess log-loss on the *other* model's **successful** trajectories, a rare-event-conditioned loss, not the average loss.

Consequences:

1. A model that imitates the snapshot exactly is exactly as far from every discovery as the snapshot itself: `S_M → S_*`. Imitation scaling shrinks distance only down to the **snapshot's intrinsic distance**, not to 0.
2. A combinational item has small `S_*(D|q,A)`, so it becomes reachable under scaling. For a conceptual-gap item, the snapshot process gives the new primitive ~zero mass, so `S_* = ∞`. Any success there comes from the model *deviating* from imitation, through smoothing or inductive bias.
3. **Gap lemma (rigorous).** If `P_*(D|q) = 0`, the sandwich's lower bound is vacuous. Directly, however, `P_M(D|q) ≤ P_*(D|q) + TV(P_M, P_*) = TV`. By Pinsker,

       S_M(D|q) ≥ ½ · log2( 2 / KL(P_* ‖ P_M | q) ),

   where `KL` is the sequence-level KL in nats, roughly trajectory length × per-token excess loss. More generally, `P_M(D) ≤ P_*(D) + √(KL/2)`. So **as imitation KL → 0, distance to every snapshot-impossible discovery → ∞**, at rate at least `½·log2(1/KL)`.

   Caveats:
   - The bound concerns trajectories the snapshot process would *generate*. A "conceptual gap" item is one whose every success requires a step outside `supp P_*`.
   - Real models never reach KL ≈ 0. The empirical question is whether *current* scale sits in the regime where better imitation already hurts.

   **Prediction: inverse scaling for conceptual leaps.** As a model imitates its corpus better (scale, training steps), distance to combinational items falls toward `S_*`. Distance to conceptual-gap items should **rise**, or at best stay flat, because better imitation removes the off-corpus mass the leap needs.
   - This is non-monotone and falsifiable, and it is the sharp form of the proposal's E3 headline.
   - Closing such gaps needs a mechanism that beats `P_*`: search with checkers, or RL against a verifier.
4. **Generalisation surplus.** `G = S_* − S_M` measures how far the model is *ahead* of its snapshot. It is measurable exactly in the synthetic world.

**T-A refinement from the synthetic world (query-relative imitation).** The sandwich is per query q, and so is the KL. Training on the snapshot reduces `KL(P_*‖P_M | q)` only for q in the *corpus query distribution*. For q beyond it, measured KL **rose** over training (7.1 → 9.2 bits at k = 5–6). So there are two horizons:
- **Query extrapolation** (new questions, known kinds of steps): `S_* = 0`, but `S_M` is bounded only by an off-support KL that imitation does not shrink.
- **Step extrapolation** (snapshot gaps, `S_* = ∞`): the gap lemma applies.

Prediction P1 must therefore be restated: combinational distance falls toward `S_*` **only for questions inside the snapshot's query support**. Measure "imitation quality" on the evaluation queries themselves, never on held-out corpus loss.

### T-B. Search with checkers: when hints beat compute [target]

The setting is minimax over a symmetrised family of worlds; a lower bound against one fixed model is meaningless.

- Outcome-only search costs `Θ(2^{S(D|q)})`.
- With checkers for waypoints, it costs `Θ(min over routes of Σ_l 2^{s_l})`.
- Revealing a checkable waypoint X with `a = S(X|q)` and `b = S(D|q,X)` is worth at most `max(0, a−b) + 1` bits of compute.
- Revealing an uncheckable one is worth `V(X)` bits.

So **ideas matter more than compute exactly when they are uncheckable or dominate the route.** For prior art on the sum-vs-product core, cite Wies et al. 2023, Prystawski et al. 2023, and multilevel splitting.

### T-C. The prompt-vs-prefix assumption (A1) as a divergence bound [target]

Bound `|S(D|q⊕h) − S(D|q,do h)|` by a Rényi divergence between the two trajectory measures restricted to D. Combined with §6, this turns A1 into a measured quantity.

## 6. Estimation

- **Trajectory-level IS with the hinted model as proposal [ours as methods; FAILED as a plain estimator on Countdown].** Countdown results: ESS ≈ 3.6, and the typical estimate is low by 1.8 bits, because Q concentrates on the hinted route while the (1−ν) mass on other routes arrives only through rare, huge weights. Next to try: a balance-heuristic multiple-IS mixture of U and Q samples (weights ≤ 1/n_U).
  Original statement: Let `Q = P(·|q⊕h)`. Then `p = E_Q[P(z|q)/Q(z) · 1_D(z)]`.
  - It is unbiased under untruncated sampling, and both log-probs come from teacher forcing. It needs no A1.
  - `RelVar = exp(D₂(P(·|q,D) ‖ Q)) − 1`: it is efficient exactly when the hinted model approximates the success-conditioned model.
  - Self-normalised weights on successes estimate the **semantic necessity** `ν(X)`.
  - Monitor ESS; fall back to twisted SMC over semantic checkpoints.
- **Single-hint defensive mixture.** Valid, but for written hints (`ν ≈ 0`) it reduces to naive MC. Report it only as a lower bound, `P(D|q) ≥ P(t|q) P(D|q,t)`.
- **Eq. (3).** Requires the hints to form a prefix-free *partition* (fixed-length or stopping-time prefixes), not merely full support.
- **Multilevel splitting along string ladders.** Biased low by `ν(h_L)`. It is valid only with **semantic** levels that every success must cross (`D ⊆ L_l`); AMS is unbiased.
- **Censoring.** With 0/N successes, `S > log2 N − log2 ln(1/α)`.
  - Report intervals, not point estimates, since `−log p̂` is biased.
  - V's interval must propagate joint uncertainty.
  - Correct for multiplicity, or pre-register.

## 7. Open questions

1. How large is the prompt-vs-prefix gap (A1) in practice?
2. Is the paraphrase slack `Δ̂` small?
3. How is semantic necessity distributed across hint types (references vs inspirations vs method sketches)?
4. **Does inverse scaling for conceptual leaps (T-A.3) occur in the synthetic world?** This is the headline test.
5. Can the breadth detector recover ground-truth gap labels?
