"""Synthetic science world: a hidden labelled digraph, derivation "papers", and an exact verifier.

A paper is a derivation   BOS Q A B SEP  A r1 X1 r2 X2 ... rk B  EOS
(query "A -> B ?", then a path of labelled edges).  A fact is   BOS F A r X EOS.
Edges are learned only from the corpus.  The verifier accepts any trace that starts at A,
uses only real edges, ends at B and has at most L_MAX steps.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass

import numpy as np

# ---------------------------------------------------------------- vocabulary
PAD, BOS, EOS, Q, F, SEP = range(6)
N_SPECIAL = 6
L_MAX = 12  # max steps the verifier / sampler allows


@dataclass
class WorldConfig:
    n: int = 200          # entities
    b: int = 3            # out-degree
    R: int = 6            # relation labels (each node uses b distinct ones)
    k_train: int = 4      # corpus contains derivations only for pairs at distance <= k_train
    p_train: float = 0.5  # fraction of eligible pairs that appear as corpus derivations
    k_test_max: int = 6
    n_test_per_k: int = 60
    seed: int = 0


class World:
    def __init__(self, cfg: WorldConfig):
        self.cfg = cfg
        rng = np.random.default_rng(cfg.seed)
        n, b, R = cfg.n, cfg.b, cfg.R
        self.succ = np.zeros((n, b), dtype=np.int64)   # target of the i-th out-edge
        self.rel = np.zeros((n, b), dtype=np.int64)    # relation label of the i-th out-edge
        for u in range(n):
            others = np.array([v for v in range(n) if v != u])
            self.succ[u] = rng.choice(others, b, replace=False)
            self.rel[u] = rng.choice(R, b, replace=False)
        # (u, r) -> v ; -1 if u has no r-edge
        self.edge = -np.ones((n, R), dtype=np.int64)
        for u in range(n):
            for i in range(b):
                self.edge[u, self.rel[u, i]] = self.succ[u, i]
        self.adj = np.zeros((n, n), dtype=np.int64)
        for u in range(n):
            self.adj[u, self.succ[u]] = 1
        self.dist = self._all_pairs_bfs()
        self.nsp = self._count_shortest_paths()   # nsp[x, B] = #shortest paths x -> B
        self._split(rng)

    # ------------------------------------------------------------ tokens
    @property
    def vocab_size(self) -> int:
        return N_SPECIAL + self.cfg.R + self.cfg.n

    def rtok(self, r):
        return N_SPECIAL + r

    def ntok(self, v):
        return N_SPECIAL + self.cfg.R + v

    def is_rtok(self, t):
        return N_SPECIAL <= t < N_SPECIAL + self.cfg.R

    def is_ntok(self, t):
        return t >= N_SPECIAL + self.cfg.R

    def tok2node(self, t):
        return t - N_SPECIAL - self.cfg.R

    def tok2rel(self, t):
        return t - N_SPECIAL

    # ------------------------------------------------------------ graph structure
    def _all_pairs_bfs(self):
        n = self.cfg.n
        D = -np.ones((n, n), dtype=np.int64)
        for s in range(n):
            D[s, s] = 0
            frontier = [s]
            d = 0
            while frontier:
                d += 1
                nxt = []
                for u in frontier:
                    for v in self.succ[u]:
                        if D[s, v] < 0:
                            D[s, v] = d
                            nxt.append(v)
                frontier = nxt
        return D

    def _count_shortest_paths(self):
        n = self.cfg.n
        D = self.dist
        nsp = np.zeros((n, n), dtype=np.float64)
        np.fill_diagonal(nsp, 1)
        maxd = D.max()
        for d in range(1, maxd + 1):
            xs, Bs = np.nonzero(D == d)
            for x, B in zip(xs, Bs):
                nsp[x, B] = sum(nsp[y, B] for y in self.succ[x] if D[y, B] == d - 1)
        return nsp

    def walk_counts(self, A, B, L=L_MAX):
        """#walks A->B of each length 1..L that hit B only at the end (valid traces ending at B)."""
        n = self.cfg.n
        # dynamic programme over walks that avoid B before the last step
        cur = np.zeros(n); cur[A] = 1
        out = []
        for _ in range(L):
            nxt = cur @ self.adj
            out.append(nxt[B])
            nxt[B] = 0
            cur = nxt
        return np.array(out)

    def sample_shortest_path(self, A, B, rng):
        """Uniform random shortest path as list of (rel, node) steps."""
        path, x = [], A
        while x != B:
            d = self.dist[x, B]
            cands = [(self.rel[x, i], y) for i, y in enumerate(self.succ[x]) if self.dist[y, B] == d - 1]
            w = np.array([self.nsp[y, B] for _, y in cands])
            r, y = cands[rng.choice(len(cands), p=w / w.sum())]
            path.append((int(r), int(y)))
            x = y
        return path

    # ------------------------------------------------------------ corpus split
    def _split(self, rng):
        cfg = self.cfg
        D = self.dist
        self.test_pairs = {}
        taken = set()
        for k in range(1, cfg.k_test_max + 1):
            xs, ys = np.nonzero(D == k)
            idx = rng.choice(len(xs), min(cfg.n_test_per_k, len(xs)), replace=False)
            self.test_pairs[k] = [(int(xs[i]), int(ys[i])) for i in idx]
            taken.update(self.test_pairs[k])
        xs, ys = np.nonzero((D >= 1) & (D <= cfg.k_train))
        elig = [(int(a), int(b)) for a, b in zip(xs, ys) if (a, b) not in taken]
        keep = rng.random(len(elig)) < cfg.p_train
        self.train_pairs = [p for p, m in zip(elig, keep) if m]

    # ------------------------------------------------------------ sequences
    def query_tokens(self, A, B):
        return [BOS, Q, self.ntok(A), self.ntok(B), SEP, self.ntok(A)]

    def derivation_tokens(self, A, B, path):
        toks = self.query_tokens(A, B)
        for r, y in path:
            toks += [self.rtok(r), self.ntok(y)]
        return toks + [EOS]

    def fact_tokens(self, u, i):
        return [BOS, F, self.ntok(u), self.rtok(self.rel[u, i]), self.ntok(self.succ[u, i]), EOS]

    # ------------------------------------------------------------ verifier
    def verify(self, A, B, trace_tokens):
        """trace_tokens: generated tokens after the query prefix (which already ends in A).
        Returns (success, n_steps, status) with status in {ok, invalid_edge, malformed, wrong_end, too_long}."""
        x, steps, i = A, 0, 0
        while i < len(trace_tokens):
            t = trace_tokens[i]
            if t == EOS:
                return (x == B and steps > 0), steps, ("ok" if x == B else "wrong_end")
            if i + 1 >= len(trace_tokens) or not self.is_rtok(t) or not self.is_ntok(trace_tokens[i + 1]):
                return False, steps, "malformed"
            r, y = self.tok2rel(t), self.tok2node(trace_tokens[i + 1])
            if self.edge[x, r] != y:
                return False, steps, "invalid_edge"
            x, steps, i = y, steps + 1, i + 2
            if steps > L_MAX:
                return False, steps, "too_long"
        return False, steps, "too_long"

    def observed_distance(self):
        """obsd[x, B] = distance of x to B if x lies on a shortest path of some corpus derivation ending at
        B (as source or intermediate node), else -1.  This is all a learner could have memorised about
        "x leads to B" from the corpus (cf. ALPINE, Wang et al. 2024)."""
        D, n = self.dist, self.cfg.n
        obsd = -np.ones((n, n), dtype=np.int64)
        for A, B in self.train_pairs:
            on = (D[A] >= 0) & (D[:, B] >= 0) & (D[A] + D[:, B] == D[A, B])
            obsd[on, B] = D[on, B]
        return obsd

    def memorised_walker(self, A, B, obsd, L=L_MAX):
        """Exact success probabilities of the 'memorised reachability' walker: at x, move uniformly to a
        neighbour with the smallest observed distance to B (B itself counts as 0); if no neighbour is
        observed, move uniformly at random.  Returns (P[reach B within L steps], P[reach B in exactly
        d(A,B) steps])."""
        n = self.cfg.n
        p = np.zeros(n); p[A] = 1.0
        hit_any, hit_short = 0.0, 0.0
        for step in range(1, L + 1):
            q = np.zeros(n)
            for x in np.nonzero(p)[0]:
                ys = self.succ[x]
                od = np.array([0 if y == B else (obsd[y, B] if obsd[y, B] >= 0 else 10 ** 6) for y in ys])
                cand = ys[od == od.min()] if od.min() < 10 ** 6 else ys
                for y in cand:
                    q[y] += p[x] / len(cand)
            hit_any += q[B]
            if step == self.dist[A, B]:
                hit_short = q[B]
            q[B] = 0
            p = q
        return hit_any, hit_short

    def summary(self):
        D = self.dist
        return {
            "config": asdict(self.cfg),
            "vocab_size": self.vocab_size,
            "n_edges": int(self.adj.sum()),
            "n_train_pairs": len(self.train_pairs),
            "train_pairs_by_k": {k: int(sum(1 for a, b in self.train_pairs if D[a, b] == k))
                                 for k in range(1, self.cfg.k_train + 1)},
            "pairs_by_k": {int(k): int((D == k).sum()) for k in range(1, D.max() + 1)},
            "unreachable_pairs": int((D < 0).sum()),
            "test_unique_sp_by_k": {k: int(sum(1 for a, b in v if self.nsp[a, b] == 1))
                                    for k, v in self.test_pairs.items()},
        }


