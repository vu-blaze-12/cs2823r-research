"""Exploratory (not pre-registered; asked by review round 3): does Opus's editor-question compression hold on NON-typo
conflicts among pre-1900 persons? Pools the clean-channel named-arm Opus answers of three disjoint person sets:
Pilot 30 (Pilot 16's 135), Pilot 28 (Pilot 19's 131; mean of its two samples), Pilot 36 (170 fresh screened).
Non-typo = accepted and deprecated years differ in more than one digit (as in Pilot 38). Estimator and null as Pilot 16."""
import json, os, sys
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}; old = sys.argv; sys.argv = ["x", "x"]
exec(open(ns["__file__"]).read().split("res = {")[0].replace('rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
sys.argv = old; slope, null_p, boot, clip = ns["slope"], ns["null_p"], ns["boot"], ns["clip"]
v2 = {r["qid"]: r for r in J("natural", "v2", "conflicts.json")["records"]}
def years(q):
    r = v2[q]; S = {s["statement_id"]: s for s in r["statements"]}
    return r["accepted_years"][0], min(S[i]["year"] for i in r["conflicting_deprecated_ids"])
typo = lambda a, d: sum(x != y for x, y in zip(str(a), str(d))) == 1
def per(rows, pred):
    P = {}
    for r in rows:
        if pred(r) and r["audit_ok"] and r.get("prob") is not None: P.setdefault(r["id"].split("-")[1], {}).setdefault(r["id"].split("-")[2], []).append(r["prob"])
    lg = lambda p: np.log(p / (1 - p)); sg = lambda x: 1 / (1 + np.exp(-x))
    out = {}
    for q, v in P.items():
        if "acc" in v and "dep" in v:
            xs = [clip(a / (a + d)) for a, d in zip(v["acc"], v["dep"]) if a + d > 0]
            if xs: out[q] = float(np.clip(sg(np.mean([lg(x) for x in xs])), .02, .98))
    return out
sets = {
 "P30 (P16 persons)": per([r for r in map(json.loads, open(os.path.join(ROOT, "pilot30", "raw.jsonl"))) if r["model"] == "opus"], lambda r: True),
 "P28 (P19 persons)": per([r for r in map(json.loads, open(os.path.join(ROOT, "pilot28", "raw.jsonl"))) if r["model"] == "opus"], lambda r: not r["id"].endswith("-noname")),
 "P36 (fresh)": per(list(map(json.loads, open(os.path.join(ROOT, "pilot36", "raw_editor_opus.jsonl")))), lambda r: r["id"].endswith("-named")),
}
out, pool = {}, []
for name, X in sets.items():
    nt = [X[q] for q in X if q in v2 and not typo(*years(q))]; ty = [X[q] for q in X if q in v2 and typo(*years(q))]
    x = np.array(nt); b = slope(x); pool += nt
    out[name] = {"nontypo_n": len(nt), "nontypo_slope": round(float(b), 3), "ci95": [round(float(c), 3) for c in boot(x, slope)], "p": null_p(x, b), "typo_n": len(ty), "typo_slope": round(float(slope(np.array(ty))), 3)}
x = np.array(pool); b = slope(x)
out["pooled non-typo, pre-1900"] = {"n": len(x), "slope": round(float(b), 3), "ci95": [round(float(c), 3) for c in boot(x, slope)], "p": null_p(x, b)}
print(json.dumps(out, indent=1)); json.dump(out, open(os.path.join(ROOT, "paper", "nontypo_pre1900.json"), "w"), indent=1)
