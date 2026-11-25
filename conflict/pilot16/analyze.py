"""Pilot 16 confirmatory analysis (PLAN.md). Usage: analyze.py <model>. Written before any response was collected."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, ".."); model = sys.argv[1]
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
src = open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', f'model = {model!r}').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}')
exec(src, ns); slope, boot, null_p, clip = ns["slope"], ns["boot"], ns["null_p"], ns["clip"]
def pairs(path, suffix):
    rows = {}
    if not os.path.exists(path): return {}
    for r in map(json.loads, open(path)):
        if r["audit_ok"] and r.get("prob") is not None and r["id"].endswith(suffix[1]) and r["id"].startswith(suffix[0]): rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return {q: (v["acc"], v["dep"]) for q, v in per.items() if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0}
E = pairs(os.path.join(HERE, f"raw_{model}.jsonl"), ("p16-", ""))
T = {**pairs(os.path.join(ROOT, "pilot11", f"raw_{model}.jsonl"), ("p11-", "-V")), **pairs(os.path.join(ROOT, "pilot15", f"raw_{model}.jsonl"), ("p15-", "-plain"))}
qE = {q: clip(a / (a + d)) for q, (a, d) in E.items()}; qT = {q: clip(a / (a + d)) for q, (a, d) in T.items()}
res = {"model": model, "persons_editor_q": len(qE), "mean_pair_sum_editor_q": round(float(np.mean([a + d for a, d in E.values()])), 3)}
x = np.array(list(qE.values())); bE = slope(x)
res["test1_editor_question"] = {"slope": round(float(bE), 2), "ci95": [round(float(c), 2) for c in boot(x, slope)], "p_slope_gt_1": null_p(x, bE),
                                "brier": round(float(((1 - x) ** 2).mean()), 4)}
both = sorted(set(qE) & set(qT)); a = np.array([qE[q] for q in both]); b = np.array([qT[q] for q in both])
d0 = slope(a) - slope(b); rng = np.random.default_rng(3); ds = []
for _ in range(4000):
    i = rng.integers(0, len(both), len(both)); ds.append(slope(a[i]) - slope(b[i]))
ds = np.array(ds)
res["test2_editor_minus_truth_slope"] = {"persons": len(both), "slope_editor_q": round(float(slope(a)), 2), "slope_truth_q": round(float(slope(b)), 2),
                                         "diff": round(float(d0), 2), "ci95": [round(float(c), 2) for c in np.percentile(ds, [2.5, 97.5])],
                                         "p_two_sided": round(float(min(1.0, 2 * min((ds <= 0).mean(), (ds >= 0).mean()))), 4)}
res["exploratory_logit_shift_editor_vs_truth"] = round(float(np.mean(np.log(a / (1 - a)) - np.log(b / (1 - b)))), 3)
json.dump(res, open(os.path.join(HERE, f"analysis_{model}.json"), "w"), indent=1); print(json.dumps(res, indent=1))
