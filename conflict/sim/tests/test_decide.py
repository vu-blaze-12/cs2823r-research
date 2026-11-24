from dataclasses import replace

import numpy as np
from hypothesis import given, settings, strategies as st

from conflictsim import (Item, Scorer, Source, Spec, block_hierarchy, exact_posterior, generate, greedy_set, ideal,
                         lex_set, logical_standard, node_mass, node_out_mass, relation, source_factor, with_floor)
from helpers import random_spec, small_world

LAMS = [0, .05, .1, .25, .5, 1, 2, 4, 9, 20, 100]


@settings(max_examples=200, deadline=None)
@given(st.integers(0, 10**9))
def test_prop2_lambda_monotonicity(seed):
    rng = np.random.default_rng(seed)
    h, q = small_world(seed=seed)
    sc = Scorer(h, q)
    P = node_mass(h, rng.dirichlet(np.ones(h.n) * rng.choice([.05, .3, 1])))
    path = [ideal(P, sc.I, l) for l in LAMS]
    assert all(P[b] >= P[a] - 1e-12 for a, b in zip(path, path[1:]))
    assert all(sc.I[b] <= sc.I[a] + 1e-12 for a, b in zip(path, path[1:]))


@settings(max_examples=200, deadline=None)
@given(st.integers(0, 10**9))
def test_prop3_corroboration_under_prior_drawn_errors(seed):
    rng = np.random.default_rng(seed)
    h, q = small_world(seed=seed)
    sc = Scorer(h, q)
    it = generate(random_spec(h, q, rng, nu=0.0), rng)
    post = exact_posterior(it)
    part = str(rng.choice(["leaf", "b3", "mod3"]))
    C = int(rng.integers(0, h.partitions[part].max() + 1))
    new = Item(Spec(h, q, [Source("indep", float(rng.uniform(.05, .95)), part, 0.0, 1)]), [C], [None])
    post2 = post * source_factor(new, 0)
    post2 /= post2.sum()
    Cmask = new.claim_mask(0)
    for lam in LAMS:
        before = ideal(node_mass(h, post), sc.I, lam)
        after = ideal(node_mass(h, post2), sc.I, lam)
        if (h.mask(before) & Cmask).any():
            assert (h.mask(after) & Cmask).any()


@settings(max_examples=200, deadline=None)
@given(st.integers(0, 10**9))
def test_four_way_relation_is_exhaustive(seed):
    rng = np.random.default_rng(seed)
    h, _ = small_world()
    a, b = rng.integers(0, len(h.lo), 2)
    rel = relation(h, int(a), int(b))
    inter = (h.mask(a) & h.mask(b)).any()
    assert rel in ("ideal", "overclaim", "underclaim", "misresolution")
    assert (rel == "misresolution") == (not inter)


def _claims_item(h, q, claims, tiers, rel, nu=0.0):
    src = [Source("indep", rel[t], part, nu, 1, tier=t) for (part, _), t in zip(claims, tiers)]
    return Item(Spec(h, q, src), [c for _, c in claims], [None] * len(claims))


@settings(max_examples=150, deadline=None)
@given(st.integers(0, 10**9))
def test_lex_set_is_subset_of_literal_greedy_set(seed):
    rng = np.random.default_rng(seed)
    n = 20
    claims = [(rng.random(n) < rng.uniform(.1, .6), int(rng.integers(1, 4))) for _ in range(int(rng.integers(1, 7)))]
    claims = [(m, t) for m, t in claims if m.any()] or [(np.ones(n, bool), 1)]
    L, G = lex_set(n, claims), greedy_set(n, claims)
    assert L.any() and not (L & ~G).any()


def test_literal_greedy_construction_is_not_the_lexicographic_set():
    """Tier 1: {0,1} vs {2,3}; tier 2: {0} twice. Lex-min set {0}; the literal construction gives {0,2,3}."""
    n = 4
    m = lambda *a: np.isin(np.arange(n), a)
    claims = [(m(0, 1), 1), (m(2, 3), 1), (m(0), 2), (m(0), 2)]
    assert np.flatnonzero(lex_set(n, claims)).tolist() == [0]
    assert np.flatnonzero(greedy_set(n, claims)).tolist() == [0, 2, 3]


@settings(max_examples=100, deadline=None)
@given(st.integers(0, 10**9))
def test_logical_standard_is_the_large_lambda_limit_of_the_small_delta_posterior(seed):
    """Prop 1 (corrected): with r_t = 1 - δ^{w_t}, w_t > Σ_{s>t} n_s w_s and prior-drawn errors, the posterior concentrates
    on the lexicographic set L as δ→0, and S*_λ → cover(L) for large λ. At fixed δ, λ→∞ gives the root instead."""
    rng = np.random.default_rng(seed)
    h = block_hierarchy(20, [5, 10])
    q = with_floor(rng.uniform(1, 3, 20))
    sc = Scorer(h, q)
    n1, n2 = int(rng.integers(1, 4)), int(rng.integers(1, 3))
    delta, w2 = 1e-5, 1
    w1 = n2 * w2 + 1
    rel = {1: 1 - delta ** w1, 2: 1 - delta ** w2}
    claims = [(str(p), int(rng.integers(0, {"leaf": 20, "b5": 4, "b10": 2}[str(p)])))
              for p in rng.choice(["leaf", "b5", "b10"], n1 + n2)]
    tiers = [1] * n1 + [2] * n2
    it = _claims_item(h, q, claims, tiers, rel)
    L = lex_set(h.n, [(it.claim_mask(i), t) for i, t in enumerate(tiers)])
    post = exact_posterior(it)
    assert post[L].sum() > 1 - 1e-2
    P = node_mass(h, post)
    assert ideal(P, sc.I, 100.0) == h.cover(L) == logical_standard(it, "lex")
    # non-commuting limits: at the same fixed δ, λ→∞ gives the root (λ must beat I / (1 − P), hence 1e60)
    assert ideal(P, sc.I, 1e60, out=node_out_mass(h, post)) == h.root
