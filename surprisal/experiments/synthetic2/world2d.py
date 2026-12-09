"""World 2, v2 with invention over time ("v2debut"): run spec new-experiment.pdf (Dec 8 2026).

Same world as world2b v2, world seed 0 (4 species, 8 reactions, K = 5, 120 concepts, held-out class H =
the 28 concepts touching species 0 and 1).  Only how the corpus uses the other 92 concepts changes.
They are split at random per split seed (rng 30,000 + split seed; separate from world and model seeds):

  C, common   36  used from step 0 (comb pairs are solved with a shortest C concept)
  D, debut    28  four cohorts D1..D4 of 7; never before the cohort's debut step, afterwards each debuted
                  concept is used in 0.4% of documents
  U, never    28  never used
  H, held-out 28  never used (unchanged from world2b)

Arms: A0 (D never used), A1 (cohorts debut at DEBUT_STEPS), A2 (all of D used from step 0 at 0.4% each).
Documents at step t: 40% base pairs; with probability 0.004 * n_debuted(t) a debut document (a debuted
concept chosen uniformly, a pair from its pool = pairs that no C concept solves within K but it does,
solved with that concept); otherwise a comb pair solved with a shortest C concept.

Test items (60 per type; the analysis uses the first 40):
  base, gap (= gap-H) copied from world2b, so they are the paper's items;
  comb:  base length > K, some C concept within K;
  gapU:  not solvable by C, H or any D concept within K, solvable by U;
  gapD1..gapD4: solvable by cohort k only (not C, U, H or another cohort).
Training pairs never include a test pair.  world2b.py is untouched.

  python world2d.py            # built-in checks on split seeds 0-3, arms A0/A1/A2
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from world2b import EOS, N_MACRO_SYM, PAD, World2b, World2bConfig  # noqa: F401

DEBUT_STEPS_TOY = (1500, 3000, 6000, 10000)
RATE = 0.004
RATE_A3 = 0.008                          # optional fourth arm (spec: "a higher invention rate, 0.8% per debuted concept")
CLASS_SIZES = dict(C=36, D=28, U=28)
GAP_TYPES = ["gap", "gapU", "gapD1", "gapD2", "gapD3", "gapD4"]


@dataclass
class World2dConfig:
    world_seed: int = 0
    split_seed: int = 0
    arm: str = "A1"                      # A0 | A1 | A2 | A3 (A3 = A1 schedule at RATE_A3)
    debut_steps: tuple = DEBUT_STEPS_TOY
    rate: float = RATE                   # share of documents per debuted concept
    frac_base: float = 0.4
    n_test_per_type: int = 60
    n_train_base: int = 8000             # fixed base list, as world2b (40% of 20,000)
    n_train_comb: int = 12000            # fixed comb list (60% of 20,000)
    version: str = "v2debut"

    def __post_init__(self):
        if self.arm == "A3":
            self.rate = RATE_A3


class World2bDebut(World2b):
    def __init__(self, dcfg: World2dConfig):
        self.dcfg = dcfg
        super().__init__(World2bConfig(seed=dcfg.world_seed))
        base_test, gap_test = self.test["base"], self.test["gap"]
        H = list(self.new)
        known = list(self.known)
        rng = np.random.default_rng(30000 + dcfg.split_seed)
        self._build_lengths()
        nC, nD = CLASS_SIZES["C"], CLASS_SIZES["D"]
        self.split_draws = 0
        while True:   # redraw (same rng stream) until every D concept can be invented: non-empty pool
            self.split_draws += 1
            perm = [known[i] for i in rng.permutation(len(known))]
            self.C = sorted(perm[:nC])
            Dall = perm[nC:nC + nD]
            self.cohorts = [sorted(Dall[7 * k:7 * k + 7]) for k in range(4)]
            self.D = sorted(Dall)
            self.U = sorted(perm[nC + nD:])
            self.H = sorted(H)
            self._build_class_masks()
            if self.m_pool.sum(0).min() > 0:
                break
        self.cls = {c: "C" for c in self.C}
        self.cls.update({c: "U" for c in self.U}); self.cls.update({c: "H" for c in self.H})
        for k, co in enumerate(self.cohorts):
            self.cls.update({c: f"D{k + 1}" for c in co})
        # ---- test items
        self.test = {"base": list(base_test)}
        taken = set(base_test) | set(gap_test)
        self.test["comb"] = self._pairs_from_mask(rng, self.m_comb, dcfg.n_test_per_type, taken)
        taken |= set(self.test["comb"])
        self.test["gap"] = list(gap_test)
        self.test["gapU"] = self._pairs_from_mask(rng, self.m_gapU, dcfg.n_test_per_type, taken)
        taken |= set(self.test["gapU"])
        for k in range(4):
            t = f"gapD{k + 1}"
            self.test[t] = self._pairs_from_mask(rng, self.m_gapD[k], dcfg.n_test_per_type, taken)
            taken |= set(self.test[t])
        self._test_set = taken
        # ---- training lists (fixed, as world2b) and per-concept debut pools (drawn on the fly)
        trng = np.random.default_rng(40000 + dcfg.split_seed)
        self.train_base = self._pairs_from_mask(trng, self.m_base, dcfg.n_train_base, taken)
        self.train_comb = self._pairs_from_mask(trng, self.m_comb, dcfg.n_train_comb, taken)
        self.train_pairs = self.train_base + self.train_comb
        self.pool_idx = {c: np.nonzero(self.m_pool[:, j])[0] for j, c in enumerate(self.D)}

    # ------------------------------------------------------------ grid with per-class lengths
    def _build_lengths(self):
        d, V, K = self.cfg.d, self.cfg.V, self.cfg.K
        grid = np.array(np.meshgrid(*[range(-(V - 1), V)] * d, indexing="ij")).reshape(d, -1).T
        Lb = np.abs(grid).sum(1)
        grid = grid[(Lb >= 1) & (Lb <= self.cfg.L_max)]
        Lb = np.abs(grid).sum(1)
        sgn_ok = np.ones((len(grid), len(self.concepts)), bool)
        k = np.full((len(grid), len(self.concepts)), 10 ** 6)
        for j in range(d):
            vj = self.cvec[:, j][None]; gj = grid[:, j][:, None]
            touch = vj != 0
            sgn_ok &= ~touch | (np.sign(gj) == np.sign(vj))
            k = np.where(touch, np.minimum(k, np.abs(gj) // np.maximum(np.abs(vj), 1)), k)
        k = np.where(sgn_ok, k, 0)
        Lc = Lb[:, None] - (self.csize[None] - 1) * k
        self.G, self.G_Lb, self.G_Lc = grid, Lb, Lc
        self.G_w = np.prod(V - np.abs(grid), 1).astype(float)

    def _build_class_masks(self):
        K, Lb, Lc = self.cfg.K, self.G_Lb, self.G_Lc
        ok = lambda cs: (Lc[:, cs] <= K).any(1)
        sC, sU, sH = ok(self.C), ok(self.U), ok(self.H)
        sDk = [ok(co) for co in self.cohorts]
        sD = np.any(sDk, 0)
        over = Lb > K
        self.m_base = Lb <= K
        self.m_comb = over & sC
        self.m_gapU = over & ~sC & ~sH & ~sD & sU
        self.m_gapD = [over & ~sC & ~sH & ~sU & sDk[i] & ~np.any([sDk[j] for j in range(4) if j != i], 0)
                       for i in range(4)]
        self.m_pool = np.stack([over & ~sC & (Lc[:, c] <= K) for c in self.D], 1)

    def _draw_pair(self, rng, idx, w):
        dl = self.G[idx[rng.choice(len(idx), p=w)]]
        lo = np.maximum(0, -dl); hi = np.minimum(self.cfg.V - 1, self.cfg.V - 1 - dl)
        s = np.array([rng.integers(a, b + 1) for a, b in zip(lo, hi)])
        return (tuple(int(x) for x in s), tuple(int(x) for x in s + dl))

    def _pairs_from_mask(self, rng, mask, n, exclude):
        idx = np.nonzero(mask)[0]
        assert len(idx) > 0, "empty pair type"
        w = self.G_w[idx] / self.G_w[idx].sum()
        out, seen = [], set(exclude)
        tries = 0
        while len(out) < n:
            tries += 1
            assert tries < 200 * n, "cannot draw enough distinct pairs"
            key = self._draw_pair(rng, idx, w)
            if key in seen:
                continue
            seen.add(key); out.append(key)
        return out

    # ------------------------------------------------------------ classes, solving sets, P_*
    def class_members(self, X):
        return {"C": self.C, "U": self.U, "H": self.H, "D": self.D,
                **{f"D{k + 1}": co for k, co in enumerate(self.cohorts)}}[X]

    def type_class(self, typ):
        return {"gap": "H", "gapU": "U", "gapD1": "D1", "gapD2": "D2", "gapD3": "D3", "gapD4": "D4"}.get(typ)

    def solving_set_class(self, s, t, X):
        dl = np.array(t) - np.array(s)
        return [c for c in self.class_members(X) if self.Lc(c, dl) <= self.cfg.K]

    def solving_set_typed(self, typ, s, t):
        X = self.type_class(typ)
        return self.solving_set_class(s, t, X) if X else []

    def pstar_concepts(self, s, t):
        """Comb documents: a uniformly random shortest C concept (world2b used all 92 known)."""
        dl = np.array(t) - np.array(s)
        if np.abs(dl).sum() <= self.cfg.K:
            return []
        lk = np.array([self.Lc(c, dl) for c in self.C])
        if lk.min() > self.cfg.K:
            return []
        return [self.C[i] for i in np.nonzero(lk == lk.min())[0]]

    def sample_with_concept(self, s, t, c, rng):
        """A shortest normal-form derivation that uses concept c (debut documents)."""
        dl = np.array(t) - np.array(s)
        m = int(rng.integers(N_MACRO_SYM))
        items = self._multiset(c, dl)
        mac = [it for it in items if it[0] == "m"]
        rest = [it for it in items if it[0] != "m"]
        seq = mac + [rest[i] for i in rng.permutation(len(rest))]
        return self._render(s, c, m, seq)

    # ------------------------------------------------------------ schedule
    def debuted(self, step):
        a = self.dcfg.arm
        if a == "A0":
            return []
        if a == "A2":
            return list(self.D)
        out = []
        for k, ds in enumerate(self.dcfg.debut_steps):
            if step >= ds:
                out += self.cohorts[k]
        return out

    def doc_probs(self, step):
        nd = len(self.debuted(step))
        return self.dcfg.frac_base, self.dcfg.rate * nd

    def draw_doc(self, rng, step):
        """Returns (s, t, kind, concept or None)."""
        pb, pdeb = self.doc_probs(step)
        u = rng.random()
        if u < pb:
            s, t = self.train_base[rng.integers(len(self.train_base))]
            return s, t, "base", None
        if u < pb + pdeb:
            deb = self.debuted(step)
            c = deb[rng.integers(len(deb))]
            idx = self.pool_idx[c]
            w = self.G_w[idx] / self.G_w[idx].sum()
            while True:
                s, t = self._draw_pair(rng, idx, w)
                if (s, t) not in self._test_set:
                    return s, t, "debut", c
        s, t = self.train_comb[rng.integers(len(self.train_comb))]
        return s, t, "comb", None

    def summary(self):
        out = {"config": asdict(self.dcfg), "classes": {"C": self.C, "U": self.U, "H": self.H,
                                                         **{f"D{k + 1}": co for k, co in enumerate(self.cohorts)}},
               "pair_types": {"comb": int(self.m_comb.sum()), "gapU": int(self.m_gapU.sum()),
                              **{f"gapD{k + 1}": int(m.sum()) for k, m in enumerate(self.m_gapD)}},
               "pool_types_per_D_concept": {int(c): int(len(v)) for c, v in self.pool_idx.items()},
               "n_test": {k: len(v) for k, v in self.test.items()}, "split_draws": self.split_draws}
        return out


class Sampler2bDebut:
    """Sampler2b with the training step deciding which D concepts are in the corpus."""

    def __init__(self, world: World2bDebut, seed=0):
        self.w = world
        self.rng = np.random.default_rng(seed)
        c = world.cfg
        self.maxlen = max(world.qlen + 3 + c.max_size + c.K * (1 + c.max_size * (1 + c.d)) + 1,
                          world.qlen + c.L_max * (1 + c.d) + 1)

    def batch(self, bs, step):
        w, rng = self.w, self.rng
        X = np.full((bs, self.maxlen), PAD, dtype=np.int64)
        M = np.zeros((bs, self.maxlen), dtype=np.float32)
        for j in range(bs):
            s, t, kind, c = w.draw_doc(rng, step)
            tr = w.sample_with_concept(s, t, c, rng) if kind == "debut" else w.sample_pstar(s, t, rng)
            toks = w.query(s, t) + tr
            X[j, :len(toks)] = toks
            M[j, w.qlen:len(toks)] = 1
        return X, M


def make_world2d(d: dict) -> World2bDebut:
    d = dict(d); d.pop("version", None)
    d["debut_steps"] = tuple(d.get("debut_steps", DEBUT_STEPS_TOY))
    return World2bDebut(World2dConfig(**d))


# ------------------------------------------------------------------ built-in checks
def doc_concept(w, toks):
    """Concept id of a rendered document's DEF line (-1: no DEF)."""
    q = w.qlen
    if toks[q] != w.DEF:
        return -1
    ops = []
    p = q + 2
    while toks[p] != 5:  # SEP
        ops.append(toks[p] - 6); p += 1
    return w._eff2c[tuple(int(x) for x in w.op_vec[ops].sum(0))]


