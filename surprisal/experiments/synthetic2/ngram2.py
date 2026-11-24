"""Counting ("evidence of absence") baseline for world 2, as experiments/synthetic/ngram_baseline.py.

Witten-Bell interpolated trigram over the training token stream (only positions with a training
loss), add-one unigram base.  Counts are collected from the sequences seen in the first 500 steps
(500 x 256) and scaled by s/500 for step s: exact in expectation, because P_* never emits the
unseen events.  Output: invention bits -log2 sum_{solving DEF strings} P(DEF | query) and any-new
bits on the gap items, vs training step -> results/ngram_invention_{world_seed}.csv.

  python ngram2.py [world_seed] [model_seed]
"""
import collections
import os
import sys

import numpy as np
import pandas as pd

from world2b import PAD, Sampler2b, World2b, World2bConfig

H = os.path.dirname(os.path.abspath(__file__))
BS, STEP0, STEPS = 256, 500, [500, 1000, 2000, 4000, 8000, 12000]
ws = int(sys.argv[1]) if len(sys.argv) > 1 else 0
ms = int(sys.argv[2]) if len(sys.argv) > 2 else 0
w = World2b(World2bConfig(seed=ws))
samp = Sampler2b(w, seed=ms + 1000)
DS = w.all_def_strings()

uni, bi, tri = collections.Counter(), collections.Counter(), collections.Counter()
for _ in range(STEP0):
    X, M = samp.batch(BS)
    for row, m in zip(X, M):
        toks = [int(t) for t in row if t != PAD]
        lo = int(np.argmax(m > 0))
        for i in range(max(lo, 2), len(toks)):
            a, b, c = toks[i - 2], toks[i - 1], toks[i]
            uni[c] += 1; bi[(b, c)] += 1; tri[(a, b, c)] += 1
cb_ctx, tb_ctx, ct_ctx, tt_ctx = (collections.Counter() for _ in range(4))
for (b, c), v in bi.items(): cb_ctx[b] += v; tb_ctx[b] += 1
for (a, b, c), v in tri.items(): ct_ctx[(a, b)] += v; tt_ctx[(a, b)] += 1
N0, V = sum(uni.values()), w.vocab_size


def model(scale):
    def p_uni(c): return (uni.get(c, 0) * scale + 1.0) / (N0 * scale + V)
    def p_bi(b, c):
        T, C = tb_ctx.get(b, 0), cb_ctx.get(b, 0) * scale
        return p_uni(c) if C == 0 else (bi.get((b, c), 0) * scale + T * p_uni(c)) / (C + T)
    def p_tri(a, b, c):
        T, C = tt_ctx.get((a, b), 0), ct_ctx.get((a, b), 0) * scale
        return p_bi(b, c) if C == 0 else (tri.get((a, b, c), 0) * scale + T * p_bi(b, c)) / (C + T)
    return p_tri


rows = []
for s_ in STEPS:
    p_tri = model(s_ / STEP0)
    inv, anynew = [], []
    for s, t in w.test["gap"]:
        q = w.query(s, t)
        sol = w.solving_set(s, t)

        def p_seq(seq):
            ctx, p = list(q), 1.0
            for tok in seq:
                p *= p_tri(ctx[-2], ctx[-1], tok); ctx.append(tok)
            return p
        ps = pn = 0.0
        for toks, c, _ in DS:
            if c in w.new:
                p = p_seq(toks)
                pn += p
                if c in sol:
                    ps += p
        inv.append(-np.log2(ps)); anynew.append(-np.log2(pn))
    rows.append(dict(step=s_, inv=np.mean(inv), any_new=np.mean(anynew)))
    print(rows[-1], flush=True)
df = pd.DataFrame(rows)
df.to_csv(os.path.join(H, "results", f"ngram_invention_w{ws}.csv"), index=False)
print("invention bits per doubling of steps:", np.round(np.diff(df.inv) / np.diff(np.log2(df.step)), 2))
