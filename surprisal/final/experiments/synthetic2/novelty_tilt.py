"""Novelty-tilted decoding (tests Prop 14; reviewer round 4, change 2).

Decoder D_beta: the first line is drawn from the model's distribution over {all DEF lines, no DEF} tilted by
2^beta on DEF lines of compositions ABSENT from the training corpus (here: the new class; every known composition
occurs in the corpus), then the trace continues by ordinary sampling.  This is an exact decoder, and its success
probabilities follow in closed form from evaluate2.py's measurements:

    Z(q) = 1 - p_new(q) + 2^beta p_new(q)
    gap:       p_beta(D|q) = 2^beta * p_strat(q) / Z(q)                  (p_strat = exact stratified identity)
    comb/base: P_beta(D|q) >= P(D|q) / Z(q)                              (lower bound: ignores successes via new DEFs)

beta is chosen WITHOUT gap labels: the largest beta whose mean relative loss of comb+base success is <= eps.
Reports gap coverage at N in {1024, 16384} for the chosen beta, for every run x step, vs T = 1 (beta = 0).
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
RUNS = ["RW2", "RW2r1", "RW2s2", "RW2r2", "RW2t", "RW2tr1", "RW2S", "RW2Sr1", "RW2L", "RW2Lr1"]
STEPS = [500, 1000, 2000, 4000, 8000, 12000]
BETAS = np.arange(0, 30.5, 0.5)
rng = np.random.default_rng(0)


def item_file(run, st):
    return os.path.join(H, "results", f"{run}{'' if st == 12000 else f'_s{st}'}_items.csv")


def curves(d):
    g = d[d.type == "gap"]; o = d[d.type != "gap"]
    p_gap = np.where(g.p_strat > 0, g.p_strat, 0.0)
    res = []
    for b in BETAS:
        Zg = 1 - g.p_def_new + 2 ** b * g.p_def_new
        pb = np.minimum(2 ** b * p_gap / Zg, 1.0)
        Zo = 1 - o.p_def_new + 2 ** b * o.p_def_new
        rel = float(np.mean(1 / Zo))              # mean relative retention of comb/base success (lower bound)
        res.append(dict(beta=b, retain=rel, cov1024=float(np.mean(1 - (1 - pb) ** 1024)),
                        cov16384=float(np.mean(1 - (1 - pb) ** 16384)), mean_log2p=float(np.mean(np.log2(np.maximum(pb, 1e-300))))))
    return pd.DataFrame(res)


def main(eps=0.01):
    rows = []
    for run in RUNS:
        for st in STEPS:
            d = pd.read_csv(item_file(run, st))
            c = curves(d)
            ok = c[c.retain >= 1 - eps]
            b = float(ok.beta.max())
            r0 = c.iloc[0]; rb = c[c.beta == b].iloc[0]
            rows.append(dict(run=run, step=st, beta_star=b, retain=rb.retain,
                             cov1024_T1=r0.cov1024, cov1024_tilt=rb.cov1024,
                             cov16384_T1=r0.cov16384, cov16384_tilt=rb.cov16384,
                             S_T1=-r0.mean_log2p, S_tilt=-rb.mean_log2p))
    o = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print(f"=== novelty tilt, beta chosen on comb+base only (retain >= {1 - eps:.2f} of their success)")
    print(o.round(3).to_string(index=False))
    o.to_csv(os.path.join(H, "results", f"novelty_tilt_eps{eps}.csv"), index=False)
    return o


if __name__ == "__main__":
    import sys
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 0.01)
