from collections import defaultdict
from dataclasses import replace

import numpy as np
from hypothesis import given, settings, strategies as st

from conflictsim import (Item, Scorer, Source, Spec, block_hierarchy, brute_posterior, es, exact_posterior, generate,
                         ideal, node_mass, permute_item, with_floor)
from helpers import random_item


@settings(max_examples=150, deadline=None)
@given(st.integers(0, 10**9))
def test_exact_posterior_matches_brute_force(seed):
    it = random_item(seed)
    assert np.allclose(exact_posterior(it), brute_posterior(it), atol=1e-12)


def test_generator_and_posterior_agree_by_monte_carlo():
    """Group simulated items by their documents: the empirical law of a* given D matches P(a|D), and the mean true
    score of the ideal answer matches its expected score ES (E[TS|D] = ES)."""
    h = block_hierarchy(6, [2])
    q = with_floor(np.array([.3, .1, .2, .15, .15, .1]))
    spec = Spec(h, q, [Source("indep", .6, "leaf", .5, 1), Source("indep", .5, "leaf", .5, 1)])
    sc, rng, lam = Scorer(h, q), np.random.default_rng(0), 1.0
    groups = defaultdict(list)
    for _ in range(60_000):
        it = generate(spec, rng)
        groups[tuple(it.claims)].append(it.a_star)
    checked = 0
    for claims, stars in groups.items():
        if len(stars) < 1500:
            continue
        post = exact_posterior(Item(spec, list(claims), [None, None]))
        n, emp = len(stars), np.bincount(stars, minlength=6) / len(stars)
        assert np.all(np.abs(emp - post) < 5 * np.sqrt(post * (1 - post) / n) + 1e-3)
        P = node_mass(h, post)
        S = ideal(P, sc.I, lam)
        ts = np.where(h.mask(S)[stars], sc.I[S], -lam)
        assert abs(ts.mean() - es(P[S], sc.I[S], lam)) < 5 * ts.std() / np.sqrt(n) + 1e-3
        checked += 1
    assert checked >= 5


@settings(max_examples=100, deadline=None)
@given(st.integers(0, 10**9))
def test_order_invariance(seed):
    it = random_item(seed)
    perm = list(np.random.default_rng(seed).permutation(len(it.claims)))
    shuffled = permute_item(it, perm)
    assert np.allclose(exact_posterior(it), exact_posterior(shuffled))
    assert np.allclose(exact_posterior(it), brute_posterior(shuffled), atol=1e-12)


@settings(max_examples=100, deadline=None)
@given(st.integers(0, 10**9), st.integers(0, 2))
def test_irrelevance_invariance(seed, cell):
    it = random_item(seed)
    extra = Item(replace(it.spec, sources=it.spec.sources + [Source("namesake", .9, "b3")]), it.claims + [cell], it.verdicts + [None])
    assert np.allclose(exact_posterior(it), exact_posterior(extra))


@settings(max_examples=100, deadline=None)
@given(st.integers(0, 10**9), st.floats(0.0, 0.98))
def test_copy_invariance_holds_iff_c_is_one(seed, c):
    it = random_item(seed, copiers=False)
    p0 = it.spec.sources[0]

    def add_copy(cc):
        cop = Source("copier", .7, p0.part, .5, 1, parent=0, c=cc)
        return Item(replace(it.spec, sources=it.spec.sources + [cop]), it.claims + [it.claims[0]], it.verdicts + [None])

    base = exact_posterior(it)
    assert np.allclose(base, exact_posterior(add_copy(1.0)))
    assert not np.allclose(base, exact_posterior(add_copy(c)), atol=1e-9)
