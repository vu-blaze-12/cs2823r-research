"""Misc: N_L vs the delta->0 limit of S*_lambda; S*_lambda -> root as lambda grows at fixed delta;
I(S) > 1 under a non-uniform q."""
import numpy as np
from common import Dates, year_claim_factor

D = Dates()
f = lambda arg: [(L, nid, round(p, 4)) for _, L, nid, p in arg]
for delta in (1e-2, 1e-4):
    r = 1 - delta ** 3
    post = D.q * year_claim_factor(D, 1969, r, alpha=0.0) * year_claim_factor(D, 1970, r, alpha=0.0)
    post /= post.sum()
    for lam in (0.1, 1.0, 1e3, 1e9):
        print(f"delta={delta:g} lam={lam:g}: S*={f(D.ideal(post, lam)[1])}")
print("Logical standard: L = {1969, 1970}, N_L = century 1900s. lim_{delta->0} S*_lam is a (tied) year for small lam,")
print("the century for moderate lam, and for any fixed delta S*_lam = root once lam is large enough.")

# I(S) > 1 when q is non-uniform
q = np.array([0.97] + [0.01] * 3)
H = -(q * np.log2(q)).sum()
print("non-uniform q:", q, " I(rare leaf) =", -np.log2(0.01) / H)
