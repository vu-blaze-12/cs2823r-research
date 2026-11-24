"""Figure 4: revealed credibility (Pilot 4, Sonnet). Cell (row, col) = revealed P(row's claim is right) when row's source
type conflicts with col's, from the lambda-sweep bracket [w_lo, w_hi] averaged over the two counterbalanced duels.
Rows/cols ordered by the revealed ranking. w is P(first-listed source is right) in pilot4/analysis.json. Compression: even the most extreme pair stays below ~0.93."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(HERE, "..", "pilot4", "analysis.json")))
order = ["parish", "registry", "bible", "obituary", "wiki", "forum"]
label = {"parish": "parish register", "registry": "civil registry", "bible": "family Bible", "obituary": "obituary",
         "wiki": "wiki article", "forum": "anonymous forum"}
M = np.full((6, 6), np.nan); acc = {}
for key, d in A["duels"].items():
    a, b, _ = key.split("|")
    w = (d["w_lo"] + d["w_hi"]) / 2          # revealed P(source a's claim is right) from the lambda sweep
    acc.setdefault((a, b), []).append(w)
for (a, b), v in acc.items():
    i, j = order.index(a), order.index(b); M[i, j] = np.mean(v); M[j, i] = 1 - np.mean(v)
fig, ax = plt.subplots(figsize=(5.2, 4.4), dpi=200)
cmap = matplotlib.colormaps["Blues"].copy(); cmap.set_bad("#f1f0ec")
im = ax.imshow(M, cmap=cmap, vmin=0, vmax=1)
for i in range(6):
    for j in range(6):
        if not np.isnan(M[i, j]): ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=7, color="white" if M[i, j] > 0.6 else "#0b0b0b")
ax.set_xticks(range(6)); ax.set_xticklabels([label[o] for o in order], rotation=35, ha="right", fontsize=7)
ax.set_yticks(range(6)); ax.set_yticklabels([label[o] for o in order], fontsize=7)
ax.set_xlabel("conflicting source (column)", fontsize=8); ax.set_ylabel("source (row)", fontsize=8)
cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04); cb.set_label("revealed P(row's claim is right)", fontsize=7); cb.ax.tick_params(labelsize=7)
ax.set_title("Revealed credibility (Sonnet): ordered but compressed", fontsize=9, loc="left")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "credibility.png")); print("saved; max off-diagonal", np.nanmax(M))
