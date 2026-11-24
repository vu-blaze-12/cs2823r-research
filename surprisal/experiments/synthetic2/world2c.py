"""World 2, v2c: the RW2 reaction world (world2b.py) with a *different* held-out structural class.

world2b holds out every concept that touches a given species PAIR (default 0 and 1): an operator pair the
corpus never composes.  Here the held-out class is chosen by `held_out`:

  "pair"   : as world2b (concepts touching both species of `new_pair`)            -> 28 new / 92 known
  "triad"  : every concept that touches THREE distinct species                     -> 32 new / 88 known
             (every species pair IS composed in the corpus, and every reaction is used; what the corpus never
              writes is a three-way composition.  This is higher-order novelty from fully known parts, a
              different kind of class from "an operator pair never composed".)

Everything else (P_*, verifier, item types, normal form, token layout) is inherited unchanged from World2b.
The world is selected at load time by `version == "v2c"` (see with2c.py, which patches common2.make_world so the
unchanged evaluate2.py / gate2.py / hybrid_sample.py can load v2c checkpoints).
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np

from world2b import World2b, World2bConfig, Sampler2b  # noqa: F401  (re-export Sampler2b)


@dataclass
class World2cConfig(World2bConfig):
    held_out: str = "triad"
    version: str = "v2c"


class World2c(World2b):
    def __init__(self, cfg: World2cConfig):
        self.cfg = cfg
        d = cfg.d
        rng = np.random.default_rng(cfg.seed)
        perm = rng.permutation(2 * d)
        self.op_spec = np.array([p % d for p in perm])
        self.op_sign = np.array([1 if p < d else -1 for p in perm])
        self.op_vec = np.zeros((2 * d, d), dtype=np.int64)
        for r in range(2 * d):
            self.op_vec[r, self.op_spec[r]] = self.op_sign[r]
        self.concepts = []
        for k in range(2, cfg.max_size + 1):
            for combo in itertools.combinations_with_replacement(range(2 * d), k):
                v = self.op_vec[list(combo)].sum(0)
                if np.abs(v).sum() == k:
                    self.concepts.append(tuple(combo))
        self.cvec = np.array([self.op_vec[list(c)].sum(0) for c in self.concepts])
        self.csize = np.array([len(c) for c in self.concepts])
        if cfg.held_out == "pair":
            a, b = cfg.new_pair
            is_new = (self.cvec[:, a] != 0) & (self.cvec[:, b] != 0)
        elif cfg.held_out == "triad":
            is_new = (self.cvec != 0).sum(1) >= 3
        else:
            raise ValueError(cfg.held_out)
        self.new = [int(i) for i in np.nonzero(is_new)[0]]
        self.known = [int(i) for i in np.nonzero(~is_new)[0]]
        self._eff2c = {tuple(v): i for i, v in enumerate(self.cvec)}
        self._build_deltas()
        self._split(rng)


if __name__ == "__main__":
    import json
    w = World2c(World2cConfig())
    print(json.dumps(w.summary(), indent=1, default=str))
    rng = np.random.default_rng(0)
    for typ in ["base", "comb", "gap"]:
        ok = [w.verify(s, t, np.array([w.sample_pstar(s, t, rng)]))[0][0] for s, t in w.test[typ][:30]]
        print(typ, "P_* success", np.mean(ok))
