"""World 2: a reaction (register) world.  See DESIGN.md.

A *mixture* (state) is a vector of d species counts in {0..V-1}.  There are 2d hidden base
reactions o_0..o_{2d-1}; reaction o_r adds sign(r) to species spec(r) (the map r -> (species,
sign) is a hidden random permutation, learned only from the corpus).  A paper is a synthesis:

    BOS Q s_0..s_{d-1} t_0..t_{d-1} SEP [DEF m o_x o_y] step ... step EOS

with base step  `o_r S`  (S = the full new mixture, d tokens) and macro step
`m o_x S' o_y S''`  (execution explicit: the two constituent reactions and both intermediate
mixtures are written).  A macro step counts as ONE step against the budget K.

A *concept* (primitive) is an unordered pair of base reactions with a non-zero net effect
(two distinct species with any signs, or the same reaction twice): C(2d,2) - d + 2d concepts.
They are split into KNOWN (used by P_* when needed) and NEW (never written in the corpus).

Corpus process P_* (exact): a uniformly random shortest derivation using only corpus operations:
  - L = |t - s|_1 <= K: a uniformly random ordering of the L unit reactions (no DEF);
  - L > K and some known concept c has L_c <= K: c uniform among the known concepts of minimal
    L_c, macro symbol m uniform, DEF written in canonical order, then a uniformly random
    ordering of the multiset {k_c x m} + residual unit reactions;
  - otherwise (gap): the shortest base derivation (over budget, so it fails).
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import asdict, dataclass

import numpy as np

PAD, BOS, EOS, Q, F, SEP = range(6)
N_SPECIAL = 6
N_MACRO_SYM = 4


@dataclass
class World2Config:
    d: int = 4              # species (registers)
    V: int = 10             # counts 0..V-1
    K: int = 6              # step budget
    L_max: int = 10         # max base length |delta|_1 of corpus and test queries
    n_known: int = 16       # of 32 concepts
    n_train: int = 20000    # fixed corpus query set (fresh random derivation each draw)
    frac_base: float = 0.5  # share of base queries in the corpus query set
    n_test_per_type: int = 60
    seed: int = 0
    normal_form: bool = False  # v2: papers write all compound (macro) steps first, then unit steps


class World2:
    def __init__(self, cfg: World2Config):
        self.cfg = cfg
        d, V = cfg.d, cfg.V
        rng = np.random.default_rng(cfg.seed)
        # hidden reaction semantics: op r -> (species, sign)
        perm = rng.permutation(2 * d)
        self.op_spec = np.array([p % d for p in perm])
        self.op_sign = np.array([1 if p < d else -1 for p in perm])
        self.op_vec = np.zeros((2 * d, d), dtype=np.int64)
        for r in range(2 * d):
            self.op_vec[r, self.op_spec[r]] = self.op_sign[r]
        # concepts: unordered op pairs (x <= y) with non-zero net effect
        self.concepts = []
        for x in range(2 * d):
            for y in range(x, 2 * d):
                v = self.op_vec[x] + self.op_vec[y]
                if np.any(v != 0):
                    self.concepts.append((x, y))
        self.cvec = np.array([self.op_vec[x] + self.op_vec[y] for x, y in self.concepts])
        cperm = rng.permutation(len(self.concepts))
        self.known = sorted(int(i) for i in cperm[:cfg.n_known])
        self.new = sorted(int(i) for i in cperm[cfg.n_known:])
        self._eff2c = {tuple(v): i for i, v in enumerate(self.cvec)}
        self._build_deltas()
        self._split(rng)

    # ------------------------------------------------------------ tokens
    @property
    def vocab_size(self):
        return N_SPECIAL + 2 * self.cfg.d + self.cfg.d * self.cfg.V + 1 + N_MACRO_SYM

    def otok(self, r):
        return N_SPECIAL + r

    def vtok(self, j, v):
        return N_SPECIAL + 2 * self.cfg.d + j * self.cfg.V + v

    @property
    def DEF(self):
        return N_SPECIAL + 2 * self.cfg.d + self.cfg.d * self.cfg.V

    def mtok(self, i):
        return self.DEF + 1 + i

    def state_tokens(self, S):
        return [self.vtok(j, int(v)) for j, v in enumerate(S)]

    def query(self, s, t):
        return [BOS, Q] + self.state_tokens(s) + self.state_tokens(t) + [SEP]

    @property
    def qlen(self):
        return 3 + 2 * self.cfg.d

    def def_tokens(self, c, m=0, rev=False):
        x, y = self.concepts[c]
        if rev:
            x, y = y, x
        return [self.DEF, self.mtok(m), self.otok(x), self.otok(y)]

    # ------------------------------------------------------------ concept arithmetic
    def uses(self, c, delta):
        """max number of uses of concept c that each reduce |delta|_1 by one step."""
        x, y = self.concepts[c]
        v = self.cvec[c]
        nz = np.nonzero(v)[0]
        k = 10 ** 9
        for j in nz:
            if np.sign(delta[j]) != np.sign(v[j]):
                return 0
            k = min(k, abs(int(delta[j])) // abs(int(v[j])))
        return k

    def Lc(self, c, delta):
        """shortest length with concept c available: k uses save k steps (each use replaces two unit steps)."""
        return int(np.abs(delta).sum()) - self.uses(c, delta)

    def _build_deltas(self):
        """Enumerate all deltas with 1 <= |delta|_1 <= L_max and classify them."""
        d, V, K = self.cfg.d, self.cfg.V, self.cfg.K
        rngs = [range(-(V - 1), V)] * d
        grid = np.array(np.meshgrid(*rngs, indexing="ij")).reshape(d, -1).T
        L = np.abs(grid).sum(1)
        grid = grid[(L >= 1) & (L <= self.cfg.L_max)]
        self.deltas, self.dtype, self.dweight = [], [], []
        for dl in grid:
            L = int(np.abs(dl).sum())
            if L <= K:
                t = "base"
            else:
                lk = min(self.Lc(c, dl) for c in self.known)
                ln = min(self.Lc(c, dl) for c in self.new)
                t = "comb" if lk <= K else ("gap" if ln <= K else "")
            if t:
                self.deltas.append(tuple(int(x) for x in dl))
                self.dtype.append(t)
                self.dweight.append(int(np.prod([V - abs(x) for x in dl])))  # number of valid starts
        self.dtype = np.array(self.dtype)
        self.dweight = np.array(self.dweight, dtype=float)

    def _sample_pairs(self, rng, typ, n, exclude):
        idx = np.nonzero(self.dtype == typ)[0]
        w = self.dweight[idx] / self.dweight[idx].sum()
        out, seen = [], set(exclude)
        while len(out) < n:
            dl = np.array(self.deltas[idx[rng.choice(len(idx), p=w)]])
            lo = np.maximum(0, -dl); hi = np.minimum(self.cfg.V - 1, self.cfg.V - 1 - dl)
            s = np.array([rng.integers(a, b + 1) for a, b in zip(lo, hi)])
            key = (tuple(int(x) for x in s), tuple(int(x) for x in s + dl))
            if key in seen:
                continue
            seen.add(key)
            out.append(key)
        return out

    def _split(self, rng):
        self.test = {}
        taken = set()
        for t in ["base", "comb", "gap"]:
            self.test[t] = self._sample_pairs(rng, t, self.cfg.n_test_per_type, taken)
            taken.update(self.test[t])
        nb = int(self.cfg.n_train * self.cfg.frac_base)
        self.train_pairs = (self._sample_pairs(rng, "base", nb, taken)
                            + self._sample_pairs(rng, "comb", self.cfg.n_train - nb, taken))

    # ------------------------------------------------------------ P_*
    def pstar_concepts(self, s, t):
        dl = np.array(t) - np.array(s)
        if np.abs(dl).sum() <= self.cfg.K:
            return []
        lk = np.array([self.Lc(c, dl) for c in self.known])
        if lk.min() > self.cfg.K:
            return []
        return [self.known[i] for i in np.nonzero(lk == lk.min())[0]]

    def solving_set(self, s, t):
        dl = np.array(t) - np.array(s)
        return [c for c in self.new if self.Lc(c, dl) <= self.cfg.K]

    def _multiset(self, c, dl):
        """step types: ('m',) for a macro use, ('o', r) for a unit reaction."""
        dl = np.array(dl, dtype=np.int64)
        items = []
        if c is not None:
            k = self.uses(c, dl)
            items += [("m",)] * k
            dl = dl - k * self.cvec[c]
        for j in range(self.cfg.d):
            if dl[j] != 0:
                r = int(np.nonzero((self.op_spec == j) & (self.op_sign == np.sign(dl[j])))[0][0])
                items += [("o", r)] * abs(int(dl[j]))
        return items

    def _render(self, s, c, m, seq):
        toks = []
        if c is not None:
            toks += self.def_tokens(c, m)
        S = np.array(s, dtype=np.int64)
        for it in seq:
            if it[0] == "o":
                S = S + self.op_vec[it[1]]
                toks += [self.otok(it[1])] + self.state_tokens(S)
            else:
                x, y = self.concepts[c]
                toks.append(self.mtok(m))
                S = S + self.op_vec[x]; toks += [self.otok(x)] + self.state_tokens(S)
                S = S + self.op_vec[y]; toks += [self.otok(y)] + self.state_tokens(S)
        return toks + [EOS]

    def sample_pstar(self, s, t, rng, return_logp=False):
        dl = np.array(t) - np.array(s)
        cs = self.pstar_concepts(s, t)
        c = cs[rng.integers(len(cs))] if cs else None
        m = int(rng.integers(N_MACRO_SYM)) if c is not None else None
        items = self._multiset(c, dl)
        if self.cfg.normal_form:  # macro steps first, unit reactions in uniformly random order
            mac = [it for it in items if it[0] == "m"]
            rest = [it for it in items if it[0] != "m"]
            seq = mac + [rest[i] for i in rng.permutation(len(rest))]
            items = rest  # orderings counted over the unit reactions only
        else:
            order = rng.permutation(len(items))
            seq = [items[i] for i in order]
        toks = self._render(s, c, m, seq)
        if not return_logp:
            return toks
        cnt = Counter(items)
        log_orders = math.lgamma(len(items) + 1) - sum(math.lgamma(v + 1) for v in cnt.values())
        lp = -log_orders - (math.log(len(cs)) + math.log(N_MACRO_SYM) if cs else 0.0)
        return toks, lp / math.log(2)

    # ------------------------------------------------------------ verifier
    def verify(self, s, t, T):
        """T: (n, len) tokens after the query.  Returns success, used concept (-1 none / -2 DEF
        of a zero-effect pair), DEF string valid, steps, status (0 ok, 1 wrong end, 2 malformed,
        3 invalid state, 4 over budget / too long)."""
        d, V, K = self.cfg.d, self.cfg.V, self.cfg.K
        n = len(T)
        succ = np.zeros(n, bool); cid = np.full(n, -1); steps = np.zeros(n, np.int64)
        status = np.full(n, 4)
        t = np.array(t)
        o_lo, o_hi = N_SPECIAL, N_SPECIAL + 2 * d
        is_o = lambda x: o_lo <= x < o_hi
        for i in range(n):
            row = [int(x) for x in T[i]]
            row = row + [PAD] * 8
            p = 0
            msym, mops = None, None
            if row[0] == self.DEF:
                if not (self.mtok(0) <= row[1] < self.mtok(N_MACRO_SYM) and is_o(row[2]) and is_o(row[3])):
                    status[i] = 2; continue
                msym, mops = row[1], (row[2] - o_lo, row[3] - o_lo)
                eff = tuple(int(x) for x in self.op_vec[mops[0]] + self.op_vec[mops[1]])
                cid[i] = self._eff2c.get(eff, -2)
                p = 4
            S = np.array(s, dtype=np.int64)
            k = 0
            st = None
            while st is None:
                tok = row[p]
                if tok == EOS:
                    st = 0 if (np.array_equal(S, t) and 1 <= k <= K) else (4 if np.array_equal(S, t) else 1)
                    break
                if k >= 2 * K + 4 or p >= len(row) - 1:
                    st = 4; break
                if is_o(tok):
                    ops = [tok - o_lo]; p += 1; is_macro = False
                elif msym is not None and tok == msym:
                    ops = list(mops); p += 1; is_macro = True
                else:
                    st = 2; break
                for j, r in enumerate(ops):
                    if is_macro:  # "m o_x S' o_y S''": constituent reactions copied from the DEF
                        if row[p] != self.otok(r):
                            st = 2; break
                        p += 1
                    S = S + self.op_vec[r]
                    if np.any(S < 0) or np.any(S >= V):
                        st = 3; break
                    exp = self.state_tokens(S)
                    got = row[p:p + d]
                    if got != exp:
                        st = 3 if all(self.vtok(jj, 0) <= g < self.vtok(jj, V) for jj, g in enumerate(got)) else 2
                        break
                    p += d
                if st is not None:
                    break
                k += 1
            status[i] = st
            succ[i] = st == 0
            steps[i] = k
        return succ, cid, steps, status

    def summary(self):
        gap_sets = [len(self.solving_set(*p)) for p in self.test["gap"]]
        breadth = Counter(c for p in self.test["gap"] for c in self.solving_set(*p))
        return {"config": asdict(self.cfg),
                "op_semantics": [(int(a), int(b)) for a, b in zip(self.op_spec, self.op_sign)],
                "n_concepts": len(self.concepts),
                "known_effects": [self.cvec[c].tolist() for c in self.known],
                "new_effects": [self.cvec[c].tolist() for c in self.new],
                "delta_types": dict(Counter(self.dtype.tolist())),
                "gap_solving_set_size_mean": float(np.mean(gap_sets)),
                "gap_solving_set_sizes": dict(Counter(gap_sets)),
                "gap_concept_breadth(test)": {str(self.cvec[c].tolist()): v for c, v in breadth.most_common()},
                "gap_L": dict(Counter(int(np.abs(np.array(b) - np.array(a)).sum()) for a, b in self.test["gap"])),
                "comb_L": dict(Counter(int(np.abs(np.array(b) - np.array(a)).sum()) for a, b in self.test["comb"]))}


class Sampler2:
    def __init__(self, world: World2, seed=0):
        self.w = world
        self.rng = np.random.default_rng(seed)
        c = world.cfg
        self.maxlen = world.qlen + 4 + c.K * (3 + 2 * c.d) + 1
        self.maxlen = max(self.maxlen, world.qlen + c.L_max * (1 + c.d) + 1)

    def batch(self, bs):
        w, rng = self.w, self.rng
        X = np.full((bs, self.maxlen), PAD, dtype=np.int64)
        M = np.zeros((bs, self.maxlen), dtype=np.float32)
        for j in range(bs):
            s, t = w.train_pairs[rng.integers(len(w.train_pairs))]
            toks = w.query(s, t) + w.sample_pstar(s, t, rng)
            X[j, :len(toks)] = toks
            M[j, w.qlen:len(toks)] = 1
        return X, M


if __name__ == "__main__":
    import json
    import time
    t0 = time.time()
    w = World2(World2Config())
    print("build", time.time() - t0)
    print(json.dumps(w.summary(), indent=1))
    rng = np.random.default_rng(0)
    for typ in ["base", "comb", "gap"]:
        ok = []
        for s, t in w.test[typ][:20]:
            toks, lp = w.sample_pstar(s, t, rng, return_logp=True)
            ok.append(w.verify(s, t, np.array([toks]))[0][0])
        print(typ, "P_* success on 20 items:", np.mean(ok), "example lp", round(lp, 2), "len", len(toks))
