"""Exact numeric checks of the counterexamples in theory/NOTES.md. Run: .venv/bin/python theory/checks/counterexamples.py"""
import math
from fractions import Fraction as F

# ---- Hierarchy: years 1600..2009 (410 leaves), decades, centuries (1600s,1700s,1800s,1900s,2000s), root; uniform prior.
YEARS = list(range(1600, 2010))
H = math.log2(len(YEARS))
def nodes():
    out = [("root", tuple(YEARS))]
    for c in range(1600, 2010, 100):
        out.append((f"c{c}", tuple(y for y in YEARS if c <= y < c + 100)))
    for d in range(1600, 2010, 10):
        out.append((f"d{d}", tuple(range(d, d + 10))))
    out += [(f"y{y}", (y,)) for y in YEARS]
    return out
NODES = nodes()
def I(S): return -math.log2(len(S) / len(YEARS)) / H
def ES(post, S, lam): return sum(post.get(y, 0) for y in S) * (I(S) + lam) - lam
def ideal(post, lam, allowed=None):
    cand = [(n, S) for n, S in NODES if allowed is None or allowed(n)]
    return max(cand, key=lambda t: (ES(post, t[1], lam), -len(t[1])))[0]

# (1) Level incoherence of the ideal reasoner + non-nested lambda path.
post = {1957: 0.4}
post.update({y: 0.06 for y in range(1960, 1970)})
print("posterior: 0.4 on 1957, 0.06 on each year of the 1960s")
for lam in (0, 0.1, 0.2, 0.3, 0.5, 1.0):
    print(f"  lam={lam}: when? -> {ideal(post, lam)}   which decade? -> {ideal(post, lam, lambda n: n[0] != 'y')}")

# (2) Proposition 1 (as stated, greedy tier-by-tier) vs the lexicographic minimiser.
leaves = [1, 2, 3, 4]
tier1 = [{1, 2}, {3, 4}]
tier2 = [{1}, {1}]
def viol(a): return (sum(a not in c for c in tier1), sum(a not in c for c in tier2))
best = min(viol(a) for a in leaves)
print("\nlex-min set:", [a for a in leaves if viol(a) == best])
# greedy: for each max-cardinality consistent tier-1 subset, keep max tier-2 consistent with it
import itertools
def consistent(cl): return set(leaves).intersection(*cl) if cl else set(leaves)
L = set()
for k in range(len(tier1), 0, -1):
    t1 = [s for s in itertools.combinations(tier1, k) if consistent(s)]
    if t1: break
for s1 in t1:
    for k2 in range(len(tier2), -1, -1):
        t2 = [s for s in itertools.combinations(tier2, k2) if consistent(s1 + s)]
        if t2: break
    for s2 in t2:
        L |= consistent(s1 + s2)
print("L from the stated tier-by-tier construction:", sorted(L))

# (3) Anti-corroboration under near-miss errors: an unreliable source claiming 1962 moves the ideal answer off 1960.
def update(post, claim, r, near=0.45, base=0.10):
    # unreliable source: claims a*-1 or a*+1 with prob `near` each, else a uniform-prior draw with prob `base`
    new = {}
    for y in YEARS:
        p = post.get(y, 0)
        if not p: continue
        e = (near if abs(claim - y) == 1 else 0) + base / len(YEARS)
        new[y] = p * (r * (y == claim) + (1 - r) * e)
    z = sum(new.values()); return {y: v / z for y, v in new.items()}
post = {1959: 0.25, 1960: 0.6, 1961: 0.15}
print("\nbefore:", ideal(post, 0), {y: round(p, 3) for y, p in post.items()})
post2 = update(post, 1960, r=0.05)
print("after an r=0.05 source claims 1960:", ideal(post2, 0), {y: round(p, 3) for y, p in post2.items()})

# (4) Copy invariance fails for declared copiers with c<1.
def lik(a_in_C, r, c, e):  # factor for a copier j that reports its parent's claim C
    return c + (1 - c) * (r * a_in_C + (1 - r) * e)
for c in (1.0, 0.8, 0.5):
    print(f"copier c={c}: likelihood ratio in-C/out-of-C = {lik(1, 0.7, c, 0.01) / lik(0, 0.7, c, 0.01):.3f}")
