"""Propose-early / execute-late hybrid as an actual sampling procedure (gap items of evaluate2.py).

  python hybrid_sample.py --run RW2 [--N 1024] [--early 500]

Per gap item (w.test["gap"][:40], as evaluate2.py --max_items 40), N samples at T = 1, budget max_new(w),
exact verifier w.verify:
  (i)   late   : the final (step-12k) checkpoint alone;
  (iii) early  : the step-500 checkpoint alone;
  (ii)  hybrid : the step-500 samples of (iii) are cut after their DEF line (DEF m o o [o] SEP; first SEP),
                 or after their first line (op + d mixture tokens) if they do not start with DEF, and the
                 12k checkpoint continues each prefix to the end (remaining budget max_new - prefix length).
(ii) reuses (iii)'s draws as prefixes, so the two are coupled per sample; each is still an exact sample
of its own procedure.
Output: results/hybrid_<run>_items.csv.
"""
from __future__ import annotations

import argparse
import os
import time
from collections import defaultdict

import numpy as np
import pandas as pd
import torch

from common2 import HERE, generate, load, max_new
from world2b import EOS, SEP


def cut_points(w, G):
    """Length of the early-model prefix kept for each row of G (tokens after the query)."""
    d = w.cfg.d
    out = np.zeros(len(G), np.int64)
    for i, row in enumerate(G):
        row = list(row)
        if row[0] == w.DEF:
            j = row.index(SEP) + 1 if SEP in row else len(row)
        else:
            j = min(1 + d, len(row))
        if EOS in row[:j]:
            j = row.index(EOS) + 1
        out[i] = j
    return out


def continue_from(model, w, q, G, L, budget):
    """Keep G[i, :L[i]] and let `model` continue each row; returns (n, budget) token rows."""
    out = np.zeros((len(G), budget), np.int64)
    groups = defaultdict(list)
    for i, l in enumerate(L):
        groups[int(l)].append(i)
    for l, idx in groups.items():
        idx = np.array(idx)
        pre = G[idx, :l]
        if l >= budget or np.all(pre[:, -1] == EOS):   # already finished (rows past EOS are ignored by verify)
            out[idx, :l] = pre
            continue
        x = torch.tensor(np.concatenate([np.tile(q, (len(idx), 1)), pre], 1))
        C = generate(model, x, budget - l)
        out[idx, :l] = pre
        out[idx, l:] = C
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="RW2")
    ap.add_argument("--early", type=int, default=500)
    ap.add_argument("--N", type=int, default=1024)
    ap.add_argument("--max_items", type=int, default=40)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    torch.manual_seed(args.seed)
    m_late, w, _ = load(os.path.join(HERE, "ckpt", f"{args.run}.pt"))
    m_early, w2, _ = load(os.path.join(HERE, "ckpt", f"{args.run}_s{args.early}.pt"))
    assert w.test["gap"] == w2.test["gap"]
    MN = max_new(w)
    rows, t0 = [], time.time()
    for k, (s, t) in enumerate(w.test["gap"][:args.max_items]):
        q = w.query(s, t)
        sol = w.solving_set(s, t)
        Q = torch.tensor([q]).repeat(args.N, 1)
        G_late = generate(m_late, Q, MN)
        ok_l, cid_l, _, st_l = w.verify(s, t, G_late)
        G_early = generate(m_early, Q, MN)
        ok_e, cid_e, _, st_e = w.verify(s, t, G_early)
        L = cut_points(w, G_early)
        G_h = continue_from(m_late, w, np.array(q), G_early, L, MN)
        ok_h, cid_h, _, st_h = w.verify(s, t, G_h)
        sol_h = np.isin(cid_h, sol)
        rows.append(dict(item=k, s=str(tuple(s)), t=str(tuple(t)), N=args.N, n_solving=len(sol),
                         succ_late=int(ok_l.sum()), succ_early=int(ok_e.sum()), succ_hyb=int(ok_h.sum()),
                         hyb_def_rate=float((G_early[:, 0] == w.DEF).mean()),
                         hyb_solving_def=int(sol_h.sum()),
                         hyb_succ_given_solving=int((ok_h & sol_h).sum()),
                         hyb_succ_nonsolving=int((ok_h & ~sol_h).sum()),
                         early_solving_def=int(np.isin(cid_e, sol).sum()),
                         late_solving_def=int(np.isin(cid_l, sol).sum()),
                         hyb_over_budget=float(np.mean(st_h == 4)), hyb_malformed=float(np.mean(st_h == 2)),
                         hyb_invalid=float(np.mean(st_h == 3)), hyb_wrong_end=float(np.mean(st_h == 1))))
        r = rows[-1]
        print(f"[{k}] late {r['succ_late']} early {r['succ_early']} hyb {r['succ_hyb']} "
              f"(solving DEF {r['hyb_solving_def']}, succ|solving {r['hyb_succ_given_solving']}) "
              f"t={time.time() - t0:.0f}s", flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(HERE, "results", f"hybrid_{args.run}_items.csv"), index=False)
    print("done", time.time() - t0, flush=True)


if __name__ == "__main__":
    main()
