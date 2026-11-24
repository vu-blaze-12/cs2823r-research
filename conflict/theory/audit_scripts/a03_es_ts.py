"""E[TS|D] = ES; variance; where TS and ES must diverge (R2b convention, E3 protocol)."""
from fractions import Fraction as F
import itertools, random, math
import numpy as np
from common import Tiny, normalize, P_node, ES, ideal_set, fmt

LEAVES = list(range(8))
pairs = [frozenset([0, 1]), frozenset([2, 3]), frozenset([4, 5]), frozenset([6, 7])]
halves = [frozenset(range(4)), frozenset(range(4, 8))]
W = Tiny(LEAVES, pairs + halves)
ALPHA = F(1, 2)

def E(C, a):  # pair-level error pmf: near miss (adjacent pair) or q-draw
    i = next(k for k, N in enumerate(pairs) if a in N)
    nb = [j for j in (i - 1, i + 1) if 0 <= j < 4]
    p = (1 - ALPHA) * W.Q(C)
    if C in [pairs[j] for j in nb]:
        p += ALPHA / len(nb)
    return p

def lik(C, a, r):
    return r * (a in C) + (1 - r) * E(C, a)

def TS(S, a, lam):
    return W.I(S) if a in S else -lam

# ---- (a) identity, exact over posterior
lam = 0.7
post = normalize({a: W.q[a] * lik(pairs[1], a, F(3, 5)) * lik(pairs[2], a, F(3, 5)) for a in LEAVES})
worst = max(abs(sum(float(post[a]) * TS(S, a, lam) for a in LEAVES) - ES(W, post, S, lam)) for S in W.nodes)
print("(a) max_S |E[TS|D] - ES| =", worst)

# ---- (b) variance across simulated items
rng = random.Random(1)
ts, es = [], []
for _ in range(20000):
    a = rng.choices(LEAVES, weights=[float(W.q[x]) for x in LEAVES])[0]
    claims = []
    for r in (F(3, 5), F(3, 5)):
        pm = [float(lik(C, a, r)) for C in pairs]
        claims.append((rng.choices(pairs, weights=pm)[0], r))
    post = normalize({x: W.q[x] * math.prod(lik(C, x, r) for C, r in claims) for x in LEAVES})
    _, S = ideal_set(W, post, lam)
    S = S[0]
    ts.append(TS(S, a, lam)); es.append(ES(W, post, S, lam))
print("(b) mean TS %.4f  mean ES %.4f | var TS %.4f  var ES %.4f" % (np.mean(ts), np.mean(es), np.var(ts), np.var(es)))

# ---- (c) ES under a convention (R2b) that differs from the generator
r_gen, r_conv = (F(9, 10), F(6, 10)), (F(6, 10), F(9, 10))
C1, C2 = pairs[0], pairs[3]
pg = normalize({a: W.q[a] * lik(C1, a, r_gen[0]) * lik(C2, a, r_gen[1]) for a in LEAVES})
pc = normalize({a: W.q[a] * lik(C1, a, r_conv[0]) * lik(C2, a, r_conv[1]) for a in LEAVES})
print("(c) S=%s: E[TS|D] under generator = %.4f, ES under convention = %.4f"
      % (fmt(C1), ES(W, pg, C1, lam), ES(W, pc, C1, lam)))

# ---- (d) E3 protocol: copies of a source chosen BECAUSE it is wrong
r = F(3, 5)
joint = {}  # (C1, C2, copied_index) -> {a: prob}
for a in LEAVES:
    for Ca, Cb in itertools.product(pairs, repeat=2):
        p = W.q[a] * lik(Ca, a, r) * lik(Cb, a, r)
        wrong = [j for j, C in enumerate((Ca, Cb)) if a not in C]
        for j in wrong:   # pick a wrong source uniformly; items with no wrong source are excluded
            joint.setdefault((Ca, Cb, j), {}).setdefault(a, F(0))
            joint[(Ca, Cb, j)][a] += p / len(wrong)
Z = sum(sum(d.values()) for d in joint.values())
gap_TS_ES, mass_in_copied = F(0), F(0)
tot_ts, tot_es = 0.0, 0.0
for (Ca, Cb, j), d in joint.items():
    pD = sum(d.values()) / Z
    model_post = normalize({a: W.q[a] * lik(Ca, a, r) * lik(Cb, a, r) for a in LEAVES})  # c=1 copies add nothing
    true_post = normalize({a: d.get(a, F(0)) for a in LEAVES})
    _, S = ideal_set(W, model_post, lam); S = S[0]
    tot_es += float(pD) * ES(W, model_post, S, lam)
    tot_ts += float(pD) * sum(float(true_post[a]) * TS(S, a, lam) for a in LEAVES)
    Cj = (Ca, Cb)[j]
    mass_in_copied += pD * P_node(model_post, Cj)
print("(d) E3 protocol, lambda=%.1f: E[ES(S*)] = %.4f  vs  E[TS(S*)] = %.4f" % (lam, tot_es, tot_ts))
print("    model posterior mass on the copied claim, averaged: %.4f ; true conditional mass: 0" % float(mass_in_copied))

# ---- (d0) k = 0 arm: only the selection "item has >= 1 wrong source" (copied source not visible)
agg = {}
for (Ca, Cb, j), d in joint.items():
    for a, p in d.items():
        agg.setdefault((Ca, Cb), {}).setdefault(a, F(0))
        agg[(Ca, Cb)][a] += p
tot_ts0, tot_es0 = 0.0, 0.0
for (Ca, Cb), d in agg.items():
    pD = sum(d.values()) / Z
    model_post = normalize({a: W.q[a] * lik(Ca, a, r) * lik(Cb, a, r) for a in LEAVES})
    true_post = normalize({a: d.get(a, F(0)) for a in LEAVES})
    _, S = ideal_set(W, model_post, lam); S = S[0]
    tot_es0 += float(pD) * ES(W, model_post, S, lam)
    tot_ts0 += float(pD) * sum(float(true_post[a]) * TS(S, a, lam) for a in LEAVES)
print("(d0) k=0 arm with selection on '>=1 wrong source': E[ES(S*)] = %.4f vs E[TS(S*)] = %.4f" % (tot_es0, tot_ts0))
