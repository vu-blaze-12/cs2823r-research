"""Robust-gold filter: keep an item only if S*_lambda is unchanged under 3 priors and +/-0.05
changes to the r_i. Simulate a toy generator on the real date hierarchy and measure what the
filter removes."""
import numpy as np
from collections import Counter
from common import Dates

D = Dates()
rng = np.random.default_rng(0)
LEVS = ["day", "month", "year", "decade", "century"]
inv, Ilev, Qlev = {}, {}, {}
for L in LEVS:
    u, iv = np.unique(D.ids[L], return_inverse=True)
    inv[L] = iv
    Q = np.bincount(iv, weights=D.q)
    Qlev[L] = Q
    Ilev[L] = -np.log2(Q) / D.Hq
CLAIM_LEVS = ["day", "month", "year", "decade"]
ALPHA = 0.5
LAMS = [0.1, 0.25, 0.5, 1.0, 2.0]

yrs = D.year.astype(float)
q_up = (yrs - 1500.0); q_up /= q_up.sum()
q_dn = (2110.0 - yrs); q_dn /= q_dn.sum()

def ideal(post, lam):
    best, arg = 0.0, ("root", 0)
    for L in LEVS:
        P = np.bincount(inv[L], weights=post, minlength=len(Qlev[L]))
        es = P * (Ilev[L] + lam) - lam
        k = int(np.argmax(es))
        if es[k] > best + 1e-12:
            best, arg = es[k], (L, k)
    return arg

def factor(L, c, r):
    idx = inv[L]
    E = ALPHA * 0.5 * (np.abs(idx - c) == 1) + (1 - ALPHA) * Qlev[L][c]
    return r * (idx == c) + (1 - r) * E

def sample_claim(L, a, r):
    i = inv[L][a]
    if rng.random() < r:
        return i
    if rng.random() < ALPHA:
        j = i + rng.choice([-1, 1])
        return int(np.clip(j, 0, len(Qlev[L]) - 1))
    b = rng.choice(D.n, p=D.q)
    return inv[L][b]

def post_of(srcs, prior, dr=None):
    p = prior.copy()
    for k, (L, c, r) in enumerate(srcs):
        rr = r + (dr[k] if dr is not None else 0.0)
        p = p * factor(L, c, min(max(rr, 0.0), 1.0))
    return p / p.sum()

def make_item(kind):
    a = rng.choice(D.n, p=D.q)
    if kind == "T7":   # equally reliable independent year-level sources that disagree
        r = rng.choice([0.6, 0.7, 0.8])
        y = D.year[a]
        other = y + rng.choice([-1, 1]) * rng.integers(1, 3)
        yid = inv["year"][a]
        oid = yid + (other - y)
        if not 0 <= oid < len(Qlev["year"]):
            oid = yid - (other - y)
        return [("year", yid, r), ("year", oid, r)]
    n = rng.integers(2, 5)
    srcs = []
    for _ in range(n):
        L = rng.choice(CLAIM_LEVS)
        r = float(rng.choice(np.arange(0.5, 0.96, 0.05).round(2)))
        srcs.append((L, sample_claim(L, a, r), r))
    return srcs

def robust(srcs):
    base = [ideal(post_of(srcs, D.q), lam) for lam in LAMS]
    perts = [np.full(len(srcs), 0.05), np.full(len(srcs), -0.05)]
    for k in range(len(srcs)):
        for s in (0.05, -0.05):
            d = np.zeros(len(srcs)); d[k] = s; perts.append(d)
    variants = [post_of(srcs, qq) for qq in (q_up, q_dn)] + [post_of(srcs, D.q, d) for d in perts]
    for p in variants:
        if [ideal(p, lam) for lam in LAMS] != base:
            return False, base
    return True, base

rows = []
for kind, N in (("T7", 200), ("random", 400)):
    for _ in range(N):
        srcs = make_item(kind)
        keep, base = robust(srcs)
        n_distinct = len(set(base))
        lev_small = base[0][0]
        rows.append((kind, keep, n_distinct, lev_small, max(r for _, _, r in srcs)))

def rate(sel):
    sel = list(sel)
    return f"{np.mean([r[1] for r in sel]):.2f} (n={len(sel)})" if sel else "n/a"

print("survival rate overall:", rate(rows))
for kind in ("T7", "random"):
    print(f"[{kind}] survival:", rate(r for r in rows if r[0] == kind))
    print(f"   S* at lam=0.1 is a single year: survival", rate(r for r in rows if r[0] == kind and r[3] == "year"))
    print(f"   S* at lam=0.1 coarser than year:  survival",
          rate(r for r in rows if r[0] == kind and r[3] in ("decade", "century", "root")))
    for nd in sorted({r[2] for r in rows if r[0] == kind}):
        print(f"   #distinct S* over lambda grid = {nd}: survival", rate(r for r in rows if r[0] == kind and r[2] == nd))
before = Counter(r[3] for r in rows if r[0] == "random")
after = Counter(r[3] for r in rows if r[0] == "random" and r[1])
print("[random] level of S* at lam=0.1, before filter:", dict(before), " after:", dict(after))
print("items with some r_i >= 0.96 (r+0.05 > 1, perturbation undefined): see generator; "
      "here capped at 1. max r in T7 items:", max(r[4] for r in rows if r[0] == "T7"))
