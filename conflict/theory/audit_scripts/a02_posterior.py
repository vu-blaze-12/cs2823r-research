"""Posterior formula, copy factors, correction factors: brute-force enumeration of
latent variables of the generative model vs the closed forms. Exact Fractions."""
from fractions import Fraction as F
import itertools
from common import normalize

LEAVES = list(range(8))
q = {a: F(w, 36) for a, w in zip(LEAVES, [1, 2, 3, 4, 5, 6, 7, 8])}
LEVELS = {
    "leaf": [frozenset([a]) for a in LEAVES],
    "pair": [frozenset([0, 1]), frozenset([2, 3]), frozenset([4, 5]), frozenset([6, 7])],
    "half": [frozenset(range(4)), frozenset(range(4, 8))],
    # an off-grid partition ("in March"-like: same position in every pair)
    "parity": [frozenset([0, 2, 4, 6]), frozenset([1, 3, 5, 7])],
}
ALPHA = F(1, 2)

def node_at(g, a):
    return next(N for N in LEVELS[g] if a in N)

def Q(S):
    return sum(q[a] for a in S)

def E_pmf(g, a):
    """Error-model pmf over claims at level g: near miss (adjacent node) w.p. ALPHA,
    else node of a leaf drawn from q."""
    nodes = LEVELS[g]
    i = nodes.index(node_at(g, a))
    nbrs = [j for j in (i - 1, i + 1) if 0 <= j < len(nodes)]
    pmf = {N: (1 - ALPHA) * Q(N) for N in nodes}
    for j in nbrs:
        pmf[nodes[j]] += ALPHA / len(nbrs)
    return pmf

def indep_claim_pmf_bruteforce(g, r, a):
    """Enumerate latents: Z (reliable?), M (near miss?), neighbour choice, b ~ q."""
    pmf = {}
    nodes = LEVELS[g]
    i = nodes.index(node_at(g, a))
    nbrs = [j for j in (i - 1, i + 1) if 0 <= j < len(nodes)]
    def add(C, p):
        pmf[C] = pmf.get(C, F(0)) + p
    add(node_at(g, a), r)
    for j in nbrs:
        add(nodes[j], (1 - r) * ALPHA / len(nbrs))
    for b in LEAVES:
        add(node_at(g, b), (1 - r) * (1 - ALPHA) * q[b])
    return pmf

def formula_factor(C, g, r, a):
    return r * (1 if a in C else 0) + (1 - r) * E_pmf(g, a).get(C, F(0))

# ---- 1. independent sources: formula == enumeration
srcs = [("pair", F(7, 10)), ("leaf", F(3, 5)), ("half", F(4, 5)), ("parity", F(2, 3))]
ok = True
for claims in itertools.product(*[LEVELS[g] for g, _ in srcs]):
    brute = normalize({a: q[a] * __import__("math").prod(
        indep_claim_pmf_bruteforce(g, r, a).get(C, F(0)) for (g, r), C in zip(srcs, claims)) for a in LEAVES})
    form = normalize({a: q[a] * __import__("math").prod(
        formula_factor(C, g, r, a) for (g, r), C in zip(srcs, claims)) for a in LEAVES})
    ok &= brute == form
print("1. independent sources, fixed known levels (incl. an off-grid partition level): formula exact?", ok)

# ---- 1b. level choice that depends on reliability breaks the formula
# reliable sources report at leaf level w.p. 9/10 (else pair); unreliable w.p. 1/10.
piR = {"leaf": F(9, 10), "pair": F(1, 10)}
piU = {"leaf": F(1, 10), "pair": F(9, 10)}
r = F(1, 2)
C = frozenset([5])
true = normalize({a: q[a] * (r * piR["leaf"] * (a in C) + (1 - r) * piU["leaf"] * E_pmf("leaf", a)[C]) for a in LEAVES})
form = normalize({a: q[a] * formula_factor(C, "leaf", r, a) for a in LEAVES})
print("1b. level depends on reliability: P(5|D) true =", true[5], "~", float(true[5]),
      " formula =", form[5], "~", float(form[5]))

