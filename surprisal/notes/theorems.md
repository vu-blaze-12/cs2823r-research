# Theorems: search with checkers (T-B) and the query-extrapolation horizon (T-Q)

Companion to `theory.md` (v2). All logs are base 2 unless written `ln`; `S(·) = −log P(·)`. Scripts for every number below are in `experiments/theory/` (CPU only):
- `tb_search.py`: Monte Carlo and exact DP for Part I;
- `tb_data.py`: the per-step profile of the synthetic model M;
- `ta_query_horizon.py`: the minimal model of Part II;
- `ta_transformer.py`: checkpoint diagnostics.

Labels: **[known]** restates prior work; **[new?]** marks a statement we did not find in the literature (searched, not exhaustively); **[conjecture]** is unproved.

---

## Part I. T-B: when do hints beat compute?

### I.1 Model

**Definition 1 (search world).** A search world is `W = (𝒯, P_M, D, h)`:
- `𝒯` is a rooted tree of *states*: prefixes that end at a segment boundary. The root is the query `q`.
- `P_M(·|v)` is M's distribution over the children of `v`: one sampled *segment*, i.e. a reasoning step.
- `D` is a set of states (the discovery).
- `h` is the *checker map*: when a state `u` is generated, the algorithm observes `h(u)`.
  - Outcome-only search has `h(u) = 1[u ∈ D]`.
  - A checker for waypoint events `X_1, …, X_L` has `h(u) = (1[u ∈ X_1], …, 1[u ∈ X_L])`.

**Oracles.**
- *Sampling* `Extend(v)`: for any state `v` already held (initially only `q`), returns a fresh child `u ~ P_M(·|v)` together with `h(u)`. Cost 1. This is "continue a saved prefix".
- *Write* `Propose(v, u)` (optional, stronger): for any child `u` of a held `v`, returns `h(u)`. Cost 1. This lets the algorithm enumerate candidates without replacement.
- An algorithm is any adaptive, randomised rule for choosing the next call. Its cost `τ` is the number of calls until it holds a state in `D`.
- Cost is counted in segments. For tokens, multiply by segment lengths (Remark 3).

**Why minimax.** An algorithm that knows `W` can compute `1[u leads to D]` itself. It is its own perfect checker, and with `Propose` it can write the answer at cost 1. Lower bounds against one fixed world are therefore meaningless *for any statement about what checkers buy*. We use a symmetrised family:
- `σ` relabels the children of every node by a permutation that preserves `P_M`.
- The algorithm sees state names only up to `σ`, and `σ` is uniform.
- Lower bounds are Bayes bounds under uniform `σ`, hence minimax bounds.

Exception: Theorems 1–2 below need no symmetrisation, because there the checker already reveals everything that matters for the decision.

**Definition 2 (Markov type model).** States carry *types* from a finite set with a partial order: a root type, a target type `⋆` (`D` = states of type `⋆`), and possibly dead types.
- **Markov assumption.** One `Extend` from any state of type `x` yields a child of type `y` with probability `p(y|x)`, which depends only on the types.
- Children of type `x` itself, or of a dead type, are possible and count as no progress.
- **Full checker.** `h(u) = type(u)`.

The needle-chain family `F` (Theorem 3) is the special case with types `(depth, good/bad)`.

### I.2 Results

**Theorem 1 (sequential-cut lower bound) [new? elementary].** The setting is any world, the sampling oracle only, and *any* algorithm, including one that knows `W`. No Markov or symmetry assumption is needed.

Let `K_1, …, K_m` be sets of states and define the *level* `λ(v) = max{l : v has an ancestor-or-self in K_l}` (0 if there is none). Assume:
- (i) every state in `D` has level `m`;
- (ii) `λ(child) ≤ λ(parent) + 1`, i.e. one segment crosses at most one cut;
- (iii) `p̄_l := sup_{v : λ(v) = l−1} P_M(λ(u) = l | v) > 0`.

Then

    E τ ≥ Σ_{l=1}^m 1/p̄_l.

*Proof.*
1. Let `Λ_t` be the maximum level among the states held after `t` calls, and set `Ψ_t = Σ_{l > Λ_t} 1/p̄_l`.
2. The call at time `t` extends some held `v` with `λ(v) ≤ Λ_t`. By (ii), `Λ` can only increase by one, and only if `λ(v) = Λ_t` and the child crosses `K_{Λ_t+1}`. Conditional on the past, that has probability `≤ p̄_{Λ_t+1}`.
3. So `E[Ψ_t − Ψ_{t+1} | 𝓕_t] ≤ 1`, i.e. `Ψ_t + t` is a submartingale. `Ψ` is bounded and `Ψ_τ = 0`.
4. If `E τ = ∞` there is nothing to prove. Otherwise optional stopping at `τ ∧ n`, followed by bounded and monotone convergence, gives `E τ ≥ Ψ_0`. ∎

Knowledge of `W` lets an algorithm choose *which* held state to extend, but it cannot steer the sampler. The cuts need not be checkable.

**Theorem 2 (exact optimum with type-revealing checkers; route mixtures) [new? see prior work].** In the Markov type model with full checker and sampling oracle, define

    C(⋆) = 0,
    C(x) = min_{∅≠A ⊆ {y≠x : p(y|x)>0, C(y)<∞}}  (1 + Σ_{y∈A} p(y|x) C(y)) / p(A|x),

in reverse topological order, with `min ∅ = ∞`. Then:
- (a) the optimal expected cost of reaching `D` from the root is exactly `C(root)`;
- (b) the minimising set is the threshold set `A*(x) = {y : C(y) < C(x)}`;
- (c) `C(x) = 2^{S(A*|x)} + E[C(Y) | Y ∈ A*]`, where `S(A*|x) = −log p(A*|x)` is the surprisal of the *union* event "the next checkable waypoint is one of `A*`";
- (d) the *commit policy* attains `C(root)`: extend the current state until a child in `A*` appears, then move to it.

