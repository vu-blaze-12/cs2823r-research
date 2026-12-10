# Theorem 8 in the concept world: an exact log-linear bridge (review W1a)

Files: `concept_loglinear.py` (script), `concept_loglinear.json` (all numbers), `concept_loglinear.png` (figure),
`concept_loglinear.out` (log). The script ran on CPU with numpy and scipy only. It uses no sampling: every probability is exact.

A 1e6-step extension of the main run (`--long`, writing `concept_loglinear_long.json`) was still running when
this was written. Re-run `../../.venv/bin/python concept_loglinear.py --post` after it finishes to add
`analysis.post.long_1e6` to the json and the 1e5–1e6 window to Fig. (a)–(c). The numbers below are for t ≤ 1e5. **Update (1e6 run, computed by hand because `--post` expects intermediate log points the long run did not record):** at t = 1e6, ‖θ‖ = 51.5, in-support KL = 0.0002, and gap invention bits = 4.78 (any-new 4.78). Over [1e5, 1e6] the gap rate is **0.60 bits per doubling**, up from 0.25 over [1e4, 1e5] and approaching the asymptotic 1.0. ‖θ‖ grows 5.7 per e-fold, against the predicted ‖û‖ = 6.49. Combinational and base bits are 0.0001 and 0.0000.

## Setup

- **World.** `MacroWorld(MacroConfig(seed=0, p_train=0.5, n_known=18, full_explicit=True))` (the XM3 world). It has
  15 163 corpus queries (8 462 base and 6 701 macro), 18 known and 18 new concepts, and K = 4.
- **Decision modelled.** We model the DEFINITION decision at the first step, a choice among 37 options: no DEF, or DEF
  of concept c (c = 1, …, 36). The macro symbol m is marginalised, as in the transformer's `p_def_solving`.
- **Policy.** π(a | A, B) ∝ exp θ·ψ(A, B, a), with binary features.
  - Main features ("aug", 68 dimensions):
    - ψ(NONE) = e_N[bucket of the base distance d(A, B)];
    - ψ(c) = e_C[c] + e_X[r_x] + e_Y[r_y] + e_D[bucket of d_c(A, B)], where d_c is the augmented distance from
      `macro.cdist`.
    - e_X and e_Y are relation-level, so new concepts share them with known ones. e_D is a query × concept
      interaction shared by all concepts. Only e_C is concept-specific.
  - Ablation ("coarse"): e_D is replaced by r_x·1[r_x ∈ out(A)] and r_y·1[r_y ∈ in(B)].
- **Targets.** P_*'s exact DEF distribution, from `pstar_concepts`. It is uniform over the known concepts at minimal
  augmented distance, or NONE when d ≤ K. It matches the marginal of `pstar_support` to within 6e-17 on 400
  training queries and on all 90 items.
- **Training.** Full-batch GD on the exact mean cross-entropy, from θ = 0, with lr 0.35, run to 1e5 steps.
  - The step size satisfies lr < 2/β (β ≤ max‖ψ‖² ≤ 5), and the loss decreased monotonically in every run.
  - The 51 log points cover each decade.
- **Items.** The same 90 items as `XM3_macro_items.csv` (30 gap, 30 macro, 30 base). The event D is:
  - for gap items, the solving set; this gives the invention bits;
  - for macro (combinational) items, P_*'s DEF;
  - for base items, NONE.

**Assumptions checked, not assumed:**
- **(A1).** The LP margin is 0.667 under the box constraint |u| ≤ 1. The exact max-margin QP gives ‖û‖ = 6.487;
  the primal and dual objectives agree to 1e-13, and 1 150 of 3 332 unique constraints are active.
- **(A2).** It holds with θ° = 0, because P_* is uniform on its support at every corpus query.
- **Direction convergence.** cos(θ(1e5) − θ(1e4), û) = 0.984.
- **Coarse ablation.** The LP margin is 0, so (A1) fails and Theorem 8 does not apply exactly.

## (a) Gap items are closure-excluded

Under the exact û, **30/30 gap items are excluded**, each with γ_û = 1.000. None of the 30 combinational items and
none of the 30 base items are excluded (γ = 0).

Why: in û, the concept-identity score (θ_C + θ_X + θ_Y) is 0.043 for every known concept and −1.957 for every new
one.
- Each new concept has a binding training constraint (margin exactly 1). It comes from the 788–1 450 corpus queries
  per new concept in which that concept is at least as short as P_*'s choice, yet P_* never uses it. This is
  evidence of absence, pinned on the concept-specific coordinate.
- At every gap item:
  - the solving concepts (augmented distance 4) score −1.957 + 0.079 = −1.878;
  - the best known concept (distance 5) scores −0.878;
  - NONE scores −0.879.
  - So γ = 1 exactly, and the 30 items are structurally identical under û.
- **This corrects the hypothesis in the brief.** The solving concepts' shared features *do* carry positive weight
  in the support: e_D[4] = +0.079 and e_X[1] = +0.415. Exclusion comes only from the concept-identity coordinate.

**Out-of-window closure test.** v is estimated from θ(1e4) − θ(1e3); "grows" means the bits rise by more than 0.05
over [1e4, 1e5].
- At tolerance 0.01 (and 0.001), 30/30 gap and 0/60 other items are predicted excluded. All 30 gap items grow and 0/60
  others do, so **precision = recall = 1.0 over 90 items**.
