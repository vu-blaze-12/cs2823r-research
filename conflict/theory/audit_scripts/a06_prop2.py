"""Proposition 2 (lambda-monotonicity): random verification, and a counterexample to nesting."""
import random
import numpy as np
from fractions import Fraction as F
from common import Tiny, normalize, ideal_set, P_node, fmt

rng = random.Random(0)

def random_tree(n):
    leaves = list(range(n)); nodes = []
    def split(block):
        nodes.append(frozenset(block))
        if len(block) == 1: return
        k = rng.randint(2, min(4, len(block)))
        cuts = sorted(rng.sample(range(1, len(block)), k - 1))
        for p in [block[i:j] for i, j in zip([0] + cuts, cuts + [len(block)])]:
            split(p)
    split(leaves)
    w = [rng.randint(1, 9) for _ in leaves]
    q = {a: F(w[a], sum(w)) for a in leaves}
    return Tiny(leaves, nodes, q)

viol_P = viol_I = nonnested = trans = 0
for _ in range(3000):
    W = random_tree(rng.randint(3, 12))
    alpha = rng.choice([0.2, 0.5, 1.0])
    p = np.random.default_rng(rng.randint(0, 10**9)).dirichlet([alpha] * len(W.leaves))
    post = {a: F(float(p[a])).limit_denominator(10**9) for a in W.leaves}
    post = normalize(post)
    lams = sorted(rng.uniform(0, 3) for _ in range(6))
    prev = None
    for lam in lams:
        _, arg = ideal_set(W, post, lam)
        S = arg[0]
        if prev is not None:
            Pp, Ip = float(P_node(post, prev)), W.I(prev)
            Pn, In = float(P_node(post, S)), W.I(S)
            viol_P += Pn < Pp - 1e-12
            viol_I += In > Ip + 1e-12
            if S != prev:
                trans += 1
                nonnested += not (prev <= S)
        prev = S
print(f"random check: P-violations={viol_P}, I-violations={viol_I}; "
      f"of {trans} changes of S*, {nonnested} move to a node that does NOT contain the old one")

# ---- clean counterexample to nesting
leaves = list(range(100))
A = frozenset(range(10)); B = frozenset(range(10, 20))
rest = [frozenset(range(k, k + 10)) for k in range(20, 100, 10)]
W = Tiny(leaves, [A, B] + rest)        # uniform q: I(leaf)=1, I(decile)=0.5
post = {a: F(0) for a in leaves}
post[0] = F(34, 100)
for a in B: post[a] = F(6, 100)
for a in range(20, 100): post[a] = F(6, 100) / 80
for lam in (0.0, 0.1, 0.15, 0.16, 0.2, 0.5, 1.0):
    best, arg = ideal_set(W, post, lam)
    print(f"  lam={lam:4}: S*={[fmt(S, W) if len(S) < 12 else ('B' if S == B else 'ROOT' if S == W.root else fmt(S)) for S in arg]} "
          f"ES={best:.4f}")