# ---- 2. declared copier j of observed parent p, copy prob c
g, rp, rj, c = "pair", F(3, 5), F(3, 5), F(1, 2)
Cp = Cj = frozenset([2, 3])
def copier_brute(a):
    # latents: parent's claim is observed; copier coin K; if not copying, independent process
    tot = F(0)
    for K in (1, 0):
        pK = c if K else 1 - c
        if K:
            tot += pK * q[a] * indep_claim_pmf_bruteforce(g, rp, a)[Cp] * (1 if Cj == Cp else 0)
        else:
            tot += pK * q[a] * indep_claim_pmf_bruteforce(g, rp, a)[Cp] * indep_claim_pmf_bruteforce(g, rj, a).get(Cj, F(0))
    return tot
brute = normalize({a: copier_brute(a) for a in LEAVES})
closed = normalize({a: q[a] * formula_factor(Cp, g, rp, a) * (c * (Cj == Cp) + (1 - c) * formula_factor(Cj, g, rj, a)) for a in LEAVES})
naive = normalize({a: q[a] * formula_factor(Cp, g, rp, a) * formula_factor(Cj, g, rj, a) for a in LEAVES})
only_parent = normalize({a: q[a] * formula_factor(Cp, g, rp, a) for a in LEAVES})
print("2. copier closed form exact?", brute == closed,
      "| P({2,3}|D): parent only", float(P := sum(only_parent[a] for a in Cp)),
      " with c=1/2 copy", float(sum(brute[a] for a in Cp)),
      " naive-independent", float(sum(naive[a] for a in Cp)))

# ---- 3. correction from k (accuracy rk) that i is unreliable; i claims Ci
ri, rk = F(7, 10), F(4, 5)
Ci = frozenset([0, 1])
def corr_brute(a):
    tot = F(0)
    for Zi in (1, 0):
        pz = ri if Zi else 1 - ri
        pc = indep_claim_pmf_bruteforce("pair", F(1), a)[Ci] if Zi else E_pmf("pair", a).get(Ci, F(0))
        prep = (1 - rk) if Zi else rk   # P(k says "i unreliable" | Zi)
        tot += pz * pc * prep
    return q[a] * tot
brute = normalize({a: corr_brute(a) for a in LEAVES})
closed = normalize({a: q[a] * (ri * (1 - rk) * (a in Ci) + (1 - ri) * rk * E_pmf("pair", a).get(Ci, F(0))) for a in LEAVES})
print("3. correction closed form exact?", brute == closed)

# ---- 3b. corrector k also makes a claim, governed by the SAME latent reliability Zk
Ck = frozenset([4, 5])
def coupled(a):
    tot = F(0)
    for Zi, Zk in itertools.product((1, 0), repeat=2):
        p = (ri if Zi else 1 - ri) * (rk if Zk else 1 - rk)
        p *= (1 if a in Ci else 0) if Zi else E_pmf("pair", a).get(Ci, F(0))
        p *= (1 if a in Ck else 0) if Zk else E_pmf("pair", a).get(Ck, F(0))
        # an accurate corrector (Zk=1) reports the truth about Zi; inaccurate reports the opposite
        says_unrel = (Zi == 0) if Zk else (Zi == 1)
        p *= 1 if says_unrel else 0
        tot += p
    return q[a] * tot
true = normalize({a: coupled(a) for a in LEAVES})
fact = normalize({a: q[a] * formula_factor(Ck, "pair", rk, a) *
                  (ri * (1 - rk) * (a in Ci) + (1 - ri) * rk * E_pmf("pair", a).get(Ci, F(0))) for a in LEAVES})
print("3b. corrector's claim and correction share latent Zk: factorized form exact?", true == fact,
      "| P({0,1}|D) joint =", float(sum(true[a] for a in Ci)), " factorized =", float(sum(fact[a] for a in Ci)))
