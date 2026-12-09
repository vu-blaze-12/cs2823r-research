"""World-2 measurements for one checkpoint (conventions of experiments/synthetic/evaluate_macro.py).

  python evaluate2.py --ckpt ckpt/RW_s4000.pt [--matrix]

Per held-out item (base / comb / gap):
  - S_M(D|q) by sampling (N, T = 1), Clopper-Pearson CI, censored lower bound when 0/N;
  - KL(P_*||P_M | q) in bits: exact log P_* per trace, Monte-Carlo over n_kl traces drawn from P_*
    (P_*'s support is too large to enumerate here: up to ~10^5 orderings), teacher-forced log P_M;
  - P_M(first line is DEF of ...) by teacher forcing over all 2d x 2d ordered reaction pairs x 4 symbols:
    any DEF, known effect, new effect, solving (gap), P_*'s concepts (comb), zero-effect;
  - comb: P(D | P_*'s own known DEF forced) (canonical order, all symbols, N_strat each);
  - gap: exact stratified identity P(D|q) = sum_{solving DEF strings} P(DEF|q) P(D|q,DEF):
    P(DEF|q) teacher-forced, P(D|q,DEF) from N_strat forced samples per string (both orders, 4 symbols).
  - with --matrix (gap items): success with each of the 32 canonical DEFs (m0) forced, N_hint each.
"""
from __future__ import annotations

import argparse
import math
import os
import time

import numpy as np
import pandas as pd
import torch

