"""Five explanatory figures for the invention-over-time experiment (paper App. J / v2 Sec. 7.3).

  fig_invention_design   share of training documents written with a debut concept, per arm, over training
  fig_invention_variety  B_H on gap-H items at the end of training, per arm: toy (4 splits) and Qwen (sizes x seeds)
  fig_invention_runs     run-level robustness of T1-T3: every (split, seed) run beside the pre-registered intervals
  fig_invention_window   pre-debut drift of not-yet-invented concepts, A0 (never used) vs A1 (debut later)
  fig_invention_qwen_classbits  every Qwen run: class bits of H, U, D1-D4 at every checkpoint, size x arm
                               (python make_fig_invention_extra.py classbits  draws only this one)

Inputs: results/analysis.json, results/ladder_analysis.json, results/trajectories.csv, results/ladder_trajectories.csv,
results/{ARM}_sp{S}[_ms1]_s{STEP}_classes.csv (toy window control; restore with data/unpack.sh).
Every plotted number is read from these files; nothing is simulated.   python make_fig_invention_extra.py
"""
from __future__ import annotations

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from analyze import PRE, load_tf, mat, slope   # toy helpers (same estimators as the pre-registered analysis)

HERE = os.path.dirname(os.path.abspath(__file__))
RES, FIG = os.path.join(HERE, "results"), os.path.join(HERE, "figures")
# categorical slots 1-4 of the reference palette, fixed per arm in every figure; markers carry identity too
ARM = {"A0": ("#257de0", "o", "A0 never invents"), "A1": ("#f47230", "s", "A1 debuts in 4 cohorts"),
       "A2": ("#00b894", "^", "A2 all from step 0"), "A3": ("#f2a600", "D", "A3 = A1 at 2x rate")}
INK, INK2, GRID = "#222222", "#6b6b6b", "#e4e4e4"
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "legend.fontsize": 7,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "lines.linewidth": 1.6, "pdf.fonttype": 42})


