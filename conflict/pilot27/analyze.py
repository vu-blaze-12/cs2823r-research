"""Pilot 27 confirmatory analysis (PLAN.md). Written before any Pilot 27 response.
Usage: analyze.py | analyze.py simulate (dry run; writes nothing)."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "x"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
slope, null_p, boot = ns["slope"], ns["null_p"], ns["boot"]
lg = lambda p: np.log(p / (1 - p)); sg = lambda x: 1 / (1 + np.exp(-x))
keep = set(json.load(open(os.path.join(ROOT, "pilot19", "screen.json")))["keep"])
SIM = len(sys.argv) > 1 and sys.argv[1] == "simulate"
def per_person(rows):
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return {k: float(np.clip(v["acc"] / (v["acc"] + v["dep"]), .02, .98)) for k, v in per.items()
            if k in keep and "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0}
def read(path, flt=lambda i: True, rep=None):
    out = {}
    for r in map(json.loads, open(path)):
        if r["audit_ok"] and r.get("prob") is not None and flt(r["id"]) and (rep is None or r.get("rep") == rep): out.setdefault(r["id"], r["prob"])
    return per_person(out)
if SIM:
    rng = np.random.default_rng(27); qs = sorted(keep); u = rng.normal(1.4, 1.5, len(qs))
    mk = lambda s: {q: float(np.clip(sg((uu + rng.normal(0, .3)) / s), .02, .98)) for q, uu in zip(qs, u)}
    named, invented, swapped = [mk(1.65) for _ in range(2)], [mk(2.4) for _ in range(2)], [mk(2.4) for _ in range(2)]
else:
    named = [read(os.path.join(ROOT, "pilot23", "raw_opus.jsonl"), rep=k) for k in (1, 2)]
    invented = [read(os.path.join(ROOT, "pilot26", "raw_opus.jsonl"), lambda i: i.endswith("-noname"), rep=k) for k in (1, 2)]
    swapped = [read(os.path.join(HERE, "raw_opus.jsonl"), rep=k) for k in (1, 2)]
def mean_q(samples, P):
    L = np.array([[lg(s[p]) if p in s else np.nan for s in samples] for p in P]); return np.clip(sg(np.nanmean(L, 1)), .02, .98)
def pdiff(xa, xb, seed, B=4000):
    d = slope(xa) - slope(xb); rng = np.random.default_rng(seed); ds = []
    for _ in range(B):
        i = rng.integers(0, len(xa), len(xa)); ds.append(slope(xa[i]) - slope(xb[i]))
    ds = np.array(ds); return {"a": round(float(slope(xa)), 3), "b": round(float(slope(xb)), 3), "diff": round(float(d), 3),
                               "ci95": [round(float(c), 3) for c in np.percentile(ds, [2.5, 97.5])], "p_one_sided": round(float((ds <= 0).mean()), 4)}
def desc(x): x = np.asarray(x); nt = x[x != .5]; return {"n": len(x), "slope": round(float(slope(x)), 3), "ci95": [round(float(c), 3) for c in boot(x, slope)], "hit": round(float((nt > .5).mean()), 3), "conf": round(float(np.maximum(x, 1 - x).mean()), 3)}
P = sorted(set().union(*map(set, named)) & set().union(*map(set, invented)) & set().union(*map(set, swapped)))
xn, xi, xs = mean_q(named, P), mean_q(invented, P), mean_q(swapped, P)
res = {"simulated": SIM, "persons": len(P), "n_swapped": [len(s) for s in swapped]}
res["T1_swapped_minus_named"] = pdiff(xs, xn, 21); res["T2_invented_minus_swapped"] = pdiff(xi, xs, 22)
ps = [res["T1_swapped_minus_named"]["p_one_sided"], res["T2_invented_minus_swapped"]["p_one_sided"]]
o = np.argsort(ps); adj = [0.0, 0.0]; run = 0.0
for k, i in enumerate(o): run = max(run, min(1.0, (2 - k) * ps[i])); adj[i] = round(run, 4)
res["holm_adjusted"] = {"T1": adj[0], "T2": adj[1]}
res["arms"] = {"named": desc(xn), "invented": desc(xi), "swapped": desc(xs)}
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