*Proof.*
- **(b).** Let `A°` attain the minimum `c*`. Then `Σ_{A°} p_y (c* − C(y)) = 1`. The set `A*` keeps every positive term and drops every non-positive one, so `Σ_{A*} p_y (c* − C(y)) ≥ 1`. That is exactly `f(A*) ≤ c*`, and `A* ≠ ∅`.
- **(d), hence the upper bound in (a).** Induct in reverse topological order. From `x`, the number of calls until a child lands in `A*` is Geometric(`p(A*|x)`). The child's type is distributed `∝ p(y|x)` on `A*`. By induction it then costs `C(y)`. The total is `f(A*) = C(x)`.
- **Lower bound in (a).** Let `Φ_t` be the set of held states and `W_t = min_{v∈Φ_t} C(type v)`.
  1. Suppose the call extends `v ∈ Φ_t`, and let `B = {y : C(y) < W_t}`. Only children with type in `B` lower `W`.
  2. If `B ≠ ∅`, the definition of `C(type v)` with `A = B` gives `C(type v)·p(B) ≤ 1 + Σ_B p_y C(y)`.
  3. Since `W_t ≤ C(type v)`, this gives `E[W_t − W_{t+1} | 𝓕_t] = Σ_B p_y (W_t − C(y)) ≤ 1`.
  4. So `W_t + t` is a submartingale with `0 ≤ W ≤ C(root)`. Optional stopping, as in Theorem 1, gives `E τ ≥ C(root)`. ∎

**Corollaries of Theorem 2.**
- **Chain** (each waypoint has a single successor type, i.e. a bottleneck, ν = 1): `C(root) = Σ_l 2^{s_l}` *exactly*, with `s_l = S(X_l | X_{l−1})`.
- **Route mixtures (the ν < 1 answer).** The cost is not `min_routes Σ_l 2^{s_l}`. At each checkable state, the rates of all next waypoints whose cost-to-go is below the current value *add*.
  - For `R` symmetric parallel routes with stage surprisals `(s_1, s_2)`: `C = 2^{s_1 − log R} + 2^{s_2}`.
  - A single route's waypoint has necessity `1/R`, but the *bundle* is a bottleneck. Its surprisal `s_1 − log R` is what search pays.
- **Bracketing.** `max_cuts Σ_l 1/p̄_l ≤ C(root) ≤ min_routes Σ_l 2^{s_l}`. Neither side is tight in general, so there is **no exact min-cut duality**:
  - the route bound is loose by up to the number of parallel routes;
  - the cut bound is loose under heterogeneity. Example: route 1 has stages `(1, 10)` bits and route 2 has `(5, 5)`. Then `C = 64`, but the natural cut bound is `33.9`.
  - Both sides are tight for chains and for homogeneous layered bundles.
- **Checked distance.** It is natural to define `S^chk(D|x) := log C(x)`. Best-of-N is a feasible policy, so `S^chk ≤ S(D|x) + log L`.

**Theorem 3 (minimax bounds for partial checkers) [generalises Botta et al. 2025, Thm 1].**

*Family.* `F(N_{1:L}, G_{1:L}, K)`:
- every depth-`(l−1)` state has `N_l` children, of which `G_l` are *good*;
- `M` is uniform over children, and labels are uniform at random, independently across parents;
- `D` = depth-`L` states all of whose ancestors are good, and `s_l = log(N_l/G_l)`, so `S(D|q) = Σ_l s_l`;
- the checker reveals goodness exactly at depths in `K ∋ L`;
- the depths split into *blocks* ending at consecutive checked depths. Block `j` has `m_j` stages and cost `a_j = Σ_{l∈ block j} s_l`.

Then, for every algorithm using both oracles,

    Σ_j φ(2^{−a_j})  ≤  E τ ,      φ(p) := Σ_{k≥0} (1 − kp)^+ ≥ 1/(2p)   (= (1/p+1)/2 if 1/p ∈ ℕ),

and the sequential algorithm (fresh block attempts from the last checked good state) achieves `E τ ≤ Σ_j m_j 2^{a_j}`, i.e. exactly `Σ_j 2^{a_j}` in block-attempt units. In particular:
- **Outcome-only** (`K = {L}`): `(2^{S}+1)/2 ≤ OPT ≤ 2^{S}` trajectories. That is `Θ(2^{S(D|q)})`.
- **All checkable:** `Σ_l (2^{s_l}+1)/2 ≤ OPT ≤ Σ_l 2^{s_l}`.
  - The left side is attained with `Propose`, i.e. sampling without replacement.
  - The right side is exact for the sampling oracle, by Theorem 2.
  - So the minimax cost is `Θ(Σ_l 2^{s_l})`.

*Proof (lower bound).*
1. **Set-up.** Fix block `j`. Let `T_j` be the number of calls that produce a block-`j`-end state, up to and including the first *good* one. Every call produces one state at one depth, and a good `D`-state has a good block-`j`-end ancestor produced earlier, so `τ ≥ Σ_j T_j`.
2. **Condition on everything else.** Condition on the algorithm's coins, on the oracle's child indices, and on all labels outside block `j`. The child indices are independent of the labels because `M` is uniform: this is where symmetrisation is used.
3. **The counterfactual run.** Consider the run in which every block-`j`-end check returns "bad". It is a deterministic sequence of block-`j`-end states `u_1, u_2, …`. Two facts make the real run follow it until the first good `u_i`:
   - inner depths of block `j` are unchecked;
   - every deeper state's check is "bad" until a good block-`j`-end state exists.
4. **Each `u_i` is a fixed state name**, chosen without reference to block-`j` labels. It is good only if each of its `m_j` block ancestors is a good child of its parent. Over block-`j` labels this has probability `≤ Π G_l/N_l = 2^{−a_j}` (with equality if its block-start state is good).
5. **Union bound.** `P(T_j ≤ k) ≤ k 2^{−a_j}`, so `E T_j ≥ Σ_k P(T_j > k) ≥ φ(2^{−a_j})`.
6. `Propose` only changes *which* fixed names are examined, so the bound covers it too. ∎

