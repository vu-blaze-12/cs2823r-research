"""Post hoc robustness check (written after Pilot 24's analysis, prompted by the Pilot 26 dry run): Pilot 24's primary contrast
with equal sample counts, i.e. anonymised mean of a1, a2 vs named mean of Pilot 23 r1, r2 (and, separately, of every named pair)."""
import json, os, itertools
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
src = open(os.path.join(HERE, "analyze.py")).read().split("named, anon = simulate() if SIM else load()")[0]
ns = {"__file__": os.path.join(HERE, "analyze.py")}; import sys; sys.argv = ["x"]; exec(src, ns)
named, anon = ns["load"](); slope, mean_q = ns["slope"], None
lg, sg = ns["lg"], ns["sg"]
def mq(samples, P):
    L = np.array([[lg(s[p]) for s in samples] for p in P]); return np.clip(sg(L.mean(1)), .02, .98)
P = sorted(set.intersection(*map(set, named + anon[1:])))
xa = mq(anon[1:], P); out = {"persons": len(P), "anon_a1a2": round(float(slope(xa)), 3), "pairs": {}}
for i, j in itertools.combinations(range(4), 2):
    xn = mq([named[i], named[j]], P); d = slope(xa) - slope(xn); rng = np.random.default_rng(31); ds = []
    for _ in range(4000):
        k = rng.integers(0, len(P), len(P)); ds.append(slope(xa[k]) - slope(xn[k]))
    out["pairs"][f"r{i}r{j}"] = {"named": round(float(slope(xn)), 3), "diff": round(float(d), 3), "ci95": [round(float(c), 3) for c in np.percentile(ds, [2.5, 97.5])], "p_one_sided": round(float((np.array(ds) <= 0).mean()), 4)}
json.dump(out, open(os.path.join(HERE, "sensitivity_2v2.json"), "w"), indent=1); print(json.dumps(out, indent=1))
