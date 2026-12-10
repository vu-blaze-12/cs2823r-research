"""Goal 2: query-extrapolation horizon in a minimal log-linear model (CPU, numpy).

World = the synthetic graph world of experiments/synthetic (same seed/config as model M).
Policy: at state (x, B) choose one of x's b out-edges i with
        pi_theta(i | x, B) = softmax_i  theta[succ[x, i], B]          ("next node x target" features,
                                                                      shared across all x adjacent to y)
Corpus process P_*: uniform random shortest path (so P_*(i|x,B) ∝ nsp[succ[x,i], B] on shortest moves).
Training loss: exact expected cross-entropy of P_* derivations of the corpus queries (each query weight 1).
Plain full-batch gradient descent from theta = 0.

Logged along training: in-support trajectory KL(P_*||P_M|q) (corpus queries), off-support KL and
S(D_short|q) on held-out queries per k, ||theta||, and the closure test of Theorem Q.
Variant `--feat rf d`: theta in R^{d x d}, logit = phi(y)^T Theta phi(B) with random Gaussian phi (a
low-capacity, non-separable control)."""
import argparse, json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "synthetic"))
from world import World, WorldConfig
import torch

ap = argparse.ArgumentParser()
ap.add_argument("--feat", default="tab")
ap.add_argument("--d", type=int, default=16)
ap.add_argument("--lr", type=float, default=0.5)
ap.add_argument("--T", type=int, default=100000)
ap.add_argument("--out", default=None)
args = ap.parse_args()

ck = torch.load(os.path.join(HERE, "..", "synthetic", "ckpt", "M.pt"), map_location="cpu", weights_only=False)
W = World(WorldConfig(**ck["world_cfg"]))
n, b = W.cfg.n, W.cfg.b
dist, nsp, succ = W.dist, W.nsp.astype(float), W.succ
LOG2E = 1 / math.log(2)

# ---------------------------------------------------------------- training states (exact visitation)
acc = {}
for (A, B) in W.train_pairs:
    k = dist[A, B]
    xs = np.where((dist[A, :] + dist[:, B] == k) & (dist[:, B] >= 1))[0]
    for x in xs:
        acc[(x, B)] = acc.get((x, B), 0.0) + nsp[A, x] * nsp[x, B] / nsp[A, B] if x != A else acc.get((x, B), 0.0) + 1.0
# nsp[A, A] may be 0 or 1 depending on convention; handle A separately above
SX = np.array([s[0] for s in acc]); SB = np.array([s[1] for s in acc]); SW = np.array(list(acc.values()))
SY = succ[SX]                                         # (m, b)
dn = dist[SY, SB[:, None]]
ok = dn == (dist[SX, SB] - 1)[:, None]
Pst = np.where(ok, nsp[SY, SB[:, None]], 0.0); Pst /= Pst.sum(1, keepdims=True)
print(f"{len(W.train_pairs)} corpus queries, {len(SX)} training states, total weight {SW.sum():.0f}", flush=True)

# ---------------------------------------------------------------- parameterisation
if args.feat == "tab":
    theta = np.zeros((n, n))
    def logits(X, Bs):
        return theta[succ[X], Bs[:, None]]
    def grad(G):                                   # G: (m, b) dL/dlogit
        g = np.zeros_like(theta); np.add.at(g, (SY, np.repeat(SB[:, None], b, 1)), G); return g
else:
    rs = np.random.default_rng(1)
    phi = rs.standard_normal((n, args.d)) / math.sqrt(args.d)
    theta = np.zeros((args.d, args.d))
    def logits(X, Bs):
        return np.einsum("mbi,ij,mj->mb", phi[succ[X]], theta, phi[Bs])
    def grad(G):
        return np.einsum("mb,mbi,mj->ij", G, phi[SY], phi[SB])

def softmax(z):
    z = z - z.max(1, keepdims=True); e = np.exp(z); return e / e.sum(1, keepdims=True)

def policy_table(Bs):
    """pi(i | x, B) for all x, for each B in Bs: array (len(Bs), n, b)."""
    out = np.zeros((len(Bs), n, b))
    X = np.arange(n)
    for j, B in enumerate(Bs):
        out[j] = softmax(logits(X, np.full(n, B)))
    return out

def traj_stats(pairs, pol, Bindex):
    """Exact per-query KL(P_*||P_M) (bits, trajectory level) and S_M(D_short|q) (bits)."""
    KL, S = [], []
    for (A, B) in pairs:
        k = dist[A, B]; pt = pol[Bindex[B]]
        # P_* visitation and step-KL; P_M forward mass on shortest moves
        on = np.where(dist[A, :] + dist[:, B] == k)[0]
        order = on[np.argsort(dist[A, on])]
        vis = {A: 1.0}; fm = {A: 1.0}; kl = 0.0
        for x in order:
            if x == B: continue
            ys = succ[x]; good = dist[ys, B] == dist[x, B] - 1
            ps = np.where(good, nsp[ys, B], 0.0); ps /= ps.sum()
            pm = pt[x]
            v = vis.get(x, 0.0); f = fm.get(x, 0.0)
            m = ps > 0
            kl += v * np.sum(ps[m] * np.log2(ps[m] / np.maximum(pm[m], 1e-300)))
            for i in range(b):
                if good[i]:
                    y = ys[i]
                    vis[y] = vis.get(y, 0.0) + v * ps[i]
                    fm[y] = fm.get(y, 0.0) + f * pm[i]
        KL.append(kl); S.append(-math.log2(max(fm.get(B, 0.0), 1e-300)))
    return np.array(KL), np.array(S)

