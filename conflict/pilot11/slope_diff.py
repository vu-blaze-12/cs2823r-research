"""Exploratory (review response): paired person-cluster bootstrap of recalibration-slope differences between models
(verbal arm, Pilots 11/11b). Same 40 persons for all models."""
import json, os
import numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__))
gold = json.load(open(os.path.join(HERE, "gold.json"))); qids = sorted({g["qid"] for g in gold})
clip = lambda p: min(max(p, 0.02), 0.98)
def load(m):
    out = {}
    for r in map(json.loads, open(os.path.join(HERE, f"raw_{m}.jsonl"))):
        if r["audit_ok"] and r["id"].endswith("-V") and r["prob"] is not None:
            _, q, s, _ = r["id"].split("-"); out[(q, s)] = clip(r["prob"])
    return out
def fit(rows):
    x = np.array([np.log(p / (1 - p)) for p, _ in rows]); y = np.array([t for _, t in rows], float)
    nll = lambda b: np.sum(np.logaddexp(0, b[0] + b[1] * x)) - np.sum(y * (b[0] + b[1] * x)) + 1e-3 * (b ** 2).sum()
    return minimize(nll, np.zeros(2), method="BFGS").x[1]
V = {m: load(m) for m in ("haiku", "sonnet", "opus")}
rows = lambda m, qs: [(V[m][(q, s)], int(s == "acc")) for q in qs for s in ("acc", "dep") if (q, s) in V[m]]
rng = np.random.default_rng(0); B = 2000
for a, b in (("sonnet", "haiku"), ("opus", "sonnet"), ("opus", "haiku")):
    d0 = fit(rows(a, qids)) - fit(rows(b, qids)); ds = []
    for _ in range(B):
        qs = list(rng.choice(qids, len(qids))); ds.append(fit(rows(a, qs)) - fit(rows(b, qs)))
    print(f"slope({a}) - slope({b}) = {d0:+.2f}  95% CI [{np.percentile(ds, 2.5):+.2f}, {np.percentile(ds, 97.5):+.2f}]")
