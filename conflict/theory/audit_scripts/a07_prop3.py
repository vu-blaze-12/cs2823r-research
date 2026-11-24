"""Proposition 3 (corroboration): holds for a-independent errors; fails for the paper's own
near-miss error model."""
import random
import numpy as np
from fractions import Fraction as F
from common import Tiny, normalize, ideal_set, Dates, year_claim_factor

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
    return Tiny(leaves, nodes, {a: F(w[a], sum(w)) for a in leaves})

fails = tested = 0
for _ in range(3000):
    W = random_tree(rng.randint(3, 10))
    p = np.random.default_rng(rng.randint(0, 10**9)).dirichlet([0.5] * len(W.leaves))
    post = normalize({a: F(float(p[a])).limit_denominator(10**9) for a in W.leaves})
    lam = rng.uniform(0, 2)
    C = rng.choice([N for N in W.nodes if N != W.root])
    _, old = ideal_set(W, post, lam)
    if not any(S & C for S in old):
        continue
    tested += 1
    r = F(rng.randint(1, 9), 10)
    Ec = W.Q(C)                       # error drawn from prior: E(C|a) = Q(C) for all a
    new = normalize({a: post[a] * (r * (a in C) + (1 - r) * Ec) for a in W.leaves})
    _, nw = ideal_set(W, new, lam)
    fails += not any(S & C for S in nw)
print(f"a-independent errors: {fails} failures of Prop 3 in {tested} tested instances")

# ---- near-miss error model on the real date hierarchy
D = Dates()
def run(r_new, alpha_new, lam=0.1):
    post = D.q * year_claim_factor(D, 1969, 0.7) * year_claim_factor(D, 1970, 0.6)
    post /= post.sum()
    _, old = D.ideal(post, lam)
    new = post * year_claim_factor(D, 1969, r_new, alpha=alpha_new)
    new /= new.sum()
    _, nw = D.ideal(new, lam)
    f = lambda arg: [(L, nid, round(p, 3)) for _, L, nid, p in arg]
    print(f"  lam={lam}: old S*={f(old)} ; add source claiming 1969 with r={r_new}, near-miss share {alpha_new}: new S*={f(nw)}")
print("near-miss error model (sources: 1969 r=.7, 1970 r=.6):")
run(0.1, 0.9)
run(0.25, 0.9)
run(0.25, 0.5)

# ---- generalization: likelihood constant (=m) off C and >= m on C (varying within C) suffices
fails = tested = 0
for _ in range(3000):
    W = random_tree(rng.randint(3, 10))
    p = np.random.default_rng(rng.randint(0, 10**9)).dirichlet([0.5] * len(W.leaves))
    post = normalize({a: F(float(p[a])).limit_denominator(10**9) for a in W.leaves})
    lam = rng.uniform(0, 2)
    C = rng.choice([N for N in W.nodes if N != W.root])
    _, old = ideal_set(W, post, lam)
    if not any(S & C for S in old):
        continue
    tested += 1
    m = F(rng.randint(1, 5), 10)
    f = {a: (m + F(rng.randint(0, 20), 10)) if a in C else m for a in W.leaves}
    new = normalize({a: post[a] * f[a] for a in W.leaves})
    _, nw = ideal_set(W, new, lam)
    fails += not any(S & C for S in nw)
print(f"likelihood constant off C, >= that constant on C: {fails} failures in {tested}")
