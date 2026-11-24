"""Does adding a very large penalty (lambda = 99) to the battery expose lambda-blind policies? (NOTES §3d)"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import power as pw

def run(lams, n_items=40, seed=0):
    pw.PROBLEMS[:] = [(lam, name, A) for lam in lams for name, A in pw.ALLOWED.items()]
    rng = np.random.default_rng(seed)
    items = [pw.posterior(rng) for _ in range(n_items)]
    for name in ("ideal", "threshold_0.5", "coarsen_by_lambda_MAP"):
        pol = pw.POLICIES[name]
        ch = []
        for claims, r, P in items:
            bat = [(lam, A, pol(P, lam, A)) for lam, _, A in pw.PROBLEMS]
            ch.append(pw.charitable_regret(claims, bat))
        ch = np.array(ch)
        print(f"  {name:24s} charitable={ch.mean():.4f} detected={np.mean(ch > 1e-6):.2f}", flush=True)

print("lambda grid without 99:"); run([0, 0.25, 0.5, 1, 2, 4, 9])
print("lambda grid with 99:"); run([0, 0.25, 0.5, 1, 2, 4, 9, 99])
