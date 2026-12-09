"""Reaction-world measurements for one Qwen2.5-0.5B checkpoint on the text-rendered world2b (v2, world_seed 0),
following experiments/synthetic2/evaluate2.py + trunc_eval.py + recog_chance.py (same items, same P_*, same
verifier, same estimators) and experiments/pretrained/evaluate.py (text pipeline).

  python evaluate.py --name QRW --step 0      # base model, FEW-SHOT prompt (no fine-tuning); shared by all seeds
  python evaluate.py --name QRW0 --step 500   # ckpt/QRW0_s500.pt, zero-shot (query only), as the synthetic models

PROMPT CONFOUND (step 0): the base model has never seen the format, so it is prompted with 8 corpus documents
(3 base + 5 comb, train pairs, P_* traces; every DEF in the prompt is a KNOWN composition).  Fine-tuned checkpoints
are queried zero-shot.  Step 0 therefore differs from steps >= 50 in BOTH weights and conditioning context, and
its DEF distribution is partly a few-shot imitation of 5 example DEF lines; step-0 vs fine-tuned contrasts are
secondary (the pre-registered primary contrasts start at step 50, see PREREG.md).

Per item (first n_items of each of base / comb / gap in world2b's test split):
  * unhinted success by sampling (N, T = 1, bf16 sampling model), Clopper-Pearson S and CI
  * MC KL(P_*||P_M | q) over n_kl P_* traces (exact log P_*, teacher-forced log P_M)
  * P_M(first line = DEF line x | q), exact by teacher forcing, for all 2304 DEF lines world2b enumerates
    (2..3 ordered reactions x 4 symbols): any, known, new (= absent from corpus), zero/invalid, solving, P_*'s,
    per concept pc_<c> (120 columns), share of non-canonical orders;
    p_first_define / p_first_path = probability of the first token "Define" / "Path"
  * recognition (gap): solving share of new-class DEF mass, overall (chance |sol|/28) and within the
    direction-consistent new concepts (chance |sol|/|cons|), as recog_chance.py
  * gap: stratified identity P(D|q) = sum_{solving DEF lines x} P(x|q) P(D|q,x) = W * P(D | q, first line solving),
    W = sum_x P(x|q) exact by teacher forcing; the conditional is estimated by N_strat forced samples whose DEF line
    x is drawn from the model's own distribution restricted to solving lines (x ~ P(x|q)/W, with replacement;
    importance-free, unbiased for the identity, no exchangeability assumption over orders or symbols).
    S_strat, and a 95% bound W * (1 - 0.05^(1/N_strat)) if all forced samples fail.  Secondary: success after the
    canonical-order, first-symbol solving line (N_canon samples per solving concept).
    [Deviation 2026-11-25, PREREG.md: replaces N_strat = 32 samples on every solving line (all orders x 4 symbols).]
  * comb: P(D | P_*'s own DEF forced): N_comb_forced lines drawn as P_* draws them (concept uniform among P_*'s
    minimal concepts, symbol uniform, canonical order), one sample each
  * truncation reachability (trunc_eval.py): gap item reachable under a decoder iff some solving DEF line keeps
    every token inside the truncation set (top-p 0.9/0.95/0.99, min-p 0.02/0.05/0.1); comb control: P_*'s DEF lines
  * p_def_new on every item type feeds the novelty-tilt closed form (analyze.py; novelty_tilt.py)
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

from lm2 import DEV, HERE, LN2, MODEL_ID, Sampler, load_ckpt, load_tok, mps_mem_gb, scan_trie, seq_log2p
from textworld2 import N_MACRO_SYM, TextWorld2


def surprisal_ci(k, n, alpha=0.05):   # as experiments/synthetic/measure.py
    lo = beta.ppf(alpha / 2, k, n - k + 1) if k > 0 else 0.0
    hi = beta.ppf(1 - alpha / 2, k + 1, n - k) if k < n else 1.0
    if k == 0:
        p_up = 1 - alpha ** (1 / n)
        return dict(S=-math.log2(p_up), S_lo=-math.log2(p_up), S_hi=math.inf, censored=True)
    return dict(S=-math.log2(k / n), S_lo=-math.log2(hi), S_hi=-math.log2(lo) if lo > 0 else math.inf, censored=False)


def forced_rows(S, tw, pre, s, t, rows):
    """One continuation per forced DEF line in `rows` (token lists, any lengths; one sampling pass per length).
    Returns success, status arrays aligned with rows."""
    succ = np.zeros(len(rows), bool); stat = np.zeros(len(rows), np.int64)
    groups = {}
    for i, x in enumerate(rows):
        groups.setdefault(len(x), []).append(i)
    for L, idx in groups.items():
        tx = S.sample(pre, len(idx), forced=[rows[i] for i in idx], max_new=150)
        ok, _, _, st = tw.verify_texts(s, t, tx)
        succ[idx] = ok; stat[idx] = st
    return succ, stat


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="QRW0")
    ap.add_argument("--step", type=int, required=True)
    ap.add_argument("--fewshot", type=int, default=None, help="default: on for step 0, off otherwise")
    ap.add_argument("--n_items", type=int, default=30)
    ap.add_argument("--types", default="gap,comb,base")
    ap.add_argument("--N", type=int, default=128, help="unhinted samples per item")
    ap.add_argument("--N_strat", type=int, default=64, help="gap: forced samples, lines drawn from P(. | q, solving)")
    ap.add_argument("--N_canon", type=int, default=16, help="gap: forced samples per canonical solving line (symbol 0)")
    ap.add_argument("--N_comb_forced", type=int, default=16, help="comb: forced samples, lines drawn as P_* draws them")
    ap.add_argument("--n_kl", type=int, default=16)
    ap.add_argument("--sample_dtype", default="bf16", choices=["bf16", "fp32"])
    ap.add_argument("--tag", default=None)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    fewshot = (args.step == 0) if args.fewshot is None else bool(args.fewshot)
    tag = args.tag or (f"{args.name}_s{args.step}" + ("_fs" if fewshot else ""))
    torch.manual_seed(args.seed)
    tok = load_tok(); tw = TextWorld2(tok); w = tw.w
    t0 = time.time()
    m32, m16 = load_ckpt(args.name, args.step, torch.bfloat16 if args.sample_dtype == "bf16" else torch.float32)
    S = Sampler(m16, tok)
    fs = tw.fewshot_prompt() if fewshot else ""
    print(f"loaded {tag} on {DEV} in {time.time() - t0:.0f}s {mps_mem_gb()}", flush=True)
    dl = tw.def_lines()
    lines = [tok.encode(x[0]) for x in dl]
    s_cid = np.array([x[3] for x in dl]); s_canon = np.array([x[4] for x in dl]); s_sym = np.array([x[2] for x in dl])
    is_new = np.isin(s_cid, w.new); is_known = np.isin(s_cid, w.known)
    define_id, path_id = tok.encode("Define")[0], tok.encode("Path")[0]
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    jl = os.path.join(HERE, "results", f"{tag}_items.jsonl")
    done = set()
    if os.path.exists(jl):
        done = {(r["type"], r["s"], r["t"]) for r in map(json.loads, open(jl))}
    out = open(jl, "a")
    peak = 0.0
    for typ in args.types.split(","):
        for (s, t) in w.test[typ][:args.n_items]:
            if (typ, str(s), str(t)) in done:
                continue
            ti = time.time()
            rng = np.random.default_rng([args.seed, *s, *t])
            dlt = np.array(t) - np.array(s)
            pre = tok.encode(fs + tw.query(s, t))
            # unhinted samples
            tx = S.sample(pre, args.N)
            ok, cid, steps, status = tw.verify_texts(s, t, tx)
            ns = int(ok.sum())
            t_samp = time.time() - ti
            # DEF lines: exact log2 P and truncation survival
            tq = time.time()
            ld, keep = scan_trie(m32, pre, lines)
            t_scan = time.time() - tq
            pd_ = 2.0 ** ld
            with torch.no_grad():
                lg = m32(input_ids=torch.tensor([pre], device=DEV), logits_to_keep=1).logits[0, -1].float()
                p0 = torch.softmax(lg, -1)
            sol = w.solving_set(s, t) if typ == "gap" else []
            pst = w.pstar_concepts(s, t)
            is_sol = np.isin(s_cid, sol); is_pst = np.isin(s_cid, pst)
            # MC KL over P_* traces
            tq = time.time()
            draws = [w.sample_pstar(s, t, rng, return_logp=True) for _ in range(args.n_kl)]
            lpm = seq_log2p(m32, pre, [tok.encode(tw.render_trace(s, tr)) for tr, _ in draws])
            lps = np.array([lp for _, lp in draws]); kl = lps - lpm
            t_kl = time.time() - tq
            row = dict(type=typ, s=str(s), t=str(t), L=int(np.abs(dlt).sum()), N=args.N, succ=ns,
                       **surprisal_ci(ns, args.N), step=args.step, name=args.name, fewshot=fewshot,
                       KL_star_bits=float(kl.mean()), KL_star_se=float(kl.std() / math.sqrt(len(kl))),
                       CE_star_bits=float(-lpm.mean()), H_star_bits=float(-lps.mean()),
                       p_first_define=float(p0[define_id]), p_first_path=float(p0[path_id]),
                       p_def_any=float(pd_.sum()), p_def_known=float(pd_[is_known].sum()),
                       p_def_new=float(pd_[is_new].sum()), p_def_zero=float(pd_[s_cid == -2].sum()),
                       p_def_solving=float(pd_[is_sol].sum()), p_def_pstar=float(pd_[is_pst].sum()),
                       p_def_noncanon_frac=float(pd_[~s_canon].sum() / max(pd_.sum(), 1e-300)),
                       frac_def_any_sampled=float((cid != -1).mean()),
                       frac_def_new_sampled=float(np.isin(cid, w.new).mean()),
                       frac_def_known_sampled=float(np.isin(cid, w.known).mean()),
                       n_solving=len(sol), n_new=len(w.new), n_pstar_concepts=len(pst),
                       st_over_budget=float(np.mean(status == 4)), st_invalid=float(np.mean(status == 3)),
                       st_malformed=float(np.mean(status == 2)), st_wrong_end=float(np.mean(status == 1)))
            for c in range(len(w.concepts)):
                row[f"pc_{c}"] = float(pd_[s_cid == c].sum())
            lse2 = lambda m: float(np.logaddexp.reduce(ld[m] * LN2) / LN2) if m.any() else -math.inf
            row.update(log2_p_def_any=lse2(np.ones(len(ld), bool)), log2_p_def_new=lse2(is_new),
                       log2_p_def_known=lse2(is_known), log2_p_def_solving=lse2(is_sol))   # no underflow
            if typ == "gap":
                cons = [c for c in w.new if all(v == 0 or np.sign(v) == np.sign(dlt[j]) for j, v in enumerate(w.cvec[c]))]
                ln, lc, ls = row["log2_p_def_new"], lse2(np.isin(s_cid, cons)), row["log2_p_def_solving"]
                pcons = float(pd_[np.isin(s_cid, cons)].sum())
                row.update(n_dir_consistent=len(cons), chance_all=len(sol) / len(w.new),
                           chance_dir=len(sol) / max(len(cons), 1), share_all=2.0 ** (ls - ln),
                           share_dir=2.0 ** (ls - lc), cons_share=2.0 ** (lc - ln), log2_p_def_cons=lc,
                           sol_in_cons=set(sol) <= set(cons))
                if ns:
                    row["frac_succ_using_solving"] = float(np.isin(cid[ok], sol).mean())
            # truncation reachability (gap: solving lines; comb: P_*'s lines; all orders x symbols)
            target = is_sol if typ == "gap" else (is_pst if typ == "comb" else None)
            if target is not None and target.any():
                for k, v in keep.items():
                    row[f"reach_{k}"] = bool(v[target].any())
                row["n_target_lines"] = int(target.sum())
            tq = time.time()
            if typ == "comb" and pst:
                idx = [i for i in range(len(lines)) if is_pst[i] and s_canon[i]]   # P_*'s lines: concepts x symbols
                pick = rng.choice(idx, args.N_comb_forced, replace=True)
                sh, sth = forced_rows(S, tw, pre, s, t, [lines[i] for i in pick])
                row["p_D_given_pstar_def"] = float(sh.mean())
                row["forced_over_budget"] = float(np.mean(sth == 4))
            if typ == "gap" and sol:
                idx = np.array([i for i in range(len(lines)) if is_sol[i]])
                lW = row["log2_p_def_solving"]; W = 2.0 ** lW
                q_ = 2.0 ** (ld[idx] - lW); q_ = q_ / q_.sum()             # P(x | q, first line solving)
                pick = rng.choice(idx, args.N_strat, replace=True, p=q_)
                can = [i for i in idx if s_canon[i] and s_sym[i] == 0]
                rows_ = [lines[i] for i in pick] + [lines[i] for i in can for _ in range(args.N_canon)]
                sh, sth = forced_rows(S, tw, pre, s, t, rows_)
                si, ss = sh[:args.N_strat], sth[:args.N_strat]
                m_ = float(si.mean()); p_strat = W * m_
                row.update(p_strat=p_strat, p_strat_se=W * math.sqrt(m_ * (1 - m_) / args.N_strat),
                           S_strat=-(lW + math.log2(m_)) if m_ > 0 else None,
                           S_strat_lb_if_zero=float(-(lW + math.log2(1 - 0.05 ** (1 / args.N_strat)))),
                           p_D_given_solving_def_weighted=m_, n_forced_solving=args.N_strat,
                           p_D_given_solving_def=float(sh[args.N_strat:].mean()) if can else None,
                           n_forced_canon=len(can) * args.N_canon,
                           forced_over_budget=float(np.mean(ss == 4)), forced_invalid=float(np.mean(ss == 3)),
                           forced_malformed=float(np.mean(ss == 2)), forced_wrong_end=float(np.mean(ss == 1)))
            t_forced = time.time() - tq
            mem = mps_mem_gb(); peak = max(peak, mem.get("cuda_peak_gb", mem.get("mps_driver_gb", 0.0)))
            row.update(t_item=time.time() - ti, t_sampling=t_samp, t_scan=t_scan, t_kl=t_kl, t_forced=t_forced, peak_device_gb=peak)
            out.write(json.dumps(row) + "\n"); out.flush()
            print(f"{typ} {s}->{t} succ={ns}/{args.N} pdef any/new/sol={row['p_def_any']:.3f}/{row['p_def_new']:.2e}/"
                  f"{row['p_def_solving']:.2e} p_strat={row.get('p_strat', float('nan')):.2e} "
                  f"reach95={row.get('reach_topp0.95')} t_item={row['t_item']:.0f}s (sampling {t_samp:.0f} scan {t_scan:.0f} kl {t_kl:.0f} forced {t_forced:.0f}) "
                  f"peak_device={peak:.2f}GB", flush=True)
    rows = [json.loads(l) for l in open(jl)]
    pd.DataFrame(rows).to_csv(os.path.join(HERE, "results", f"{tag}_items.csv"), index=False)
    if fewshot:
        open(os.path.join(HERE, "results", f"{tag}_fewshot_prompt.txt"), "w").write(fs)
    print("done", time.time() - t0, "peak_device_gb", peak, flush=True)


if __name__ == "__main__":
    main()
