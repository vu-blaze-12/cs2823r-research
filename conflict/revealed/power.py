"""Power study for the revealed-belief test on years-level items.

Items: years 1600-2009 (410 leaves) with decades, centuries, root; uniform prior; normalised I.
Posteriors come from 2-4 independent sources (reliability r, errors = near miss +-1 year w.p. 0.5 else prior draw).
Battery per item: lam in LAMS x allowed sets {all nodes, decade-or-coarser, century-or-coarser} -> 21 problems.
Policies: see POLICIES. For each, report mean true regret, mean eps*, fraction of items with eps* > 1e-6,
and eps*/regret (tightness of the gold-free lower bound).
Run: .venv/bin/python revealed/power.py [n_items]
"""
import sys, json, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from lp import node_matrix, incoherence, mean_regret, es

YEARS = np.arange(1600, 2010); n = len(YEARS)
members, level, names = [np.arange(n)], [3], ["root"]
for c in range(1600, 2010, 100):
    members.append(np.where((YEARS >= c) & (YEARS < c + 100))[0]); level.append(2); names.append(f"{c}s-cent")
for d in range(1600, 2010, 10):
    members.append(np.where((YEARS >= d) & (YEARS < d + 10))[0]); level.append(1); names.append(f"{d}s")
for i, y in enumerate(YEARS):
    members.append(np.array([i])); level.append(0); names.append(str(y))
level = np.array(level)
M = node_matrix(members, n)
q = np.full(n, 1 / n)
info = -np.log2(np.array([q[m].sum() for m in members])) / np.log2(n)
LAMS = [0, 0.25, 0.5, 1, 2, 4, 9]
ALLOWED = {"all": np.arange(len(members)), "decade+": np.where(level >= 1)[0], "century+": np.where(level >= 2)[0]}
PROBLEMS = [(lam, name, A) for lam in LAMS for name, A in ALLOWED.items()]


def post_from(claims, r):
    """Exact posterior over years for independent sources with claims (leaf indices) and reliabilities r."""
    like = np.ones(n)
    for c, ri in zip(claims, r):
        e = np.full(n, 0.5 / n)
        for d in (-1, 1):
            j = c - d
            if 0 <= j < n:
                e[j] += 0.25
        like *= ri * (np.arange(n) == c) + (1 - ri) * e
    P = like * q
    return P / P.sum()


def posterior(rng):
    a = rng.integers(n)
    k = rng.integers(2, 5)
    r = rng.uniform(0.3, 0.9, size=k)
    claims = []
    for ri in r:
        if rng.random() < ri:
            c = a
        elif rng.random() < 0.5:
            c = int(np.clip(a + rng.choice([-1, 1]), 0, n - 1))
        else:
            c = rng.integers(n)
        claims.append(int(c))
    return claims, r, post_from(claims, r)


R_GRID = np.linspace(0.05, 0.95, 7)  # coarse start grid; refined by Nelder-Mead


def charitable_regret(claims, bat, r_lo=0.01, r_hi=0.99):
    """min over reliabilities r in [r_lo, r_hi]^k of the battery's mean regret under P_r (Theta-regret).
    Coarse grid, then Nelder-Mead from the 3 best grid points (regret is piecewise smooth in r)."""
    import itertools
    from scipy.optimize import minimize
    f = lambda r: mean_regret(post_from(claims, np.clip(r, r_lo, r_hi)), M, info, bat)
    scored = []
    for r in itertools.product(R_GRID, repeat=len(claims)):
        v = f(np.array(r))
        if v <= 1e-12:
            return 0.0
        scored.append((v, r))
    scored.sort(key=lambda t: t[0])
    best = scored[0][0]
    for v0, r0 in scored[:3]:
        res = minimize(f, np.array(r0), method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-9, "maxiter": 400})
        best = min(best, res.fun)
        if best <= 1e-12:
            return 0.0
    return best


def ideal(P, lam, A):
    v = es(P, M, info, lam)[A]
    best = v.max()
    cands = A[np.isclose(v, best, atol=1e-12)]
    return int(cands[np.argmax([len(members[c]) for c in cands])])


def p_level_map(P, lam, A):
    """Coarsen-by-lambda heuristic: choose a level from lam, answer the MAP node at that level."""
    lev = 0 if lam < 0.5 else 1 if lam < 2 else 2 if lam < 9 else 3
    cands = A[level[A] >= lev]
    cands = cands[level[cands] == level[cands].min()]
    return int(cands[np.argmax((M @ P)[cands])])


def p_threshold(P, lam, A, tau=0.5):
    """lambda-blind: finest allowed node with posterior >= tau (ties -> highest mass)."""
    pn = M @ P
    ok = A[pn[A] >= tau]
    lv = level[ok].min()
    ok = ok[level[ok] == lv]
    return int(ok[np.argmax(pn[ok])])


def p_tempered(P, lam, A, T=3.0):
    """Coherent but overconfident: ideal under P^T (belief error only)."""
    Q = P ** T; Q /= Q.sum()
    return ideal(Q, lam, A)


def p_noisy(P, lam, A, rng=None, eta=0.2):
    """Ideal, but with prob eta answer a uniformly random allowed node at an adjacent level on the same branch."""
    s = ideal(P, lam, A)
    if rng.random() < eta:
        anc = [j for j in A if set(members[s]) <= set(members[j]) and j != s]
        if anc:
            return int(min(anc, key=lambda j: len(members[j])))
    return s


POLICIES = {"ideal": ideal, "tempered_T3": p_tempered, "coarsen_by_lambda_MAP": p_level_map,
            "threshold_0.5": p_threshold, "noisy_ideal_0.2": p_noisy}


def main(n_items=200, seed=0):
    rng = np.random.default_rng(seed)
    items = [posterior(rng) for _ in range(n_items)]
    out = {}
    for name, pol in POLICIES.items():
        prng = np.random.default_rng(seed + 1)
        regs, epss, chars = [], [], []
        for claims, r, P in items:
            bat = []
            for lam, _, A in PROBLEMS:
                s = pol(P, lam, A, rng=prng) if name.startswith("noisy") else pol(P, lam, A)
                bat.append((lam, A, s))
            regs.append(mean_regret(P, M, info, bat))
            epss.append(incoherence(M, info, bat))
            chars.append(charitable_regret(claims, bat))
        regs, epss, chars = np.array(regs), np.array(epss), np.array(chars)
        out[name] = {"mean_regret": regs.mean(), "mean_charitable_regret": chars.mean(), "mean_eps_free": epss.mean(),
                     "detected_free": float((epss > 1e-6).mean()), "detected_charitable": float((chars > 1e-6).mean()),
                     "charitable_over_regret": float(chars.sum() / max(regs.sum(), 1e-12)),
                     "free_over_regret": float(epss.sum() / max(regs.sum(), 1e-12))}
        o = out[name]
        print(f"{name:24s} regret={o['mean_regret']:.4f} charitable={o['mean_charitable_regret']:.4f} free={o['mean_eps_free']:.4f} | detected: charitable={o['detected_charitable']:.2f} free={o['detected_free']:.2f}", flush=True)
    os.makedirs(os.path.join(os.path.dirname(__file__), "results"), exist_ok=True)
    json.dump(out, open(os.path.join(os.path.dirname(__file__), "results", "power.json"), "w"), indent=1)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 200)
