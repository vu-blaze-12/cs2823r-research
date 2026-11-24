"""Discovery yield under verifier-guided search vs. training checkpoint, in both synthetic worlds.

For gap items, P(D|q) = p_strat (exact DEF mass times forced success). Expected coverage at budget N is
mean_items[1 - (1 - P(D|q))^N]: the fraction of gap items a verifier-guided best-of-N search would find.
Combinational success is the mean unforced success on items that need a known primitive.
Also evaluates a propose-early / execute-late hybrid: sample the DEF line from the step-500 checkpoint, then
continue with the step-s checkpoint, so P_hyb(D|q) = P_500(solving DEF | q) * P_s(D | q, solving DEF forced).
This is exactly the probability that procedure succeeds, because forced continuation is what P(D|DEF) measures.
Output: discovery_yield.csv and discovery_yield.png.
"""
import os, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); steps = [500, 1000, 2000, 4000, 8000, 12000]
runs = {"W1:XM3": ("synthetic", "XM3", "_macro_items", "macro"), "W1:XM3r1": ("synthetic", "XM3r1", "_macro_items", "macro"),
        "W1:XM3s2": ("synthetic", "XM3s2", "_macro_items", "macro"), "W1:XM3L": ("synthetic", "XM3L", "_macro_items", "macro"),
        "W2:RW2": ("synthetic2", "RW2", "_items", "comb"), "W2:RW2r1": ("synthetic2", "RW2r1", "_items", "comb")}
rows = []
def gap(d, t, suf, s):
    f = os.path.join(H, d, "results", f"{t}_s{s}{suf}.csv" if s != 12000 else f"{t}{suf}.csv")
    x = pd.read_csv(f); return x
for lab, (d, t, suf, ct) in runs.items():
    g0 = gap(d, t, suf, 500); g0 = g0[g0.type == "gap"].reset_index(drop=True)
    for s in steps:
        f = os.path.join(H, d, "results", f"{t}_s{s}{suf}.csv" if s != 12000 else f"{t}{suf}.csv")
        x = pd.read_csv(f); g = x[x.type == "gap"]; c = x[x.type == ct]; p = g.p_strat.fillna(0).clip(0, 1)
        gg = g.reset_index(drop=True)
        ph = (g0.p_def_solving * gg.p_D_given_solving_def.fillna(0)).clip(0, 1)
        rows.append(dict(run=lab, step=s, comb_success=(c.succ / c.N).mean(), hybrid_cov_16384=float((1 - (1 - ph) ** 16384).mean()),
                         **{f"cov_{N}": float((1 - (1 - p) ** N).mean()) for N in [64, 1024, 16384]}))
df = pd.DataFrame(rows); df.to_csv(os.path.join(H, "discovery_yield.csv"), index=False)
fig, ax = plt.subplots(1, 3, figsize=(14, 3.6))
for lab, g in df.groupby("run"):
    ls = "-" if lab.startswith("W2") else "--"
    ax[0].plot(g.step, g.cov_16384, "o" + ls, label=lab); ax[1].plot(g.step, g.comb_success, "o" + ls, label=lab)
    ax[2].plot(g.step, g.hybrid_cov_16384, "o" + ls, label=lab)
for a, t in zip(ax, ["gap items found by verifier search (N=16,384)", "combinational success (unforced)", "propose@500, execute@step (N=16,384)"]):
    a.set_xscale("log"); a.set_xlabel("training step"); a.set_title(t, fontsize=10); a.set_ylim(0, 1.02)
ax[0].legend(fontsize=7); plt.tight_layout(); plt.savefig(os.path.join(H, "discovery_yield.png"), dpi=150)
print(df.pivot(index="step", columns="run", values="cov_16384").round(2))
print(df.pivot(index="step", columns="run", values="hybrid_cov_16384").round(2))
