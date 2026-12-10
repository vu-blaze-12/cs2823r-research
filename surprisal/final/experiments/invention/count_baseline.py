"""Counting baseline for the invention-over-time grid (run spec new-experiment.pdf, "Counting baseline").

Witten-Bell interpolated trigram with an add-one unigram base, over the training token stream (positions with a
training loss), exactly as synthetic2/ngram2.py.  The A1 corpus changes at each debut, so counts are built per
segment of the schedule: 500 steps x 256 documents are sampled under each segment's fixed mix and scaled by the
number of training steps that segment contributes before checkpoint s.  This is exact in expectation, because
within a segment the document mix is fixed.  A0 and A2 have one segment.

For every item of every type (first 40 per type, the transformer's items) it computes the class masses
mass_X = P(first line defines a concept in X | q) over all 2,304 DEF strings, X in C, D1..D4, U, H, plus the
solving mass for gap types, in the same columns as eval_inv.py, at checkpoints 500, 1k, 2k, 4k, 8k, 12k.

  python count_baseline.py ARM SPLIT [--steps_per_seg 500] [--out results/count_ARM_spSPLIT.csv]
  python count_baseline.py ARM 0 --ladder      # Qwen-ladder schedule (secondary, PREREG "Qwen ladder tests")
"""
from __future__ import annotations

import argparse
import collections
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "synthetic2"))
from world2d import PAD, Sampler2bDebut, World2bDebut, World2dConfig  # noqa: E402

BS = 256
CKPTS = [500, 1000, 2000, 4000, 8000, 12000]
CLASSES = ["C", "D1", "D2", "D3", "D4", "U", "H"]


def segments(w, total):
    """(start, end) step ranges with a fixed document mix."""
    cuts = sorted({0, total + 1} | {d for d in w.dcfg.debut_steps if 0 < d <= total}) if w.dcfg.arm in ("A1", "A3") else [0, total + 1]
    return [(a, b) for a, b in zip(cuts[:-1], cuts[1:])]


def count_segment(w, step, n_steps, seed):
    samp = Sampler2bDebut(w, seed=seed)
    uni, bi, tri = collections.Counter(), collections.Counter(), collections.Counter()
    for _ in range(n_steps):
        X, M = samp.batch(BS, step)
        for row, m in zip(X, M):
            toks = [int(t) for t in row if t != PAD]
            lo = int(np.argmax(m > 0))
            for i in range(max(lo, 2), len(toks)):
                a, b, c = toks[i - 2], toks[i - 1], toks[i]
                uni[c] += 1; bi[(b, c)] += 1; tri[(a, b, c)] += 1
    return uni, bi, tri


def mix(parts):
    """parts: list of (weight, (uni, bi, tri)) -> weighted float counters."""
    U, B, T = collections.Counter(), collections.Counter(), collections.Counter()
    for wt, (u, b, t) in parts:
        if wt <= 0:
            continue
        for k, v in u.items(): U[k] += wt * v
        for k, v in b.items(): B[k] += wt * v
        for k, v in t.items(): T[k] += wt * v
    return U, B, T


def make_model(U, B, T, V):
    N0 = sum(U.values())
    cb, tb, ct, tt = (collections.Counter() for _ in range(4))
    for (b, c), v in B.items(): cb[b] += v; tb[b] += 1
    for (a, b, c), v in T.items(): ct[(a, b)] += v; tt[(a, b)] += 1
    cache = {}

    def p_uni(c): return (U.get(c, 0.0) + 1.0) / (N0 + V)

    def p_bi(b, c):
        Tn, C = tb.get(b, 0), cb.get(b, 0.0)
        return p_uni(c) if C == 0 else (B.get((b, c), 0.0) + Tn * p_uni(c)) / (C + Tn)

    def p_tri(a, b, c):
        key = (a, b, c)
        if key not in cache:
            Tn, C = tt.get((a, b), 0), ct.get((a, b), 0.0)
            cache[key] = p_bi(b, c) if C == 0 else (T.get(key, 0.0) + Tn * p_bi(b, c)) / (C + Tn)
        return cache[key]
    return p_tri


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm"); ap.add_argument("split", type=int)
    ap.add_argument("--steps_per_seg", type=int, default=500)
    ap.add_argument("--max_items", type=int, default=40)
    ap.add_argument("--model_seed", type=int, default=0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--ladder", action="store_true",
                    help="Qwen-ladder schedule (secondary counting comparison): debut steps 150/300/700/1200, batch 32, "
                         "checkpoints 50..2000, first 30 items; output results/count_ladder_ARM_spSPLIT.csv")
    a = ap.parse_args()
    global BS, CKPTS
    t0 = time.time()
    if a.ladder:
        BS, CKPTS = 32, [50, 100, 200, 500, 1000, 2000]
        a.max_items = min(a.max_items, 30)
        w = World2bDebut(World2dConfig(split_seed=a.split, arm=a.arm, debut_steps=(150, 300, 700, 1200)))
    else:
        w = World2bDebut(World2dConfig(split_seed=a.split, arm=a.arm))
    segs = segments(w, max(CKPTS))
    counts = {s0: count_segment(w, s0, a.steps_per_seg, seed=a.model_seed + 1000 + 17 * i) for i, (s0, _) in enumerate(segs)}
    print(f"counted {len(segs)} segment(s) in {time.time() - t0:.0f}s", flush=True)
    DS = w.all_def_strings()
    s_cid = np.array([c for _, c, _ in DS])
    members = {X: set(w.class_members(X)) for X in CLASSES}
    rows = []
    for ck in CKPTS:
        parts = [(max(0, min(ck, s1 - 1) - max(s0, 1) + 1) / a.steps_per_seg, counts[s0]) for s0, s1 in segs]
        p_tri = make_model(*mix(parts), w.vocab_size)
        ctx_cache = {}   # a trigram's DEF-line probability depends on the query only through its last two tokens
        for typ, prs in w.test.items():
            for i, (s, t) in enumerate(prs[:a.max_items]):
                q = w.query(s, t)
                key = (q[-2], q[-1])
                if key not in ctx_cache:
                    pd_ = np.empty(len(DS))
                    for j, (toks, _, _) in enumerate(DS):
                        ctx0, ctx1, p = q[-2], q[-1], 1.0
                        for tok in toks:
                            p *= p_tri(ctx0, ctx1, tok); ctx0, ctx1 = ctx1, tok
                        pd_[j] = p
                    ctx_cache[key] = pd_
                pd_ = ctx_cache[key]
                pc = np.bincount(s_cid[s_cid >= 0], weights=pd_[s_cid >= 0], minlength=len(w.concepts))
                row = dict(arm=a.arm, split=a.split, step=ck, type=typ, item=i, p_def_any=float(pd_.sum()))
                for X in CLASSES:
                    row[f"mass_{X}"] = float(pc[list(members[X])].sum())
                X = w.type_class(typ)
                if X:
                    sol = w.solving_set_class(s, t, X)
                    row.update(cls=X, n_solving=len(sol), sol_mass=float(pc[sol].sum()),
                               rec=float(pc[sol].sum() / max(row[f"mass_{X}"], 1e-300)),
                               rec_chance=len(sol) / len(members[X]))
                rows.append(row)
        print(f"step {ck} done t={time.time() - t0:.0f}s", flush=True)
    out = a.out or os.path.join(HERE, "results", f"count_{'ladder_' if a.ladder else ''}{a.arm}_sp{a.split}.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False)
    print("done", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
