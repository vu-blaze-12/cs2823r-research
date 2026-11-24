"""Proposition 1 (lexicographic limit) and 'This set equals L'.
Exact Fractions, delta -> 0."""
from fractions import Fraction as F
import itertools
from common import normalize

# Leaves are years; claims are year nodes. Error model: q-draw at year level, q uniform -> E = 1/4 >= eta.
OMEGA = [1961, 1962, 1963, 1964]
q = {a: F(1, 4) for a in OMEGA}
E = F(1, 4)

def posterior(claims, delta, w):
    """claims: list of (tier, set). reliability of tier t = 1 - delta**w[t]."""
    post = {}
    for a in OMEGA:
        v = q[a]
        for t, C in claims:
            r = 1 - delta ** w[t]
            v *= r * (a in C) + (1 - r) * E
        post[a] = v
    return normalize(post)

def lexmin(claims):
    tiers = sorted({t for t, _ in claims})
    vec = {a: tuple(sum(1 for t, C in claims if t == s and a not in C) for s in tiers) for a in OMEGA}
    m = min(vec.values())
    return {a for a in OMEGA if vec[a] == m}, vec

def logical_L(claims):
    """Steps 2-3 literally: tier by tier, keep a LARGEST subset of that tier's claims consistent
    with the claims already kept (branching over all maximum-size choices); L = union of intersections."""
    tiers = sorted({t for t, _ in claims})
    branches = [frozenset(OMEGA)]  # current intersection of kept claims, one per branch
    for t in tiers:
        tc = [C for s, C in claims if s == t]
        new = []
        for cur in branches:
            best, keep = -1, []
            for k in range(len(tc), -1, -1):
                for sub in itertools.combinations(tc, k):
                    inter = cur.intersection(*sub) if sub else cur
                    if inter:
                        if k > best:
                            best, keep = k, [inter]
                        elif k == best:
                            keep.append(inter)
                if best >= 0:
                    break
            new.extend(keep)
        branches = new
    return set().union(*branches)

# ---- counterexample: tier-1 sources disagree (1962 vs 1963); two tier-2 sources say 1963
claims = [(1, {1962}), (1, {1963}), (2, {1963}), (2, {1963})]
w = {1: 3, 2: 1}  # w1 = 3 > n2*w2 = 2
M, vec = lexmin(claims)
L = logical_L(claims)
print("violation vectors:", vec)
print("lexicographic minimizers M =", M, "  logical L =", L)
for k in (1, 2, 3, 4):
    d = F(1, 10 ** k)
    p = posterior(claims, d, w)
    print(f"  delta=1e-{k}: P(1962)={float(p[1962]):.3e}  P(1963)={float(p[1963]):.6f}")

# ---- the inclusion M subset of L always holds: random check
import random
rng = random.Random(0)
viol = 0
for _ in range(3000):
    cl = [(rng.randint(1, 3), set(rng.sample(OMEGA, rng.randint(1, 2)))) for _ in range(rng.randint(1, 6))]
    M, _ = lexmin(cl)
    L = logical_L(cl)
    assert M <= L
    viol += (M != L)
print("random instances: M subset L always; M != L in", viol, "of 3000")

# ---- lower-tier correction: logical standard ignores it, the probabilistic limit does not
# tier-2 sources i:{1962}, j:{1963}; tier-3 source k corrects i (accuracy r_k = 1 - delta**w3)
w = {2: 3, 3: 1}
for k in (2, 4, 6):
    d = F(1, 10 ** k)
    ri, rj, rk = 1 - d ** 3, 1 - d ** 3, 1 - d ** 1
    post = normalize({a: q[a]
                      * (ri * (1 - rk) * (a == 1962) + (1 - ri) * rk * E)        # i's claim + correction
                      * (rj * (a == 1963) + (1 - rj) * E) for a in OMEGA})
    print(f"  lower-tier correction, delta=1e-{k}: P(1962)={float(post[1962]):.3e} P(1963)={float(post[1963]):.6f}"
          "   (logical standard: L = {1962, 1963})")

# ---- first part of Prop 1 (concentration on lexmin set) and the corrected logical standard
def logical_L_global(claims):
    """Corrected step 2: among ALL consistent subsets, keep those maximizing
    (#tier-1 kept, #tier-2 kept, ...) lexicographically (one global comparison, not per branch)."""
    tiers = sorted({t for t, _ in claims})
    best, out = None, []
    for k in range(len(claims) + 1):
        for sub in itertools.combinations(range(len(claims)), k):
            inter = set(OMEGA).intersection(*[claims[i][1] for i in sub]) if sub else set(OMEGA)
            if not inter:
                continue
            key = tuple(sum(1 for i in sub if claims[i][0] == t) for t in tiers)
            if best is None or key > best:
                best, out = key, [inter]
            elif key == best:
                out.append(inter)
    return set().union(*out)

rng = random.Random(1)
worst_out, mism = 0.0, 0
for _ in range(1500):
    cl = [(rng.randint(1, 3), set(rng.sample(OMEGA, rng.randint(1, 2)))) for _ in range(rng.randint(1, 6))]
    n = {t: sum(1 for s, _ in cl if s == t) for t in (1, 2, 3)}
    w3 = 1; w2 = n[3] * w3 + 1; w1 = n[2] * w2 + n[3] * w3 + 1
    p = posterior(cl, F(1, 10 ** 4), {1: w1, 2: w2, 3: w3})
    M, _ = lexmin(cl)
    worst_out = max(worst_out, float(sum(v for a, v in p.items() if a not in M)))
    mism += (logical_L_global(cl) != M)
print("max posterior mass outside lexmin set at delta=1e-4:", worst_out)
print("corrected (global-lexicographic) L != M in", mism, "of 1500")
