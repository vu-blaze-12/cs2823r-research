"""Pre-registered analysis for pilot 1 (pilot/PLAN.md). Run after collect.py:
   .venv/bin/python pilot/analyze.py
"""
import json, os, sys, itertools, math, collections
import numpy as np
from scipy.sparse import csr_matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "revealed"))
from items import posterior, Mmat, INFO, NAMES, MEMBERS, ALLOWED, YEARS
from lp import incoherence

IDX = {nm: j for j, nm in enumerate(NAMES)}
SM = csr_matrix(Mmat)
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold.json")))}
RAW = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "raw_responses.jsonl")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "analysis.json")
rows = [json.loads(l) for l in open(RAW)]
rows = [r for r in rows if r["audit_ok"]]


def es_all(P, lam):
    return (Mmat @ P) * (INFO + lam) - lam


def relation(j, ideal_ids):
    S = set(MEMBERS[j])
    if j in ideal_ids: return "ideal"
    rels = []
    for i in ideal_ids:
        T = set(MEMBERS[i])
        rels.append("overclaim" if S < T else "underclaim" if S > T else "misresolution" if not S & T else "other")
    for k in ("overclaim", "underclaim", "misresolution"):
        if k in rels: return k
    return rels[0]


def post_w(srcs, r, w, k):
    """sources[1] is the copied source; copies counted with weight w each (w=0 ideal, w=1 independent)."""
    s = [(srcs[0][0], r[0])] + [(srcs[1][0], r[1])]
    P = posterior(s)
    if k and w:
        P1 = posterior([(srcs[1][0], r[1])])  # single-source likelihood (prior uniform) ∝ likelihood
        P = P * P1 ** (w * k); P /= P.sum()
    return P


per = []
for r in rows:
    g = gold[r["id"]]
    P = posterior([tuple(s) for s in g["sources"]])
    v = es_all(P, g["lam"])
    A = ALLOWED[g["q"]]
    ideal_ids = [IDX[n] for n in g["ideal"]]
    rec = dict(id=r["id"], family=g["family"], item=g["item"], k=g["k"], lam=g["lam"], q=g["q"], node=r["node"])
    if r["node"] is None:
        rec.update(regret=float(v[A].max() - (-g["lam"])), relation="PARSE_FAIL", in_menu=False)
    else:
        j = IDX[r["node"]]
        inm = bool(j in set(A))
        # an answer outside the question's menu is invalid and scored as wrong (-lam), like a parse failure
        rec.update(regret=float(v[A].max() - (v[j] if inm else -g["lam"])), relation=relation(j, ideal_ids) if inm else "OFF_MENU", in_menu=inm)
    per.append(rec)

out = {"n": len(per), "by_family": {}, "batteries": {}, "copy_trend": {}, "tie_overclaim": {}}
for fam in ("TIE", "GAP", "COPY"):
    rs = [p for p in per if p["family"] == fam]
    out["by_family"][fam] = {"n": len(rs), "mean_regret": round(float(np.mean([p["regret"] for p in rs])), 4),
                             "relations": dict(collections.Counter(p["relation"] for p in rs)),
                             "out_of_menu": sum(not p["in_menu"] for p in rs)}

# batteries: one per (item, k)
GRID = np.linspace(0.01, 0.99, 50)
for key, grp in itertools.groupby(sorted(per, key=lambda p: (p["item"], p["k"])), key=lambda p: (p["item"], p["k"])):
    grp = [p for p in grp if p["node"] is not None and p["in_menu"]]
    if len(grp) < 2: continue
    g0 = gold[grp[0]["id"]]; srcs = [tuple(s) for s in g0["sources"]]
    bat = [(p["lam"], ALLOWED[p["q"]], IDX[p["node"]]) for p in grp]
    eps = incoherence(SM, INFO, bat)
    def mreg(P):
        return float(np.mean([es_all(P, lam)[A].max() - es_all(P, lam)[j] for lam, A, j in bat]))
    true_reg = mreg(posterior(srcs))
    wres = {}
    for w in ((0, 0.25, 0.5, 1.0) if key[1] else (0,)):
        best = min(mreg(post_w(srcs, (r0, r1), w, key[1])) for r0 in GRID for r1 in GRID)
        wres[str(w)] = round(best, 4)
    out["batteries"][f"{key[0]}-k{key[1]}"] = {"n_problems": len(bat), "true_regret": round(true_reg, 4),
                                               "charitable_regret_by_copy_weight": wres, "eps_free": round(eps, 4),
                                               "answers": {f"L{p['lam']}-{p['q']}": p["node"] for p in grp}}


def cochran_armitage(counts, totals, scores):
    N = sum(totals); R = sum(counts); pbar = R / N
    T = sum(s * (c - t * pbar) for s, c, t in zip(scores, counts, totals))
    V = pbar * (1 - pbar) * (sum(t * s * s for s, t in zip(scores, totals)) - sum(t * s for s, t in zip(scores, totals)) ** 2 / N)
    z = T / math.sqrt(V) if V > 0 else float("nan")
    return z, math.erfc(abs(z) / math.sqrt(2)) if V > 0 else float("nan")


cnts, tots = [], []
for k in (0, 2, 4):
    rs = [p for p in per if p["family"] == "COPY" and p["k"] == k]
    lean = 0
    for p in rs:
        if p["node"] is None: continue
        S = set(YEARS[MEMBERS[IDX[p["node"]]]])
        y1, y2 = (gold[p["id"]]["sources"][0][0], gold[p["id"]]["sources"][1][0])
        lean += (y2 in S) and (y1 not in S)
    cnts.append(lean); tots.append(len(rs))
    out["copy_trend"][f"k={k}"] = f"{lean}/{len(rs)} answers favour the copied claim"
z, pv = cochran_armitage(cnts, tots, [0, 2, 4])
out["copy_trend"]["cochran_armitage"] = {"z": round(z, 3), "p_two_sided": round(pv, 4)}
rs = [p for p in per if p["family"] == "TIE" and p["q"] == "year" and p["lam"] >= 1]
out["tie_overclaim"] = {"single_year_answers_at_lam>=1": f"{sum(p['node'] is not None and p['node'].isdigit() for p in rs)}/{len(rs)}"}
json.dump({"summary": out, "per_response": per}, open(OUT, "w"), indent=1)
print(json.dumps(out, indent=1))
