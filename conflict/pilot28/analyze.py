"""Pilot 28 confirmatory analysis (PLAN.md). Written before any Pilot 28 response.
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
def read(path, model, arm, rep, base=False):
    out = {}
    for r in map(json.loads, open(path)):
        if base: ok = r["audit_ok"] and r.get("prob") is not None and (rep is None or r.get("rep") == rep)
        else: ok = r["model"] == model and r["audit_ok"] and r.get("prob") is not None and r["rep"] == rep
        isinv = r["id"].endswith("-noname")
        if ok and ((arm == "invented") == isinv): out.setdefault(r["id"], r["prob"])
    return per_person(out)
if SIM:
    rng = np.random.default_rng(28); qs = sorted(keep); u = rng.normal(1.4, 1.5, len(qs))
    mk = lambda s: {q: float(np.clip(sg((uu + rng.normal(0, .3)) / s), .02, .98)) for q, uu in zip(qs, u)}
    D = {("opus", "named"): [mk(1.65), mk(1.65)], ("opus", "invented"): [mk(2.3), mk(2.3)], ("sonnet", "named"): [mk(1.35)], ("sonnet", "invented"): [mk(1.9)]}
else:
    f = os.path.join(HERE, "raw.jsonl")
    D = {(m, a): [read(f, m, a, k) for k in range(1, (3 if m == "opus" else 2))] for m in ("opus", "sonnet") for a in ("named", "invented")}
def mean_q(samples, P):
    L = np.array([[lg(s[p]) if p in s else np.nan for s in samples] for p in P]); return np.clip(sg(np.nanmean(L, 1)), .02, .98)
def pdiff(xa, xb, seed, f=None, B=4000):
    f = f or slope; d = f(xa) - f(xb); rng = np.random.default_rng(seed); ds = []
    for _ in range(B):
        i = rng.integers(0, len(xa), len(xa)); ds.append(f(xa[i]) - f(xb[i]))
    ds = np.array(ds); return {"a": round(float(f(xa)), 4), "b": round(float(f(xb)), 4), "diff": round(float(d), 4),
                               "ci95": [round(float(c), 4) for c in np.percentile(ds, [2.5, 97.5])], "p_one_sided": round(float((ds <= 0).mean()), 4)}
logloss = lambda x: float(-np.mean(np.log(x)))           # gold: editors kept the accepted value; x = P(accepted)
brier = lambda x: float(np.mean((1 - x) ** 2))
def desc(x): nt = x[x != .5]; return {"n": len(x), "slope": round(float(slope(x)), 3), "ci95": [round(float(c), 3) for c in boot(x, slope)], "hit": round(float((nt > .5).mean()), 3),
                                      "conf": round(float(np.maximum(x, 1 - x).mean()), 3), "logloss": round(logloss(x), 4), "brier": round(brier(x), 4)}
res = {"simulated": SIM, "n": {f"{m}/{a}": [len(s) for s in v] for (m, a), v in D.items()}}
X = {}
for m in ("opus", "sonnet"):
    P = sorted(set().union(*map(set, D[(m, "named")])) & set().union(*map(set, D[(m, "invented")])))
    X[m] = (mean_q(D[(m, "named")], P), mean_q(D[(m, "invented")], P)); res[f"persons_{m}"] = len(P)
xn = X["opus"][0]; b = slope(xn)
res["T1_opus_named_slope_gt_1"] = {"slope": round(float(b), 3), "ci95": [round(float(c), 3) for c in boot(xn, slope)], "p_one_sided": null_p(xn, b)}
res["T2_opus_invented_minus_named"] = pdiff(X["opus"][1], X["opus"][0], 31)
res["T3_sonnet_invented_minus_named"] = pdiff(X["sonnet"][1], X["sonnet"][0], 32)
ps = [res["T1_opus_named_slope_gt_1"]["p_one_sided"], res["T2_opus_invented_minus_named"]["p_one_sided"], res["T3_sonnet_invented_minus_named"]["p_one_sided"]]
o = np.argsort(ps); adj = [0.0] * 3; run = 0.0
for k, i in enumerate(o): run = max(run, min(1.0, (3 - k) * ps[i])); adj[i] = round(run, 4)
res["holm_adjusted"] = {"T1": adj[0], "T2": adj[1], "T3": adj[2]}
for m in ("opus", "sonnet"):
    res[f"desc_{m}"] = {"named": desc(X[m][0]), "invented": desc(X[m][1]),
                        "logloss_invented_minus_named": pdiff(X[m][1], X[m][0], 33, logloss), "brier_invented_minus_named": pdiff(X[m][1], X[m][0], 34, brier)}
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
