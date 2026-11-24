"""Theory-to-experiment bridge (review W1a): Theorem 8 / Corollary 9 in the CONCEPT world, exactly.

World: MacroWorld(MacroConfig(seed=0, p_train=0.5, n_known=18, full_explicit=True)), i.e. the XM3 world.
Decision modelled: the DEFINITION decision at the first reasoning step of query (A, B). Choices a in
{NONE} u {DEF c : c = 0..35}; the macro symbol m is marginalised out (P_* draws it uniformly and it does not
affect success), exactly as the transformer's p_def_solving sums over m.

Policy: pi_theta(a | A, B) = softmax_a theta . psi(A, B, a), all features binary.
  feat "aug" (main; (A1)-(A2) hold, checked below by solving the max-margin QP):
    psi(q, NONE) = e_N[bucket(d(A,B))]                                   (10: d = 1..8, >=9, unreachable)
    psi(q, c)    = e_C[c] + e_X[r_x(c)] + e_Y[r_y(c)] + e_D[bucket(d_c(A,B))]
                   with d_c = shortest A->B distance in the base graph plus c-edges (macro.cdist).
    e_X, e_Y are relation-level and shared by known and new concepts; e_D ("how far does c leave me") is a
    query x concept interaction shared by all concepts. Only e_C is concept-specific.
  feat "coarse" (ablation; (A1) fails, checked by LP): e_D is replaced by the coarse relation profile
    e_O[r_x] * 1[r_x in out-relations(A)] + e_I[r_y] * 1[r_y in in-relations(B)].
Targets: P_*'s DEF distribution on each corpus query, from macro.pstar_concepts (uniform over the known
  concepts of minimal augmented distance; NONE when d(A,B) <= K). Checked against macro.pstar_support.
Loss: mean over the 15 163 corpus queries (each weight 1, as MacroSampler draws them) of the exact CE.
  Optional label smoothing eps: target (1 - eps) P_* + eps / 37.
Training: full-batch GD from theta = 0, lr 0.35 (< 2/beta with beta <= max ||psi||^2 <= 5, so the loss
  decreases monotonically), 1e5 steps, logged on a log grid (10 points per decade).
Held-out items: the 30 gap / 30 macro (combinational) / 30 base items of results/XM3_macro_items.csv
  (identical to macro.mtest[type][:30]). Event D per item: gap -> solving set (new concepts with
  d_c <= K); macro -> P_*'s DEF set; base -> {NONE}. Bits_D = -log2 pi(D | q). For gap items this is the
  transformer's "invention bits". any-new bits = -log2 pi(new concepts | q).

Run:  ../../.venv/bin/python concept_loglinear.py            (CPU only, numpy/scipy; ~15 min)
Outputs: concept_loglinear.json, concept_loglinear.png
"""
import json, math, os, sys, time
import numpy as np, pandas as pd, scipy.sparse as sp
from scipy.optimize import linprog, minimize
from scipy.stats import spearmanr, pearsonr

HERE = os.path.dirname(os.path.abspath(__file__))
SYN = os.path.join(HERE, "..", "synthetic")
sys.path.insert(0, SYN)
from macro import MacroConfig, MacroWorld, N_MACRO_SYM  # noqa: E402

LOG2E = 1 / math.log(2)
LONG = "--long" in sys.argv          # extension: the main configuration run to 1e6 steps (same GD, longer)
T_MAX, LR = (1_000_000 if LONG else 100_000), 0.35
GRID = sorted({0} | {int(round(10 ** (k / 10))) for k in range(0, 10 * round(math.log10(T_MAX)) + 1)})
SAVE = [1000, 10000, 100000]

w = MacroWorld(MacroConfig(seed=0, p_train=0.5, n_known=18, full_explicit=True))
K, NC, NA = w.mcfg.K, len(w.concepts), len(w.concepts) + 1          # 36 concepts, 37 choices
RX = np.array([c[0] for c in w.concepts]); RY = np.array([c[1] for c in w.concepts]); R = w.cfg.R
NEW, KNOWN = np.array(w.new), np.array(w.known)
INREL = np.zeros((w.cfg.n, R), bool)
for x in range(w.cfg.n):
    for i, y in enumerate(w.succ[x]):
        INREL[y, w.rel[x, i]] = True
OUTREL = np.zeros((w.cfg.n, R), bool)
for x in range(w.cfg.n):
    OUTREL[x, w.rel[x]] = True


def bucket(d):
    d = np.asarray(d)
    return np.where(d < 0, 9, np.minimum(d, 9) - 1)


# ------------------------------------------------------------------ features
def layout(feat):
    names = [("N", 10), ("C", NC), ("X", R), ("Y", R)] + ([("D", 10)] if feat == "aug" else [("O", R), ("I", R)])
    off, o = {}, 0
    for nm, k in names:
        off[nm] = (o, k); o += k
    return off, o


def design(A, B, feat):
    """Sparse feature matrix, rows = (query, choice) with choice 0 = NONE, 1 + c = DEF c."""
    off, dim = layout(feat)
    A, B = np.asarray(A), np.asarray(B); n = len(A)
    rows, cols, vals = [], [], []
    base = np.arange(n) * NA
    rows.append(base); cols.append(off["N"][0] + bucket(w.dist[A, B])); vals.append(np.ones(n))
    for c in range(NC):
        r = base + 1 + c
        rows += [r, r, r]; cols += [np.full(n, off["C"][0] + c), np.full(n, off["X"][0] + RX[c]), np.full(n, off["Y"][0] + RY[c])]
        vals += [np.ones(n)] * 3
        if feat == "aug":
            rows.append(r); cols.append(off["D"][0] + bucket(w.cdist[c, A, B])); vals.append(np.ones(n))
        else:
            rows += [r, r]; cols += [np.full(n, off["O"][0] + RX[c]), np.full(n, off["I"][0] + RY[c])]
            vals += [OUTREL[A, RX[c]].astype(float), INREL[B, RY[c]].astype(float)]
    M = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n * NA, dim))
    M.eliminate_zeros()
    return M


