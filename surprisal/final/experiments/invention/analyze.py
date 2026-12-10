"""Pre-registered analysis of the toy invention grid (PREREG.md: T1-T3 with Holm, secondary measures, figure).

Inputs: results/{ARM}_sp{S}_s{STEP}_classes.csv (eval_inv.py) and results/count_{ARM}_sp{S}.csv (count_baseline.py).
Per split: item bootstrap (B = 10,000), paired across checkpoints and arms (a split's items are identical in all arms);
splits are combined by averaging their estimates, resampling items within each split independently.

  python analyze.py [--B 10000] [--splits 0,1,2,3]
"""
from __future__ import annotations

import argparse
import glob
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.environ.get("INV_RESULTS", os.path.join(HERE, "results"))
STEPS = [500, 1000, 2000, 4000, 8000, 12000]
PRE = {"D3": [1000, 2000, 4000], "D4": [1000, 2000, 4000, 8000]}
ARMS = ["A0", "A1", "A2", "A3"]
FLOOR = 2.0 ** -60  # class masses below this are clipped (reported separately)


def bits(df):
    """Class bits of each item's own class (gap types); B_<X> for every class."""
    out = df.copy()
    for X in ["C", "D1", "D2", "D3", "D4", "U", "H"]:
        out[f"B_{X}"] = -np.log2(np.maximum(out[f"mass_{X}"], FLOOR))
    return out


def load_tf(arm, sp, ms=0):
    tag = f"{arm}_sp{sp}" + (f"_ms{ms}" if ms else "")
    fs = sorted(glob.glob(os.path.join(R, f"{tag}_s*_classes.csv")))
    if not fs:
        return None
    d = pd.concat([pd.read_csv(f) for f in fs])
    return bits(d)


def load_ct(arm, sp):
    f = os.path.join(R, f"count_{arm}_sp{sp}.csv")
    return bits(pd.read_csv(f)) if os.path.exists(f) else None


def mat(d, typ, col, steps):
    """items x steps matrix of col for item type typ."""
    g = d[d.type == typ].pivot_table(index="item", columns="step", values=col)
    return g[steps].to_numpy()


def slope(Y, steps):
    x = np.log2(np.array(steps, float)); x = x - x.mean()
    return (Y - Y.mean(1, keepdims=True)) @ x / (x @ x)


def boot_mean(vals_by_split, B, rng):
    """vals_by_split: list of per-item arrays (one per split). Returns estimate, CI, one-sided p (H1: >0)."""
    est = np.mean([v.mean() for v in vals_by_split])
    bs = np.zeros(B)
    for v in vals_by_split:
        idx = rng.integers(0, len(v), size=(B, len(v)))
        bs += v[idx].mean(1)
    bs /= len(vals_by_split)
    return est, np.percentile(bs, [2.5, 97.5]), bs


