"""Pilot 12 pre-registered analysis (PLAN.md). Usage: analyze.py <model>. Pairs with ../pilot11/raw_<model>.jsonl."""
import json, os, sys
import numpy as np
from scipy.stats import wilcoxon, spearmanr
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); P11 = os.path.join(HERE, "..", "pilot11"); model = sys.argv[1]
sys.argv = [sys.argv[0]]
src = open(os.path.join(P11, "rule_margin.py")).read().split('print("persons with')[0]
ns = {"__file__": os.path.join(P11, "rule_margin.py")}; exec(src, ns); M = ns["M"]; qids = ns["qids"]
def load(path, pfx):
    out = {}
    for r in map(json.loads, open(path)):
        if r["audit_ok"] and r["id"].endswith("-V") and r["prob"] is not None:
            _, q, side, _ = r["id"].split("-"); out[(q, side)] = r["prob"]
    return out
v11, v12 = load(os.path.join(P11, f"raw_{model}.jsonl"), "p11"), load(os.path.join(HERE, f"raw_{model}.jsonl"), "p12")
keys = [k for k in v11 if k in v12]
y = {k: int(k[1] == "acc") for k in keys}
e11 = [(v11[k] - y[k]) ** 2 for k in keys]; e12 = [(v12[k] - y[k]) ** 2 for k in keys]
def spear(v):
    xs, ys = [], []
    for q in qids:
        if M[q] is not None and (q, "acc") in v and (q, "dep") in v: xs.append(M[q]); ys.append(v[(q, "acc")] - v[(q, "dep")])
    r = spearmanr(xs, ys); return round(r.statistic, 3), round(r.pvalue / 2 if r.statistic > 0 else 1 - r.pvalue / 2, 4), len(xs)
clip = lambda p: min(max(p, 0.02), 0.98)
def slope(v):
    rows = [(clip(v[(q, s)]), int(s == "acc"), q) for q in qids for s in ("acc", "dep") if (q, s) in v]
    def fit(rs):
        x = np.array([np.log(p / (1 - p)) for p, _, _ in rs]); t = np.array([b for _, b, _ in rs], float)
        nll = lambda b: np.sum(np.logaddexp(0, b[0] + b[1] * x)) - np.sum(t * (b[0] + b[1] * x)) + 1e-3 * (b ** 2).sum()
        return minimize(nll, np.zeros(2), method="BFGS").x[1]
    by = {q: [r for r in rows if r[2] == q] for q in qids}; rng = np.random.default_rng(0)
    bs = [fit([r for q in rng.choice(qids, len(qids)) for r in by[q]]) for _ in range(2000)]
    return round(fit(rows), 2), [round(np.percentile(bs, 2.5), 2), round(np.percentile(bs, 97.5), 2)]
out = {"model": model, "paired_claims": len(keys),
       "t1_brier": {"p11": round(float(np.mean(e11)), 4), "p12": round(float(np.mean(e12)), 4), "wilcoxon_two_sided_p": round(float(wilcoxon(e11, e12).pvalue), 4)},
       "t2_track_record_use": {"p11_spearman_p_n": spear(v11), "p12_spearman_p_one_sided_n": spear(v12)},
       "t3_slope": {"p11": slope(v11), "p12": slope(v12)}}
json.dump(out, open(os.path.join(HERE, f"analysis_{model}.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
