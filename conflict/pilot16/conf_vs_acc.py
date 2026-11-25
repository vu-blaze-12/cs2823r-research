"""Exploratory (post hoc, 2026-11-25): Pilot 16 editor question. Per model: how often the side the model favours is the
side editors kept (hit rate), against the model's mean confidence in that side; by confidence band. Person bootstrap CIs."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
def q(m):
    rows = {}
    for r in map(json.loads, open(os.path.join(HERE, f"raw_{m}.jsonl"))):
        if r["audit_ok"] and r.get("prob") is not None: rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return np.array([v["acc"] / (v["acc"] + v["dep"]) for v in per.values() if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0])
out = {}
for m in ("haiku", "sonnet", "opus"):
    x = q(m); x = x[x != 0.5]; conf = np.maximum(x, 1 - x); hit = (x > 0.5).astype(float)
    rng = np.random.default_rng(0); gaps = []
    for _ in range(4000):
        i = rng.integers(0, len(x), len(x)); gaps.append(hit[i].mean() - conf[i].mean())
    bands = {}
    for lo, hi in ((0.5, 0.65), (0.65, 0.8), (0.8, 1.01)):
        s = (conf > lo) & (conf <= hi) if lo > 0.5 else (conf > lo) & (conf <= hi)
        if s.sum(): bands[f"({lo},{min(hi,1)}]"] = {"n": int(s.sum()), "mean_conf": round(float(conf[s].mean()), 3), "hit_rate": round(float(hit[s].mean()), 3)}
    out[m] = {"persons_nontied": int(len(x)), "hit_rate": round(float(hit.mean()), 3), "mean_conf": round(float(conf.mean()), 3),
              "hit_minus_conf": round(float(hit.mean() - conf.mean()), 3), "ci95": [round(float(c), 3) for c in np.percentile(gaps, [2.5, 97.5])], "bands": bands}
    print(m, out[m])
json.dump(out, open(os.path.join(HERE, "conf_vs_acc.json"), "w"), indent=1)
