"""What does novelty-tilted decoding exploit?  2x2 decomposition (reviewer round 5).

Under the class tilt, p_beta(D|q) = 2^b * p_new(q) * share(q) * x(q) / Z(q), where
  p_new(q)  = model's mass on any new-class DEF at gap query q             ("need detection": WHEN to invent)
  share(q)  = solving share of that mass, p_def_solving / p_def_new           ("selection": WHICH idea)
  x(q)      = P(D | q, solving DEF), mass-weighted                           (execution)
Ablations at the same beta* (beta* depends only on comb/base queries, so is unchanged):
  need: model p_new(q)   vs  FLAT = mean p_new over comb+base queries of the same checkpoint
  sel:  model share(q)   vs  UNIFORM = n_solving / n_new  (uniform over the new class's concepts)
Also reports need-detection ratio = mean p_new on gap queries / mean p_new on comb+base queries, and the
propose-early/execute-late hybrid for comparison (hybrid_compare.py's per-item analytic success if present).
"""
import os

import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
RUNS = ["RW2", "RW2r1", "RW2s2", "RW2r2", "RW2t", "RW2tr1", "RW2S", "RW2Sr1", "RW2L", "RW2Lr1"]


def main():
    tilt = pd.read_csv(os.path.join(H, "results", "novelty_tilt_eps0.01.csv"))
    out = []
    for run in RUNS:
        d = pd.read_csv(os.path.join(H, "results", f"{run}_items.csv"))
        g = d[d.type == "gap"].copy(); o = d[d.type != "gap"]
        b = float(tilt[(tilt.run == run) & (tilt.step == 12000)].beta_star.iloc[0]); B = 2 ** b
        x = (g.p_strat / g.p_def_solving).clip(upper=1).fillna(0)
        share = g.p_def_solving / g.p_def_new
        flat = float(o.p_def_new.mean())
        uni = g.n_solving / g.n_new
        res = dict(run=run, beta=b, need_ratio=float(g.p_def_new.mean() / flat),
                   need_ratio_median=float(np.median(g.p_def_new) / np.median(o.p_def_new)))
        for need_name, pn in [("model", g.p_def_new), ("flat", pd.Series(flat, index=g.index))]:
            for sel_name, sh in [("model", share), ("uniform", uni)]:
                p = pn * sh * x
                pb = np.minimum(B * p / (1 - pn + B * pn), 1)
                for N in [1024, 16384]:
                    res[f"cov{N}_{need_name}Need_{sel_name}Sel"] = float((1 - (1 - pb) ** N).mean())
        p1 = g.p_strat.clip(lower=0)
        for N in [1024, 16384]:
            res[f"cov{N}_T1"] = float((1 - (1 - p1) ** N).mean())
        out.append(res)
    o = pd.DataFrame(out)
    pd.set_option("display.width", 250)
    print(o.round(3).T.to_string())
    o.to_csv(os.path.join(H, "results", "tilt_decomp.csv"), index=False)


if __name__ == "__main__":
    main()
