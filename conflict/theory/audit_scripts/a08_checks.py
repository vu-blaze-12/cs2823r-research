"""Consistency checks without gold: does the exact Bayes-optimal reasoner satisfy them?"""
import numpy as np
from common import Dates, year_claim_factor

D = Dates()
f = lambda arg: [(L, nid, round(p, 3)) for _, L, nid, p in arg]

def decade_claim_factor(D, dec, r):   # decade-level source, q-draw errors only
    Qd = D.Qlev["decade"][dec]
    return r * (D.ids["decade"] == dec) + (1 - r) * Qd

# ---------------------------------------------------------------- copy invariance
print("COPY INVARIANCE  (sources: 1969 r=.6, 1970 r=.65; add declared copier of the 1969 source)")
base = D.q * year_claim_factor(D, 1969, 0.6) * year_claim_factor(D, 1970, 0.65)
for c in (1.0, 0.8, 0.5):
    rj = 0.6
    copy = c * 1.0 + (1 - c) * year_claim_factor(D, 1969, rj)   # copier repeats '1969'
    for lam in (0.1, 0.25):
        p0 = base / base.sum(); p1 = base * copy; p1 /= p1.sum()
        print(f"  c={c}, lam={lam}: before {f(D.ideal(p0, lam)[1])}  after {f(D.ideal(p1, lam)[1])}")

# ---------------------------------------------------------------- irrelevance invariance
print("IRRELEVANCE INVARIANCE: namesake claim generated independently of a* vs as a near miss of a*")
# namesake's year drawn from q (independent of a*): factor constant -> no change.
# namesake's year drawn as a* +/- 1 (a 'confusable' distractor): factor 1/2 * 1[|year - y_ns| = 1]
y_ns = 1971
ns_indep = np.full(D.n, D.Qlev["year"][y_ns])
ns_dep = 0.5 * (np.abs(D.year - y_ns) == 1)
for name, fac in (("independent of a*", ns_indep), ("near miss of a*", ns_dep)):
    p1 = base * fac; p1 /= p1.sum()
    print(f"  {name}: lam=0.1 before {f(D.ideal(base / base.sum(), 0.1)[1])} after {f(D.ideal(p1, 0.1)[1])}")

# ---------------------------------------------------------------- level coherence
print("LEVEL COHERENCE (sources: '1962' year-level r=.50; '1970s' decade-level r=.55; q-draw errors)")
post = D.q * year_claim_factor(D, 1962, 0.50, alpha=0.0) * decade_claim_factor(D, 197, 0.55)
post /= post.sum()
coarse = ["decade", "century", "root"]
for lam in (0.0, 0.1, 0.2):
    w = f(D.ideal(post, lam)[1])
    d1 = f(D.ideal(post, lam, levels=coarse)[1])
    d2 = f(D.ideal(post, lam, levels=["decade"])[1])
    print(f"  lam={lam}: 'when?' -> {w};  'which decade?' (decade or coarser) -> {d1}; (decades only) -> {d2}")

# same lambda, same q, but the restricted question normalizes I by the entropy of q at decade level
print("LEVEL COHERENCE, valid direction broken by a different normalizer for the restricted question")
p = 0.58
post = np.where(D.ids["decade"] == 196, p / D.Qlev["decade"][196] * D.q, 0.0)
post += np.where(D.year == 2010, (1 - p) / D.Qlev["year"][2010] * D.q, 0.0)
post /= post.sum()
Qd = np.array(list(D.Qlev["decade"].values()))
Hdec = float(-(Qd * np.log2(Qd)).sum())
s = D.Hq / Hdec
lam = 0.3
when = D.ideal(post, lam)[1]
# restricted with rescaled informativeness: ES' = P (s*I + lam) - lam
best, arg = None, None
for L in coarse:
    for nid, P in D._agg(L, post).items():
        v = P * (s * D.I(L, nid) + lam) - lam
        if best is None or v > best:
            best, arg = v, (L, nid, round(P, 3))
print(f"  lam={lam}: 'when?' -> {f(when)}; 'which decade?' scored with I/H(q_decade) (x{s:.2f}) -> {arg}")