- At tolerance 0.05, recall falls to 0.53 (precision 1.0), because the near-tie at margin 1 is fragile under a
  finite-t estimate of v.
- Within the gap items alone, the test is degenerate: there are no negatives. Over all 90 items it amounts to a
  type classifier.
- Coarse ablation: recall 1.0, but precision is 0.61 at tolerance 0.01 (19 combinational false positives) and 0.86
  at 0.05. This shows the test relies on (A1).

## (b) Dynamics

**Gap invention bits are U-shaped.**
- They start at 4.42 bits (uniform policy) and fall to 1.85 at t ≈ 4e3. This is early generalisation through e_D
  and e_X/e_Y.
- They then rise to 2.78 at 1e5, i.e. +0.83 over [1e4, 1e5], or **+0.25 bits per doubling**.
- The asymptotic prediction is γ_û = **1.0 bit per doubling** for every item, because θ_t ≈ û ln t gives a logit gap
  of γ ln t nats, which is γ bits per doubling.
- The run is still pre-asymptotic at 1e5: ‖θ‖ grows at 4.8 per e-fold against ‖û‖ = 6.49 (R² of the log fit
  0.9998). The 1e6 extension tests this.

**Combinational and base items converge.** Combinational bits fall from 3.99 to 0.0010, and base bits fall to 0.0003.
Their rates over [1e4, 1e5] are −0.003 and −0.001 bits per doubling. In-support KL falls monotonically to 0.0014 bits.

**Coarse ablation.** Gap invention bits grow at **1.00–1.02 bits per doubling from 1e3 on** (Θ(log t) fit
R² = 0.99995) and reach 14.3 bits at 1e5. Combinational items stay bounded at 2.68 bits, and in-support KL plateaus
at 1.19 bits. This is the non-separable (Ji–Telgarsky) case: the new-concept one-hots, which are never in any support,
form a separable direction.

## (c) Comparison with counting and with the transformer

**Rates (bits per doubling).** Rate per doubling is invariant to rescaling time, so it is comparable across lr, GD
and Adam.

| learner | bits per doubling |
|---|---|
| log-linear, main | 0.25 measured; asymptote 1.0 |
| coarse | 1.0 |
| counting trigram | 2.0 (1.98–2.00) |
| XM3 | 2.9 (log fit 500 → 12k); 1.7–5.8 per interval |

So the theory model recedes **slower** than counting and than XM3.

Levels at the end of training:
- this model: 2.8 bits at 1e5 (coarse: 14.3);
- XM3: 11–25 bits;
- counting: 22–31 bits.

The rate depends on how the decision is factorised. Here it is one softmax with margin normalised to 1. The counting
baseline gets 2.0 from its two unseen tokens.

**Per-item correlation with XM3** (rate 1k → 12k, n = 30):
- **ρ = +0.26** (permutation p = 0.16, 95% CI [−0.15, 0.60]).
- The asymptotic theory predicts no ranking at all, since γ = 1 for every item.
- The model's finite-t rate is driven by the number of solving concepts (ρ = −0.83). XM3's rate is not
  (ρ = −0.28, n.s.).
- Levels correlate at ρ = 0.47 (p = 0.01), but this is the solving-set size. Controlling for it gives ρ = 0.17
  (p = 0.38); among the 17 one-solver items, ρ = 0.26 (p = 0.32) for levels and 0.03 for rates.
- Coarse: ρ = 0.08.
- **The theory model does not predict which gap items recede most in the transformer.**

**Label smoothing 0.05.**
- Prediction: the targets have full support, so the loss is coercive on the row space and θ converges, with bounded
  logits and a plateau.
- Verified:
  - ‖θ‖ goes 17.1 → 18.9 (1e4 → 1e5), and the gradient norm is 7e-5;
  - gap invention bits go 1.25 → 1.20 (−0.014 bits per doubling), and no item moves more than 0.09 bits;
  - the largest training logit range is 12.4 nats, against 32.5 nats (and growing) without smoothing.
- θ still drifts slowly along flat, collinear directions (Δθ = 6.0 over the last decade) without changing the
  policy. At every gap item a solving concept is the smoothed model's top choice.

## What this shows and what it does not

**Shows**, in the theorem's own model class, on the exact concept world and the same 30 items:
- (A1) and (A2) hold;
- the gap items are provably closure-excluded, and the mechanism is identified (evidence of absence on the
  concept-identity coordinate);
- the out-of-window v separates diverging gap items from converging combinational and base items;
- label smoothing removes the divergence.

**Does not show:**
- that the transformer is closure-excluded, or that its recession is this mechanism (its norm plateaus);
- the transformer's rate: the model is slower than counting, and much slower than XM3;
- the transformer's level: 2.8 bits against 11–25;
- the transformer's per-item ranking.

The main model is far from asymptotic by 1e5 steps, and its early generalisation, driven by the oracle-like e_D
feature, makes gap items *closer* than in any other learner for at least 1e4 steps. Results depend on the feature
map: the coarse model matches the transformer's level better and recedes cleanly, but violates (A1).
