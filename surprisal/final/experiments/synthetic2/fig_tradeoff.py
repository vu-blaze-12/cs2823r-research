"""Imitation-vs-discovery trade-off at the final checkpoint: novelty tilt (closed form, verified by tilt_sample.py)
vs sampling temperature (temp_eval.py) vs the early checkpoint at T = 1.
x = comb per-sample success, y = gap coverage at N = 16384 (and 1024).  Writes figures/fig_tradeoff.png/.pdf."""
import glob
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
RUNS = ["RW2", "RW2r1", "RW2s2", "RW2r2"]
COL = {"RW2": "#c0392b", "RW2r1": "#2471a3", "RW2s2": "#229954", "RW2r2": "#7d3c98"}


def tilt_curve(run, step=12000, betas=np.arange(0, 20.5, 0.5)):
    d = pd.read_csv(os.path.join(H, "results", f"{run}{'' if step == 12000 else f'_s{step}'}_items.csv"))
    g = d[d.type == "gap"]; c = d[d.type == "comb"]
    out = []
    for b in betas:
        Zg = 1 - g.p_def_new + 2 ** b * g.p_def_new
        p = np.minimum(2 ** b * g.p_strat.clip(lower=0) / Zg, 1)
        Zc = 1 - c.p_def_new + 2 ** b * c.p_def_new
        out.append(dict(beta=b, comb=float((c.succ / c.N / Zc).mean()),
                        cov16384=float((1 - (1 - p) ** 16384).mean()), cov1024=float((1 - (1 - p) ** 1024).mean())))
    return pd.DataFrame(out)


def temp_points(run):
    f = os.path.join(H, "results", f"temp_{run}.csv")
    if not os.path.exists(f):
        return None
    d = pd.read_csv(f); g = d[d.type == "gap"].copy()
    g["p"] = np.where(g.p_strat > 0, g.p_strat, g.p_strat_lb_if_zero)
    out = []
    for T, gg in g.groupby("T"):
        c = d[(d.type == "comb") & (d["T"] == T)]
        out.append(dict(T=T, comb=float((c.succ / c.N).mean()), cov16384=float((1 - (1 - gg.p) ** 16384).mean()),
                        cov1024=float((1 - (1 - gg.p) ** 1024).mean())))
    return pd.DataFrame(out)


def main():
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.2))
    for ax, key in zip(axs, ["cov16384", "cov1024"]):
        for run in RUNS:
            tc = tilt_curve(run)
            ax.plot(tc.comb, tc[key], "-", color=COL[run], lw=1.8, label=f"{run}: novelty tilt (final)")
            b8 = tc[tc.beta == 8].iloc[0]
            ax.plot(b8.comb, b8[key], "o", color=COL[run], ms=5)
            tp = temp_points(run)
            if tp is not None:
                ax.plot(tp.comb, tp[key], "s--", color=COL[run], ms=4, lw=1, alpha=0.7, label=f"{run}: temperature (final)")
            e = tilt_curve(run, step=1000).iloc[0]
            ax.plot(e.comb, e[key], "*", color=COL[run], ms=12, mec="k", mew=0.5, label=f"{run}: 1k checkpoint, T=1")
        ax.set_xlabel("combinational per-sample success (imitation)")
        ax.set_ylabel(f"gap coverage, best-of-{key[3:]} with verifier")
        ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02); ax.grid(alpha=0.3)
    axs[0].legend(fontsize=6.5, loc="lower left")
    axs[0].set_title("Discovery vs imitation, final checkpoint (N = 16384)", fontsize=10)
    axs[1].set_title("same, N = 1024", fontsize=10)
    fig.tight_layout()
    for ext in ["png", "pdf"]:
        fig.savefig(os.path.join(H, "figures", f"fig_tradeoff.{ext}"), dpi=150)
    print("saved")


if __name__ == "__main__":
    main()
