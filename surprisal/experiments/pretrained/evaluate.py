"""E2 measurements for one Qwen2.5-0.5B checkpoint on the text-rendered XM3 world, following
experiments/synthetic/evaluate_macro.py (same items, same P_*, same verifier, same estimators).

  python evaluate.py --step 0      # base model, few-shot prompt (no fine-tuning)
  python evaluate.py --step 500    # ckpt/Q05_s500.pt, zero-shot (query only), as for the synthetic models

Per item (30 base / 30 macro / 30 gap, the first 30 of each type, identical to the synthetic runs):
  * S by sampling (N unhinted samples, exact verifier)
  * exact KL(P_*||P_M | q) over P_*'s support, by teacher forcing
  * P_M(DEF line of concept c, symbol m | q) for all 144 DEF lines, by teacher forcing
  * gap: P(D | solving DEF forced), N_strat samples per (c, m); P(D | placebo new DEF), 3 concepts x N_plac
  * macro: P(D | P_*'s own DEF forced), N_macro_forced per (c, m)
Output: results/{tag}_items.csv (resumable at the item level via results/{tag}_items.jsonl).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time

import numpy as np
import pandas as pd
import torch
from scipy.stats import beta

from lm import Sampler, load_model, load_tok, seq_log2p
from textworld import N_MACRO_SYM, TextWorld

HERE = os.path.dirname(os.path.abspath(__file__))


def surprisal_ci(k, n, alpha=0.05):  # copied from experiments/synthetic/measure.py
    lo = beta.ppf(alpha / 2, k, n - k + 1) if k > 0 else 0.0
    hi = beta.ppf(1 - alpha / 2, k + 1, n - k) if k < n else 1.0
    if k == 0:
        p_up = 1 - alpha ** (1 / n)
        return dict(S=-math.log2(p_up), S_lo=-math.log2(p_up), S_hi=math.inf, censored=True)
    return dict(S=-math.log2(k / n), S_lo=-math.log2(hi), S_hi=-math.log2(lo) if lo > 0 else math.inf, censored=False)


def load_ckpt(name, step):
    m32 = load_model(dtype=torch.float32)
    if step > 0:
        sd = torch.load(os.path.join(HERE, "ckpt", f"{name}_s{step}.pt"), map_location="cpu")
        m32.load_state_dict({k: v.float() for k, v in sd.items()}, strict=False)
    m16 = load_model(dtype=torch.bfloat16)
    m16.load_state_dict({k: v.to(torch.bfloat16) for k, v in m32.state_dict().items()})
    return m32.eval(), m16.eval()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="Q05")
    ap.add_argument("--step", type=int, required=True)
    ap.add_argument("--fewshot", type=int, default=None, help="default: on for step 0, off otherwise")
    ap.add_argument("--n_items", type=int, default=30)
    ap.add_argument("--N", type=int, default=256)
    ap.add_argument("--N_gap", type=int, default=128)
    ap.add_argument("--N_strat", type=int, default=32, help="samples per (solving concept, symbol)")
    ap.add_argument("--N_plac", type=int, default=64)
    ap.add_argument("--N_macro_forced", type=int, default=16)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    fewshot = (args.step == 0) if args.fewshot is None else bool(args.fewshot)
    tag = f"{args.name}_s{args.step}" + ("_fs" if fewshot else "")
    torch.manual_seed(args.seed); rng = np.random.default_rng(args.seed)
    tok = load_tok(); tw = TextWorld(tok); w = tw.w
    m32, m16 = load_ckpt(args.name, args.step)
    S = Sampler(m16, tok)
    fs = tw.fewshot_prompt() if fewshot else ""
    C = len(w.concepts)
    defs = [tok.encode(tw.def_line(c, m)) for c in range(C) for m in range(N_MACRO_SYM)]
    jl = os.path.join(HERE, "results", f"{tag}_items.jsonl")
    done = set()
    if os.path.exists(jl):
        done = {(r["type"], r["A"], r["B"]) for r in map(json.loads, open(jl))}
    out = open(jl, "a")
    t0 = time.time()
    for typ in ["gap", "macro", "base"]:
        for (A, B) in w.mtest[typ][:args.n_items]:
            if (typ, A, B) in done:
                continue
            rng_item = np.random.default_rng([args.seed, A, B])
            pre = tok.encode(fs + tw.query(A, B))
            N = args.N_gap if typ == "gap" else args.N
            tx = S.sample(pre, N)
            s, cid, steps, status = tw.verify_texts(A, B, tx)
            ns = int(s.sum())
            sol = w.solving_set(A, B) if typ == "gap" else []
            sup = w.pstar_support(A, B)
            ps = np.array([p for p, _ in sup])
            lpm = seq_log2p(m32, pre, [tok.encode(tw.render_trace(t)) for _, t in sup])
            kl = float(np.sum(ps * (np.log2(ps) - lpm)))
            ld = seq_log2p(m32, pre, defs).reshape(C, N_MACRO_SYM)
            p_def = (2.0 ** ld).sum(1)
            row = dict(type=typ, A=A, B=B, d=int(w.dist[A, B]), N=N, succ=ns, **surprisal_ci(ns, N),
                       KL_star_bits=kl, CE_star_bits=float(-np.sum(ps * lpm)),
                       p_def_any=float(p_def.sum()), p_def_known=float(p_def[w.known].sum()),
                       p_def_new=float(p_def[w.new].sum()), p_def_solving=float(p_def[sol].sum()) if sol else 0.0,
                       frac_def_any_sampled=float((cid >= 0).mean()),
                       frac_def_new_sampled=float(np.isin(cid, w.new).mean()),
                       frac_def_known_sampled=float(np.isin(cid, w.known).mean()),
                       n_solving=len(sol), st_over_budget=float(np.mean(status == 4)),
                       st_invalid=float(np.mean(status == 3)), st_malformed=float(np.mean(status == 2)),
                       def_margin_bits=float(ld.max() - ld[sol].max()) if sol else None)
            if typ == "macro":
                cm = [(c, m) for c in w.pstar_concepts(A, B) for m in range(N_MACRO_SYM)]
                forced = [defs[c * N_MACRO_SYM + m] for c, m in cm for _ in range(args.N_macro_forced)]
                txh = S.sample(pre, len(forced), forced=forced, max_new=56)
                sh, *_ = tw.verify_texts(A, B, txh)
                row["p_D_given_pstar_def"] = float(sh.mean())
                row["p_def_pstar"] = float(sum(2.0 ** ld[c, m] for c, m in cm))
            if typ == "gap":
                cm = [(c, m) for c in sol for m in range(N_MACRO_SYM)]
                forced = [defs[c * N_MACRO_SYM + m] for c, m in cm for _ in range(args.N_strat)]
                txh = S.sample(pre, len(forced), forced=forced, max_new=56)
                sh, _, _, sth = tw.verify_texts(A, B, txh)
                ph = sh.reshape(len(cm), args.N_strat).mean(1)
                wts = np.array([2.0 ** ld[c, m] for c, m in cm])
                p_strat = float((wts * ph).sum())
                row.update(p_strat=p_strat, S_strat=-math.log2(p_strat) if p_strat > 0 else None,
                           p_D_given_solving_def=float(ph.mean()), n_forced_solving=len(forced),
                           forced_st_over_budget=float(np.mean(sth == 4)), forced_st_invalid=float(np.mean(sth == 3)),
                           forced_st_malformed=float(np.mean(sth == 2)), forced_st_wrong_end=float(np.mean(sth == 1)))
                placebo = [c for c in w.new if c not in sol]
                pl = list(rng_item.choice(placebo, min(3, len(placebo)), replace=False))
                forced = [defs[c * N_MACRO_SYM] for c in pl for _ in range(args.N_plac)]
                txp = S.sample(pre, len(forced), forced=forced, max_new=56)
                sp, *_ = tw.verify_texts(A, B, txp)
                row.update(p_D_given_placebo_def=float(sp.mean()), placebo_succ=int(sp.sum()), placebo_N=len(forced))
            out.write(json.dumps(row) + "\n"); out.flush()
            print(f"{typ} ({A},{B}) succ={ns}/{N} KL={kl:.1f} p_def_sol={row['p_def_solving']:.2e} "
                  f"pDsol={row.get('p_D_given_solving_def', float('nan')):.3f} t={time.time() - t0:.0f}s", flush=True)
    rows = [json.loads(l) for l in open(jl)]
    pd.DataFrame(rows).to_csv(os.path.join(HERE, "results", f"{tag}_items.csv"), index=False)
    if fewshot:
        open(os.path.join(HERE, "results", f"{tag}_fewshot_prompt.txt"), "w").write(fs)
    print("done", time.time() - t0, flush=True)


if __name__ == "__main__":
    main()
