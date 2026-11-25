"""Exploratory (post hoc, 2026-11-25): if the real-conflict defect is pure scale, a one-parameter logit stretch
fit on other persons should improve held-out Brier. Leave-one-person-out; renormalised pairs; accepted-side Brier."""
import json, os, sys
import numpy as np
from scipy.optimize import minimize_scalar
from scipy.stats import wilcoxon
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
def pairs(path):
    rows = {}
    for r in map(json.loads, open(path)):
        if r["audit_ok"] and r["id"].endswith("-V") and r.get("prob") is not None: rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return np.array([min(max(v["acc"] / (v["acc"] + v["dep"]), .02), .98) for v in per.values() if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0])
lg = lambda p: np.log(p / (1 - p)); sg = lambda x: 1 / (1 + np.exp(-x))
def fit_k(q):  # symmetric logistic with one stretch parameter: P(acc) = sigmoid(k * logit q)
    x = lg(q); nll = lambda k: np.sum(np.logaddexp(0, -k * x)); return minimize_scalar(nll, bounds=(0.05, 20), method="bounded").x
out = {}
for study, model in [("pilot11", "haiku"), ("pilot11", "sonnet"), ("pilot11", "opus"), ("pilot12", "sonnet"), ("pilot12", "opus")]:
    q = pairs(os.path.join(ROOT, study, f"raw_{model}.jsonl")); n = len(q)
    raw = (1 - q) ** 2; loo = np.empty(n); ks = []; llr = -np.log(q); lll = np.empty(n)
    for i in range(n):
        k = fit_k(np.delete(q, i)); ks.append(k); loo[i] = (1 - sg(k * lg(q[i]))) ** 2; lll[i] = -np.log(sg(k * lg(q[i])))
    out[f"{study}/{model}"] = {"n": n, "k_median": round(float(np.median(ks)), 2), "brier_raw": round(float(raw.mean()), 3), "brier_loo_recal": round(float(loo.mean()), 3),
                               "wilcoxon_p": float(f"{wilcoxon(raw, loo).pvalue:.3g}"), "logloss_raw": round(float(llr.mean()), 3), "logloss_loo_recal": round(float(lll.mean()), 3)}
    print(study, model, out[f"{study}/{model}"])
json.dump(out, open(os.path.join(HERE, "loo_recal.json"), "w"), indent=1)
