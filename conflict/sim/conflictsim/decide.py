"""Scores, the ideal response S*_λ, regret, the four-way relation, and the logical standard N_L."""
from __future__ import annotations

import itertools

import numpy as np

from .hierarchy import Hierarchy, node_mass, node_out_mass
from .model import Item


class Scorer:
    """Informativeness of every node under a fixed reference prior q (I depends only on the response)."""

    def __init__(self, h: Hierarchy, q_ref: np.ndarray, normalized: bool = True):
        self.h = h
        Q = node_mass(h, np.asarray(q_ref, float) / np.sum(q_ref))
        self.bits = -np.log2(np.clip(Q, 1e-300, 1.0))
        self.bits[h.root] = 0.0
        q = np.asarray(q_ref, float) / np.sum(q_ref)
        self.H = float(-(q * np.log2(q)).sum())
        self.I = self.bits / self.H if normalized else self.bits


def es(P: np.ndarray, I: np.ndarray, lam: float, out: np.ndarray | None = None) -> np.ndarray:
    """Expected score under the posterior: P(S|D)(I(S)+λ) − λ = P·I − (1−P)·λ.
    Pass out = node_out_mass(h, post) to evaluate (1−P) without cancellation (matters only for huge λ)."""
    return P * I - (1 - P if out is None else out) * lam


def ideal(P: np.ndarray, I: np.ndarray, lam: float, allowed: np.ndarray | None = None, tol: float = 1e-12,
          out: np.ndarray | None = None) -> int:
    """argmax of ES over (allowed) nodes; ties go to the coarser node (smaller I), then the lower id."""
    v = es(P, I, lam, out)
    if allowed is not None:
        v = np.where(allowed, v, -np.inf)
    cand = np.flatnonzero(v >= v.max() - tol)
    return int(cand[np.argmin(I[cand])])


def regret(P, I, lam, S, allowed=None) -> float:
    S0 = ideal(P, I, lam, allowed)
    return float(es(P[[S0]], I[[S0]], lam)[0] - es(P[[S]], I[[S]], lam)[0])


def relation(h: Hierarchy, S: int, T: int) -> str:
    """How response S relates to the ideal node T in a laminar family."""
    if S == T:
        return "ideal"
    if h.contains(T, S):
        return "overclaim"
    if h.contains(S, T):
        return "underclaim"
    return "misresolution"


def min_level_mask(h: Hierarchy, level_name: str) -> np.ndarray:
    return h.level >= h.level_index(level_name)


def ideal_path(P, I, lams):
    return [ideal(P, I, l) for l in lams]


# ---------- logical standard ----------

def logical_claims(item: Item) -> list[tuple[np.ndarray, int]]:
    """Step 1: drop irrelevant docs, collapse declared copies (a copier repeating its parent), drop claims that a
    source of equal or higher tier (tier number <=) says were unreliable. Returns (leaf mask, tier) per kept claim."""
    S = item.spec.sources
    dropped = {s.target for k, s in enumerate(S)
               if s.kind == "correction" and item.verdicts[k] and s.tier <= S[s.target].tier}
    out = []
    for i, s in enumerate(S):
        if s.kind in ("correction", "namesake") or i in dropped:
            continue
        if s.kind == "copier" and item.claims[i] == item.claims[s.parent]:
            continue
        out.append((item.claim_mask(i), s.tier))
    return out


def _by_tier(claims):
    tiers = sorted({t for _, t in claims})
    return [[m for m, t in claims if t == tt] for tt in tiers]


def lex_set(n: int, claims) -> np.ndarray:
    """Leaves that lexicographically minimise (v_1(a), v_2(a), ...), v_t = number of violated tier-t claims."""
    cand = np.ones(n, bool)
    for tier in _by_tier(claims):
        v = sum((~m).astype(int) for m in tier) if tier else np.zeros(n, int)
        cand &= v == v[cand].min()
    return cand


def greedy_set(n: int, claims) -> np.ndarray:
    """The construction as literally written: tier by tier, for EACH kept branch, keep every maximum-cardinality subset
    of the tier's claims consistent with that branch; L = union over branches of the intersections."""
    tiers = _by_tier(claims)

    def rec(t, cur):
        if t == len(tiers):
            return cur
        ms = tiers[t]
        for k in range(len(ms), -1, -1):
            subs = [cur & np.logical_and.reduce([ms[j] for j in s]) if s else cur for s in itertools.combinations(range(len(ms)), k)]
            subs = [x for x in subs if x.any()]
            if subs:
                break
        out = np.zeros(n, bool)
        for x in subs:
            out |= rec(t + 1, x)
        return out

    return rec(0, np.ones(n, bool))


def logical_standard(item: Item, version: str = "lex") -> int:
    claims = logical_claims(item)
    n = item.spec.h.n
    L = lex_set(n, claims) if version == "lex" else greedy_set(n, claims)
    return item.spec.h.cover(L)