from common2 import DEV, HERE, def_strings, forced, generate, load, max_new, seq_log2p, seq_log2p_pairs, surprisal_ci
from world2 import N_MACRO_SYM


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--N", type=int, default=512)
    ap.add_argument("--N_strat", type=int, default=64)
    ap.add_argument("--N_hint", type=int, default=64)
    ap.add_argument("--n_kl", type=int, default=128)
    ap.add_argument("--matrix", action="store_true")
    ap.add_argument("--max_items", type=int, default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--types", default=None, help="comma list of item types to evaluate (default: all)")
    ap.add_argument("--out_dir", default=None, help="results directory (default ./results)")
    args = ap.parse_args()
    tag = os.path.splitext(os.path.basename(args.ckpt))[0]
    torch.manual_seed(args.seed)
    rng = np.random.default_rng(args.seed)
    model, w, ck = load(args.ckpt if os.path.isabs(args.ckpt) else os.path.join(HERE, args.ckpt))
    types = set(args.types.split(",")) if args.types else None
    t0 = time.time()
    param_norm = float(torch.sqrt(sum((p.float() ** 2).sum() for p in model.parameters())).item())
    ds = def_strings(w)
    strings = [x for x, _, _ in ds]
    s_cid = np.array([c for _, c, _ in ds]); s_canon = np.array([k for _, _, k in ds])
    is_new = np.isin(s_cid, w.new); is_known = np.isin(s_cid, w.known)
    MN = max_new(w)
    rows, mat = [], []
    for typ, prs in w.test.items():
        if types is not None and typ not in types:
            continue
        for (s, t) in prs[:args.max_items]:
            q = w.query(s, t)
            dl = np.array(t) - np.array(s)
            G = generate(model, torch.tensor([q]).repeat(args.N, 1), MN)
            ok, cid, steps, status = w.verify(s, t, G)
            ns = int(ok.sum())
            # KL(P_* || P_M) by MC over P_* traces
            draws = [w.sample_pstar(s, t, rng, return_logp=True) for _ in range(args.n_kl)]
            lpm = seq_log2p_pairs(model, [q + tr for tr, _ in draws], len(q))
            lps = np.array([lp for _, lp in draws])
            kl = lps - lpm
            # DEF probabilities
            ld = seq_log2p(model, q, strings)
            pd_ = 2.0 ** ld
            sol = w.solving_set(s, t) if typ == "gap" else []
            pst = w.pstar_concepts(s, t)
            is_sol = np.isin(s_cid, sol); is_pst = np.isin(s_cid, pst)
            with torch.no_grad():
                lg = model(torch.tensor([q], device=DEV))[0, -1].float()
            top2 = torch.topk(lg, 2).values.cpu().numpy()
            row = dict(type=typ, s=str(tuple(s)), t=str(tuple(t)), L=int(np.abs(dl).sum()), N=args.N, succ=ns,
                       **surprisal_ci(ns, args.N),
                       KL_star_bits=float(kl.mean()), KL_star_se=float(kl.std() / math.sqrt(len(kl))),
                       CE_star_bits=float(-lpm.mean()), H_star_bits=float(-lps.mean()),
                       p_def_any=float(pd_.sum()), p_def_known=float(pd_[is_known].sum()),
                       p_def_new=float(pd_[is_new].sum()), p_def_zero=float(pd_[s_cid == -2].sum()),
                       p_def_solving=float(pd_[is_sol].sum()), p_def_pstar=float(pd_[is_pst].sum()),
                       p_def_noncanon_frac=float(pd_[~s_canon].sum() / max(pd_.sum(), 1e-300)),
                       frac_def_new_sampled=float(np.isin(cid, w.new).mean()),
                       frac_def_known_sampled=float(np.isin(cid, w.known).mean()),
                       n_solving=len(sol), n_new=len(w.new), n_pstar_concepts=len(pst),
                       st_over_budget=float(np.mean(status == 4)), st_invalid=float(np.mean(status == 3)),
                       st_malformed=float(np.mean(status == 2)), st_wrong_end=float(np.mean(status == 1)),
                       param_norm=param_norm, first_logit_gap_nats=float(top2[0] - top2[1]))
            # per-concept DEF mass (for selection analysis)
            for c in range(len(w.concepts)):
                row[f"pc_{c}"] = float(pd_[s_cid == c].sum())
            if typ == "gap" and ns:
                row["frac_succ_using_solving"] = float(np.isin(cid[ok], sol).mean())
            if typ == "comb":
                idx = [i for i in range(len(strings)) if is_pst[i] and s_canon[i]]
                sh, sth = forced(model, w, s, t, [strings[i] for i in idx], args.N_strat)
                row["p_D_given_pstar_def"] = float(sh.mean())
                row["forced_over_budget"] = float(np.mean(sth == 4))
            if typ == "gap" and sol:
                idx = [i for i in range(len(strings)) if is_sol[i]]
                sh, sth = forced(model, w, s, t, [strings[i] for i in idx], args.N_strat)
                ph = sh.mean(1)
                wts = pd_[idx]
                canon = s_canon[idx]
                p_strat = float((wts * ph).sum())
                n_tot = len(idx) * args.N_strat
                row.update(p_strat=p_strat, S_strat=-math.log2(p_strat) if p_strat > 0 else np.inf,
                           S_strat_lb_if_zero=float(-math.log2(wts.sum() * (1 - 0.05 ** (1 / n_tot)))),
                           p_D_given_solving_def=float(ph[canon].mean()),
                           p_D_given_solving_def_all=float(ph.mean()),
                           p_D_given_solving_def_weighted=float(p_strat / wts.sum()),
                           forced_over_budget=float(np.mean(sth[canon] == 4)),
                           forced_invalid=float(np.mean(sth[canon] == 3)),
                           forced_malformed=float(np.mean(sth[canon] == 2)),
                           forced_wrong_end=float(np.mean(sth[canon] == 1)))
            rows.append(row)
            if args.matrix and typ == "gap":
                cs = w.new + list(rng.choice(w.known, min(len(w.known), 2 * len(w.new)), replace=False))
                sh, _ = forced(model, w, s, t, [w.def_tokens(c, 0) for c in cs], args.N_hint)
                for c, sc in zip(cs, sh):
                    nh = int(sc.sum())
                    mat.append(dict(s=str(tuple(s)), t=str(tuple(t)), concept=c, known=c in w.known,
                                    solving=c in sol, S_def_bits=float(-math.log2(max(row[f"pc_{c}"], 1e-300))),
                                    succ_h=nh, N_hint=args.N_hint,
                                    **{f"{k}_h": v for k, v in surprisal_ci(nh, args.N_hint).items()}))
        sub = [r for r in rows if r["type"] == typ]
        print(f"{typ} done t={time.time() - t0:.0f}s meanS={np.mean([r['S'] for r in sub]):.2f} "
              f"P(D)={np.mean([r['succ'] / r['N'] for r in sub]):.3f}", flush=True)
    od = args.out_dir or os.path.join(HERE, "results"); os.makedirs(od, exist_ok=True)
    pd.DataFrame(rows).to_csv(os.path.join(od, f"{tag}_items.csv"), index=False)
    if mat:
        pd.DataFrame(mat).to_csv(os.path.join(od, f"{tag}_matrix.csv"), index=False)
    print("done", time.time() - t0, flush=True)


if __name__ == "__main__":
    main()
