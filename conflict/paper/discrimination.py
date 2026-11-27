"""Exploratory (not pre-registered): does the name cue change calibration (recalibration slope) or discrimination (AUC)?
Idea borrowed from the surprisal project's "proposal vs recognition" split: a cue can rescale confidence while leaving
the model's ranking of right vs wrong intact, or it can remove information and degrade the ranking.
AUC on the symmetric representation: each person contributes (x, label 1) and (1 - x, label 0), x = P(accepted).
Paired person bootstrap (4,000 draws) for invented - named. Inputs are each pilot's own per-person arrays, rebuilt by
running the pilot's analysis code up to the point where they exist. Usage: discrimination.py [pilot36]."""
import json, os, sys
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
def arrays(pilot, split, names, argv=None):
    path = os.path.join(ROOT, pilot, "analyze.py"); src = open(path).read().split(split)[0]
    ns = {"__file__": path, "__name__": "x"}; old = sys.argv; sys.argv = argv or [path]
    try: exec(src, ns)
    finally: sys.argv = old
    return [np.asarray(ns[n]) if not callable(n) else n(ns) for n in names]
def auc(x):
    s = np.r_[x, 1 - x]; y = np.r_[np.ones(len(x)), np.zeros(len(x))]
    pos, neg = s[y == 1], s[y == 0]
    return float(((pos[:, None] > neg[None, :]).mean() + .5 * (pos[:, None] == neg[None, :]).mean()))
def pdiff(xa, xb, f, seed=7, B=4000):
    rng = np.random.default_rng(seed); ds = []
    for _ in range(B):
        i = rng.integers(0, len(xa), len(xa)); ds.append(f(xa[i]) - f(xb[i]))
    return {"named": round(f(xb), 3), "invented": round(f(xa), 3), "diff": round(f(xa) - f(xb), 3), "ci95": [round(float(c), 3) for c in np.percentile(ds, [2.5, 97.5])]}
sets = {
    "P28 Opus (screened, 131)": ("pilot28", '\nxn = X["opus"][0]', [lambda ns: ns["X"]["opus"][0], lambda ns: ns["X"]["opus"][1]]),
    "P28 Sonnet (screened, 129)": ("pilot28", '\nxn = X["opus"][0]', [lambda ns: ns["X"]["sonnet"][0], lambda ns: ns["X"]["sonnet"][1]]),
    "P34 Haiku (screened, 121)": ("pilot34", '\nres["T1_haiku', ["xn", "xi"]),
    "P35 Opus (unscreened, 134)": ("pilot35", "\nres = {", ["xn", "xi"]),
}
if len(sys.argv) > 1 and sys.argv[1] == "pilot36":
    sets["P36 Opus (fresh screened)"] = ("pilot36", "\nT1 = pdiff", ["xn", "xi"])
    sets["P35 Opus, unknown to both (P36 screen)"] = ("pilot36", "\nT1 = pdiff", ["yn", "yi"])
    sets["P35 Opus, known (P36 screen)"] = ("pilot36", "\nT1 = pdiff", ["kn", "ki"])
out = {}
for name, (pilot, split, ns_names) in sets.items():
    argv = [os.path.join(ROOT, pilot, "analyze.py"), "final"] if pilot == "pilot36" else None
    xn, xi = arrays(pilot, split, ns_names, argv)
    out[name] = {"n": len(xn), "AUC": pdiff(xi, xn, auc)}
    print(f"{name:42s} n={len(xn):3d}  AUC named {out[name]['AUC']['named']:.3f} invented {out[name]['AUC']['invented']:.3f}  diff {out[name]['AUC']['diff']:+.3f} {out[name]['AUC']['ci95']}")
json.dump(out, open(os.path.join(ROOT, "paper", "discrimination.json"), "w"), indent=1)
