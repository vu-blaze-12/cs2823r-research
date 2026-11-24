# conflictsim

This package computes exact Bayesian ideal answers for granular QA over conflicting sources. It implements the proposal's §3 generative model, without LLM calls or network access.

```
cd conflict/sim
../.venv/bin/python -m pytest -q                      # 18 tests, including hypothesis property tests
../.venv/bin/python experiments/baseline_regret.py    # writes results/baseline_regret.{json,md}
```

## Modules

### `hierarchy.py`
- Laminar hierarchies whose nodes are contiguous leaf blocks.
- Every level is also a partition of the leaves, and off-grid partitions can be added: `month_of_year`, and `age2` for 2-year windows offset by one year.
- Factories:
  - `date_hierarchy(y0, y1, "day"|"year")`: day / month / year / decade / century / root.
  - `log_bin_hierarchy`
  - `block_hierarchy`
- Provides `cover`, `node_mass`, and `node_out_mass`. `node_out_mass` gives 1−P without cancellation.

### `model.py`
Source kinds:
- `indep`: reliability r. The error model is near-miss with weight ν (width w) mixed with a prior draw.
- `copier`: copy probability c.
- `correction`: a verdict on an `indep` target that is truthful with probability r.
- `namesake`

Functions:
- `generate`
- `exact_posterior`: vectorized, O(n·|Ω|). Corrections are marginalized over the target's latent reliability.
- `brute_posterior`: enumerates every latent indicator, as an independent check.
- `permute_item`

### `decide.py`
- `Scorer`: I as normalized or raw bits.
- `es`
- `ideal`: S*_λ, with ties broken toward the coarser node.
- `regret`
- `relation`: ideal, overclaim, underclaim, or misresolution.
- `min_level_mask`: for restricted questions such as "which decade?".
- `logical_standard(item, "lex"|"greedy")`:
  - `lex` is the global lexicographic construction.
  - `greedy` follows the PDF's tier-by-tier text literally.

### `baselines.py`
Seven rules:
- Five surface heuristics: majority, newest, top tier, most specific, intersect-then-cover. They read all documents, including namesakes and copies, and ignore corrections.
- argmax leaf.
- count-weighted: the exact model with equal r, copies treated as independent, and corrections ignored.

### `conflict_types.py`
- Factories for T0–T7. Items are accepted by rejection on observed documents, then shuffled.
- `base_prior`: year weight rising 3:1 over the period, uniform over days.

## What the tests check

- Exact posterior = brute force, including copier chains, corrections, namesakes, off-grid claims, and shuffled documents.
- Simulated a* given D matches P(a|D), and E[TS|D] = ES (Monte Carlo).
- Prop 2 along the λ path.
- Prop 3 under prior-drawn errors.
- Order and irrelevance invariance.
- Copy invariance holds when c = 1 and fails for c < 1.
- lex ⊆ literal greedy, and the two differ on the 4-leaf counterexample.
- Corrected Prop 1: with r_t = 1−δ^{w_t}, prior-drawn errors, and δ = 1e-5:
  - the posterior concentrates on the lex set;
  - S*_100 = cover(L) = N_L;
  - at the same δ, λ → ∞ gives the root, so the limits do not commute.
- The counterexamples from `theory/checks`:
  - level incoherence;
  - the non-nested λ path;
  - anti-corroboration under near-miss errors;
  - copier likelihood ratios.
