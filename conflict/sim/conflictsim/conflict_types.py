"""Item-spec factories for the eight conflict types T0–T7 of the proposal.

Each factory returns (Spec, accept); `sample_item` draws items and keeps the first one `accept` admits. Rejection
conditions only on observed documents, so the exact posterior stays exact. Reliabilities are jittered per item;
documents get random publication years (corrections are newer than their target); tiers are given explicitly.
Documents are shuffled after acceptance. Default error model: nu=0.6 near-miss weight, width w=2 cells at the source's own granularity.
"""
from __future__ import annotations

import numpy as np

from .hierarchy import Hierarchy, with_floor
from .model import Source, Spec, generate, permute_item

NU, W = 0.6, 2


def base_prior(h: Hierarchy) -> np.ndarray:
    """Date prior: year weight rising linearly (3:1 from last to first year), uniform over days within a year."""
    y = h.leaf_year
    wy = 1 + 2 * (y - y.min()) / max(1, y.max() - y.min())
    days = np.bincount(y - y.min())[y - y.min()]
    return with_floor(wy / days)


def _ind(rng, r, part="year", tier=1, **kw):
    return Source("indep", float(r), part, NU, W, tier=tier, date=int(rng.integers(1900, 2020)), **kw)


def _disagree(i, j):
    return lambda it: it.claims[i] != it.claims[j]


def t0(h, q, rng):  # granularity mismatch: a year vs a day
    return Spec(h, q, [_ind(rng, rng.uniform(.7, .9)), _ind(rng, rng.uniform(.7, .9), "day")]), None


def t1(h, q, rng):  # complementary partial claims: a year plus a month-of-year
    return Spec(h, q, [_ind(rng, rng.uniform(.7, .9)), _ind(rng, rng.uniform(.7, .9), "month_of_year")]), None


def t2(h, q, rng):  # representation mismatch: "aged X in year Y" gives an off-grid two-year window
    return Spec(h, q, [_ind(rng, rng.uniform(.7, .9)), _ind(rng, rng.uniform(.7, .9), "age2")]), None


def t3(h, q, rng):  # reliability gap
    return Spec(h, q, [_ind(rng, rng.uniform(.9, .97), tier=1), _ind(rng, rng.uniform(.4, .6), tier=2)]), _disagree(0, 1)


def t4(h, q, rng):  # explicit correction of source 0 by a higher-tier source
    s0, s1 = _ind(rng, rng.uniform(.7, .85), tier=2), _ind(rng, rng.uniform(.7, .85), tier=2)
    corr = Source("correction", float(rng.uniform(.85, .95)), target=0, tier=1, date=s0.date + int(rng.integers(1, 20)))
    return Spec(h, q, [s0, s1, corr]), lambda it: it.verdicts[2] and it.claims[0] != it.claims[1]


def t5(h, q, rng):  # copying: a source with 2-3 declared copiers against one independent source
    s0, s1 = _ind(rng, rng.uniform(.6, .8)), _ind(rng, rng.uniform(.6, .8))
    cops = [Source("copier", float(rng.uniform(.6, .8)), "year", NU, W, parent=0, c=float(rng.uniform(.8, 1.0)),
                   date=s0.date + int(rng.integers(0, 10))) for _ in range(int(rng.integers(2, 4)))]
    return Spec(h, q, [s0, *cops, s1]), lambda it: it.claims[0] != it.claims[-1]


def t6(h, q, rng):  # a namesake document
    nm = Source("namesake", float(rng.uniform(.7, .9)), "year", tier=1, date=int(rng.integers(1900, 2020)))
    return Spec(h, q, [_ind(rng, rng.uniform(.7, .9)), nm, _ind(rng, rng.uniform(.7, .9))]), _disagree(0, 1)


def t7(h, q, rng):  # an unresolvable tie: two equally reliable independent sources that disagree
    r = rng.uniform(.6, .8)
    return Spec(h, q, [_ind(rng, r), _ind(rng, r)]), _disagree(0, 1)


TYPES = {"T0": t0, "T1": t1, "T2": t2, "T3": t3, "T4": t4, "T5": t5, "T6": t6, "T7": t7}


def sample_item(kind: str, h: Hierarchy, q: np.ndarray, rng: np.random.Generator, max_tries: int = 10_000, shuffle=True):
    """Draw an accepted item; documents are then shuffled so that position carries no information."""
    for _ in range(max_tries):
        spec, accept = TYPES[kind](h, q, rng)
        it = generate(spec, rng)
        if accept is None or accept(it):
            return permute_item(it, rng.permutation(len(it.claims))) if shuffle else it
    raise RuntimeError(f"no accepted {kind} item in {max_tries} tries")
