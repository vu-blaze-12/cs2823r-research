"""Generative model of conflicting sources and the exact posterior over leaves.

A source reports one cell of a partition of the leaves (a hierarchy level such as 'year', or an off-grid partition
such as 'month_of_year'). Kinds:
  indep      reliable w.p. r -> reports the cell containing a*; otherwise draws from the error model
             E(C | a) = nu * near-miss(C | cell(a)) + (1 - nu) * Q(C), near-miss uniform over the cells within w of cell(a).
  copier     repeats the claim of `parent` w.p. c, otherwise behaves as an indep source (r, nu, w).
  correction says whether `target` (an indep source) was unreliable; the verdict is truthful w.p. r.
  namesake   a reliable report about a different entity drawn from q (irrelevant: constant likelihood).
Sources must reference only earlier sources (parent/target index < own index).
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field, replace

import numpy as np

from .hierarchy import Hierarchy


@dataclass(frozen=True)
class Source:
    kind: str = "indep"
    r: float = 0.8
    part: str = "year"
    nu: float = 0.5
    w: int = 1
    parent: int | None = None
    c: float = 1.0
    target: int | None = None
    tier: int = 1
    date: int = 0


@dataclass
class Spec:
    h: Hierarchy
    q: np.ndarray
    sources: list[Source]

    def qcell(self, part: str) -> np.ndarray:
        cells = self.h.partitions[part]
        return np.bincount(cells, weights=self.q, minlength=cells.max() + 1)


@dataclass
class Item:
    spec: Spec
    claims: list[int | None]            # claimed cell per source (None for corrections)
    verdicts: list[bool | None]         # correction: True = "target was unreliable"
    a_star: int | None = None
    latent: dict = field(default_factory=dict)

    def claim_mask(self, i: int) -> np.ndarray:
        return self.spec.h.partitions[self.spec.sources[i].part] == self.claims[i]

    def with_spec(self, **changes) -> "Item":
        return replace(self, spec=replace(self.spec, **changes))


# ---------- error model ----------

def _nvalid(ncells: int, w: int) -> np.ndarray:
    c = np.arange(ncells)
    return np.minimum(w, c) + np.minimum(w, ncells - 1 - c)


def err_given_cell(qc: np.ndarray, C: int, nu: float, w: int) -> np.ndarray:
    """E(C | true cell = c) for every cell c."""
    nc = len(qc)
    c = np.arange(nc)
    nv = _nvalid(nc, w)
    near = ((np.abs(c - C) <= w) & (c != C)) / np.maximum(nv, 1)
    return np.where(nv > 0, nu * near + (1 - nu) * qc[C], qc[C])


def _draw_err(qc, true_cell, nu, w, rng) -> int:
    nb = [true_cell + d for d in range(-w, w + 1) if d and 0 <= true_cell + d < len(qc)]
    if nb and rng.random() < nu:
        return int(rng.choice(nb))
    return int(rng.choice(len(qc), p=qc / qc.sum()))


# ---------- generation ----------

def generate(spec: Spec, rng: np.random.Generator) -> Item:
    h, q = spec.h, spec.q
    a = int(rng.choice(h.n, p=q / q.sum()))
    claims, verdicts, Z, K = [], [], {}, {}
    for i, s in enumerate(spec.sources):
        claims.append(None); verdicts.append(None)
        if s.kind == "correction":
            assert s.target is not None and s.target < i and spec.sources[s.target].kind == "indep"
            truthful = rng.random() < s.r
            verdicts[i] = (not Z[s.target]) if truthful else Z[s.target]
            continue
        cells, qc = h.partitions[s.part], spec.qcell(s.part)
        if s.kind == "namesake":
            claims[i] = int(cells[rng.choice(h.n, p=q / q.sum())])
            continue
        if s.kind == "copier":
            assert s.parent is not None and s.parent < i and spec.sources[s.parent].part == s.part
            K[i] = rng.random() < s.c
            if K[i]:
                claims[i] = claims[s.parent]
                continue
        Z[i] = rng.random() < s.r
        claims[i] = int(cells[a]) if Z[i] else _draw_err(qc, int(cells[a]), s.nu, s.w, rng)
    return Item(spec, claims, verdicts, a, {"Z": Z, "K": K})


def permute_item(it: Item, perm) -> Item:
    """Reorder the documents (perm[new] = old), remapping parent/target references. The posterior is order-invariant."""
    inv = {int(old): new for new, old in enumerate(perm)}
    S = it.spec.sources
    src = [replace(S[o], parent=None if S[o].parent is None else inv[S[o].parent],
                   target=None if S[o].target is None else inv[S[o].target]) for o in perm]
    lat = {k: {inv[i]: v for i, v in d.items()} for k, d in it.latent.items()}
    return Item(replace(it.spec, sources=src), [it.claims[o] for o in perm], [it.verdicts[o] for o in perm], it.a_star, lat)


# ---------- exact posterior ----------

def _verdict_weights(item: Item, i: int) -> tuple[float, float]:
    """(P(verdicts | target reliable), P(verdicts | target unreliable)) for all corrections naming source i."""
    pr = pu = 1.0
    for k, s in enumerate(item.spec.sources):
        if s.kind == "correction" and s.target == i:
            says_unrel = item.verdicts[k]
            pr *= (1 - s.r) if says_unrel else s.r
            pu *= s.r if says_unrel else (1 - s.r)
    return pr, pu


def source_factor(item: Item, i: int) -> np.ndarray | None:
    """Likelihood of source i's observation as a function of the leaf (None if constant)."""
    s, spec = item.spec.sources[i], item.spec
    if s.kind in ("correction", "namesake"):
        return None
    cells, qc = spec.h.partitions[s.part], spec.qcell(s.part)
    C = item.claims[i]
    pr, pu = _verdict_weights(item, i) if s.kind == "indep" else (1.0, 1.0)
    cell_lik = s.r * (np.arange(len(qc)) == C) * pr + (1 - s.r) * err_given_cell(qc, C, s.nu, s.w) * pu
    if s.kind == "copier":
        cell_lik = s.c * float(item.claims[s.parent] == C) + (1 - s.c) * cell_lik
    return cell_lik[cells]


