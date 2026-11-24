# Synthetic science world: results

Rerun everything: `bash run_all.sh && ../../.venv/bin/python analyze.py` (run from this directory; about 3 h on an M5
with a shared GPU; one GPU job at a time through `../../gpulock.py`; training resumes from `ckpt/*_latest.pt`).

Code: `world.py` (graph, corpus, exact verifier, baselines) · `model.py` (minimal GPT) · `train.py` · `measure.py`
(sampling, vectorised verifier, teacher forcing, censored CIs) · `evaluate.py` (E1/E4/subgoals) · `macro.py` +
`evaluate_macro.py` (E2; design in `DESIGN.md`) · `analyze.py` (figures, `results/summary.json`).

## 1. Setup

**World (v0, as specified, with the refinements below).** A hidden digraph over n = 200 entities, out-degree
b = 3, R = 6 relation labels (each node's 3 out-edges carry 3 distinct labels, so a step is a relation choice and
the next node is a memorised lookup). Seed 0. 600 edges; reachable-pair counts by distance: 600 / 1751 / 4698 /
9922 / 12364 / 6776 for k = 1..6.

**Corpus ("papers").** `BOS Q A B SEP A r1 X1 r2 X2 … rk B EOS`: a query, then a derivation (a path). The corpus has
(i) single-edge facts `BOS F u r v EOS` for all 600 edges (25% of sequences), and (ii) derivations for a random 50%
of pairs at distance ≤ k_train = 4 (8,351 pairs), each time with a fresh uniformly random *shortest* path.
The corpus process `P_*` is therefore "a uniformly random shortest path", known exactly.

**Held-out "post-cutoff discoveries".** 60 pairs for each k = 1..6, never used as corpus queries; k = 5, 6
exceed every corpus derivation.

**Verifier (exact).** D_any: the trace uses only real edges, ends at B, emits EOS, ≤ 12 steps. D_short: as D_any and
of minimal length k. We report both: D_any is the proposal's discovery; D_short ("find the optimal derivation") is
stricter and less saturated.

**Model.** Decoder-only transformer, pre-LN, GELU MLP, tied embeddings. **Refinement:** no positional embeddings
(NoPE) plus a learned causal token-shift in each block (x_t mixed with x_{t−1}) and a role embedding marking the
two query slots. Justification: this makes the network length-invariant, so failures at k > k_train measure missing
knowledge rather than position-extrapolation failure (a confound for learned/rotary positions). Sizes: S
(d=128, 3 layers, 0.67M params), M (d=256, 4 layers, 3.5M), L (d=384, 6 layers, 10.7M). AdamW (β=0.9,0.98,
wd 0.1), lr 1e-3 (L: 6e-4), 500 warm-up steps, cosine to 5%, batch 256, 12k steps, loss on derivation tokens only.
Model seed 0.

**Measurements.** S(D|q) from N = 2048 samples at T = 1 per query; Clopper–Pearson 95% intervals; when 0/N
succeed we report the one-sided 95% lower bound S > log2 N − log2 ln(1/0.05) and mark the point as censored.
Hint surprisal S(h|q) by teacher forcing. Hinted success from N = 1024 forced-prefix samples. Necessity
ν = P(path passes through the waypoint prefix | success), from the unhinted samples (for node waypoints the string
is the idea, so this is the semantic necessity of theory v2 §1).

**Baselines (exact, per query).** (a) Uniform walk that happens to follow a shortest path: k·log2 b − log2 n_sp.
(b) Uniform walk that hits B within 12 steps. (c) **Corpus memoriser**: at each node move to the neighbour with
the smallest distance to B *observed in the corpus* (on any corpus derivation ending at B), uniformly at random if
none is observed. (c) is the ALPINE-style mechanism (Wang et al. 2024): it is the best a learner can do by
memorising corpus reachability without composing it.

## 2. Sanity checks (model M, 3.5M params, 12k steps)

- Edge memorisation: greedy fact accuracy 600/600, mean P(correct target | u, r) = 0.999998.
- Corpus queries (300 random training pairs × 32 samples, T = 1): success 99.99%.
- Failure modes on held-out queries at k = 6 (share of all samples): invalid edge 13%, ends at the wrong node 20%,
  too long 0.2%, malformed 0%. At k ≤ 3 all failure modes are < 0.5%.
