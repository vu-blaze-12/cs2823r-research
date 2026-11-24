"""Main-text Pythia figure (2 panels): fig_pythia.pdf.

(a) contrastive surprisal vs training step, per-item mean over the 5 sizes, 95% item-bootstrap band;
(b) contrastive surprisal at step 143k vs parameters, 95% item-bootstrap band.
Data: experiments/pythia/results/per_item.csv (rows with pass == True), as used by analyze.py.
Run: .venv/bin/python paper/figures/make_fig_pythia.py
"""
import os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter, NullLocator

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "experiments", "pythia", "results", "per_item.csv")
PARAMS = {"160m": 162.3e6, "410m": 405.3e6, "1b": 1.012e9, "1.4b": 1.415e9, "2.8b": 2.775e9}
LABEL = {"160m": "160M", "410m": "410M", "1b": "1B", "1.4b": "1.4B", "2.8b": "2.8B"}
# same fixed categorical order and colours as experiments/pythia/plots.py; markers are secondary encoding
STYLE = {"seen": ("#2a78d6", "o", "seen (pre-2018), n=23"),
         "derivable": ("#c98500", "D", "derivable control, n=11"),
         "COMB": ("#eb6834", "s", "unseen COMB, n=32"),
         "NEWCONCEPT": ("#1baf7a", "^", "unseen NEWCONCEPT, n=17")}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.size": 7.5, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "pdf.fonttype": 42})
rng = np.random.default_rng(0)


def mean_band(x, B=4000):
    bs = rng.choice(x, (B, len(x))).mean(1)
    return x.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5)


def main():
    per = pd.read_csv(SRC)
    per = per[per["pass"]]
    sizes = sorted(per["size"].unique(), key=PARAMS.get)
    steps = sorted(per.step.unique())
    last = max(steps)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(5.6, 2.0))
    for G, (c, m, lab) in STYLE.items():
        g = per[per.group == G]
        # (a) per item, mean over sizes at each step
        rows = [mean_band(g[g.step == st].groupby("id").dS.mean().to_numpy()) for st in steps]
        y, lo, hi = map(np.array, zip(*rows))
        a1.fill_between(steps, lo, hi, color=c, alpha=0.15, lw=0)
        a1.plot(steps, y, color=c, lw=2, marker=m, ms=4, label=lab)
        # (b) final step, by size
        rows = [mean_band(g[(g.step == last) & (g["size"] == s)].groupby("id").dS.mean().to_numpy()) for s in sizes]
        y, lo, hi = map(np.array, zip(*rows))
        xs = [PARAMS[s] for s in sizes]
        a2.fill_between(xs, lo, hi, color=c, alpha=0.15, lw=0)
        a2.plot(xs, y, color=c, lw=2, marker=m, ms=4)
    a1.axvspan(33000, last, color=GRID, alpha=0.6, lw=0, zorder=0)
    a1.text(33000 * 1.08, 13.3, "late window", fontsize=7, color=MUTED, va="top")
    a1.set_xscale("log")
    a1.set_xlabel("training step (mean over 5 sizes)")
    a1.set_ylabel("$\\Delta S$ = S(true) $-$ S(alts) [bits]\n(lower = true favoured)")
    a1.set_title("(a) Training", fontsize=8, color=INK, loc="left")
    a2.set_xscale("log")
    a2.xaxis.set_major_locator(FixedLocator([PARAMS[s] for s in sizes]))
    a2.xaxis.set_major_formatter(FixedFormatter([LABEL[s] for s in sizes]))
    a2.xaxis.set_minor_locator(NullLocator())
    a2.set_xlabel(f"parameters (log scale), step {last // 1000}k")
    a2.set_title("(b) Scale", fontsize=8, color=INK, loc="left")
    for ax in (a1, a2):
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.set_ylim(-7.5, 14)
        ax.set_yticks([-5, 0, 5, 10])
    h, l = a1.get_legend_handles_labels()
    fig.tight_layout(rect=(0, 0.1, 1, 1), w_pad=1.5)
    fig.legend(h, l, loc="lower center", ncol=4, fontsize=7, frameon=False, handlelength=2.2)
    fig.savefig(os.path.join(HERE, "fig_pythia.pdf"), bbox_inches="tight")
    print("wrote fig_pythia.pdf")


if __name__ == "__main__":
    main()
