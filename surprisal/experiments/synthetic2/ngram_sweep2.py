"""Rational counting baselines for world 2, on the EXACT training stream of a transformer run.

Extends ngram2.py (interpolated Witten-Bell trigram with linearly scaled 500-step counts) in three ways:
  1. Order sweep: interpolated Witten-Bell of order n = 2..6 (context length n-1), same recursion as
     experiments/synthetic/ngram_order.py and ngram2.py (add-one unigram base, skip unseen contexts).
  2. Variable order: (a) "WB-inf", the same interpolated Witten-Bell with UNBOUNDED context (every
     context up to the whole prefix, BOS included; deeper contexts are used once they have been seen);
     (b) "PPM-C", PPM with escape method C and symbol exclusion, unbounded order (start at the longest
     context with a non-excluded count, escape to shorter ones; uniform over unexcluded symbols at the end).
  3. Real counts: instead of scaling 500-step counts, the counts are accumulated over the very batches the
     transformer saw (Sampler2b(world, seed=model_seed + 1000), 256 sequences per step, positions with a
     training loss only), and the models are read off at steps 500, 1k, 2k, 4k, 8k, 12k.  This matters for
     the variable-order models: what makes them recede faster is that deeper contexts become *seen*.

For every gap item (all 60; the transformer CSVs use the first 40) and every model/step:
  inv     = -log2 sum_{solving DEF strings, all orders, 4 symbols} P(DEF line | query)
  any_new = -log2 sum_{DEF strings of any NEW concept} P(DEF line | query)
  p_def_any (mass on writing any DEF line), and per-concept DEF mass for the selection analysis.

  python ngram_sweep2.py WORLD_SEED MODEL_SEED [held_out]       (held_out: pair (default) or triad)
Output: results/ngramv3_w{ws}m{ms}[_triad]_items.csv  (+ _pc.npz with per-concept DEF masses)
"""
from __future__ import annotations

import os
import sys
import time

import numpy as np
import pandas as pd

from world2b import PAD, Sampler2b, World2b, World2bConfig

H = os.path.dirname(os.path.abspath(__file__))
BS, STEPS = 256, [500, 1000, 2000, 4000, 8000, 12000]
MAXC = 16                     # longest context: covers the whole prefix of every DEF-line position
ORDERS = [2, 3, 4, 5, 6]
M64 = (1 << 64) - 1
PMUL = 0x9E3779B97F4A7C15
SALT = 0xD6E8FEB86659FD93

ws = int(sys.argv[1]) if len(sys.argv) > 1 else 0
ms = int(sys.argv[2]) if len(sys.argv) > 2 else 0
held = sys.argv[3] if len(sys.argv) > 3 else "pair"
if held == "pair":
    w = World2b(World2bConfig(seed=ws))
else:
    from world2c import World2c, World2cConfig
    w = World2c(World2cConfig(seed=ws, held_out=held))
tag = f"w{ws}m{ms}" + ("" if held == "pair" else f"_{held}")
V = w.vocab_size
DS = w.all_def_strings()
items = w.test["gap"]

# ---------------------------------------------------------------- prefix trie of DEF lines (same for all items)
prefixes, pidx = [], {}
for toks, _, _ in DS:
    for j in range(len(toks)):
        p = tuple(toks[:j])
        if p not in pidx:
            pidx[p] = len(prefixes); prefixes.append(p)
str_rows = [np.array([pidx[tuple(toks[:j])] for j in range(len(toks))]) for toks, _, _ in DS]
str_toks = [np.array(toks) for toks, _, _ in DS]
str_cid = np.array([c for _, c, _ in DS])
by_len = {}
for i, toks in enumerate(str_toks):
    by_len.setdefault(len(toks), []).append(i)
by_len = {L: (np.array(ix), np.stack([str_rows[i] for i in ix]), np.stack([str_toks[i] for i in ix]))
          for L, ix in by_len.items()}


def ctx_hashes(seq):
    """hash of the context of length k (k = 0..MAXC) ending at the end of seq; -1 if seq is shorter."""
    out, h, pk = [SALT * 0 & M64], 0, 1
    for k in range(1, MAXC + 1):
        if k > len(seq):
            out.append(None); continue
        h = (h + (seq[-k] + 1) * pk) & M64
        pk = (pk * PMUL) & M64
        out.append(h ^ ((k * SALT) & M64))
    return out


t0 = time.time()
item_ctx = []          # per item: (n_prefix, MAXC+1) python hashes (None = no such context)
allh = set()
for s, t in items:
    q = w.query(s, t)
    hs = [ctx_hashes(list(q) + list(p)) for p in prefixes]
    item_ctx.append(hs)
    for row in hs:
        allh.update(x for x in row if x is not None)
NC = np.array(sorted(allh), dtype=np.uint64)
nc = len(NC)
CI = []
for hs in item_ctx:
    a = np.full((len(prefixes), MAXC + 1), -1, np.int64)
    for i, row in enumerate(hs):
        for k, x in enumerate(row):
            if x is not None:
                a[i, k] = int(np.searchsorted(NC, np.uint64(x)))
    CI.append(a)
del item_ctx
print(f"[{tag}] {len(prefixes)} prefixes x {len(items)} items, {nc} distinct contexts, {time.time() - t0:.0f}s", flush=True)

