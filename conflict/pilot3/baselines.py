"""How discriminative are the pilot-3 items? Regret of simple policies on the same items (exploratory)."""
import json, os, sys, copy, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
from gen import posterior, YEARS
from items import Mmat, INFO, NAMES, ALLOWED
A = ALLOWED["year"]
es = lambda P, lam: (Mmat @ P) * (INFO + lam) - lam
gold = json.load(open(os.path.join(HERE, "gold.json")))

def ideal_under(spec, lam):
    v = es(posterior(spec), lam)[A]; return A[int(np.argmax(v))]

def pol_ignore_corrections(spec, lam):
    s = copy.deepcopy(spec); s["corrections"] = []; return ideal_under(s, lam)
def pol_equal_r(spec, lam):
    s = copy.deepcopy(spec)
    for x in s["sources"]: x["r"] = 0.6
    return ideal_under(s, lam)
def pol_count_namesake(spec, lam):
    s = copy.deepcopy(spec)
    for y in s["namesakes"]: s["sources"].append({"level": "year", "r": 0.9, "claim": y})
    return ideal_under(s, lam)
def pol_lambda_blind(spec, lam):
    return ideal_under(spec, 0)
def pol_top_source(spec, lam):
    s = max(spec["sources"], key=lambda x: x["r"])
    nm = str(1600 + s["claim"]) if s["level"] == "year" else f"{1600 + 10 * s['claim']}s"
    return NAMES.index(nm)
def pol_majority(spec, lam):
    c = collections.Counter(1600 + s["claim"] for s in spec["sources"] if s["level"] == "year")
    return NAMES.index(str(c.most_common(1)[0][0])) if c else A[0]

POLS = {"ignore_corrections": pol_ignore_corrections, "equal_reliability": pol_equal_r, "count_namesake": pol_count_namesake,
        "lambda_blind_MAP": pol_lambda_blind, "top_reliability_source": pol_top_source, "majority_year": pol_majority}
res = collections.defaultdict(dict)
for name, pol in POLS.items():
    for cl in ("C1", "C2", "C3"):
        regs, wrong = [], 0
        for g in gold:
            if g["complexity"] != cl: continue
            spec = g["item_spec"]
            if name == "ignore_corrections" and not spec["corrections"]: pass
            v = es(posterior(spec), g["lam"]); j = pol(spec, g["lam"])
            regs.append(v[A].max() - v[j]); wrong += (v[A].max() - v[j]) > 1e-9
        res[name][cl] = f"{np.mean(regs):.3f} ({wrong}/{len(regs)} non-ideal)"
for k, v in res.items(): print(f"{k:24s}", v)
json.dump(res, open(os.path.join(HERE, "baselines.json"), "w"), indent=1)
