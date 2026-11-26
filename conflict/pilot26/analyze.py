"""Pilot 26 confirmatory analysis (PLAN.md). Written before any Pilot 26 response.
Usage: analyze.py | analyze.py simulate (dry run on simulated data; writes nothing)."""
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
    rng = np.random.default_rng(26); qs = sorted(keep); u = rng.normal(1.4, 1.5, len(qs))
    mk = lambda s: {q: float(np.clip(sg((uu + rng.normal(0, .3)) / s), .02, .98)) for q, uu in zip(qs, u)}
    named = [mk(1.65) for _ in range(2)]; noname = [mk(2.3) for _ in range(2)]; anon = [mk(2.3) for _ in range(2)]
    D = set(qs[:35]); nodesc = {q: v for q, v in mk(1.8).items() if q in D}
else:
    named = [read(os.path.join(ROOT, "pilot23", "raw_opus.jsonl"), rep=k) for k in (1, 2)]  # 2 samples, matching noname (fixed before data)
    noname = [read(os.path.join(HERE, "raw_opus.jsonl"), lambda i: i.endswith("-noname"), rep=k) for k in (1, 2)]
    anon = [read(os.path.join(ROOT, "pilot24", "raw_opus.jsonl"), rep=k) for k in (1, 2)]
    nodesc = read(os.path.join(HERE, "raw_opus.jsonl"), lambda i: i.endswith("-nodesc"), rep=1)
def mean_q(samples, persons):
    L = np.array([[lg(s[p]) if p in s else np.nan for s in samples] for p in persons]); return np.clip(sg(np.nanmean(L, 1)), .02, .98)
def pdiff(xa, xb, seed, B=4000):
    d = slope(xa) - slope(xb); rng = np.random.default_rng(seed); ds = []
    for _ in range(B):
        i = rng.integers(0, len(xa), len(xa)); ds.append(slope(xa[i]) - slope(xb[i]))
    ds = np.array(ds); return {"a": round(float(slope(xa)), 3), "b": round(float(slope(xb)), 3), "diff": round(float(d), 3),
                               "ci95": [round(float(c), 3) for c in np.percentile(ds, [2.5, 97.5])], "p_one_sided": round(float((ds <= 0).mean()), 4)}
def desc(x): x = np.asarray(x); nt = x[x != .5]; return {"n": len(x), "slope": round(float(slope(x)), 3), "hit": round(float((nt > .5).mean()), 3), "conf": round(float(np.maximum(x, 1 - x).mean()), 3)}
P = sorted(set().union(*map(set, named)) & set().union(*map(set, noname)))
xn, xo = mean_q(named, P), mean_q(noname, P)
res = {"simulated": SIM, "persons": len(P), "n_noname": [len(s) for s in noname], "n_nodesc_persons": len(nodesc)}
res["T1_noname_minus_named"] = pdiff(xo, xn, 13)
b = slope(xo); res["T2_noname_slope_gt_1"] = {"slope": round(float(b), 3), "ci95": [round(float(c), 3) for c in boot(xo, slope)], "p_one_sided": null_p(xo, b)}
ps = [res["T1_noname_minus_named"]["p_one_sided"], res["T2_noname_slope_gt_1"]["p_one_sided"]]
o = np.argsort(ps); adj = [0.0, 0.0]; run = 0.0
for k, i in enumerate(o): run = max(run, min(1.0, (2 - k) * ps[i])); adj[i] = round(run, 4)
res["holm_adjusted"] = {"T1": adj[0], "T2": adj[1]}
PA = sorted(set(P) & set().union(*map(set, anon)))
res["desc_anon_minus_noname"] = pdiff(mean_q(anon, PA), mean_q(noname, PA), 14)
res["desc_arms"] = {"named_mean": desc(xn), "noname_mean": desc(xo), "anon_mean_p24": desc(mean_q(anon, PA))}
PD = sorted(set(nodesc) & set(P))
if PD:
    res["desc_nodesc_35"] = {"persons": len(PD), "nodesc": desc([nodesc[q] for q in PD]), "named_mean_same": desc(mean_q(named, PD)), "noname_mean_same": desc(mean_q(noname, PD))}
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