def holm(ps):
    order = np.argsort(ps); m = len(ps); adj = np.zeros(m); run = 0
    for k, i in enumerate(order):
        run = max(run, (m - k) * ps[i]); adj[i] = min(1.0, run)
    return adj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=10000)
    ap.add_argument("--splits", default="0,1,2,3")
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    splits = [int(s) for s in a.splits.split(",")]
    TF = {(arm, s): load_tf(arm, s) for arm in ARMS for s in splits}
    CT = {(arm, s): load_ct(arm, s) for arm in ARMS for s in splits}
    have = [s for s in splits if TF[("A1", s)] is not None and TF[("A0", s)] is not None]
    report = {"splits_used": have}
    # ---- stop rule: A0 gap-H bits rise 1k -> 12k
    stop = {s: float((mat(TF[("A0", s)], "gap", "B_H", [12000]) - mat(TF[("A0", s)], "gap", "B_H", [1000])).mean()) for s in have}
    report["stop_rule_A0_BH_12k_minus_1k"] = stop
    # ---- T1: A1 pre-debut slope, D3 and D4 averaged
    def t1_vals(src, s, arm="A1"):
        d = src[(arm, s)]
        v3 = slope(mat(d, "gapD3", "B_D3", PRE["D3"]), PRE["D3"])
        v4 = slope(mat(d, "gapD4", "B_D4", PRE["D4"]), PRE["D4"])
        return v3, v4
    T1 = [t1_vals(TF, s) for s in have]
    # cohorts have equal item counts (40): the per-item average of the two cohort slopes, paired by item index
    t1 = [(v3 + v4) / 2 for v3, v4 in T1]
    # ---- T2: [B_H(A1) - B_H(A0)]_tf - same for counting, gap-H, 12k
    def dH(src, s):
        return mat(src[("A1", s)], "gap", "B_H", [12000])[:, 0] - mat(src[("A0", s)], "gap", "B_H", [12000])[:, 0]
    t2 = [dH(TF, s) - dH(CT, s) for s in have]
    # ---- T3: A1 B_H(12k) - B_H(1k)
    t3 = [(mat(TF[("A1", s)], "gap", "B_H", [12000]) - mat(TF[("A1", s)], "gap", "B_H", [1000]))[:, 0] for s in have]
    res, ps = {}, []
    for name, vals, sign in [("T1", t1, +1), ("T2", t2, -1), ("T3", t3, +1)]:
        est, ci, bs = boot_mean(vals, a.B, rng)
        p = float(np.mean(sign * bs <= 0))
        per_split = {s: float(v.mean()) for s, v in zip(have, vals)}
        res[name] = dict(estimate=float(est), ci95=[float(ci[0]), float(ci[1])], p_one_sided=p, per_split=per_split,
                         split_dependent=bool(len({np.sign(x) for x in per_split.values()}) > 1))
        ps.append(p)
    for (name, r), padj in zip(res.items(), holm(np.array(ps))):
        r["p_holm"] = float(padj)
        ok = (r["ci95"][0] > 0) if name in ("T1", "T3") else (r["ci95"][1] < 0)
        r["supported"] = bool(ok and padj < 0.05)
    report["primary"] = res
    # ---- secondary
    sec = {}
    ct1 = [t1_vals(CT, s) for s in have]
    ex = [((v3 + v4) / 2) - ((c3 + c4) / 2) for (v3, v4), (c3, c4) in zip(T1, ct1)]
    est, ci, bs = boot_mean(ex, a.B, rng)
    sec["T1_excess_over_counting"] = dict(estimate=float(est), ci95=list(map(float, ci)),
                                          p_two_sided=float(2 * min(np.mean(bs <= 0), np.mean(bs >= 0))))
    sec["T1_by_cohort"] = {"D3": float(np.mean([v3.mean() for v3, _ in T1])), "D4": float(np.mean([v4.mean() for _, v4 in T1])),
                           "counting_D3": float(np.mean([c3.mean() for c3, _ in ct1])), "counting_D4": float(np.mean([c4.mean() for _, c4 in ct1]))}
    have2 = [s for s in have if TF[("A2", s)] is not None]
    if have2:
        for lab, src in [("tf", TF), ("count", CT)]:
            v = [mat(src[("A1", s)], "gap", "B_H", [12000])[:, 0] - mat(src[("A2", s)], "gap", "B_H", [12000])[:, 0] for s in have2]
            est, ci, _ = boot_mean(v, a.B, rng)
            sec[f"BH_A1_minus_A2_12k_{lab}"] = dict(estimate=float(est), ci95=list(map(float, ci)))
    # trajectories: mean class bits per arm x type x step (transformer and counting)
    traj = []
    for (arm, s), d in TF.items():
        if d is None:
            continue
        for typ in ["gap", "gapU", "gapD1", "gapD2", "gapD3", "gapD4", "comb", "base"]:
            X = {"gap": "H", "gapU": "U"}.get(typ, typ[3:] if typ.startswith("gapD") else "U")
            for src, lab in [(d, "tf"), (CT[(arm, s)], "count")]:
                if src is None:
                    continue
                g = src[src.type == typ].groupby("step")[f"B_{X}"].mean()
                for st, v in g.items():
                    traj.append(dict(arm=arm, split=s, type=typ, cls=X, step=int(st), model=lab, bits=float(v)))
    tr = pd.DataFrame(traj)
    tr.to_csv(os.path.join(R, "trajectories.csv"), index=False)
    # distance at debut (last pre-debut checkpoint) and recognition
    deb = {"D1": 1000, "D2": 2000, "D3": 4000, "D4": 8000}
    sec["distance_at_debut_tf"] = {k: float(np.mean([mat(TF[("A1", s)], f"gap{k}", f"B_{k}", [st]).mean() for s in have]))
                                   for k, st in deb.items()}
    rec = []
    for (arm, s), d in TF.items():
        if d is None:
            continue
        g = d[d.type.str.startswith("gap")]
        rec.append(g.groupby(["type", "step"]).apply(lambda x: (x.rec - x.rec_chance).mean()).rename("rec_minus_chance")
                   .reset_index().assign(arm=arm, split=s))
    if rec:
        pd.concat(rec).to_csv(os.path.join(R, "recognition.csv"), index=False)
    lowmass = {f"{arm}_sp{s}": int(((d.type == "gap") & (d.step == 12000) & (d.mass_H < 2.0 ** -20)).sum()) for (arm, s), d in TF.items() if d is not None}
    sec["n_gapH_items_mass_H_below_2^-20_at_12k"] = lowmass
    report["secondary"] = sec
    # ---- Addendum A (PREREG.md): fourth arm A3 (A1 schedule, rate 0.008). Own Holm family R1-R3; own rng so the
    # T1-T3 and secondary numbers above are unchanged by its presence.
    have3 = [s for s in have if TF[("A3", s)] is not None and CT[("A3", s)] is not None]
    if have3:
        rng3 = np.random.default_rng(1)
        r1 = [(lambda v: (v[0] + v[1]) / 2)(t1_vals(TF, s, "A3")) for s in have3]
        def dH31(src, s):
            return mat(src[("A3", s)], "gap", "B_H", [12000])[:, 0] - mat(src[("A1", s)], "gap", "B_H", [12000])[:, 0]
        r2 = [dH31(TF, s) - dH31(CT, s) for s in have3]
        r3 = [(mat(TF[("A3", s)], "gap", "B_H", [12000]) - mat(TF[("A3", s)], "gap", "B_H", [1000]))[:, 0] for s in have3]
        resA, psA = {}, []
        for name, vals, sign in [("R1", r1, +1), ("R2", r2, -1), ("R3", r3, +1)]:
            est, ci, bs = boot_mean(vals, a.B, rng3)
            p = float(np.mean(sign * bs <= 0))
            per_split = {s: float(v.mean()) for s, v in zip(have3, vals)}
            resA[name] = dict(estimate=float(est), ci95=[float(ci[0]), float(ci[1])], p_one_sided=p, per_split=per_split,
                              split_dependent=bool(len({np.sign(x) for x in per_split.values()}) > 1))
            psA.append(p)
        for (name, r), padj in zip(resA.items(), holm(np.array(psA))):
            r["p_holm"] = float(padj)
            ok = (r["ci95"][0] > 0) if name in ("R1", "R3") else (r["ci95"][1] < 0)
            r["supported"] = bool(ok and padj < 0.05)
        secA = {}
        cA = [(lambda v: (v[0] + v[1]) / 2)(t1_vals(CT, s, "A3")) for s in have3]
        est, ci, bs = boot_mean([x - y for x, y in zip(r1, cA)], a.B, rng3)
        secA["R1_excess_over_counting"] = dict(estimate=float(est), ci95=list(map(float, ci)),
                                               p_two_sided=float(2 * min(np.mean(bs <= 0), np.mean(bs >= 0))))
        for lab, src in [("tf", TF), ("count", CT)]:
            est, ci, _ = boot_mean([dH31(src, s) for s in have3], a.B, rng3)
            secA[f"BH_A3_minus_A1_12k_{lab}"] = dict(estimate=float(est), ci95=list(map(float, ci)))
        # dose: B_H(gap-H, 12k) per arm against the step-12k D-document share
        share = {"A0": 0.0, "A1": 0.112, "A2": 0.112, "A3": 0.224}
        secA["dose_BH_12k"] = {arm: dict(D_share_12k=share[arm],
                                         tf=float(np.mean([mat(TF[(arm, s)], "gap", "B_H", [12000]).mean() for s in have3])),
                                         count=float(np.mean([mat(CT[(arm, s)], "gap", "B_H", [12000]).mean() for s in have3])))
                               for arm in ARMS if all(TF[(arm, s)] is not None for s in have3)}
        secA["distance_at_debut_tf_A3"] = {k: float(np.mean([mat(TF[("A3", s)], f"gap{k}", f"B_{k}", [st]).mean() for s in have3]))
                                           for k, st in deb.items()}
        report["addendum_A3"] = dict(splits_used=have3, tests=resA, secondary=secA)
    # ---- Addendum B (PREREG.md): model-seed replication of T1-T3 on A0/A1 (model seed 1); own rng.
    TF1 = {(arm, s): load_tf(arm, s, ms=1) for arm in ["A0", "A1"] for s in splits}
    haveB = [s for s in have if TF1[("A0", s)] is not None and TF1[("A1", s)] is not None]
    if haveB:
        rngB = np.random.default_rng(2)
        TFavg = {}
        for k in TF1:
            if TF1[k] is not None and TF[k] is not None:
                cols = [f"B_{X}" for X in ["C", "D1", "D2", "D3", "D4", "U", "H"]]
                a0 = TF[k].set_index(["type", "item", "step"])[cols]
                a1 = TF1[k].set_index(["type", "item", "step"])[cols]
                TFavg[k] = ((a0 + a1.reindex(a0.index)) / 2).reset_index()
        def tests(src):
            v1 = [(lambda v: (v[0] + v[1]) / 2)(t1_vals(src, s)) for s in haveB]
            v2 = [(mat(src[("A1", s)], "gap", "B_H", [12000])[:, 0] - mat(src[("A0", s)], "gap", "B_H", [12000])[:, 0])
                  - dH(CT, s) for s in haveB]
            v3 = [(mat(src[("A1", s)], "gap", "B_H", [12000]) - mat(src[("A1", s)], "gap", "B_H", [1000]))[:, 0] for s in haveB]
            out, pp = {}, []
            for name, vals, sign in [("T1", v1, +1), ("T2", v2, -1), ("T3", v3, +1)]:
                est, ci, bs = boot_mean(vals, a.B, rngB)
                p = float(np.mean(sign * bs <= 0))
                per_split = {s: float(v.mean()) for s, v in zip(haveB, vals)}
                out[name] = dict(estimate=float(est), ci95=[float(ci[0]), float(ci[1])], p_one_sided=p, per_split=per_split,
                                 split_dependent=bool(len({np.sign(x) for x in per_split.values()}) > 1))
                pp.append(p)
            for (name, r), padj in zip(out.items(), holm(np.array(pp))):
                r["p_holm"] = float(padj)
                ok = (r["ci95"][0] > 0) if name in ("T1", "T3") else (r["ci95"][1] < 0)
                r["supported"] = bool(ok and padj < 0.05)
            return out
        seed1 = tests(TF1)
        both = tests(TFavg) if len(TFavg) == len(TF1) else None
        repl = {n: dict(seed0_supported=res[n]["supported"], seed1_supported=seed1[n]["supported"],
                        seed0_estimate=res[n]["estimate"], seed1_estimate=seed1[n]["estimate"],
                        replicates=bool(res[n]["supported"] == seed1[n]["supported"]
                                        and np.sign(res[n]["estimate"]) == np.sign(seed1[n]["estimate"])))
                for n in ["T1", "T2", "T3"]}
        # exploratory (not pre-registered): run-level interval over the 2 x |splits| (split, seed) runs, which carries
        # seed and split variance that the item bootstrap does not; t interval on run means.
        from scipy import stats
        run_level = {}
        for n in ["T1", "T2", "T3"]:
            xs = np.array([res[n]["per_split"][s_] for s_ in haveB] + [seed1[n]["per_split"][s_] for s_ in haveB])
            se = xs.std(ddof=1) / np.sqrt(len(xs)); tq = stats.t.ppf(0.975, len(xs) - 1)
            tstat = xs.mean() / se
            run_level[n] = dict(runs=[float(x) for x in xs], mean=float(xs.mean()), sd=float(xs.std(ddof=1)),
                                ci95_t=[float(xs.mean() - tq * se), float(xs.mean() + tq * se)],
                                p_two_sided_t=float(2 * stats.t.sf(abs(tstat), len(xs) - 1)))
        report["addendum_B_model_seed"] = dict(splits_used=haveB, seed1=seed1, seeds_averaged=both, replication=repl,
                                               run_level_exploratory=run_level,
                                               note="seed-0 tests use all splits in splits_used of the primary analysis")
    with open(os.path.join(R, "analysis.json"), "w") as f:
        json.dump(report, f, indent=1)
    print(json.dumps(report, indent=1))
    try:
        fig(tr)
    except Exception as e:  # figure is optional
        print("figure failed:", e)