- Teacher-forced P(h|q) vs the frequency of h among unhinted samples: correlation 0.9999 (sampler and teacher
  forcing agree; prefix-forcing = conditioning holds exactly for an autoregressive sampler).
- Sampled vs exact S(D_short|q): exact values computed by summing the teacher-forced probability of every shortest
  path; they lie inside the sampled Clopper–Pearson intervals except for queries with 1–3 successes in 2048
  (differences up to 2.3 bits), and 96% of censored queries have exact S above the censoring bound.

## 3. E1: distance vs derivation depth (Fig. 1)

![fig1](figures/fig1_E1_depth.png)

S(D|q) per k, model M, 60 held-out queries per k (pooled = −log2 of the mean success probability; the mean of
per-query S weights hard queries more):

| k | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| D_any pooled | 0.01 | 0.00 | 0.01 | 0.09 | 0.24 | 0.58 |
| D_any mean (censored at bound; 1 query censored at k=6) | 0.01 | 0.00 | 0.01 | 0.15 | 0.41 | 1.34 |
| D_short pooled (exact) | 0.01 | 0.06 | 0.06 | 0.76 | 0.86 | 1.57 |
| D_short median (exact) | 0.00 | 0.00 | 0.00 | 0.70 | 0.85 | 3.22 |
| D_short mean (exact) | 0.01 | 0.36 | 0.08 | 1.99 | 3.66 | 7.78 |
| corpus memoriser, D_short pooled | 0 | 0 | 0.02 | 0.30 | 0.40 | 1.17 |
| uniform walk along a shortest path (median) | 1.58 | 3.17 | 4.75 | 6.34 | 6.92 | 8.51 |
| first step on a shortest path, P | 1.00 | 0.96 | 0.97 | 0.62 | 0.68 | 0.62 |

Slopes (OLS of per-query S on k, 95% pair-bootstrap CI), bits per derivation step:

| | k = 1..6 | k = 1..4 (inside corpus depth) | k = 4..6 (beyond) |
|---|---|---|---|
| D_any | 0.23 [0.14, 0.32] | 0.04 [0.01, 0.08] | 0.60 [0.30, 0.95] |
| D_short (exact) | 1.45 [1.08, 1.83] | 0.57 [0.31, 0.84] | 2.89 [1.66, 4.25] |

**Findings.**
1. **Not linear: a hockey stick at the corpus frontier.** Distance is ≈0 for every depth the corpus covers
   (k ≤ 3; the held-out pair's own derivation is usually a sub-path of a published one: for 75–100% of held-out
   k ≤ 3 queries the source lies on a corpus derivation ending at B). It jumps at k = 4 (no held-out k = 4 source
   appears in any corpus derivation to B) and keeps rising beyond k_train. The proposal's "roughly linear in k" is
   wrong for this world; the right covariate is **distance beyond the corpus frontier**, not depth.
2. **Far below the random-walk rate on average, but heavy-tailed.** Pooled bits per step (0.1–0.3) are far
   below log2 b = 1.58, but the per-query distribution is bimodal: most queries cost ≈0 bits and a tail is *worse
   than uniform guessing* (max 46.7 bits at k = 6, mean 7.8 vs. the uniform-walk median 8.5). The model is
   confidently wrong on some queries; the mean slope beyond the frontier, 2.9 bits/step, exceeds log2 b.
3. **The model is close to a corpus memoriser** (ALPINE-style "observed reachability"): its D_short pooled
   distances track the memoriser's (0.76 vs 0.30 at k = 4, 1.57 vs 1.17 at k = 6), i.e. slightly worse than the
   best possible use of memorised reachability. Beyond the frontier the first step is close to a guess:
   P(first step on a shortest path) = 0.62 / 0.68 / 0.62 at k = 4 / 5 / 6, against 0.37 / 0.57 / 0.58 for a
   uniformly random neighbour (and 0.96–1.00 at k ≤ 3).
4. **T-A upper bound holds and is loose.** Here S_* = 0 (P_* always writes a shortest path), so T-A gives
   S_M(D_short|q) ≤ KL(P_*‖P_M) per query; it holds for 360/360 queries. Median KL is 0.0, 0.0, 0.0, 0.8, 4.1,
   10.2 bits for k = 1..6, far above S beyond the frontier.

## 4. E4: hint value, necessity and the T1 bound (Fig. 2)

![fig2](figures/fig2_E4_hints.png)