ARMS_CHECK = ["A0", "A1", "A2", "A3"]


def checks(split_seed, n_docs=100_000, verbose=True):
    import time
    t0 = time.time()
    ref = World2b(World2bConfig(seed=0))
    res = {}
    for arm in ARMS_CHECK:
        w = World2bDebut(World2dConfig(split_seed=split_seed, arm=arm))
        sets = [set(w.C), set(w.U), set(w.H)] + [set(c) for c in w.cohorts]
        allc = set().union(*sets)
        assert sum(len(s) for s in sets) == 120 == len(allc), "classes overlap or miss concepts"
        assert [len(c) for c in w.cohorts] == [7] * 4 and len(w.C) == 36 and len(w.U) == 28
        assert w.test["base"] == ref.test["base"] and w.test["gap"] == ref.test["gap"], "base/gap-H differ from world2b"
        allt = [p for v in w.test.values() for p in v]
        assert len(allt) == len(set(allt)), "test items overlap"
        assert not (set(w.train_pairs) & set(allt)), "train list contains a test pair"
        K = w.cfg.K
        for typ, prs in w.test.items():
            for s, t in prs:
                dl = np.array(t) - np.array(s)
                Lb = int(np.abs(dl).sum())
                L = {X: min(w.Lc(c, dl) for c in w.class_members(X)) for X in ["C", "U", "H", "D1", "D2", "D3", "D4"]}
                if typ == "base":
                    assert Lb <= K
                elif typ == "comb":
                    assert Lb > K and L["C"] <= K
                else:
                    X = w.type_class(typ)
                    assert Lb > K and L[X] <= K, (typ, s, t)
                    others = [Y for Y in L if Y != X]
                    if typ == "gap":   # world2b gap: no known concept at all
                        assert all(L[Y] > K for Y in others)
                    else:
                        assert all(L[Y] > K for Y in others), (typ, s, t, L)
        # corpus composition per schedule segment
        segs = sorted(set([0] + list(w.dcfg.debut_steps)))
        samp = Sampler2bDebut(w, seed=123)
        seg_res = {}
        for st in segs:
            n_bat = n_docs // 500
            cnt = {"base": 0, "D": 0, "C": 0, "bad": 0}
            allowed = set(w.debuted(st))
            for _ in range(n_bat):
                X, _ = samp.batch(500, st)
                for row in X:
                    toks = [int(x) for x in row if x != PAD]
                    c = doc_concept(w, toks)
                    if c == -1:
                        cnt["base"] += 1
                    elif c in allowed:
                        cnt["D"] += 1
                    elif c in w.C:
                        cnt["C"] += 1
                    else:
                        cnt["bad"] += 1
            n = n_bat * 500
            share = cnt["D"] / n
            target = w.dcfg.rate * len(allowed)
            assert cnt["bad"] == 0, f"{arm} step {st}: document uses U, H or an undebuted concept"
            assert abs(share - target) <= 0.01, (arm, st, share, target)
            if arm == "A0":
                assert cnt["D"] == 0
            seg_res[st] = dict(D_share=round(share, 4), target=round(target, 4), base=round(cnt["base"] / n, 4))
        if arm == "A2":
            assert len({v["target"] for v in seg_res.values()}) == 1, "A2 share not constant"
        # sampled documents verify
        rng = np.random.default_rng(7)
        for _ in range(300):
            s, t, kind, c = w.draw_doc(rng, 12000)
            tr = w.sample_with_concept(s, t, c, rng) if kind == "debut" else w.sample_pstar(s, t, rng)
            ok = w.verify(s, t, np.array([tr]))[0][0]
            assert ok, (kind, s, t)
        res[arm] = seg_res
    out = dict(split=split_seed, split_draws=w.split_draws, pair_types=w.summary()["pair_types"], segments=res,
               min_pool=int(min(len(v) for v in w.pool_idx.values())), secs=round(time.time() - t0, 1))
    if verbose:
        print(out, flush=True)
    return out


if __name__ == "__main__":
    import json
    import sys
    seeds = [int(x) for x in sys.argv[1:]] or [0, 1, 2, 3]
    outs = [checks(s) for s in seeds]
    print("ALL CHECKS PASSED")
    print(json.dumps(outs, indent=1))
