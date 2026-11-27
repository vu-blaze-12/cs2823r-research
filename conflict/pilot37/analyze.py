"""Pilot 37 confirmatory analysis (PLAN.md). Written before any Pilot 37 response.
Opus on Pilot 22's 180 think prompts, clean channel. Scoring and tests exactly as pilot22/analyze.py and pilot30 Arm A:
node vs Pilot 22 gold; exact one-sided McNemar vs the best heuristic (ignore-corrections).
T1: all 180 prompts, audit failures (tool use) and missing/unparsed answers scored non-ideal (Pilot 22's primary test).
T2: tool-free answered prompts only (Pilot 22's descriptive 149/150, now confirmatory). Holm over 2.
Usage: analyze.py | analyze.py simulate."""
import json, os, sys, collections
import numpy as np
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
SIM = len(sys.argv) > 1 and sys.argv[1] == "simulate"
gold = {g["id"]: g for g in json.load(open(os.path.join(ROOT, "pilot22", "gold.json"))) if g["cond"] == "think"}
ids = sorted(gold); best = "ignore_corrections"
if SIM:
    rng = np.random.default_rng(37)
    R = {i: {"node": (gold[i]["ideal"][0] if rng.random() < .95 else "ABSTAIN"), "audit_ok": rng.random() > .15} for i in ids}
else:
    R = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, "raw.jsonl")))}
hb = {i: gold[i]["heuristics"][best] in gold[i]["ideal"] for i in ids}
def test(sub, ok):
    h = {i: ok(i) and R[i]["node"] in gold[i]["ideal"] for i in sub}
    b = sum(h[i] and not hb[i] for i in sub); c = sum(hb[i] and not h[i] for i in sub)
    by = collections.defaultdict(lambda: [0, 0])
    for i in sub: by[gold[i]["stratum"]][0] += h[i]; by[gold[i]["stratum"]][1] += 1
    return {"n": len(sub), "ideal": sum(h.values()), "best_heuristic_ideal": sum(hb[i] for i in sub), "model_only": b, "heuristic_only": c,
            "p_one_sided": float(f"{binomtest(b, b + c, alternative='greater').pvalue:.4g}") if b + c else 1.0, "by_stratum": {k: f"{v[0]}/{v[1]}" for k, v in by.items()}}
T1 = test(ids, lambda i: i in R and R[i]["audit_ok"])
free = [i for i in ids if i in R and R[i]["audit_ok"]]
T2 = test(free, lambda i: True)
ps = [T1["p_one_sided"], T2["p_one_sided"]]; o = np.argsort(ps); adj = [0.0, 0.0]; run = 0.0
for k, i in enumerate(o): run = max(run, min(1.0, (2 - k) * ps[i])); adj[i] = round(run, 4)
res = {"simulated": SIM, "answered": sum(1 for i in ids if i in R), "audit_failures": sum(1 for i in ids if i in R and not R[i]["audit_ok"]),
       "tools": dict(collections.Counter(t for i in ids if i in R for t in R[i].get("tools", []))) if not SIM else {},
       "unparsed_tool_free": sum(1 for i in free if R[i]["node"] is None), "T1_all_tool_use_fails": T1, "T2_tool_free": T2, "holm_adjusted": {"T1": adj[0], "T2": adj[1]}}
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
