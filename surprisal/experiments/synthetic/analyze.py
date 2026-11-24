"""Tables and figures from results/*.csv.   python analyze.py  -> figures/*.png, results/summary.json"""
from __future__ import annotations

import glob
import json
import math
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RES, FIG = os.path.join(HERE, "results"), os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
K_TRAIN = 4
B = 3
rng = np.random.default_rng(0)
COL = {"S": "#4C78A8", "M": "#F58518", "L": "#54A24B", "rw": "#888888"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})


def step_axis(ax, steps):
    """Log-scaled training-step axis with one readable tick per evaluated snapshot."""
    steps = sorted(set(int(s) for s in steps))
    ax.set_xscale("log")
    ax.minorticks_off()
    ax.set_xticks(steps)
    ax.set_xticklabels([f"{s // 1000}k" if s >= 1000 and s % 1000 == 0 else str(s) for s in steps], fontsize=7)


def boot_ci(x, f=np.median, n=2000):
    x = np.asarray(x)
    if len(x) == 0:
        return np.nan, np.nan
    bs = [f(rng.choice(x, len(x))) for _ in range(n)]
    return np.percentile(bs, 2.5), np.percentile(bs, 97.5)


# D_any: any valid derivation (sampled); D_short: a minimal-length one (sampled, "short"; or exact by
# summing teacher-forced probabilities of all shortest paths, "exact" - no censoring)
VARIANTS = {"any": "", "short": "_short", "exact": "_short_exact"}


def cols(df, v):
    """View of a pairs/hints frame with the columns of discovery variant v renamed to the plain names."""
    sfx = VARIANTS[v]
    d = df.copy()
    d["is_exact"] = v == "exact"
    if v == "exact":
        d["S"] = d.S_short_exact
        d["S_lo"] = d["S_hi"] = d.S
        d["censored"] = False
        return d
    if not sfx:
        return d
    for c in ["succ", "S", "S_lo", "S_hi", "censored"]:
        if c + sfx in d:
            d[c] = d[c + sfx]
    for c in ["succ_h", "S_Dh", "S_lo_Dh", "S_hi_Dh", "censored_Dh", "nu_emp"]:
        src = c + sfx
        if src in d:
            d[c] = d[src]
    return d


def slope_fit(df, kmin, kmax):
    """OLS slope of per-pair S on k (censored pairs at their lower bound), pair-bootstrap CI."""
    d = df[(df.k >= kmin) & (df.k <= kmax)]
    k, S = d.k.values.astype(float), d.S.values

    def fit(ix):
        return np.polyfit(k[ix], S[ix], 1)[0]
    est = fit(np.arange(len(k)))
    bs = [fit(rng.integers(0, len(k), len(k))) for _ in range(1000)]
    return [float(est), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), float(d.censored.mean())]


def pooled_S(d):
    """-log2 of the success probability averaged over queries."""
    p = (2.0 ** -d.S).mean() if d.is_exact.all() else d.succ.sum() / d.N.sum()
    return -math.log2(p) if p > 0 else np.inf


def model_files():
    """tag -> loader of the per-query frame (sampled results merged with exact teacher-forced ones)."""
    tags = {os.path.basename(f).rsplit("_", 1)[0] for f in glob.glob(f"{RES}/*_pairs.csv") + glob.glob(f"{RES}/*_exact.csv")}
    return {t: t for t in tags if not t.startswith("dbg")}


def load_pairs(tag):
    fp, fe = f"{RES}/{tag}_pairs.csv", f"{RES}/{tag}_exact.csv"
    if os.path.exists(fp):
        d = pd.read_csv(fp)
        if os.path.exists(fe):
            e = pd.read_csv(fe)
            d = d.drop(columns=[c for c in e.columns if c in d and c not in ("A", "B", "k")]).merge(e, on=["A", "B", "k"])
        return d
    return pd.read_csv(fe)


