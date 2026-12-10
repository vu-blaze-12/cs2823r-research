"""Figures for the chrono arm. Run after analyze.py (reads results/curves.csv, prompted_curves.csv)."""
import json, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
RES, FIG = os.path.join(HERE, "results"), os.path.join(HERE, "figs")
C1, C2, C3, GREY, INK, INK2 = "#2a78d6", "#eb6834", "#1baf7a", "#9a9993", "#0b0b0b", "#52514e"
rng = np.random.default_rng(1)
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.grid": True, "grid.color": "#e6e5e0", "grid.linewidth": 0.6, "lines.linewidth": 2})


def mean_ci(df, x, y, B=2000):
    """Item-bootstrap mean and 95% CI of y at each x (resampling items, i.e. rows within x)."""
    out = []
    for xv, g in df.groupby(x):
        v = g[y].dropna().to_numpy()
        if len(v) == 0:
            continue
        bs = rng.choice(v, (B, len(v))).mean(1)
        out.append((xv, v.mean(), *np.percentile(bs, [2.5, 97.5]), len(v)))
    return pd.DataFrame(out, columns=[x, "m", "lo", "hi", "n"])


def band(ax, d, x, color, label):
    ax.fill_between(d[x], d.lo, d.hi, color=color, alpha=0.18, lw=0)
    ax.plot(d[x], d.m, color=color, label=label, marker="o", ms=4)


