"""World-2 horizon analysis (conventions of experiments/synthetic/analyze_e2_horizon.py).

  python analyze2.py RW [RWls RWr1 ...]

Gap items: S = invention + exploitation, invention = -log2 P_M(DEF of a solving concept) (exact, teacher
forcing; both reaction orders, all symbols), exploitation = -log2 P(D | solving DEF forced) (canonical
order, mean over symbols and solving concepts, floored at 0.5/N_strat when 0 successes, as world 1).
Also reported: the exact stratified estimate S_strat (weighted over all solving DEF strings) with the
one-sided 95% censoring bound when every forced sample fails.
Base / comb: S = -log2 max(succ/N, 0.5/N).
Outputs: results/horizon_{TAG}.csv, results/summary_{TAGS}.json, figures/fig_W2_horizon[...].png
"""
import json
import os
import sys

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

H = os.path.dirname(os.path.abspath(__file__))
STEPS_ALL = [500, 1000, 2000, 4000, 8000, 12000]
N_STRAT = 64
B = 4000


def path(tag, s):
    return os.path.join(H, "results", f"{tag}_s{s}_items.csv" if s != 12000 else f"{tag}_items.csv")


def load(tag):
    steps = [s for s in STEPS_ALL if os.path.exists(path(tag, s))]
    out = {}
    for s in steps:
        d = pd.read_csv(path(tag, s))
        g = d[d.type == "gap"].reset_index(drop=True)
        it = pd.DataFrame(dict(
            inv=-np.log2(g.p_def_solving),
            exp=-np.log2(g.p_D_given_solving_def.clip(lower=0.5 / N_STRAT)),
            anynew=-np.log2(g.p_def_new),
            chance=-np.log2(g.n_solving / (g.n_new if 'n_new' in g else 16.0)),
            cens=g.p_D_given_solving_def == 0,
            S_strat=np.where(np.isfinite(g.S_strat), g.S_strat, g.S_strat_lb_if_zero),
            strat_cens=~np.isfinite(g.S_strat),
            KL=g.KL_star_bits, gap_unforced_succ=g.succ / g.N,
            p_forced=g.p_D_given_solving_def, logit_gap=g.first_logit_gap_nats))
        it["S"] = it.inv + it.exp
        it["sel"] = it.inv - it.anynew
        cb = d[d.type == "comb"].reset_index(drop=True)
        bs = d[d.type == "base"].reset_index(drop=True)
        out[s] = dict(gap=it,
                      comb=pd.DataFrame(dict(S=-np.log2((cb.succ / cb.N).clip(lower=0.5 / cb.N)),
                                             KL=cb.KL_star_bits, p_forced=cb.p_D_given_pstar_def,
                                             p=cb.succ / cb.N, inv_pstar=-np.log2(cb.p_def_pstar))),
                      base=pd.DataFrame(dict(S=-np.log2((bs.succ / bs.N).clip(lower=0.5 / bs.N)),
                                             KL=bs.KL_star_bits, p=bs.succ / bs.N)),
                      norm=float(d.param_norm.iloc[0]))
    return out


