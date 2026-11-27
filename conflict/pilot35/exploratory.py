"""Pilot 35 exploratory checks (not pre-registered; run after the confirmatory analysis). Paired person bootstrap of the
invented-minus-named change in hit rate and mean confidence, to see whether the invented name removed evidence here."""
import json, os, sys
sys.argv = [sys.argv[0]]; HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "analyze.py")).read().split("\nres = {")[0]
ns = {"__file__": os.path.join(HERE, "analyze.py")}; exec(src, ns)
np, xi, xn, pdiff = ns["np"], ns["xi"], ns["xn"], ns["pdiff"]
hit = lambda x: float((x > .5).mean() + .5 * (x == .5).mean())
conf = lambda x: float(np.maximum(x, 1 - x).mean())
out = {"hit_invented_minus_named": pdiff(xi, xn, 71, hit), "conf_invented_minus_named": pdiff(xi, xn, 72, conf),
       "flips": {"named_right_invented_wrong": int(((xn > .5) & (xi < .5)).sum()), "named_wrong_invented_right": int(((xn < .5) & (xi > .5)).sum())}}
print(json.dumps(out, indent=1)); json.dump(out, open(os.path.join(HERE, "exploratory.json"), "w"), indent=1)
