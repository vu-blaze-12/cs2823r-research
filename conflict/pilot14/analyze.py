"""Pilot 14 pre-registered analysis (PLAN.md). Usage: analyze.py <model>"""
import json, os, sys
import numpy as np
from scipy.stats import wilcoxon
HERE = os.path.dirname(os.path.abspath(__file__)); model = sys.argv[1]
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold.json")))}
rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}
r13 = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, "..", "pilot13", f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}
lg = lambda p: np.log(np.clip(p, .01, .99) / (1 - np.clip(p, .01, .99)))
out = {"model": model}
for cell in ("unstated", "realnames"):
    ids = [i for i in rows if gold[i]["cell"] == cell]; items = sorted({gold[i]["item"] for i in ids})
    sl = lambda sel: float(np.polyfit(lg(np.array([gold[i]["p"] for i in sel])), lg(np.array([rows[i]["prob"] for i in sel])), 1)[0])
    by = {k: [i for i in ids if gold[i]["item"] == k] for k in items}; rng = np.random.default_rng(0)
    bs = [sl([i for k in rng.choice(items, len(items)) for i in by[k]]) for _ in range(2000)]
    pr = [(abs(rows[i]["prob"] - gold[i]["p"]), abs(r13[gold[i]["p13_id"]]["prob"] - gold[i]["p"])) for i in ids if gold[i]["p13_id"] in r13]
    out[cell] = {"n": len(ids), "slope": round(sl(ids), 3), "slope_CI": [round(np.percentile(bs, 2.5), 3), round(np.percentile(bs, 97.5), 3)],
                 "mae": round(float(np.mean([a for a, _ in pr])), 4), "mae_p13_same_claims": round(float(np.mean([b for _, b in pr])), 4),
                 "wilcoxon_vs_p13": round(float(wilcoxon([a for a, _ in pr], [b for _, b in pr]).pvalue), 5) if any(a != b for a, b in pr) else None,
                 "mean_signed_logit_shift": round(float(np.mean([lg(rows[i]["prob"]) - lg(gold[i]["p"]) for i in ids])), 3)}
json.dump(out, open(os.path.join(HERE, f"analysis_{model}.json"), "w"), indent=1); print(json.dumps(out, indent=1))
