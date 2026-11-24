"""The counterexamples of theory/checks/counterexamples.py, reproduced with the package."""
import numpy as np

from conflictsim import (Item, Scorer, Source, Spec, block_hierarchy, date_hierarchy, ideal, min_level_mask, node_mass,
                         source_factor)

H = date_hierarchy(1600, 2009, "year")
Q = np.ones(H.n) / H.n
SC = Scorer(H, Q)


def post_of(d):
    p = np.zeros(H.n)
    for y, v in d.items():
        p[y - 1600] = v
    return p / p.sum()


def lab(v):
    return H.labels[v]


def test_ideal_reasoner_is_level_incoherent_and_lambda_path_is_not_nested():
    post = post_of({1957: .4, **{y: .06 for y in range(1960, 1970)}})
    P, dec = node_mass(H, post), min_level_mask(H, "decade")
    assert lab(ideal(P, SC.I, 0)) == "1957"
    assert lab(ideal(P, SC.I, 0, dec)) == "1960s"         # "which decade?" is not the decade of "when?"
    assert lab(ideal(P, SC.I, .2)) == "1960s"            # raising λ jumps to a node disjoint from 1957
    assert lab(ideal(P, SC.I, .5)) == "1900-1999"


def test_anti_corroboration_under_near_miss_errors():
    post = post_of({1959: .25, 1960: .6, 1961: .15})
    assert lab(ideal(node_mass(H, post), SC.I, 0)) == "1960"
    it = Item(Spec(H, Q, [Source("indep", .05, "year", .9, 1)]), [1960 - 1600], [None])
    post2 = post * source_factor(it, 0)
    post2 /= post2.sum()
    assert lab(ideal(node_mass(H, post2), SC.I, 0)) == "1959"   # disjoint from the corroborated claim


def test_declared_copy_likelihood_ratio():
    h = block_hierarchy(100, [10])
    q = np.ones(100) / 100                                      # prior-drawn errors: E(C|a) = Q(C) = 0.01
    for c, want in ((1.0, 1.0), (0.8, 1.175), (0.5, 1.698)):
        it = Item(Spec(h, q, [Source("indep", .7, "leaf", 0.0, 1), Source("copier", .7, "leaf", 0.0, 1, parent=0, c=c)]),
                  [5, 5], [None, None])
        f = source_factor(it, 1)
        assert abs(f[5] / f[6] - want) < 1e-3
