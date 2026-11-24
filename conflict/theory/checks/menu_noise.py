"""Binary-menu elicitation under random-utility (logit) choice noise.
A subject with belief p answers N at penalty lam w.p. sigma((p*I - lam*(1-p)) / tau). Threshold-count estimator:
k = #N answers over thresholds T, estimate = midpoint of [T_k, T_{k+1}]. Question: does noise bias it toward the grid center,
mimicking 'compressed' beliefs? And does a pooled-tau logit MLE remove the bias?"""
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
T = np.array([0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 0.9]); E = np.r_[0, T, 1]; I = 1.0
LAM = I * T / (1 - T)
rng = np.random.default_rng(0)
ps = np.linspace(0.05, 0.95, 19)


def sim(p, tau, n):
    pr = expit((p * I - LAM * (1 - p)) / tau) if tau > 0 else (p * I - LAM * (1 - p) > 0).astype(float)
    return rng.random((n, len(T))) < pr


def mle_pooled(D, tau0=0.2):
    """D: list of (n_items, 7) bool arrays per item -> per-item p and a shared tau."""
    m = len(D)
    def nll(z):
        tau = np.exp(z[0]); p = expit(z[1:])
        u = (p[:, None] * I - LAM[None] * (1 - p[:, None])) / tau
        y = np.array(D, float)
        return -(y * np.log(expit(u) + 1e-12) + (1 - y) * np.log(expit(-u) + 1e-12)).sum()
    z = minimize(nll, np.r_[np.log(tau0), np.zeros(m)], method="L-BFGS-B").x
    return expit(z[1:]), np.exp(z[0])


print("tau  | slope of k-midpoint estimate on true p (1 = unbiased; <1 = compressed) | mean |err| | pooled-MLE slope, tau_hat")
for tau in (0.0, 0.05, 0.1, 0.2, 0.4):
    est, mle, taus = [], [], []
    for rep in range(200):
        D = [sim(p, tau, 1)[0] for p in ps]
        k = np.array([d.sum() for d in D]); est.append((E[k] + E[k + 1]) / 2)
        if rep < 40:
            ph, th = mle_pooled(D); mle.append(ph); taus.append(th)
    est = np.array(est); mle = np.array(mle)
    sl = np.polyfit(np.tile(ps, len(est)), est.ravel(), 1)[0]
    sl2 = np.polyfit(np.tile(ps, len(mle)), mle.ravel(), 1)[0]
    print(f"{tau:4.2f} | {sl:5.2f} | {np.abs(est - ps).mean():.3f} | {sl2:5.2f}, {np.median(taus):.3f}")
