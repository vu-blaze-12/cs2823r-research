"""Scale comparison (0.5B / 1.5B / 3B) on the shared instances: table + figure.

Uses analyze.analyze() per model; restricts to instances present for every model.
"""
import json
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analyze import analyze, boot_mean, fin
from plots import C1, C2, C3, INK, MUTED

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = [("0.5b", "0.5B bf16", C1), ("1.5b", "1.5B bf16", C2), ("3b", "3B 4-bit", C3)]


def main():
    res = {}
    for m, _, _ in MODELS:
        if os.path.exists(os.path.join(HERE, "data", f"main_{m}.jsonl")):
            res[m] = {r["id"]: r for r in analyze(m, require=("U", "h1", "h1_pr", "h2"))}
    shared = sorted(set.intersection(*[set(v) for v in res.values()]))
    shared = [i for i in shared if all("h2" in res[m][i] or "p_h2" in res[m][i] for m in res)]
    print(f"shared instances: {len(shared)}  models: {list(res)}")
    out = {}
    for m, lab, _ in MODELS:
        if m not in res:
            continue
        rr = [res[m][i] for i in shared]
        p0 = np.array([r["p0"] for r in rr])
        out[m] = dict(
            mean_p0=float(p0.mean()), n_zero=int((p0 == 0).sum()),
            S0_median=float(np.median([r["S0"] if fin(r["S0"]) else math.log2(r["n0"]) for r in rr])),
            V_h1=boot_mean([r.get("V_h1") for r in rr]), S_sem_h1=boot_mean([r["S_sem_h1"] for r in rr]),
            nu_h1=boot_mean([r["nu_h1"] for r in rr]), V_h2=boot_mean([r.get("V_h2") for r in rr]),
            A1_gap=boot_mean([r["V_h1_pr"] - r["V_h1"] for r in rr if fin(r.get("V_h1_pr")) and fin(r.get("V_h1"))]),
            V_le_Ssem=(sum(r["V_h1"] <= r["S_sem_h1"] for r in rr if fin(r.get("V_h1")) and fin(r["S_sem_h1"])),
                       sum(1 for r in rr if fin(r.get("V_h1")) and fin(r["S_sem_h1"]))),
            S_h2_resid=boot_mean([-math.log2(r["p_h2"]) if r.get("p_h2") else None for r in rr]),
            k0=[r["k0"] for r in rr],
        )
        print(m, json.dumps({k: v for k, v in out[m].items() if k != "k0"}, default=str))
    json.dump(dict(shared=shared, models=out), open(os.path.join(HERE, "summary_scale.json"), "w"),
              indent=1, default=str)

    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.6))
    ax = axes[0]
    x = np.arange(len(shared))
    order = np.argsort([res["1.5b"][i]["S0"] for i in shared]) if "1.5b" in res else x
    for m, lab, col in MODELS:
        if m not in res:
            continue
        ys, lo = [], []
        for i in np.array(shared)[order]:
            r = res[m][i]
            ys.append(r["S0"] if fin(r["S0"]) else r["S0_cens"])
            lo.append(not fin(r["S0"]))
        ys = np.array(ys)
        ax.plot(x, ys, color=col, lw=1.5, marker="o", ms=4, label=lab)
        for xi, yi, c in zip(x, ys, lo):
            if c:
                ax.scatter(xi, yi, marker="^", s=40, facecolor="white", edgecolor=col, zorder=4)
    ax.set_xticks(x)
    ax.set_xticklabels(np.array(shared)[order], rotation=90, fontsize=6)
    ax.set_ylabel("S(D|q)  [bits]   (△ = censored lower bound)")
    ax.set_title("(a) distance per instance, by model size", fontsize=9, color=INK)
    ax.legend(fontsize=7)
    ax = axes[1]
    for m, lab, col in MODELS:
        if m not in res:
            continue
        for i in shared:
            r = res[m][i]
            if fin(r.get("V_h1")) and fin(r["S_sem_h1"]):
                ax.scatter(r["S_sem_h1"], r["V_h1"], color=col, s=18, edgecolor="white", lw=0.5)
        ax.scatter([], [], color=col, s=18, label=lab)
    ax.plot([0, 8], [0, 8], color=MUTED, ls="--", lw=1, label="V = S_sem")
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xlabel("S_sem(h1) = −log2 π̂  [bits]")
    ax.set_ylabel("V(h1)  [bits]")
    ax.set_title("(b) Lemma A across scale (each model's own h1)", fontsize=9, color=INK)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig5_scale.png"))
    print("fig5_scale.png written")


if __name__ == "__main__":
    main()
