"""Figure: revealed (binary-menu) vs stated probabilities.
(a) Pilot 10, stated process: estimate vs exact posterior p_N.
(b) Pilot 11, real conflicts: fraction editor-accepted by estimate bin (calibration vs proxy)."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
REV, VER, INK, GRID = "#2a78d6", "#c4522a", "#0b0b0b", "#e4e3df"
fig, (a, b) = plt.subplots(1, 2, figsize=(9, 3.8), dpi=200)
r10 = json.load(open(os.path.join(ROOT, "pilot10", "analysis_sonnet.json")))["records"]
p = np.array([r["p"] for r in r10])
rv = [(r["p"], r["revealed"]) for r in r10 if r["revealed"] is not None]
a.plot([0, 1], [0, 1], color="#8a8984", lw=1, ls="--", zorder=1)
for t in [0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 0.9]: a.axhline(t, color=GRID, lw=0.6, zorder=0)
a.scatter([x for x, _ in rv], [y for _, y in rv], s=34, color=REV, edgecolor="white", lw=1.2, zorder=3, label="revealed (menu switch point)")
a.scatter(p, [r["verbal"] for r in r10], s=14, marker="D", color=VER, zorder=4, label="stated (PROB:)")
a.set_xlabel("exact posterior $p_N$"); a.set_ylabel("Sonnet's probability"); a.set_title("(a) Stated process: exact gold", fontsize=9, loc="left")
a.set_xlim(0, 1); a.set_ylim(0, 1); a.legend(frameon=False, fontsize=7, loc="upper left")
C = json.load(open(os.path.join(ROOT, "pilot11", "analysis_sonnet.json")))["claims"].values()
edges = np.array([0, 0.2, 0.4, 0.6, 0.8, 1.0001])
def cal(key):
    xs, ys, ns = [], [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        g = [c for c in C if c[key] is not None and lo <= c[key] < hi]
        if g: xs.append(np.mean([c[key] for c in g])); ys.append(np.mean([c["y"] for c in g])); ns.append(len(g))
    return np.array(xs), np.array(ys), np.array(ns)
b.plot([0, 1], [0, 1], color="#8a8984", lw=1, ls="--", zorder=1)
for key, col, mk, lab, off in (("rev", REV, "o", "revealed", -0.01), ("verbal", VER, "D", "stated", 0.01)):
    x, y, n = cal(key)
    b.plot(x + off, y, "-", color=col, lw=1.5, zorder=2)
    b.scatter(x + off, y, s=12 + 2.2 * n, marker=mk, color=col, edgecolor="white", lw=1, zorder=3, label=f"{lab} (marker area ∝ n)")
b.set_xlabel("Sonnet's probability (bin mean)"); b.set_ylabel("fraction = editor-accepted value")
b.set_title("(b) Real Wikidata conflicts: underconfident vs editors", fontsize=9, loc="left")
b.set_xlim(0, 1); b.set_ylim(-0.02, 1.02); b.legend(frameon=False, fontsize=7, loc="upper left")
for ax in (a, b):
    ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "beliefs.png")); print("saved figs/beliefs.png")
