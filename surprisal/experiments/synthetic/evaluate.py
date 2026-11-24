"""E1 / E4 / subgoal measurements for one checkpoint.

  python evaluate.py --ckpt ckpt/M.pt [--N 2048 --N_hint 1024 --no_hints --no_subgoal]

Writes results/<tag>_pairs.csv (one row per held-out query), results/<tag>_hints.csv (one row per
(query, hint length j)), results/<tag>_subgoal.csv and results/<tag>_sanity.json.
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

from measure import (DEV, LN2, generate, load, log2_n_half, next_dist, surprisal_ci,
                     teacher_forced_bits, verify_batch)
from world import BOS, EOS, F, L_MAX, World

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_NEW = 2 * L_MAX + 1
ROWS = 8192  # rows per generation batch


def sample_many(model, world, prefix, A, B, N, n_forced_steps=0):
    """N samples continuing `prefix` (token list ending inside the trace).  Returns the full trace
    tokens after the initial source token, plus verifier outputs."""
    pre = torch.tensor([prefix]).repeat(N, 1)
    G = generate(model, pre, MAX_NEW - 2 * n_forced_steps)
    forced = np.array(prefix[6:], dtype=np.int64)[None].repeat(N, 0)
    T = np.concatenate([forced, G], 1)
    s, steps, status, last = verify_batch(world, np.full(N, A), np.full(N, B), T)
    return T, s, steps, status


def enumerate_shortest(world: World, A, B):
    out = []

    def rec(x, path):
        if x == B:
            out.append(list(path)); return
        d = world.dist[x, B]
        for i, y in enumerate(world.succ[x]):
            if world.dist[y, B] == d - 1:
                path.append((int(world.rel[x, i]), int(y))); rec(y, path); path.pop()
    rec(A, [])
    return out


def exact_short(model, world, A, B, paths):
    """Exact log2 P_M(D_short|q): sum over all shortest paths of P_M(path, EOS | q) by teacher forcing.
    No sampling, so no censoring."""
    q = world.query_tokens(A, B)
    lp = np.array([-teacher_forced_bits(model, q, world.derivation_tokens(A, B, p)[6:]).sum() for p in paths])
    m = lp.max()
    return float(m + np.log2(np.sum(2.0 ** (lp - m))))


def kl_star_model(model, world, A, B, paths):
    """KL(P_* || P_M) in bits for the query, where P_* (the corpus process) = uniform over shortest
    paths.  Exact: enumerates all shortest paths and teacher-forces each (incl. EOS)."""
    q = world.query_tokens(A, B)
    logpm = np.array([-teacher_forced_bits(model, q, world.derivation_tokens(A, B, p)[6:]).sum()
                      for p in paths])  # log2 P_M(z)
    logps = -math.log2(len(paths))
    return float(np.mean(logps - logpm)), float(-np.mean(logpm))


@torch.no_grad()
def stepwise_cost(model, world, pairs, n_traj=16, rng=None):
    """Search with a perfect waypoint checker ("is y on a shortest path to B?").  At each verified
    prefix the model proposes (r, y) at T=1; a proposal is accepted iff d(y,B) = d(x,B)-1.  Expected
    proposals until acceptance = 1/q with q = sum over accepted (r,y) of P(r)P(y|r).  We accumulate
    1/q along trajectories that follow the model's accepted proposals.  Returns (n_pairs,) mean cost."""
    R = world.cfg.R
    k = world.dist[pairs[0][0], pairs[0][1]]
    P = [(a, b) for a, b in pairs for _ in range(n_traj)]
    A = np.array([a for a, _ in P]); B = np.array([b for _, b in P])
    prefixes = np.array([world.query_tokens(a, b) for a, b in P])
    x = A.copy(); cost = np.zeros(len(P))
    for step in range(k):
        pr = next_dist(model, prefixes)                                     # (n, V)
        ext = np.concatenate([prefixes.repeat(R, 0),
                              np.tile(np.arange(R) + 6, len(P))[:, None]], 1)
        pn = next_dist(model, ext).reshape(len(P), R, -1)                  # (n, R, V)
        w = np.zeros((len(P), R))
        for r in range(R):
            y = world.edge[x, r]
            ok = (y >= 0) & (world.dist[np.maximum(y, 0), B] == world.dist[x, B] - 1)
            p_y = pn[np.arange(len(P)), r, world.ntok(np.maximum(y, 0))]
            w[:, r] = np.where(ok, pr[:, 6 + r] * p_y, 0.0)
        q = w.sum(1)
        cost += 1.0 / np.maximum(q, 1e-30)
        choice = np.array([rng.choice(R, p=wi / wi.sum()) for wi in w])
        y = world.edge[x, choice]
        prefixes = np.concatenate([prefixes, np.stack([choice + 6, world.ntok(y)], 1)], 1)
        x = y
    return cost.reshape(len(pairs), n_traj).mean(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--N", type=int, default=2048)
    ap.add_argument("--N_hint", type=int, default=1024)
    ap.add_argument("--no_hints", action="store_true")
    ap.add_argument("--no_subgoal", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max_pairs", type=int, default=None, help="debug: limit queries per k")
    ap.add_argument("--exact_only", action="store_true", help="only exact (teacher-forced) S(D_short|q)")
    args = ap.parse_args()
    tag = args.tag or os.path.splitext(os.path.basename(args.ckpt))[0]
    torch.manual_seed(args.seed)
    rng = np.random.default_rng(args.seed)
    model, world, ck = load(os.path.join(HERE, args.ckpt) if not os.path.isabs(args.ckpt) else args.ckpt)
    outdir = os.path.join(HERE, "results"); os.makedirs(outdir, exist_ok=True)
    t0 = time.time()
    b = world.cfg.b

    if args.exact_only:
        rows = []
        for k, prs in world.test_pairs.items():
            for A, B in prs:
                paths = enumerate_shortest(world, A, B)
                kl, ce = kl_star_model(model, world, A, B, paths)
                rows.append(dict(A=A, B=B, k=k, S_short_exact=-exact_short(model, world, A, B, paths),
                                 KL_star_bits=kl, CE_star_bits=ce))
        pd.DataFrame(rows).to_csv(os.path.join(outdir, f"{tag}_exact.csv"), index=False)
        print("exact done", time.time() - t0)
        return

    # ---------------------------------------------------------------- sanity
    sanity = {"step": ck["step"], "params": model.n_params()}
    pre = [[BOS, F, world.ntok(u), world.rtok(world.rel[u, i])] for u in range(world.cfg.n) for i in range(b)]
    tgt = np.array([world.ntok(world.succ[u, i]) for u in range(world.cfg.n) for i in range(b)])
    pd_ = next_dist(model, pre)
    sanity["fact_greedy_acc"] = float(np.mean(pd_.argmax(1) == tgt))
    sanity["fact_mean_p"] = float(np.mean(pd_[np.arange(len(tgt)), tgt]))
    tr_idx = rng.choice(len(world.train_pairs), 300, replace=False)
    tr = [world.train_pairs[i] for i in tr_idx]
    pre = torch.tensor([world.query_tokens(a, bb) for a, bb in tr]).repeat(32, 1)
    G = generate(model, pre, MAX_NEW)
    s, _, st, _ = verify_batch(world, np.tile([a for a, _ in tr], 32), np.tile([bb for _, bb in tr], 32), G)
    sanity["train_pair_success_T1"] = float(s.mean())
    print(json.dumps(sanity), flush=True)

    # ---------------------------------------------------------------- E1: unhinted distance
    rows, hint_rows = [], []
    for k, prs in world.test_pairs.items():
        for (A, B) in prs[:args.max_pairs]:
            q = world.query_tokens(A, B)
            T, s, steps, status = sample_many(model, world, q, A, B, args.N)
            nsucc = int(s.sum())
            s_short = s & (steps == k)            # stricter discovery: a minimal-length derivation
            nshort = int(s_short.sum())
            walks = world.walk_counts(A, B)
            paths = enumerate_shortest(world, A, B)
            kl_bits, ce_bits = kl_star_model(model, world, A, B, paths)
            S_short_exact = -exact_short(model, world, A, B, paths)
            Gg = generate(model, torch.tensor([q]), MAX_NEW, temp=0)
            sg, *_ = verify_batch(world, np.array([A]), np.array([B]), np.concatenate(
                [np.zeros((1, 0), np.int64), Gg], 1))
            succ_steps = steps[s]
            row = dict(A=A, B=B, k=k, nsp=int(world.nsp[A, B]), n_valid_paths_L=int(walks.sum()),
                       S_rw_sp=k * math.log2(b) - math.log2(world.nsp[A, B]),
                       S_rw_hit=-math.log2(sum(walks[l] / b ** (l + 1) for l in range(L_MAX))),
                       N=args.N, succ=nsucc, **surprisal_ci(nsucc, args.N),
                       log2_N_half=log2_n_half(nsucc / args.N),
                       succ_short=nshort, **{f"{kk}_short": vv for kk, vv in surprisal_ci(nshort, args.N).items()},
                       greedy_success=bool(sg[0]),
                       frac_succ_shortest=float(np.mean(succ_steps == k)) if nsucc else np.nan,
                       mean_steps=float(steps.mean()),
                       KL_star_bits=kl_bits, CE_star_bits=ce_bits, S_short_exact=S_short_exact,
                       **{f"st_{v}": float(np.mean(status == c)) for c, v in
                          {0: "ok", 1: "wrong_end", 2: "malformed", 3: "invalid_edge", 4: "too_long"}.items()})
            # first-step ground truth: fraction of model's first steps that are on a shortest path
            y1 = np.array([world.edge[A, t - 6] if 6 <= t < 6 + world.cfg.R else -1 for t in T[:, 0]])
            row["p_first_step_sp"] = float(np.mean([(y >= 0) and world.dist[y, B] == k - 1 for y in y1]))
            rows.append(row)


            # ------------------------------------------------------------ E4: hint ladder
            if args.no_hints or k < 2:
                continue
            ref = paths[rng.integers(len(paths))]  # uniformly random shortest path
            full = world.derivation_tokens(A, B, ref)[6:]
            tf_bits = teacher_forced_bits(model, q, full)
            for j in range(1, k + 1):
                h = full[:2 * j]
                S_h = float(tf_bits[:2 * j].sum())
                Th, sh, steps_h, _ = sample_many(model, world, q + h, A, B, args.N_hint, n_forced_steps=j)
                nh = int(sh.sum())
                nh_short = int((sh & (steps_h == k)).sum())
                match = np.all(T[:, :2 * j] == np.array(h)[None], 1)
                x_j = ref[j - 1][1]
                hint_rows.append(dict(
                    A=A, B=B, k=k, j=j, nsp=int(world.nsp[A, B]), S_hint=S_h,
                    p_h_empirical=float(match.mean()),
                    nu_emp=float(match[s].mean()) if nsucc else np.nan,
                    nu_emp_short=float(match[s_short].mean()) if nshort else np.nan,
                    nu_gt_sp=float(world.nsp[x_j, B] / world.nsp[A, B]),
                    N_hint=args.N_hint, succ_h=nh, **{f"{kk}_Dh": vv for kk, vv in surprisal_ci(nh, args.N_hint).items()},
                    log2_N_half_h=log2_n_half(nh / args.N_hint),
                    succ_h_short=nh_short,
                    **{f"{kk}_Dh_short": vv for kk, vv in surprisal_ci(nh_short, args.N_hint).items()}))
        print(f"k={k} done  t={time.time() - t0:.0f}s  "
              f"meanS={np.mean([r['S'] for r in rows if r['k'] == k]):.2f}", flush=True)

    pd.DataFrame(rows).to_csv(os.path.join(outdir, f"{tag}_pairs.csv"), index=False)
    if hint_rows:
        pd.DataFrame(hint_rows).to_csv(os.path.join(outdir, f"{tag}_hints.csv"), index=False)

    # ---------------------------------------------------------------- verifiable subgoals
    if not args.no_subgoal:
        sub = []
        for k, prs in world.test_pairs.items():
            prs = prs[:args.max_pairs]
            c = stepwise_cost(model, world, prs, rng=rng)
            for (A, B), ci in zip(prs, c):
                sub.append(dict(A=A, B=B, k=k, stepwise_cost=float(ci)))
        pd.DataFrame(sub).to_csv(os.path.join(outdir, f"{tag}_subgoal.csv"), index=False)

    sanity["eval_seconds"] = time.time() - t0
    json.dump(sanity, open(os.path.join(outdir, f"{tag}_sanity.json"), "w"), indent=1)
    print("done", time.time() - t0, flush=True)


if __name__ == "__main__":
    main()
