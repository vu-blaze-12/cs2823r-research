"""Figures from results/per_item.csv and results/item_table.csv (run analyze.py first).

fig1_trajectories.png : mean dS vs training step, one panel per size, per group, item-bootstrap 95% band
fig2_scale.png        : mean dS at the final step vs parameters, per group; and late slope vs size
fig3_late_items.png   : per-item late change L (33k -> 143k, mean over sizes), by group, with mean and CI
"""
import os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter, NullLocator

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figs")
SIZE_LABEL = {"70m": "70M", "160m": "160M", "410m": "410M", "1b": "1B", "1.4b": "1.4B", "2.8b": "2.8B"}
PARAMS = {"70m": 70.4e6, "160m": 162.3e6, "410m": 405.3e6, "1b": 1.012e9, "1.4b": 1.415e9, "2.8b": 2.775e9}
# fixed categorical order (reference palette slots 1-5); markers are the secondary encoding
STYLE = {"seen": ("#2a78d6", "o", "seen (pre-2018)"), "COMB": ("#eb6834", "s", "unseen COMB"),
         "NEWCONCEPT": ("#1baf7a", "^", "unseen NEWCONCEPT"), "derivable": ("#c98500", "D", "derivable"),
         "timeless": ("#e87ba4", "v", "timeless")}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "figure.dpi": 150})
rng = np.random.default_rng(1)


def band(g, B=2000):
    """per-step mean and 95% item-bootstrap band (columns: step, id, dS)"""
    out = []
    for st, d in g.groupby("step"):
        x = d.groupby("id").dS.mean().to_numpy()
        bs = rng.choice(x, (B, len(x))).mean(1)
        out.append((st, x.mean(), *np.percentile(bs, [2.5, 97.5])))
    return np.array(out)


