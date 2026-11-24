"""Could choice noise explain Pilot 4's 'compressed' credibility (P(winner) ~ 0.85-0.93) for a subject whose true belief
is near-certain? Commit-vs-century decision per lambda, fresh sample each: commit w.p. sigma((1+lam)(p - t_lam)/tau).
For each tau: rate of non-monotone patterns across the 5 lambdas and the revealed bracket for true p in {0.97, 0.99}.
Sonnet observed 1/30 model-free incoherent duels (an upper bound on non-monotone patterns attributable to noise)."""
import numpy as np
from scipy.special import expit
LAM = np.array([0, 1, 2, 4, 9]); T = (0.23 + LAM) / (1 + LAM)
rng = np.random.default_rng(1)
def pattern(p, tau, n=20000):
    pr = expit((1 + LAM) * (p - T) / tau); return rng.random((n, 5)) < pr
print("tau   | P(non-monotone) at p=.97 / .99 | P(revealed P(winner) < 0.92, i.e. no commit at lam=9) at p=.97 / .99")
for tau in (0.01, 0.03, 0.05, 0.1, 0.2, 0.3):
    r = []
    for p in (0.97, 0.99):
        X = pattern(p, tau)
        k = X.sum(1); mono = np.array([x[:kk].all() and not x[kk:].any() for x, kk in zip(X[:4000], k[:4000])])
        r.append((1 - mono.mean(), 1 - X[:, 4].mean()))
    print(f"{tau:4.2f}  | {r[0][0]:.3f} / {r[1][0]:.3f} | {r[0][1]:.3f} / {r[1][1]:.3f}")
