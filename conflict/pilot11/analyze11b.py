"""Follow-up 11b (PLAN.md): verbal-only metrics per model. Usage: analyze11b.py <model> (raw_<model>.jsonl from collect.py)."""
import json, os, sys
import numpy as np
from scipy.stats import binomtest
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); model = sys.argv[1]
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold.json")))}
rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["id"].endswith("-V")}
qids = sorted({g["qid"] for g in gold.values()})
V = {(q, s): (rows.get(f"p11-{q}-{s}-V") or {}).get("prob") for q in qids for s in ("acc", "dep")}
pairs = [(V[(q, "acc")], V[(q, "dep")]) for q in qids if V[(q, "acc")] is not None and V[(q, "dep")] is not None]
pos = sum(a > d for a, d in pairs); neg = sum(a < d for a, d in pairs)
cl = [((V[(q, s)]), int(s == "acc"), q) for q in qids for s in ("acc", "dep") if V[(q, s)] is not None]
brier = float(np.mean([(p - y) ** 2 for p, y, _ in cl]))
clip = lambda p: min(max(p, 0.02), 0.98)
def fit(rs):
    x = np.array([np.log(clip(p) / (1 - clip(p))) for p, _, _ in rs]); y = np.array([t for _, t, _ in rs], float)
    nll = lambda b: np.sum(np.logaddexp(0, b[0] + b[1] * x)) - np.sum(y * (b[0] + b[1] * x)) + 1e-3 * (b ** 2).sum()
    return minimize(nll, np.zeros(2), method="BFGS").x[1]
by = {q: [r for r in cl if r[2] == q] for q in qids}; rng = np.random.default_rng(0)
bs = [fit([r for q in rng.choice(qids, len(qids)) for r in by[q]]) for _ in range(2000)]
out = {"model": model, "verbal_parsed": f"{len(cl)}/80", "discrimination": {"A_gt_D": pos, "A_lt_D": neg, "ties": len(pairs) - pos - neg,
       "p_one_sided": round(binomtest(pos, pos + neg, .5, alternative="greater").pvalue, 5) if pos + neg else None},
       "brier": round(brier, 4), "recal_slope": round(fit(cl), 2), "slope_CI": [round(np.percentile(bs, 2.5), 2), round(np.percentile(bs, 97.5), 2)],
       "sum_gt_1.05": f"{sum(a + d > 1.05 for a, d in pairs)}/{len(pairs)}"}
print(json.dumps(out, indent=1))