Hints are forced prefixes of the first j waypoints of a uniformly random shortest path (j = 1..k), N = 1024
hinted samples each; 1200 (query, j) rows. Main analysis on D_short (D_any is mostly saturated), restricted to
rows with S(D|q) > 1 bit, uncensored, j < k: n = 277 (151 from queries with a unique shortest path, 126 with
several).

| | unique shortest path (bottleneck) | several shortest paths |
|---|---|---|
| median S(h|q) | 2.19 | 8.33 |
| median V | 2.11 | 2.90 |
| median slack S(h|q) − V [IQR] | **−0.01** [−0.07, 0.03] | **2.36** [0.09, 8.59] |
| median V / S(h|q) | 1.01 | 0.58 |
| median necessity ν̂ | 1.00 | 0.23 |

- V ≤ S(h|q) holds in 97% of rows within the sampling CI of S(D|q) (60% strictly; the bottleneck rows sit on
  the line, so half fall above it by noise).
- **T1 identity** V = S(h|q) + log2 ν̂: median |residual| 0.07 bits.
- **Tight for bottlenecks, slack for many paths**, exactly as T1 predicts: when every successful derivation must
  pass through the waypoint, a hint is worth its full surprisal; when the model has other routes, ν ≈ 0.23 and the
  hint is worth ~2.4 bits less than its surprisal.
- **Model necessity vs ground truth** (right panel): corr 0.74, but the model's ν̂ is bimodal (0 or 1) where the
  graph share is 1/3–1/2: among equivalent shortest paths the model commits to one route (mode-seeking), unlike
  the corpus process, which is uniform over them. Necessity is a property of the model, not of the world.
- **Where the bits sit (T2 ladder).** For queries with S > 1, the mean increments V(h_j | h_{j−1}) are 2.95, 0.95,
  0.00, 0.00, … bits for j = 1, 2, 3, …: nearly all of the distance is in the first one or two waypoints (the steps
  taken outside the corpus-observed region); the first waypoint alone removes a median 100% of S.
- **Best-of-N exchange.** For the 18 rows with unsaturated hinted success (p_h ≤ 1/2), Δlog2 N_{1/2} − V has
  median −0.002 bits. With p̂ plugged in, Δlog2 N_{1/2} − V = δ(p_h) − δ(p) is an algebraic identity, so this only
  confirms the corrected statement (theory v2 §3) is the right one; it is in [0, 0.471] iff V ≥ 0.

## 5. Verifiable subgoals: product vs sum (Fig. 3)

![fig3](figures/fig3_subgoals.png)

Outcome-only best-of-N for D_short costs k·2^{S(D_short|q)} generated steps (exact S). Stepwise search with a
perfect waypoint checker ("is y on a shortest path to B?") costs Σ_i 1/q_i proposed steps, where q_i is the
model's probability of proposing an accepted step (computed exactly from logits along 16 sampled trajectories).

| k | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| outcome-only, mean log2 cost | 0.01 | 1.36 | 1.67 | 3.99 | 5.98 | 10.36 |
| checker, mean log2 cost | 0.00 | 1.32 | 1.62 | 3.57 | 5.22 | 8.27 |
| outcome-only, median log2 cost | 0.00 | 1.00 | 1.59 | 2.70 | 3.17 | 5.81 |
| checker, median log2 cost | 0.00 | 1.00 | 1.59 | 2.23 | 2.56 | 5.41 |
| share of queries where checker is cheaper | 0.13 | 1.0 | 1.0 | 0.97 | 0.95 | 0.83 |

The checker helps, and its advantage grows with depth (2.1 bits on average at k = 6, up to ~30 bits on single
queries), but far less than "2^{ks} vs k·2^{s}" suggests. Reason: the per-step surprisals are not spread evenly;
almost all of a query's distance sits in one or two steps (Section 4). Sum and product of 2^{s_i} differ little
when one term dominates. The saving factor is 2^{Σs}/Σ2^{s}, which is large only when difficulty is spread over
many steps. On 17% of k = 6 queries the checker is *worse*: accepting any locally valid step can lead into a
sub-tree the model does not know, where later q_i are tiny. (The sum-vs-product core is known, Wies et al. 2023;
this is a measurement of it.)

## 6. E3 along training (model M snapshots)

![fig3b](figures/fig_E3_training_steps.png)

