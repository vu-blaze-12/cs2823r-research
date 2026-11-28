"""Light, teacher-forced-only evaluation along a run (for the constant-LR weight-decay runs, Prop 14(e)).
Per checkpoint, over 40 gap queries: any-new bits = -log2 P(first line is a new-class DEF), solving-share recognition,
within-direction-filter share; over 40 comb queries: -log2 P(P_*'s canonical DEF lines).  CPU is fine.

  SYN_DEVICE=cpu python wd_eval.py RW2c_wd0.1 [RW2c_wd0 ...]      -> results/wd_<run>.csv
"""
import glob
import os
import re
import sys

import numpy as np
import pandas as pd

from common2 import HERE, def_strings, load, seq_log2p


def ckpts(run):
    fs = glob.glob(os.path.join(HERE, "ckpt", f"{run}_s*.pt"))
    out = sorted((int(re.search(r"_s(\d+)\.pt$", f).group(1)), f) for f in fs if re.search(r"_s(\d+)\.pt$", f))
    if os.path.exists(os.path.join(HERE, "ckpt", f"{run}.pt")):
        import torch
        st = torch.load(os.path.join(HERE, "ckpt", f"{run}.pt"), map_location="cpu", weights_only=False)["step"]
        out.append((int(st), os.path.join(HERE, "ckpt", f"{run}.pt")))
    return out


WINDOW = {"RW2c_wd0.1": [12000, 16000, 24000, 32000, 40000, 48000], "RW2c_wd0": [8000, 12000, 16000, 24000],
          "RW2c_wd0.03": [8000, 12000, 16000, 24000]}   # pre-registered test windows (WD_PREREG.md)


def main():
    for run in sys.argv[1:]:
        outp = os.path.join(HERE, "results", f"wd_{run}.csv")
        done = pd.read_csv(outp) if os.path.exists(outp) else pd.DataFrame(columns=["step"])
        rows = done.to_dict("records")
        for step, f in ckpts(run):
            if step in set(done.step) and os.path.exists(os.path.join(HERE, "results", f"wd_items_{run}_s{step}.csv")):
                continue
            if WINDOW and step not in WINDOW.get(run, []):
                continue
            rows = [r for r in rows if r["step"] != step]
            model, w, _ = load(f)
            ds = def_strings(w); strings = [x for x, _, _ in ds]
            cid = np.array([c for _, c, _ in ds]); canon = np.array([k for _, _, k in ds])
            an, rec, recd, cb = [], [], [], []
            for (s, t) in w.test["gap"][:40]:
                p = 2.0 ** seq_log2p(model, w.query(s, t), strings)
                sol = w.solving_set(s, t); dl = np.array(t) - np.array(s)
                cons = [c for c in w.new if all(v == 0 or np.sign(v) == np.sign(dl[j]) for j, v in enumerate(w.cvec[c]))]
                pn = p[np.isin(cid, w.new)].sum(); ps = p[np.isin(cid, sol)].sum(); pc = p[np.isin(cid, cons)].sum()
                an.append(-np.log2(pn)); rec.append(ps / pn); recd.append(ps / pc)
            for (s, t) in w.test["comb"][:40]:
                p = 2.0 ** seq_log2p(model, w.query(s, t), strings)
                cb.append(-np.log2(p[np.isin(cid, w.pstar_concepts(s, t)) & canon].sum()))
            pd.DataFrame(dict(run=run, step=step, item=np.arange(len(an)), anynew_bits=an, rec_within=recd)).to_csv(
                os.path.join(HERE, "results", f"wd_items_{run}_s{step}.csv"), index=False)
            r = dict(step=step, anynew_bits=np.mean(an), anynew_bits_se=np.std(an) / np.sqrt(len(an)),
                     rec_share=np.mean(rec), rec_within=np.mean(recd), comb_def_bits=np.mean(cb))
            rows.append(r); print(run, {k: round(v, 3) for k, v in r.items()}, flush=True)
            pd.DataFrame(rows).sort_values("step").to_csv(outp, index=False)


if __name__ == "__main__":
    main()
