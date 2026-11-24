"""Figure 2: the bound ladder on simulated policies (revealed/results/power.json; 150 items x 21-problem batteries).
true regret >= charitable regret (reliabilities free) >= eps* (any belief). Labels: detection rate of each gold-free bound."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(os.path.join(HERE, "..", "revealed", "results", "power.json")))
pol = [("ideal", "ideal"), ("tempered_T3", "overconfident\n(tempered, T=3)"), ("threshold_0.5", "commit if p>0.5"),
       ("coarsen_by_lambda_MAP", "coarsen with λ"), ("noisy_ideal_0.2", "noisy ideal\n(20%)")]
C = {"true": "#0b0b0b", "char": "#2a78d6", "eps": "#c4522a"}
fig, ax = plt.subplots(figsize=(7.2, 3.4), dpi=200)
x = np.arange(len(pol)); w = 0.26
for k, (key, lab, col) in enumerate((("mean_regret", "true regret (needs gold)", C["true"]), ("mean_charitable_regret", "charitable regret (gold-free, model family)", C["char"]),
                                     ("mean_eps_free", "ε* (gold- and model-free)", C["eps"]))):
    vals = [D[p][key] for p, _ in pol]
    ax.bar(x + (k - 1) * w, vals, width=w - 0.03, color=col, label=lab, zorder=2)
for i, (p, _) in enumerate(pol):
    top = max(D[p]["mean_regret"], D[p]["mean_charitable_regret"]) + 0.012
    ax.text(i, top, f"detected: {D[p]['detected_charitable']:.0%} / {D[p]['detected_free']:.0%}", ha="center", fontsize=6.5, color="#4a4a48")
ax.set_xticks(x); ax.set_xticklabels([l for _, l in pol], fontsize=7.5)
ax.set_ylabel("mean regret per problem", fontsize=8); ax.set_ylim(0, 0.25)
ax.set_title("Nested gold-free bounds (simulated policies; detection: charitable / ε*)", fontsize=9, loc="left")
ax.legend(frameon=False, fontsize=7, loc="upper left")
ax.grid(axis="y", color="#e4e3df", lw=0.6); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "ladder.png")); print("saved")
