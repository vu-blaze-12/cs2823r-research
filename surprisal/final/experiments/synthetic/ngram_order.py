# Order sweep of the Witten-Bell counting baseline (audit; mirrors ngram_baseline.py, generalised to order n)
import os, sys, collections, numpy as np, pandas as pd
H="/Users/aaron/Desktop/CS 2823r/surprisal/experiments/synthetic"; sys.path.insert(0,H)
from macro import MacroConfig, MacroWorld, MacroSampler, N_MACRO_SYM
from world import PAD
BS, STEP0, STEPS = 256, 500, [500,1000,2000,4000,8000,12000]
NMAX=int(sys.argv[1]) if len(sys.argv)>1 else 6
w = MacroWorld(MacroConfig(seed=0, p_train=0.5, n_known=18, full_explicit=True))
samp = MacroSampler(w, seed=1000)
cnt=[collections.Counter() for _ in range(NMAX+1)]  # cnt[k][(ctx tuple len k-1, tok)]
for _ in range(STEP0):
    X,M=samp.batch(BS)
    for row,m in zip(X,M):
        toks=[t for t in row if t!=PAD]
        lo=int(np.argmax(m>0)) if m.any() else len(toks)
        for i in range(max(lo,2),len(toks)):
            for k in range(1,NMAX+1):
                if i-(k-1)<0: break
                cnt[k][(tuple(toks[i-k+1:i]),toks[i])]+=1
ctxC=[collections.Counter() for _ in range(NMAX+1)]; ctxT=[collections.Counter() for _ in range(NMAX+1)]
for k in range(1,NMAX+1):
    for (c,t),v in cnt[k].items(): ctxC[k][c]+=v; ctxT[k][c]+=1
V=w.vocab_size; N1=sum(cnt[1].values())
items=pd.read_csv(os.path.join(H,"results","XM3_macro_items.csv")); gap=items[items.type=="gap"][["A","B"]].values
OUT=[]
for n in range(2,NMAX+1):
    res=[]
    for s in STEPS:
        sc=s/STEP0
        def p(ctx,t,k):
            if k==1: return (cnt[1].get(((),t),0)*sc+1.0)/(N1*sc+V)
            c=tuple(ctx[-(k-1):]); C=ctxC[k].get(c,0)
            if C==0: return p(ctx,t,k-1)
            T=ctxT[k][c]
            return (cnt[k].get((c,t),0)*sc+T*p(ctx,t,k-1))/(C*sc+T)
        inv=[]
        for A,B in gap:
            q=w.mquery(A,B)
            def pseq(seq):
                ctx,pp=list(q),1.0
                for t in seq: pp*=p(ctx,t,n); ctx.append(t)
                return pp
            ps=sum(pseq(w.def_tokens(c,m)) for c in w.solving_set(A,B) for m in range(N_MACRO_SYM))
            inv.append(-np.log2(ps))
        res.append(np.mean(inv))
    rates=np.diff(res)/np.diff(np.log2(STEPS))
    print(f"order {n}: inv {np.round(res,2)} rate/doubling {np.round(rates,2)}",flush=True)
    OUT += [dict(order=n, step=st, inv_bits=r) for st, r in zip(STEPS, res)]
pd.DataFrame(OUT).to_csv(os.path.join(H,"results","ngram_order_sweep.csv"), index=False)
