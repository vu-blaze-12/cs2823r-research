"""Proposition (proxy attenuation). Let T be the true claim of a two-claim conflict, D the documents shown,
q = q(D) a forecast with P(T = A | q) = q (calibrated, possibly with less information than editors), and
E the editor-accepted claim. If editor errors are independent of D given T, with accuracy r_T >= 1/2... (here r
symmetric for simplicity), then P(E = A | q) = (1 - r) + (2r - 1) q and
   d logit P(E=A|q) / d logit q = s (1/4 - u^2) / (1/4 - s^2 u^2) <= s = 2r - 1 <= 1,  u = q - 1/2.
So the calibration curve against E is never steeper than the diagonal: a recalibration slope > 1 against
editors cannot come from (i) editors having extra evidence or (ii) editor errors independent of the shown
documents. It requires underconfidence about T, or editor errors that follow the shown documents.

Checks: (1) the derivative bound on a grid; (2) the population logistic-MLE slope under the null for the
empirical forecast distributions of each model (renormalised pairs, pilot11/followup/renorm.py) and
r in [0.5, 1]; (3) Monte Carlo p-value of the observed slope under the least favourable null (r = 1)."""
import json, os, sys
import numpy as np
from scipy.optimize import minimize
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.argv = [sys.argv[0]]; ns = {"__file__": os.path.join(ROOT, "pilot11", "followup", "renorm.py")}
exec(open(os.path.join(ROOT, "pilot11", "followup", "renorm.py")).read().split("out = {}")[0], ns)
load, lg, clip, fit = ns["load"], ns["lg"], ns["clip"], ns["fit"]
# (1) derivative bound
worst = 0
for s in np.linspace(0, 1, 201):
    u = np.linspace(-0.4999, 0.4999, 2001); d = s * (0.25 - u**2) / (0.25 - s**2 * u**2)
    worst = max(worst, float((d - s).max()))
print(f"(1) max over grid of [derivative - s] = {worst:.2e} (<= 0 up to float error)")
# (1b) asymmetric accuracies r0 != r1 (r0 + r1 >= 1): slope of logit Q in logit q must be <= 1
worst_a = 0.0; q = np.linspace(1e-4, 1 - 1e-4, 4001)
for r0 in np.linspace(0, 1, 101):
    for r1 in np.linspace(0, 1, 101):
        if r0 + r1 < 1: continue
        Q = r1 * q + (1 - r0) * (1 - q); c = r0 + r1 - 1
        with np.errstate(divide="ignore", invalid="ignore"):
            d = np.where(Q * (1 - Q) > 0, c * q * (1 - q) / (Q * (1 - Q)), 0.0)
        worst_a = max(worst_a, float(np.nanmax(d)))
print(f"(1b) asymmetric grid: max logit-slope = {worst_a:.6f} (<= 1)")
def pop_slope(q, pE):  # expected-likelihood logistic MLE on both claims (symmetric design)
    x = np.concatenate([lg(q), lg(1 - q)]); w = np.concatenate([pE, 1 - pE])
    nll = lambda b: np.sum(np.logaddexp(0, b[0] + b[1] * x)) - np.sum(w * (b[0] + b[1] * x))
    return minimize(nll, np.array([0.0, 1.0]), method="BFGS").x[1]
res = {}
for model in ("haiku", "sonnet", "opus"):
    pr = load(model)
    q = np.array([clip(v["acc"] / (v["acc"] + v["dep"])) for v in pr.values() if v["acc"] + v["dep"] > 0])
    # treat each person's forecast for a random-labelled claim; under the null P(E = acc-side | q) depends on q only
    null = {r: round(float(pop_slope(q, (1 - r) + (2 * r - 1) * q)), 3) for r in (0.5 + 1e-6, 0.6, 0.7, 0.8, 0.9, 1.0)}
    obs = fit(np.concatenate([lg(q), lg(1 - q)]), np.concatenate([np.ones(len(q)), np.zeros(len(q))]))[1]
    rng = np.random.default_rng(1); sims = []
    for _ in range(4000):          # r = 1: the outcome on each person's pair is Bernoulli(q)
        e = rng.random(len(q)) < q
        x = np.concatenate([lg(q), lg(1 - q)]); y = np.concatenate([e, ~e]).astype(float)
        sims.append(fit(x, y)[1])
    p = float(np.mean(np.array(sims) >= obs))
    res[model] = {"n_persons": int(len(q)), "null_population_slope_by_r": {f"{k:.1f}": v for k, v in null.items()},
                  "observed_slope": round(float(obs), 2), "mc_p_value_r1": round(p, 4), "null_slope_95pct": round(float(np.percentile(sims, 95)), 2)}
    print(model, res[model])
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "proxy_slope.json"), "w"), indent=1)