def main():
    os.makedirs(FIG, exist_ok=True)
    per = pd.read_csv(os.path.join(HERE, "results", "per_item.csv"))
    per = per[per["pass"]]
    sizes = sorted(per["size"].unique(), key=PARAMS.get)
    last = per.step.max()

    # ---- fig 1
    fig, axes = plt.subplots(1, len(sizes), figsize=(3.0 * len(sizes) + 0.6, 3.2), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, sz in zip(axes, sizes):
        ax.axvspan(33000, last, color=GRID, alpha=0.5, lw=0)
        for G, (c, m, lab) in STYLE.items():
            g = per[(per.group == G) & (per["size"] == sz)]
            if g.empty:
                continue
            b = band(g)
            ax.fill_between(b[:, 0], b[:, 2], b[:, 3], color=c, alpha=0.15, lw=0)
            ax.plot(b[:, 0], b[:, 1], color=c, lw=2, marker=m, ms=4, label=lab)
            if sz == sizes[-1]:
                ax.annotate(lab.split(" (")[0].replace("unseen ", ""), (b[-1, 0], b[-1, 1]), xytext=(4, 0),
                            textcoords="offset points", va="center", fontsize=7, color=INK)
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.set_xscale("log")
        ax.set_title(f"pythia-{sz}-deduped", fontsize=9, color=INK)
        ax.set_xlabel("training step")
    axes[0].set_ylabel("ΔS = S(true) − S(alts)  [bits]\n(lower = true favoured)")
    axes[0].legend(fontsize=7, frameon=False, loc="upper right")
    fig.suptitle("Contrastive surprisal across training (shaded: pre-registered late window 33k→143k)", fontsize=9, color=INK)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig1_trajectories.png"), bbox_inches="tight")
    plt.close(fig)

    # ---- fig 2
    if len(sizes) >= 2:
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.6, 3.2))
        for G, (c, m, lab) in STYLE.items():
            g = per[(per.group == G) & (per.step == last)]
            if g.empty:
                continue
            xs, ys, lo, hi = [], [], [], []
            for sz in sizes:
                x = g[g["size"] == sz].groupby("id").dS.mean().to_numpy()
                bs = rng.choice(x, (2000, len(x))).mean(1)
                xs.append(PARAMS[sz]); ys.append(x.mean()); lo.append(np.percentile(bs, 2.5)); hi.append(np.percentile(bs, 97.5))
            a1.fill_between(xs, lo, hi, color=c, alpha=0.15, lw=0)
            a1.plot(xs, ys, color=c, lw=2, marker=m, ms=5, label=lab)
            # late slope per size
            ls, llo, lhi = [], [], []
            for sz in sizes:
                gs = per[(per.group == G) & (per["size"] == sz)]
                a_ = gs[gs.step == 33000].set_index("id").dS
                b_ = gs[gs.step == last].set_index("id").dS
                d = ((b_ - a_) / np.log2(last / 33000)).dropna().to_numpy()
                bs = rng.choice(d, (2000, len(d))).mean(1)
                ls.append(d.mean()); llo.append(np.percentile(bs, 2.5)); lhi.append(np.percentile(bs, 97.5))
            off = {"seen": 0.94, "COMB": 0.97, "NEWCONCEPT": 1.0, "derivable": 1.03, "timeless": 1.06}[G]
            a2.errorbar(np.array(xs) * off, ls, yerr=[np.array(ls) - llo, np.array(lhi) - ls], color=c, marker=m, ms=5,
                        lw=1.5, capsize=2, label=lab)
        for ax in (a1, a2):
            ax.set_xscale("log")
            # one labelled tick per model size; no minor-tick labels (they overlapped)
            ax.xaxis.set_major_locator(FixedLocator([PARAMS[s] for s in sizes]))
            ax.xaxis.set_major_formatter(FixedFormatter([SIZE_LABEL.get(s, s) for s in sizes]))
            ax.xaxis.set_minor_locator(NullLocator())
            ax.axhline(0, color=MUTED, lw=0.8)
            ax.set_xlabel("parameters (log scale)")
        a1.set_ylabel(f"ΔS at step {last // 1000}k [bits]")
        a1.set_title("Scale at the final checkpoint", fontsize=9, color=INK)
        a2.set_ylabel("late slope 33k→143k [bits / doubling of steps]")
        a2.set_title("Late-training slope by size (>0 = recedes)", fontsize=9, color=INK)
        h, l = a1.get_legend_handles_labels()
        fig.tight_layout(rect=(0, 0.08, 1, 1))
        fig.legend(h, l, loc="lower center", ncol=len(l), fontsize=7, frameon=False)
        fig.savefig(os.path.join(FIG, "fig2_scale.png"), bbox_inches="tight")
        plt.close(fig)

    # ---- fig 3
    it = pd.read_csv(os.path.join(HERE, "results", "item_table.csv"))
    it = it[it.pass_ & it.L.notna()]
    order = ["seen", "timeless", "derivable", "COMB", "NEWCONCEPT"]
    fig, ax = plt.subplots(figsize=(7.6, 3.4))
    for k, G in enumerate(order):
        c, m, lab = STYLE[G]
        x = it[it.group == G].L.to_numpy()
        if not len(x):
            continue
        jit = rng.uniform(-0.18, 0.18, len(x))
        ax.scatter(k + jit, x, s=16, color=c, marker=m, alpha=0.7, lw=0)
        bs = rng.choice(x, (4000, len(x))).mean(1)
        ax.errorbar(k + 0.32, x.mean(), yerr=[[x.mean() - np.percentile(bs, 2.5)], [np.percentile(bs, 97.5) - x.mean()]],
                    color=INK, marker="_", ms=10, capsize=3, lw=1.5)
        ax.annotate(f"{x.mean():+.2f}", (k + 0.38, x.mean()), xytext=(3, 0), textcoords="offset points", va="center", fontsize=7, color=INK)
    lab_ids = it[it.group.isin(["COMB", "NEWCONCEPT"])].assign(a=lambda d: d.L.abs()).nlargest(6, "a")
    for _, r in lab_ids.iterrows():
        k = order.index(r.group)
        ax.annotate(r.id, (k, r.L), xytext=(-6, 0), textcoords="offset points", ha="right", va="center", fontsize=6, color=MUTED)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xticks(range(len(order)), [STYLE[g][2] + f"\n(n={int((it.group == g).sum())})" for g in order], fontsize=7)
    ax.set_ylabel("late change L = ΔS(143k) − ΔS(33k) [bits]\n(mean over sizes; >0 = recedes)")
    ax.set_title("Per-item late-training change (black: mean, 95% item-bootstrap CI)", fontsize=9, color=INK)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig3_late_items.png"), bbox_inches="tight")
    plt.close(fig)
    print("figures written to", FIG)


if __name__ == "__main__":
    main()
