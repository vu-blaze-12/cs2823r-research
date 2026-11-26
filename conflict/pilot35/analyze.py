"""Pilot 35 confirmatory analysis (PLAN.md). Written before any Pilot 35 response. Usage: analyze.py | analyze.py simulate."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "x"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
slope, null_p, boot, clip = ns["slope"], ns["null_p"], ns["boot"], ns["clip"]
lg = lambda p: np.log(p / (1 - p)); sg = lambda x: 1 / (1 + np.exp(-x))
SIM = len(sys.argv) > 1 and sys.argv[1] == "simulate"
def per_person(rows):
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return {k: float(clip(v["acc"] / (v["acc"] + v["dep"]))) for k, v in per.items() if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0}
if SIM:
    rng = np.random.default_rng(35); u = rng.normal(1.6, 1.5, 135)
    mk = lambda s: {str(i): float(np.clip(sg((uu + rng.normal(0, .3)) / s), .02, .98)) for i, uu in enumerate(u)}
    N, I = mk(2.5), mk(3.3)
else:
    rows = [json.loads(l) for l in open(os.path.join(HERE, "raw_opus.jsonl"))]
    ok = [r for r in rows if r["audit_ok"] and r.get("prob") is not None]
    N = per_person({r["id"]: r["prob"] for r in ok if r["id"].startswith("p16-")})
    I = per_person({r["id"]: r["prob"] for r in ok if r["id"].endswith("-invented")})
P = sorted(set(N) & set(I)); xn = np.array([N[p] for p in P]); xi = np.array([I[p] for p in P])
def pdiff(xa, xb, seed, f=None, B=4000):
    f = f or slope; d = f(xa) - f(xb); rng = np.random.default_rng(seed); ds = []
    for _ in range(B):
        i = rng.integers(0, len(xa), len(xa)); ds.append(f(xa[i]) - f(xb[i]))
    ds = np.array(ds); return {"a": round(float(f(xa)), 4), "b": round(float(f(xb)), 4), "diff": round(float(d), 4), "ci95": [round(float(c), 4) for c in np.percentile(ds, [2.5, 97.5])], "p_one_sided": round(float((ds <= 0).mean()), 4)}
logloss = lambda x: float(-np.mean(np.log(x)))
def desc(x): nt = x[x != .5]; return {"n": len(x), "slope": round(float(slope(x)), 3), "ci95": [round(float(c), 3) for c in boot(x, slope)], "hit": round(float((nt > .5).mean()), 3), "conf": round(float(np.maximum(x, 1 - x).mean()), 3), "logloss": round(logloss(x), 4)}
res = {"simulated": SIM, "persons": len(P), "T1_invented_minus_named": pdiff(xi, xn, 61), "named": desc(xn), "invented": desc(xi), "logloss_invented_minus_named": pdiff(xi, xn, 62, logloss)}
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