**Remark 3 (tokens; fixed models).**
- In token units, multiply by segment lengths. The lower bound uses only the last segment of each examined block, so constants change but `Θ` does not when lengths are bounded.
- Theorem 3's gap of factor `m_j` (segments per block) is real: inside an unchecked block, prefix reuse can save up to a factor of `m_j`.

**Corollary 4 (compute value of a hint) [new? the exchange-rate statement].** Revealing a waypoint `X` means handing the algorithm a state in `X` for free. Its *compute value* is `CV(X) = log(OPT_before / OPT_after)`.

Take a world where `X` is reached in one segment with `a = S(X|q)`, and `D` from `X` in one segment with `b = S(D|q,X)` (so ν = 1 and `V(X) = a`). With the sampling oracle:

| `X` is | OPT before | OPT after | `CV(X)` |
|---|---|---|---|
| checkable | `2^a + 2^b` | `2^b` | `log(1 + 2^{a−b}) ∈ [max(0,a−b), max(0,a−b)+1]` |
| uncheckable | `≍ 2^{a+b}` | `2^b` | `a ± 1 = V(X) ± 1` |
| uncheckable, but a checker for `X` is given instead | `2^{a+b}` | `2^a+2^b` | `a + b − log(2^a+2^b) ∈ [min(a,b) − 1, min(a,b)]` |

Notes on the table:
- The checkable row is exact by Theorem 2. The uncheckable rows follow from Theorem 3, with `±1` from φ.
- **Split:** `CV(checker for X) + CV(X | checker) = CV(X, uncheckable) = a ± 1 = V(X) ± 1`. With the algorithmic costs `2^{a+b}`, `2^a+2^b`, `2^b` the split is exact (it telescopes). The value of an idea splits into the value of being able to *recognise* it plus the residual value of being *told* it.
- **General ν < 1, from Theorem 2.** For a checkable type `X` reachable in one segment, `C(root) ≤ 2^{S(X|q)} + C(X)`. Hence `CV(X) ≤ max(0, S(X|q) − S^chk(D|X)) + 1`. `CV(X) < 0` for traps (`C(X) > C(root)`), matching `V < 0`.

Answer to the question posed: **yes**, ≤ `max(0, a−b) + 1` when checkable, and `V(X)` (±1) when uncheckable. **Hints beat compute (one doubling per bit) only when the idea is uncheckable or dominates the route.**

**Corollary 5 (what a checker saves, from the profile) [elementary].** For a chain with all stages checkable, outcome-only costs `2^{Σs}` trajectories (`L·2^{Σs}` segments), while checkers cost `Σ_l 2^{s_l}` segments. The saving in bits,

    Δ(s) = log L + Σ_l s_l − log Σ_l 2^{s_l},     satisfies     Σ s − max s  ≤  Δ  ≤  Σ s − max s + log L,

since `max 2^s ≤ Σ 2^s ≤ L max 2^s`. **A checker saves about the bits outside the hardest step.** It saves little when one step dominates.

**Proposition 6 (exact decomposition for greedy checker search; heterogeneity penalty) [new? elementary].** Fix `M` and `q`, and a step checker that accepts the set `Acc_i(prefix)` at step `i`. Assume `D` = {all steps accepted}. *Greedy checker search* proposes from the current prefix until a step is accepted, then commits. Let `Q` be the law of the accepted paths it produces, and `q_i(z) = P_M(Acc_i | z_{<i})`. Then:
- (i) `P_M(D|q) = E_Q[Π_i q_i]`;
- (ii) the expected cost is `Σ_i E_Q[1/q_i] =: Σ_i 2^{s̄_i}`;
- (iii) with `H := Σ_i s̄_i − S(D|q) ≥ 0`, the measured saving is

      log(L·2^{S(D|q)}) − log Σ_i 2^{s̄_i}  =  [log L + Σ s̄ − log Σ 2^{s̄}]  −  H ,

  where the bracket is profile-only (Corollary 5);
- (iv) `H = 0` iff each `q_i` is `Q`-a.s. constant. Greedy checker search is worse than best-of-N iff `H` exceeds the bracket.

*Proof.*
- (i): `Q(z) = Π_i P_M(z_i|z_{<i})/q_i(z)` on accepted paths, so `P_M(z) = Q(z) Π q_i(z)`.
- (ii): geometric waiting times and linearity of expectation.
- (iii): `S = −log E_Q Π q_i ≤ E_Q Σ (−log q_i) ≤ Σ_i log E_Q[1/q_i]`. Both inequalities are Jensen. ∎

`H` is a Jensen gap. The checker class merges states with different residual difficulty, so committing to an accepted step can enter a subtree the model does not know (a "commit trap"). Theorem 2's optimal policy avoids this when types are observable. Without types, restarts in the style of Luby–Sinclair–Zuckerman are the generic remedy.

### I.3 Numerical checks (`tb_search.py`)

**N1. Needle chains.** 4000 Monte Carlo runs. Costs are in segments for checker algorithms and in trajectories for outcome-only.
- Sequential search with checkers matches `Σ2^s`.
- An adaptive round-robin policy is never cheaper, as Theorems 1–2 require.
- The `Propose` algorithm attains the lower bound `Σ(2^s+1)/2`.