def save(fig, name):
    os.makedirs(FIG, exist_ok=True)
    fig.savefig(os.path.join(FIG, name + ".pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(FIG, name + ".png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------------------------- 1. design
def fig_design():
    """Debut-document share = 0.004 x (number of debuted concepts) (A3: 0.008); 7 concepts per cohort."""
    steps = np.arange(0, 12001, 10)
    deb = [1500, 3000, 6000, 10000]
    n = np.array([7 * sum(s >= d for d in deb) for s in steps])
    share = {"A0": 0 * steps, "A1": 0.4 * n, "A2": 0.4 * 28 + 0 * steps, "A3": 0.8 * n}   # percent of documents
    fig, ax = plt.subplots(figsize=(5.4, 2.1))
    for a in ["A3", "A2", "A1", "A0"]:
        c, m, lab = ARM[a]
        ax.plot(steps, share[a], color=c, drawstyle="steps-post", label=lab, lw=1.8)
        ax.plot(steps[::1200], share[a][::1200], m, color=c, ms=4, mec="white", mew=0.6, ls="none")
    for k, d in enumerate(deb):
        ax.axvline(d, color=INK2, lw=0.6, ls=":", zorder=0)
        ax.text(d + 120, 23.2, f"$D_{k + 1}$ debuts", fontsize=6.5, color=INK2, va="top")
    ax.set_xlim(0, 12000); ax.set_ylim(-0.8, 24)
    ax.set_xlabel("training step (toy schedule; Qwen: 150, 300, 700, 1,200 of 2,000)")
    ax.set_ylabel("% of documents using\na debut concept")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False)
    save(fig, "fig_invention_design")


# ---------------------------------------------------------------------------------------------- 2. variety
def fig_variety():
    tr = pd.read_csv(os.path.join(RES, "trajectories.csv"))
    toy = tr[(tr.type == "gap") & (tr.cls == "H") & (tr.step == 12000)]
    lt = pd.read_csv(os.path.join(RES, "ladder_trajectories.csv"))
    q = lt[(lt.type == "gap") & (lt.step == 2000)]
    fig, axs = plt.subplots(1, 2, figsize=(5.6, 2.5), gridspec_kw={"width_ratios": [1, 1.9]})
    ax = axs[0]
    for i, a in enumerate(["A0", "A1", "A2", "A3"]):
        c, m, _ = ARM[a]
        v = toy[(toy.arm == a) & (toy.model == "tf")].sort_values("split").bits.to_numpy()
        ct = toy[(toy.arm == a) & (toy.model == "count")].bits.mean()
        ax.scatter(i + np.linspace(-0.12, 0.12, len(v)), v, s=16, color=c, marker=m, edgecolor="white", lw=0.5, zorder=3)
        ax.hlines(v.mean(), i - 0.25, i + 0.25, color=c, lw=2.2, zorder=2)
        ax.text(i + 0.28, v.mean(), f"{v.mean():.1f}", ha="left", va="center", fontsize=6.5, color=INK)
        ax.text(i, 9.15, f"trigram\n{ct:.1f}", ha="center", fontsize=5.8, color=INK2)
    ax.set_xticks(range(4), ["A0", "A1", "A2", "A3"]); ax.set_ylim(8.5, 18.5); ax.set_xlim(-0.5, 3.85)
    ax.set_ylabel("$B_H$ on gap-$H$ items (bits)"); ax.set_title("(a) toy, step 12k (4 splits, seed 0)")
    ax = axs[1]
    sizes = ["0.5B", "1.5B", "3B", "7B"]
    off = {"A0": -0.22, "A1": 0.0, "A2": 0.22}
    for j, size in enumerate(sizes):
        for a in ["A0", "A1", "A2"]:
            c, m, _ = ARM[a]
            v = q[(q["size"] == size) & (q.arm == a)].sort_values("seed").bits.to_numpy()
            if not len(v):
                continue
            x = j + off[a]
            ax.scatter(x + np.linspace(-0.05, 0.05, len(v)), v, s=14, color=c, marker=m, edgecolor="white", lw=0.5, zorder=3)
            ax.hlines(v.mean(), x - 0.09, x + 0.09, color=c, lw=2.2, zorder=2)
    if not len(q[(q["size"] == "7B") & (q.arm == "A0")]):
        ax.text(3 - 0.22, 12.2, "A0\npending", ha="center", fontsize=6, color=INK2)
    ax.set_xticks(range(4), [f"Qwen2.5-{s}" for s in sizes]); ax.set_xlim(-0.5, 3.5); ax.set_ylim(7.5, 16.5)
    ax.set_title("(b) Qwen2.5, step 2,000 (dots: seeds; 7B: one)")
    hs = [plt.Line2D([], [], color=ARM[a][0], marker=ARM[a][1], ls="none", ms=5, label=ARM[a][2]) for a in ARM]
    fig.legend(handles=hs, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.07))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    save(fig, "fig_invention_variety")


# ---------------------------------------------------------------------------------------------- 3. run level
def fig_runs():
    a = json.load(open(os.path.join(RES, "analysis.json")))
    rl, s1, pr = a["addendum_B_model_seed"]["run_level_exploratory"], a["addendum_B_model_seed"]["seed1"], a["primary"]
    names = {"T1": "T1: pre-debut slope\n(bits per doubling)", "T2": "T2: protection of $H$\nbeyond trigram (bits)",
             "T3": "T3: $H$ recedes,\n1k$\\to$12k (bits)"}
    fig, axs = plt.subplots(1, 3, figsize=(5.6, 2.4), layout="constrained")
    for ax, t in zip(axs, ["T1", "T2", "T3"]):
        runs = np.array(rl[t]["runs"])                        # splits 0-3 at seed 0, then splits 0-3 at seed 1
        for k, (lab, est, ci, y) in enumerate([("seed 0 (pre-reg.)", pr[t]["estimate"], pr[t]["ci95"], 3),
                                                ("seed 1", s1[t]["estimate"], s1[t]["ci95"], 2),
                                                ("8 runs, $t$", rl[t]["mean"], rl[t]["ci95_t"], 1)]):
            ax.plot(ci, [y, y], color=INK, lw=1.4); ax.plot(est, y, "o", color=INK, ms=4.5)
        ax.scatter(runs[:4], np.full(4, 0.15), marker="o", s=14, color=INK2, edgecolor="white", lw=0.4, label="seed 0 runs")
        ax.scatter(runs[4:], np.full(4, -0.15), marker="s", s=14, color=INK2, edgecolor="white", lw=0.4, label="seed 1 runs")
        ax.axvline(0, color=INK2, lw=0.8)
        ax.set_yticks([3, 2, 1, 0], ["seed 0\n(pre-reg.)", "seed 1", "runs as\nunits ($t$)", "single\nruns"] if t == "T1" else [])
        ax.set_ylim(-0.7, 3.6); ax.set_title(names[t], fontsize=7.5); ax.grid(axis="y", visible=False)
        lo, hi = min(runs.min(), rl[t]["ci95_t"][0], 0), max(runs.max(), rl[t]["ci95_t"][1], 0)
        ax.set_xlim(lo - 0.12 * (hi - lo), hi + 0.12 * (hi - lo))
    hs = [plt.Line2D([], [], color=INK, marker="o", ls="-", ms=4, label="estimate, 95% interval"),
          plt.Line2D([], [], color=INK2, marker="o", ls="none", ms=4, label="single run, seed 0 (4 splits)"),
          plt.Line2D([], [], color=INK2, marker="s", ls="none", ms=4, label="single run, seed 1")]
    fig.legend(handles=hs, loc="outside lower center", ncol=3, frameon=False)
    save(fig, "fig_invention_runs")


