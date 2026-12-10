"""World 2, v2 ("RW2"): reaction world with a LARGE primitive pool and a held-out STRUCTURAL class.

Changes from v1 (world2.py), after v1 failed the acceptance gate (DESIGN.md):
  1. Primitive pool.  A concept is a multiset of 2..max_size base reactions with no species
     touched in both directions (no wasted steps).  With d = 4 species and max_size = 3 there are
     120 concepts.  A macro use saves (size - 1) steps.  The DEF line lists the reactions and is
     closed by SEP:  `DEF m o_x o_y [o_z] SEP`; a macro step writes every constituent reaction and
     every intermediate mixture:  `m o_x S1 o_y S2 [o_z S3]`.
  2. Held-out structural class.  NEW = every concept that touches both species a and b (an
     operator pair the corpus never composes, any signs/sizes).  KNOWN = all other concepts.
     P_* draws uniformly among the known concepts of minimal length, so it defines and uses
     many different compositions; a model cannot treat a handful of macros as memorised tokens.
  3. Normal form.  Papers write all compound steps first, then the unit reactions in uniformly
     random order (P_* = a uniformly random shortest normal-form derivation, exact).  The verifier
     accepts any order.

Everything else (budget K, item types, exact P_*, verifier) is as in v1.
"""
from __future__ import annotations

import itertools
import math
from collections import Counter
from dataclasses import asdict, dataclass

import numpy as np

PAD, BOS, EOS, Q, F, SEP = range(6)
N_SPECIAL = 6
N_MACRO_SYM = 4


@dataclass
class World2bConfig:
    d: int = 4
    V: int = 10
    K: int = 5
    L_max: int = 10
    max_size: int = 3
    new_pair: tuple = (0, 1)   # species pair never composed in the corpus (held-out class)
    n_train: int = 20000
    frac_base: float = 0.4
    n_test_per_type: int = 60
    normal_form: bool = True
    seed: int = 0
    version: str = "v2"


