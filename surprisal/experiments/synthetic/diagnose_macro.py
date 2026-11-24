"""E2 acceptance test: can the model USE a definition (forced as a reasoning prefix) for a never-used concept
as well as for a corpus concept, and do placebo definitions not help?   python diagnose_macro.py ckpt/XM2_s4000.pt

Reports, on 30 macro and 30 gap items (32 samples per forced prefix):
  macro: P(D | corpus-process DEF forced), share of unforced samples whose DEF is a working concept, P(D) unforced
  gap:   P(D | solving new DEF forced), P(D | placebo new DEF forced), P(D | known DEF forced), and the verifier
         status mix with the solving DEF forced.
"""
import sys

import numpy as np
import torch

from measure import generate, load

STATUS = ["ok", "wrong_end", "malformed", "invalid_edge", "over_budget"]


def forced(model, w, A, B, cs, n=32):
    if not cs:
        return np.nan, np.zeros(5)
    q = w.mquery(A, B)
    pre = torch.tensor([q + w.def_tokens(c, 0) for c in cs]).repeat_interleave(n, 0)
    G = generate(model, pre, 44)
    s, _, _, st = w.mverify(A, B, np.concatenate([pre[:, 5:].numpy(), G], 1))
    return s.mean(), np.bincount(st, minlength=5) / len(st)


def main(path, n_items=30, seed=0):
    torch.manual_seed(seed)
    model, w, ck = load(path)
    rng = np.random.default_rng(seed)
    print(f"{path}  step {ck['step']}")
    r = []
    for A, B in w.mtest["macro"][:n_items]:
        p, _ = forced(model, w, A, B, w.pstar_concepts(A, B))
        G = generate(model, torch.tensor([w.mquery(A, B)]).repeat(64, 1), 48)
        s, cid, _, _ = w.mverify(A, B, G)
        works = [c >= 0 and 0 <= w.cdist[c, A, B] <= w.mcfg.K for c in cid]
        r.append((p, np.mean(works), s.mean()))
    r = np.array(r)
    print("macro: P(D|corpus DEF forced)=%.2f  P(sampled DEF works)=%.2f  P(D) unforced=%.3f" % tuple(r.mean(0)))
    g = []
    for A, B in w.mtest["gap"][:n_items]:
        sol = w.solving_set(A, B)
        placebo = [c for c in w.new if c not in sol]
        p_sol, st = forced(model, w, A, B, sol)
        p_pla, _ = forced(model, w, A, B, list(rng.choice(placebo, min(3, len(placebo)), replace=False)))
        p_kno, _ = forced(model, w, A, B, list(rng.choice(w.known, 3, replace=False)))
        g.append((p_sol, p_pla, p_kno, *st))
    g = np.array(g)
    m = g.mean(0)
    print("gap:   P(D|solving new DEF)=%.2f  P(D|placebo new DEF)=%.3f  P(D|known DEF)=%.3f" % tuple(m[:3]))
    print("       status with solving DEF forced:", dict(zip(STATUS, np.round(m[3:], 2))))


if __name__ == "__main__":
    main(sys.argv[1])
