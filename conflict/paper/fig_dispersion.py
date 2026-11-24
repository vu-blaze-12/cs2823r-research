"""Figure 7: ideal rate vs number of regions holding the dependent facts (longctx Tiers 3, 3c, 4, 4b), lambda = 0.
Short-archive control shown as a dashed reference per model. Reads longctx/analysis*_<model>.json."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); LC = os.path.join(HERE, "..", "longctx")
sys.argv = sys.argv[:1]
SCAT_X = 95  # median number of target blocks when fully scattered (dose.py)
COL = {"haiku": "#2a78d6", "sonnet": "#c4522a"}


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


fig, ax = plt.subplots(figsize=(5.6, 3.6), dpi=200)
for model, col in COL.items():
    R = {}
    for f in ("analysis3", "analysis3c", "analysis4", "analysis4b"):
        p = os.path.join(LC, f"{f}_{model}.json")
        if os.path.exists(p): R.update(json.load(open(p))["records"])
    if not R: continue
    pts = []
    for K, key in ((1, "t3c-item{:02d}-long-L0"), (2, "t4-k2-item{:02d}-L0"), (4, "t4-k4-item{:02d}-L0"), (8, "t4-k8-item{:02d}-L0"),
                   (16, "t4-k16-item{:02d}-L0"), (32, "t4-k32-item{:02d}-L0"), (SCAT_X, "t3-item{:02d}-long-L0")):
        hits = [R[key.format(k)]["ideal_hit"] for k in range(20) if key.format(k) in R]
        if hits: pts.append((K, sum(hits), len(hits)))
    xs = [p[0] for p in pts]; ys = [p[1] / p[2] for p in pts]
    lo, hi = zip(*[wilson(p[1], p[2]) for p in pts])
    ax.fill_between(xs, lo, hi, color=col, alpha=0.12, linewidth=0) if len(pts) == 7 else ax.errorbar(xs, ys, yerr=[np.array(ys) - lo, np.array(hi) - ys], fmt="none", ecolor=col, alpha=0.5, capsize=3)
    full = len(pts) == 7  # only measured K values; sparse curves get a dotted connector (no interpolation implied)
    ax.plot(xs, ys, "-" if full else ":", color=col, lw=2 if full else 1.2)
    ax.plot(xs, ys, "o", color=col, ms=6, markeredgecolor="white", markeredgewidth=1.5,
            label=f"{model.capitalize()} 5.5, long (~123k tokens)" + ("" if full else ", K = 1 and all only"))
    short = [R[f"t3-item{k:02d}-short-L0"]["ideal_hit"] for k in range(20) if f"t3-item{k:02d}-short-L0" in R]
    if short:
        ax.axhline(sum(short) / len(short), color=col, ls="--", lw=1.2, label=f"{model.capitalize()}, short control (~145 lines)")
ax.set_xscale("log", base=2)
ax.set_xticks([1, 2, 4, 8, 16, 32, SCAT_X]); ax.set_xticklabels(["1", "2", "4", "8", "16", "32", "all\n(~95)"])
ax.set_xlabel("regions holding the dependent facts (same lines, same archive)")
ax.set_ylabel("Bayes-optimal answer rate (λ = 0)")
ax.set_ylim(0, 1.02); ax.grid(axis="y", color="#e4e3df", lw=0.8); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.legend(frameon=False, fontsize=7, loc="lower left")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "dispersion.png")); print("saved figs/dispersion.png")
