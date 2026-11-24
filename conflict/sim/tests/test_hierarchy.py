import itertools

import numpy as np
from hypothesis import given, settings, strategies as st

from conflictsim import Scorer, block_hierarchy, date_hierarchy, log_bin_hierarchy, node_mass


def _laminar(h):
    for i, j in itertools.combinations(range(len(h.lo)), 2):
        a, b = (h.lo[i], h.hi[i]), (h.lo[j], h.hi[j])
        nested = (a[0] <= b[0] and b[1] <= a[1]) or (b[0] <= a[0] and a[1] <= b[1])
        disjoint = a[1] <= b[0] or b[1] <= a[0]
        assert (nested or disjoint) and a != b


def test_block_and_year_hierarchies_are_laminar_with_valid_parents():
    for h in (block_hierarchy(12, [3, 6]), date_hierarchy(1795, 1812, "year"), log_bin_hierarchy(0, 2, 8, (4, 1))):
        _laminar(h)
        for v in range(len(h.lo)):
            p = h.parent[v]
            if p >= 0:
                assert h.contains(p, v) and h.size(p) > h.size(v)
        assert h.size(h.root) == h.n


def test_date_hierarchy_counts_and_labels():
    h = date_hierarchy(1800, 1999, "day")
    assert h.n == 73048
    assert sorted(set(h.level.tolist())) == list(range(6))
    lab = {h.labels[v] for v in h.ancestors(int(h.leaf_node[0]))}
    assert lab == {"1800-01-01", "1800-01", "1800", "1800s", "1800-1899", "*"}


@settings(max_examples=50, deadline=None)
@given(st.lists(st.integers(0, 11), min_size=1, max_size=5))
def test_cover_is_smallest_containing_node(leaves):
    h = block_hierarchy(12, [3, 6])
    c = h.cover(np.array(leaves))
    containing = [v for v in range(len(h.lo)) if h.lo[v] <= min(leaves) and max(leaves) < h.hi[v]]
    assert h.size(c) == min(h.size(v) for v in containing)


def test_informativeness_is_zero_at_root_and_monotone():
    h = block_hierarchy(12, [3, 6])
    q = np.random.default_rng(1).dirichlet(np.ones(12))
    sc = Scorer(h, q)
    assert sc.I[h.root] == 0
    for v in range(len(h.lo)):
        if h.parent[v] >= 0:
            assert sc.I[h.parent[v]] < sc.I[v]
    assert np.isclose(node_mass(h, q)[h.root], 1)