def memoriser_baseline():
    """Exact S of the 'memorised reachability' walker (world.py) for every held-out query."""
    import sys
    sys.path.insert(0, HERE)
    from world import World, WorldConfig
    w = World(WorldConfig())
    o = w.observed_distance()
    rows = []
    for k, prs in w.test_pairs.items():
        for A, B in prs:
            pa, ps = w.memorised_walker(A, B, o)
            rows.append(dict(A=A, B=B, k=k, p_mem_any=pa, p_mem_short=ps, src_observed=bool(o[A, B] >= 0)))
    return pd.DataFrame(rows)


def e1(summary):
    files = model_files()
    if not files:
        return
    mem = memoriser_baseline()
    finals = [t for t in ["S", "M", "L"] if t in files]
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.6))
    out = {}
    for ai, v in enumerate(["any", "exact"]):
        ax = axes[ai]
        for tag in finals:
            df = cols(load_pairs(tag), v)
            ks = sorted(df.k.unique())
            med = np.array([df[df.k == k].S.median() for k in ks])
            ci = np.array([boot_ci(df[df.k == k].S.values) for k in ks])
            pooled = [pooled_S(df[df.k == k]) for k in ks]
            ax.errorbar(ks, med, yerr=[med - ci[:, 0], ci[:, 1] - med], marker="o", ms=4, capsize=2,
                        label=f"model {tag}: median", color=COL[tag])
            ax.plot(ks, pooled, ls=":", marker=".", color=COL[tag], alpha=0.7, label=f"model {tag}: pooled")
            per_k = {}
            for k in ks:
                g = df[df.k == k]
                per_k[int(k)] = dict(median_S=float(g.S.median()), mean_S=float(g.S.mean()), pooled_S=float(pooled_S(g)),
                                     frac_censored=float(g.censored.mean()),
                                     frac_S_le_KL=float((g.S_lo <= g.KL_star_bits + 1e-9).mean()))
                if v == "any":
                    per_k[int(k)].update(greedy_success=float(g.greedy_success.mean()),
                                         p_first_step_sp=float(g.p_first_step_sp.mean()),
                                         frac_succ_shortest=float(g.frac_succ_shortest.mean()),
                                         invalid_edge=float(g.st_invalid_edge.mean()),
                                         wrong_end=float(g.st_wrong_end.mean()), too_long=float(g.st_too_long.mean()),
                                         median_KL_star=float(g.KL_star_bits.median()))
            out.setdefault(tag, {})[v] = dict(per_k=per_k, slope_all=slope_fit(df, 1, 6),
                                              slope_in=slope_fit(df, 1, K_TRAIN), slope_out=slope_fit(df, K_TRAIN, 6))
        df = load_pairs(finals[0])
        ks = sorted(df.k.unique())
        ax.plot(ks, [df[df.k == k].S_rw_sp.median() for k in ks], "--", color=COL["rw"],
                label=r"uniform walk along a shortest path")
        ax.plot(ks, [df[df.k == k].S_rw_hit.median() for k in ks], "-.", color=COL["rw"],
                label=r"uniform walk, hits $B$ within 12 steps")
        pm = mem.groupby("k")[f"p_mem_{'any' if v == 'any' else 'short'}"].mean()
        ax.plot(pm.index, -np.log2(pm.values), ":", color="k", marker="x", ms=4,
                label="corpus memoriser (pooled; exact)")
        summary.setdefault("E1_memoriser", {})[v] = {int(k): float(-np.log2(x)) for k, x in pm.items()}
        ax.axvspan(K_TRAIN + 0.5, 6.5, color="#eeeeee", zorder=-1)
        ax.set_xlabel("shortest-path distance k of held-out query")
        ax.set_ylabel(r"$S(D|q)$ [bits]")
        ax.set_title({"any": r"$D_{any}$: any valid derivation ($\leq$12 steps)",
                      "exact": r"$D_{short}$: a minimal-length derivation (exact)"}[v], fontsize=9)
        if ai == 0:
            ax.legend(fontsize=6, frameon=False)
    ax = axes[2]
    main = "M" if "M" in files else finals[0]
    df = cols(load_pairs(main), "exact")
    jit = rng.uniform(-0.18, 0.18, len(df))
    unc = ~df.censored
    ax.scatter(df.k[unc] + jit[unc], df.S[unc], s=7, alpha=0.6, color=COL["M"], label=r"$S(D_{short}|q)$ per query")
    ax.scatter(df.k[~unc] + jit[~unc], df.S[~unc], s=14, marker="^", color="k", label="censored (0/N): lower bound")
    ax.scatter(df.k + jit, df.KL_star_bits, s=6, marker="x", alpha=0.5, color="#B279A2",
               label=r"KL$(P_*\|P_M)$: T-A upper bound (here $S_*=0$)")
    ax.set_yscale("symlog", linthresh=0.1)
    ax.set_xlabel("k"); ax.set_ylabel("bits")
    ax.set_title(f"model {main}: per query (shaded: k > k_train)", fontsize=9)
    ax.axvspan(K_TRAIN + 0.5, 6.5, color="#eeeeee", zorder=-1)
    ax.legend(fontsize=6, frameon=False)
    fig.tight_layout(); fig.savefig(f"{FIG}/fig1_E1_depth.png", dpi=160); plt.close(fig)
    summary["E1"] = out


