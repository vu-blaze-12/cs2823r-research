"""Cor 13.1(c): truncation sampling turns the horizon into a wall.

  python trunc_eval.py --ckpts RW2_s500 RW2_s1000 ... [--max_items 40]

For each checkpoint and gap item, teacher-force every solving DEF string and ask whether each of its tokens
survives the decoder's truncation (top-p in {0.9, 0.95, 0.99}; min-p in {0.02, 0.05, 0.1}).  A gap item is
*reachable* under a decoder iff at least one solving DEF string survives entirely (necessary for discovery:
gap items cannot be solved without a new-class DEF).  Comb items: the same check for P_*'s own DEF strings
(control: imitation-relevant moves should stay reachable).
Writes results/trunc_<run>.csv (one row per ckpt x item x decoder).
"""
from __future__ import annotations

import argparse
import os

import numpy as np
import pandas as pd
import torch

from common2 import DEV, HERE, def_strings, load

TOPP = [0.9, 0.95, 0.99]
MINP = [0.02, 0.05, 0.1]


@torch.no_grad()
def survive(model, q, conts, bs=1024):
    """For each continuation: dict decoder -> bool (every token kept)."""
    out = []
    for s in range(0, len(conts), bs):
        cc = conts[s:s + bs]
        L = len(cc[0]); assert all(len(c) == L for c in cc)
        x = torch.tensor([q + c for c in cc], device=DEV)
        p = torch.softmax(model(x)[:, len(q) - 1:-1].float(), -1)          # (n, L, V): next-token dists
        tok = x[:, len(q):]
        pt = p.gather(2, tok[..., None])[..., 0]                            # prob of the forced token
        mass_above = (p * (p > pt[..., None])).sum(-1)                      # mass strictly more likely
        ratio = pt / p.max(-1).values
        r = {}
        for tp in TOPP:   # nucleus keeps the smallest prefix with mass >= tp: token kept iff mass_above < tp
            r[f"topp{tp}"] = (mass_above < tp).all(1).cpu().numpy()
        for mp in MINP:
            r[f"minp{mp}"] = (ratio >= mp).all(1).cpu().numpy()
        out.append(r)
    return {k: np.concatenate([o[k] for o in out]) for k in out[0]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpts", nargs="+", required=True)
    ap.add_argument("--max_items", type=int, default=40)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    rows = []
    for ck in a.ckpts:
        model, w, ckd = load(os.path.join(HERE, "ckpt", ck + ".pt"))
        ds = def_strings(w)
        strings = [x for x, _, _ in ds]
        s_cid = np.array([c for _, c, _ in ds])
        for typ in ["comb", "gap"]:
            for (s, t) in w.test[typ][:a.max_items]:
                q = w.query(s, t)
                target = w.solving_set(s, t) if typ == "gap" else w.pstar_concepts(s, t)
                idx = [i for i in range(len(strings)) if s_cid[i] in target]
                if not idx:
                    continue
                by_len = {}
                for i in idx:
                    by_len.setdefault(len(strings[i]), []).append(i)
                reach = {}
                for L, ii in by_len.items():
                    r = survive(model, q, [strings[i] for i in ii])
                    for k, v in r.items():
                        reach[k] = reach.get(k, False) or bool(v.any())
                rows.append(dict(ckpt=ck, step=int(ckd.get("step", -1)), type=typ, s=str(tuple(s)), t=str(tuple(t)),
                                 n_strings=len(idx), **reach))
        df = pd.DataFrame([r for r in rows if r["ckpt"] == ck])
        print(ck, df.groupby("type")[[c for c in df.columns if c.startswith(("topp", "minp"))]].mean().round(3)
              .to_string(), flush=True)
    run = a.out or a.ckpts[0].split("_s")[0]
    pd.DataFrame(rows).to_csv(os.path.join(HERE, "results", f"trunc_{run}.csv"), index=False)


if __name__ == "__main__":
    main()
