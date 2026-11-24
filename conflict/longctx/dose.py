"""Tier 4 dose-response (PLAN4.md). Needs analysis3_haiku.json, analysis3c_haiku.json, analysis4_haiku.json."""
import json, os, collections
import numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__))
items = json.load(open(os.path.join(HERE, "items3.json")))
def n_blocks(it):  # number of target-relevant blocks (as built in gen_long3.render)
    return (len(it["sources"]) + len(it["notices"]) + int(it["notices"][0]["voided"]) + it["n_reprints"] + (len(it["names"]) - 1)
            + (3 if it["decoy_year"] is not None else 0) + 1 + sum(len(e["amend"]) for e in it["catalogue"].values()) + 1)
R = {}
for f in ("analysis3_haiku.json", "analysis3c_haiku.json", "analysis4_haiku.json", "analysis4b_haiku.json"):
    if os.path.exists(os.path.join(HERE, f)): R.update(json.load(open(os.path.join(HERE, f)))["records"])
rows = []
for k in range(20):
    for key, groups in ((f"t3c-item{k:02d}-long-L0", 1), (f"t4-k2-item{k:02d}-L0", 2), (f"t4-k4-item{k:02d}-L0", 4), (f"t4-k8-item{k:02d}-L0", 8), (f"t4-k16-item{k:02d}-L0", 16), (f"t4-k32-item{k:02d}-L0", 32),
                        (f"t3-item{k:02d}-long-L0", n_blocks(items[k]))):
        if key in R: rows.append((k, groups, R[key]["ideal_hit"], key.split("-")[1] if key.startswith("t4") else ("k1" if key.startswith("t3c") else "scattered")))
by = collections.defaultdict(list)
for k, g, h, lab in rows: by[lab].append(h)
for lab in ("k1", "k2", "k4", "k8", "k16", "k32", "scattered"):
    if by[lab]: print(f"{lab:10s} ideal {sum(by[lab])}/{len(by[lab])}")
def fit(rs):
    x = np.log2([r[1] for r in rs]); y = np.array([r[2] for r in rs], float)
    nll = lambda b: np.sum(np.logaddexp(0, b[0] + b[1] * x)) - np.sum(y * (b[0] + b[1] * x)) + 1e-3 * (b ** 2).sum()
    return minimize(nll, np.zeros(2), method="BFGS").x
b = fit(rows); rng = np.random.default_rng(0); boots = []
for _ in range(2000):
    pick = rng.integers(0, 20, 20); rs = [r for i in pick for r in rows if r[0] == i]; boots.append(fit(rs)[1])
print(f"slope per doubling of groups: {b[1]:.3f}, 95% CI [{np.percentile(boots, 2.5):.3f}, {np.percentile(boots, 97.5):.3f}]; n = {len(rows)}")
print("scattered groups per item: median", int(np.median([n_blocks(it) for it in items])))

from scipy.stats import fisher_exact
lo = [h for _, g, h, lab in rows if lab in ("k1", "k2", "k4", "k8")]; hi = [h for _, g, h, lab in rows if lab in ("k16", "k32")]
if hi: print("K<=8 vs K>=16:", f"{sum(lo)}/{len(lo)} vs {sum(hi)}/{len(hi)}", "Fisher one-sided p =", round(fisher_exact([[sum(hi), len(hi) - sum(hi)], [sum(lo), len(lo) - sum(lo)]], alternative="less")[1], 4))
