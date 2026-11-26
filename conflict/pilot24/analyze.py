"""Pilot 24 confirmatory analysis (PLAN.md). Written before any Pilot 24 response.
Usage: analyze.py            -> real data (run once, after collection is complete); writes analysis.json
       analyze.py simulate   -> dry run on simulated forecasts only; prints, writes nothing.
Named samples: Pilot 19 (r0) + Pilot 23 (r1-r3). Anonymised: Pilot 20 (a0, descriptive only) + Pilot 24 (a1, a2)."""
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
def read(path, flt=lambda r: True, rep=None):
    out = {}
    for r in map(json.loads, open(path)):
        if r["audit_ok"] and r.get("prob") is not None and flt(r) and (rep is None or r.get("rep") == rep): out.setdefault(r["id"], r["prob"])
    return per_person(out)
def load():
    named = [read(os.path.join(ROOT, "pilot19", "raw_editor_opus.jsonl"))] + [read(os.path.join(ROOT, "pilot23", "raw_opus.jsonl"), rep=k) for k in (1, 2, 3)]
    anon = [read(os.path.join(ROOT, "pilot20", "raw_opus.jsonl"), flt=lambda r: r["id"].endswith("-anon"))] + [read(os.path.join(HERE, "raw_opus.jsonl"), rep=k) for k in (1, 2)]
    return named, anon
def simulate():  # anonymisation divides confidence by an extra factor 1.4
    rng = np.random.default_rng(24); qs = sorted(keep); u = rng.normal(1.4, 1.5, len(qs))
    mk = lambda s: {q: float(np.clip(sg((uu + rng.normal(0, .5)) / s), .02, .98)) for q, uu in zip(qs, u)}
    return [mk(1.65) for _ in range(4)], [mk(2.3) for _ in range(3)]
named, anon = simulate() if SIM else load()
def mean_q(samples, persons):
    L = np.array([[lg(s[p]) if p in s else np.nan for s in samples] for p in persons]); return np.clip(sg(np.nanmean(L, 1)), .02, .98)
persons = sorted(set.intersection(set().union(*map(set, named)), set().union(*map(set, anon[1:]))))
xn, xa = mean_q(named, persons), mean_q(anon[1:], persons)
res = {"simulated": SIM, "persons": len(persons), "n_named": [len(s) for s in named], "n_anon": [len(s) for s in anon]}
# Test 1: slope(new anon mean) - slope(named mean) > 0, paired person bootstrap
d = slope(xa) - slope(xn); rng = np.random.default_rng(11); ds = []
for _ in range(4000):
    i = rng.integers(0, len(persons), len(persons)); ds.append(slope(xa[i]) - slope(xn[i]))
ds = np.array(ds)
res["T1_anon_minus_named_slope"] = {"anon_new_mean": round(float(slope(xa)), 3), "named_mean": round(float(slope(xn)), 3), "diff": round(float(d), 3),
                                    "ci95": [round(float(c), 3) for c in np.percentile(ds, [2.5, 97.5])], "p_one_sided": round(float((ds <= 0).mean()), 4)}
# Test 2: slope(new anon mean) > 1, exact parametric null
b = slope(xa); res["T2_anon_mean_slope_gt_1"] = {"slope": round(float(b), 3), "ci95": [round(float(c), 3) for c in boot(xa, slope)], "p_one_sided": null_p(xa, b)}
ps = [res["T1_anon_minus_named_slope"]["p_one_sided"], res["T2_anon_mean_slope_gt_1"]["p_one_sided"]]
o = np.argsort(ps); adj = [0.0, 0.0]; run = 0.0
for k, i in enumerate(o): run = max(run, min(1.0, (2 - k) * ps[i])); adj[i] = round(run, 4)
res["holm_adjusted"] = {"T1": adj[0], "T2": adj[1]}
# Descriptive
def desc(x): nt = x[x != .5]; return {"n": len(x), "slope": round(float(slope(x)), 3), "hit": round(float((nt > .5).mean()), 3), "conf": round(float(np.maximum(x, 1 - x).mean()), 3)}
res["per_sample_anon"] = {f"a{j}": desc(np.array(list(s.values()))) for j, s in enumerate(anon) if len(s) >= 5}
res["per_sample_named"] = {f"r{j}": desc(np.array(list(s.values()))) for j, s in enumerate(named) if len(s) >= 5}
res["anon_mean_3samples"] = desc(mean_q(anon, persons)); res["named_mean_4samples"] = desc(xn)
LA = np.array([[lg(s[p]) if p in s else np.nan for s in anon] for p in persons]); rs = []
for a, c in itertools.combinations(range(LA.shape[1]), 2):
    ok = ~np.isnan(LA[:, a]) & ~np.isnan(LA[:, c])
    if ok.sum() > 2: rs.append(round(float(np.corrcoef(LA[ok, a], LA[ok, c])[0, 1]), 3))
res["anon_pairwise_r"] = rs
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
