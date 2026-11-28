"""Descriptive per-checkpoint summary (NOT the pre-registered analysis; that is analyze.py)."""
import glob, os, sys
import numpy as np, pandas as pd
rows = []
for f in sorted(glob.glob("results/QRW*_items.csv")):
    d = pd.read_csv(f); tag = os.path.basename(f).replace("_items.csv", "")
    g, c, b = d[d.type == "gap"], d[d.type == "comb"], d[d.type == "base"]
    rows.append(dict(ckpt=tag, step=int(g.step.iloc[0]),
                     comb_succ=(c.succ / c.N).mean(), base_succ=(b.succ / b.N).mean(),
                     anynew_gap=-g.log2_p_def_new.mean(), anynew_cb=-pd.concat([c, b]).log2_p_def_new.mean(),
                     share_dir=g.share_dir.mean(), chance_dir=g.chance_dir.mean(),
                     gap_S_strat=g.S_strat.replace(np.inf, np.nan).mean(), n_strat0=int((g.p_strat <= 0).sum()),
                     reach95_gap=g["reach_topp0.95"].mean(), reach95_comb=c["reach_topp0.95"].mean(),
                     pD_solving=g.p_D_given_solving_def_weighted.mean()))
print(pd.DataFrame(rows).sort_values(["ckpt"]).round(3).to_string(index=False))