def e1_training_steps(summary):
    """E3 along training + T-A on S_*=0 items: exact S(D_short|q) and KL(P_*||P_M) at snapshots of M."""
    tags = sorted([t for t in model_files() if re.fullmatch(r"M_s\d+", t)], key=lambda t: int(t[3:]))
    if not tags:
        return
    steps = [int(t[3:]) for t in tags]
    if "M" in model_files():
        tags.append("M"); steps.append(12000)
    groups = {"k ≤ 3 (inside corpus depth)": [1, 2, 3], "k = 4 (corpus max depth)": [4], "k = 5–6 (beyond corpus)": [5, 6]}
    gcol = ["#4C78A8", "#F58518", "#E45756"]
    rec = {}
    for t, st in zip(tags, steps):
        d = cols(load_pairs(t), "exact")
        for g, ks in groups.items():
            x = d[d.k.isin(ks)]
            rec[(g, st)] = dict(pooled=pooled_S(x), logmean=x.S.mean(), median=x.S.median(), KL=x.KL_star_bits.mean(),
                                KLmed=x.KL_star_bits.median(), frac_S_le_KL=float((x.S <= x.KL_star_bits + 1e-6).mean()))
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
    for (g, ks), c in zip(groups.items(), gcol):
        axes[0].plot(steps, [rec[(g, s)]["pooled"] for s in steps], marker="o", ms=4, color=c, label=g + ": pooled")
        axes[0].plot(steps, [rec[(g, s)]["logmean"] for s in steps], marker="s", ms=3, ls="--", color=c, alpha=0.7,
                     label=g + ": mean of per-query S")
        axes[1].plot(steps, [rec[(g, s)]["KL"] for s in steps], marker="o", ms=4, color=c, label=g)
    step_axis(axes[0], steps); axes[0].set_xlabel("training step (model M)")
    axes[0].set_ylabel(r"$S(D_{short}|q)$ [bits], exact"); axes[0].set_title("distance along training", fontsize=9)
    axes[0].legend(fontsize=5.5, frameon=False)
    step_axis(axes[1], steps); axes[1].set_xlabel("training step (model M)")
    axes[1].set_ylabel(r"mean KL$(P_*\|P_M)$ per held-out query [bits]")
    axes[1].set_title(r"T-A slack (upper bound on $S$ since $S_*=0$)", fontsize=9)
    axes[1].legend(fontsize=6, frameon=False)
    fig.tight_layout(); fig.savefig(f"{FIG}/fig_E3_training_steps.png", dpi=160); plt.close(fig)
    summary["E3_training_steps"] = {f"{g} @ {s}": v for (g, s), v in rec.items()}