def pstar_def(A, B):
    """P_*'s DEF distribution (37,) at query (A, B), from macro.pstar_concepts."""
    p = np.zeros(NA)
    cs = w.pstar_concepts(A, B)
    if cs:
        p[1 + np.array(cs)] = 1 / len(cs)
    else:
        p[0] = 1.0
    return p


def pstar_def_from_support(A, B):
    """Same, marginalised from the full trace distribution macro.pstar_support (independent check)."""
    p = np.zeros(NA)
    for pr, toks in w.pstar_support(A, B):
        if toks[0] == w.DEF:
            p[1 + (toks[2] - w.rtok(0)) * R + (toks[3] - w.rtok(0))] += pr
        else:
            p[0] += pr
    return p


# ------------------------------------------------------------------ data
TP = np.array(w.train_pairs)
P_TR = np.stack([pstar_def(a, b) for a, b in TP])
rng = np.random.default_rng(0)
chk = rng.choice(len(TP), 400, replace=False)
pstar_check_err = float(max(np.abs(pstar_def_from_support(*TP[i]) - P_TR[i]).max() for i in chk))

items = pd.read_csv(os.path.join(SYN, "results", "XM3_macro_items.csv"))[["type", "A", "B"]]
for t in ["base", "macro", "gap"]:
    assert items[items.type == t][["A", "B"]].values.tolist() == [list(x) for x in w.mtest[t][:30]]
IT_A, IT_B, IT_T = items.A.values, items.B.values, items.type.values
NI = len(items)
DSET = []
for a, b, t in zip(IT_A, IT_B, IT_T):
    if t == "gap":
        DSET.append(1 + np.array(w.solving_set(a, b)))
    elif t == "macro":
        DSET.append(1 + np.array(w.pstar_concepts(a, b)))
    else:
        DSET.append(np.array([0]))
GAP = np.where(IT_T == "gap")[0]; MAC = np.where(IT_T == "macro")[0]; BAS = np.where(IT_T == "base")[0]
item_pstar_err = float(max(np.abs(pstar_def_from_support(a, b) - pstar_def(a, b)).max() for a, b in zip(IT_A, IT_B)))
print(f"{len(TP)} corpus queries; P_* DEF check vs pstar_support: max err {pstar_check_err:.1e} (400 train), "
      f"{item_pstar_err:.1e} (90 items)", flush=True)


def dedupe(M, P):
    """Merge corpus queries with identical (features, target); returns design, targets, weights."""
    n = P.shape[0]
    Md = M.toarray().reshape(n, -1)
    key = np.concatenate([Md, P], 1)
    _, first, inv, cnt = np.unique(key, axis=0, return_index=True, return_inverse=True, return_counts=True)
    rows = (first[:, None] * NA + np.arange(NA)[None]).ravel()
    return M[rows], P[first], cnt.astype(float)


def softmax(Z):
    Z = Z - Z.max(1, keepdims=True); E = np.exp(Z); return E / E.sum(1, keepdims=True)


# ------------------------------------------------------------------ (A1): LP feasibility and the exact max-margin QP
def constraint_rows(M, P):
    """Rows psi(a0) - psi(b) (a0 = first support action, b off support) and psi(a) - psi(a0) (a in support)."""
    n = P.shape[0]
    D = M.toarray().reshape(n, NA, -1)
    ineq, eq = [], []
    for i in range(n):
        sup = np.nonzero(P[i] > 0)[0]; off = np.nonzero(P[i] == 0)[0]
        ineq.append(D[i, sup[0]][None] - D[i, off])
        if len(sup) > 1:
            eq.append(D[i, sup[1:]] - D[i, sup[0]][None])
    G = np.unique(np.concatenate(ineq), axis=0)
    E = np.unique(np.concatenate(eq), axis=0) if eq else np.zeros((0, D.shape[2]))
    return G, E


def separable_lp(G, E):
    """Max t s.t. G u >= t, E u = 0, -1 <= u <= 1. (A1) holds iff t* > 0."""
    d = G.shape[1]
    c = np.zeros(d + 1); c[-1] = -1
    A_ub = np.concatenate([-G, np.ones((len(G), 1))], 1)
    A_eq = np.concatenate([E, np.zeros((len(E), 1))], 1) if len(E) else None
    r = linprog(c, A_ub=A_ub, b_ub=np.zeros(len(G)), A_eq=A_eq, b_eq=np.zeros(len(E)) if len(E) else None,
                bounds=[(-1, 1)] * d + [(None, 1)], method="highs")
    return float(-r.fun)


