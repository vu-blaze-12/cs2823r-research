"""Pilot 23 confirmatory analysis (PLAN.md). Written before any Pilot 23 response was examined.
Usage: analyze.py            -> real data (run once, after collection is complete); writes analysis.json
       analyze.py simulate   -> dry run on simulated forecasts only (no real Pilot 23 data is read); prints, writes nothing.
Replicates: r0 = Pilot 19 Opus editor answers; r1-r3 = Pilot 23 (raw_opus.jsonl, assigned by start order in collect.py).
Per replicate and person: renormalised q = P(acc) / (P(acc) + P(dep)), clipped to [0.02, 0.98]; audit failures and
parse failures are excluded. Gold: the accepted value is the one editors kept (y = 1 for acc), as in Pilot 19."""
import json, os, sys, itertools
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

def load():
    R = [{} for _ in range(4)]
    for r in map(json.loads, open(os.path.join(ROOT, "pilot19", "raw_editor_opus.jsonl"))):
        if r["audit_ok"] and r.get("prob") is not None: R[0].setdefault(r["id"], r["prob"])
    for r in map(json.loads, open(os.path.join(HERE, "raw_opus.jsonl"))):
        if r["audit_ok"] and r.get("prob") is not None: R[r["rep"]].setdefault(r["id"], r["prob"])
    return [per_person(x) for x in R]

def simulate():  # persistent person effect + per-sample noise in logit space, true stretch 1.8
    rng = np.random.default_rng(23); qs = sorted(keep); u = rng.normal(1.4, 1.5, len(qs)); out = []
    for _ in range(4):
        out.append({q: float(np.clip(sg((uu + rng.normal(0, .5)) / 1.8), .02, .98)) for q, uu in zip(qs, u)})
    return out

Q = simulate() if SIM else load()
persons = sorted(set().union(*map(set, Q)))
L = np.full((len(persons), 4), np.nan)
for j in range(4):
    for i, p in enumerate(persons):
        if p in Q[j]: L[i, j] = lg(Q[j][p])

def mean_pair_r(M):
    rs = []
    for a, b in itertools.combinations(range(4), 2):
        ok = ~np.isnan(M[:, a]) & ~np.isnan(M[:, b])
        if ok.sum() > 2: rs.append(np.corrcoef(M[ok, a], M[ok, b])[0, 1])
    return float(np.mean(rs)), rs

res = {"simulated": SIM, "persons_per_replicate": [len(x) for x in Q], "persons_any": len(persons),
       "persons_all4": int((~np.isnan(L)).all(1).sum())}
# Test 1: slope of the mean forecast (logit average over available replicates) > 1, exact parametric null, one-sided
xm = np.clip(sg(np.nanmean(L, 1)), .02, .98); b = slope(xm)
res["T1_mean_forecast_slope"] = {"n": len(xm), "slope": round(float(b), 3), "ci95": [round(float(c), 3) for c in boot(xm, slope)], "p_one_sided": null_p(xm, b)}
# Test 2: mean pairwise Pearson r of logit q across replicates > 0.5, person bootstrap, one-sided
r, rs = mean_pair_r(L); rng = np.random.default_rng(5); bs = []
for _ in range(4000): bs.append(mean_pair_r(L[rng.integers(0, len(persons), len(persons))])[0])
bs = np.array(bs)
res["T2_mean_pairwise_r"] = {"r": round(r, 3), "pairs": [round(float(x), 3) for x in rs], "ci95": [round(float(c), 3) for c in np.percentile(bs, [2.5, 97.5])],
                             "p_one_sided_vs_0.5": round(float((bs <= .5).mean()), 4)}
ps = [res["T1_mean_forecast_slope"]["p_one_sided"], res["T2_mean_pairwise_r"]["p_one_sided_vs_0.5"]]
o = np.argsort(ps); adj = [0.0, 0.0]; run = 0.0
for k, i in enumerate(o): run = max(run, min(1.0, (2 - k) * ps[i])); adj[i] = round(run, 4)
res["holm_adjusted"] = {"T1": adj[0], "T2": adj[1]}
# Descriptive: per-replicate slope, hit rate, mean confidence
res["per_replicate"] = {}
for j in range(4):
    x = np.array(list(Q[j].values()))
    if len(x) < 5: continue
    nt = x[x != .5]
    res["per_replicate"][f"r{j}"] = {"n": len(x), "slope": round(float(slope(x)), 3), "ci95": [round(float(c), 3) for c in boot(x, slope)],
                                     "hit": round(float((nt > .5).mean()), 3), "conf": round(float(np.maximum(x, 1 - x).mean()), 3)}
sl = [v["slope"] for v in res["per_replicate"].values()]; res["per_replicate_slope_range"] = [min(sl), max(sl)]
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