def e4(summary):
    if not os.path.exists(f"{RES}/M_hints.csv"):
        return
    h0 = pd.read_csv(f"{RES}/M_hints.csv")
    p0 = pd.read_csv(f"{RES}/M_pairs.csv")
    res = {}
    for v in ["short", "any"]:
        h = cols(h0, v)
        p = cols(p0, v)[["A", "B", "S", "S_hi", "censored", "succ", "N"]]
        h = h.merge(p, on=["A", "B"])
        h["V"] = h.S - h.S_Dh
        ok = ~h.censored & ~h.censored_Dh
        h["log2nu"] = np.log2(h.nu_emp.clip(lower=1e-12))
        h["bottleneck"] = h.nsp == 1
        h["dlog2N"] = [(math.log2(math.log(2) / -math.log1p(-a / n)) if 0 < a < n else np.nan)
                       - (math.log2(math.log(2) / -math.log1p(-c / m)) if 0 < c < m else np.nan)
                       for a, n, c, m in zip(h.succ, h.N, h.succ_h, h.N_hint)]
        sub = h[ok & (h.j < h.k)]
        info = sub[sub.S > 1.0]  # informative regime: unhinted success < 1/2
        if v == "short":
            fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
            ax = axes[0]
            for bn, c, lab in [(True, "#E45756", "unique shortest path (bottleneck)"),
                               (False, "#4C78A8", "several shortest paths")]:
                d = info[info.bottleneck == bn]
                ax.scatter(d.S_hint, d.V, s=9, alpha=0.6, color=c, label=f"{lab}, n={len(d)}")
            m = max(info.S_hint.max(), info.V.max()) if len(info) else 1
            ax.plot([0, m], [0, m], "k-", lw=0.8, label=r"$V=S(h|q)$ (T1 bound)")
            ax.set_xlabel(r"waypoint-hint surprisal $S(h|q)$ [bits]")
            ax.set_ylabel(r"$V=S(D|q)-S(D|q,h)$ [bits]")
            ax.set_title(r"E4 ($D_{short}$; queries with $S(D|q)>1$)", fontsize=9)
            ax.legend(fontsize=6, frameon=False)
            ax = axes[1]
            d = info[info.nu_emp > 0]
            ax.scatter(d.S_hint + d.log2nu, d.V, s=9, alpha=0.6, c=np.log2(d.nsp), cmap="coolwarm")
            if len(d):
                lo, hi = min((d.S_hint + d.log2nu).min(), d.V.min()), max((d.S_hint + d.log2nu).max(), d.V.max())
                ax.plot([lo, hi], [lo, hi], "k-", lw=0.8)
            ax.set_xlabel(r"$S(h|q)+\log_2\hat\nu$")
            ax.set_ylabel("V (measured)")
            ax.set_title(r"T1 identity, $\hat\nu$ = P(through waypoint | success)", fontsize=9)
            ax = axes[2]
            d = sub[sub.nu_emp.notna()]
            sc = ax.scatter(d.nu_gt_sp, d.nu_emp, s=8, alpha=0.5, c=d.k, cmap="viridis")
            plt.colorbar(sc, ax=ax, label="k")
            ax.plot([0, 1], [0, 1], "k-", lw=0.8)
            ax.set_xlabel("share of the graph's shortest paths through the waypoint")
            ax.set_ylabel(r"model necessity $\hat\nu$")
            ax.set_title("waypoint necessity: model vs ground truth", fontsize=9)
            fig.tight_layout(); fig.savefig(f"{FIG}/fig2_E4_hints.png", dpi=160); plt.close(fig)
        bn, mp = info[info.bottleneck], info[~info.bottleneck]
        dd = info[info.nu_emp > 0]
        ex = sub[(sub.succ_h / sub.N_hint <= 0.5) & sub.dlog2N.notna()]
        dn = sub.dropna(subset=["nu_emp"])
        res[v] = dict(
            n_rows=int(len(h)), n_uncensored_partial_hints=int(len(sub)), n_informative=int(len(info)),
            frac_V_le_Shint_plus_CI=float((info.V <= info.S_hint + (info.S_hi - info.S)).mean()) if len(info) else np.nan,
            frac_V_le_Shint=float((info.V <= info.S_hint).mean()) if len(info) else np.nan,
            slack_bottleneck_median=float((bn.S_hint - bn.V).median()), n_bottleneck=int(len(bn)),
            slack_multi_median=float((mp.S_hint - mp.V).median()), n_multi=int(len(mp)),
            nu_bottleneck_median=float(bn.nu_emp.median()), nu_multi_median=float(mp.nu_emp.median()),
            T1_resid_median_abs=float((dd.V - dd.S_hint - dd.log2nu).abs().median()) if len(dd) else np.nan,
            corr_nu_emp_gt=float(np.corrcoef(dn.nu_gt_sp, dn.nu_emp)[0, 1]) if len(dn) > 2 else np.nan,
            corr_p_h_tf_vs_sampled=float(np.corrcoef(2.0 ** -sub.S_hint, sub.p_h_empirical)[0, 1]),
            exchange=dict(
                n=int(len(ex)),
                frac_dlog2N_in_band=float(((ex.dlog2N >= ex.V - 1e-9) & (ex.dlog2N <= ex.V + 0.471 + 1e-9)).mean()) if len(ex) else np.nan,
                median_dlog2N_minus_V=float((ex.dlog2N - ex.V).median()) if len(ex) else np.nan))
        h.to_csv(f"{RES}/M_hints_merged_{v}.csv", index=False)
    summary["E4"] = res


