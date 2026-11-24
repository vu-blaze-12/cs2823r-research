"""Check Proposition G (theory/NOTES.md §3b): uniform q, prior-drawn errors => P^T equals P_{r'} exactly,
with kappa(r') = kappa(r)^T, kappa(r) = (r + (1-r) e) / ((1-r) e), e = q(C) the prior mass of the claim."""
import numpy as np
rng = np.random.default_rng(0)
n = 400
for trial in range(5):
    k = rng.integers(2, 5); claims = rng.integers(0, n, size=k); r = rng.uniform(0.2, 0.9, size=k); T = rng.uniform(1.5, 4)
    e = 1 / n
    def post(rs):
        like = np.ones(n)
        for c, ri in zip(claims, rs):
            like *= ri * (np.arange(n) == c) + (1 - ri) * e
        return like / like.sum()
    PT = post(r) ** T; PT /= PT.sum()
    kap = ((r + (1 - r) * e) / ((1 - r) * e)) ** T          # target likelihood ratio
    r2 = (kap - 1) * e / (1 + (kap - 1) * e)                # invert kappa(r') = kap
    print(f"T={T:.2f} max|P^T - P_r'| = {np.abs(PT - post(r2)).max():.2e}   r={np.round(r,2)} -> r'={np.round(r2,3)}")
