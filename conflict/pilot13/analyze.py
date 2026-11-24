"""Pilot 13 pre-registered analysis (PLAN.md). Usage: analyze.py <model>"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); model = sys.argv[1]; Y = 400
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold.json")))}
rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}
lg = lambda p: np.log(np.clip(p, .01, .99) / (1 - np.clip(p, .01, .99)))
ids = sorted(rows); items = sorted({gold[i]["item"] for i in ids})
def slope(sel):
    x = lg(np.array([gold[i]["p"] for i in sel])); y = lg(np.array([rows[i]["prob"] for i in sel])); return float(np.polyfit(x, y, 1)[0])
rng = np.random.default_rng(0); by = {k: [i for i in ids if gold[i]["item"] == k] for k in items}
bs = [slope([i for k in rng.choice(items, len(items)) for i in by[k]]) for _ in range(2000)]
def post(ea, eb):
    pa = (ea + (1 - ea) / Y) * (1 - eb) / Y; pb = (eb + (1 - eb) / Y) * (1 - ea) / Y; po = (Y - 2) * (1 - ea) * (1 - eb) / Y ** 2
    z = pa + pb + po; return pa / z, pb / z
rules = {"exact (a+1)/(n+2)": lambda a, n: (a + 1) / (n + 2), "no shrinkage a/n": lambda a, n: min(max(a / n, 1e-3), 1 - 1e-3), "ignore record 0.5": lambda a, n: 0.5}
fit = {}
for name, f in rules.items():
    err = []
    for i in ids:
        g = gold[i]; pa, pb = post(f(g["a1"], g["n1"]), f(g["a2"], g["n2"])); err.append(abs((pa if g["side"] == "A" else pb) - rows[i]["prob"]))
    fit[name] = round(float(np.mean(err)), 4)
pairs = [(rows.get(f"p13-item{k:02d}-A"), rows.get(f"p13-item{k:02d}-B")) for k in items]
out = {"model": model, "n": len(ids), "t1_slope": round(slope(ids), 3), "slope_CI": [round(np.percentile(bs, 2.5), 3), round(np.percentile(bs, 97.5), 3)],
       "t2_mean_abs_err": round(float(np.mean([abs(rows[i]["prob"] - gold[i]["p"]) for i in ids])), 4),
       "expl_rule_mae": fit, "expl_sum_gt_1.02": f"{sum(a['prob'] + b['prob'] > 1.02 for a, b in pairs if a and b)}/{sum(1 for a, b in pairs if a and b)}"}
json.dump(out, open(os.path.join(HERE, f"analysis_{model}.json"), "w"), indent=1); print(json.dumps(out, indent=1))
