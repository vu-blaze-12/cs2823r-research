"""Heuristic answer rules. Each maps (item, true posterior, scorer, λ) to a node.

The five surface heuristics read every claim-bearing document, including namesakes and declared copies, and ignore
corrections: they model a reader that does not use provenance metadata. Ties go to the earliest document.
The last two use the probabilistic model: the posterior-argmax leaf (always commits to one leaf), and a
'count-weighted' reader that runs the exact model with equal reliabilities, copies treated as independent sources,
and corrections ignored (it counts sources instead of weighing them).
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace

import numpy as np

from .decide import ideal
from .hierarchy import node_mass
from .model import Item, exact_posterior


def _docs(item: Item):
    return [i for i, s in enumerate(item.spec.sources) if s.kind != "correction"]


def _cover(item, i):
    return item.spec.h.cover(item.claim_mask(i))


def _plurality(item, idx):
    key = lambda i: (item.spec.sources[i].part, item.claims[i])
    counts = Counter(key(i) for i in idx)
    best = max(counts.values())
    return next(i for i in idx if counts[key(i)] == best)


def majority_vote(item, post, scorer, lam):
    return _cover(item, _plurality(item, _docs(item)))


def newest_wins(item, post, scorer, lam):
    idx = _docs(item)
    return _cover(item, max(idx, key=lambda i: (item.spec.sources[i].date, -i)))


def top_tier_wins(item, post, scorer, lam):
    idx = _docs(item)
    top = min(item.spec.sources[i].tier for i in idx)
    return _cover(item, _plurality(item, [i for i in idx if item.spec.sources[i].tier == top]))


def most_specific_wins(item, post, scorer, lam):
    q = item.spec.q
    return _cover(item, min(_docs(item), key=lambda i: (q[item.claim_mask(i)].sum(), i)))


def intersect_then_cover(item, post, scorer, lam):
    masks = [item.claim_mask(i) for i in _docs(item)]
    inter = np.logical_and.reduce(masks)
    return item.spec.h.cover(inter if inter.any() else np.logical_or.reduce(masks))


def posterior_argmax_leaf(item, post, scorer, lam):
    return int(item.spec.h.leaf_node[int(np.argmax(post))])


def count_weighted(item, post, scorer, lam):
    S = item.spec.sources
    keep = [i for i, s in enumerate(S) if s.kind in ("indep", "copier")]
    rbar = float(np.mean([S[i].r for i in keep]))
    new = [replace(S[i], kind="indep", r=rbar, parent=None) for i in keep]
    alt = Item(replace(item.spec, sources=new), [item.claims[i] for i in keep], [None] * len(keep))
    P = node_mass(item.spec.h, exact_posterior(alt))
    return ideal(P, scorer.I, lam)


BASELINES = {
    "majority": majority_vote,
    "newest": newest_wins,
    "top_tier": top_tier_wins,
    "most_specific": most_specific_wins,
    "intersect_cover": intersect_then_cover,
    "argmax_leaf": posterior_argmax_leaf,
    "count_weighted": count_weighted,
}