def subgoal(summary):
    fs = glob.glob(f"{RES}/M_subgoal.csv")
    if not fs:
        return
    p = cols(load_pairs("M"), "exact")   # the checker certifies minimal-length paths
    sg = pd.read_csv(fs[0]).merge(p[["A", "B", "k", "S"]], on=["A", "B", "k"])
    sg["log2_outcome_steps"] = sg.S + np.log2(sg.k)        # E[#samples] * k steps per sample
    sg["log2_stepwise"] = np.log2(sg.stepwise_cost)
    ks = sorted(sg.k.unique())
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
    ax = axes[0]
    for col, lab, c in [("log2_outcome_steps", r"outcome-only best-of-N: $k\cdot 2^{S(D_{short}|q)}$ steps", "#E45756"),
                        ("log2_stepwise", r"waypoint checker: $\sum_i 1/q_i$ step proposals", "#4C78A8")]:
        for stat, ls, mk in [("mean", "-", "o"), ("median", "--", "s")]:
            y = [getattr(sg[sg.k == k][col], stat)() for k in ks]
            ax.plot(ks, y, ls=ls, marker=mk, ms=4, color=c, label=f"{lab} ({'mean of log2' if stat == 'mean' else 'median'})")
    ax.plot(ks, np.log2(ks), color="k", lw=0.6, ls=":", label="log2 k (perfect model)")
    ax.set_xlabel("depth k"); ax.set_ylabel("log2 cost [steps generated]")
    ax.set_title("verifiable subgoals: product vs sum (model M)", fontsize=9)
    ax.legend(fontsize=5.5, frameon=False)
    ax = axes[1]
    sc = ax.scatter(sg.log2_outcome_steps, sg.log2_stepwise, c=sg.k, s=8, cmap="viridis")
    m = sg.log2_outcome_steps.max()
    ax.plot([0, m], [0, m], "k-", lw=0.6)
    plt.colorbar(sc, ax=ax, label="k")
    ax.set_xlabel("log2 outcome-only cost"); ax.set_ylabel("log2 stepwise cost")
    ax.set_title("per query (below diagonal: checker helps)", fontsize=9)
    fig.tight_layout(); fig.savefig(f"{FIG}/fig3_subgoals.png", dpi=160); plt.close(fig)
    summary["subgoal"] = {int(k): dict(log2_outcome_mean=float(sg[sg.k == k].log2_outcome_steps.mean()),
                                       log2_outcome_median=float(sg[sg.k == k].log2_outcome_steps.median()),
                                       log2_stepwise_mean=float(sg[sg.k == k].log2_stepwise.mean()),
                                       log2_stepwise_median=float(sg[sg.k == k].log2_stepwise.median()),
                                       frac_stepwise_cheaper=float((sg[sg.k == k].log2_stepwise < sg[sg.k == k].log2_outcome_steps).mean()))
                          for k in ks}


