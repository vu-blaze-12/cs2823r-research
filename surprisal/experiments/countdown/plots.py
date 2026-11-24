"""Figures from results_<model>.json (produced by analyze.py)."""
import argparse
import json
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
C1, C2, C3 = "#2a78d6", "#eb6834", "#1baf7a"  # categorical slots 1-3 (validated all-pairs)
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
    "figure.dpi": 150, "lines.linewidth": 2,
})


def fin(x):
    return x is not None and isinstance(x, (int, float)) and math.isfinite(x)


def ci_err(r, key, y):
    ci = r.get(key + "_ci")
    if not ci or not all(fin(c) for c in ci):
        return [[0], [0]]
    return [[max(0, y - ci[0])], [max(0, ci[1] - y)]]


def diag(ax, lo, hi, label=None):
    ax.plot([lo, hi], [lo, hi], color=MUTED, lw=1, ls="--", label=label, zorder=0)


def fig_value_vs_sem(rows, model):
    """V_int(t) vs semantic surprisal S([X]|q) of the hinted first operation (Lemma A)."""
    fig, ax = plt.subplots(figsize=(4.6, 3.8))
    specs = [("h1", "S_sem_h1", C1, "o", "modal valid first op (h1)"),
             ("h1r", "S_sem_h1r", C2, "s", "random valid first op (h1r)")]
    # (mis omitted: 0/1280 successes pooled; its per-instance upper bounds at n=64 are uninformative)
    cens_labeled = False
    allx = []
    for c, sk, col, mk, lab in specs:
        first = True
        for r in rows:
            y = r.get(f"V_{c}")
            x = r.get(sk)
            ycens = False
            if not fin(y) and fin(r.get(f"V_{c}_upper")):
                y, ycens = r[f"V_{c}_upper"], True  # 0 hinted successes: plot the 95% upper bound
            if not fin(y):
                continue
            cens = not fin(x)
            if cens:
                x = r.get(f"S_sem_{c}_cens") or math.log2(r["n0"])  # lower bound on S_sem
            allx.append(x)
            if ycens:
                ax.scatter(x, y, marker="v", s=30, facecolor="white", edgecolor=col, lw=1.2,
                           label=None if cens_labeled else "▽ 0 hinted successes: 95% upper bound")
                cens_labeled = True
                continue
            else:
                ax.errorbar(x, y, yerr=ci_err(r, f"V_{c}", y), fmt=">" if cens else mk, color=col,
                            ms=5, mec="white", mew=0.6, elinewidth=0.8, alpha=0.9,
                            label=lab if first else None)
            first = False
    hi = max(allx + [1]) + 0.5
    diag(ax, 0, hi, "V = S_sem (Lemma A bound when Δ ≤ 0)")
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xlabel("semantic surprisal  S([X] | q) = −log2 π̂(first op = X)   [bits]")
    ax.set_ylabel("interventional hint value  V(t)   [bits]")
    ax.set_title(f"Hint value vs. idea surprisal (Qwen2.5-{model})", fontsize=9, color=INK)
    ax.legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, f"fig1_value_vs_semantic_{model}.png"))
    plt.close(fig)


def fig_obs_vs_int(rows, model):
    """Observational value of the idea class [X] vs interventional value of forced surface forms."""
    fig, ax = plt.subplots(figsize=(4.6, 3.8))
    specs = [("h1", C1, "o", "model's own surface form"),
             ("h1_p1", C2, "s", "paraphrase 1 (swapped / compact)"),
             ("h1_p2", C3, "^", "paraphrase 2 ('First, ….')")]
    xs = []
    for c, col, mk, lab in specs:
        first = True
        for r in rows:
            x, y = r.get("V_obs_h1_line"), r.get(f"V_{c}")
            if not (fin(x) and fin(y)):
                continue
            xs += [x, y]
            ax.errorbar(x, y, yerr=ci_err(r, f"V_{c}", y),
                        xerr=ci_err(r, "V_obs_h1_line", x) if c == "h1" else None, fmt=mk, color=col, ms=5, mec="white",
                        mew=0.6, elinewidth=0.8, alpha=0.9, label=lab if first else None)
            first = False
    if xs:
        lo, hi = min(xs + [0]) - 0.5, max(xs) + 0.5
        diag(ax, lo, hi, "interventional = observational")
    ax.set_xlabel("observational value of [X] (first line = step X):  log2[ν̂/π̂]   [bits]")
    ax.set_ylabel("interventional value  V(t) = log2[p(D|t) / p(D)]   [bits]")
    ax.set_title("Forcing a step vs. the model reaching it itself", fontsize=9, color=INK)
    ax.legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, f"fig2_obs_vs_int_{model}.png"))
    plt.close(fig)


