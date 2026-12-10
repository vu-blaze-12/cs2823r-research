"""Pre-registered analysis of the Qwen ladder on the invention world (PREREG.md, "Qwen ladder tests").

Per size (0.5B, 1.5B, 3B), split seed 0, arms A0/A1, model seeds 0/1, first 30 items per type:
  L1  A1: slope of B_Dk on gap-Dk items against log2(step), from step 50 to the last pre-debut checkpoint
      (D3: 50, 100, 200, 500; D4: 50, 100, 200, 500, 1000), D3 and D4 averaged  -> > 0
  L2  B_H(A1) - B_H(A0) on gap-H items at step 2000                              -> < 0
  L3  A1: B_H(2000) - B_H(50) on gap-H items                                     -> > 0
Per-item quantities are averaged over the two seeds, then items are resampled (paired bootstrap, B = 10,000,
95% percentile intervals, one-sided p); Holm over L1-L3 within each size. No trend with size is claimed.

Secondary (PREREG: "the counting comparison for the ladder is secondary"): the same L1 and L2 statistics for the
trigram counting model on the world tokens of the same document mix (results/count_ladder_{A0,A1}_sp0.csv,
count_baseline.py --ladder), and the excess transformer minus counting, item-paired.

Input: every Q{size}_{arm}_split0_seed{seed}_s{step}_classes.csv under c3runs/ (any job directory). Files from the
cancelled pre-patch job (c3runs/qwen_h100_seed0_partial) are used only for step 0, the base-model evaluation, which
does not depend on training (PREREG deviation of 2026-12-09).
  python analyze_ladder.py [--B 10000]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PRE = {"D3": [50, 100, 200, 500], "D4": [50, 100, 200, 500, 1000]}
SIZES = ["0.5B", "1.5B", "3B", "7B"]   # 7B: PREREG Addendum D (A1 seed 0 only; L1, L3; appended last so the
                                        # shared rng stream, and every 0.5B-3B number, is unchanged)
FLOOR = 2.0 ** -60
PAT = re.compile(r"Q(?P<size>[0-9.]+B)_(?P<arm>A[012])_split0_seed(?P<seed>\d)_s(?P<step>\d+)(?P<fs>_fs)?_classes\.csv$")


def load_all():
    rows = {}
    for f in glob.glob(os.path.join(HERE, "c3runs", "**", "*_classes.csv"), recursive=True):
        m = PAT.search(os.path.basename(f))
        if not m:
            continue
        if "qwen_h100_seed0_partial" in f and int(m["step"]) != 0:
            continue
        key = (m["size"], m["arm"], int(m["seed"]), int(m["step"]))
        if key in rows:          # the same file may exist in two job directories; keep the first, check equality
            continue
        d = pd.read_csv(f)
        d = pd.concat([d, pd.DataFrame({f"B_{X}": -np.log2(np.maximum(d[f"mass_{X}"], FLOOR))
                                        for X in ["C", "D1", "D2", "D3", "D4", "U", "H"]})], axis=1)
        rows[key] = d
    return rows


def item_vec(rows, size, arm, typ, col, step, seeds=(0, 1)):
    if size == "count":
        seeds = (0,)
    """Item vector (first 30 items) of col, averaged over the available seeds; None if no seed has it."""
    vs = []
    for s in seeds:
        d = rows.get((size, arm, s, step))
        if d is None:
            continue
        g = d[d.type == typ].sort_values("item")[col].to_numpy()[:30]
        vs.append(g)
    return (np.mean(vs, 0), len(vs)) if vs else (None, 0)


def slope_items(rows, size, typ, col, steps):
    ys, n = [], []
    for st in steps:
        v, k = item_vec(rows, size, "A1", typ, col, st)
        if v is None:
            return None, 0
        ys.append(v); n.append(k)
    Y = np.stack(ys, 1)
    x = np.log2(np.array(steps, float)); x -= x.mean()
    return (Y - Y.mean(1, keepdims=True)) @ x / (x @ x), min(n)


def load_count():
    out = {}
    for arm in ["A0", "A1"]:
        f = os.path.join(HERE, "results", f"count_ladder_{arm}_sp0.csv")
        if os.path.exists(f):
            d = pd.read_csv(f)
            for X in ["C", "D1", "D2", "D3", "D4", "U", "H"]:
                d[f"B_{X}"] = -np.log2(np.maximum(d[f"mass_{X}"], FLOOR))
            for step, g in d.groupby("step"):
                out[("count", arm, 0, int(step))] = g
    return out


def boot(v, B, rng, sign):
    idx = rng.integers(0, len(v), size=(B, len(v)))
    bs = v[idx].mean(1)
    return float(v.mean()), [float(x) for x in np.percentile(bs, [2.5, 97.5])], float(np.mean(sign * bs <= 0))


def holm(ps):
    order = np.argsort(ps); m = len(ps); adj = np.zeros(m); run = 0
    for k, i in enumerate(order):
        run = max(run, (m - k) * ps[i]); adj[i] = min(1.0, run)
    return adj


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--B", type=int, default=10000); a = ap.parse_args()
    rng = np.random.default_rng(0)
    rows = load_all()
    CNT = load_count()
    have = sorted({k[:3] for k in rows})
    report = {"runs_found": [f"{s}_{a}_seed{sd}: steps {sorted(k[3] for k in rows if k[:3] == (s, a, sd))}" for s, a, sd in have]}
    traj = []
    for (size, arm, seed, step), d in list(rows.items()) + list(CNT.items()):
        for typ in ["gap", "gapU", "gapD1", "gapD2", "gapD3", "gapD4"]:
            X = {"gap": "H", "gapU": "U"}.get(typ, typ[3:])
            traj.append(dict(size=size, arm=arm, seed=seed, step=step, type=typ, bits=float(d[d.type == typ][f"B_{X}"].head(30).mean())))
    pd.DataFrame(traj).sort_values(["size", "arm", "seed", "type", "step"]).to_csv(os.path.join(HERE, "results", "ladder_trajectories.csv"), index=False)
    out = {}
    for size in SIZES:
        res, ps, names = {}, [], []
        s3, n3 = slope_items(rows, size, "gapD3", "B_D3", PRE["D3"])
        s4, n4 = slope_items(rows, size, "gapD4", "B_D4", PRE["D4"])
        if s3 is not None and s4 is not None:
            est, ci, p = boot((s3 + s4) / 2, a.B, rng, +1)
            res["L1"] = dict(estimate=est, ci95=ci, p_one_sided=p, D3=float(s3.mean()), D4=float(s4.mean()), seeds=min(n3, n4))
            ps.append(p); names.append("L1")
        h1, k1 = item_vec(rows, size, "A1", "gap", "B_H", 2000)
        h0, k0 = item_vec(rows, size, "A0", "gap", "B_H", 2000)
        if h1 is not None and h0 is not None:
            est, ci, p = boot(h1 - h0, a.B, rng, -1)
            res["L2"] = dict(estimate=est, ci95=ci, p_one_sided=p, seeds=min(k1, k0))
            ps.append(p); names.append("L2")
        h50, k50 = item_vec(rows, size, "A1", "gap", "B_H", 50)
        if h1 is not None and h50 is not None:
            est, ci, p = boot(h1 - h50, a.B, rng, +1)
            res["L3"] = dict(estimate=est, ci95=ci, p_one_sided=p, seeds=min(k1, k50))
            ps.append(p); names.append("L3")
        if ps:
            for n, padj in zip(names, holm(np.array(ps))):
                r = res[n]; r["p_holm"] = float(padj)
                ok = r["ci95"][1] < 0 if n == "L2" else r["ci95"][0] > 0
                r["supported"] = bool(ok and padj < 0.05)
                r["complete"] = r["seeds"] == (1 if size == "7B" else 2)
            if size == "7B":
                res["addendum_D"] = dict(seeds=1, holm_family=names,
                                         note="one seed per arm (Addendum D: A1; Addendum E: A0)" if "L2" in names
                                         else "A1 seed 0 only; no A0, so no L2 or window control")
        # secondary: counting model and excess over counting (no correction)
        sec = {}
        c3s, _ = slope_items(CNT, "count", "gapD3", "B_D3", PRE["D3"])
        c4s, _ = slope_items(CNT, "count", "gapD4", "B_D4", PRE["D4"])
        ch1, _ = item_vec(CNT, "count", "A1", "gap", "B_H", 2000)
        ch0, _ = item_vec(CNT, "count", "A0", "gap", "B_H", 2000)
        if c3s is not None and c4s is not None:
            sec["L1_counting"] = dict(estimate=float(((c3s + c4s) / 2).mean()), D3=float(c3s.mean()), D4=float(c4s.mean()))
            if "L1" in res:
                est, ci, p = boot((s3 + s4) / 2 - (c3s + c4s) / 2, a.B, rng, +1)
                sec["L1_excess_over_counting"] = dict(estimate=est, ci95=ci, p_two_sided=float(min(1, 2 * min(p, 1 - p))))
        if ch1 is not None and ch0 is not None:
            sec["L2_counting"] = dict(estimate=float((ch1 - ch0).mean()))
            if "L2" in res:
                est, ci, p = boot((h1 - h0) - (ch1 - ch0), a.B, rng, -1)
                sec["L2_excess_over_counting"] = dict(estimate=est, ci95=ci, p_two_sided=float(min(1, 2 * min(p, 1 - p))))
        # exploratory (not pre-registered): the same pre-debut-window slope in A0, where D3/D4 are never used, and
        # A1 - A0 (does watching invention change the drift of not-yet-invented concepts?); per-seed L1-L3
        def slope_arm(arm, typ, col, steps):
            ys = [item_vec(rows, size, arm, typ, col, st)[0] for st in steps]
            if any(y is None for y in ys):
                return None
            Y = np.stack(ys, 1); x = np.log2(np.array(steps, float)); x -= x.mean()
            return (Y - Y.mean(1, keepdims=True)) @ x / (x @ x)
        a0s3, a0s4 = slope_arm("A0", "gapD3", "B_D3", PRE["D3"]), slope_arm("A0", "gapD4", "B_D4", PRE["D4"])
        if a0s3 is not None and s3 is not None and s4 is not None:
            rngE = np.random.default_rng(5)
            v0 = (a0s3 + a0s4) / 2
            e0, c0, _ = boot(v0, a.B, rngE, +1)
            ed, cd, _ = boot((s3 + s4) / 2 - v0, a.B, rngE, +1)
            sec["exploratory_A0_window_slope"] = dict(estimate=e0, ci95=c0)
            sec["exploratory_A1_minus_A0_window_slope"] = dict(estimate=ed, ci95=cd)
        res["secondary"] = sec
        # Addendum C (PREREG.md): static-variety arm A2 at 0.5B and 1.5B; own Holm family per size over C1, C2
        h2, k2 = item_vec(rows, size, "A2", "gap", "B_H", 2000)
        if h2 is not None and h0 is not None and h1 is not None:
            rngC = np.random.default_rng(3)
            c, pc = {}, []
            est, ci, p = boot(h2 - h0, a.B, rngC, -1)
            c["C1_A2_minus_A0"] = dict(estimate=est, ci95=ci, p_one_sided=p, seeds=min(k2, k0)); pc.append(p)
            est, ci, p = boot(h1 - h2, a.B, rngC, +1)
            c["C2_A1_minus_A2"] = dict(estimate=est, ci95=ci, p_two_sided=float(min(1, 2 * min(p, 1 - p))), seeds=min(k1, k2))
            pc.append(c["C2_A1_minus_A2"]["p_two_sided"])
            for (n, r), padj in zip(c.items(), holm(np.array(pc))):
                r["p_holm"] = float(padj)
                ok = r["ci95"][1] < 0 if n.startswith("C1") else (r["ci95"][0] > 0 or r["ci95"][1] < 0)
                r["supported"] = bool(ok and padj < 0.05)
                r["complete"] = r["seeds"] == 2
            res["addendum_C"] = c
        out[size] = res
    report["tests"] = out
    with open(os.path.join(HERE, "results", "ladder_analysis.json"), "w") as f:
        json.dump(report, f, indent=1)
    print(json.dumps(report, indent=1))
    try:
        fig(pd.DataFrame(traj))
    except Exception as e:  # figure is optional
        print("figure failed:", e)


def fig(tr):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    tr = tr[tr.step > 0]
    sizes = [s for s in SIZES if s in set(tr["size"])]
    fig, axs = plt.subplots(2, len(sizes), figsize=(4.6 * len(sizes), 7.4), sharey="row", squeeze=False)
    cols = {"gap": "k", "gapD3": "tab:green", "gapD4": "tab:red", "gapU": "tab:gray"}
    deb = {"gapD3": 700, "gapD4": 1200}
    for j, size in enumerate(sizes):
        for i, arm in enumerate(["A0", "A1"]):   # A2 (Addendum C) is reported in the table, not the figure
            ax = axs[i, j]
            if not len(tr[(tr["size"] == size) & (tr.arm == arm)]):
                ax.axis("off"); ax.set_title(f"Qwen2.5-{size}, {arm} (not run)")   # axis off: sharey keeps the row's ticks
                continue
            for typ, c in cols.items():
                g = tr[(tr["size"] == size) & (tr.arm == arm) & (tr.type == typ)].groupby("step").bits.mean()
                if len(g):
                    ax.plot(g.index, g.values, "-o", ms=3, color=c, label=f"{typ} Qwen")
                gc = tr[(tr["size"] == "count") & (tr.arm == arm) & (tr.type == typ)].groupby("step").bits.mean()
                if len(gc):
                    ax.plot(gc.index, gc.values, ":", color=c, label=f"{typ} trigram")
                if arm == "A1" and typ in deb:
                    ax.axvline(deb[typ], color=c, lw=0.8, alpha=0.4)
            ax.set_xscale("log", base=2); ax.set_title(f"Qwen2.5-{size}, {arm}")
            if i == 1:
                ax.set_xlabel("training step")
            if j == 0:
                ax.set_ylabel("class bits (-log2 P, item's class)")
    axs[1, -1].legend(fontsize=6, ncol=2)
    fig.tight_layout()
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    fig.savefig(os.path.join(HERE, "figures", "fig_ladder_classbits.png"), dpi=150)
    fig.savefig(os.path.join(HERE, "figures", "fig_ladder_classbits.pdf"))


if __name__ == "__main__":
    main()
