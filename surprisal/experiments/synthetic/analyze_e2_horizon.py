"""E2 headline: distance to snapshot-gap items vs training step (model XM3, full_explicit).

For gap items every success must write a solving new DEF (base paths exceed the budget; known
DEFs cannot solve by construction), so  P(D|q) = sum_c P(DEF c|q) P(D|q,DEF c), c in solving set.
P(DEF c|q) is exact (teacher forcing); P(D|q,DEF c) is sampled (N_strat per concept).
We split S_M(D|q) = invention bits (-log2 P(DEF solving)) + exploitation bits (-log2 P(D|solving DEF)).
Usage: analyze_e2_horizon.py [TAG ...] (default XM3). Inputs: results/{TAG}_s{step}_macro_items.csv. Outputs: figures/fig_E2_horizon[_TAGS].png, results/E2_horizon_{TAG}.csv
"""
import os, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__))
import sys
TAGS = sys.argv[1:] or ["XM3"]          # e.g. XM3 XM3r1 XM3L
STEPS_ALL = [500, 1000, 2000, 4000, 8000, 12000]
def f(tag, s): return os.path.join(H, "results", f"{tag}_s{s}_macro_items.csv" if s != 12000 else f"{tag}_macro_items.csv")
EPS_N = 64  # N_strat: floor for P(D|def) when 0 successes -> report as censored using 0.5/N (Jeffreys-like)
def run(tag):
    STEPS = [s for s in STEPS_ALL if os.path.exists(f(tag, s))]
    rows, items = [], {}
    for s in STEPS:
        d = pd.read_csv(f(tag, s)); g = d[d.type == "gap"].reset_index(drop=True)
        pdg = g.p_D_given_solving_def.clip(lower=0.5 / EPS_N)  # censored floor
        inv = -np.log2(g.p_def_solving); exp_ = -np.log2(pdg); S = inv + exp_
        items[s] = pd.DataFrame(dict(inv=inv, exp=exp_, S=S, cens=g.p_D_given_solving_def == 0))
        comb = d[d.type == "macro"]; base = d[d.type == "base"]
        rows.append(dict(step=s, base_S=-np.log2((base.succ / base.N).clip(lower=0.5 / 512)).mean(),
                         macro_S=-np.log2((comb.succ / comb.N).clip(lower=0.5 / 512)).mean(),
                         KL_gap=g.KL_star_bits.mean(), p_def_new_unhinted=g.p_def_new.mean()))
    rng = np.random.default_rng(0); n = len(items[STEPS[0]])
    for r, s in zip(rows, STEPS):
        it = items[s]
        for k in ["inv", "exp", "S"]:
            bs = [it[k].values[rng.integers(0, n, n)].mean() for _ in range(2000)]
            r[k] = it[k].mean(); r[k + "_lo"], r[k + "_hi"] = np.percentile(bs, [2.5, 97.5])
        r["frac_exp_censored"] = it.cens.mean()
    # paired change first->last checkpoint in S, inv, exp
    a, b = items[STEPS[1]], items[STEPS[-1]]
    for k in ["S", "inv", "exp"]:
        dlt = (b[k] - a[k]).values; bs = [dlt[rng.integers(0, n, n)].mean() for _ in range(4000)]
        print(f"[{tag}] paired change {k} (step {STEPS[1]}->{STEPS[-1]}): {dlt.mean():+.2f} bits [{np.percentile(bs,2.5):+.2f}, {np.percentile(bs,97.5):+.2f}], items rising: {(dlt>0).sum()}/{n}")
    df = pd.DataFrame(rows); df.to_csv(os.path.join(H, "results", f"E2_horizon_{tag}.csv"), index=False)
    print(df.round(2).to_string())
    df["tag"] = tag
    return df

dfs = [run(t) for t in TAGS]
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
sty = {0: "-", 1: "--", 2: ":"}
for i, df in enumerate(dfs):
    x, ls, t = df.step, sty[i % 3], df.tag.iloc[0]
    ax[0].plot(x, df.S, "o" + ls, c="#c0392b", label=f"{t}: gap items $S_M$")
    ax[0].fill_between(x, df.S_lo, df.S_hi, color="#c0392b", alpha=.10)
    ax[0].plot(x, df.inv, "s" + ls, c="#e67e22", label=f"{t}: invention bits")
    ax[0].plot(x, df.macro_S, "o" + ls, c="#2980b9", label=f"{t}: combinational macro $S_M$")
    ax[0].plot(x, df.base_S, "o" + ls, c="#27ae60", label=f"{t}: base $S_M$")
    ax[1].plot(x, df.KL_gap, "o" + ls, c="k", label=t)
ax[0].set_xscale("log"); ax[0].set_xlabel("training step"); ax[0].set_ylabel("bits"); ax[0].legend(fontsize=6, ncol=1); ax[0].set_title("Imitation horizon: gap items recede with training")
ax[1].set_xscale("log"); ax[1].set_xlabel("training step"); ax[1].set_ylabel("KL$(P_*\\|P_M)$ on gap queries [bits]"); ax[1].legend(fontsize=7); ax[1].set_title("Off-support KL (horizon theorem)")
plt.tight_layout(); plt.savefig(os.path.join(H, "figures", "fig_E2_horizon" + ("" if TAGS == ["XM3"] else "_" + "_".join(TAGS)) + ".png"), dpi=150)