Exact S(D_short|q) and KL(P_*‖P_M | q) on the held-out queries at steps 1.5k, 4k, 6k, 8k, 10k, 12k (one model
seed; paired query-bootstrap 95% CIs on the change between snapshots, 4000 resamples):

| change in mean per-query bits | k ≤ 3 (inside corpus depth) | k = 4 | k = 5–6 (beyond corpus) |
|---|---|---|---|
| S, 1.5k → 12k | −0.06 [−0.25, 0.12] | −0.32 [−1.20, 0.69] | +0.63 [−0.61, 1.95] |
| S, 4k → 12k | **−0.17 [−0.36, −0.02]** | −0.14 [−1.15, 0.86] | +0.60 [−0.70, 1.90] |
| KL(P_*‖P_M), 1.5k → 12k | −0.09 [−0.28, 0.10] | −0.26 [−1.21, 0.77] | **+2.07 [0.74, 3.43]** |
| KL(P_*‖P_M), 4k → 12k | **−0.17 [−0.37, −0.03]** | −0.06 [−1.06, 1.03] | +1.02 [−0.23, 2.29] |

Pooled S is ≈0.04 bits inside corpus depth, and flat after 4k steps at ≈0.8 (k = 4) and ≈1.2 bits (k = 5–6).
Reading: with more training, distance inside the corpus's query support falls; beyond the frontier it **does not
fall** (the point estimate rises, but the CI includes 0 with one seed). The divergence from the corpus process on
those queries, KL(P_*‖P_M | q), *does* grow significantly from 1.5k to 12k steps: imitation improves on the query
support and gets worse off it (theory v2's "imitation is query-relative"). This is query extrapolation with
S_* = 0, distinct from the step-extrapolation / S_* = ∞ test of E2 below.

## 7. E2: discoveries that need a never-used primitive (macro world; design in DESIGN.md)

**World.** Same graph; step budget K = 4; a concept is a relation composition c = (r_x, r_y) (36 in total), defined
in a reasoning prefix `DEF m r_x r_y` and then usable as ONE step `m Z Y` (Z = edge(X, r_x), Y = edge(Z, r_y)).
18 concepts are used by the corpus process P_*, 18 never appear. Items (80 each, held out): *base* (d ≤ 4,
no concept needed, S_* = 0), *macro* (d > 4, solvable within budget with a corpus concept, S_* = 0), *gap*
(no corpus concept suffices; at least one never-used concept does; S_* = ∞). Corpus: 15,163 derivations (50% of
eligible base and macro pairs with d ≤ 8) + all 600 edge facts. Model: 3.5M params as M. N = 1024 samples per
item; gap items additionally use the exact identity P(D|q) = Σ_{c ∈ C_i, m} P(DEF m c | q) P(D | q, DEF m c)
(the first DEF line is a prefix-free partition and only solving definitions can succeed), with P(DEF|q) by teacher
forcing and P(D|q, DEF) from 128 forced samples per (c, m): this resolves success probabilities far below 1/N.

**v1 failed the acceptance test and was replaced.** In v1 a macro step was `m Y` (two-hop lookup inside one token
prediction), with 12 corpus concepts. At 8k steps: macro items P(D | corpus definition forced) = 0.48, but gap
items P(D | correct new definition forced) = 0.00, with 59% of forced samples making an invalid step. v1 measured
"cannot execute an unseen composition implicitly" (consistent with Wang et al. 2024 on implicit two-hop
reasoning), not a conceptual gap. v2 (`m Z Y`, 18/18) separates using a definition from inventing one.

**Acceptance test (v2, `diagnose_macro.py`, 30 items each, 32 samples per forced prefix).**

| step | macro: P(D \| corpus DEF forced) | macro: share of sampled DEFs that work | gap: P(D \| solving new DEF forced) | gap: P(D \| placebo new DEF) | gap: P(D \| corpus DEF) |
|---|---|---|---|---|---|
| 2000 | 0.38 | 0.17 | 0.12 | 0.000 | 0.000 |
| 4000 | 0.54 | 0.24 | 0.14 | 0.000 | 0.000 |

Execution of a forced new definition now mostly works: of macro steps written after a forced new definition,
93% get the first hop right and 70% both hops (corpus concepts: 99% / 90%). The remaining gap-vs-macro difference
is *planning with* the new concept (37% of forced gap samples exceed the budget: the model uses the macro once,
in the wrong place, having never seen paths that use it). Placebo definitions never help. We accept: the correct
definition turns an essentially unreachable item into one at ~3 bits, a placebo does nothing.
Why `macro` success is low (0.15 unforced at 4k): both choice and execution — only 24% of sampled definitions
are a working concept, and even the corpus process's own definition, forced, succeeds 54% of the time.

### 7.1 XM2 (v2, `m Z Y`) along training: inverse scaling, but the gate fails

(80 items per type; N = 512 samples, 64 forced samples per (concept, symbol) for the stratified gap estimate;
item-bootstrap 95% CIs. XM2 was trained to 6.75k steps, partly on CPU after GPU contention, then stopped.)

| step | base S | macro S | gap S (stratified) | gap: P_M(DEF of a solving concept) | gap: P_M(DEF of any new concept) | gap: P(D \| solving new DEF forced) | macro: P(D \| corpus DEF forced) | mean KL(P_*‖P_M \| q), base / macro / gap |
|---|---|---|---|---|---|---|---|---|
| 250 | 8.11 | 16.3 | 26.6 | 8.7e-4 | 7.5e-3 | 0.000 | 0.000 | 10.8 / 21.9 / 30.6 |
| 1000 | 0.74 | 4.85 | **14.2** | 4.1e-4 | 2.5e-3 | 0.087 | 0.27 | 1.6 / 7.5 / 7.7 |
| 2000 | 0.54 | 3.90 | 17.7 | 9.3e-5 | 1.1e-3 | 0.070 | 0.38 | 1.6 / 6.8 / 7.6 |
| 4000 | 0.37 | 2.83 | 18.7 | 6.4e-5 | 1.2e-3 | 0.074 | 0.49 | 1.7 / 6.5 / 7.6 |
| 6000 | 0.31 | 2.72 | **17.6** | 4.5e-5 | 8.3e-4 | 0.083 | 0.53 | 1.8 / 6.9 / 9.0 |

Change from 1k to 6k steps (paired item bootstrap): gap S **+3.5 bits [1.6, 5.5]**; −log2 P_M(DEF of a solving
concept) +3.2 [2.1, 4.4]; macro S −2.1 [−2.7, −1.6]; base S −0.44 [−0.60, −0.29].

- **The T-A shape appears**: after an initial phase (250 → 1k) in which everything improves, distance to
  combinational items keeps falling while distance to gap items *rises*, non-monotonically (14.2 → 18.7 → 17.6).
  The rise is carried almost entirely by the vanishing probability of *writing* a solving definition (4.1e-4 →
  4.5e-5, 3.2 bits); the probability of succeeding once it is written stays ≈0.08.
- **But the acceptance gate fails.** With the correct new definition forced, success is 0.07–0.09 against
  0.27–0.53 for a forced corpus definition on macro items (ratio ≈ 0.16, gate requires ≥ 0.5), and the number of gap
  items with any forced-definition success *shrinks* with training (61 → 32 of 80). Diagnosis at 4k (§7 above):
  first hops of new macros 93% correct but second hops 70% (corpus macros 99% / 90%), and 37% of forced samples
  exceed the budget. The model executes corpus compositions as memorised macros rather than reading the definition,
  so XM2 cannot cleanly separate "the snapshot never takes the step" from "cannot use a new definition".
- **The gap lemma is vacuous on every gap item**: mean per-query KL(P_*‖P_M | q) on gap items is 7.6–9.0 bits
  (5–6 nats), so ½·log2(2/KL) < 0. The event bound S_M ≥ −log2 P_M(DEF of a solving concept) is 11–14.5 bits
  and tracks the stratified S within ~3–4 bits.
- **Imitation quality on the test queries** (mean KL per query) improves for base and macro items and stops
  improving (rises at 6k) for gap items: query-relative imitation again.

<!--XM3-->

<!--E3SCALE-->

### 7.2 XM3 (v3, `m r_x Z r_y Y`, fully explicit): the horizon, replicated across worlds, sizes and weight decay

Added by the coordinator after the agent was stopped. Analysis: `analyze_e2_horizon.py [TAGS]`; figure: `figures/fig_E2_horizon_XM3_XM3r1_XM3L.png`; tables: `results/E2_horizon_{TAG}.csv`.

**Protocol.**
- 30 gap items per run, N = 512 samples, 64 forced samples per (solving concept, symbol).
- Gap-item distance via the exact identity above: `S = inv + exp`.
  - `inv = −log2 P_M(DEF of a solving concept)`, by teacher forcing.
  - `exp = −log2 P(D | solving DEF forced)`, floored at 0.5/64 when there are 0 successes.
- Paired item bootstrap from step 1k to 12k.

| run | params | world / seed | wd | gap S, 1k → 12k (paired Δ) | items rising | Δ invention bits | Δ exploitation bits | base S at 12k | KL(P_*‖P_M) on gap queries |
|---|---|---|---|---|---|---|---|---|---|
| XM3 | 3.5M | 0 / 0 | 0.1 | 19.5 → 31.0 (+11.5 [+9.3, +13.8]) | 28/30 | +10.9 [+8.7, +12.9] | +0.7 [−0.2, +1.5] | 0.31 | 9.6 → 7.4 → 16.5 |
| XM3r1 | 3.5M | 1 / 1 | 0.1 | 17.8 → 28.4 (+10.6 [+8.2, +13.0]) | 28/30 | +10.4 [+8.2, +12.5] | +0.2 [−0.5, +0.9] | 0.40 | 9.9 → 7.5 → 17.3 |
| XM3L | 11.6M | 0 / 0 | 0.1 | 19.0 → 30.9 (+11.9 [+10.1, +13.8]) | 30/30 | +11.2 [+9.3, +13.2] | +0.7 [+0.0, +1.4] | 0.17 | 8.5 → 7.2 → 17.2 |
| XM3wd5 | 3.5M | 0 / 0 | 0.5 | 17.6 → 27.9 (+10.3 [+8.1, +12.4]) | 28/30 | +9.2 [+7.4, +11.0] | +1.1 [+0.1, +2.0] | 0.23 | 8.9 → 6.9 → 14.6 |

**Findings.**
1. **The imitation horizon replicates.**
   - In every run, distance to snapshot-gap items rises by ~10–12 bits over training. Base distance falls to ≈0.2–0.4 bits, and combinational macro distance falls (8 → 4–6 bits).
   - The rise is almost entirely invention bits: the model's probability of writing a never-used definition shrinks, at ~3 bits per doubling of steps. Unhinted spontaneous new definitions fall from 0.7% to exactly 0.
   - The off-support KL is U-shaped in every run, as Thm 8's minimal model predicts.
2. **Size makes no difference at matched steps.** Paired XM3L − XM3 gap S is −0.4 [−1.5, +0.7], +0.8 [−0.6, +2.1] and −0.0 [−2.0, +2.0] bits at 1k, 4k and 12k. Training (logit-scale growth), not parameter count, drives the horizon here.
3. **Weight decay 0.5 slows the horizon (−2.8 invention bits at 12k) but shows no plateau.** The saturation conjecture is not confirmed within 12k steps.
4. **The exploitation gap persists.**
   - With a forced solving new definition, success is ≈0.08, against 0.63 for a forced corpus definition. The pre-registered gate (≥ 0.5×) fails here too, even though execution is now pure copying plus lookups.
   - The remaining failure is planning with an operator whose reachability was never observed. Most failures exceed the budget.
   - For imitators, "conceptual gap" therefore collapses into "out of reach" in the proposal's taxonomy.
5. **Breadth** (`evaluate_macro.py --matrix`, XM3 final: 30 gap items × 36 definitions, 64 samples per cell).
   - Only solving new definitions ever help: precision 1.0, with 0 successes in 1,016 placebo or corpus-definition cells.
   - Recall is 0.23 and AUC 0.62 (p = 5e-27). Per-concept breadth correlates with the number of items solved (r = 0.63).
6. **Escape by search over ideas.**
   - Procedure: enumerate the 18 never-used definitions and verify outcomes.
   - On the 10/30 items where any definition works, this reaches D at ≈5.5 bits, against 26.2 bits for the model's own sampling: −20.7 bits.
   - On the other 20 items, even enumeration fails within 1,152 samples.
   - A checkable, enumerable idea space breaks the invention horizon but not the exploitation horizon (cf. theorems.md Cor 4).

## 10. Caveats and known pitfalls

- **One world seed, one model seed per configuration.** Query-level CIs (Clopper–Pearson, pair bootstrap) are
  reported; seed-level variance is not. The training-step trends in §6 are within-seed.
- **D_any saturates.** Any valid path of ≤12 steps is accepted, and the model detours around unknown regions, so
  S(D_any|q) is tiny. D_short (minimal-length derivation) is the more informative discovery; we report both.
- **Held-out ≠ unseen.** For k ≤ 3, 75–100% of held-out queries have their source on a published derivation to the
  same target, so they are "post-cutoff" only as queries, not as content. This is why distance is ≈0 there, and
  it mirrors real post-cutoff papers whose results are partly implied by earlier ones.
- **Path-star / Clever-Hans pitfall** (Bachmann & Nagarajan 2024): teacher forcing makes all steps after the first
  trivial when the path is determined by the first choice. In our random digraphs each step's choice needs target
  information, the model gets 100% of corpus queries right, and the hard decision is at the frontier, so the
  pitfall does not dominate E1. It does appear in E2: the definition must be chosen before the path is written.
- **Backward chaining** (Brinkmann et al. 2024) and **observed-reachability** learning (Wang et al. 2024, ALPINE):
  our memoriser baseline implements the latter exactly and the model tracks it closely, consistent with ALPINE's
  claim that transformers learn observed rather than transitive reachability. We did not probe mechanisms.
- **Architecture choice.** NoPE + token-shift was chosen to remove position extrapolation. Results at k > k_train
  could differ with RoPE or learned positions (likely worse).
- **Stepwise-search cost** uses the exact expected number of proposals per step (1/q_i) along 16 sampled
  trajectories, not simulated rejection sampling; it ignores the cost of the checker itself.
- **Prior art** for the measurement building blocks: sum-vs-product cost of verified subgoals (Wies et al. 2023;
  Prystawski et al. 2023, locality of experience), graph-navigation transformers (Khona et al. 2024; Saparov et
  al. 2025 on learning to search).

## 11. Surprises and problems for the theory

1. **"Linear in depth" is the wrong law.** Distance is ≈0 up to the corpus's depth and then rises; the covariate is
   steps *beyond the snapshot's frontier*. Per-query distances are bimodal and heavy-tailed (0 bits for most,
   up to 47 bits for some), so "bits per step" depends on whether one pools probabilities (0.1–0.3) or averages
   surprisals (up to 2.9, above the random-walk 1.58).