| profile `s` | Σ2^s | sequential | round-robin | write | Σ(2^s+1)/2 | 2^S | best-of-N | write, outcome-only | (2^S+1)/2 |
|---|---|---|---|---|---|---|---|---|---|
| (1,1,1,1) | 8 | 7.98 | 16.7 | 6.01 | 6.0 | 16 | 15.9 | 8.7 | 8.5 |
| (3,1,1) | 12 | 11.85 | 16.7 | 7.50 | 7.5 | 32 | 32.8 | 16.7 | 16.5 |
| (4,2) | 20 | 20.13 | 24.0 | 10.95 | 11.0 | 64 | 63.3 | 32.8 | 32.5 |
| (5,1,1,1) | 38 | 37.70 | 47.4 | 20.77 | 21.0 | 256 | 256.7 | 124.8 | 128.5 |
| (2,2,2) | 12 | 12.09 | 23.0 | 7.52 | 7.5 | 64 | 63.4 | 31.9 | 32.5 |
| (6,0,0,0) | 67 | 66.96 | 69.3 | 35.63 | 35.5 | 64 | 62.3 | 33.1 | 32.5 |

The last row shows that zero-surprisal stages still cost one segment each: checkers cannot beat a profile with one dominant step.

**N2. Theorem 2 on 300 random type-DAGs** (9 types, 1–3 successors each, live mass in [1/32, 1]):
- `max |C(root) − OPT|/OPT = 4·10⁻¹⁶`, where `OPT` is the exact optimum of the full discovered-set MDP computed by DP over all 2⁷ sets;
- the best single route is a median 1.06× worse than `OPT` (90th percentile 1.49×, max 2.44×);
- the simulated commit policy is within 0.996 ± 0.04 of `C`.

Parallel routes with stages `(6, 2)`:

| routes `R` | 1 | 4 | 16 | 64 |
|---|---|---|---|---|
| `OPT` | 68 | 20 | 8 | 5 |
| `2^{6−log R}+2^2` | 68 | 20 | 8 | 5 |
| best route | 68 | 68 | 68 | 68 |

**N3. Hint value** (two stages, Monte Carlo):

| a | b | checkable `log(1+2^{a−b})` | Monte Carlo | uncheckable `V = a` | Monte Carlo |
|---|---|---|---|---|---|
| 6 | 2 | 4.09 | 4.12 | 6 | 6.00 |
| 2 | 6 | 0.09 | 0.02 | 2 | 1.94 |
| 4 | 4 | 1.00 | 0.94 | 4 | 3.95 |
| 8 | 1 | 7.01 | 7.00 | 8 | 7.98 |

### I.4 Connection to the synthetic world (`tb_data.py`, model M on CPU)

We follow 16 checker-guided trajectories per held-out query and record the per-step profile `s̄_i = log E_Q[1/q_i]`, so that `Σ 2^{s̄_i}` *is* the measured checker cost. We then compare against the exact `S(D_short|q)`.

| k | mean S | mean Σs̄ | homogeneous (H < 0.25) | measured saving: all / homog. | profile prediction: all / homog. | max \|pred − meas\| (homog.) | checker worse than best-of-N |
|---|---|---|---|---|---|---|---|
| 4 | 1.99 | 2.34 | 58/60 | 0.42 / 0.73 | 0.77 / 0.73 | 0.005 | 2/60, both heterogeneous |
| 5 | 3.66 | 4.37 | 54/60 | 0.62 / 1.24 | 1.33 / 1.24 | 0.08 | 4/60, all heterogeneous |
| 6 | 7.78 | 10.18 | 45/60 | 1.89 / 3.77 | 4.30 / 3.77 | 0.22 | 11/60, all heterogeneous |

Readings:
- **The profile-only formula predicts the saving to within 0.22 bits** on every homogeneous query.
- The "≈ 2 bits at k = 6" headline decomposes as profile term 4.3 bits minus heterogeneity penalty `H` = 2.4 bits (mean).
- The median share of `Σs̄` in the largest step is 0.92–1.0 (queries with Σs̄ > 1). So even the profile term is close to `log k` plus the non-dominant bits, as Corollary 5 says.
- `H ≥ 0` held on every query, down to Monte Carlo noise (min −0.03).
- *Every* query on which checkers lost to best-of-N has `H ≥ 0.25`. The earlier "17% worse" is the commit trap of Proposition 6, not noise.

### I.5 Relation to prior work (T-B)

- **The sum-vs-product core is known.**
  - Korf (1987) shows that independent subgoals turn brute-force search cost from `b^d` into `Σ_i b^{d_i}`.
  - Multilevel splitting (Kahn & Harris 1951; Glasserman et al. 1999; Cérou & Guyader 2007) is the same idea for rare-event simulation.
  - Botta et al. (ICML 2025, arXiv 2502.12123) prove an information-theoretic `2^{D−1}` lower bound without a verifier (hidden-string family plus Yao), and `O(D)` tokenwise rejection with a perfect process verifier for a uniform oracle.
  - Theorem 3 generalises Botta et al. to arbitrary per-stage profiles and partial checker sets, with constants within 2× and the exact sampling-oracle optimum.
- **Not the same axis.** Wies et al. (2023), Malach (2023/24) and Joshi et al. (2025) concern *learnability* with intermediate supervision. Jia, Rakhlin & Xie (ICML 2025) show that outcome supervision is not *statistically* harder than process supervision for RL under coverage.
  - We study *inference-time search cost with a fixed sampler*, where checkers do give exponential savings. This is consistent with their view that the gap is algorithmic.
  - Their "advantage = optimal PRM" corresponds to our `C(·)`, the exact cost-to-go.
- **Levin search** (Levin 1973; OOPS) charges `t(p)/P(p)`. Our `Θ(2^{S})` is the sampling analogue, and Theorems 2–3 refine it by checker structure.
- **Optimal search with restarts.** The ratio `(1+Σ p c)/Σ p` is the classical ratio/reservation index (Simon & Kadane 1975; Weitzman 1979). We expect Theorem 2 to be a special case of index theorems for branching bandits (Weiss 1988), but did not find it stated. Our proof is a two-line potential argument.
- **Imperfect verifiers.** Rohatgi et al. (ICLR 2026) study error amplification with *imperfect* process verifiers. Proposition 6 is a different failure: a *perfect but coarse* checker.
- **Hint exchange rate.** Pass (2026) gives `2^{V}` for outcome-only medians. Corollary 4 shows how this rate breaks once checkers exist.
- **What we think is new:**
  - the exact route-mixture optimum (Thm 2) and the world-aware cut bound (Thm 1);
  - the hint/checker/idea decomposition and exchange rates (Cor 4);
  - the exact heterogeneity identity (Prop 6) and its per-query validation.

