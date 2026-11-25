"""Opus memorization check (PLAN.md). Written before any response was collected."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); P16 = os.path.dirname(HERE); ROOT = os.path.dirname(P16)
design = {d["id"]: d for d in json.load(open(os.path.join(ROOT, "pilot9", "design.json")))}
known = {}
for r in map(json.loads, open(os.path.join(HERE, "raw_opus.jsonl"))):
    if r["audit_ok"]:
        q = r["id"].split("-")[0]; known.setdefault(q, r["node"] == str(design[f"{q}-docs-L0"]["accepted"]))
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "opus"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
slope, boot, clip = ns["slope"], ns["boot"], ns["clip"]
rows = {}
for r in map(json.loads, open(os.path.join(P16, "raw_opus.jsonl"))):
    if r["audit_ok"] and r.get("prob") is not None: rows.setdefault(r["id"], r["prob"])
per = {}
for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
Q = {k: v["acc"] / (v["acc"] + v["dep"]) for k, v in per.items() if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0}
def gap(x):
    x = x[x != 0.5]; return (x > 0.5).mean() - np.maximum(x, 1 - x).mean()
res = {"closed_book_answered": len(known), "opus_known": int(sum(known.values()))}
for name, keep in (("all", lambda k: True), ("not_known", lambda k: not known.get(k, False)), ("known", lambda k: known.get(k, False))):
    x = np.array([Q[k] for k in Q if k in known and keep(k)])
    if len(x) < 5: res[name] = {"n": int(len(x))}; continue
    xc = np.clip(x, .02, .98); rng = np.random.default_rng(7)
    gs = [gap(x[rng.integers(0, len(x), len(x))]) for _ in range(4000)]
    res[name] = {"n": int(len(x)), "slope": round(float(slope(xc)), 2), "slope_ci95": [round(float(c), 2) for c in boot(xc, slope)],
                 "hit_rate": round(float((x[x != .5] > .5).mean()), 3), "gap": round(float(gap(x)), 3), "gap_ci95": [round(float(c), 3) for c in np.percentile(gs, [2.5, 97.5])]}
nk = res["not_known"]
res["decision"] = ("compression attributed to memory" if ("slope_ci95" in nk and nk["slope_ci95"][0] <= 1 and nk["gap_ci95"][0] <= 0)
                   else "compression survives excluding Opus-memorized persons")
json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1); print(json.dumps(res, indent=1))