counts = np.zeros(nc * V, np.int64)
PK = [np.uint64(pow(PMUL, k - 1, 1 << 64)) for k in range(1, MAXC + 1)]
SK = [np.uint64((k * SALT) & M64) for k in range(MAXC + 1)]


def count_batch(X, M, buf):
    Lmax = int((X != PAD).sum(1).max())
    X = X[:, :Lmax].astype(np.uint64); M = M[:, :Lmax] > 0
    Hh = np.zeros_like(X)
    tgt = X.astype(np.int64)
    pos = np.arange(Lmax)[None]
    for k in range(0, MAXC + 1):
        if k >= 1:
            with np.errstate(over="ignore"):
                Hh[:, k:] += (X[:, :Lmax - k] + np.uint64(1)) * PK[k - 1]
        valid = M & (pos >= k)
        keys = (Hh ^ SK[k])[valid] if k else np.zeros(int(valid.sum()), np.uint64)
        ii = np.searchsorted(NC, keys); ii[ii >= nc] = 0
        hit = NC[ii] == keys
        buf.append(ii[hit] * V + tgt[valid][hit])


def flush(buf):
    if buf:
        u, c = np.unique(np.concatenate(buf), return_counts=True)
        counts[u] += c
        buf.clear()


assert int(SK[0]) == 0  # the empty context hashes to 0 in both code paths


def models_for_item(CIi):
    """next-token distributions (n_prefix, V) for every model, from the current counts."""
    cnt = counts.reshape(nc, V)
    G = np.where(CIi[..., None] >= 0, cnt[np.maximum(CIi, 0)], 0).astype(float)   # (n_pref, MAXC+1, V)
    C = G.sum(2); T = (G > 0).sum(2)
    out = {}
    p = (G[:, 0] + 1.0) / (C[:, :1] + V)
    for k in range(1, MAXC + 1):
        seen = C[:, k] > 0
        pk = (G[:, k] + T[:, k:k + 1] * p) / np.maximum(C[:, k:k + 1] + T[:, k:k + 1], 1)
        p = np.where(seen[:, None], pk, p)
        if k + 1 in ORDERS:
            out[f"WB{k + 1}"] = p.copy()
    out["WBinf"] = p
    # PPM-C, unbounded order, with exclusion
    n = G.shape[0]
    P = np.zeros((n, V)); mass = np.ones(n); excl = np.zeros((n, V), bool)
    for k in range(MAXC, -1, -1):
        g = np.where(excl, 0.0, G[:, k])
        Ck = g.sum(1); Tk = (g > 0).sum(1)
        act = Ck > 0
        den = np.where(act, Ck + Tk, 1.0)
        P += np.where(act[:, None], mass[:, None] * g / den[:, None], 0.0)
        mass = np.where(act, mass * Tk / den, mass)
        excl |= G[:, k] > 0
    rem = (~excl).sum(1)
    P += mass[:, None] * (~excl) / np.maximum(rem, 1)[:, None]
    out["PPMC"] = P
    return out


new_set = set(w.new)
is_new_str = np.isin(str_cid, w.new)
rows, pc_store = [], {}
buf, step = [], 0
t1 = time.time()
samp = Sampler2b(w, seed=ms + 1000)
for step in range(1, STEPS[-1] + 1):
    X, M = samp.batch(BS)
    count_batch(X, M, buf)
    if step % 25 == 0:
        flush(buf)
    if step in STEPS:
        flush(buf)
        for ii, (s, t) in enumerate(items):
            sol = set(w.solving_set(s, t))
            is_sol = np.array([c in sol for c in str_cid])
            for name, P in models_for_item(CI[ii]).items():
                lp = np.zeros(len(DS))
                for L, (ix, R, Tk) in by_len.items():
                    lp[ix] = np.log2(np.maximum(P[R, Tk], 1e-300)).sum(1)
                pr = 2.0 ** lp
                rows.append(dict(model=name, step=step, item=ii, s=str(tuple(s)), t=str(tuple(t)),
                                 inv=-np.log2(pr[is_sol].sum()), any_new=-np.log2(pr[is_new_str].sum()),
                                 p_def_any=pr.sum(), n_solving=len(sol), n_new=len(w.new)))
                pc_store[(name, step, ii)] = np.bincount(np.where(str_cid >= 0, str_cid, len(w.concepts)),
                                                         weights=pr, minlength=len(w.concepts) + 1)[:-1]
        d = pd.DataFrame([r for r in rows if r["step"] == step]).groupby("model")[["inv", "any_new"]].mean()
        print(f"[{tag}] step {step} ({time.time() - t1:.0f}s)\n{d.round(2).T.to_string()}", flush=True)
df = pd.DataFrame(rows)
df.to_csv(os.path.join(H, "results", f"ngramv3_{tag}_items.csv"), index=False)
keys = sorted(pc_store)
np.savez_compressed(os.path.join(H, "results", f"ngramv3_{tag}_pc.npz"),
                    keys=np.array([f"{a}|{b}|{c}" for a, b, c in keys]), pc=np.stack([pc_store[k] for k in keys]))
print("done", time.time() - t0, flush=True)
