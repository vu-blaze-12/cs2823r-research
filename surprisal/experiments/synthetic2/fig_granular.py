"""Figure: granular decomposition of gap distance (results/granular_decomp.csv) -> figures/fig_granular.{png,pdf}."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

d = pd.read_csv("results/granular_decomp.csv")
lv = [("A", "whether (propose new)", "#c0392b"), ("B", "which class (direction)", "#2471a3"),
      ("C", "which idea (selection)", "#229954"), ("E", "how (execution)", "#7d3c98")]
fig, ax = plt.subplots(figsize=(11, 4.2))
x = np.arange(len(d)); w = 0.38
for j, (when, off) in enumerate([("early", -w / 2), ("late", w / 2)]):
    bottom = np.zeros(len(d))
    for k, lab, col in lv:
        v = d[f"{k}_{when}"].clip(lower=0).values
        ax.bar(x + off, v, w * 0.95, bottom=bottom, color=col, alpha=0.55 if when == "early" else 0.95,
               label=lab if when == "late" else None, edgecolor="white", linewidth=0.5)
        bottom += v
ax.set_xticks(x); ax.set_xticklabels([f"{r}\n{a // 1000 if a >= 1000 else a}{'k' if a >= 1000 else ''}→{b // 1000}k" for r, a, b in zip(d.run, d.early, d.late)], fontsize=7.5)
ax.set_ylabel("bits (mean over gap items)")
ax.set_title("Where imitation loses the bits: gap distance split by level of specificity (left bar early, right bar late)", fontsize=10)
ax.legend(fontsize=8, ncol=4, loc="upper left"); ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
for e in ["png", "pdf"]:
    fig.savefig(f"figures/fig_granular.{e}", dpi=150)
print("saved")
