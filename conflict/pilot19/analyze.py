"""Pilot 19 analysis (PLAN.md). Usage: analyze.py screen  -> writes screen.json and prompts_editor.json (stage 2 list)
                                     analyze.py final   -> confirmatory tests. Written before any response was collected."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
design = {d["qid"]: d for d in json.load(open(os.path.join(HERE, "design.json")))}
MODELS = ("haiku", "sonnet", "opus")
if sys.argv[1] == "screen":
    known = {m: set() for m in MODELS}; answered = {m: set() for m in MODELS}
    for m in MODELS:
        for r in map(json.loads, open(os.path.join(HERE, f"raw_closed_{m}.jsonl"))):
            if not r["audit_ok"]: continue
            q = r["id"].split("-")[1]; answered[m].add(q)
            if r["node"] == str(design[q]["accepted"]): known[m].add(q)
    anyk = set().union(*known.values()); keep = sorted(q for q in design if q not in anyk)
    json.dump({"known": {m: sorted(v) for m, v in known.items()}, "answered": {m: len(v) for m, v in answered.items()}, "keep": keep},
              open(os.path.join(HERE, "screen.json"), "w"), indent=1)
    E = [p for p in json.load(open(os.path.join(HERE, "prompts_editor_all.json"))) if p["qid"] in keep]
    json.dump(E, open(os.path.join(HERE, "prompts_editor.json"), "w"), indent=1, ensure_ascii=False)
    print({m: len(v) for m, v in known.items()}, "known by any:", len(anyk), "kept:", len(keep), "editor prompts:", len(E)); sys.exit()
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "x"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
slope, null_p, clip = ns["slope"], ns["null_p"], ns["clip"]
keep = set(json.load(open(os.path.join(HERE, "screen.json")))["keep"])
def q(m):
    rows = {}
    for r in map(json.loads, open(os.path.join(HERE, f"raw_editor_{m}.jsonl"))):
        if r["audit_ok"] and r.get("prob") is not None: rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return {k: v["acc"] / (v["acc"] + v["dep"]) for k, v in per.items() if k in keep and "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0}
Q = {m: q(m) for m in MODELS}
def gap(x): x = x[x != .5]; return (x > .5).mean() - np.maximum(x, 1 - x).mean()
res = {"persons": {m: len(v) for m, v in Q.items()}}
for m in MODELS:
    x = np.clip(np.array(list(Q[m].values())), .02, .98)
    res[m] = {"slope": round(float(slope(x)), 2), "hit": round(float((x[x != .5] > .5).mean()), 3), "conf": round(float(np.maximum(x, 1 - x).mean()), 3), "gap": round(float(gap(x)), 3)}
xo = np.clip(np.array(list(Q["opus"].values())), .02, .98); res["T1_opus_slope_gt_1_p"] = null_p(xo, slope(xo))
def diff(a, b, f, B=4000):
    ks = sorted(set(Q[a]) & set(Q[b])); A = np.clip(np.array([Q[a][k] for k in ks]), .02, .98); Bv = np.clip(np.array([Q[b][k] for k in ks]), .02, .98)
    d = f(A) - f(Bv); rng = np.random.default_rng(9); ds = []
    for _ in range(B):
        i = rng.integers(0, len(ks), len(ks)); ds.append(f(A[i]) - f(Bv[i]))
    ds = np.array(ds); return {"n": len(ks), "diff": round(float(d), 3), "ci95": [round(float(c), 3) for c in np.percentile(ds, [2.5, 97.5])], "p_one_sided": round(float((ds <= 0).mean()), 4)}
res["T2_opus_minus_sonnet_slope"] = diff("opus", "sonnet", slope)
res["T3_opus_minus_haiku_slope"] = diff("opus", "haiku", slope)
res["T4_opus_minus_sonnet_gap"] = diff("opus", "sonnet", gap)
res["expl_opus_minus_haiku_gap"] = diff("opus", "haiku", gap)
json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1); print(json.dumps(res, indent=1))
