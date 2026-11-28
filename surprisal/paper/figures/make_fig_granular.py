"""Appendix figure (Round 17): granular decomposition of gap distance, paper-styled re-plot of
experiments/synthetic2/figures/fig_granular.pdf (made by experiments/synthetic2/fig_granular.py).

Per run, two stacked bars (left: early checkpoint, light; right: late checkpoint, dark) split mean gap distance by
the exact chain rule p(D|q) = P(new-class DEF) x P(direction-consistent | new) x P(solving | consistent) x P(D | solving DEF):
A = whether (propose any new idea), B = which class (direction filter), C = which idea (within-filter selection),
E = how (execution). Reaction-world runs 1k -> 12k; pretrained Qwen runs (QRW0, QRW1) 500 -> 2000.
Input: experiments/synthetic2/results/granular_decomp.csv (written by granular_decomp.py). Nothing is recomputed.
Run: ../../.venv/bin/python make_fig_granular.py   (writes fig_granular.pdf next to this file)
"""
import os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__))
d = pd.read_csv(os.path.join(H, "..", "..", "experiments", "synthetic2", "results", "granular_decomp.csv"))
plt.rcParams.update({"font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False})
LV = [("A", "whether (propose any new idea)", "#D55E00"), ("B", "which class (direction)", "#0072B2"),
      ("C", "which idea (selection)", "#009E73"), ("E", "how (execution)", "#CC79A7")]
fig, ax = plt.subplots(figsize=(6.75, 2.3))
x = np.arange(len(d)); w = 0.38
for when, off, alpha in [("early", -w / 2, 0.45), ("late", w / 2, 1.0)]:
    bottom = np.zeros(len(d))
    for k, lab, col in LV:
        v = d[f"{k}_{when}"].clip(lower=0).values
        ax.bar(x + off, v, w * 0.92, bottom=bottom, color=col, alpha=alpha, edgecolor="white", linewidth=0.4,
               label=lab if when == "late" else None)
        bottom += v
lab = lambda a: f"{a // 1000}k" if a >= 1000 else str(a)
ax.set_xticks(x); ax.set_xticklabels([f"{r}\n{lab(a)}$\\to${lab(b)}" for r, a, b in zip(d.run, d.early, d.late)], fontsize=6.2)
ax.set_ylabel("gap distance (bits)"); ax.grid(axis="y", alpha=0.25, lw=0.5)
ax.legend(fontsize=6.2, ncol=4, loc="upper left", frameon=False, bbox_to_anchor=(0, 1.13))
plt.tight_layout(); plt.savefig(os.path.join(H, "fig_granular.pdf"))
