"""Pilot 32 confirmatory analysis (PLAN.md): Pilot 18's analysis with paths changed only (split from pilot18; conditions from pilot32/raw_opus.jsonl;
baseline from Pilot 30's clean Opus answers to the Pilot 16 prompts). Written before any Pilot 32 response."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "opus"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
slope, clip, lg = ns["slope"], ns["clip"], ns["lg"]
B = set(json.load(open(os.path.join(ROOT, "pilot18", "split.json")))["B"])
def load(path, cond):
    rows = {}
    for r in map(json.loads, open(path)):
        if r["audit_ok"] and r.get("prob") is not None and (cond is None or r["id"].endswith("-" + cond)): rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return {k: clip(v["acc"] / (v["acc"] + v["dep"])) for k, v in per.items() if k in B and "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0}
base = load(os.path.join(ROOT, "pilot30", "raw.jsonl"), None)  # CLEAN baseline: Pilot 30 Opus answers to the Pilot 16 prompts
res = {"baseline_persons": len(base), "baseline_slope": round(float(slope(np.array(list(base.values())))), 2)}
for cond in ("feedback", "score"):
    x = load(os.path.join(HERE, "raw_opus.jsonl"), cond); ks = sorted(set(x) & set(base))
    a = np.array([x[k] for k in ks]); b = np.array([base[k] for k in ks])
    d = slope(a) - slope(b); rng = np.random.default_rng(8); ds = []
    for _ in range(4000):
        i = rng.integers(0, len(ks), len(ks)); ds.append(slope(a[i]) - slope(b[i]))
    ds = np.array(ds)
    la, lb = -np.log(a), -np.log(b); dl = lb - la; perm = np.array([(dl * rng.choice([-1, 1], len(dl))).mean() for _ in range(20000)])
    res[cond] = {"persons": len(ks), "slope": round(float(slope(a)), 2), "slope_baseline_same_persons": round(float(slope(b)), 2),
                 "slope_change": round(float(d), 2), "ci95": [round(float(c), 2) for c in np.percentile(ds, [2.5, 97.5])],
                 "p_slope_reduced_one_sided": round(float((ds >= 0).mean()), 4),
                 "logloss": round(float(la.mean()), 4), "logloss_baseline": round(float(lb.mean()), 4),
                 "p_logloss_improved_one_sided": round(float((np.sum(perm >= dl.mean()) + 1) / (len(perm) + 1)), 4),
                 "hit_rate": round(float((a > .5).mean()), 3), "mean_conf": round(float(np.maximum(a, 1 - a).mean()), 3),
                 "mean_conf_baseline": round(float(np.maximum(b, 1 - b).mean()), 3),
                 "hit_rate_excl_ties": round(float((a[a != .5] > .5).mean()), 3), "hit_rate_baseline_excl_ties": round(float((b[b != .5] > .5).mean()), 3),
                 "mean_conf_excl_ties": round(float(np.maximum(a[a != .5], 1 - a[a != .5]).mean()), 3), "mean_conf_baseline_excl_ties": round(float(np.maximum(b[b != .5], 1 - b[b != .5]).mean()), 3)}
json.dump(res, open(os.path.join(HERE, "analysis_opus.json"), "w"), indent=1); print(json.dumps(res, indent=1))
