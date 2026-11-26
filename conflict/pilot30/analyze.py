"""Pilot 30 confirmatory analysis (PLAN.md). Written before any Pilot 30 response.
Arm A (Sonnet, Pilot 22 think prompts): node vs Pilot 22 gold, McNemar vs best heuristic (as in pilot22/analyze.py).
Arm B (Opus, Pilot 16 editor prompts): slope > 1 with Pilot 16's estimator. Usage: analyze.py | analyze.py simulate."""
import json, os, sys, collections
import numpy as np
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "x"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
slope, null_p, boot, clip = ns["slope"], ns["null_p"], ns["boot"], ns["clip"]
SIM = len(sys.argv) > 1 and sys.argv[1] == "simulate"
gold = {g["id"]: g for g in json.load(open(os.path.join(ROOT, "pilot22", "gold.json"))) if g["cond"] == "think"}
rows = [] if SIM else [json.loads(l) for l in open(os.path.join(HERE, "raw.jsonl"))]
# Arm A
A = {r["id"]: r for r in rows if r["model"] == "sonnet" and r["audit_ok"]}
if SIM:
    rng = np.random.default_rng(30); A = {i: {"node": (g["ideal"][0] if rng.random() < .93 else "ABSTAIN")} for i, g in gold.items()}
ids = sorted(gold); best = "ignore_corrections"
h = {i: (i in A and A[i]["node"] in gold[i]["ideal"]) for i in ids}; hb = {i: gold[i]["heuristics"][best] in gold[i]["ideal"] for i in ids}
b = sum(h[i] and not hb[i] for i in ids); c = sum(hb[i] and not h[i] for i in ids)
by = collections.defaultdict(lambda: [0, 0])
for i in ids: by[gold[i]["stratum"]][0] += h[i]; by[gold[i]["stratum"]][1] += 1
res = {"simulated": SIM, "A_sonnet": {"answered": len(A), "invalid": sum(1 for i in ids if i in A and A[i]["node"] is None), "ideal": sum(h.values()), "n": len(ids),
       "best_heuristic_ideal": sum(hb.values()), "model_only": b, "heuristic_only": c,
       "p_one_sided": float(f"{binomtest(b, b + c, alternative='greater').pvalue:.4g}") if b + c else None, "by_stratum": {k: f"{v[0]}/{v[1]}" for k, v in by.items()}}}
# Arm B
per = {}
if SIM:
    rng = np.random.default_rng(31)
    for q in range(135):
        u = rng.normal(1.4, 1.5); pa = float(1 / (1 + np.exp(-u / 2.5))); per[str(q)] = {"acc": pa, "dep": 1 - pa}
else:
    for r in rows:
        if r["model"] == "opus" and r["audit_ok"] and r.get("prob") is not None: per.setdefault(r["id"].split("-")[1], {}).setdefault(r["id"].split("-")[2], r["prob"])
q = np.array([clip(v["acc"] / (v["acc"] + v["dep"])) for v in per.values() if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0])
bB = slope(q); nt = q[q != .5]
res["B_opus"] = {"persons": len(q), "slope": round(float(bB), 3), "ci95": [round(float(c), 3) for c in boot(q, slope)], "p_one_sided": null_p(q, bB),
                 "hit": round(float((nt > .5).mean()), 3), "conf": round(float(np.maximum(q, 1 - q).mean()), 3)}
ps = [res["A_sonnet"]["p_one_sided"] if res["A_sonnet"]["p_one_sided"] is not None else 1.0, res["B_opus"]["p_one_sided"]]
o = np.argsort(ps); adj = [0.0, 0.0]; run = 0.0
for k, i in enumerate(o): run = max(run, min(1.0, (2 - k) * ps[i])); adj[i] = round(run, 4)
res["holm_adjusted"] = {"A": adj[0], "B": adj[1]}
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