def exact_posterior(item: Item) -> np.ndarray:
    post = np.array(item.spec.q, float)
    for i in range(len(item.spec.sources)):
        f = source_factor(item, i)
        if f is not None:
            post = post * f
    return post / post.sum()


def brute_posterior(item: Item) -> np.ndarray:
    """Independent check: sum over all latent reliability (Z) and copy (K) indicators, leaf by leaf. Small Ω only."""
    spec, h = item.spec, item.spec.h
    S = spec.sources
    latent = [("Z", i) for i, s in enumerate(S) if s.kind in ("indep", "copier")] + [("K", i) for i, s in enumerate(S) if s.kind == "copier"]

    def p_err(i, true_cell):
        s, qc, C = S[i], spec.qcell(S[i].part), item.claims[i]
        nb = [true_cell + d for d in range(-s.w, s.w + 1) if d and 0 <= true_cell + d < len(qc)]
        if not nb:
            return qc[C]
        return s.nu * (C in nb) / len(nb) + (1 - s.nu) * qc[C]

    post = np.zeros(h.n)
    for a in range(h.n):
        total = 0.0
        for bits in itertools.product([0, 1], repeat=len(latent)):
            val = dict(zip(latent, bits))
            p = 1.0
            for (kind, i), b in val.items():
                prob = S[i].r if kind == "Z" else S[i].c
                p *= prob if b else 1 - prob
            for i, s in enumerate(S):
                if s.kind == "correction":
                    truthful = item.verdicts[i] == (not val[("Z", s.target)])
                    p *= s.r if truthful else 1 - s.r
                    continue
                if s.kind == "namesake":
                    p *= spec.qcell(s.part)[item.claims[i]]
                    continue
                if s.kind == "copier" and val[("K", i)]:
                    p *= float(item.claims[i] == item.claims[s.parent])
                    continue
                true_cell = int(h.partitions[s.part][a])
                p *= float(item.claims[i] == true_cell) if val[("Z", i)] else p_err(i, true_cell)
            total += p
        post[a] = spec.q[a] * total
    return post / post.sum()