def max_margin(G, E):
    """Exact hard-margin NTP-SVM:  min ||u||^2  s.t.  G u >= 1, E u = 0.
    Dual on the null space of E (L-BFGS-B), then an exact active-set polish by least norm."""
    if len(E):
        _, s, Vt = np.linalg.svd(E); rk = int((s > 1e-9).sum()); N = Vt[rk:].T
    else:
        N = np.eye(G.shape[1])
    H = G @ N
    f = lambda a: (0.5 * np.sum((H.T @ a) ** 2) - a.sum(), H @ (H.T @ a) - 1)
    r = minimize(f, np.full(len(H), 1e-3), jac=True, method="L-BFGS-B", bounds=[(0, None)] * len(H),
                 options=dict(maxiter=50000, ftol=1e-15, gtol=1e-12))
    u = N @ (H.T @ r.x)
    act = np.where(G @ u < 1 + 1e-4)[0]                       # polish: least-norm solution on the active set
    z, *_ = np.linalg.lstsq(H[act], np.ones(len(act)), rcond=None)
    u2 = N @ z
    if (G @ u2).min() > 1 - 1e-8 and np.linalg.norm(u2) <= np.linalg.norm(u) + 1e-6:
        u = u2
    alpha = r.x
    dual = float(alpha.sum() - 0.5 * np.sum((H.T @ alpha) ** 2))
    return u, dict(primal_half_norm2=float(0.5 * u @ u), dual_value=dual, min_margin=float((G @ u).min()), eq_resid=float(np.abs(E @ u).max()) if len(E) else 0.0,
                   n_active=int((G @ u < 1 + 1e-6).sum()), norm=float(np.linalg.norm(u)))


# ------------------------------------------------------------------ one training run
def run(feat, eps):
    M_all = design(TP[:, 0], TP[:, 1], feat)
    P = (1 - eps) * P_TR + eps / NA
    M, Pd, Wd = dedupe(M_all, P)
    Wd = Wd / len(TP)
    MT = M.T.tocsr()
    MI = design(IT_A, IT_B, feat)
    dim = M.shape[1]
    th = np.zeros(dim)
    Hstar = float(-(Wd * np.where(Pd > 0, Pd * np.log2(np.where(Pd > 0, Pd, 1)), 0).sum(1)).sum())
    log, thetas, t0 = [], {}, time.time()
    prev_loss = np.inf; monotone = True
    for t in range(T_MAX + 1):
        Z = (M @ th).reshape(-1, NA); Pm = softmax(Z)
        if t in GRID:
            lp = np.log2(np.maximum(Pm, 1e-300))
            loss = float(-(Wd * (Pd * lp).sum(1)).sum())
            monotone &= loss <= prev_loss + 1e-12; prev_loss = loss
            ZI = (MI @ th).reshape(NI, NA); PI = softmax(ZI)
            bitsD = np.array([-math.log2(max(PI[i, DSET[i]].sum(), 1e-300)) for i in range(NI)])
            anynew = -np.log2(np.maximum(PI[:, 1 + NEW].sum(1), 1e-300))
            pnone = PI[:, 0]
            gapm = np.array([ZI[i].max() - ZI[i, DSET[i]].max() for i in range(NI)])
            row = dict(t=t, norm=float(np.linalg.norm(th)), inKL_bits=loss - Hstar, loss_bits=loss,
                       max_train_logit_range=float((Z.max(1) - Z.min(1)).max()),
                       gap_inv=float(bitsD[GAP].mean()), gap_anynew=float(anynew[GAP].mean()),
                       macro_bits=float(bitsD[MAC].mean()), base_bits=float(bitsD[BAS].mean()),
                       gap_p_def=float((1 - pnone[GAP]).mean()),
                       bitsD=bitsD.tolist(), anynew=anynew.tolist(), marginD_nats=gapm.tolist())
            log.append(row); thetas[t] = th.tolist()
            if t in (0, 10, 100, 1000, 10000, 100000, 300000, 1000000):
                print(f"[{feat} eps={eps}] t={t:6d} |th|={row['norm']:.3f} inKL={row['inKL_bits']:.4f} gap_inv="
                      f"{row['gap_inv']:.3f} anynew={row['gap_anynew']:.3f} macro={row['macro_bits']:.4f} "
                      f"base={row['base_bits']:.4f}  {time.time()-t0:.0f}s", flush=True)
        G = (Pm - Pd) * Wd[:, None]
        th = th - LR * (MT @ G.ravel())
    grad_norm = float(np.linalg.norm(MT @ ((softmax((M @ th).reshape(-1, NA)) - Pd) * Wd[:, None]).ravel()))
    return dict(feat=feat, eps=eps, dim=dim, n_unique_states=int(len(Wd)), H_star_bits=Hstar,
                loss_monotone=bool(monotone), final_grad_norm=grad_norm, log=log, thetas=thetas), M, Pd


def fit_log(ts, ys):
    """y = a + b ln t;  returns b (per e-fold), bits per doubling b ln 2, R^2."""
    x = np.log(ts); b, a = np.polyfit(x, ys, 1); r2 = 1 - np.var(ys - (a + b * x)) / np.var(ys)
    return dict(slope_per_efold=float(b), per_doubling=float(b * math.log(2)), intercept=float(a), R2=float(r2))


def per_doubling(log, t1, t2, key, idx=None):
    r = {x["t"]: x for x in log}
    if idx is None:
        return (r[t2][key] - r[t1][key]) / math.log2(t2 / t1)
    return (np.array(r[t2][key])[idx] - np.array(r[t1][key])[idx]) / math.log2(t2 / t1)


def closure(th_dir, MI, tol):
    """A_v(q) = {a : v.psi(q,a) >= max - tol * scale}; scale = median over items of the v-logit range."""
    Z = (MI @ th_dir).reshape(NI, NA)
    scale = np.median(Z.max(1) - Z.min(1))
    top = Z >= Z.max(1, keepdims=True) - tol * scale
    excl = np.array([not top[i, DSET[i]].any() for i in range(NI)])
    gamma = np.array([Z[i].max() - Z[i, DSET[i]].max() for i in range(NI)])
    return excl, gamma, top


def prec_rec(pred, truth):
    tp = int((pred & truth).sum()); fp = int((pred & ~truth).sum()); fn = int((~pred & truth).sum())
    tn = int((~pred & ~truth).sum())
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, precision=tp / max(tp + fp, 1), recall=tp / max(tp + fn, 1),
                accuracy=(tp + tn) / len(pred))