def boot_mean(x, rng):
    x = np.asarray(x, float)
    n = len(x)
    bs = x[rng.integers(0, n, (B, n))].mean(1)
    return float(x.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def fmt(t):
    return f"{t[0]:+.2f} [{t[1]:+.2f}, {t[2]:+.2f}]"


def run(tag, rng):
    D = load(tag)
    steps = sorted(D)
    rows = []
    for s in steps:
        g, c, b = D[s]["gap"], D[s]["comb"], D[s]["base"]
        r = dict(step=s, base_S=b.S.mean(), base_p=b.p.mean(), comb_S=c.S.mean(), comb_p=c.p.mean(),
                 comb_P_forced_known=c.p_forced.mean(), gap_P_forced_new=g.p_forced.mean(),
                 gate_ratio=g.p_forced.mean() / max(c.p_forced.mean(), 1e-12),
                 KL_gap=g.KL.mean(), KL_comb=c.KL.mean(), KL_base=b.KL.mean(),
                 anynew=g.anynew.mean(), sel=g.sel.mean(), chance=g.chance.mean(),
                 S_strat=g.S_strat.mean(), frac_strat_cens=g.strat_cens.mean(), frac_exp_cens=g.cens.mean(),
                 param_norm=D[s]["norm"], logit_gap=g.logit_gap.mean(), gap_unforced_succ=g.gap_unforced_succ.mean())
        for k in ["S", "inv", "exp"]:
            m, lo, hi = boot_mean(g[k], rng)
            r[k], r[k + "_lo"], r[k + "_hi"] = m, lo, hi
        rows.append(r)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(H, "results", f"horizon_{tag}.csv"), index=False)
    summ = {"tag": tag, "n_gap": len(D[steps[0]]["gap"]), "n_comb": len(D[steps[0]]["comb"]),
            "n_base": len(D[steps[0]]["base"])}

    def paired(a, b, typ, k):
        return boot_mean((D[b][typ][k] - D[a][typ][k]).values, rng)

    def rising(a, b, typ, k):
        dl = (D[b][typ][k] - D[a][typ][k]).values
        return f"{int((dl > 0).sum())}/{len(dl)}"
    if 1000 in D and steps[-1] > 1000:
        a, b = 1000, steps[-1]
        for typ, k in [("gap", "S"), ("gap", "inv"), ("gap", "exp"), ("gap", "S_strat"), ("gap", "anynew"),
                       ("gap", "sel"), ("gap", "KL"), ("comb", "S"), ("comb", "KL"), ("base", "S"), ("base", "KL")]:
            summ[f"d_{typ}_{k}_1k_{b}"] = paired(a, b, typ, k)
            summ[f"rising_{typ}_{k}_1k_{b}"] = rising(a, b, typ, k)
        # (a) contrast: gap change minus comb change (unpaired items: independent bootstrap)
        dg = (D[b]["gap"].S - D[a]["gap"].S).values; dc = (D[b]["comb"].S - D[a]["comb"].S).values
        bs = (dg[rng.integers(0, len(dg), (B, len(dg)))].mean(1) - dc[rng.integers(0, len(dc), (B, len(dc)))].mean(1))
        summ["d_gap_minus_d_comb"] = (float(dg.mean() - dc.mean()), *np.percentile(bs, [2.5, 97.5]).tolist())
    if 500 in D:
        b = steps[-1]
        for typ, k in [("gap", "S"), ("gap", "inv"), ("gap", "anynew"), ("gap", "sel"), ("comb", "S"), ("base", "S")]:
            summ[f"d_{typ}_{k}_500_{b}"] = paired(500, b, typ, k)
    # invention rate per doubling on successive intervals and late - early acceleration
    rates = {}
    for a, b in zip(steps[:-1], steps[1:]):
        x = (D[b]["gap"].inv - D[a]["gap"].inv).values / np.log2(b / a)
        rates[f"{a}-{b}"] = boot_mean(x, rng)
    summ["inv_rate_per_doubling"] = rates
    if 4000 in D and 1000 in D and steps[-1] == 12000:
        early = (D[4000]["gap"].inv - D[1000]["gap"].inv).values / 2.0
        late = (D[12000]["gap"].inv - D[4000]["gap"].inv).values / np.log2(3.0)
        summ["inv_rate_early_1k_4k"] = boot_mean(early, rng)
        summ["inv_rate_late_4k_12k"] = boot_mean(late, rng)
        summ["inv_accel_late_minus_early"] = boot_mean(late - early, rng)
        summ["d_inv_4k_12k"] = paired(4000, 12000, "gap", "inv")
        summ["d_anynew_4k_12k"] = paired(4000, 12000, "gap", "anynew")
    # selection vs chance at each step (paired over items)
    summ["sel_minus_chance"] = {s: boot_mean((D[s]["gap"].sel - D[s]["gap"].chance).values, rng) for s in steps}
    print(f"=== {tag}")
    print(df.round(3).to_string())
    for k, v in summ.items():
        if isinstance(v, tuple):
            print(f"  {k}: {fmt(v)}")
        elif isinstance(v, dict):
            print(f"  {k}: " + "; ".join(f"{kk}: {fmt(vv)}" for kk, vv in v.items()))
        else:
            print(f"  {k}: {v}")
    df["tag"] = tag
    return df, summ, D


