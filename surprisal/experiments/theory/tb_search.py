"""Numerical checks for T-B (search with checkers).  CPU only, numpy.

N1  Needle-chain family F(s_1..s_L): every node at level l-1 has N_l children, G_l of them good
    (uniformly random labels), M uniform.  Monte-Carlo cost of several algorithms vs the bounds.
N2  Random Markov type-DAGs: commit recursion C(root) vs exact optimum of the discovered-set MDP,
    vs best single route and the sequential-cut lower bound.
N3  Hint value (checkable vs uncheckable) in F with two stages.
"""
import itertools, math, sys
import numpy as np

rng = np.random.default_rng(0)


# ----------------------------------------------------------------------------- N1
class Parent:
    """Lazy children of one node: N children, G good, labels drawn by deferred decisions
    (equivalent to a uniformly random G-subset)."""
    __slots__ = ("N", "G", "lab")

    def __init__(self, N, G):
        self.N, self.G, self.lab = N, G, {}

    def label(self, c):
        if c not in self.lab:
            seen = len(self.lab); gseen = sum(self.lab.values())
            p = (self.G - gseen) / (self.N - seen)
            self.lab[c] = bool(rng.random() < p)
        return self.lab[c]


def run_checkers_sampling(Ns, Gs):
    """Greedy sequential search with a checker at every level, sampling oracle."""
    cost = 0
    for N, G in zip(Ns, Gs):
        par = Parent(N, G)
        while True:
            cost += 1
            if par.label(int(rng.integers(N))):
                break
    return cost


def run_checkers_roundrobin(Ns, Gs):
    """A deliberately different (adaptive) policy: keep ALL good nodes found so far and cycle the
    oracle over them (shallow and deep alike).  Lower bound says it cannot beat sum 2^s."""
    L = len(Ns)
    good = [[Parent(Ns[0], Gs[0])]]  # good nodes per level, as Parent objects for their children
    cost, i = 0, 0
    flat = [(0, good[0][0])]
    found = set()
    while True:
        l, p = flat[i % len(flat)]; i += 1
        cost += 1
        c = int(rng.integers(p.N))
        if p.label(c) and (id(p), c) not in found:      # a NEW good child
            found.add((id(p), c))
            if l + 1 == L:
                return cost
            if len(good) <= l + 1:
                good.append([])
            q = Parent(Ns[l + 1], Gs[l + 1]); good[l + 1].append(q); flat.append((l + 1, q))


def run_checkers_write(Ns, Gs):
    """Write oracle: enumerate unseen children of the current good node (without replacement)."""
    cost = 0
    for N, G in zip(Ns, Gs):
        par = Parent(N, G)
        for c in rng.permutation(N):
            cost += 1
            if par.label(int(c)):
                break
    return cost


def run_outcome_bestofN(Ns, Gs):
    """Outcome-only best-of-N: fresh full trajectories; cost counted in trajectories."""
    p = np.prod([G / N for N, G in zip(Ns, Gs)])
    return int(rng.geometric(p))


def run_outcome_write(Ns, Gs):
    """Outcome-only with write oracle: enumerate leaves of a fresh random order (DFS) without
    repetition; cost in leaf checks.  Labels independent per parent => enumerate full tree lazily."""
    # exact equivalent: number of leaves until first good in a uniformly random order of a
    # tree with prod(N) leaves and prod(G) good leaves, DFS order also uniform-equivalent here.
    tot = int(np.prod(Ns)); good = int(np.prod(Gs))
    # position of first good among tot with `good` good, uniform random subset
    u = rng.permutation(tot)[:good]
    return int(u.min()) + 1