def perm_spearman(x, y, n=20000, seed=0):
    if np.std(x) < 1e-9 or np.std(y) < 1e-9:
        return dict(rho=None, note="constant input: no ranking predicted", n=int(len(x)))
    rho = spearmanr(x, y).statistic
    r = np.random.default_rng(seed)
    null = np.array([spearmanr(x, r.permutation(y)).statistic for _ in range(n)])
    bs = []
    for _ in range(4000):
        i = r.integers(0, len(x), len(x)); s = spearmanr(x[i], y[i]).statistic
        if np.isfinite(s): bs.append(s)
    return dict(rho=float(rho), p_perm_two_sided=float((np.abs(null) >= abs(rho) - 1e-12).mean()),
                ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], n=int(len(x)))



# ------------------------------------------------------------------ post: 1e6 extension and coarse closure (adds to the json)
def post():
    J = json.load(open(os.path.join(HERE, "concept_loglinear.json")))
    A, runs = J["analysis"], J["runs"]
    MIa, MIc = design(IT_A, IT_B, "aug"), design(IT_A, IT_B, "coarse")
    P = {}
    lpath = os.path.join(HERE, "concept_loglinear_long.json")
    tr_rate = np.array(A["per_item"]["xm3_rate_1k_12k"])
    nsol = np.array(A["per_item"]["n_solving"], float)
    if os.path.exists(lpath):
        L = json.load(open(lpath)); lg = L["log"]; r = {x["t"]: x for x in lg}
        th = {int(k): np.array(v) for k, v in runs["main"]["thetas"].items()}
        excl, _, _ = closure(th[10000] - th[1000], MIa, 0.01)
        db = np.array(r[1000000]["bitsD"]) - np.array(r[100000]["bitsD"])
        rate6 = per_doubling(lg, 100000, 1000000, "bitsD", GAP)
        P["long_1e6"] = dict(
            identical_to_main_at_1e5=bool(abs(r[100000]["gap_inv"] - A["rates"]["gap_inv_min"]["at_1e5"]) < 1e-9),
            gap_inv={t: r[t]["gap_inv"] for t in (1000, 10000, 100000, 1000000)},
            norm={t: r[t]["norm"] for t in (10000, 100000, 1000000)},
            inKL_1e6=r[1000000]["inKL_bits"], macro_bits_1e6=r[1000000]["macro_bits"], base_bits_1e6=r[1000000]["base_bits"],
            per_doubling_windows={f"{a}-{b}": per_doubling(lg, a, b, "gap_inv") for a, b in
                                  [(1000, 10000), (10000, 100000), (100000, 1000000), (300000, 1000000)]},
            anynew_per_doubling_1e5_1e6=per_doubling(lg, 100000, 1000000, "gap_anynew"),
            macro_per_doubling_1e5_1e6=per_doubling(lg, 100000, 1000000, "macro_bits"),
            norm_slope_per_efold_1e5_1e6=(r[1000000]["norm"] - r[100000]["norm"]) / math.log(10),
            norm_slope_per_efold_1e4_1e5=(r[100000]["norm"] - r[10000]["norm"]) / math.log(10),
            gap_inv_fit_1e5_1e6=fit_log([x["t"] for x in lg if x["t"] >= 100000],
                                        [x["gap_inv"] for x in lg if x["t"] >= 100000]),
            closure_oow_vs_growth_1e5_1e6=dict(all90=prec_rec(excl, db > 0.05), n_grow=[int((db > 0.05)[I].sum()) for I in (GAP, MAC, BAS)]),
            per_item_rate_1e5_1e6=rate6.tolist(),
            rho_rate_1e5_1e6_vs_xm3_rate_1k_12k=perm_spearman(rate6, tr_rate),
            rho_rate_1e5_1e6_vs_nsolving=perm_spearman(rate6, nsol),
            per_item_rate_spread_1e5_1e6=[float(rate6.min()), float(rate6.max())],
            per_item_rate_spread_1e4_1e5=[float(np.min(A["per_item"]["model_rate_1e4_1e5"])), float(np.max(A["per_item"]["model_rate_1e4_1e5"]))])
    # per-item confound: the number of solving concepts drives both levels
    PI_ = A["per_item"]; ml, xl = np.array(PI_["model_inv_1e5"]), np.array(PI_["xm3_inv_12k"])
    mr, xr = np.array(PI_["model_rate_1e4_1e5"]), tr_rate
    X = np.c_[np.ones(len(nsol)), np.log(nsol)]
    res = lambda y: y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
    one = nsol == 1
    P["per_item_confound"] = dict(
        rho_nsolving_vs_xm3_level=perm_spearman(nsol, xl), rho_nsolving_vs_model_level=perm_spearman(nsol, ml),
        partial_level_given_log_nsolving=perm_spearman(res(ml), res(xl)),
        partial_rate_given_log_nsolving=perm_spearman(res(mr), res(xr)),
        one_solver_stratum_n=int(one.sum()),
        one_solver_level=perm_spearman(ml[one], xl[one]), one_solver_rate=perm_spearman(mr[one], xr[one]))
    co = runs["coarse"]; thc = {int(k): np.array(v) for k, v in co["thetas"].items()}; rc = {x["t"]: x for x in co["log"]}
    dbc = np.array(rc[100000]["bitsD"]) - np.array(rc[10000]["bitsD"])
    cc = {}
    for tol in (0.001, 0.01, 0.05):
        ex, _, _ = closure(thc[10000] - thc[1000], MIc, tol)
        cc[f"tol={tol}"] = dict(all90=prec_rec(ex, dbc > 0.05), n_excluded=[int(ex[I].sum()) for I in (GAP, MAC, BAS)])
    cc["n_grow"] = [int((dbc > 0.05)[I].sum()) for I in (GAP, MAC, BAS)]
    cc["per_doubling_windows"] = {f"{a}-{b}": per_doubling(co["log"], a, b, "gap_inv") for a, b in
                                  [(10, 100), (100, 1000), (1000, 10000), (10000, 100000)]}
    cc["anynew_per_doubling_1e4_1e5"] = per_doubling(co["log"], 10000, 100000, "gap_anynew")
    cc["norm_slope_per_efold_1e4_1e5"] = (rc[100000]["norm"] - rc[10000]["norm"]) / math.log(10)
    cc["gap_inv_fit_1e3_1e5"] = fit_log([x["t"] for x in co["log"] if x["t"] >= 1000], [x["gap_inv"] for x in co["log"] if x["t"] >= 1000])
    cc["per_item_rate_spread_1e4_1e5"] = [float(x) for x in np.percentile(per_doubling(co["log"], 10000, 100000, "bitsD", GAP), [0, 50, 100])]
    P["coarse_closure"] = cc
    A["post"] = P
    json.dump(J, open(os.path.join(HERE, "concept_loglinear.json"), "w"), indent=1)
    print(json.dumps(P, indent=1, default=float))


