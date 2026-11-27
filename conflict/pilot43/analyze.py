"""Pilot 43 confirmatory analysis (PLAN.md). Written before any Pilot 43 response. Usage: analyze.py | analyze.py simulate.
Sonnet on Pilot 36's fresh screened persons: T1 slope(invented) - slope(named) > 0, paired person bootstrap (as Pilot 36 T1)."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
SIM = len(sys.argv) > 1 and sys.argv[1] == "simulate"
src = open(os.path.join(ROOT, "pilot36", "analyze.py")).read()
pre = src[:src.index('if sys.argv[1] == "screen":')]                      # imports, design, MODELS
body = src[src.index("ns = {\"__file__\": os.path.join(ROOT, \"pilot15\""):src.index("if SIM:\n    rng = np.random.default_rng(36)")]
ns = {"__file__": os.path.join(ROOT, "pilot36", "analyze.py"), "__name__": "x"}; old = sys.argv; sys.argv = ["x", "final"]
exec(pre.replace('HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.join(ROOT, "pilot36")!r}'), ns); exec(body, ns); sys.argv = old
per_person, pdiff, desc, ok_rows, sg, null_p, slope = ns["per_person"], ns["pdiff"], ns["desc"], ns["ok_rows"], ns["sg"], ns["null_p"], ns["slope"]
keep = set(json.load(open(os.path.join(ROOT, "pilot36", "screen.json")))["keep_fresh"])
if SIM:
    rng = np.random.default_rng(43); u = rng.normal(1.4, 1.5, 170)
    f = lambda s: np.clip(sg((u + rng.normal(0, .3, 170)) / s), .02, .98); xn, xi = f(1.5), f(2.0)
else:
    p = os.path.join(HERE, "raw_editor_sonnet.jsonl")
    N = per_person(ok_rows(p, lambda i: i.endswith("-named"))); I = per_person(ok_rows(p, lambda i: i.endswith("-invented")))
    F = sorted(set(N) & set(I) & keep); xn = np.array([N[q] for q in F]); xi = np.array([I[q] for q in F])
res = {"simulated": SIM, "persons": len(xn), "T1_invented_minus_named": pdiff(xi, xn, 4301),
       "named": desc(xn), "invented": desc(xi), "named_slope_gt1_p": round(float(null_p(xn, slope(xn))), 4)}
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