def fig_sanity(cur):
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    for ax, cat, title in [(axs[0], "news", "News events (k = t − event year)"),
                           (axs[1], "announced", "Pre-announced hosts (k = t − announcement year)")]:
        g = cur[(cur.cat == cat) & cur.k.between(-8, 5)]
        for _, gi in g.groupby("id"):
            ax.plot(gi.k, gi.dS, color=GREY, lw=0.7, alpha=0.6)
        band(ax, mean_ci(g, "k", "dS"), "k", C1, "mean (95% CI)")
        ax.axvline(-0.5, color=INK2, ls="--", lw=1)
        ax.set_title(title, fontsize=9, color=INK)
        ax.set_xlabel("vintage cutoff relative to information year, k")
    axs[0].set_ylabel("ΔS = S(true) − S(alts)  [bits]")
    axs[0].legend(frameon=False, loc="lower left")
    fig.suptitle("Sanity check: contrastive surprisal drops when the vintage first contains the fact", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig1_sanity_news.png"), dpi=160)


def fig_discovery(cur):
    """A: event-study coefficients (item + vintage FE, k=-1 ref). B: item-centred aligned curves.
    C: vintage fixed effects estimated from controls (calendar drift)."""
    es = json.load(open(os.path.join(RES, "summary.json")))["event_study"]
    BX = {"<=-6": -6, "-5": -5, "-4": -4, "-3": -3, "-2": -2, "0": 0, "1": 1, "2": 2, "3": 3, ">=4": 4}
    fig, axs = plt.subplots(1, 3, figsize=(13, 3.8))
    ax = axs[0]
    for (name, col, lab), dx in zip([("discovery_unguessable", C2, "unguessable discoveries"),
                                     ("discovery_guessable", C1, "guessable discoveries (low S*)"),
                                     ("news", GREY, "news events")], [-0.15, 0, 0.15]):
        e = es[name]
        xs = [-1] + [BX[b] for b in BX]
        ms = [0] + [e[b]["mean"] for b in BX]
        lo = [0] + [e[b]["lo"] for b in BX]
        hi = [0] + [e[b]["hi"] for b in BX]
        o = np.argsort(xs)
        xs, ms, lo, hi = (np.array(v)[o] for v in (xs, ms, lo, hi))
        ax.errorbar(xs + dx, ms, yerr=[ms - lo, hi - ms], color=col, marker="o", ms=4, lw=1.5, capsize=0, label=lab)
    ax.axvline(-0.5, color=INK2, ls="--", lw=1)
    ax.axhline(0, color=INK2, lw=0.6)
    ax.set_xticks([-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4], ["≤−6", "−5", "−4", "−3", "−2", "−1", "0", "1", "2", "3", "≥4"])
    ax.set_xlabel("k = vintage cutoff − publication year")
    ax.set_ylabel("β_k: ΔS relative to k = −1 [bits]")
    ax.set_title("Event study (item + vintage FE, 95% item-bootstrap CI)", fontsize=9)
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")
    ax = axs[1]
    g = cur[(cur.cat == "discovery") & cur.k.between(-8, 5)].copy()
    ref = g[g.k.between(-8, -1)].groupby("id").dS.mean()
    g["dS_c"] = g.dS - g.id.map(ref)
    for lab, col, sel in [("unguessable", C2, g.guessable == False), ("guessable (low S*)", C1, g.guessable == True)]:
        gg = g[sel]
        band(ax, mean_ci(gg, "k", "dS_c"), "k", col, f"{lab} (n={gg.id.nunique()})")
    ax.axvline(-0.5, color=INK2, ls="--", lw=1)
    ax.axhline(0, color=INK2, lw=0.6)
    ax.set_xlabel("k = vintage cutoff − publication year")
    ax.set_ylabel("ΔS − item's pre-Y mean [bits]")
    ax.set_title("Item-centred aligned curves", fontsize=9)
    ax.legend(frameon=False, fontsize=8)
    ax = axs[2]
    for cat, col in [("timeless", GREY), ("pre2000", C3)]:
        gg = cur[cur.cat == cat]
        band(ax, mean_ci(gg, "t", "dS"), "t", col, f"{cat} controls (n={gg.id.nunique()})")
    ax.set_xlabel("vintage cutoff year t")
    ax.set_ylabel("ΔS [bits]")
    ax.set_title("Controls by calendar year (flat = no drift)", fontsize=9)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig2_discovery_aligned.png"), dpi=160)


def fig_items(cur, fits):
    d = cur[cur.cat == "discovery"]
    ids = fits[fits.cat == "discovery"].sort_values("Y").id.tolist()
    n = len(ids)
    nc = 7
    nr = int(np.ceil(n / nc))
    fig, axs = plt.subplots(nr, nc, figsize=(2.0 * nc, 1.55 * nr), sharex=True)
    for ax, iid in zip(axs.flat, ids):
        gi = d[d.id == iid].sort_values("t")
        Y = gi.Y.iloc[0]
        lab = gi.expect.iloc[0]
        ax.plot(gi.t, gi.dS_p0, color=GREY, lw=0.8)
        ax.plot(gi.t, gi.dS_p1, color=GREY, lw=0.8, ls=":")
        ax.plot(gi.t, gi.dS, color=C2 if lab == "surprise" else C1, lw=1.6)
        ax.axvline(Y - 0.5, color=INK2, ls="--", lw=0.8)
        ax.axhline(0, color=INK2, lw=0.5)
        star = "*" if bool(gi.guessable.iloc[0]) else ""
        ax.set_title(f"{iid}{star} ({Y})", fontsize=7.5, pad=2)
        ax.tick_params(labelsize=6)
    for ax in axs.flat[n:]:
        ax.axis("off")
    fig.suptitle("Per-discovery ΔS_t (bits) across vintages; dashed = publication; colour: orange surprise / blue anticipated; grey = two paraphrases; * = guessable (low S*)",
                 fontsize=8.5)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig3_items.png"), dpi=160)


def fig_e8(cur):
    fn = os.path.join(RES, "prompted_curves.csv")
    if not os.path.exists(fn):
        return
    pc = pd.read_csv(fn)
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.4), sharey=False)
    for ax, cats, title in [(axs[0], ["news", "announced"], "News + announced"), (axs[1], ["discovery"], "Discoveries")]:
        g = cur[cur.cat.isin(cats) & cur.k.between(-8, 3)]
        band(ax, mean_ci(g, "k", "dS"), "k", C1, "true vintage t")
        for name, col, lab in [("chrono2024", C2, "ChronoGPT-2024 told 'written in year t'"),
                               ("qwen1.5b", C3, "Qwen2.5-1.5B told 'written in year t'")]:
            gp = pc[(pc.model == name) & pc.cat.isin(cats) & pc.k.between(-8, 3)]
            if len(gp):
                band(ax, mean_ci(gp, "k", "dS"), "k", col, lab)
        ax.axvline(-0.5, color=INK2, ls="--", lw=1)
        ax.set_xlabel("k = (true or prompted) cutoff − information year")
        ax.set_title(title, fontsize=9)
        ax.legend(frameon=False, fontsize=8)
    axs[0].set_ylabel("ΔS [bits]")
    fig.suptitle("E8: a prompted cutoff does not reproduce the true-cutoff discontinuity", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig4_prompted_vs_true.png"), dpi=160)


if __name__ == "__main__":
    os.makedirs(FIG, exist_ok=True)
    cur = pd.read_csv(os.path.join(RES, "curves.csv"))
    fits = pd.read_csv(os.path.join(RES, "item_fits.csv"))
    fig_sanity(cur)
    fig_discovery(cur)
    fig_items(cur, fits)
    fig_e8(cur)
    print("figs written")