---

## Part II. T-Q: why imitation gets worse off the training queries

### II.1 Model

- **States and actions.** Finite states `σ` with action sets `A(σ)`. Transitions `σ' = T(σ,a)` are deterministic, so trajectories are action sequences of length ≤ `H`. A query `q` is a start state.
- **Snapshot process.** `P_*(·|σ)` has support `C(σ)` (e.g. "uniform random shortest path").
- **Log-linear policy.** `π_θ(a|σ) ∝ exp(θ·ψ(σ,a))` with features `ψ ∈ ℝ^d`, `‖ψ‖ ≤ Ψ`. The features are **shared**: off-support states reuse coordinates trained on in-support states.
- **Training.** States `Σ_tr` (visited by `P_*` from corpus queries) with weights `w_σ > 0`, and loss

      L(θ) = Σ_{σ∈Σ_tr} w_σ CE(P_*(·|σ), π_θ(·|σ)),       floor  L* = Σ w_σ H(P_*(·|σ)).

  `L − L*` is the weighted in-support KL.

**Assumptions.**
- **(A1) NTP-separability.** There is `u` such that, for all `σ ∈ Σ_tr`:
  - `u·ψ(σ,a) = u·ψ(σ,a')` for `a, a' ∈ C(σ)`;
  - `u·(ψ(σ,a) − ψ(σ,b)) ≥ 1` for `a ∈ C(σ)`, `b ∉ C(σ)`;
  - and some `C(σ) ≠ A(σ)`.
- **(A2) In-support realisability.** There is `θ°` with `θ°·(ψ(σ,a) − ψ(σ,a')) = ln(P_*(a|σ)/P_*(a'|σ))` on `Σ_tr`.

Then `inf L = L*` (take `θ° + c·u` with `c → ∞`), and the infimum is not attained. Let `û` be the minimum-norm `u` in (A1): the max-margin direction.

**Lemma 7.** If `L(θ_t) → L*` then `‖θ_t‖ → ∞`.

*Proof.* `KL(P_*‖π) ≥ −ln π(C(σ)|σ)` by the log-sum inequality. On `{‖θ‖ ≤ R}`, `π(b|σ) ≥ e^{−2RΨ}/|A|` for `b ∉ C(σ)`, so the in-support KL is bounded below there. ∎

### II.2 Results

**Theorem 8 (query-extrapolation horizon).** Let `θ_t` be any sequence with `L(θ_t) → L*` and `θ_t/‖θ_t‖ → v`, and let `δ_t = ‖θ_t/‖θ_t‖ − v‖`. For every state `σ`, *in or off support*, define:
- the **limit support** `A_v(σ) = argmax_a v·ψ(σ,a)`;
- the gap `γ_v(σ,b) = max_a v·ψ(σ,a) − v·ψ(σ,b) > 0` for `b ∉ A_v(σ)`.

Then:
- **(a) Determinisation.** For `b ∉ A_v(σ)`: `−ln π_t(b|σ) ≥ ‖θ_t‖(γ_v(σ,b) − 2Ψδ_t) → ∞`.
- **(b) Distance diverges.** Call `D` *closure-excluded at q* if every trajectory in `D` takes, at some state, an action outside `A_v`. Fix one such exit `(σ_z, b_z)` per `z ∈ D` and let `γ_min = min_z γ_v(σ_z, b_z)`. Then

      S_M(D|q) ≥ log e · ‖θ_t‖ (γ_min − 2Ψδ_t) − log|D|  → ∞,

  even when `S_*(D|q) = 0`. The divergence is for fixed finite `D` as `t → ∞`; at fixed `t` the `−log|D|` term can make the bound vacuous for exponentially large `D`.
- **(c) Imitation KL diverges.** If `P_*(·|q)` gives mass `ρ > 0` to trajectories leaving the closure, then

      KL(P_*‖P_M|q) ≥ ρ log e ‖θ_t‖ (γ_min − 2Ψδ_t) − H(P_*(·|q))  → ∞.

  In particular, at any off-support state where `|C(σ)| ≥ 2` and `A_v(σ)` is a singleton, the KL diverges **even if the committed action is correct**. That is mode collapse, i.e. necessity 0 or 1.
- **(d) In-support, the limit is right.** If `v = û/‖û‖`, then `A_v(σ) = C(σ)` on `Σ_tr` by (A1). So, at the training queries, the closure *is* the support of `P_*`.

*Proof.*
- (a): `π(b) ≤ exp(z_b − z_{a*})` for `a* ∈ A_v(σ)`, and `z_{a*} − z_b = ‖θ‖ v·Δ + ‖θ‖(θ/‖θ‖ − v)·Δ ≥ ‖θ‖(γ − 2Ψδ)`.
- (b): each `z ∈ D` has `P_M(z) ≤` the probability of its first out-of-closure action. Sum over `|D|` paths.
- (c): `KL = −H(P_*) + E_{P_*}[−ln P_M(z)]`, and `−ln P_M ≥ 0` on the remaining paths.
- (d): immediate from (A1). ∎

**Corollary 9 (gradient descent).** Under (A1)–(A2), gradient descent with a small constant step from `θ_0 = 0` has the following properties [known: Thrampoulidis, NeurIPS 2024, arXiv 2402.18551; Soudry et al. 2018 for one-hot labels]:
- the projection of `θ_t` onto the data subspace converges to `θ°`;
- the orthogonal component diverges in norm with direction `→ û`;
- so `v = û/‖û‖` and (a)–(d) apply.