def N1(reps=4000):
    rows = []
    profiles = [((2, 2, 2, 2), (1, 1, 1, 1)), ((8, 2, 2), (1, 1, 1)), ((16, 4), (1, 1)),
                ((32, 2, 2, 2), (1, 1, 1, 1)), ((4, 4, 4), (1, 1, 1)), ((64, 1, 1, 1), (1, 1, 1, 1))]
    print("N1  needle-chain family: mean cost (MC, %d reps) vs bounds" % reps)
    print("profile s | sum2^s | seq | round-robin | write | lower(write) (2^a+1)/2 sum | 2^S | best-of-N | outcome-write | (2^S+1)/2")
    for Ns, Gs in profiles:
        s = [math.log2(N / G) for N, G in zip(Ns, Gs)]
        S = sum(s)
        a = np.mean([run_checkers_sampling(Ns, Gs) for _ in range(reps)])
        b = np.mean([run_checkers_roundrobin(Ns, Gs) for _ in range(reps)])
        c = np.mean([run_checkers_write(Ns, Gs) for _ in range(reps)])
        d = np.mean([run_outcome_bestofN(Ns, Gs) for _ in range(reps)])
        e = np.mean([run_outcome_write(Ns, Gs) for _ in range(min(reps, 1000))])
        lowW = sum((2 ** x + 1) / 2 for x in s)
        rows.append((s, sum(2 ** x for x in s), a, b, c, lowW, 2 ** S, d, e, (2 ** S + 1) / 2))
        print(f"{tuple(round(x,1) for x in s)} | {sum(2**x for x in s):.1f} | {a:.2f} | {b:.2f} | {c:.2f} | {lowW:.2f} | {2**S:.0f} | {d:.1f} | {e:.1f} | {(2**S+1)/2:.1f}")
    return rows


# ----------------------------------------------------------------------------- N2
def random_typedag(T, rng):
    """Types 0..T-1 in topological order; 0 = root, T-1 = target.  p[x, y] for y > x, plus dead mass."""
    P = np.zeros((T, T))
    for x in range(T - 1):
        k = rng.integers(1, min(3, T - 1 - x) + 1)
        ys = rng.choice(np.arange(x + 1, T), size=k, replace=False)
        w = rng.dirichlet(np.ones(k)) * 2.0 ** -rng.uniform(0, 5)  # total live mass in [1/32, 1]
        P[x, ys] = w
    return P


def commit_C(P):
    T = len(P); C = np.full(T, np.inf); C[T - 1] = 0.0
    for x in range(T - 2, -1, -1):
        ys = [y for y in range(T) if P[x, y] > 0 and np.isfinite(C[y])]
        ys.sort(key=lambda y: C[y])
        best = np.inf; num = 1.0; den = 0.0
        for y in ys:                      # optimal accepted set is a prefix in C-order
            num += P[x, y] * C[y]; den += P[x, y]
            best = min(best, num / den)
        C[x] = best
    return C


def mdp_opt(P):
    """Exact optimum over discovered-type sets (sampling oracle, all types observed)."""
    T = len(P); full = T - 1
    V = {}
    others = list(range(1, T - 1))
    # enumerate subsets containing root, in decreasing size
    subsets = []
    for r in range(len(others), -1, -1):
        for comb in itertools.combinations(others, r):
            subsets.append(frozenset((0,) + comb))
    def val(S):
        if full in S:
            return 0.0
        return V[S]
    for S in subsets:
        best = np.inf
        for v in S:
            num = 1.0; den = 0.0
            for y in range(T):
                if P[v, y] > 0 and y not in S:
                    vy = val(S | {y})
                    if not np.isfinite(vy):
                        continue          # moving into a dead set: never optimal, treat as stay
                    num += P[v, y] * vy; den += P[v, y]
            if den > 0:
                best = min(best, num / den)
        V[S] = best
    return V[frozenset((0,))]


def best_route(P):
    T = len(P); R = np.full(T, np.inf); R[T - 1] = 0
    for x in range(T - 2, -1, -1):
        for y in range(x + 1, T):
            if P[x, y] > 0:
                R[x] = min(R[x], 1 / P[x, y] + R[y])
    return R[0]


