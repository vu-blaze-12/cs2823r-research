"""E2 measurements in the macro world (see DESIGN.md) for one checkpoint.

  python evaluate_macro.py --ckpt ckpt/XM_s4000.pt [--matrix]

Per held-out item (types base / macro / gap): S_M(D|q) by sampling, exact KL(P_*||P_M) by enumerating
the corpus process's outputs, the model's probability of writing each concept definition, and (with
--matrix) the item x concept value matrix V[i, c] = S(D|q) - S(D|q, DEF c) for gap items.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
from collections import defaultdict

import numpy as np
import pandas as pd
import torch

from macro import N_MACRO_SYM
from measure import DEV, LN2, generate, load, surprisal_ci

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_NEW = 48


@torch.no_grad()
def seq_log2p(model, prefix, conts):
    """log2 P_M(cont | prefix) for many continuations (grouped by length)."""
    out = np.zeros(len(conts))
    groups = defaultdict(list)
    for i, c in enumerate(conts):
        groups[len(c)].append(i)
    for L, idx in groups.items():
        for s in range(0, len(idx), 4096):
            ii = idx[s:s + 4096]
            x = torch.tensor([prefix + conts[i] for i in ii], device=DEV)
            lp = torch.log_softmax(model(x)[:, :-1].float(), -1)
            tgt = x[:, 1:]
            tok = lp.gather(2, tgt[..., None])[..., 0][:, len(prefix) - 1:]
            out[ii] = tok.sum(1).cpu().numpy() / LN2
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--N", type=int, default=1024)
    ap.add_argument("--N_hint", type=int, default=256)
    ap.add_argument("--N_strat", type=int, default=128)
    ap.add_argument("--matrix", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max_items", type=int, default=None, help="debug: limit items per type")
    args = ap.parse_args()
    tag = os.path.splitext(os.path.basename(args.ckpt))[0]
    torch.manual_seed(args.seed)
    model, w, ck = load(os.path.join(HERE, args.ckpt))
    t0 = time.time()
    C = len(w.concepts)
    param_norm = float(torch.sqrt(sum((p.float() ** 2).sum() for p in model.parameters())).item())
    all_defs = [w.def_tokens(c, m) for c in range(C) for m in range(N_MACRO_SYM)]
    rows, mat = [], []
    for typ, prs in w.mtest.items():
        for (A, B) in prs[:args.max_items]:
            q = w.mquery(A, B)
            G = generate(model, torch.tensor([q]).repeat(args.N, 1), MAX_NEW)
            s, cid, steps, status = w.mverify(A, B, G)
            ns = int(s.sum())
            sol = w.solving_set(A, B) if typ == "gap" else []
            # exact KL(P_* || P_M) over P_*'s support (bits)
            sup = w.pstar_support(A, B)
            if sup:
                ps = np.array([p for p, _ in sup])
                lpm = seq_log2p(model, q, [t for _, t in sup])
                kl_bits = float(np.sum(ps * (np.log2(ps) - lpm)))
                ce_bits = float(-np.sum(ps * lpm))
            else:
                kl_bits = ce_bits = np.nan
            # probability of writing each concept's definition first (summed over macro symbols)
            ld = seq_log2p(model, q, all_defs).reshape(C, N_MACRO_SYM)
            p_def = (2.0 ** ld).sum(1)
            with torch.no_grad():
                lg = model(torch.tensor([q], device=DEV))[0, -1].float()
            top2 = torch.topk(lg, 2).values.cpu().numpy()
            row = dict(type=typ, A=A, B=B, d=int(w.dist[A, B]), N=args.N, succ=ns, **surprisal_ci(ns, args.N),
                       KL_star_bits=kl_bits, CE_star_bits=ce_bits,
                       gap_lemma_S_lb=(0.5 * math.log2(2 / (kl_bits * LN2))) if typ == "gap" and kl_bits > 0 else np.nan,
                       p_def_any=float(p_def.sum()), p_def_known=float(p_def[w.known].sum()),
                       p_def_new=float(p_def[w.new].sum()), p_def_solving=float(p_def[sol].sum()) if sol else 0.0,
                       frac_def_new_sampled=float(np.isin(cid, w.new).mean()),
                       frac_def_known_sampled=float(np.isin(cid, w.known).mean()),
                       n_solving=len(sol), st_over_budget=float(np.mean(status == 4)),
                       param_norm=param_norm, first_logit_gap_nats=float(top2[0] - top2[1]),
                       def_margin_bits=float(ld.max() - ld[sol].max()) if sol else np.nan,
                       st_invalid=float(np.mean(status == 3)))
            if typ == "gap" and ns:
                row["frac_succ_using_solving"] = float(np.isin(cid[s], sol).mean())
            if typ == "macro":
                # execution check: success when the corpus process's own (known) definition is forced
                cm = [(c, m) for c in w.pstar_concepts(A, B) for m in range(N_MACRO_SYM)]
                pre = torch.tensor([q + w.def_tokens(c, m) for c, m in cm]).repeat_interleave(args.N_strat, 0)
                Gh = generate(model, pre, MAX_NEW - 4)
                sh, *_ = w.mverify(A, B, np.concatenate([pre[:, 5:].numpy(), Gh], 1))
                row["p_D_given_pstar_def"] = float(sh.mean())
                row["p_def_pstar"] = float(sum(2.0 ** ld[c, m] for c, m in cm))
            if typ == "gap" and sol:
                # Stratified estimate over the prefix-free partition by the first DEF line:
                # gap items can only succeed after a DEF of a solving concept, so
                # P(D|q) = sum_{c in C_i, m} P(DEF m c | q) P(D | q, DEF m c)   (exact identity).
                # P(DEF m c|q) by teacher forcing (exact), P(D|q,DEF m c) by forced-prefix sampling.
                cm = [(c, m) for c in sol for m in range(N_MACRO_SYM)]
                pre = torch.tensor([q + w.def_tokens(c, m) for c, m in cm]).repeat_interleave(args.N_strat, 0)
                Gh = generate(model, pre, MAX_NEW - 4)
                sh, *_ = w.mverify(A, B, np.concatenate([pre[:, 5:].numpy(), Gh], 1))
                ph = sh.reshape(len(cm), args.N_strat).mean(1)
                wts = np.array([2.0 ** ld[c, m] for c, m in cm])
                p_strat = float((wts * ph).sum())
                row.update(p_strat=p_strat, S_strat=-math.log2(p_strat) if p_strat > 0 else np.inf,
                           p_D_given_solving_def=float(ph.mean()),
                           S_strat_lb_if_zero=float(-math.log2(wts.sum() * (1 - 0.05 ** (1 / (len(cm) * args.N_strat))))))
            rows.append(row)
            # ---------------- item x concept value matrix (gap items), all C_new + C_known defs
            if args.matrix and typ == "gap":
                cs = w.new + w.known
                pre = torch.tensor([q + w.def_tokens(c, 0) for c in cs]).repeat_interleave(args.N_hint, 0)
                Gh = generate(model, pre, MAX_NEW - 4)
                Th = np.concatenate([pre[:, 5:].numpy(), Gh], 1)
                sh, *_ = w.mverify(A, B, Th)
                sh = sh.reshape(len(cs), args.N_hint)
                for c, sc in zip(cs, sh):
                    nh = int(sc.sum())
                    mat.append(dict(A=A, B=B, concept=c, known=c in w.known, solving=c in sol,
                                    S_def_bits=float(-math.log2(max(p_def[c], 1e-300))),
                                    succ_h=nh, N_hint=args.N_hint,
                                    **{f"{k}_h": v for k, v in surprisal_ci(nh, args.N_hint).items()}))
        print(f"{typ} done t={time.time() - t0:.0f}s meanS={np.mean([r['S'] for r in rows if r['type'] == typ]):.2f}",
              flush=True)
    od = os.path.join(HERE, "results")
    pd.DataFrame(rows).to_csv(os.path.join(od, f"{tag}_macro_items.csv"), index=False)
    if mat:
        pd.DataFrame(mat).to_csv(os.path.join(od, f"{tag}_macro_matrix.csv"), index=False)
    print("done", time.time() - t0)


if __name__ == "__main__":
    main()