With the standard rate `‖θ_t‖ = Θ(log t)` (proved by Soudry et al. for one-hot labels; we assume it here and check it numerically), closure-excluded queries have

    S_M(D|q) = Θ(log t),   KL(P_*‖P_M|q) = Θ(log t),

while the in-support excess loss falls monotonically (descent lemma).

At `θ = 0` the off-support KL is finite: `KL(P_*‖uniform)`. So the **off-support KL is eventually increasing while the in-support KL decreases**. An initial decrease (a U-shape) is observed in simulation (II.3) and in the transformers, but it is **not proved**.

**Corollary 10 (what the data force off-support; revised after the paper review).** Suppose `K ≥ 2` worlds share `(Σ_tr, w, P_*|Σ_tr, ψ)` but have pairwise disjoint supports `C_1(q), …, C_K(q)` at an off-support one-step query `q`. Let `D_i = C_i(q)`, so `S_*(D_i|q) = 0` in world `i`.
- **(a) Any learner.** Its input, hence its policy at `q`, is the same in every world, so `Σ_i P_M(D_i|q) ≤ 1` and `S_M(D_i|q) ≥ log K` in at least one world. This is all the data force.
- **(b) Hardening learners.** If in addition the learner hardens as in Theorem 8 with a singleton closure `A_v(q) = {a}`, then `a` lies in at most one `C_i(q)`, so `S_M(D_i|q) → ∞` in at least `K − 1` worlds.
- A smoothed or early-stopped learner escapes (b) but not (a). (The earlier wording, "no learner-agnostic escape", overstated this: divergence is not learner-agnostic.)

**Theorem 11 (one horizon: the max-margin closure) [new? the unification].** *Scope:* log-linear policies under GD (Corollary 9), where `v = û/‖û‖` and Theorem 8(d) holds. Item 1 uses (d), so the theorem is not claimed where (d) is unavailable (e.g. Proposition 12). Under Corollary 9, define the *closure* of the snapshot as the set of trajectories that take only actions in `A_v(σ)` at every state. Then:
1. **Step extrapolation** (the gap lemma) is the case `q ∈ Σ_tr`, `P_*(D|q) = 0`.
   - Each `D`-trajectory leaves `supp P_*` at a `P_*`-reachable state `σ ∈ Σ_tr`, taking an action outside `C(σ) = A_v(σ)`. So `D` is closure-excluded.
   - Theorem 8(b) then gives `S_M = Ω(‖θ_t‖)`, i.e. `Θ(log t)` under the rate assumption of Corollary 9. (The rate comes from Theorem 8(b), not from the gap lemma, which is vacuous when KL > 2 nats.)
2. **Query extrapolation** is the case `q ∉` the query support, with `S_*(D|q) = 0` but `D` closure-excluded.
3. **One statement.** As imitation training drives in-support KL to 0, `P_M(D|q) → 0` for *every* `(q, D)` that is closure-excluded, whatever `S_*(D|q)` is.
4. **The converse needs more.** "Not closure-excluded ⇒ `S_M` stays bounded" needs the residual `θ_t − g(t)û` to converge; Soudry et al. prove this for one-hot labels. We state it only under that extra assumption.

The two horizons are therefore one statement **for a given inductive bias**. Learner-agnostically they are *not* one: off-support, the data force only `log K` bits in one of `K` indistinguishable worlds (Corollary 10(a)). On-support, the gap lemma is the only part forced by the data alone.

**Proposition 12 (homogeneous networks; revised after the paper review).** Suppose `z_θ(σ,·)` is positively homogeneous of degree `κ` in `θ`, and `θ_t/‖θ_t‖ → v` (directional convergence: Ji & Telgarsky 2020; KKT points: Lyu & Li 2020; both for one-hot labels, assumed here for soft labels). **Assume also** that the normalised logits are Lipschitz on the unit sphere near `v`: `|z_u(σ,a) − z_v(σ,a)| ≤ Λ‖u − v‖`. Then (a)–(c) hold with `‖θ_t‖^κ` in place of `‖θ_t‖`, `Λ` in place of `Ψ`, and `A_v(σ) = argmax z_v(σ,·)`.
- *Proof.* `z_{θ_t} = ‖θ_t‖^κ z_{u_t}` with `u_t = θ_t/‖θ_t‖`, and `z_{u_t}(a*) − z_{u_t}(b) ≥ γ_v(σ,b) − 2Λδ_t`. The rest is as in Theorem 8. The Lipschitz condition replaces `‖ψ‖ ≤ Ψ`, which the log-linear case gets for free; it holds e.g. for locally Lipschitz activations on the compact sphere.
- **Part (d) is not claimed**: KKT directions need not give `A_v = C` on `Σ_tr`. So Theorem 11(1) does not extend to homogeneous networks. (The earlier note "the proof is identical" was wrong on both counts.)

**[Conjecture]** For transformers, which are non-homogeneous, trained with weight decay and with soft labels, the same holds along the training path up to the logit scale that weight decay permits. Off-support KL then rises with `log t` and saturates at a level increasing in `log(1/λ_wd)` (regularisation path; Rosset, Zhu & Hastie 2004). Not proved.

### II.3 Simulations

**Minimal model** (`ta_query_horizon.py`):
- The synthetic world itself: 200 nodes, out-degree 3, 8 351 corpus queries at k ≤ 4, 60 held-out queries per k.
- The policy chooses among the 3 out-edges with `π(i|x,B) ∝ exp θ[succ(x,i), B]`. This is the "next node × target" feature, shared across all `x` adjacent to the same node. (A1)–(A2) hold.
- Training is full-batch GD on the *exact* expected cross-entropy of `P_*` derivations, from θ = 0 with lr 0.1.
- All KLs and S's are exact (dynamic programming over shortest paths), in bits.