def simulate_commit(P, C, reps, rng):
    T = len(P); out = []
    for _ in range(reps):
        x, cost = 0, 0
        while x != T - 1:
            acc = [y for y in range(T) if P[x, y] > 0 and C[y] < C[x]]
            pa = P[x, acc]; tot = pa.sum()
            cost += rng.geometric(tot)
            x = acc[rng.choice(len(acc), p=pa / tot)]
        out.append(cost)
    return float(np.mean(out))


def N2(n_inst=300, T=9):
    rng2 = np.random.default_rng(1)
    gaps, ratios_route, sims, cut = [], [], [], []
    n = 0
    while n < n_inst:
        P = random_typedag(T, rng2)
        C = commit_C(P)
        if not np.isfinite(C[0]):
            continue
        n += 1
        opt = mdp_opt(P)
        gaps.append(abs(C[0] - opt) / opt)
        ratios_route.append(best_route(P) / opt)
        if n <= 40:
            sims.append(simulate_commit(P, C, 3000, rng2) / C[0])
    gaps, ratios_route = np.array(gaps), np.array(ratios_route)
    print(f"\nN2  {n_inst} random type-DAGs, T={T}:")
    print(f"   max |C(root) - OPT_MDP| / OPT = {gaps.max():.2e}")
    print(f"   best single route / OPT: median {np.median(ratios_route):.3f}, 90% {np.quantile(ratios_route,.9):.3f}, max {ratios_route.max():.2f}")
    print(f"   simulated commit policy / C(root), 40 instances x 3000 reps: mean {np.mean(sims):.3f}, range [{min(sims):.3f}, {max(sims):.3f}]")
    return gaps, ratios_route, sims


def N2_parallel():
    """R identical parallel routes of two stages (s, s2): route mixture adds first-stage rates."""
    print("\nN2b parallel routes, stage surprisals (s1, s2) per route, R routes:")
    print("R | s1 | s2 | best route 2^s1+2^s2 | OPT (=C) | 2^{S(X_any)} + 2^{s2}")
    for R, s1, s2 in [(1, 6, 2), (4, 6, 2), (16, 6, 2), (64, 6, 2), (4, 3, 6)]:
        T = R + 2; P = np.zeros((T, T))
        for r in range(R):
            P[0, 1 + r] = 2.0 ** -s1; P[1 + r, T - 1] = 2.0 ** -s2
        C = commit_C(P)
        opt = mdp_opt(P) if R <= 8 else C[0]
        print(f"{R} | {s1} | {s2} | {2**s1 + 2**s2:.1f} | {opt:.2f} | {2**(s1 - math.log2(R)) + 2**s2:.2f}")


# ----------------------------------------------------------------------------- N3
def N3():
    print("\nN3  value of revealing waypoint X (two stages, a = S(X|q), b = S(D|q,X), nu = 1)")
    print("a | b | checkable: log2((2^a+2^b)/2^b) | bound max(0,a-b)+1 | uncheckable: log2(2^{a+b}/2^b) = V | MC checkable | MC uncheckable")
    for a, b in [(6, 2), (2, 6), (4, 4), (8, 1), (1, 8), (3, 3)]:
        chk = math.log2((2 ** a + 2 ** b) / 2 ** b)
        reps = 4000
        Ns = (2 ** a, 2 ** b); Gs = (1, 1)
        before = np.mean([run_checkers_sampling(Ns, Gs) for _ in range(reps)])
        after = np.mean([run_checkers_sampling((2 ** b,), (1,)) for _ in range(reps)])
        bef_u = np.mean([run_outcome_bestofN(Ns, Gs) for _ in range(reps)])
        print(f"{a} | {b} | {chk:.3f} | {max(0, a - b) + 1} | {a} | {math.log2(before/after):.3f} | {math.log2(bef_u/after):.3f}")


if __name__ == "__main__":
    N1()
    N2()
    N2_parallel()
    N3()
