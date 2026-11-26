"""Descriptive (WHERE_PLAN.md): where does Opus's compression sit? Run once on Pilot 28 clean Opus named forecasts."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
src = open(os.path.join(HERE, "analyze.py")).read().split("def mean_q")[0]
sys.argv = ["x"] + sys.argv[1:]; ns = {"__file__": os.path.join(HERE, "analyze.py")}; exec(src, ns)
slope, boot, lg, sg = ns["slope"], ns["boot"], ns["lg"], ns["sg"]
D = ns["D"]; named = D[("opus", "named")]
P = sorted(set.intersection(*map(set, named)))
x = np.clip(sg(np.array([np.mean([lg(s[p]) for s in named]) for p in P])), .02, .98)
design = {d["qid"]: d for d in json.load(open(os.path.join(ROOT, "pilot19", "design.json")))}
gap = np.array([abs(design[p]["accepted"] - design[p]["deprecated"]) for p in P])
onedig = np.array([sum(a != b for a, b in zip(str(design[p]["accepted"]), str(design[p]["deprecated"]))) == 1 for p in P])
conf = np.maximum(x, 1 - x); hit = (x > .5).astype(float)
res = {"persons": len(P), "slope_all": round(float(slope(x)), 3), "ci_all": [round(float(c), 3) for c in boot(x, slope)], "bins": []}
for lo, hi in [(.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.01)]:
    m = (conf >= lo) & (conf < hi) & (x != .5)
    res["bins"].append({"bin": f"[{lo},{min(hi,1)})", "n": int(m.sum()), "mean_conf": round(float(conf[m].mean()), 3) if m.any() else None, "hit": round(float(hit[m].mean()), 3) if m.any() else None})
def sub(mask, name):
    xs = x[mask]; res[name] = {"n": int(mask.sum()), "slope": round(float(slope(xs)), 3), "ci95": [round(float(c), 3) for c in boot(xs, slope)]}
sub(conf < .9, "without_top_bin"); sub(gap < 50, "without_gap_ge_50"); sub(~onedig, "without_one_digit"); sub((gap < 50) & ~onedig, "without_obvious")
print(json.dumps(res, indent=1))
if "simulate" not in sys.argv: json.dump(res, open(os.path.join(HERE, "where.json"), "w"), indent=1)