class World2b:
    def __init__(self, cfg: World2bConfig):
        self.cfg = cfg
        d, V = cfg.d, cfg.V
        rng = np.random.default_rng(cfg.seed)
        perm = rng.permutation(2 * d)
        self.op_spec = np.array([p % d for p in perm])
        self.op_sign = np.array([1 if p < d else -1 for p in perm])
        self.op_vec = np.zeros((2 * d, d), dtype=np.int64)
        for r in range(2 * d):
            self.op_vec[r, self.op_spec[r]] = self.op_sign[r]
        # concepts: sorted op multisets of size 2..max_size, no species in both directions
        self.concepts = []
        for k in range(2, cfg.max_size + 1):
            for combo in itertools.combinations_with_replacement(range(2 * d), k):
                v = self.op_vec[list(combo)].sum(0)
                if np.abs(v).sum() == k:
                    self.concepts.append(tuple(combo))
        self.cvec = np.array([self.op_vec[list(c)].sum(0) for c in self.concepts])
        self.csize = np.array([len(c) for c in self.concepts])
        a, b = cfg.new_pair
        is_new = (self.cvec[:, a] != 0) & (self.cvec[:, b] != 0)
        self.new = [int(i) for i in np.nonzero(is_new)[0]]
        self.known = [int(i) for i in np.nonzero(~is_new)[0]]
        self._eff2c = {tuple(v): i for i, v in enumerate(self.cvec)}  # effect -> concept (unique)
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

    def def_tokens(self, c, m=0, order=None):
        ops = self.concepts[c] if order is None else order
        return [self.DEF, self.mtok(m)] + [self.otok(r) for r in ops] + [SEP]

    def all_def_strings(self):
        """Every DEF line with 2..max_size reactions (all orders) x symbols: (tokens, concept id or -2, canonical?)."""
        out = []
        d2 = 2 * self.cfg.d
        for k in range(2, self.cfg.max_size + 1):
            for ops in itertools.product(range(d2), repeat=k):
                eff = self.op_vec[list(ops)].sum(0)
                c = self._eff2c.get(tuple(int(x) for x in eff), -2) if np.abs(eff).sum() == k else -2
                canon = c >= 0 and tuple(ops) == self.concepts[c]
                for m in range(N_MACRO_SYM):
                    out.append((self.def_tokens(None, m, ops), c, canon))
        return out

    # ------------------------------------------------------------ concept arithmetic
    def uses(self, c, delta):
        v = self.cvec[c]
        k = 10 ** 9
        for j in np.nonzero(v)[0]:
            if np.sign(delta[j]) != np.sign(v[j]):
                return 0
            k = min(k, abs(int(delta[j])) // abs(int(v[j])))
        return k

    def Lc(self, c, delta):
        return int(np.abs(delta).sum()) - (self.csize[c] - 1) * self.uses(c, delta)

    def _build_deltas(self):
        d, V, K = self.cfg.d, self.cfg.V, self.cfg.K
        grid = np.array(np.meshgrid(*[range(-(V - 1), V)] * d, indexing="ij")).reshape(d, -1).T
        L = np.abs(grid).sum(1)
        grid = grid[(L >= 1) & (L <= self.cfg.L_max)]
        # vectorised L_c for all concepts
        sgn_ok = np.ones((len(grid), len(self.concepts)), bool)
        k = np.full((len(grid), len(self.concepts)), 10 ** 6)
        for j in range(d):
            vj = self.cvec[:, j][None]
            gj = grid[:, j][:, None]
            touch = vj != 0
            sgn_ok &= ~touch | (np.sign(gj) == np.sign(vj))
            k = np.where(touch, np.minimum(k, np.abs(gj) // np.maximum(np.abs(vj), 1)), k)
        k = np.where(sgn_ok, k, 0)
        Lc = np.abs(grid).sum(1)[:, None] - (self.csize[None] - 1) * k
        Lk = Lc[:, self.known].min(1)
        Ln = Lc[:, self.new].min(1)
        Lb = np.abs(grid).sum(1)
        typ = np.where(Lb <= K, "base", np.where(Lk <= K, "comb", np.where(Ln <= K, "gap", "")))
        keep = typ != ""
        self.deltas = [tuple(int(x) for x in g) for g in grid[keep]]
        self.dtype = typ[keep]
        self.dweight = np.prod(V - np.abs(grid[keep]), 1).astype(float)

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
            seen.add(key); out.append(key)
        return out

    def _split(self, rng):
        self.test, taken = {}, set()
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
        toks = self.def_tokens(c, m) if c is not None else []
        S = np.array(s, dtype=np.int64)
        for it in seq:
            if it[0] == "o":
                S = S + self.op_vec[it[1]]
                toks += [self.otok(it[1])] + self.state_tokens(S)
            else:
                toks.append(self.mtok(m))
                for r in self.concepts[c]:
                    S = S + self.op_vec[r]
                    toks += [self.otok(r)] + self.state_tokens(S)
        return toks + [EOS]

    def sample_pstar(self, s, t, rng, return_logp=False):
        dl = np.array(t) - np.array(s)
        cs = self.pstar_concepts(s, t)
        c = cs[rng.integers(len(cs))] if cs else None
        m = int(rng.integers(N_MACRO_SYM)) if c is not None else None
        items = self._multiset(c, dl)
        mac = [it for it in items if it[0] == "m"]
        rest = [it for it in items if it[0] != "m"]
        if self.cfg.normal_form:
            seq = mac + [rest[i] for i in rng.permutation(len(rest))]
            counted = rest
        else:
            seq = [items[i] for i in rng.permutation(len(items))]
            counted = items
        toks = self._render(s, c, m, seq)
        if not return_logp:
            return toks
        cnt = Counter(counted)
        log_orders = math.lgamma(len(counted) + 1) - sum(math.lgamma(v + 1) for v in cnt.values())
        lp = -log_orders - (math.log(len(cs)) + math.log(N_MACRO_SYM) if cs else 0.0)
        return toks, lp / math.log(2)

    # ------------------------------------------------------------ verifier
    def verify(self, s, t, T):
        """T: (n, len) tokens after the query.  Returns success, concept id of the DEF (-1 none,
        -2 not a pool concept), steps, status (0 ok, 1 wrong end, 2 malformed, 3 invalid state, 4 over budget)."""
        d, V, K = self.cfg.d, self.cfg.V, self.cfg.K
        n = len(T)
        succ = np.zeros(n, bool); cid = np.full(n, -1); steps = np.zeros(n, np.int64)
        status = np.full(n, 4)
        t = np.array(t)
        o_lo, o_hi = N_SPECIAL, N_SPECIAL + 2 * d
        is_o = lambda x: o_lo <= x < o_hi
        for i in range(n):
            row = [int(x) for x in T[i]] + [PAD] * 8
            p, msym, mops = 0, None, None
            if row[0] == self.DEF:
                ops = []
                p = 2
                while p < len(row) and is_o(row[p]) and len(ops) < self.cfg.max_size:
                    ops.append(row[p] - o_lo); p += 1
                if not (self.mtok(0) <= row[1] < self.mtok(N_MACRO_SYM) and len(ops) >= 2 and row[p] == SEP):
                    status[i] = 2; continue
                p += 1
                msym, mops = row[1], ops
                eff = self.op_vec[ops].sum(0)
                cid[i] = self._eff2c.get(tuple(int(x) for x in eff), -2) if np.abs(eff).sum() == len(ops) else -2
            S = np.array(s, dtype=np.int64)
            k, st = 0, None
            while st is None:
                tok = row[p]
                if tok == EOS:
                    st = 0 if (np.array_equal(S, t) and 1 <= k <= K) else (4 if np.array_equal(S, t) else 1)
                    break
                if k >= 2 * K + 4 or p >= len(row) - 1:
                    st = 4; break
                if is_o(tok):
                    ops, p, is_macro = [tok - o_lo], p + 1, False
                elif msym is not None and tok == msym:
                    ops, p, is_macro = list(mops), p + 1, True
                else:
                    st = 2; break
                for r in ops:
                    if is_macro:
                        if row[p] != self.otok(r):
                            st = 2; break
                        p += 1
                    S = S + self.op_vec[r]
                    if np.any(S < 0) or np.any(S >= V):
                        st = 3; break
                    got = row[p:p + d]
                    if got != self.state_tokens(S):
                        st = 3 if all(self.vtok(jj, 0) <= g < self.vtok(jj, V) for jj, g in enumerate(got)) else 2
                        break
                    p += d
                if st is not None:
                    break
                k += 1
            status[i] = st; succ[i] = st == 0; steps[i] = k
        return succ, cid, steps, status

    def summary(self):
        gap_sets = [len(self.solving_set(*p)) for p in self.test["gap"]]
        breadth = Counter(c for p in self.test["gap"] for c in self.solving_set(*p))
        pst = [len(self.pstar_concepts(*p)) for p in self.train_pairs[:3000] if self.pstar_concepts(*p)]
        used = Counter(c for p in self.train_pairs[:3000] for c in self.pstar_concepts(*p))
        return {"config": asdict(self.cfg), "n_concepts": len(self.concepts), "n_known": len(self.known),
                "n_new": len(self.new), "delta_types": dict(Counter(self.dtype.tolist())),
                "known_used_by_pstar(3000 train queries)": len(used),
                "pstar_tie_set_mean": float(np.mean(pst)),
                "gap_solving_set_size_mean": float(np.mean(gap_sets)),
                "gap_solving_set_sizes": dict(Counter(gap_sets)),
                "gap_concepts_breadth(test)": len(breadth),
                "gap_L": dict(Counter(int(np.abs(np.array(b) - np.array(a)).sum()) for a, b in self.test["gap"])),
                "comb_L": dict(Counter(int(np.abs(np.array(b) - np.array(a)).sum()) for a, b in self.test["comb"]))}


class Sampler2b:
    def __init__(self, world: World2b, seed=0):
        self.w = world
        self.rng = np.random.default_rng(seed)
        c = world.cfg
        self.maxlen = max(world.qlen + 3 + c.max_size + c.K * (1 + c.max_size * (1 + c.d)) + 1,
                          world.qlen + c.L_max * (1 + c.d) + 1)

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
    w = World2b(World2bConfig())
    print("build", round(time.time() - t0, 1))
    print(json.dumps(w.summary(), indent=1))
    rng = np.random.default_rng(0)
    for typ in ["base", "comb", "gap"]:
        ok = [w.verify(s, t, np.array([w.sample_pstar(s, t, rng)]))[0][0] for s, t in w.test[typ][:30]]
        print(typ, "P_* success", np.mean(ok))
    s, t = w.test["gap"][0]
    c = w.solving_set(s, t)[0]
    tr = w._render(s, c, 1, w._multiset(c, np.array(t) - np.array(s)))
    print("gap solved with new concept:", w.verify(s, t, np.array([tr])))
    print("DEF strings:", len(w.all_def_strings()))
