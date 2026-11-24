"""Pre-registered analysis for pilot 6 (PLAN.md). Needs raw_sonnet.jsonl from ../pilot/collect.py.
Invalid (parse failure) counts as non-ideal with regret ES* + lam."""
import json, os, sys
import numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot3")); sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
from gen import posterior
from items import Mmat, INFO, NAMES, ALLOWED
IDX = {nm: j for j, nm in enumerate(NAMES)}; A = ALLOWED["year"]
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold.json")))}
rows = [json.loads(l) for l in open(os.path.join(HERE, "raw_sonnet.jsonl"))]
rows = [r for r in rows if r["audit_ok"]]
recs = []
for r in rows:
    g = gold[r["id"]]; v = (Mmat @ posterior(g["item_spec"])) * (INFO + g["lam"]) - g["lam"]
    hit = r["node"] in g["ideal"] if r["node"] else False
    reg = float(v[A].max() - (v[IDX[r["node"]]] if r["node"] else -g["lam"]))
    recs.append((r["id"], np.log10(g["margin"] + 1e-4), hit, reg, tuple(g["bin"])))


def fit(rs):
    x = np.array([r[1] for r in rs]); y = np.array([r[2] for r in rs], float)
    nll = lambda b: np.sum(np.logaddexp(0, b[0] + b[1] * x)) - np.sum(y * (b[0] + b[1] * x)) + 1e-3 * (b ** 2).sum()
    return minimize(nll, np.zeros(2), method="BFGS").x


b = fit(recs)
items = sorted({r[0] for r in recs}); rng = np.random.default_rng(0); boots = []
for _ in range(2000):
    pick = rng.choice(items, len(items)); rs = [r for it in pick for r in recs if r[0] == it]
    boots.append(fit(rs)[1])
lo, hi = np.percentile(boots, [2.5, 97.5])
out = {"n": len(recs), "invalid": sum(r["node"] is None for r in rows), "slope_log10_margin": round(float(b[1]), 3), "slope_95ci": [round(lo, 3), round(hi, 3)], "bands": {}}
for band in sorted({r[4] for r in recs}):
    rs = [r for r in recs if r[4] == band]; miss = [r[3] for r in rs if not r[2]]
    out["bands"][str(band)] = {"ideal": f"{sum(r[2] for r in rs)}/{len(rs)}", "mean_regret_given_miss": round(float(np.mean(miss)), 4) if miss else None}
json.dump(out, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
