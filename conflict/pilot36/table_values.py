"""Descriptive values for the paper's name table (Table 3), in the table's convention: hit rate excludes ties (q = 0.5),
as in Pilots 28, 34, 35. Rebuilds the per-person arrays with analyze.py's own code. Writes table_values.json."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.argv = [sys.argv[0], "final"]
ns = {"__file__": os.path.join(HERE, "analyze.py")}; exec(open(ns["__file__"]).read().split("\nT1 = pdiff")[0], ns)
def row(x):
    nt = x[x != .5]
    return {"n": len(x), "ties": int((x == .5).sum()), "slope": round(float(ns["slope"](x)), 2), "conf": round(float(np.maximum(x, 1 - x).mean()), 3),
            "hit_ties_excluded": round(float((nt > .5).mean()), 3), "logloss": round(float(-np.mean(np.log(x))), 3)}
out = {"fresh_named": row(ns["xn"]), "fresh_invented": row(ns["xi"]), "p35_unknown_named": row(ns["yn"]), "p35_unknown_invented": row(ns["yi"])}
print(json.dumps(out, indent=1)); json.dump(out, open(os.path.join(HERE, "table_values.json"), "w"), indent=1)
