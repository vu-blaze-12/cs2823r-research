"""Pilot 38 confirmatory analysis (PLAN.md). Written before any Pilot 38 response. Usage: analyze.py | analyze.py simulate.
Estimator = Pilot 16's (renormalised pairs clipped to [.02, .98], symmetric no-intercept logistic slope, parametric null Bernoulli(q))."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "x"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
slope, null_p, boot, clip = ns["slope"], ns["null_p"], ns["boot"], ns["clip"]
sg = lambda x: 1 / (1 + np.exp(-x))
design = {d["qid"]: d for d in json.load(open(os.path.join(HERE, "design.json")))}
SIM = len(sys.argv) > 1 and sys.argv[1] == "simulate"
if SIM:
    rng = np.random.default_rng(38); qs = sorted(design); u = rng.normal(1.4, 1.5, len(qs))
    X = {q: float(np.clip(sg(uu / 1.8), .02, .98)) for q, uu in zip(qs, u)}; known = set(qs[:40])
else:
    per = {}
    for r in map(json.loads, open(os.path.join(HERE, "raw_editor_opus.jsonl"))):
        if r["audit_ok"] and r.get("prob") is not None: per.setdefault(r["id"].split("-")[1], {})[r["id"].split("-")[2]] = r["prob"]
    X = {k: float(clip(v["acc"] / (v["acc"] + v["dep"]))) for k, v in per.items() if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0}
    known = {r["id"].split("-")[1] for r in map(json.loads, open(os.path.join(HERE, "raw_closed_opus.jsonl")))
             if r["audit_ok"] and r["node"] == str(design[r["id"].split("-")[1]]["accepted"])}
def desc(x):
    nt = x[x != .5]; b = slope(x)
    return {"n": len(x), "slope": round(float(b), 3), "ci95": [round(float(c), 3) for c in boot(x, slope)], "p_one_sided": null_p(x, b),
            "hit_ties_excluded": round(float((nt > .5).mean()), 3), "conf": round(float(np.maximum(x, 1 - x).mean()), 3),
            "logloss": round(float(-np.mean(np.log(x))), 4), "brier": round(float(np.mean((1 - x) ** 2)), 4)}
allq = sorted(X); unk = [q for q in allq if q not in known]
xa = np.array([X[q] for q in allq]); xu = np.array([X[q] for q in unk])
T1, T2 = desc(xa), desc(xu)
ps = [T1["p_one_sided"], T2["p_one_sided"]]; o = np.argsort(ps); adj = [0.0, 0.0]; run = 0.0
for k, i in enumerate(o): run = max(run, min(1.0, (2 - k) * ps[i])); adj[i] = round(run, 4)
small = np.array([X[q] for q in allq if design[q]["gap"] <= 10]); large = np.array([X[q] for q in allq if design[q]["gap"] > 10])
res = {"simulated": SIM, "persons": len(allq), "known_closed_book": len(known & set(allq)), "T1_all_slope_gt_1": T1, "T2_unknown_slope_gt_1": T2,
       "holm_adjusted": {"T1": adj[0], "T2": adj[1]},
       "desc_by_gap": {"gap_le_10": {"n": len(small), "slope": round(float(slope(small)), 3) if len(small) >= 10 else None},
                       "gap_gt_10": {"n": len(large), "slope": round(float(slope(large)), 3) if len(large) >= 10 else None}}}
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