2. **The model can be farther than ignorance.** Confident, wrong priors learned from the corpus put some held-out
   discoveries tens of bits away, more than a uniform walker. Distance is not bounded by a "no-knowledge" baseline.
3. **What is S_*?** In a world where the corpus process sees the hidden graph, P_* is an oracle and S_* = 0 for
   every reachable query, so "imitation converges to the snapshot's distance" is only as meaningful as P_*'s
   extension to *new queries*. A snapshot-restricted reasoner (our corpus memoriser) is a more useful reference
   point: the model tracks it, not P_*. Relatedly, imitation is query-relative (theory v2): KL(P_*‖P_M | q) fell on
   corpus-like queries and *rose* beyond the frontier during training.
4. **T1 is tight exactly for bottlenecks, and necessity is model-relative.** Bottleneck hints: slack −0.01 bits.
   Multi-route hints: slack 2.4 bits. But the model breaks symmetry among equivalent routes (ν̂ ∈ {0, 1} where the
   graph says 1/2), so the same hint can be a bottleneck for one model and worthless for another.
5. **Checkers help less than "sum vs product" suggests** when difficulty is concentrated in one step (it is here:
   the first waypoint holds ~all the bits). Saving factor = 2^{Σs}/Σ2^{s}; ≈2 bits at k = 6.
6. **The gap lemma is vacuous at the sequence level** (see §7): per-query KL(P_*‖P_M | q) on gap items is 5–30
   bits, far above the 2 nats where ½·log2(2/KL) turns positive. The sharp, exactly computable version is the
   event bound P_M(D) ≤ P_M(trajectory takes a step outside supp P_*), here P_M(DEF of a never-used concept).
   We suggest stating the lemma with that event: TV only enters through it.
7. **A definition is not enough.** Forcing the correct new definition leaves ~3 bits of residual (the model has
   never planned with the concept), so under the proposal's taxonomy many E2 items are "out of reach", not
   "conceptual gap": using a new primitive needs practice, not just its statement. v1 of the world showed the
   extreme case (a definition the model cannot execute at all).

