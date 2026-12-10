"""Analyse temp_eval.py output (results/temp_<ckpt>.csv): decoding-temperature control, Cor 13.1(a,b).

Per checkpoint x T:
  - gap distance S_T = -log2 p_T(D) (exact stratified identity). When p_strat = 0 (no forced success), the
    one-sided 95% bound p <= p_strat_lb_if_zero is used, so the reported mean S_T is a LOWER bound on distance;
    n_cens counts such items.
  - coverage of gap items by best-of-N with a perfect verifier, N in {1024, 16384}
    (an upper bound where censored).
  - comb / base per-sample success (the imitation cost of T).
Prediction test (Cor 13.1a): for each seed, dS_T(1k -> final) vs dS_1 / T, item-paired bootstrap.
"""
from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(0)


def load():
    out = []
    for f in sorted(glob.glob(os.path.join(H, "results", "temp_RW*.csv"))):
        d = pd.read_csv(f)
        ck = d.ckpt.iloc[0]
        run, step = (ck.split("_s")[0], int(ck.split("_s")[1])) if "_s" in ck else (ck, 12000)
        out.append(d.assign(run=run, step=step))
    return pd.concat(out)


def boot(x, B=4000):
    x = np.asarray(x, float)
    m = rng.integers(0, len(x), (B, len(x)))
    return float(x.mean()), *np.percentile(x[m].mean(1), [2.5, 97.5])


def main():
    d = load()
    g = d[d.type == "gap"].copy()
    g["cens"] = g.p_strat <= 0
    g["p_use"] = np.where(g.cens, g.p_strat_lb_if_zero, g.p_strat)
    g["S_T"] = -np.log2(g.p_use)
    for N in [1024, 16384]:
        g[f"cov{N}"] = 1 - (1 - g.p_use) ** N
    ok = d[d.type != "gap"].assign(rate=lambda x: x.succ / x.N).pivot_table(index=["run", "step", "T"], columns="type",
                                                                              values="rate", aggfunc="mean")
    tab = g.groupby(["run", "step", "T"]).agg(S_T=("S_T", "mean"), n_cens=("cens", "sum"), n=("S_T", "size"),
                                              cov1024=("cov1024", "mean"), cov16384=("cov16384", "mean"),
                                              p_new=("p_def_new", lambda x: np.log2(x).mean()),
                                              rec=("p_def_solving", "sum"))
    tab["rec"] = g.groupby(["run", "step", "T"]).apply(lambda x: (x.p_def_solving / x.p_def_new).mean())
    tab = tab.join(ok)
    pd.set_option("display.width", 200)
    print("=== per checkpoint x T (S_T in bits: mean -log2 p_T(D), lower bound if n_cens > 0; "
          "p_new = mean log2 P_T(any new-class DEF); rec = solving share of new-class DEF mass)")
    print(tab.round(3).to_string())
    print("\n=== Cor 13.1(a) prediction: dS_T(1k -> 12k) vs dS_1 / T (uncensored items only, paired)")
    for run in sorted(g.run.unique()):
        a = g[(g.run == run) & (g.step == 1000)]; b = g[(g.run == run) & (g.step == 12000)]
        if a.empty or b.empty:
            continue
        m = a.merge(b, on=["T", "s", "t"], suffixes=("_a", "_b"))
        base = m[m["T"] == 1.0].set_index(["s", "t"])
        for T in sorted(m["T"].unique()):
            mt = m[m["T"] == T].set_index(["s", "t"])
            keep = (~mt.cens_a) & (~mt.cens_b) & (~base.cens_a) & (~base.cens_b)
            if keep.sum() < 5:
                print(f"  {run} T={T}: too few uncensored items ({int(keep.sum())})"); continue
            dT = (mt.S_T_b - mt.S_T_a)[keep]; d1 = (base.S_T_b - base.S_T_a)[keep]
            print(f"  {run} T={T}: n={int(keep.sum())}  dS_T {boot(dT)[0]:+.2f} [{boot(dT)[1]:+.2f},{boot(dT)[2]:+.2f}]"
                  f"  dS_1/T {boot(d1 / T)[0]:+.2f}  ratio dS_T/dS_1 {dT.mean() / d1.mean():.2f} (pred {1 / T:.2f})")
    tab.reset_index().to_csv(os.path.join(H, "results", "temp_summary.csv"), index=False)


if __name__ == "__main__":
    main()
