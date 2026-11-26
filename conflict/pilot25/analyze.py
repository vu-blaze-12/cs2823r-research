"""Pilot 25 confirmatory analysis (PLAN.md). Written before any Pilot 25 response.
Usage: analyze.py | analyze.py simulate (dry run, writes nothing)."""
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
def read(path, flt):
    out = {}
    for r in map(json.loads, open(path)):
        if r["audit_ok"] and r.get("prob") is not None and flt(r["id"]): out.setdefault(r["id"], r["prob"])
    return per_person(out)
anon = lambda i: i.endswith("-anon"); named = lambda i: not i.endswith("-anon")
if SIM:
    rng = np.random.default_rng(25); qs = sorted(keep); u = rng.normal(1.4, 1.5, len(qs))
    mk = lambda s: {q: float(np.clip(sg((uu + rng.normal(0, .5)) / s), .02, .98)) for q, uu in zip(qs, u)}
    N0, A0, N1, A1 = mk(1.35), mk(1.9), mk(1.35), mk(1.9)
else:
    N0 = read(os.path.join(ROOT, "pilot19", "raw_editor_sonnet.jsonl"), named)
    A0 = read(os.path.join(ROOT, "pilot20", "raw_sonnet.jsonl"), anon)
    N1 = read(os.path.join(HERE, "raw_sonnet.jsonl"), named); A1 = read(os.path.join(HERE, "raw_sonnet.jsonl"), anon)
P = sorted(set(N1) & set(A1)); xn = np.array([N1[p] for p in P]); xa = np.array([A1[p] for p in P])
res = {"simulated": SIM, "persons_new_both": len(P), "n": {"N0": len(N0), "A0": len(A0), "N1": len(N1), "A1": len(A1)}}
d = slope(xa) - slope(xn); rng = np.random.default_rng(12); ds = []
for _ in range(4000):
    i = rng.integers(0, len(P), len(P)); ds.append(slope(xa[i]) - slope(xn[i]))
ds = np.array(ds)
res["T1_anon_minus_named_new"] = {"anon": round(float(slope(xa)), 3), "named": round(float(slope(xn)), 3), "diff": round(float(d), 3),
                                  "ci95": [round(float(c), 3) for c in np.percentile(ds, [2.5, 97.5])], "p_one_sided": round(float((ds <= 0).mean()), 4)}
xa_all = np.array(list(A1.values())); b = slope(xa_all)
res["T2_anon_new_slope_gt_1"] = {"n": len(xa_all), "slope": round(float(b), 3), "ci95": [round(float(c), 3) for c in boot(xa_all, slope)], "p_one_sided": null_p(xa_all, b)}
ps = [res["T1_anon_minus_named_new"]["p_one_sided"], res["T2_anon_new_slope_gt_1"]["p_one_sided"]]
o = np.argsort(ps); adj = [0.0, 0.0]; run = 0.0
for k, i in enumerate(o): run = max(run, min(1.0, (2 - k) * ps[i])); adj[i] = round(run, 4)
res["holm_adjusted"] = {"T1": adj[0], "T2": adj[1]}
def desc(x): x = np.array(x); nt = x[x != .5]; return {"n": len(x), "slope": round(float(slope(x)), 3), "hit": round(float((nt > .5).mean()), 3), "conf": round(float(np.maximum(x, 1 - x).mean()), 3)}
res["desc"] = {k: desc(list(v.values())) for k, v in {"named_p19": N0, "anon_p20": A0, "named_new": N1, "anon_new": A1}.items() if len(v) >= 5}
Q = sorted(set(N0) & set(N1) & set(A0) & set(A1))
if Q:
    m = lambda a, b: np.clip(sg((lg(np.array([a[q] for q in Q])) + lg(np.array([b[q] for q in Q]))) / 2), .02, .98)
    res["pooled_2x2"] = {"persons": len(Q), "named_mean": desc(m(N0, N1)), "anon_mean": desc(m(A0, A1))}
R = sorted(set(N0) & set(N1))
if len(R) > 2: res["named_retest_r"] = round(float(np.corrcoef(lg(np.array([N0[q] for q in R])), lg(np.array([N1[q] for q in R])))[0, 1]), 3)
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