def main():
    tags = sys.argv[1:] or ["RW"]
    rng = np.random.default_rng(0)
    res = [run(t, rng) for t in tags]
    out = {t: s for t, (_, s, _) in zip(tags, res)}
    # cross-run comparisons (same world, paired items): label smoothing
    Ds = {t: D for t, (_, _, D) in zip(tags, res)}
    for t in tags:
        if t.endswith("ls") or "ls" in t:
            base_t = t.replace("ls", "")
            if base_t in Ds and 12000 in Ds[t] and 4000 in Ds[t] and 12000 in Ds[base_t]:
                A, Bd = Ds[base_t], Ds[t]
                dd = ((A[12000]["gap"].inv - A[4000]["gap"].inv) - (Bd[12000]["gap"].inv - Bd[4000]["gap"].inv)).values
                out[f"{base_t}_minus_{t}_d_inv_4k_12k"] = boot_mean(dd, rng)
                out[f"{base_t}_minus_{t}_inv_at_12k"] = boot_mean((A[12000]["gap"].inv - Bd[12000]["gap"].inv).values, rng)
                print(f"  {base_t} - {t}: d_inv(4k->12k) {fmt(out[f'{base_t}_minus_{t}_d_inv_4k_12k'])}, "
                      f"inv at 12k {fmt(out[f'{base_t}_minus_{t}_inv_at_12k'])}")
    with open(os.path.join(H, "results", "summary_" + "_".join(tags) + ".json"), "w") as f:
        json.dump(out, f, indent=1, default=float)
    # ---- figure (style of experiments/synthetic/figures/fig_E2_horizon.png) + mechanism panel
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.3))
    sty = ["-", "--", ":", "-."]
    for i, (df, _, _) in enumerate(res):
        x, ls, t = df.step, sty[i % 4], df.tag.iloc[0]
        if "ls" in t:
            continue
        ax[0].plot(x, df.S, "o" + ls, c="#c0392b", label=f"{t}: gap items $S_M$")
        ax[0].fill_between(x, df.S_lo, df.S_hi, color="#c0392b", alpha=.10)
        ax[0].plot(x, df.inv, "s" + ls, c="#e67e22", label=f"{t}: invention bits")
        ax[0].plot(x, df.comb_S, "o" + ls, c="#2980b9", label=f"{t}: combinational $S_M$")
        ax[0].plot(x, df.base_S, "o" + ls, c="#27ae60", label=f"{t}: base $S_M$")
        ax[1].plot(x, df.KL_gap, "o" + ls, c="k", label=f"{t}: gap queries")
        ax[1].plot(x, df.KL_comb, "o" + ls, c="#2980b9", alpha=.7, label=f"{t}: comb queries")
        ax[1].plot(x, df.KL_base, "o" + ls, c="#27ae60", alpha=.7, label=f"{t}: base queries")
    for i, (df, _, _) in enumerate(res):
        t = df.tag.iloc[0]
        c = "#2980b9" if "ls" in t else "#c0392b"
        ax[2].plot(df.step, df.inv, "o" + sty[i % 4], c=c, label=f"{t}: invention bits")
        ax[2].plot(df.step, df.anynew, "s" + sty[i % 4], c=c, alpha=.5, label=f"{t}: any-new-DEF bits")
    ngp = os.path.join(H, "results", "ngram_invention_w0.csv")
    if os.path.exists(ngp):
        ng = pd.read_csv(ngp)
        ax[2].plot(ng.step, ng.inv, "k^:", label="Witten-Bell trigram: invention bits")
    for a in ax:
        a.set_xscale("log"); a.set_xlabel("training step")
    ax[0].set_ylabel("bits"); ax[0].legend(fontsize=6); ax[0].set_title("World 2 (reactions): imitation horizon")
    ax[1].set_ylabel("KL$(P_*\\|P_M)$ [bits]"); ax[1].legend(fontsize=6); ax[1].set_title("Off-support KL (horizon theorem)")
    ax[2].set_ylabel("bits (gap items, mean)"); ax[2].legend(fontsize=6); ax[2].set_title("Mechanism controls")
    plt.tight_layout()
    plt.savefig(os.path.join(H, "figures", "fig_W2_horizon" + ("" if tags == ["RW"] else "_" + "_".join(tags)) + ".png"), dpi=150)


if __name__ == "__main__":
    main()
