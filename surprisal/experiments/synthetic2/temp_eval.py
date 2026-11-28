"""Is suppression undone by sampling temperature?  (reviewer control)

  python temp_eval.py --ckpt ckpt/RW2.pt --temps 1 1.5 2 3 [--max_items 40]

For one checkpoint and each temperature T (token-level softmax(logits / T)):
  - gap items: exact stratified identity under the tempered sampler,
        p_T(D|q) = sum_{solving DEF strings} P_T(DEF|q) * P_T(D | q, DEF),
    P_T(DEF|q) by tempered teacher forcing, P_T(D|q,DEF) from N_strat tempered forced samples;
    also P_T(any new-class DEF | q) and the selection share P_T(solving | new).
  - all item types: direct success rate from N tempered samples (the imitation cost of raising T).
Writes results/temp_<tag>.csv (one row per item x T).
"""
from __future__ import annotations

import argparse
import math
import os
import time
from collections import defaultdict

import numpy as np
import pandas as pd
import torch

from common2 import DEV, HERE, LN2, def_strings, generate, load, max_new


@torch.no_grad()
def seq_log2p_T(model, prefix, conts, T, bs=2048):
    out = np.zeros(len(conts))
    groups = defaultdict(list)
    for i, c in enumerate(conts):
        groups[len(c)].append(i)
    for L, idx in groups.items():
        for s in range(0, len(idx), bs):
            ii = idx[s:s + bs]
            x = torch.tensor([prefix + conts[i] for i in ii], device=DEV)
            lp = torch.log_softmax(model(x)[:, :-1].float() / T, -1)
            tok = lp.gather(2, x[:, 1:, None])[..., 0][:, len(prefix) - 1:]
            out[ii] = tok.sum(1).cpu().numpy() / LN2
    return out


def forced_T(model, w, s, t, defs, n, T, rows_max=4096):
    q = w.query(s, t)
    succ = np.zeros((len(defs), n), bool)
    groups = defaultdict(list)
    for i, dt in enumerate(defs):
        groups[len(dt)].append(i)
    chunk = max(1, rows_max // n)
    for L, idx_all in groups.items():
        for c0 in range(0, len(idx_all), chunk):
            idx = idx_all[c0:c0 + chunk]
            pre = torch.tensor([q + defs[i] for i in idx]).repeat_interleave(n, 0)
            G = generate(model, pre, max_new(w) - L, temp=T)
            ok, _, _, _ = w.verify(s, t, np.concatenate([pre[:, len(q):].numpy(), G], 1))
            succ[idx] = ok.reshape(len(idx), n)
    return succ


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--temps", type=float, nargs="+", default=[1.0, 1.5, 2.0, 3.0])
    ap.add_argument("--N", type=int, default=256)
    ap.add_argument("--N_strat", type=int, default=32)
    ap.add_argument("--max_items", type=int, default=40)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    torch.manual_seed(a.seed)
    tag = os.path.splitext(os.path.basename(a.ckpt))[0]
    model, w, _ = load(os.path.join(HERE, a.ckpt))
    ds = def_strings(w)
    strings = [x for x, _, _ in ds]
    s_cid = np.array([c for _, c, _ in ds])
    is_new = np.isin(s_cid, w.new)
    MN = max_new(w)
    rows, t0 = [], time.time()
    for T in a.temps:
        for typ, prs in w.test.items():
            for (s, t) in prs[:a.max_items]:
                q = w.query(s, t)
                G = generate(model, torch.tensor([q]).repeat(a.N, 1), MN, temp=T)
                ok, cid, _, _ = w.verify(s, t, G)
                r = dict(ckpt=tag, T=T, type=typ, s=str(tuple(s)), t=str(tuple(t)), N=a.N, succ=int(ok.sum()),
                         frac_new_sampled=float(np.isin(cid, w.new).mean()))
                if typ == "gap":
                    pd_ = 2.0 ** seq_log2p_T(model, q, strings, T)
                    sol = w.solving_set(s, t)
                    is_sol = np.isin(s_cid, sol)
                    idx = list(np.nonzero(is_sol)[0])
                    ph = forced_T(model, w, s, t, [strings[i] for i in idx], a.N_strat, T).mean(1)
                    p_strat = float((pd_[idx] * ph).sum())
                    n_tot = len(idx) * a.N_strat
                    r.update(p_def_new=float(pd_[is_new].sum()), p_def_solving=float(pd_[is_sol].sum()),
                             p_def_any=float(pd_.sum()),
                             p_D_given_solving_w=float(p_strat / max(pd_[idx].sum(), 1e-300)),
                             p_strat=p_strat,
                             p_strat_lb_if_zero=float(pd_[idx].sum() * (1 - 0.05 ** (1 / n_tot))))
                rows.append(r)
            sub = [r for r in rows if r["T"] == T and r["type"] == typ]
            msg = f"T={T} {typ} t={time.time() - t0:.0f}s P(D)={np.mean([r['succ'] / r['N'] for r in sub]):.3f}"
            if typ == "gap":
                msg += f" mean log2 p_strat={np.mean([math.log2(max(r['p_strat'], 1e-30)) for r in sub]):.2f}"
            print(msg, flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(HERE, "results", f"temp_{tag}.csv"), index=False)
    print("done", time.time() - t0, flush=True)


if __name__ == "__main__":
    main()