def fig(tr):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    arms = [a for a in ARMS if a in set(tr.arm)]
    fig, axs = plt.subplots(1, len(arms), figsize=(5 * len(arms), 4.2), sharey=True)
    axs = np.atleast_1d(axs)
    cols = {"gap": "k", "gapU": "tab:gray", "gapD1": "tab:blue", "gapD2": "tab:orange", "gapD3": "tab:green", "gapD4": "tab:red"}
    for ax, arm in zip(axs, arms):
        for typ, c in cols.items():
            for lab, ls in [("tf", "-"), ("count", ":")]:
                g = tr[(tr.arm == arm) & (tr.type == typ) & (tr.model == lab)].groupby("step").bits.mean()
                if len(g):
                    ax.plot(g.index, g.values, ls, color=c, label=f"{typ} {'transformer' if lab == 'tf' else 'trigram'}")
        if arm in ("A1", "A3"):
            for st in [1500, 3000, 6000, 10000]:
                ax.axvline(st, color="0.85", lw=0.8)
        ax.set_xscale("log", base=2); ax.set_title(arm); ax.set_xlabel("training step")
    axs[0].set_ylabel("class bits (-log2 P, item's class)")
    axs[-1].legend(fontsize=6, ncol=2)
    fig.tight_layout()
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    fig.savefig(os.path.join(HERE, "figures", "fig_invention_classbits.png"), dpi=150)
    fig.savefig(os.path.join(HERE, "figures", "fig_invention_classbits.pdf"))


if __name__ == "__main__":
    main()
