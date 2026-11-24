"""Figure 3: copies vs independent corroboration (Pilot 2, Sonnet).
(a) share of answers that move toward the repeated claim, by arm (tests.lean_counts), Wilson 95% intervals.
(b) charitable regret (Theta-regret with reliabilities free) as a function of the weight given to repeated support:
    copy weight w for declared/cited copies (analysis.json batteries); weight v on 4 apparently independent papers
    (independent_weight.py, exploratory; mean of the two items). Minimum = revealed weight."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); A = json.load(open(os.path.join(HERE, "..", "pilot2", "analysis.json")))
lean = A["tests"]["lean_counts"]
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return c - h, c + h
INK, MUTED, C1, C2, C3 = "#0b0b0b", "#8a8984", "#2a78d6", "#7a5cc4", "#c4522a"
fig, (a, b) = plt.subplots(1, 2, figsize=(9, 3.5), dpi=200, gridspec_kw={"width_ratios": [1, 1.25]})
arms = [("k0", "no repeat"), ("declared_k4", "4 declared\ncopies"), ("cited_k4", "4 citing\ncopies"), ("independent_k4", "4 independent-\nlooking papers")]
for i, (k, lab) in enumerate(arms):
    m, n = lean[k]; lo, hi = wilson(m, n)
    a.bar(i, m / n, width=0.6, color=C3 if k.startswith("indep") else C1, zorder=2)
    a.errorbar(i, m / n, yerr=[[m / n - lo], [hi - m / n]], color=INK, capsize=3, lw=1, zorder=3)
    a.text(i, hi + 0.02, f"{m}/{n}", ha="center", fontsize=7)
a.set_xticks(range(4)); a.set_xticklabels([l for _, l in arms], fontsize=7)
a.set_ylabel("answers moving toward the repeated claim", fontsize=8); a.set_ylim(0, 0.6)
a.set_title("(a) Copies never move the answer", fontsize=9, loc="left")
reg = {}
for key, v in A["batteries"].items():
    arm = key.split("|")[1]
    if arm in ("declared", "cited"):
        for w, d in v["by_copy_weight"].items(): reg.setdefault(arm, {}).setdefault(float(w), []).append(d["charitable_regret"])
for arm, col in (("declared", C1), ("cited", C2)):
    ws = sorted(reg[arm]); b.plot(ws, [np.mean(reg[arm][w]) for w in ws], "-o", color=col, ms=5, lw=1.8, label=f"{arm} copies: weight w")
vs = [0, 0.1, 0.25, 0.5, 0.75, 1.0]; ind = np.mean([[0.020, 0.021, 0.041, 0.294, 0.298, 0.298], [0.000, 0.004, 0.020, 0.075, 0.078, 0.078]], axis=0)
b.plot(vs, ind, "-s", color=C3, ms=5, lw=1.8, label="independent-looking papers: weight v")
b.axvspan(0, 0.25, color="#e4e3df", zorder=0); b.text(0.02, 0.44, "revealed weight\n≈ 0–0.25", fontsize=7, color=MUTED)
b.set_xlabel("weight given to repeated support (0 = ignore, 1 = count fully)", fontsize=8)
b.set_ylabel("charitable regret (lower = rationalisable)", fontsize=8)
b.set_title("(b) Revealed weight on repeated support", fontsize=9, loc="left")
b.legend(frameon=False, fontsize=7, loc="center right")
for ax in (a, b):
    ax.grid(axis="y", color="#e4e3df", lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "copies.png")); print("saved")
