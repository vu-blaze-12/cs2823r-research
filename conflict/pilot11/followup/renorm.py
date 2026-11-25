"""Exploratory robustness check (written 2026-11-25, after Pilot 11/11b results were known).
Concern: the verbal question asks P(born in year X), so a model may keep mass on 'neither listed year'.
Editors' accepted value is, by construction of the census, always one of the two shown. Open-world mass
then makes the model look underconfident relative to editors even if it is calibrated about the pair.
Check: renormalise each person's pair, q_A = p_A / (p_A + p_B), and refit the recalibration slope on the
accepted claim only (one row per person, so no within-person duplication)."""
import json, os, sys
import numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); P11 = os.path.dirname(HERE)
def load(model):
    rows = {}
    for r in map(json.loads, open(os.path.join(P11, f"raw_{model}.jsonl"))):
        if r["audit_ok"] and r["id"].endswith("-V") and r.get("prob") is not None:
            rows.setdefault(r["id"], r)           # earliest kept (file is already deduped)
    pairs = {}
    for i, r in rows.items():
        q, side = i.split("-")[1], i.split("-")[2]
        pairs.setdefault(q, {})[side] = r["prob"]
    return {q: v for q, v in pairs.items() if "acc" in v and "dep" in v}
lg = lambda p: np.log(p / (1 - p)); clip = lambda p: min(max(p, 0.02), 0.98)
def fit(x, y):
    nll = lambda b: np.sum(np.logaddexp(0, b[0] + b[1] * x)) - np.sum(y * (b[0] + b[1] * x)) + 1e-3 * (b ** 2).sum()
    return minimize(nll, np.zeros(2), method="BFGS").x
def slope_ci(xy_by_person, B=2000):
    ks = list(xy_by_person); rng = np.random.default_rng(0)
    def f(keys):
        xs = np.array([x for k in keys for x, _ in xy_by_person[k]]); ys = np.array([y for k in keys for _, y in xy_by_person[k]], float)
        return fit(xs, ys)[1]
    b = f(ks); bs = [f([ks[i] for i in rng.integers(0, len(ks), len(ks))]) for _ in range(B)]
    return b, np.percentile(bs, [2.5, 97.5])
out = {}
for model in sys.argv[1:] or ["haiku", "sonnet", "opus"]:
    pr = load(model); s = np.array([v["acc"] + v["dep"] for v in pr.values()])
    # (a) original: both claims, raw p (as in the paper)
    raw = {q: [(lg(clip(v["acc"])), 1), (lg(clip(v["dep"])), 0)] for q, v in pr.items()}
    # (b) renormalised pair: q_acc = p_acc/(p_acc+p_dep); both claims, q_dep = 1 - q_acc (symmetric -> intercept 0)
    ren = {}
    for q, v in pr.items():
        t = v["acc"] + v["dep"]
        if t <= 0: continue
        qa = clip(v["acc"] / t); ren[q] = [(lg(qa), 1), (lg(1 - qa), 0)]
    b0, ci0 = slope_ci(raw); b1, ci1 = slope_ci(ren)
    out[model] = {"persons": len(pr), "mean_sum": round(float(s.mean()), 3), "median_sum": round(float(np.median(s)), 3),
                  "share_sum_lt_0.9": round(float((s < 0.9).mean()), 3),
                  "slope_raw": [round(b0, 2), [round(c, 2) for c in ci0]], "slope_renormalised": [round(b1, 2), [round(c, 2) for c in ci1]],
                  "mean_q_acc": round(float(np.mean([v["acc"] / (v["acc"] + v["dep"]) for v in pr.values() if v["acc"] + v["dep"] > 0])), 3)}
    print(model, out[model])
json.dump(out, open(os.path.join(HERE, "renorm.json"), "w"), indent=1)
