"""Class-level measures for one v2debut checkpoint (run spec new-experiment.pdf, "Measures").

For every item of every type (first --max_items of each; default 40) the exact probability of every
first-line DEF string (all 2..3-reaction orders x 4 macro symbols, as evaluate2.py) is computed by
teacher forcing, and summed per concept (pc_<c>) and per class:
    mass_X = P(first line defines a concept in X | q),   X in C, D1..D4, U, H;   B_X = -log2 mass_X.
For gap types, the solving concepts of the item's own class give the recognition share
    rec = sum_{c in sol} pc_c / mass_X   against chance |sol| / |X|.
With --gate (used at the final checkpoint): success with each canonical solving DEF of the item's
class forced (4 macro symbols x N_gate samples) for every gap type, and with P_*'s canonical C DEF
forced on comb items; gate = forced gap success / forced comb success.

  python eval_inv.py --ckpt CKPT --out results/NAME_sSTEP_classes.csv [--gate]
"""
from __future__ import annotations

import argparse
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "synthetic2"))
from common2 import def_strings, forced, load, seq_log2p  # noqa: E402
from world2d import N_MACRO_SYM  # noqa: E402

CLASSES = ["C", "D1", "D2", "D3", "D4", "U", "H"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max_items", type=int, default=40)
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--N_gate", type=int, default=32)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    import torch
    torch.manual_seed(args.seed)
    model, w, ck = load(args.ckpt)
    t0 = time.time()
    ds = def_strings(w)
    strings = [x for x, _, _ in ds]
    s_cid = np.array([c for _, c, _ in ds]); s_canon = np.array([k for _, _, k in ds])
    nC = len(w.concepts)
    onehot = np.zeros((len(strings), nC))
    ok = s_cid >= 0
    onehot[np.nonzero(ok)[0], s_cid[ok]] = 1.0
    members = {X: w.class_members(X) for X in CLASSES}
    rows = []
    for typ, prs in w.test.items():
        for i, (s, t) in enumerate(prs[:args.max_items]):
            q = w.query(s, t)
            pd_ = 2.0 ** seq_log2p(model, q, strings)
            pc = pd_ @ onehot
            row = dict(type=typ, item=i, s=str(tuple(s)), t=str(tuple(t)), step=ck["step"],
                       p_def_any=float(pd_.sum()), p_def_zero=float(pd_[s_cid == -2].sum()))
            for X in CLASSES:
                row[f"mass_{X}"] = float(pc[members[X]].sum())
            X = w.type_class(typ)
            if X:
                sol = w.solving_set_class(s, t, X)
                row.update(cls=X, n_solving=len(sol), class_size=len(members[X]),
                           sol_mass=float(pc[sol].sum()),
                           rec=float(pc[sol].sum() / max(row[f"mass_{X}"], 1e-300)),
                           rec_chance=len(sol) / len(members[X]))
                if args.gate and sol:
                    defs = [w.def_tokens(c, m) for c in sol for m in range(N_MACRO_SYM)]
                    sh, st = forced(model, w, s, t, defs, args.N_gate)
                    row.update(gate_succ=float(sh.mean()), gate_over_budget=float(np.mean(st == 4)))
            if args.gate and typ == "comb":
                pst = w.pstar_concepts(s, t)
                defs = [w.def_tokens(c, m) for c in pst for m in range(N_MACRO_SYM)]
                sh, st = forced(model, w, s, t, defs, args.N_gate)
                row.update(gate_succ=float(sh.mean()), gate_over_budget=float(np.mean(st == 4)))
            for c in range(nC):
                row[f"pc_{c}"] = float(pc[c])
            rows.append(row)
        print(f"{typ} done t={time.time() - t0:.0f}s", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    pd.DataFrame(rows).to_csv(args.out, index=False)
    print("done", round(time.time() - t0, 1), flush=True)


if __name__ == "__main__":
    main()
