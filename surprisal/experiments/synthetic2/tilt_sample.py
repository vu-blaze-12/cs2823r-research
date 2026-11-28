"""Empirical check of novelty_tilt.py's closed form: actually sample from the tilted decoder D_beta.

D_beta(x) ∝ P(x) * (1 + (2^beta - 1) * [x's first line is a new-class DEF]), sampled exactly as a mixture:
  with prob  2^beta p_new / Z : first line ~ P(DEF string | new class), then continue by ordinary sampling;
  otherwise                   : ordinary sample, rejected (resampled) if its first line is a new-class DEF.
Compares observed successes with the closed form's prediction on the same items.

  SYN_DEVICE=cpu python tilt_sample.py --ckpt RW2 --beta 8 --N 1024
"""
from __future__ import annotations

import argparse
import os

import numpy as np
import pandas as pd
import torch

from common2 import HERE, def_strings, generate, load, max_new, seq_log2p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--beta", type=float, required=True)
    ap.add_argument("--N", type=int, default=1024)
    ap.add_argument("--max_items", type=int, default=40)
    ap.add_argument("--types", nargs="+", default=["gap", "comb", "base"])
    a = ap.parse_args()
    torch.manual_seed(0); rng = np.random.default_rng(0)
    model, w, _ = load(os.path.join(HERE, "ckpt", a.ckpt + ".pt"))
    ds = def_strings(w)
    strings = [x for x, _, _ in ds]; s_cid = np.array([c for _, c, _ in ds])
    new_idx = np.nonzero(np.isin(s_cid, w.new))[0]
    MN = max_new(w); B = 2.0 ** a.beta
    rows = []
    for typ in a.types:
        for (s, t) in w.test[typ][:a.max_items]:
            q = w.query(s, t)
            pd_ = 2.0 ** seq_log2p(model, q, [strings[i] for i in new_idx])
            p_new = float(pd_.sum()); Z = 1 - p_new + B * p_new
            n_new = rng.binomial(a.N, B * p_new / Z)
            succ = 0
            if n_new:   # forced new-class DEF lines, drawn in proportion to the model's own mass
                pick = rng.choice(new_idx, n_new, p=pd_ / p_new)
                by = {}
                for i in pick:
                    by.setdefault(len(strings[i]), []).append(i)
                for L, ii in by.items():
                    pre = torch.tensor([q + strings[i] for i in ii])
                    G = generate(model, pre, MN - L)
                    ok, *_ = w.verify(s, t, np.concatenate([pre[:, len(q):].numpy(), G], 1))
                    succ += int(ok.sum())
            need, ok_rest = a.N - n_new, 0
            while need > 0:   # ordinary samples, rejecting new-class first lines
                G = generate(model, torch.tensor([q]).repeat(need, 1), MN)
                ok, cid, _, _ = w.verify(s, t, G)
                keep = ~np.isin(cid, w.new)
                ok_rest += int(ok[keep].sum()); need -= int(keep.sum())
            succ += ok_rest
            rows.append(dict(type=typ, s=str(tuple(s)), t=str(tuple(t)), N=a.N, succ=succ, n_new=int(n_new),
                             p_new=p_new, Z=Z))
            print(f"  {typ} {tuple(s)}->{tuple(t)} succ={succ} n_new={n_new} p_new={p_new:.2e}", flush=True)
        sub = [r for r in rows if r["type"] == typ]
        print(f"{typ}: total successes {sum(r['succ'] for r in sub)} / {a.N * len(sub)}", flush=True)
    o = pd.DataFrame(rows)
    # closed-form prediction on the same items
    d = pd.read_csv(os.path.join(HERE, "results", f"{a.ckpt}_items.csv"))
    for typ in a.types:
        dd = d[d.type == typ].head(a.max_items); oo = o[o.type == typ]
        Zc = 1 - dd.p_def_new + B * dd.p_def_new
        if typ == "gap":
            pred = (np.minimum(B * dd.p_strat.clip(lower=0) / Zc, 1)).sum() * a.N
        else:
            pred = (dd.succ / dd.N / Zc).sum() * a.N
        print(f"{typ}: observed {oo.succ.sum()}  closed-form predicted {pred:.1f}"
              f"  items with >=1 success {int((oo.succ > 0).sum())}/{len(oo)}", flush=True)
    o.to_csv(os.path.join(HERE, "results", f"tilt_sample_{a.ckpt}_b{a.beta}.csv"), index=False)


if __name__ == "__main__":
    main()