def fig_a1(rows, model):
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.6))
    ax = axes[0]
    xs = []
    for r in rows:
        x, y = r.get("V_h1"), r.get("V_h1_pr")
        if fin(x) and fin(y):
            xs += [x, y]
            ax.errorbar(x, y, yerr=ci_err(r, "V_h1_pr", y), xerr=ci_err(r, "V_h1", x), fmt="o",
                        color=C1, ms=5, mec="white", mew=0.6, elinewidth=0.7, alpha=0.9)
    if xs:
        diag(ax, min(xs) - 0.5, max(xs) + 0.5, "A1 holds")
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xlabel("V(h1 as reasoning prefix)  [bits]")
    ax.set_ylabel("V(h1 in user prompt)  [bits]")
    ax.set_title("(a) prompt vs. prefix placement (A1)", fontsize=9, color=INK)
    ax.legend(fontsize=7)
    ax = axes[1]
    xs = []
    for r in rows:
        if r.get("p_IS") is None or r["p0"] <= 0 or r["p_IS"] <= 0:
            continue
        x, y = math.log2(r["p0"]), math.log2(r["p_IS"])
        xs += [x, y]
        ess = r.get("IS_ess_succ", 1)
        ax.scatter(x, y, s=8 + 4 * ess, color=C2, edgecolor="white", lw=0.6, alpha=0.85, zorder=3)
    if xs:
        diag(ax, min(xs) - 0.5, max(xs) + 0.5, "IS = naive MC")
    ax.set_xlabel("log2 p̂(D|q), naive MC (unhinted)")
    ax.set_ylabel("log2 p̂_IS(D|q), proposal = prompt-hinted")
    ax.set_title("(b) A1-free importance-sampling estimate (size ∝ ESS)", fontsize=9, color=INK)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, f"fig3_A1_and_IS_{model}.png"))
    plt.close(fig)


def fig_ladder_bon(rows, model):
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), gridspec_kw={"width_ratios": [1.5, 1]})
    ax = axes[0]
    rr = [r for r in rows if r["p0"] > 0 and fin(r.get("V_h1")) and fin(r.get("V_h2_given_h1"))
          and r.get("p_h2", 0) > 0]
    rr.sort(key=lambda r: -r["S0"])
    x = np.arange(len(rr))
    a = np.array([r["V_h1"] for r in rr])
    b = np.array([r["V_h2_given_h1"] for r in rr])
    c = np.array([-math.log2(r["p_h2"]) for r in rr])
    pos_base = np.zeros(len(rr))
    neg_base = np.zeros(len(rr))
    for vals, col, lab in ((a, C1, "V(h1)"), (b, C2, "V(h2 | h1)"), (c, C3, "S(D | q, h2)  (residual)")):
        bottom = np.where(vals >= 0, pos_base, neg_base)
        ax.bar(x, vals, bottom=bottom, color=col, width=0.7, edgecolor="white", lw=1, label=lab)
        pos_base = pos_base + np.where(vals >= 0, vals, 0)
        neg_base = neg_base + np.where(vals < 0, vals, 0)
    ax.scatter(x, [r["S0"] for r in rr], marker="_", s=120, color=INK, zorder=4, lw=2, label="S(D|q) measured")
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([r["id"] for r in rr], rotation=90, fontsize=6)
    ax.set_ylabel("bits")
    ax.set_title("(a) T2 ladder: S(D|q) = V(h1) + V(h2|h1) + S(D|q,h2)", fontsize=9, color=INK)
    ax.legend(fontsize=7, ncol=2, loc="upper right")
    ax = axes[1]
    for c, col, mk in (("h1", C1, "o"), ("h2", C2, "s"), ("h1r", C3, "^")):
        first = True
        for r in rows:
            ph = r.get(f"p_{c}")
            if r["p0"] <= 0 or not ph or ph >= 1 or not fin(r.get(f"V_{c}")):
                continue
            n0 = math.log(2) / -math.log1p(-r["p0"])
            nh = math.log(2) / -math.log1p(-ph)
            sat = ph > 0.5
            ax.scatter(r[f"V_{c}"], math.log2(n0) - math.log2(nh), marker=mk, s=22,
                       facecolor="white" if sat else col, edgecolor=col, lw=1,
                       label=c if first else None, zorder=3)
            first = False
    v = np.linspace(-4.5, 8, 200)
    ax.fill_between(v, np.where(v >= 0, v, v - 0.471), np.where(v >= 0, v + 0.471, v), color=GRID,
                    alpha=0.9, lw=0, label="V≥0: [V, V+0.471];  V<0: [V−0.471, V]")
    ax.text(0.98, 0.03, "hollow: p_h > ½ (bound not claimed)", transform=ax.transAxes, ha="right",
            fontsize=7, color=MUTED)
    ax.set_xlabel("hint value V  [bits]")
    ax.set_ylabel("Δ log2 N½  (doublings of best-of-N saved)")
    ax.set_title("(b) hint–compute exchange", fontsize=9, color=INK)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, f"fig4_ladder_bestofN_{model}.png"))
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="1.5b")
    args = ap.parse_args()
    rows = json.load(open(os.path.join(HERE, f"results_{args.model}.json")))
    # json round-trip turns inf/nan into strings via default=str; restore
    for r in rows:
        for k, v in list(r.items()):
            if v in ("inf", "-inf", "nan", "Infinity", "-Infinity", "NaN"):
                r[k] = float(v)
    fig_value_vs_sem(rows, args.model)
    fig_obs_vs_int(rows, args.model)
    fig_a1(rows, args.model)
    fig_ladder_bon(rows, args.model)
    print("figures written")