# ------------------------------------------------------------------ figure
def plot():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    J = json.load(open(os.path.join(HERE, "concept_loglinear.json")))
    A, runs = J["analysis"], J["runs"]
    lpath = os.path.join(HERE, "concept_loglinear_long.json")
    main_log = json.load(open(lpath))["log"] if os.path.exists(lpath) else runs["main"]["log"]
    BLUE, ORANGE, AQUA, GRAY, INK, MUTED = "#2a78d6", "#eb6834", "#1baf7a", "#8a8984", "#0b0b0b", "#52514e"
    plt.rcParams.update({"font.size": 8.5, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#b5b4ae", "axes.labelcolor": INK, "xtick.color": MUTED,
                         "ytick.color": MUTED, "axes.grid": True, "grid.color": "#e6e5e0", "grid.linewidth": 0.6})
    fig, ax = plt.subplots(2, 2, figsize=(11, 8))
    pos = lambda L: [x for x in L if x["t"] >= 1]
    # (a) bits vs step
    a = ax[0, 0]
    lg = pos(main_log); t = np.array([x["t"] for x in lg]); Bq = np.array([x["bitsD"] for x in lg])
    for i in GAP:
        a.plot(t, Bq[:, i], color=BLUE, lw=0.5, alpha=0.18)
    a.plot(t, [x["gap_inv"] for x in lg], color=BLUE, lw=2.2, label="gap items, invention bits (mean of 30; thin = items)")
    a.plot(t, [x["macro_bits"] for x in lg], color=AQUA, lw=2, label="combinational items, P$_*$'s DEF")
    a.plot(t, [x["base_bits"] for x in lg], color=GRAY, lw=1.4, label="base items, no DEF")
    L = pos(runs["ls05"]["log"])
    a.plot([x["t"] for x in L], [x["gap_inv"] for x in L], color=ORANGE, lw=2, ls="--", label="gap items, label smoothing 0.05")
    L = pos(runs["coarse"]["log"])
    a.plot([x["t"] for x in L], [x["gap_inv"] for x in L], color=INK, lw=1.4, ls="-.", label="gap items, coarse features ((A1) fails)")
    a.axvspan(1e3, 1e4, color="#e6e5e0", alpha=0.5, lw=0); a.text(3.2e3, 0.3, "v fit", ha="center", fontsize=7, color=MUTED)
    a.set_xscale("log"); a.set_ylim(0, 16); a.set_xlabel("full-batch GD steps t"); a.set_ylabel("bits = −log$_2$ π(D | q)")
    a.set_title("(a) Exact log-linear DEF policy, concept world", loc="left", fontsize=9.5)
    a.legend(fontsize=7, frameon=False, loc="upper left")
    # (b) rates
    b = ax[0, 1]; Bl = A["baselines"]
    mw = A.get("post", {}).get("long_1e6", {}).get("per_doubling_windows") or {}
    main_r = [A["rates"]["main_per_doubling_windows"][k] for k in ("100-1000", "1000-10000", "10000-100000")]
    if mw:
        main_r.append(mw["100000-1000000"])
    co_r = list(A["post"]["coarse_closure"]["per_doubling_windows"].values())[1:] if "post" in A else []
    groups = [("log-linear,\nmain", main_r, BLUE), ("label\nsmoothing", [A["label_smoothing"]["per_doubling_1e4_1e5"]], ORANGE),
              ("coarse\nfeatures", co_r, INK), ("counting\ntrigram", Bl["counting_per_doubling"], GRAY),
              ("XM3\ntransformer", Bl["xm3_per_doubling"], INK)]
    for k, (nm, ys, col) in enumerate(groups):
        xs = k + np.linspace(-0.2, 0.2, len(ys)) if len(ys) > 1 else [k]
        b.plot(xs, ys, "o-", color=col, ms=6, lw=1, mfc=col if k != 2 else "white")
    b.axhline(1.0, color=BLUE, lw=0.8, ls="--"); b.text(-0.45, 1.07, "û prediction (main): 1.0", color=MUTED, fontsize=7, ha="left")
    b.axhline(2.0, color=GRAY, lw=0.8, ls="--"); b.text(-0.45, 2.07, "counting: 2.0", color=MUTED, fontsize=7, ha="left")
    b.axhline(0, color="#b5b4ae", lw=0.6)
    b.set_xticks(range(len(groups))); b.set_xticklabels([g[0] for g in groups])
    b.set_ylabel("invention bits per doubling of steps"); b.grid(axis="x", visible=False)
    b.set_title("(b) Rate per window (left to right = later windows)", loc="left", fontsize=9.5)
    # (c) norm vs ln t
    c = ax[1, 0]
    for L, col, lab, ls in [(main_log, BLUE, "main (separable)", "-"), (runs["ls05"]["log"], ORANGE, "label smoothing 0.05", "--"),
                            (runs["coarse"]["log"], INK, "coarse ((A1) fails)", "-.")]:
        L = pos(L); c.plot([x["t"] for x in L], [x["norm"] for x in L], color=col, lw=2, ls=ls, label=lab)
    un = A["direction"]["uhat_norm"]; tt = np.array([1e4, t.max()])
    y0 = {x["t"]: x["norm"] for x in lg}[10000]
    c.plot(tt, y0 + un * np.log(tt / 1e4), color=MUTED, lw=1, ls=":", label=f"slope ‖û‖ = {un:.2f} per e-fold (asymptote)")
    c.set_xscale("log"); c.set_xlabel("full-batch GD steps t"); c.set_ylabel("‖θ_t‖"); c.legend(fontsize=7, frameon=False)
    c.set_title("(c) Parameter norm", loc="left", fontsize=9.5)
    # (d) per item
    d = ax[1, 1]; P = A["per_item"]
    x_, y_ = np.array(P["model_rate_1e4_1e5"]), np.array(P["xm3_rate_1k_12k"])
    ns = np.array(P["n_solving"])
    d.scatter(x_, y_, s=22 + 14 * ns, color=BLUE, edgecolor="white", linewidth=1.2, zorder=3)
    d.text(0.99, 0.01, "marker area ∝ number of solving concepts (1–5)", transform=d.transAxes, ha="right", va="bottom",
           fontsize=7, color=MUTED)
    rr = P["rho_model_rate_vs_xm3_rate_1k_12k"]
    d.set_xlabel("log-linear model: bits per doubling, t ∈ [10⁴, 10⁵]")
    d.set_ylabel("XM3 transformer: bits per doubling, 1k → 12k steps")
    d.set_title(f"(d) Per gap item: Spearman ρ = {rr['rho']:+.2f} (permutation p = {rr['p_perm_two_sided']:.2f})", loc="left", fontsize=9.5)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "concept_loglinear.png"), dpi=170)