# ---------------------------------------------------------------------------------------------- 4. window control
def toy_window(ms, B=10000, seed=5):
    """A0 and A1 pre-debut-window slopes of B_Dk on gap-Dk items (D3, D4 averaged), splits averaged, item bootstrap."""
    rng = np.random.default_rng(seed)
    per = {}
    for arm in ["A0", "A1"]:
        vals = []
        for s in range(4):
            d = load_tf(arm, s, ms)
            vals.append((slope(mat(d, "gapD3", "B_D3", PRE["D3"]), PRE["D3"]) + slope(mat(d, "gapD4", "B_D4", PRE["D4"]), PRE["D4"])) / 2)
        per[arm] = vals
    out = {}
    for key, vs in [("A0", per["A0"]), ("A1", per["A1"]), ("diff", [a1 - a0 for a1, a0 in zip(per["A1"], per["A0"])])]:
        bs = np.zeros(B)
        for v in vs:
            bs += v[rng.integers(0, len(v), size=(B, len(v)))].mean(1)
        bs /= len(vs)
        out[key] = (float(np.mean([v.mean() for v in vs])), [float(x) for x in np.percentile(bs, [2.5, 97.5])])
    return out


def fig_window():
    lad = json.load(open(os.path.join(RES, "ladder_analysis.json")))["tests"]
    rows = []   # (label, arm, estimate, ci)
    toy = {ms: toy_window(ms) for ms in (0, 1)}
    for ms in (0, 1):
        for arm in ("A0", "A1"):
            rows.append((f"toy, seed {ms}", arm, *toy[ms][arm]))
    for size in ["0.5B", "1.5B", "3B", "7B"]:
        t = lad[size]
        if "exploratory_A0_window_slope" in t["secondary"]:
            r = t["secondary"]["exploratory_A0_window_slope"]; rows.append((f"Qwen {size}", "A0", r["estimate"], r["ci95"]))
        rows.append((f"Qwen {size}", "A1", t["L1"]["estimate"], t["L1"]["ci95"]))
    labels = list(dict.fromkeys(r[0] for r in rows))
    fig, ax = plt.subplots(figsize=(5.4, 2.6))
    for lab, arm, est, ci in rows:
        y = len(labels) - 1 - labels.index(lab) + (0.14 if arm == "A0" else -0.14)
        c, m, _ = ARM[arm]
        ax.plot(ci, [y, y], color=c, lw=1.6); ax.plot(est, y, m, color=c, ms=5, mec="white", mew=0.6)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(range(len(labels)), labels[::-1]); ax.grid(axis="y", visible=False)
    if "exploratory_A0_window_slope" not in lad["7B"]["secondary"]:
        ax.text(0.04, len(labels) - 1 - labels.index("Qwen 7B") + 0.14, "A0 not yet run", ha="left", va="center", fontsize=6, color=INK2)
    ax.set_xlabel("pre-debut drift of $D_3$, $D_4$ on their own gap items (bits per doubling of steps; > 0 = recedes)")
    hs = [plt.Line2D([], [], color=ARM[a][0], marker=ARM[a][1], ls="-", ms=5, label=l)
          for a, l in [("A0", "A0: the concepts are never used"), ("A1", "A1: the concepts debut later")]]
    ax.legend(handles=hs, loc="center right", bbox_to_anchor=(1.0, 0.42), frameon=False)
    save(fig, "fig_invention_window")
    return toy


