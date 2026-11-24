"""Shared helpers for the independent audit of Section 3.

Two toolkits:
  * Small abstract hierarchies with exact Fraction posteriors (Tiny*).
  * The real date hierarchy 1600-01-01 .. 2010-12-31 (numpy), with levels
    day, month, year, decade, century, root, and uniform reference prior q.
"""
from fractions import Fraction as F
import math
import datetime as dt
import numpy as np

# ---------------------------------------------------------------- tiny world
class Tiny:
    """Laminar family over a finite leaf set, with reference prior q."""

    def __init__(self, leaves, nodes, q=None):
        self.leaves = list(leaves)
        self.nodes = [frozenset(n) for n in nodes]
        root = frozenset(self.leaves)
        if root not in self.nodes:
            self.nodes.append(root)
        for a in self.leaves:
            if frozenset([a]) not in self.nodes:
                self.nodes.append(frozenset([a]))
        self.root = root
        if q is None:
            q = {a: F(1, len(self.leaves)) for a in self.leaves}
        self.q = q
        self.H = -sum(float(p) * math.log2(float(p)) for p in q.values())
        self.check_laminar()

    def check_laminar(self):
        for A in self.nodes:
            for B in self.nodes:
                assert A <= B or B <= A or not (A & B), (A, B)

    def Q(self, S):
        return sum((self.q[a] for a in S), F(0))

    def I(self, S):
        return -math.log2(float(self.Q(S))) / self.H

    def cover(self, A):
        cands = [N for N in self.nodes if set(A) <= N]
        m = min(len(N) for N in cands)
        return [N for N in cands if len(N) == m]


def normalize(w):
    Z = sum(w.values())
    return {a: v / Z for a, v in w.items()}


def P_node(post, S):
    return sum((post[a] for a in S), F(0))


def ES(world, post, S, lam):
    return float(P_node(post, S)) * (world.I(S) + lam) - lam


def ideal_set(world, post, lam, tol=1e-12):
    """All maximizers of expected score (argmax set)."""
    vals = [(ES(world, post, N, lam), N) for N in world.nodes]
    best = max(v for v, _ in vals)
    return best, [N for v, N in vals if v >= best - tol]


def fmt(S, world=None):
    if world is not None and S == world.root:
        return "ROOT"
    return "{" + ",".join(sorted(map(str, S))) + "}"


# ---------------------------------------------------------------- dates
class Dates:
    LEVELS = ["day", "month", "year", "decade", "century", "root"]

    def __init__(self, y0=1600, y1=2010):
        d0 = dt.date(y0, 1, 1).toordinal()
        d1 = dt.date(y1, 12, 31).toordinal()
        self.ord = np.arange(d0, d1 + 1)
        ds = [dt.date.fromordinal(int(o)) for o in self.ord]
        self.year = np.array([d.year for d in ds])
        self.month_ = np.array([d.month for d in ds])
        self.n = len(self.ord)
        self.ids = {
            "day": np.arange(self.n),
            "month": (self.year - y0) * 12 + self.month_ - 1,
            "year": self.year,
            "decade": self.year // 10,
            "century": self.year // 100,
            "root": np.zeros(self.n, dtype=int),
        }
        self.q = np.full(self.n, 1.0 / self.n)
        self.Hq = float(-(self.q * np.log2(self.q)).sum())
        # Q of every node per level
        self.Qlev = {L: self._agg(L, self.q) for L in self.LEVELS}

    def _agg(self, L, p):
        ids = self.ids[L]
        out = {}
        uniq, inv = np.unique(ids, return_inverse=True)
        s = np.bincount(inv, weights=p)
        return dict(zip(uniq.tolist(), s.tolist()))

    def I(self, L, nid):
        Q = self.Qlev[L][nid]
        return 0.0 if L == "root" else -math.log2(Q) / self.Hq

    def mask(self, L, nid):
        return self.ids[L] == nid

    def year_mask(self, y):
        return self.year == y

    def ES_all(self, post, lam, levels=None):
        """Return list of (ES, level, id, P) for every node."""
        out = []
        for L in (levels or self.LEVELS):
            P = self._agg(L, post)
            for nid, p in P.items():
                out.append((p * (self.I(L, nid) + lam) - lam, L, nid, p))
        return out

    def ideal(self, post, lam, levels=None, tol=1e-12):
        vals = self.ES_all(post, lam, levels)
        best = max(v[0] for v in vals)
        return best, [v for v in vals if v[0] >= best - tol]


def year_claim_factor(D, y, r, alpha=0.5):
    """Likelihood factor over days for an independent year-level source claiming year y.
    Error model: w.p. alpha a near miss (adjacent year, 1/2 each), else a leaf
    drawn from q, reported at year level."""
    yr = D.year
    Qy = D.Qlev["year"][y]
    E = alpha * 0.5 * (np.abs(yr - y) == 1) + (1 - alpha) * Qy
    return r * (yr == y) + (1 - r) * E