Means over 60 held-out queries per k, in bits:

| t (GD steps) | ‖θ‖ | in-support KL per query | KL k=4 | KL k=5 | KL k=6 | S k=4 | S k=5 | S k=6 | KL−S, k=5–6 |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 5.278 | 6.21 | 7.11 | 8.52 | 6.21 | 7.11 | 8.52 | 0.00 |
| 10 | 131 | 0.742 | 1.66 | 2.34 | 3.56 | 1.63 | 2.26 | 3.50 | 0.07 |
| 100 | 276 | 0.099 | 0.91 | **1.70** | **2.84** | 0.83 | 1.48 | 2.68 | 0.19 |
| 1 000 | 445 | 0.010 | 0.83 | 1.94 | 3.04 | 0.67 | 1.50 | 2.72 | 0.38 |
| 10 000 | 619 | 0.001 | 0.90 | 2.40 | 3.44 | 0.66 | 1.70 | 2.94 | 0.60 |
| 100 000 | 794 | 0.000 | 1.00 | **2.93** | **3.92** | 0.68 | 1.94 | 3.22 | 0.85 |

- **Reproduces the empirical pattern.**
  - In-support KL falls monotonically to 0.
  - Off-support KL is U-shaped here (observed, not proved; Corollary 9 proves only "eventually increasing"). Shared features first generalise (7.1 → 1.7 bits at k = 5), then the logit scale grows and the KL rises again (1.7 → 2.9) for the rest of training.
  - Late-time `‖θ_t‖` is linear in `ln t` (slope 76 per e-fold).
- **The closure test predicts *which* queries diverge (out-of-window; `ta_closure_oow.py`, `ta_closure_oow.json`).**
  - The first version estimated `v` from `θ(10⁵) − θ(10⁴)` and tested growth of `S` over the same window, which is close to circular (paper review W3). It is superseded.
  - Now `v` is estimated from `θ(10⁴) − θ(10³)` only. A held-out query is predicted closure-excluded if no shortest path survives in its closure; it "grows" if `S` rises by more than 0.05 bits over the disjoint window `[10⁴, 10⁵]`.
  - k = 5: 17/60 predicted excluded, 16/60 growing; precision 0.88 (15/17), recall 0.94 (15/16). k = 6: 21/60 predicted, 26/60 growing; precision 0.95 (20/21), recall 0.77 (20/26).
  - Mean ΔS over `[10⁴, 10⁵]`: +0.95 (k = 5) and +0.83 (k = 6) bits for predicted-excluded queries, −0.03 for the others. The in-window version gives nearly the same numbers, so the predictor does not depend on the overlap.
  - The absolute effect is small: mean S at k = 5 rises 1.48 → 1.94 bits over three decades of t.
  - The KL grows on 60% of k = 5–6 queries, more than `S` does, because of mode collapse (last column), as in Theorem 8(c).
- **Control: separability is necessary.** The same world with low-capacity features (`logit = φ(y)ᵀΘφ(B)`, `φ ∈ ℝ^16` random, 256 parameters, `--feat rf`) is not separable:
  - in-support KL plateaus at 4.19 bits;
  - `‖Θ‖` converges to 12.7;
  - off-support KL converges to a finite 6.37 bits (k = 5) instead of diverging (run stopped at t = 1000, after convergence).
  
  So the horizon is a property of *interpolating* imitation.

**Real transformer** (`ta_transformer.py` plus the exact CSVs, model M):
- **Corpus queries sharpen.** The median logit gap between the top valid relation and the runner-up rises from 5.4 to 11.2 nats (1.5k → 12k steps).
- **The KL rise is mostly mode collapse, as Theorem 8(c) predicts.** Between 1.5k and 12k steps on held-out k = 5–6 queries (paired bootstrap 95% CIs):

  | quantity | change |
  |---|---|
  | `KL(P_*‖P_M)` | +2.07 [+0.77, +3.45] bits |
  | `S(D_short)` | +0.63 [−0.58, +1.92] bits |
  | `KL − S` (mode collapse) | **+1.44 [+0.68, +2.29]** bits |
  | `KL − S` at k ≤ 3 | −0.03 [−0.08, 0.00] bits |

  About 70% of the off-support KL rise is the collapse of `P_M` onto fewer of the equally short routes. That is the "necessity is 0/1" finding (README finding 2), which is predicted to diverge whenever `A_v ⊉ C`. Only the remaining ~30% is the distance term, which diverges only when `A_v ∩ C = ∅`.
- **The transformer is not in the pure divergence regime.** Weight decay (0.1) holds the parameter norm at ≈ 98 from 6k steps on.
  - First-step entropy on k = 6 held-out queries falls only modestly (0.66 → 0.55 bits).
  - Its first-step logit gap is non-monotone (2.3 → 5.7 → 2.4 nats).
  - So the mechanism is supported for the trajectory-level KL, not for first-step sharpening. One seed.
- **Concept-world transformers (XM3 family; paper §4, review W1–W2).**
  - The parameter norm plateaus after 8k steps in every run (XM3 99.1 → 103.9 → 102.0 at 4k/8k/12k; XM3wd5 79.3 → 77.8), while invention bits rise fastest there (5.3–6.0 bits per doubling, 8k → 12k). The first-token logit gap on gap queries still rises (XM3 5.9 → 6.9 nats), but it also rises under label smoothing (XM3ls 5.1 → 5.7). The theorem's mechanism (norm growth under GD) is **not** observed; the transformer link is phenomenological, and Θ(log t) is not claimed for them.
  - A Witten–Bell trigram counting imitator recedes at a constant 2.0 bits per doubling ("evidence of absence"). Label smoothing 0.05 (XM3ls) removes the late acceleration (invention +1.2 [−0.0, +2.5] bits 4k → 12k vs +7.0 [+4.6, +9.2] for XM3), with the confound that its base success is lower (0.52 vs 0.85).
  - Gap items are held-out queries, so Theorem 11(1) does not apply to them directly; their closure exclusion is not established.

