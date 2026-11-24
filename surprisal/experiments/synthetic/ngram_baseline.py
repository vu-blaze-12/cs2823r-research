"""Count-based ("evidence of absence") baseline for the E2 horizon (review W1).

Question: is the transformer's rise in invention bits just what any calibrated
imitator does? A count-based learner gives a never-seen continuation probability
that shrinks ~ 1/count, i.e. +1 bit per doubling of data for each unseen
decision.

Model: Witten-Bell interpolated trigram over the training token stream. Witten-Bell
is a Dirichlet-process-style smoother: P(w|h) = (c(h,w) + T(h) P_bo(w|h')) / (c(h) + T(h)),
where T(h) = number of distinct continuations seen after h.

Data: sequences i.i.d. from MacroSampler, exactly as train.py draws them. We sample
the number of sequences seen in 500 steps (500 x 256), then obtain counts at later
steps by scaling. This is exact in expectation, because P_* never emits the unseen
events, so their counts stay 0.

Output: invention bits -log2 sum_{c solving, m} P(DEF m c | query) on the same 30
gap items as XM3, vs. training step. Written to results/ngram_invention.csv.
"""
import os, sys, collections, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from macro import MacroConfig, MacroWorld, MacroSampler, N_MACRO_SYM  # noqa: E402
from world import PAD  # noqa: E402

BS, STEP0, STEPS = 256, 500, [500, 1000, 2000, 4000, 8000, 12000]
w = MacroWorld(MacroConfig(seed=0, p_train=0.5, n_known=18, full_explicit=True))
samp = MacroSampler(w, seed=0 + 1000)

uni, bi, tri = collections.Counter(), collections.Counter(), collections.Counter()
for _ in range(STEP0):
    X, M = samp.batch(BS)
    for row, m in zip(X, M):
        toks = [t for t in row if t != PAD]
        lo = int(np.argmax(m > 0)) if m.any() else len(toks)
        for i in range(max(lo, 2), len(toks)):  # only the positions the model is trained to predict
            a, b, c = toks[i - 2], toks[i - 1], toks[i]
            uni[c] += 1; bi[(b, c)] += 1; tri[(a, b, c)] += 1

def tables(scale):
    """Witten-Bell components with counts scaled by `scale` (more data, same distinct types)."""
    cu = {k: v * scale for k, v in uni.items()}
    cb_ctx, tb_ctx = collections.Counter(), collections.Counter()
    for (b, c), v in bi.items(): cb_ctx[b] += v * scale; tb_ctx[b] += 1
    ct_ctx, tt_ctx = collections.Counter(), collections.Counter()
    for (a, b, c), v in tri.items(): ct_ctx[(a, b)] += v * scale; tt_ctx[(a, b)] += 1
    N = sum(cu.values()); V = w.vocab_size
    def p_uni(c): return (cu.get(c, 0) + 1.0) / (N + V)  # add-one at the base
    def p_bi(b, c):
        T, C = tb_ctx.get(b, 0), cb_ctx.get(b, 0)
        if C == 0: return p_uni(c)
        return (bi.get((b, c), 0) * scale + T * p_uni(c)) / (C + T)
    def p_tri(a, b, c):
        T, C = tt_ctx.get((a, b), 0), ct_ctx.get((a, b), 0)
        if C == 0: return p_bi(b, c)
        return (tri.get((a, b, c), 0) * scale + T * p_bi(b, c)) / (C + T)
    return p_tri

items = pd.read_csv(os.path.join(H, "results", "XM3_macro_items.csv"))
gap = items[items.type == "gap"][["A", "B"]].values
rows = []
for s in STEPS:
    p_tri = tables(s / STEP0)
    inv, anynew = [], []
    for A, B in gap:
        q = w.mquery(A, B)
        def p_seq(seq):
            ctx, p = list(q), 1.0
            for t in seq:
                p *= p_tri(ctx[-2], ctx[-1], t); ctx.append(t)
            return p
        sol = w.solving_set(A, B)
        ps = sum(p_seq(w.def_tokens(c, m)) for c in sol for m in range(N_MACRO_SYM))
        pn = sum(p_seq(w.def_tokens(c, m)) for c in w.new for m in range(N_MACRO_SYM))
        inv.append(-np.log2(ps)); anynew.append(-np.log2(pn))
    rows.append(dict(step=s, inv=np.mean(inv), any_new=np.mean(anynew)))
    print(rows[-1], flush=True)
df = pd.DataFrame(rows); df.to_csv(os.path.join(H, "results", "ngram_invention.csv"), index=False)
d = np.diff(df.inv) / np.diff(np.log2(df.step))
print("bits per doubling of steps:", np.round(d, 2))
