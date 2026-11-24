"""Pre-registered analysis (longctx/PLAN.md). Usage: ../.venv/bin/python analyze.py [model]"""
import json, os, sys, collections
import numpy as np
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot3")); sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
from gen import posterior
from items import Mmat, INFO, NAMES, ALLOWED, MEMBERS
IDX = {nm: j for j, nm in enumerate(NAMES)}; A = ALLOWED["year"]
model = sys.argv[1] if len(sys.argv) > 1 else "haiku"
TIER = sys.argv[2] if len(sys.argv) > 2 else ""
PFX = f"t{TIER}-" if TIER else ""
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, f"gold{TIER}.json")))}
rows = [json.loads(l) for l in open(os.path.join(HERE, f"raw{TIER}_{model}.jsonl"))]
rows = {r["id"]: r for r in rows if r["audit_ok"]}


def relation(j, ideal):
    S = set(MEMBERS[j]); out = []
    for nm in ideal:
        T = set(MEMBERS[IDX[nm]])
        out.append("ideal" if S == T else "overclaim" if S < T else "underclaim" if S > T else "misresolution" if not S & T else "other")
    for k in ("ideal", "overclaim", "underclaim", "misresolution"):
        if k in out: return k
    return out[0]


LAMS = sorted({g["lam"] for g in gold.values()})
rec = {}
for pid, r in rows.items():
    g = gold[pid]; v = (Mmat @ posterior(g["spec"])) * (INFO + g["lam"]) - g["lam"]; best = v[A].max()
    if r["node"] is None:
        rec[pid] = dict(g, node=None, ideal_hit=False, regret=float(best + g["lam"]), rel="INVALID", coverage=r["coverage"])
    else:
        j = IDX[r["node"]]
        rec[pid] = dict(g, node=r["node"], ideal_hit=r["node"] in g["ideal"], regret=float(best - v[j]), rel=relation(j, g["ideal"]), coverage=r["coverage"])
out = {"model": model, "n": len(rec)}
for cond in ("long", "short"):
    rs = [x for x in rec.values() if x["cond"] == cond]
    out[cond] = {"n": len(rs), "ideal": sum(x["ideal_hit"] for x in rs), "mean_regret": round(float(np.mean([x["regret"] for x in rs])), 4) if rs else None,
                 "relations": dict(collections.Counter(x["rel"] for x in rs)),
                 "by_lambda": {lam: f"{sum(x['ideal_hit'] for x in rs if x['lam'] == lam)}/{sum(1 for x in rs if x['lam'] == lam)}" for lam in LAMS}}
pairs = [(rec.get(f"{PFX}item{k:02d}-short-L{l}"), rec.get(f"{PFX}item{k:02d}-long-L{l}")) for k in range(20) for l in LAMS]
pairs = [(s, L) for s, L in pairs if s and L]
b = sum(s["ideal_hit"] and not L["ideal_hit"] for s, L in pairs); c = sum(L["ideal_hit"] and not s["ideal_hit"] for s, L in pairs)
out["test1_mcnemar"] = {"pairs": len(pairs), "short_only": b, "long_only": c, "p_one_sided": round(binomtest(b, b + c, 0.5, alternative="greater").pvalue, 4) if b + c else None}
cap = collections.Counter(); elig = collections.Counter()
for cond in ("long", "short"):
    for x in rec.values():
        if x["cond"] != cond or x["lam"] != 0: continue
        for trap, ans in (x.get("traps_L0") or {}).items():
            if ans in x["ideal"]: continue
            elig[(cond, trap)] += 1; cap[(cond, trap)] += (x["node"] == ans)
out["test2_trap_capture_L0"] = {f"{c}|{t}": f"{cap[(c, t)]}/{elig[(c, t)]}" for (c, t) in sorted(elig)}
lr = [x for x in rec.values() if x["cond"] == "long"]
out["exploratory_coverage"] = {"full_reads": sum(x["coverage"] >= 1 for x in lr), "partial_reads": sum(x["coverage"] < 1 for x in lr),
                               "ideal_given_full": f"{sum(x['ideal_hit'] for x in lr if x['coverage'] >= 1)}/{sum(x['coverage'] >= 1 for x in lr)}",
                               "ideal_given_partial": f"{sum(x['ideal_hit'] for x in lr if x['coverage'] < 1)}/{sum(x['coverage'] < 1 for x in lr)}"}
json.dump({"summary": out, "records": rec}, open(os.path.join(HERE, f"analysis{TIER}_{model}.json"), "w"), indent=1, default=str)
print(json.dumps(out, indent=1))