# ------------------------------------------------------------------ main
if __name__ == "__main__" and LONG:
    res, _, _ = run("aug", 0.0)
    res.pop("thetas")
    json.dump(res, open(os.path.join(HERE, "concept_loglinear_long.json"), "w"))
    sys.exit()
if __name__ == "__main__" and "--post" in sys.argv:
    post(); plot(); sys.exit()
if __name__ == "__main__" and "--plot" in sys.argv:
    plot(); sys.exit()
if __name__ == "__main__":
    OUT = {"setup": dict(world="MacroWorld(seed=0, p_train=0.5, n_known=18, full_explicit=True)", K=K,
                         n_corpus_queries=int(len(TP)), lr=LR, T=T_MAX, grid=GRID,
                         known=[w.concepts[c] for c in w.known], new=[w.concepts[c] for c in w.new],
                         pstar_def_check_max_abs_err_train400=pstar_check_err,
                         pstar_def_check_max_abs_err_items=item_pstar_err,
                         gap_items=[[int(a), int(b), int(w.dist[a, b]), [w.concepts[c - 1] for c in DSET[i]]]
                                    for i, (a, b) in enumerate(zip(IT_A, IT_B)) if IT_T[i] == "gap"])}
    runs = {}
    for name, feat, eps in [("main", "aug", 0.0), ("ls05", "aug", 0.05), ("coarse", "coarse", 0.0)]:
        res, M, Pd = run(feat, eps)
        runs[name] = res
        if eps == 0:
            G, E = constraint_rows(M, Pd)
            res["A1_lp_margin"] = separable_lp(G, E)
            res["A1_holds"] = res["A1_lp_margin"] > 1e-7
            res["A1_rows"] = [int(len(G)), int(len(E))]
            if res["A1_holds"]:
                u, info = max_margin(G, E)
                res["maxmargin"] = info; res["u_hat"] = u.tolist()
            print(f"[{name}] (A1) LP margin {res['A1_lp_margin']:.4g}; rows {res['A1_rows']}; "
                  f"{res.get('maxmargin')}", flush=True)
    OUT["runs"] = {k: {kk: vv for kk, vv in v.items()} for k, v in runs.items()}

    # ---------------- analysis
    A = {}
    MIa = design(IT_A, IT_B, "aug")
    lg = runs["main"]["log"]; th = {int(k): np.array(v) for k, v in runs["main"]["thetas"].items()}
    r = {x["t"]: x for x in lg}
    v_oow = th[10000] - th[1000]
    uh = np.array(runs["main"]["u_hat"])
    A["direction"] = dict(
        cos_v_oow_uhat=float(v_oow @ uh / np.linalg.norm(v_oow) / np.linalg.norm(uh)),
        cos_late_uhat=float((th[100000] - th[10000]) @ uh / np.linalg.norm(th[100000] - th[10000]) / np.linalg.norm(uh)),
        cos_theta_uhat=float(th[100000] @ uh / np.linalg.norm(th[100000]) / np.linalg.norm(uh)),
        norm_fit_1e3_1e5=fit_log([t for t in GRID if 1000 <= t], [r[t]["norm"] for t in GRID if 1000 <= t]),
        uhat_norm=float(np.linalg.norm(uh)),
        note="Soudry-type asymptotics predict theta_t ~ u_hat ln t + rho, i.e. d||theta||/d ln t -> ||u_hat||.")
    # closure tests
    dbits = np.array(r[100000]["bitsD"]) - np.array(r[10000]["bitsD"])
    grows = dbits > 0.05
    ct = {}
    for tol in [0.001, 0.01, 0.05]:
        excl, gam, _ = closure(v_oow, MIa, tol)
        ct[f"tol={tol}"] = dict(all90=prec_rec(excl, grows), gap_only=prec_rec(excl[GAP], grows[GAP]),
                                n_excluded_gap=int(excl[GAP].sum()), n_excluded_macro=int(excl[MAC].sum()),
                                n_excluded_base=int(excl[BAS].sum()),
                                n_grow_gap=int(grows[GAP].sum()), n_grow_macro=int(grows[MAC].sum()),
                                n_grow_base=int(grows[BAS].sum()))
    excl_u, gam_u, top_u = closure(uh, MIa, 1e-6)
    ct["exact_uhat"] = dict(all90=prec_rec(excl_u, grows), gap_only=prec_rec(excl_u[GAP], grows[GAP]),
                            n_excluded_gap=int(excl_u[GAP].sum()), n_excluded_macro=int(excl_u[MAC].sum()),
                            n_excluded_base=int(excl_u[BAS].sum()),
                            gamma_uhat_gap=gam_u[GAP].tolist(), gamma_uhat_macro=gam_u[MAC].tolist(),
                            gamma_uhat_base=gam_u[BAS].tolist())
    ct["mean_dbits_1e4_1e5"] = dict(gap=float(dbits[GAP].mean()), macro=float(dbits[MAC].mean()),
                                    base=float(dbits[BAS].mean()))
    A["closure_test"] = ct
    # why excluded: decomposition of u_hat at gap items
    off, _ = layout("aug")
    sc = lambda u, c: u[off["C"][0] + c] + u[off["X"][0] + RX[c]] + u[off["Y"][0] + RY[c]]
    uD = uh[off["D"][0]:off["D"][0] + 10]; uN = uh[off["N"][0]:off["N"][0] + 10]
    A["why"] = dict(
        u_identity_known=[float(sc(uh, c)) for c in KNOWN], u_identity_new=[float(sc(uh, c)) for c in NEW],
        u_D_by_augdist=uD.tolist(), u_N_by_basedist=uN.tolist(),
        uhat_onehot_new=[float(uh[off["C"][0] + c]) for c in NEW], uhat_onehot_known=[float(uh[off["C"][0] + c]) for c in KNOWN],
        uhat_X=uh[off["X"][0]:off["X"][0] + R].tolist(), uhat_Y=uh[off["Y"][0]:off["Y"][0] + R].tolist())
    # which training constraints bind each new concept: min over corpus queries of u.(psi(sup) - psi(new c))
    Mtr = design(TP[:, 0], TP[:, 1], "aug"); Ztr = (Mtr @ uh).reshape(-1, NA)
    supz = np.array([Ztr[i, P_TR[i] > 0].max() for i in range(len(TP))])
    marg_new = supz[:, None] - Ztr[:, 1 + NEW]
    A["why"]["new_concept_min_train_margin"] = marg_new.min(0).tolist()
    aug_tr = w.cdist[:, TP[:, 0], TP[:, 1]]
    kmin = np.where(aug_tr[KNOWN] < 0, 99, aug_tr[KNOWN]).min(0)
    useful = (aug_tr[NEW] >= 0) & (aug_tr[NEW] <= K) & (P_TR[:, 0] == 0)[None] & (aug_tr[NEW] <= kmin[None])
    A["why"]["n_corpus_queries_where_new_c_is_at_least_as_short_as_Pstar_choice"] = useful.sum(1).tolist()
    # rates
    gap_t = [t for t in GRID if t >= 1000]
    A["rates"] = dict(
        main_gap_inv_fit_1e3_1e5=fit_log(gap_t, [r[t]["gap_inv"] for t in gap_t]),
        main_gap_inv_fit_1e4_1e5=fit_log([t for t in GRID if t >= 10000], [r[t]["gap_inv"] for t in GRID if t >= 10000]),
        main_gap_anynew_fit_1e3_1e5=fit_log(gap_t, [r[t]["gap_anynew"] for t in gap_t]),
        main_per_doubling_windows={f"{a}-{b}": per_doubling(lg, a, b, "gap_inv")
                                   for a, b in [(1, 10), (10, 100), (100, 1000), (1000, 10000), (10000, 100000)]},
        main_anynew_per_doubling_windows={f"{a}-{b}": per_doubling(lg, a, b, "gap_anynew")
                                          for a, b in [(100, 1000), (1000, 10000), (10000, 100000)]},
        main_macro_per_doubling_1e4_1e5=per_doubling(lg, 10000, 100000, "macro_bits"),
        main_base_per_doubling_1e4_1e5=per_doubling(lg, 10000, 100000, "base_bits"),
        predicted_asymptotic_gap_per_doubling_mean=float(np.mean(gam_u[GAP])),
        note="Asymptotically bits_D per doubling of t -> gamma_uhat(q) (logit gap of the margin-1 SVM u_hat).")
    # min over time of gap invention (U shape?)
    gi = np.array([x["gap_inv"] for x in lg]); A["rates"]["gap_inv_min"] = dict(t=int(lg[int(gi.argmin())]["t"]), bits=float(gi.min()),
                                                                                at_t0=float(gi[0]), at_1e5=float(gi[-1]))
    ngram = pd.read_csv(os.path.join(SYN, "results", "ngram_invention.csv"))
    xm3 = pd.read_csv(os.path.join(SYN, "results", "E2_horizon_XM3.csv"))
    A["baselines"] = dict(
        counting_per_doubling=[float(x) for x in np.diff(ngram.inv) / np.diff(np.log2(ngram.step))],
        counting_fit=fit_log(ngram.step.values, ngram.inv.values),
        xm3_per_doubling=[float(x) for x in np.diff(xm3.inv) / np.diff(np.log2(xm3.step))],
        xm3_fit_500_12k=fit_log(xm3.step.values, xm3.inv.values),
        xm3_steps=xm3.step.tolist(), xm3_inv=xm3.inv.tolist(), counting_inv=ngram.inv.tolist())
    # per-item correlation with the transformer
    def xm3_inv(step):
        f = os.path.join(SYN, "results", "XM3_macro_items.csv" if step == 12000 else f"XM3_s{step}_macro_items.csv")
        d = pd.read_csv(f); g = d[d.type == "gap"]
        assert (g.A.values == IT_A[GAP]).all() and (g.B.values == IT_B[GAP]).all()
        return -np.log2(g.p_def_solving.values), -np.log2(g.p_def_new.values)
    tinv = {s: xm3_inv(s) for s in [500, 1000, 2000, 4000, 8000, 12000]}
    tr_rate = (tinv[12000][0] - tinv[1000][0]) / math.log2(12)
    tr_rate500 = (tinv[12000][0] - tinv[500][0]) / math.log2(24)
    tr_rate_late = (tinv[12000][0] - tinv[4000][0]) / math.log2(3)
    tr_new_rate = (tinv[12000][1] - tinv[1000][1]) / math.log2(12)
    my_rate = per_doubling(lg, 10000, 100000, "bitsD", GAP)
    my_rate_mid = per_doubling(lg, 1000, 10000, "bitsD", GAP)
    my_new_rate = per_doubling(lg, 10000, 100000, "anynew", GAP)
    nsol = np.array([len(DSET[i]) for i in GAP])
    A["per_item"] = dict(
        model_rate_1e4_1e5=my_rate.tolist(), model_rate_1e3_1e4=my_rate_mid.tolist(), gamma_uhat=gam_u[GAP].tolist(),
        model_inv_1e5=np.array(r[100000]["bitsD"])[GAP].tolist(), n_solving=nsol.tolist(),
        xm3_rate_1k_12k=tr_rate.tolist(), xm3_inv_12k=tinv[12000][0].tolist(),
        rho_model_rate_vs_xm3_rate_1k_12k=perm_spearman(my_rate, tr_rate),
        rho_model_rate_vs_xm3_rate_500_12k=perm_spearman(my_rate, tr_rate500),
        rho_model_rate_vs_xm3_rate_4k_12k=perm_spearman(my_rate, tr_rate_late),
        rho_gamma_uhat_vs_xm3_rate_1k_12k=perm_spearman(gam_u[GAP], tr_rate),
        rho_model_anynew_rate_vs_xm3_anynew_rate=perm_spearman(my_new_rate, tr_new_rate),
        rho_model_level_1e5_vs_xm3_level_12k=perm_spearman(np.array(r[100000]["bitsD"])[GAP], tinv[12000][0]),
        rho_nsolving_vs_xm3_rate=perm_spearman(nsol.astype(float), tr_rate),
        rho_nsolving_vs_model_rate=perm_spearman(nsol.astype(float), my_rate),
        pearson_model_rate_vs_xm3_rate=float(pearsonr(my_rate, tr_rate).statistic))
    # label smoothing control
    ls = runs["ls05"]; rl = {x["t"]: x for x in ls["log"]}
    A["label_smoothing"] = dict(
        norm={t: rl[t]["norm"] for t in (100, 1000, 10000, 100000)},
        gap_inv={t: rl[t]["gap_inv"] for t in (10, 100, 1000, 10000, 100000)},
        per_doubling_1e4_1e5=per_doubling(ls["log"], 10000, 100000, "gap_inv"),
        max_item_change_1e4_1e5=float(np.abs(np.array(rl[100000]["bitsD"]) - np.array(rl[10000]["bitsD"])).max()),
        theta_change_1e4_1e5=float(np.linalg.norm(np.array(ls["thetas"][100000]) - np.array(ls["thetas"][10000]))),
        final_grad_norm=ls["final_grad_norm"],
        max_train_logit_range=rl[100000]["max_train_logit_range"],
        realizable_logit_bound=float(math.log((1 - 0.05 + 0.05 / NA) / (0.05 / NA))),
        max_gap_item_margin_nats=float(np.max(np.array(rl[100000]["marginD_nats"])[GAP])),
        main_max_train_logit_range_1e5=r[100000]["max_train_logit_range"])
    # coarse ablation
    co = runs["coarse"]; rc = {x["t"]: x for x in co["log"]}
    A["coarse"] = dict(A1_lp_margin=co["A1_lp_margin"], inKL_1e5=rc[100000]["inKL_bits"],
                       norm={t: rc[t]["norm"] for t in (1000, 10000, 100000)},
                       gap_inv={t: rc[t]["gap_inv"] for t in (0, 100, 1000, 10000, 100000)},
                       per_doubling_1e4_1e5=per_doubling(co["log"], 10000, 100000, "gap_inv"),
                       macro_bits={t: rc[t]["macro_bits"] for t in (1000, 10000, 100000)},
                       rho_rate_vs_xm3=perm_spearman(per_doubling(co["log"], 10000, 100000, "bitsD", GAP), tr_rate))
    OUT["analysis"] = A
    json.dump(OUT, open(os.path.join(HERE, "concept_loglinear.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in A.items() if k != "per_item"}, indent=1, default=float)[:6000])
    print(json.dumps({k: v for k, v in A["per_item"].items() if k.startswith("rho") or k.startswith("pearson")}, indent=1))
    post()
    plot()
