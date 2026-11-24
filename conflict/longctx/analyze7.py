"""Tier 7 pre-registered analysis (PLAN7.md). Usage: collect.py <dir> <model> 7 ; dedup.py <dir> raw7_<model>.jsonl ; analyze7.py <model>"""
import json, os, sys, collections
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__))
model = sys.argv[1]
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold7.json")))}
rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw7_{model}.jsonl"))) if r["audit_ok"]}
hit = {pid: (r["node"] in gold[pid]["ideal"]) for pid, r in rows.items()}
C = ("scattered", "clustered", "short")
out = {"model": model, "n": len(rows), "coverage_incomplete": [pid for pid, r in rows.items() if r["coverage"] < 1 and "short" not in pid],
       "invalid": [pid for pid, r in rows.items() if r["node"] is None]}
out["ideal"] = {c: f"{sum(hit[p] for p in hit if gold[p]['cond'] == c)}/{sum(1 for p in hit if gold[p]['cond'] == c)}" for c in C}
def mc(a, b):  # H1: a < b; returns None if a condition is absent
    pr = [(hit[f"t7-item{k:02d}-{a}-L0"], hit[f"t7-item{k:02d}-{b}-L0"]) for k in range(20) if f"t7-item{k:02d}-{a}-L0" in hit and f"t7-item{k:02d}-{b}-L0" in hit]
    if not pr: return None
    bo = sum(y and not x for x, y in pr); ao = sum(x and not y for x, y in pr)
    return {"pairs": len(pr), f"{b}_only": bo, f"{a}_only": ao, "p_one_sided": round(binomtest(bo, ao + bo, 0.5, alternative="greater").pvalue, 4) if ao + bo else None}
out["test1_scattered_lt_short"] = mc("scattered", "short")
out["test2_scattered_lt_clustered"] = mc("scattered", "clustered")
cap = collections.Counter(); el = collections.Counter()
for pid, r in rows.items():
    g = gold[pid]
    for t, a in g["traps_L0"].items():
        el[(g["cond"], t)] += 1; cap[(g["cond"], t)] += r["node"] == a
out["expl_trap_capture"] = {f"{c}|{t}": f"{cap[(c, t)]}/{el[(c, t)]}" for (c, t) in sorted(el)}
out["expl_errors"] = {c: dict(collections.Counter(("invalid" if rows[p]["node"] is None else
                      next((t for t, a in gold[p]["traps_L0"].items() if a == rows[p]["node"]), "other")) for p in hit if gold[p]["cond"] == c and not hit[p])) for c in C}
json.dump(out, open(os.path.join(HERE, f"analysis7_{model}.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
