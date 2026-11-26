"""Figure 1: the lambda-path is the upper convex hull of (p_N, p_N I(N)); it jumps from a year to a disjoint decade.
Posterior: 0.4 on 1957, 0.06 on each year of the 1960s; years 1600-1999 (the benchmark range), uniform prior (theory/NOTES.md Prop. B)."""
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

YEARS = list(range(1600, 2000)); n = len(YEARS); H = math.log2(n)
post = {1957: 0.4, **{y: 0.06 for y in range(1960, 1970)}}
nodes = [("root", YEARS)] + [(f"{c}s (century)", range(c, min(c + 100, 2000))) for c in range(1600, 2000, 100)] \
      + [(f"{d}s", range(d, d + 10)) for d in range(1600, 2000, 10)] + [(str(y), [y]) for y in YEARS]
pts = []
for name, S in nodes:
    p = sum(post.get(y, 0) for y in S)
    if p == 0: continue
    I = -math.log2(len(S) / n) / H
    pts.append((name, p, p * I))
# upper hull from max-u to root, by lambda sweep
path = []
for lam in np.linspace(0, 3, 3001):
    best = max(pts, key=lambda t: (t[2] + lam * t[1], t[1]))
    if not path or path[-1][0] != best[0]:
        path.append((best[0], best[1], best[2], lam))

INK, MUTED, ACC, SURF = "#0b0b0b", "#8a8984", "#2a78d6", "#fcfcfb"
fig, ax = plt.subplots(figsize=(5.6, 3.8), dpi=200)
fig.patch.set_facecolor(SURF); ax.set_facecolor(SURF)
xs, ys = [t[1] for t in pts], [t[2] for t in pts]
ax.scatter(xs, ys, s=22, color=MUTED, zorder=2, linewidths=0)
ax.plot([t[1] for t in path], [t[2] for t in path], color=ACC, lw=2, zorder=3)
ax.scatter([t[1] for t in path], [t[2] for t in path], s=46, color=ACC, zorder=4, edgecolors=SURF, linewidths=2)
off = {"1957": (8, 6), "1960s": (6, -26), "1900s (century)": (-10, -30), "root": (-14, 8)}
for name, p, u, lam in path:
    lab = f"{name}\nλ ≥ {lam:.2f}" if lam > 0 else f"{name}\nλ = 0"
    ax.annotate(lab, (p, u), textcoords="offset points", xytext=off.get(name, (6, 6)), fontsize=7.5, color=INK,
                ha="right" if off.get(name, (6, 6))[0] < 0 else "left")
for lab, (x, y), dx in (("1950s (contains 1957)", (0.4, 0.4 * 0.6168), 8), ("root (abstain)", (1.0, 0.0), -8), ("each year 1960-69", (0.06, 0.06), 8)):
    ax.annotate(lab, (x, y), textcoords="offset points", xytext=(dx, 4), fontsize=7, color=MUTED, ha="left" if dx > 0 else "right")
ax.set_xlabel("posterior mass  $p_N$", fontsize=9, color=INK)
ax.set_ylabel("$p_N\\cdot I(N)$", fontsize=9, color=INK)
ax.set_title("The ideal answer follows the upper hull as λ grows,\nand jumps from 1957 to the disjoint 1960s", fontsize=9, color=INK, loc="left")
for s in ("top", "right"): ax.spines[s].set_visible(False)
for s in ("left", "bottom"): ax.spines[s].set_color(MUTED)
ax.tick_params(colors=MUTED, labelsize=7.5)
ax.set_xlim(-0.02, 1.08); ax.set_ylim(-0.03, 0.45)
fig.tight_layout(); fig.savefig("paper/figs/hull.png", facecolor=SURF)
print([(t[0], round(t[3], 3)) for t in path])
