"""Proposition 9(b) check: a calibrated forecaster q scored against an adjudicator who COMMITS to the more likely claim
after combining the same documents with a private Gaussian log-likelihood ratio s (s|T=1 ~ N(mu, 2mu), s|T=0 ~ N(-mu, 2mu)).
E = 1[logit q + s > 0]. Reports the population logistic slope (symmetric design, empirical q of each model, Pilot 11+15
pooled plain) and the adjudicator's accuracy P(E = T), as functions of mu."""
import json, os, sys
import numpy as np
from scipy.stats import norm
from scipy.optimize import minimize_scalar
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
def qs_of(model):
    out = []
    for path, suf in ((os.path.join(ROOT, "pilot11", f"raw_{model}.jsonl"), "-V"), (os.path.join(ROOT, "pilot15", f"raw_{model}.jsonl"), "-plain")):
        rows = {}
        for r in map(json.loads, open(path)):
            if r["audit_ok"] and r.get("prob") is not None and r["id"].endswith(suf): rows.setdefault(r["id"], r["prob"])
        per = {}
        for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
        out += [min(max(v["acc"] / (v["acc"] + v["dep"]), .02), .98) for v in per.values() if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0]
    return np.array(out)
lg = lambda p: np.log(p / (1 - p))
def pop(q, mu):
    l = lg(q); sd = np.sqrt(2 * mu)
    pE = q * norm.cdf((l + mu) / sd) + (1 - q) * norm.cdf((l - mu) / sd)
    acc = np.mean(q * norm.cdf((l + mu) / sd) + (1 - q) * (1 - norm.cdf((l - mu) / sd)))
    x = np.r_[l, -l]; w = np.r_[pE, 1 - pE]
    b = minimize_scalar(lambda b: np.sum(np.logaddexp(0, b * x)) - np.sum(w * b * x), bounds=(0, 50), method="bounded").x
    return b, acc, np.mean(np.maximum(q, 1 - q))
res = {}
for model in ("sonnet", "opus"):
    q = qs_of(model); res[model] = []
    for mu in (0.05, 0.1, 0.25, 0.5, 1, 2, 4, 8, 16):
        b, acc, fa = pop(q, mu); res[model].append({"mu": mu, "slope": round(float(b), 2), "editor_accuracy": round(float(acc), 3), "forecaster_accuracy": round(float(fa), 3)})
    print(model, len(q), res[model])
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "committing_adjudicator.json"), "w"), indent=1)
