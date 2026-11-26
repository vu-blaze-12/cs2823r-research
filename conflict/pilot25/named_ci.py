"""Descriptive: bootstrap CI for Sonnet's new named-arm slope (for the slopes figure). Uses analyze.py's loaders."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "analyze.py")).read().split("P = sorted(set(N1) & set(A1))")[0]
sys.argv = ["x"]; ns = {"__file__": os.path.join(HERE, "analyze.py")}; exec(src, ns)
import numpy as np
x = np.array(list(ns["N1"].values())); b = ns["slope"](x); ci = ns["boot"](x, ns["slope"])
out = {"named_new": {"n": len(x), "slope": round(float(b), 3), "ci95": [round(float(c), 3) for c in ci]}}
json.dump(out, open(os.path.join(HERE, "named_ci.json"), "w"), indent=1); print(out)