class CorpusSampler:
    """Streams training sequences: facts (all edges) + derivations of training pairs with a
    fresh uniformly random shortest path each time."""

    def __init__(self, world: World, fact_frac=0.25, seed=0):
        self.w = world
        self.fact_frac = fact_frac
        self.rng = np.random.default_rng(seed)
        self.maxlen = 7 + 2 * world.cfg.k_train

    def batch(self, bs):
        w, rng = self.w, self.rng
        X = np.full((bs, self.maxlen), PAD, dtype=np.int64)
        M = np.zeros((bs, self.maxlen), dtype=np.float32)  # loss mask on *target* positions
        for j in range(bs):
            if rng.random() < self.fact_frac:
                u = rng.integers(w.cfg.n); i = rng.integers(w.cfg.b)
                toks = w.fact_tokens(u, i)
                lo = 3  # predict r, X, EOS
            else:
                A, B = w.train_pairs[rng.integers(len(w.train_pairs))]
                toks = w.derivation_tokens(A, B, w.sample_shortest_path(A, B, rng))
                lo = 5  # predict A (trivial), steps and EOS
            X[j, :len(toks)] = toks
            M[j, lo:len(toks)] = 1
        return X, M


if __name__ == "__main__":
    w = World(WorldConfig())
    print(json.dumps(w.summary(), indent=1))
