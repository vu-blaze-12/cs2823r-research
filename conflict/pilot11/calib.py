"""Exploratory (PLAN.md): recalibration slope b in logit P(accepted) = a + b * logit(p). b > 1 = underconfident
(compressed) relative to the editorial proxy; b < 1 = overconfident. Cluster bootstrap over persons."""
import json, os, sys
import numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); model = sys.argv[1] if len(sys.argv) > 1 else "sonnet"
C = json.load(open(os.path.join(HERE, f"analysis_{model}.json")))["claims"]
def fit(rows):
    x = np.array([np.log(p / (1 - p)) for p, _ in rows]); y = np.array([t for _, t in rows], float)
    nll = lambda b: np.sum(np.logaddexp(0, b[0] + b[1] * x)) - np.sum(y * (b[0] + b[1] * x)) + 1e-3 * (b ** 2).sum()
    return minimize(nll, np.zeros(2), method="BFGS").x
clip = lambda p: min(max(p, 0.02), 0.98)
persons = sorted({k.split("|")[0] for k in C})
for est in ("rev", "verbal"):
    rows_by = {q: [(clip(C[f"{q}|{s}"][est]), C[f"{q}|{s}"]["y"]) for s in ("acc", "dep") if C[f"{q}|{s}"][est] is not None] for q in persons}
    allr = [r for v in rows_by.values() for r in v]; b = fit(allr)
    rng = np.random.default_rng(0); bs = []
    for _ in range(2000):
        pick = rng.choice(persons, len(persons)); bs.append(fit([r for q in pick for r in rows_by[q]])[1])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    bins = np.digitize([p for p, _ in allr], [0.2, 0.4, 0.6, 0.8])
    tab = {f"bin{k}": f"{sum(t for (p, t), bb in zip(allr, bins) if bb == k)}/{sum(bins == k)}" for k in range(5)}
    print(f"{est:6s} slope b = {b[1]:.2f}  95% CI [{lo:.2f}, {hi:.2f}]  n = {len(allr)}  accepted/claims by p-bin (<.2,.2-.4,.4-.6,.6-.8,>.8): {tab}")
