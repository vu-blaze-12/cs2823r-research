"""Exploratory (post hoc, 2026-11-25): editor-question slope differences between models on the same persons
(person bootstrap, 4000 draws)."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "x"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
slope, clip = ns["slope"], ns["clip"]
def q(m):
    rows = {}
    for r in map(json.loads, open(os.path.join(HERE, f"raw_{m}.jsonl"))):
        if r["audit_ok"] and r.get("prob") is not None: rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return {k: clip(v["acc"] / (v["acc"] + v["dep"])) for k, v in per.items() if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0}
Q = {m: q(m) for m in ("haiku", "sonnet", "opus")}; out = {}
for a, b in (("opus", "sonnet"), ("opus", "haiku"), ("sonnet", "haiku")):
    ks = sorted(set(Q[a]) & set(Q[b])); A = np.array([Q[a][k] for k in ks]); B = np.array([Q[b][k] for k in ks])
    rng = np.random.default_rng(5); ds = []
    for _ in range(4000):
        i = rng.integers(0, len(ks), len(ks)); ds.append(slope(A[i]) - slope(B[i]))
    ds = np.array(ds); d = slope(A) - slope(B)
    out[f"{a}-{b}"] = {"n": len(ks), "diff": round(float(d), 2), "ci95": [round(float(c), 2) for c in np.percentile(ds, [2.5, 97.5])],
                       "p_two_sided": round(float(min(1, 2 * min((ds <= 0).mean(), (ds >= 0).mean()))), 4)}
    print(a, b, out[f"{a}-{b}"])
json.dump(out, open(os.path.join(HERE, "model_diff.json"), "w"), indent=1)
