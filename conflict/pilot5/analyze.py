"""Pre-registered analysis for pilot 3 (pilot3/PLAN.md).
Usage: ../.venv/bin/python analyze.py   (expects raw_sonnet.jsonl and raw_haiku.jsonl from ../pilot/collect.py)
Off-menu does not arise (single year question; all nodes allowed). Invalid (parse fail) = wrong (-lam)."""
import json, os, sys, collections, copy
import numpy as np
from scipy.sparse import csr_matrix
from scipy.stats import spearmanr
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot3")); sys.path.insert(0, os.path.join(HERE, "..", "pilot")); sys.path.insert(0, os.path.join(HERE, "..", "revealed"))
from gen import posterior
from items import Mmat, INFO, NAMES, MEMBERS, ALLOWED
from lp import incoherence
IDX = {nm: j for j, nm in enumerate(NAMES)}
SM = csr_matrix(Mmat); A = ALLOWED["year"]
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold.json")))}
es = lambda P, lam: (Mmat @ P) * (INFO + lam) - lam
RGRID = [0.01, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99]


def relation(j, ideal_ids):
    S = set(MEMBERS[j])
    if j in ideal_ids: return "ideal"
    rels = [("overclaim" if S < set(MEMBERS[i]) else "underclaim" if S > set(MEMBERS[i]) else "misresolution" if not S & set(MEMBERS[i]) else "other") for i in ideal_ids]
    for k in ("overclaim", "underclaim", "misresolution"):
        if k in rels: return k
    return rels[0]


def charitable(spec, bat):
    """min over all source and correction reliabilities of mean battery regret; coordinate descent from the stated r."""
    def f(s):
        P = posterior(s)
        return float(np.mean([es(P, lam)[A].max() - es(P, lam)[j] for lam, j in bat]))
    s = copy.deepcopy(spec); best = f(s)
    slots = [("sources", i) for i in range(len(s["sources"]))] + [("corrections", i) for i in range(len(s["corrections"]))]
    for _ in range(4):
        improved = False
        for kind, i in slots:
            cur = s[kind][i]["r"]
            for r in RGRID:
                s[kind][i]["r"] = r
                v = f(s)
                if v < best - 1e-12:
                    best, cur, improved = v, r, True
            s[kind][i]["r"] = cur
            if best <= 1e-12: return 0.0
        if not improved: break
    return best


out = {}
for model in ("sonnet", "haiku"):
    path = os.path.join(HERE, f"raw_{model}.jsonl")
    if not os.path.exists(path): continue
    rows = [json.loads(l) for l in open(path)]
    rows = [r for r in rows if r["audit_ok"]]
    per = []
    for r in rows:
        g = gold[r["id"]]; P = posterior(g["item_spec"]); v = es(P, g["lam"]); best = v[A].max()
        if r["node"] is None:
            per.append(dict(id=r["id"], cl=g["complexity"], item=g["item"], lam=g["lam"], node=None, regret=float(best + g["lam"]), rel="INVALID"))
        else:
            j = IDX[r["node"]]
            per.append(dict(id=r["id"], cl=g["complexity"], item=g["item"], lam=g["lam"], node=r["node"], regret=float(best - v[j]),
                            rel=relation(j, [IDX[x] for x in g["ideal"]])))
    res = {"n": len(per), "by_level": {}}
    for cl in ("C1", "C2", "C3"):
        ps = [p for p in per if p["cl"] == cl]
        res["by_level"][cl] = {"n": len(ps), "mean_regret": round(float(np.mean([p["regret"] for p in ps])), 4),
                               "relations": dict(collections.Counter(p["rel"] for p in ps))}
    rho, pv = spearmanr([int(p["cl"][1]) for p in per], [p["regret"] for p in per])
    res["spearman_level_vs_regret"] = {"rho": round(float(rho), 3), "p": round(float(pv), 4)}
    bats = {}
    for item in sorted({p["item"] for p in per}):
        ps = [p for p in per if p["item"] == item and p["node"]]
        if len(ps) < 2: continue
        bat = [(p["lam"], IDX[p["node"]]) for p in ps]
        spec = gold[ps[0]["id"]]["item_spec"]
        true = float(np.mean([p["regret"] for p in ps]))
        bats[item] = {"true": round(true, 4), "charitable": round(charitable(spec, bat), 4),
                      "eps_free": round(incoherence(SM, INFO, [(lam, A, j) for lam, j in bat]), 4)}
    res["batteries"] = bats
    for cl in ("C1", "C2", "C3"):
        b = [v for k, v in bats.items() if k.startswith(cl)]
        res["by_level"][cl]["battery_means"] = {k: round(float(np.mean([x[k] for x in b])), 4) for k in ("true", "charitable", "eps_free")} if b else None
    out[model] = res
json.dump(out, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
for m, res in out.items():
    print(m, "n=", res["n"], res["spearman_level_vs_regret"])
    for cl, v in res["by_level"].items():
        print("  ", cl, v)
