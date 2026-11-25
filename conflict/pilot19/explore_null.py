"""Exploratory (post hoc, after the confirmatory analysis): slope > 1 null tests and slope CIs for each model in Pilot 19."""
import json, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "x"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
keep = set(json.load(open(os.path.join(HERE, "screen.json")))["keep"]); out = {}
for m in ("haiku", "sonnet", "opus"):
    rows = {}
    for r in map(json.loads, open(os.path.join(HERE, f"raw_editor_{m}.jsonl"))):
        if r["audit_ok"] and r.get("prob") is not None: rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    x = np.clip(np.array([v["acc"] / (v["acc"] + v["dep"]) for k, v in per.items() if k in keep and "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0]), .02, .98)
    b = ns["slope"](x); out[m] = {"n": len(x), "slope": round(float(b), 2), "ci95": [round(float(c), 2) for c in ns["boot"](x, ns["slope"])], "p_gt_1": ns["null_p"](x, b)}
    print(m, out[m])
json.dump(out, open(os.path.join(HERE, "explore_null.json"), "w"), indent=1)
