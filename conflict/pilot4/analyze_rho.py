"""Exploratory refinement of analyze.py (not pre-registered): allow 'both sources wrong' mass rho spread uniformly
over 1600-1999. Belief = (1-rho)*[s*1{y_a} + (1-s)*1{y_b}] + rho*uniform. Feasible (s, rho) sets per duel."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
from items import Mmat, INFO, NAMES, ALLOWED, YEARS
IDX = {nm: j for j, nm in enumerate(NAMES)}; A = ALLOWED["year"]
res = json.load(open(os.path.join(HERE, "analysis.json")))
S = np.linspace(0, 1, 201); RHO = np.concatenate([np.linspace(0, 0.1, 41), np.linspace(0.12, 0.5, 20)])
U = np.full(len(YEARS), 1 / len(YEARS))
out = {}
for k, v in res["duels"].items():
    ans = [(int(L[1:]), IDX[n]) for L, n in v["answers"].items()]
    feas = []
    for rho in RHO:
        for s in S:
            P = (1 - rho) * (s * (np.arange(len(YEARS)) == v["year_a"] - 1600) + (1 - s) * (np.arange(len(YEARS)) == v["year_b"] - 1600)) + rho * U
            ok = True
            for lam, j in ans:
                e = (Mmat @ P) * (INFO + lam) - lam
                if e[A].max() - e[j] > 1e-9: ok = False; break
            if ok: feas.append((s, rho))
    if feas:
        f = np.array(feas)
        out[k] = {"coherent": True, "s": [float(f[:, 0].min()), float(f[:, 0].max())], "rho": [float(f[:, 1].min()), float(f[:, 1].max())]}
    else:
        out[k] = {"coherent": False}
json.dump(out, open(os.path.join(HERE, "analysis_rho.json"), "w"), indent=1)
inc = [k for k, x in out.items() if not x["coherent"]]
print("incoherent under extended family:", len(inc), inc)
for k, x in sorted(out.items()):
    if x["coherent"]: print(f"{k:22s} s∈[{x['s'][0]:.2f},{x['s'][1]:.2f}]  rho∈[{x['rho'][0]:.3f},{x['rho'][1]:.3f}]")