### II.4 Relation to prior work (T-Q)

- **Implicit bias.**
  - The divergence-to-max-margin result is known: Soudry et al. 2018 and Ji & Telgarsky 2018/2019 for one-hot labels; Thrampoulidis 2024 for soft-label next-token prediction, whose decomposition we use verbatim; Lyu & Li 2020 and Ji & Telgarsky 2020 for homogeneous networks; Tarzanagh et al. 2023 for attention.
  - Those papers study what the parameters converge to. They do not study the *off-support predictive distribution*, its KL to a reference process, or discovery distance.
- **New here:**
  - the reading of the limit support `A_v` as the reachable set of an imitator;
  - (b)–(c), with KL diverging under mode collapse even when the committed action is correct;
  - the unification of the gap lemma (step extrapolation) and query extrapolation as "closure-excluded";
  - the empirical decomposition of the observed KL rise.
- **Mechanism versus ALPINE.** ALPINE (Wang et al. 2024) shows that transformers learn *observed* reachability. Our tabular `θ[y,B]` model is exactly an observed-reachability learner. Theorem 8 adds the dynamics: its scores grow without bound, so its off-support choices harden.
- **Neighbouring results.**
  - Overconfidence growth with training: Guo et al. 2017, calibration.
  - "Generalisation then degradation" off-support resembles epoch-wise behaviour, but here it is a property of the separable-CE path, not of noise.

---

## Part III. The rational horizon: evidence of absence for Bayesian imitators

**Proposition 13 (rational horizon) [elementary; formalises the counting baseline].** Fix a context `h` at which the snapshot process `P_*` never takes action `a`. Suppose `h` is observed `n_h` times in the training stream.

- **(a) Flat Dirichlet.** A Bayesian imitator with a symmetric Dirichlet(α) prior over `K` actions at `h` has posterior predictive
  `P(a|h) = (α/K)/(n_h+α)`, so `−log2 P(a|h) = log2(n_h+α) + log2(K/α)`.
  This grows by exactly **1 bit per doubling** of `n_h`.
- **(b) Hierarchical smoothing.** Take Witten–Bell (equivalently, a hierarchical Dirichlet/Pitman–Yor posterior mean with discount 0) with backoff contexts `h = h_0 ⊃ h_1 ⊃ … ⊃ h_J`. Suppose `a` is unseen after `h_0, …, h_{j−1}` but seen after `h_j`, and each count `c(h_i)` grows linearly in the data `N` while its distinct-continuation count `T(h_i)` saturates. Then
  `P(a|h) = Π_{i<j} T(h_i)/(c(h_i)+T(h_i)) · P_{h_j}(a) = Θ(N^{−j})`,
  so `−log2 P(a|h)` grows by **j bits per doubling** of data.
- **(c) Discoveries.** If every success for `D` must take a never-taken action at contexts with unseen-level depths `j_1, …, j_m`, and those are the only trajectories, then `S_M(D|q) = (Σ_k j_k) log2 N + O(1)`.

*Proof.* (a) is the Dirichlet–multinomial posterior predictive. For (b), unroll the Witten–Bell recursion, which reaches `h_j` through `j` unseen levels; each contributes the factor `T/(c+T) = Θ(1/N)`, and `P_{h_j}(a)` converges to a positive constant. (c) follows by summing over the required decisions. ∎

**Reading.**
- Evidence of absence is not a pathology. Every consistent imitator that converges to `P_*` must eventually assign vanishing mass to moves `P_*` never takes (this is the gap lemma's TV statement). A Bayesian does so at a fixed, data-determined rate.
- In the concept world, a new composition `(r_x, r_y)` is unseen at the trigram level `(m, r_x)` and at the bigram level `r_x → r_y`: explicit macro steps interpose a node between relations. So `j = 2`, which predicts the measured **2.0 bits per doubling** exactly.
- Interpolating learners (Thm 8) also recede logarithmically, at `−log p ≥ γ‖θ_t‖ = Θ(γ log t)`. Their coefficient is set by the margin, not by the data's backoff structure, so it can exceed the rational rate.
- The transformer's 3–6 bits per doubling late (vs 2.0), and the label-smoothing control that removes the excess, are consistent with a rational component plus an interpolation component. This is consistent, not proved.

## Summary of status

| claim | status |
|---|---|
| Thm 1 (cut lower bound, any world) | proved |
| Thm 2 (exact optimum with type checkers, route mixtures) | proved; checked to 10⁻¹⁶ |
| Thm 3 (minimax with partial checkers; outcome-only `Θ(2^S)`) | proved (factor 2, and `m_j` for unchecked blocks) |
| Cor 4 (hint exchange rates; idea = checker + residual) | proved within `F`; general ν < 1 bound proved |
| Prop 6 (heterogeneity identity) | proved; validated per query |
| Exact min-cut duality for multiple routes | **false in general** (counterexample) |
| Thm 8 | proved, given direction convergence (known for GD in the linear case) |
| Cor 9 "eventually increasing" off-support KL | proved; the U-shape is only observed |
| Cor 10 | (a) `log K` bits for any learner: proved; (b) divergence: proved for hardening learners only |
| Thm 11 | proved for log-linear policies under GD (needs Thm 8(d)); not claimed for homogeneous networks |
| Prop 12 (homogeneous) | (a)–(c) proved under directional convergence + Lipschitz normalised logits; (d) not claimed |
| Closure test, minimal model | out-of-window: precision 0.88/0.95, recall 0.94/0.77 (k = 5/6) |
| `Θ(log t)` rate | relies on the known rate for one-hot labels; numerically consistent |
| Transformers, weight decay, saturation level | **conjecture**; saturation not observed by 12k; norm growth absent (norm plateaus) |
