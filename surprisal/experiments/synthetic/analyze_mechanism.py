"""Mechanism controls for the E2 horizon (review W1/W2).

Compares invention bits on the 30 gap items across training for three imitators:
- XM3: transformer with interpolating cross-entropy;
- XM3ls: the same transformer with label smoothing 0.05, which is non-interpolating;
- a Witten-Bell trigram counting imitator (ngram_baseline.py), the "evidence of absence" rate.

Output: figures/fig_mechanism.png
"""
import os, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); steps = [500, 1000, 2000, 4000, 8000, 12000]
def inv(t, s):
    f = os.path.join(H, "results", f"{t}_s{s}_macro_items.csv" if s != 12000 else f"{t}_macro_items.csv")
    g = pd.read_csv(f); g = g[g.type == "gap"]; return (-np.log2(g.p_def_solving)).mean(), (-np.log2(g.p_def_new)).mean()
ng = pd.read_csv(os.path.join(H, "results", "ngram_invention.csv")).set_index("step")
fig, ax = plt.subplots(figsize=(6.2, 4))
for t, c, lab in [("XM3", "#c0392b", "transformer, interpolating CE (XM3)"), ("XM3ls", "#2980b9", "transformer, label smoothing 0.05 (XM3ls)")]:
    v = [inv(t, s) for s in steps]
    ax.plot(steps, [a for a, _ in v], "o-", c=c, label=lab + ": invention bits")
    ax.plot(steps, [b for _, b in v], "s--", c=c, alpha=.6, label=lab + ": any-new-DEF bits")
ax.plot(steps, ng.loc[steps, "inv"], "k^:", label="Witten-Bell trigram (counting): invention bits")
ax.set_xscale("log", base=2); ax.set_xlabel("training step"); ax.set_ylabel("bits (30 gap items, mean)")
ax.set_title("Removing interpolation removes the late acceleration"); ax.legend(fontsize=6.5)
plt.tight_layout(); plt.savefig(os.path.join(H, "figures", "fig_mechanism.png"), dpi=150)
