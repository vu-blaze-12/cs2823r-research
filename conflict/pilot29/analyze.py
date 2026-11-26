"""Pilot 29 confirmatory analysis (PLAN.md). Written before any Pilot 29 response.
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
def read(path, suffix, rep, model="opus"):
    out = {}
    for r in map(json.loads, open(path)):
        if r.get("model", "opus") == model and r["audit_ok"] and r.get("prob") is not None and r["id"].endswith(suffix) and r["rep"] == rep: out.setdefault(r["id"], r["prob"])
    return per_person(out)
if SIM:
    rng = np.random.default_rng(29); qs = sorted(keep); u = rng.normal(1.4, 1.5, len(qs))
    mk = lambda s: {q: float(np.clip(sg((uu + rng.normal(0, .3)) / s), .02, .98)) for q, uu in zip(qs, u)}
    named, inv, note = [mk(1.65), mk(1.65)], [mk(2.4), mk(2.4)], [mk(2.0), mk(2.0)]
else:
    f = os.path.join(HERE, "raw.jsonl"); f28 = os.path.join(ROOT, "pilot28", "raw.jsonl")
    inv = [read(f, "-noname", k) for k in (1, 2)]; note = [read(f, "-note", k) for k in (1, 2)]
    named = [read(f28, ("-acc", "-dep"), k) for k in (1, 2)]  # Pilot 28 clean Opus named arm (ids end in -acc / -dep)
def mean_q(samples, P):
    L = np.array([[lg(s[p]) if p in s else np.nan for s in samples] for p in P]); return np.clip(sg(np.nanmean(L, 1)), .02, .98)
def pdiff(xa, xb, seed, f=None, B=4000):
    f = f or slope; d = f(xa) - f(xb); rng = np.random.default_rng(seed); ds = []
    for _ in range(B):
        i = rng.integers(0, len(xa), len(xa)); ds.append(f(xa[i]) - f(xb[i]))
    ds = np.array(ds); return {"a": round(float(f(xa)), 4), "b": round(float(f(xb)), 4), "diff": round(float(d), 4),
                               "ci95": [round(float(c), 4) for c in np.percentile(ds, [2.5, 97.5])], "p_one_sided": round(float((ds <= 0).mean()), 4)}
logloss = lambda x: float(-np.mean(np.log(x)))
def desc(x): nt = x[x != .5]; return {"n": len(x), "slope": round(float(slope(x)), 3), "ci95": [round(float(c), 3) for c in boot(x, slope)], "hit": round(float((nt > .5).mean()), 3), "conf": round(float(np.maximum(x, 1 - x).mean()), 3), "logloss": round(logloss(x), 4)}
P = sorted(set().union(*map(set, inv)) & set().union(*map(set, note)) & set().union(*map(set, named)))
xi, xo, xn = mean_q(inv, P), mean_q(note, P), mean_q(named, P)
res = {"simulated": SIM, "persons": len(P), "n": {"inv": [len(s) for s in inv], "note": [len(s) for s in note], "named": [len(s) for s in named]}}
res["T1_invented_minus_note"] = pdiff(xi, xo, 41); res["T2_note_minus_named"] = pdiff(xo, xn, 42)
ps = [res["T1_invented_minus_note"]["p_one_sided"], res["T2_note_minus_named"]["p_one_sided"]]
o = np.argsort(ps); adj = [0.0, 0.0]; run = 0.0
for k, i in enumerate(o): run = max(run, min(1.0, (2 - k) * ps[i])); adj[i] = round(run, 4)
res["holm_adjusted"] = {"T1": adj[0], "T2": adj[1]}
res["arms"] = {"named_p28": desc(xn), "invented_new": desc(xi), "note": desc(xo)}
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