# ---------------------------------------------------------------------------------------------- 5. class bits
CLS = [("gap", "H", "$H$: held-out A+B class", INK, "o"),
       ("gapU", "U", "$U$: never-invented class", "#9a9a9a", "v"),
       ("gapD1", "D1", "$D_1$ (debuts at step 150 in A1)", "#c4a8f0", "s"),
       ("gapD2", "D2", "$D_2$ (debuts at 300)", "#9572e0", "s"),
       ("gapD3", "D3", "$D_3$ (debuts at 700)", "#6a43c4", "s"),
       ("gapD4", "D4", "$D_4$ (debuts at 1,200)", "#3f1f8a", "s")]   # D cohorts: one sequential hue, light -> dark
QDEB = {"D1": 150, "D2": 300, "D3": 700, "D4": 1200}


def fig_classbits(B=10000, seed=7):
    """Every Qwen run: class bits on each class's own gap items at every checkpoint, per size (rows) and arm (columns).
    Seeds averaged per item (as in the pre-registered analysis); 95% item-bootstrap bands. Step 0 (few-shot base-model
    evaluation) is not comparable with the fine-tuned checkpoints and is left out, as in fig_ladder_classbits."""
    from analyze_ladder import load_all
    rows = {k: v for k, v in load_all().items() if k[3] > 0}
    rng = np.random.default_rng(seed)
    sizes, arms = ["0.5B", "1.5B", "3B", "7B"], ["A0", "A1", "A2"]
    head = {"A0": "A0: $D$ never used", "A1": "A1: $D$ debuts in 4 cohorts", "A2": "A2: all of $D$ from step 0"}
    fig, axs = plt.subplots(len(sizes), 3, figsize=(6.3, 8.3), sharey=True, constrained_layout=True)
    for i, size in enumerate(sizes):
        for j, arm in enumerate(arms):
            ax = axs[i, j]
            have = {k for k in rows if k[:2] == (size, arm)}
            if not have:
                ax.axis("off")
                ax.text(0.5, 0.5, f"A2 not run at {size}", transform=ax.transAxes, ha="center", va="center",
                        fontsize=7, color=INK2)
                continue
            steps, nseed = sorted({k[3] for k in have}), len({k[2] for k in have})
            for typ, X, lab, c, m in CLS:
                mu, lo, hi = [], [], []
                for s in steps:
                    v = np.mean([-np.log2(np.maximum(d[d.type == typ][f"mass_{X}"].head(30).to_numpy(), 2.0 ** -60))
                                 for k, d in rows.items() if k[:2] == (size, arm) and k[3] == s], 0)
                    bs = v[rng.integers(0, len(v), (B, len(v)))].mean(1)
                    mu.append(v.mean()); lo.append(np.percentile(bs, 2.5)); hi.append(np.percentile(bs, 97.5))
                ax.fill_between(steps, lo, hi, color=c, alpha=0.10, lw=0)
                ax.plot(steps, mu, "-" + m, color=c, ms=3.2, mec="white", mew=0.5, lw=1.6 if X == "H" else 1.1,
                        label=lab, zorder=3 if X == "H" else 2)
                if arm == "A1" and X in QDEB:
                    ax.axvline(QDEB[X], color=c, lw=0.8, ls=":", zorder=1)
                    if i == 0:
                        ax.text(QDEB[X] * 1.05, 18.6, f"$D_{X[1]}$", fontsize=6, color=INK2, va="top")
            ax.set_xscale("log", base=2); ax.set_xticks(steps, [f"{s:,}" if s != 1000 else "1k" for s in steps])
            ax.set_xticks([], minor=True); ax.set_ylim(0, 19); ax.set_yticks([0, 5, 10, 15])
            if i == 0:
                ax.set_title(head[arm])
            if j == 0:
                ax.set_ylabel(f"Qwen2.5-{size} ({nseed} seed{'s' if nseed > 1 else ''})\nclass bits $B_X$")
            if i == len(sizes) - 1 or (arm == "A2" and i == 1):
                ax.set_xlabel("training step (log scale)")
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="outside lower center", ncol=3, frameon=False)
    save(fig, "fig_invention_qwen_classbits")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["classbits"]:      # only the class-bit grid (needs only the Qwen result CSVs)
        fig_classbits(); raise SystemExit
    fig_design(); fig_variety(); fig_runs(); toy = fig_window(); fig_classbits()
    print(json.dumps({f"toy_seed{ms}": v for ms, v in toy.items()}, indent=1))
