"""Revealed-belief LP (theory/NOTES.md §3).

A hierarchy is given as `members`: a list of integer arrays (leaf indices of each node), and `info`: I(N) per node.
A battery is a list of problems (lam, allowed_node_ids, chosen_node_id) that share one belief.

incoherence(...) returns eps* = min_P mean_k [max_{N in A_k} ES_k(N;P) - ES_k(S_k;P)] and the minimising P.
eps* = 0 iff the battery is rationalizable; for every belief P~ the battery's mean regret under P~ is >= eps*.
"""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix, csr_matrix


def node_matrix(members, n_leaves):
    """Sparse 0/1 matrix M with M[N, a] = 1 iff leaf a is in node N, so P(N) = M @ P."""
    M = lil_matrix((len(members), n_leaves))
    for j, m in enumerate(members):
        M[j, m] = 1.0
    return csr_matrix(M)


def es(P, M, info, lam):
    """Expected score of every node under belief P."""
    return (M @ P) * (info + lam) - lam


def incoherence(M, info, battery, return_P=False):
    n = M.shape[1]
    K = len(battery)
    rows, b = [], []
    for k, (lam, allowed, chosen) in enumerate(battery):
        for N in allowed:
            if N == chosen:
                continue
            # (I_N+lam) P(N) - (I_S+lam) P(S) - t_k <= 0
            r = M[N].toarray().ravel() * (info[N] + lam) - M[chosen].toarray().ravel() * (info[chosen] + lam)
            t = np.zeros(K); t[k] = -1.0
            rows.append(np.concatenate([r, t])); b.append(0.0)
    A_ub = np.array(rows) if rows else None
    c = np.concatenate([np.zeros(n), np.full(K, 1.0 / K)])
    A_eq = np.concatenate([np.ones(n), np.zeros(K)])[None, :]
    res = linprog(c, A_ub=A_ub, b_ub=np.array(b) if rows else None, A_eq=A_eq, b_eq=[1.0],
                  bounds=[(0, None)] * (n + K), method="highs")
    assert res.status == 0, res.message
    eps = max(0.0, res.fun)
    return (eps, res.x[:n]) if return_P else eps


def mean_regret(P, M, info, battery):
    out = []
    for lam, allowed, chosen in battery:
        v = es(P, M, info, lam)
        out.append(v[list(allowed)].max() - v[chosen])
    return float(np.mean(out))
