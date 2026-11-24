"""Discovery-yield figure (Round 5): compact re-plot of experiments/discovery_yield.png.

(a) Expected fraction of gap items found by best-of-N with a perfect verifier, N = 16,384, along training.
(b) Combinational success (unforced), same checkpoints.
(c) Propose early / execute late: DEF line from step 500, continuation from the step on the x-axis (analytic).
Input: experiments/discovery_yield.csv (written by experiments/discovery_yield.py). Nothing is recomputed here.
Run: ../../.venv/bin/python make_fig_yield.py   (writes fig_yield.pdf next to this file)
"""
import os, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__))
df = pd.read_csv(os.path.join(H, "..", "..", "experiments", "discovery_yield.csv"))
STEPS = [500, 1000, 2000, 4000, 8000, 12000]
VERM, BLUE, GREEN, ORANGE, PURPLE, BLACK = "#D55E00", "#0072B2", "#009E73", "#E69F00", "#CC79A7", "#000000"
STYLE = {"W2:RW2": (VERM, "o", "-", "RW2"), "W2:RW2r1": (ORANGE, "s", "-", "RW2r1"),
         "W1:XM3": (BLUE, "^", "--", "XM3"), "W1:XM3r1": (GREEN, "v", "--", "XM3r1"),
         "W1:XM3s2": (PURPLE, "D", "--", "XM3s2"), "W1:XM3L": (BLACK, "x", "--", "XM3L")}
plt.rcParams.update({"font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False,
                     "lines.linewidth": 1.3, "lines.markersize": 3.5})
fig, ax = plt.subplots(1, 3, figsize=(6.75, 1.85), sharey=True)
cols = [("cov_16384", "(a) gap items found, $N{=}16{,}384$"), ("comb_success", "(b) combinational success"),
        ("hybrid_cov_16384", "(c) propose@0.5k, execute@step")]
for a, (col, title) in zip(ax, cols):
    for run, (c, m, ls, lab) in STYLE.items():
        g = df[df.run == run].set_index("step").loc[STEPS]
        a.plot(STEPS, g[col], m + ls, c=c, label=lab)
    a.set_title(title, fontsize=7.5); a.set_xscale("log", base=2); a.set_xticks(STEPS)
    a.set_xticklabels(["0.5k", "1k", "2k", "4k", "8k", "12k"]); a.minorticks_off()
    a.set_xlabel("training step"); a.set_ylim(-0.02, 1.02); a.grid(alpha=0.25, lw=0.5)
ax[0].set_ylabel("fraction")
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc="center right", frameon=False, fontsize=6.8, title="solid: reaction\ndashed: graph", title_fontsize=6.3)
plt.tight_layout(rect=(0, 0, 0.87, 1)); plt.savefig(os.path.join(H, "fig_yield.pdf"))
