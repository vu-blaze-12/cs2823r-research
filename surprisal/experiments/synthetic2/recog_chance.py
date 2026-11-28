"""Recognition against two chance levels (reviewer round 4).
chance_all = |solving| / |new class|; chance_dir = |solving| / |direction-consistent new| where a concept is
direction-consistent with residual dl = t - s if every species it moves is moved in dl's direction.
Shares from per-concept DEF mass columns pc_<c> (gap queries)."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common2 import make_world
import torch
RUNS = {"RW2": 0, "RW2r1": 1, "RW2s2": 0, "RW2r2": 2, "RW2ls": 0, "RW2t": 0, "RW2S": 0}
if len(sys.argv) > 1:
    RUNS = {r: 0 for r in sys.argv[1:]}
out = []
for run, ws in RUNS.items():
    ck = torch.load(f"ckpt/{run}_s1000.pt", map_location="cpu", weights_only=False)
    w = make_world(ck["world_cfg"])
    for st in [500, 1000, 2000, 4000, 8000, 12000]:
        f = f"results/{run}{'' if st == 12000 else f'_s{st}'}_items.csv"
        d = pd.read_csv(f); g = d[d.type == "gap"]
        for _, r in g.iterrows():
            s = np.array(eval(r.s)); t = np.array(eval(r.t)); dl = t - s
            sol = set(w.solving_set(s, t))
            cons = [c for c in w.new if all((v == 0) or (np.sign(v) == np.sign(dl[j])) for j, v in enumerate(w.cvec[c]))]
            pc = {c: r[f"pc_{c}"] for c in w.new}
            pn = sum(pc.values()); pcons = sum(pc[c] for c in cons); psol = sum(pc[c] for c in sol)
            out.append(dict(run=run, step=st, chance_all=len(sol) / len(w.new), chance_dir=len(sol) / len(cons),
                            share_all=psol / pn, share_dir=psol / pcons, cons_share=pcons / pn,
                            sol_in_cons=sol <= set(cons)))
o = pd.DataFrame(out)
print("solving always direction-consistent:", o.sol_in_cons.all())
t = o.groupby(["run", "step"])[["chance_all", "chance_dir", "share_all", "share_dir", "cons_share"]].mean().round(3)
print(t.to_string())
o.to_csv(f"results/recog_chance_items{'_' + '_'.join(RUNS) if len(sys.argv) > 1 else ''}.csv", index=False)
