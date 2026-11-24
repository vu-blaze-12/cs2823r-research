"""E2 macro world: discoveries that need a never-used primitive.  See DESIGN.md.

Trace format:  BOS Q A B SEP [DEF m rx ry] A (r|m) node ... EOS     (at most K steps)
A concept is a composition c = (rx, ry); "m Y" from X is valid iff edge(edge(X,rx),ry) = Y.
Concepts are split into C_known (used by the corpus process P_*) and C_new (never used).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from world import BOS, EOS, N_SPECIAL, PAD, Q, SEP, World, WorldConfig

N_MACRO_SYM = 4


@dataclass
class MacroConfig(WorldConfig):
    K: int = 4              # step budget
    n_known: int = 12       # |C_known| of the 36 compositions
    explicit_mid: bool = False  # v2: a macro step is written "m Z Y" (intermediate node explicit)
    full_explicit: bool = False  # v3: a macro step is written "m r_x Z r_y Y" (relations copied from the DEF)
    d_corpus_max: int = 8   # base distance range of corpus macro papers
    n_test_per_type: int = 80
    p_train: float = 0.5


class MacroWorld(World):
    def __init__(self, cfg: MacroConfig):
        self.mcfg = cfg
        super().__init__(WorldConfig(n=cfg.n, b=cfg.b, R=cfg.R, k_train=cfg.K, p_train=cfg.p_train,
                                     k_test_max=1, n_test_per_k=1, seed=cfg.seed))
        rng = np.random.default_rng(cfg.seed + 777)
        R, n = cfg.R, cfg.n
        self.concepts = [(x, y) for x in range(R) for y in range(R)]
        perm = rng.permutation(len(self.concepts))
        self.known = sorted(int(i) for i in perm[:cfg.n_known])
        self.new = sorted(int(i) for i in perm[cfg.n_known:])
        # c-edge table: cedge[c, x] = edge(edge(x, rx), ry) or -1
        self.cedge = -np.ones((len(self.concepts), n), dtype=np.int64)
        for c, (rx, ry) in enumerate(self.concepts):
            mid = self.edge[:, rx]
            ok = mid >= 0
            self.cedge[c, ok] = self.edge[mid[ok], ry]
        self.cdist = np.stack([self._bfs_aug(c) for c in range(len(self.concepts))])  # (C, n, n)
        self._classify_and_split(rng)

    # ------------------------------------------------------------ tokens
    @property
    def vocab_size(self):
        return N_SPECIAL + self.cfg.R + self.cfg.n + 1 + N_MACRO_SYM

    @property
    def DEF(self):
        return N_SPECIAL + self.cfg.R + self.cfg.n

    def mtok(self, i):
        return self.DEF + 1 + i

    # ------------------------------------------------------------ augmented graphs
    def _aug_succ(self, c, x):
        out = [(("r", int(self.rel[x, i])), int(y)) for i, y in enumerate(self.succ[x])]
        if c is not None and self.cedge[c, x] >= 0:
            out.append((("m", c), int(self.cedge[c, x])))
        return out

    def _bfs_aug(self, c):
        """All-pairs distances with base edges plus c-edges (BFS from every source)."""
        n = self.cfg.n
        nb = [list({y for _, y in self._aug_succ(c, x)}) for x in range(n)]
        D = -np.ones((n, n), dtype=np.int64)
        for s in range(n):
            D[s, s] = 0
            fr, d = [s], 0
            while fr:
                d += 1
                nx = []
                for u in fr:
                    for v in nb[u]:
                        if D[s, v] < 0:
                            D[s, v] = d
                            nx.append(v)
                fr = nx
        return D

    def aug_shortest_paths(self, c, A, B):
        """All shortest paths A->B in base+c graph as lists of (kind, label, node)."""
        D = self.cdist[c] if c is not None else self.dist
        out = []

        def rec(x, path):
            if x == B:
                out.append(list(path)); return
            for (kind, lab), y in self._aug_succ(c, x):
                if D[y, B] == D[x, B] - 1:
                    path.append((kind, lab, y)); rec(y, path); path.pop()
        rec(A, [])
        return out

    # ------------------------------------------------------------ items
    def _classify_and_split(self, rng):
        K, d = self.mcfg.K, self.dist
        known_d = np.where(self.cdist[self.known] < 0, 99, self.cdist[self.known]).min(0)
        new_d = np.where(self.cdist[self.new] < 0, 99, self.cdist[self.new])
        self.ptype = np.full(d.shape, "", dtype=object)
        base_ok = (d >= 1) & (d <= K)
        macro = (d > K) & (known_d <= K)
        gap = ((d > K) | (d < 0)) & (known_d > K) & (new_d.min(0) <= K)
        self.ptype[base_ok] = "base"; self.ptype[macro] = "macro"; self.ptype[gap] = "gap"
        np.fill_diagonal(self.ptype, "")
        self.mtest = {}
        taken = set()
        for t in ["base", "macro", "gap"]:
            xs, ys = np.nonzero(self.ptype == t)
            idx = rng.choice(len(xs), min(self.mcfg.n_test_per_type, len(xs)), replace=False)
            self.mtest[t] = [(int(xs[i]), int(ys[i])) for i in idx]
            taken.update(self.mtest[t])
        xs, ys = np.nonzero((self.ptype == "base") | ((self.ptype == "macro") & (d <= self.mcfg.d_corpus_max)))
        elig = [(int(a), int(b)) for a, b in zip(xs, ys) if (a, b) not in taken]
        keep = rng.random(len(elig)) < self.mcfg.p_train
        self.train_pairs = [p for p, m in zip(elig, keep) if m]

    def solving_set(self, A, B):
        return [c for c in self.new if 0 <= self.cdist[c, A, B] <= self.mcfg.K]

    def pstar_concepts(self, A, B):
        """Concepts P_* may define for (A,B): known concepts of minimal augmented distance.
        Returns [] (no DEF) when base distance <= K."""
        if 1 <= self.dist[A, B] <= self.mcfg.K:
            return []
        dk = np.array([self.cdist[c, A, B] if self.cdist[c, A, B] >= 0 else 99 for c in self.known])
        return [self.known[i] for i in np.nonzero(dk == dk.min())[0]] if dk.min() < 99 else []

    # ------------------------------------------------------------ P_* : the corpus process
    def pstar_support(self, A, B):
        """Exact support of P_*(.|A,B) as list of (prob, trace tokens after the 5-token query, incl. EOS).
        For gap queries P_* falls back to its best attempt with a known concept (over budget => fails)."""
        cs = self.pstar_concepts(A, B)
        out = []
        if not cs:
            if self.dist[A, B] < 0:
                return []
            paths = self.aug_shortest_paths(None, A, B)
            for p in paths:
                out.append((1 / len(paths), self._trace(A, None, None, p)))
            return out
        for c in cs:
            paths = self.aug_shortest_paths(c, A, B)
            for m in range(N_MACRO_SYM):
                for p in paths:
                    out.append((1 / (len(cs) * N_MACRO_SYM * len(paths)), self._trace(A, c, m, p)))
        return out

    def _trace(self, A, c, m, path):
        toks = []
        if c is not None:
            rx, ry = self.concepts[c]
            toks += [self.DEF, self.mtok(m), self.rtok(rx), self.rtok(ry)]
        toks.append(self.ntok(A))
        x = A
        for kind, lab, y in path:
            if kind == "r":
                toks += [self.rtok(lab), self.ntok(y)]
            elif self.mcfg.full_explicit:
                rx, ry = self.concepts[c]
                toks += [self.mtok(m), self.rtok(rx), self.ntok(self.edge[x, rx]), self.rtok(ry), self.ntok(y)]
            elif self.mcfg.explicit_mid:
                toks += [self.mtok(m), self.ntok(self.edge[x, self.concepts[c][0]]), self.ntok(y)]
            else:
                toks += [self.mtok(m), self.ntok(y)]
            x = y
        return toks + [EOS]

    def sample_pstar(self, A, B, rng):
        key = (A, B)
        if not hasattr(self, "_pcache"):
            self._pcache = {}
        if key not in self._pcache:
            cs = self.pstar_concepts(A, B)
            self._pcache[key] = [(c, self.aug_shortest_paths(c, A, B)) for c in (cs or [None])]
        c, paths = self._pcache[key][rng.integers(len(self._pcache[key]))]
        m = int(rng.integers(N_MACRO_SYM)) if c is not None else None
        return self._trace(A, c, m, paths[rng.integers(len(paths))])

    def mquery(self, A, B):
        return [BOS, Q, self.ntok(A), self.ntok(B), SEP]

    def def_tokens(self, c, m=0):
        rx, ry = self.concepts[c]
        return [self.DEF, self.mtok(m), self.rtok(rx), self.rtok(ry)]

    # ------------------------------------------------------------ verifier
    def mverify(self, A, B, T, K=None):
        """Vectorised.  T: (n, len) tokens after the 5-token query.  Returns success, used_concept
        (-1 none), steps, status code (0 ok,1 wrong end,2 malformed,3 invalid edge,4 too long/over budget)."""
        K = K or self.mcfg.K
        n = T.shape[0]
        T = np.concatenate([T, np.full((n, 40), PAD)], 1)
        R, nn_ = self.cfg.R, self.cfg.n
        off_r, off_n = N_SPECIAL, N_SPECIAL + R
        is_r = lambda t: (t >= off_r) & (t < off_n)
        is_n = lambda t: (t >= off_n) & (t < off_n + nn_)
        is_m = lambda t: (t > self.DEF) & (t <= self.DEF + N_MACRO_SYM)
        has_def = T[:, 0] == self.DEF
        def_ok = has_def & is_m(T[:, 1]) & is_r(T[:, 2]) & is_r(T[:, 3])
        msym = np.where(def_ok, T[:, 1], -1)
        cid = np.where(def_ok, (T[:, 2] - off_r) * R + (T[:, 3] - off_r), -1)
        off = np.where(has_def, 4, 0)
        rows = np.arange(n)
        alive = (~has_def | def_ok) & (T[rows, off] == self.ntok(A))
        status = np.where(alive, 4, 2)
        x = np.full(n, A)
        succ = np.zeros(n, bool)
        steps = np.zeros(n, np.int64)
        pos = off + 1
        rx, ry = np.maximum(cid, 0) // R, np.maximum(cid, 0) % R
        em = self.mcfg.explicit_mid
        fe = self.mcfg.full_explicit
        last = T.shape[1] - 1
        for s in range(20):
            t0, t1 = T[rows, np.minimum(pos, last)], T[rows, np.minimum(pos + 1, last)]
            t2, t3, t4 = (T[rows, np.minimum(pos + i, last)] for i in (2, 3, 4))
            eos = alive & (t0 == EOS)
            good = eos & (x == B) & (steps > 0) & (steps <= K)
            succ |= good
            status[good] = 0
            status[eos & ~good & (x != B)] = 1
            status[eos & ~good & (x == B)] = 4
            alive &= ~eos
            use_m = is_m(t0) & (t0 == msym)
            if fe:  # "m r_x Z r_y Y"
                well = np.where(use_m, is_r(t1) & is_n(t2) & is_r(t3) & is_n(t4), is_r(t0) & is_n(t1))
            else:
                well = (is_r(t0) | use_m) & is_n(t1) & (~use_m | (not em) | is_n(t2))
            status[alive & ~well] = 2
            alive &= well
            y = np.where(well, t1 - off_n, 0)
            r = np.where(is_r(t0), t0 - off_r, 0)
            nxt_r = self.edge[x, r]
            if fe:  # relations must be the defined ones; then two ordinary lookups
                z = np.where(well & use_m, t2 - off_n, 0)
                y = np.where(well & use_m, t4 - off_n, y)
                ok_m = ((t1 - off_r == rx) & (t3 - off_r == ry) & (self.edge[x, rx] == z)
                        & (self.edge[np.maximum(z, 0), ry] == y))
            elif em:  # "m Z Y": Z = edge(x, rx) and Y = edge(Z, ry), two ordinary lookups
                z = y
                y = np.where(well & use_m, t2 - off_n, y)
                ok_m = (self.edge[x, rx] == z) & (self.edge[np.maximum(z, 0), ry] == y)
            else:   # "m Y": implicit two-hop lookup
                ok_m = self.cedge[np.maximum(cid, 0), x] == y
            valid = np.where(use_m, ok_m, nxt_r == y) & (y >= 0)
            status[alive & ~valid] = 3
            alive &= valid
            x = np.where(alive, y, x)
            steps += alive
            pos = pos + np.where(use_m, 5 if fe else (3 if em else 2), 2)
        return succ, np.where(def_ok, cid, -1), steps, status

    def summary(self):
        from collections import Counter
        types = Counter(self.ptype[self.ptype != ""].ravel())
        tr = Counter(self.ptype[a, b] for a, b in self.train_pairs)
        gap_sets = [len(self.solving_set(a, b)) for a, b in self.mtest["gap"]]
        breadth = Counter(c for a, b in self.mtest["gap"] for c in self.solving_set(a, b))
        return {"config": asdict(self.mcfg), "known": [self.concepts[c] for c in self.known],
                "pair_types": dict(types), "train_types": dict(tr), "n_train": len(self.train_pairs),
                "gap_solving_set_size_mean": float(np.mean(gap_sets)),
                "gap_concept_breadth(test)": {str(self.concepts[c]): v for c, v in breadth.most_common()}}


class MacroSampler:
    def __init__(self, world: MacroWorld, fact_frac=0.2, seed=0):
        self.w, self.fact_frac = world, fact_frac
        self.rng = np.random.default_rng(seed)
        self.maxlen = 5 + 4 + 1 + 5 * world.mcfg.K + 1
        self.cache = {}

    def batch(self, bs):
        w, rng = self.w, self.rng
        X = np.full((bs, self.maxlen), PAD, dtype=np.int64)
        M = np.zeros((bs, self.maxlen), dtype=np.float32)
        for j in range(bs):
            if rng.random() < self.fact_frac:
                u = rng.integers(w.cfg.n); i = rng.integers(w.cfg.b)
                toks, lo = w.fact_tokens(u, i), 3
            else:
                A, B = w.train_pairs[rng.integers(len(w.train_pairs))]
                toks, lo = w.mquery(A, B) + w.sample_pstar(A, B, rng), 5
            X[j, :len(toks)] = toks
            M[j, lo:len(toks)] = 1
        return X, M


if __name__ == "__main__":
    import json
    import time
    t = time.time()
    w = MacroWorld(MacroConfig())
    print(time.time() - t)
    print(json.dumps(w.summary(), indent=1))
    rng = np.random.default_rng(0)
    for t_ in ["base", "macro", "gap"]:
        A, B = w.mtest[t_][0]
        sup = w.pstar_support(A, B)
        T = np.array([s for _, s in sup[:5]] if len({len(s) for _, s in sup[:5]}) == 1 else [sup[0][1]])
        print(t_, len(sup), w.mverify(A, B, T))