rng = np.random.default_rng(0)
tr_eval = [W.train_pairs[i] for i in rng.choice(len(W.train_pairs), 300, replace=False)]
test = {k: v for k, v in W.test_pairs.items()}
allB = sorted({B for _, B in tr_eval} | {B for v in test.values() for _, B in v})
Bindex = {B: j for j, B in enumerate(allB)}

def closure_has_path(A, B, pol_dir):
    """Does the max-margin closure (argmax set of the limit direction) contain a shortest A->B path?"""
    k = dist[A, B]; frontier = {A}
    for _ in range(k):
        nxt = set()
        for x in frontier:
            z = pol_dir(x, B); top = np.isclose(z, z.max(), atol=1e-9 * (1 + abs(z).max()))
            for i in range(b):
                y = succ[x, i]
                if top[i] and dist[y, B] == dist[x, B] - 1:
                    nxt.add(y)
        frontier = nxt
        if not frontier: return False
    return B in frontier

log = []
evals = sorted(set([0] + [int(round(10 ** e)) for e in np.arange(1, math.log10(args.T) + 1e-9, 0.25)]))
t0 = time.time(); prev_loss = np.inf
for t in range(args.T + 1):
    Z = logits(SX, SB); Pm = softmax(Z)
    if t in evals:
        m_ = Pst > 0; lr_ = np.zeros_like(Pst); lr_[m_] = Pst[m_] * np.log2(Pst[m_] / np.maximum(Pm[m_], 1e-300))
        loss_kl = float(np.sum(SW * lr_.sum(1)) / len(W.train_pairs))
        pol = policy_table(allB)
        kl_in, S_in = traj_stats(tr_eval, pol, Bindex)
        row = dict(t=t, norm=float(np.linalg.norm(theta)), inKL_per_query=loss_kl,
                   inKL_eval=float(kl_in.mean()), inS=float(S_in.mean()))
        for k, prs in test.items():
            kl, S = traj_stats(prs, pol, Bindex)
            row[f"KL_k{k}"] = float(kl.mean()); row[f"S_k{k}"] = float(S.mean())
            row[f"Smed_k{k}"] = float(np.median(S))
            if k >= 4:
                row[f"Sq_k{k}"] = S.tolist(); row[f"KLq_k{k}"] = kl.tolist()
        log.append(row)
        print(json.dumps({kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in row.items() if not isinstance(vv, list)}), f"{time.time()-t0:.0f}s", flush=True)
    if t == args.T // 100:
        theta_vearly = theta.copy()   # for the out-of-window closure test (review W3)
    if t == args.T // 10:
        theta_early = theta.copy()
    G = (Pm - Pst) * SW[:, None]
    theta -= args.lr * grad(G)

# ---------------------------------------------------------------- closure test at the end
np.save(os.path.join(HERE, f"ta_theta_{args.feat}.npy"), np.stack([theta_early, theta]))
np.save(os.path.join(HERE, f"ta_theta3_{args.feat}.npy"), np.stack([theta_vearly, theta_early, theta]))
dth = theta - theta_early            # diverging direction (removes the convergent data-subspace part)
if args.feat == "tab":
    pol_dir = lambda x, B: np.round(dth[succ[x], B] / (np.abs(dth).max() + 1e-12), 2)
else:
    pol_dir = lambda x, B: np.round(phi[succ[x]] @ dth @ phi[B] / (np.abs(dth).max() + 1e-12), 2)
pol = policy_table(allB)
res = []
inside_flags = {}
for k in [4, 5, 6]:
    inside_flags[k] = [bool(closure_has_path(A, B, pol_dir)) for (A, B) in test[k]]
for k in [5, 6]:
    for (A, B) in test[k]:
        inside = closure_has_path(A, B, pol_dir)
        res.append((k, A, B, inside))
# S at successive evals for the two classes: recompute S per query at the last two log points is costly;
# instead report the final S per class and S/||theta||
fin = {}
for k in [5, 6]:
    prs = [(A, B) for kk, A, B, _ in res if kk == k]
    inside = np.array([ins for kk, A, B, ins in res if kk == k])
    kl, S = traj_stats(prs, pol, Bindex)
    fin[k] = dict(n=len(prs), frac_outside=float(1 - inside.mean()),
                  S_outside_mean=float(S[~inside].mean()) if (~inside).any() else None,
                  S_inside_mean=float(S[inside].mean()),
                  S_outside_over_norm=float((S[~inside] / np.linalg.norm(theta)).mean()) if (~inside).any() else None)
print("closure test:", json.dumps(fin, indent=1))
out = args.out or os.path.join(HERE, f"ta_log_{args.feat}{'' if args.feat=='tab' else args.d}.json")
json.dump(dict(args=vars(args), log=log, closure=fin, inside=inside_flags), open(out, "w"))