def e2(summary):
    for tag in ["XM2", "XM3"]:
        e2_one(summary, tag)


def e2_one(summary, tag):
    fs = glob.glob(f"{RES}/{tag}_*macro_items.csv")  # includes the final checkpoint's {tag}_macro_items.csv
    if not fs:
        return
    final_step = 12000

    def step_of(f):
        m = re.findall(r"_s(\d+)_macro", f)
        return int(m[0]) if m else final_step
    fs = sorted(fs, key=step_of)
    rows = []
    for f in fs:
        st = step_of(f)
        d = pd.read_csv(f)
        d["is_exact"] = False
        for t, g in d.groupby("type"):
            gap = t == "gap"
            ps = g.p_strat.mean() if gap else np.nan
            rows.append(dict(
                step=st, type=t, n=len(g), pooled_S=pooled_S(g), median_S=g.S.median(), frac_cens=g.censored.mean(),
                pooled_S_strat=(-math.log2(ps) if ps > 0 else np.inf) if gap else np.nan,
                n_gap_items_with_success=int((g.p_strat > 0).sum()) if gap else np.nan,
                p_D_given_solving_def=g.p_D_given_solving_def.mean() if gap else np.nan,
                p_D_given_pstar_def=g.p_D_given_pstar_def.mean() if t == "macro" and "p_D_given_pstar_def" in g else np.nan,
                p_def_pstar=g.p_def_pstar.mean() if t == "macro" and "p_def_pstar" in g else np.nan,
                KL_mean=g.KL_star_bits.mean(), KL_median=g.KL_star_bits.median(), CE_mean=g.CE_star_bits.mean(),
                p_def_any=g.p_def_any.mean(), p_def_known=g.p_def_known.mean(), p_def_new=g.p_def_new.mean(),
                p_def_solving=g.p_def_solving.mean(),
                S_event_bound=-math.log2(g.p_def_solving.mean()) if gap and g.p_def_solving.mean() > 0 else np.nan,
                gap_lemma_lb_median=g.gap_lemma_S_lb.median() if gap else np.nan,
                gap_lemma_frac_nonvacuous=float((g.gap_lemma_S_lb > 0).mean()) if gap else np.nan,
                frac_def_known_sampled=g.frac_def_known_sampled.mean()))
    r = pd.DataFrame(rows)
    colors = {"base": "#4C78A8", "macro": "#F58518", "gap": "#E45756"}
    labels = {"base": r"base: $d\leq K$, no concept needed ($S_*=0$)",
              "macro": r"macro: needs a corpus concept ($S_*=0$)",
              "gap": r"gap: needs a never-used concept ($S_*=\infty$)"}
    fig, axes = plt.subplots(1, 4, figsize=(16, 3.6))
    ax = axes[0]
    for t in ["base", "macro"]:
        g = r[r.type == t]
        ax.plot(g.step, g.pooled_S, marker="o", ms=4, color=colors[t], label=labels[t])
    g = r[r.type == "gap"]
    y = g.pooled_S_strat.replace(np.inf, np.nan)
    ax.plot(g.step, y, marker="s", ms=4, color=colors["gap"], label=labels["gap"] + ", stratified")
    ax.plot(g.step, g.S_event_bound, ls="--", color=colors["gap"], alpha=0.7,
            label=r"gap: lower bound $-\log_2 P_M$(DEF of a solving concept)")
    step_axis(ax, r.step); ax.set_xlabel("training step"); ax.set_ylabel(r"$S_M(D|q)$, pooled over 80 items [bits]")
    ax.set_title(f"E2 ({tag}): distance along training", fontsize=9)
    ax.legend(fontsize=5.5, frameon=False)
    ax = axes[1]
    for t in ["base", "macro", "gap"]:
        g = r[r.type == t]
        ax.plot(g.step, g.KL_mean, marker="o", ms=4, color=colors[t], label=t)
    step_axis(ax, r.step); ax.set_yscale("log"); ax.set_xlabel("training step")
    ax.set_ylabel(r"mean KL$(P_*\|P_M\,|\,q)$ on the evaluation queries [bits]")
    ax.set_title("imitation quality on the test queries", fontsize=9)
    ax.legend(fontsize=6, frameon=False)
    ax = axes[2]
    g = r[r.type == "gap"]
    ax.plot(g.step, g.p_def_new, marker="^", color="k", label=r"$P_M$(DEF of any never-used concept)")
    ax.plot(g.step, g.p_def_solving, marker="v", color=colors["gap"], label=r"$P_M$(DEF of a solving concept)")
    ax.plot(g.step, g.p_D_given_solving_def, marker="o", color="#54A24B", label=r"gap: $P_M(D\,|\,q,$ solving new DEF forced$)$")
    gm = r[r.type == "macro"]
    ax.plot(gm.step, gm.p_D_given_pstar_def, marker="o", ls="--", color=colors["macro"],
            label=r"macro: $P_M(D\,|\,q,$ corpus DEF forced$)$")
    ax.plot(gm.step, gm.p_def_pstar, marker="v", ls="--", color="#B279A2", label=r"macro: $P_M$(writes a corpus-process DEF)")
    step_axis(ax, r.step); ax.set_yscale("log"); ax.set_xlabel("training step")
    ax.set_title("inventing vs using a definition", fontsize=9)
    ax.legend(fontsize=6, frameon=False)
    ax = axes[3]
    for f in fs:
        st = step_of(f)
        d = pd.read_csv(f); d = d[d.type == "gap"]
        yv = d.S_strat.where(np.isfinite(d.S_strat), d.S_strat_lb_if_zero)
        ax.scatter(d.KL_star_bits * math.log(2), yv, s=6, alpha=0.5, label=f"step {st}")
    x = np.logspace(-2, 3, 100)
    ax.plot(x, np.maximum(0.5 * np.log2(2 / x), 0), "k-", lw=0.8, label=r"gap lemma: $\max(0, 0.5\,\log_2(2/\mathrm{KL}))$")
    ax.set_xscale("log"); ax.set_xlabel(r"KL$(P_*\|P_M\,|\,q)$ [nats], gap items")
    ax.set_ylabel(r"$S_M(D|q)$ (stratified; censored: lower bound)")
    ax.set_title("gap lemma per item", fontsize=9)
    ax.legend(fontsize=5, frameon=False, ncol=2)
    fig.tight_layout(); fig.savefig(f"{FIG}/fig4_E2_{tag}_along_training.png", dpi=160); plt.close(fig)
    summary[f"E2_{tag}_by_step"] = r.to_dict(orient="records")

    fm = sorted(glob.glob(f"{RES}/{tag}_*macro_matrix.csv"), key=step_of)
    if fm:
        from scipy.stats import mannwhitneyu
        out = {}
        for f in fm:
            st = step_of(f)
            m = pd.read_csv(f)
            items = pd.read_csv(f.replace("_macro_matrix", "_macro_items"))
            it = items[items.type == "gap"].copy()
            # best available unhinted distance: stratified estimate, else its censoring bound
            it["S_item"] = it.S_strat.where(np.isfinite(it.S_strat), it.S_strat_lb_if_zero)
            m = m.merge(it[["A", "B", "S_item", "p_strat"]], on=["A", "B"])
            m["p_h"] = m.succ_h / m.N_hint
            m["V"] = np.where(m.censored_h, np.nan, m.S_item - m.S_h)  # lower bound if S_item censored
            sol, non, kno = m[m.solving & ~m.known], m[~m.solving & ~m.known], m[m.known]
            auc = mannwhitneyu(sol.p_h, non.p_h).statistic / (len(sol) * len(non)) if len(sol) and len(non) else np.nan
            per_item_best = sol.groupby(["A", "B"]).p_h.max()
            out[st] = dict(mean_p_given_solving_def=float(sol.p_h.mean()), mean_p_given_placebo_new_def=float(non.p_h.mean()),
                           mean_p_given_known_def=float(kno.p_h.mean()),
                           frac_items_reachable_with_concept=float((per_item_best > 0).mean()),
                           frac_items_p_ge_half_with_concept=float((per_item_best >= 0.5).mean()),
                           median_V_solving_uncensored=float(sol.V.median()),
                           auc_solving_vs_placebo=float(auc),
                           n_items=int(m[["A", "B"]].drop_duplicates().shape[0]))
            # column breadth: #items where a concept's definition gives success > 0 at 95% (>= 3/256 successes)
            br = m[~m.known].groupby("concept").apply(lambda g: pd.Series(dict(
                breadth=int((g.succ_h >= 3).sum()), true_breadth=int(g.solving.sum()),
                hits_on_solving=int(((g.succ_h >= 3) & g.solving).sum()))))
            out[st]["breadth_corr_with_true"] = float(np.corrcoef(br.breadth, br.true_breadth)[0, 1]) if br.breadth.std() > 0 else np.nan
            out[st]["breadth_precision"] = float(br.hits_on_solving.sum() / max(br.breadth.sum(), 1))
            piv = m[~m.known].pivot_table(index=["A", "B"], columns="concept", values="p_h")
            solp = m[~m.known].pivot_table(index=["A", "B"], columns="concept", values="solving")
            order = np.argsort(-solp.values.sum(0))
            sv = solp.values[:, order] > 0
            rorder = np.argsort(np.where(sv.any(1), sv.argmax(1), sv.shape[1]), kind="stable")  # group items by concept
            fig, ax = plt.subplots(figsize=(6, 4.2))
            im = ax.imshow(piv.values[rorder][:, order], aspect="auto", cmap="magma", vmin=0, vmax=1, interpolation="nearest")
            yy, xx = np.nonzero(solp.values[rorder][:, order])
            ax.scatter(xx, yy, s=4, facecolors="none", edgecolors="cyan", linewidths=0.5, marker="s",
                       label="ground truth: concept solves item")
            ax.set_xlabel("never-used concept c (its definition forced as reasoning prefix)")
            ax.set_ylabel("gap item i")
            ax.set_title(f"P(D | q_i, DEF c), step {st}", fontsize=9)
            plt.colorbar(im, ax=ax, fraction=0.04)
            ax.legend(fontsize=6, loc="lower right")
            fig.tight_layout(); fig.savefig(f"{FIG}/fig5_E2_{tag}_value_matrix_s{st}.png", dpi=160); plt.close(fig)
        summary[f"E2_{tag}_matrix"] = out


def main():
    summary = {}
    for f in [e1, e1_training_steps, e4, subgoal, e2]:
        try:
            f(summary)
        except Exception as ex:  # keep going so partial results still render
            import traceback; traceback.print_exc()
            summary[f.__name__ + "_error"] = repr(ex)
    json.dump(summary, open(f"{RES}/summary.json", "w"), indent=1, default=float)
    print(json.dumps(summary, indent=1, default=float)[:6000])


if __name__ == "__main__":
    main()
