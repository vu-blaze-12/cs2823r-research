"""Pre-registered analysis for pilot 2 (pilot2/PLAN.md). Run after:
   ../.venv/bin/python -I ../pilot/collect.py <subagents_dir> prompts.json raw_responses.jsonl
"""
import json, os, sys, itertools, collections
import numpy as np
from scipy.sparse import csr_matrix
from scipy.stats import fisher_exact
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot")); sys.path.insert(0, os.path.join(HERE, "..", "revealed"))
from items import posterior, Mmat, INFO, NAMES, MEMBERS, ALLOWED, YEARS
from lp import incoherence

IDX = {nm: j for j, nm in enumerate(NAMES)}
SM = csr_matrix(Mmat)
design = {d["id"]: d for d in json.load(open(os.path.join(HERE, "design.json")))}
RAW = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "raw_responses.jsonl")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "analysis.json")
rows = [json.loads(l) for l in open(RAW)]
n_all = len(rows)
rows = [r for r in rows if r["audit_ok"]]
GRID = np.linspace(0.01, 0.99, 40)
WS = (0, 0.25, 0.5, 1.0)


def es_all(P, lam):
    return (Mmat @ P) * (INFO + lam) - lam


def post(sources, rtype, w):
    """Independent non-copy sources with per-type reliability; 'copy' docs count with weight w."""
    P = np.ones(len(YEARS))
    for t, y in sources:
        if t == "copy":
            if w:
                P = P * posterior([(y, rtype["paper"])]) ** w
        else:
            P = P * posterior([(y, rtype[t])])
    return P / P.sum()


def favours_y2(node, d):
    if node is None or d["family"] != "COPY": return False
    S = set(YEARS[MEMBERS[IDX[node]]]); y1, y2 = d["sources"][0][1], d["sources"][1][1]
    return (y2 in S) and (y1 not in S)


# assign sample index per id (transcripts are exchangeable)
seen = collections.Counter()
for r in sorted(rows, key=lambda r: (r["id"], r["transcript"])):
    seen[r["id"]] += 1; r["sample"] = seen[r["id"]]

off_menu = sum(1 for r in rows if r["node"] is not None and IDX[r["node"]] not in set(ALLOWED[design[r["id"]]["q"]]))
out = {"n_transcripts": n_all, "off_menu": off_menu, "n_audit_ok": len(rows), "parse_fail_handback": sum(r["node"] is None for r in rows),
       "parse_fail_visible": sum(r.get("visible_parsed") is None for r in rows), "cells": {}, "batteries": {}, "tests": {}}
# descriptive answers per cell
for cid, d in design.items():
    out["cells"][cid] = [r["node"] for r in rows if r["id"] == cid]

# batteries: (item, arm, k, sample)
key = lambda r: (design[r["id"]]["item"], design[r["id"]]["arm"], design[r["id"]]["k"], r["sample"])
for bk, grp in itertools.groupby(sorted(rows, key=key), key=key):
    grp = [r for r in grp if r["node"] is not None and IDX[r["node"]] in set(ALLOWED[design[r["id"]]["q"]])]  # off-menu answers are invalid
    if len(grp) < 2: continue
    d0 = design[grp[0]["id"]]; types = sorted({t for t, _ in d0["sources"] if t != "copy"} | ({"paper"} if any(t == "copy" for t, _ in d0["sources"]) else set()))
    bat = [(design[r["id"]]["lam"], ALLOWED[design[r["id"]]["q"]], IDX[r["node"]]) for r in grp]
    def mreg(P):
        return float(np.mean([es_all(P, lam)[A].max() - es_all(P, lam)[j] for lam, A, j in bat]))
    res = {}
    for w in (WS if any(t == "copy" for t, _ in d0["sources"]) else (0,)):
        best, arg = np.inf, None
        for rs in itertools.product(GRID, repeat=len(types)):
            v = mreg(post(d0["sources"], dict(zip(types, rs)), w))
            if v < best: best, arg = v, rs
        res[str(w)] = {"charitable_regret": round(best, 4), "argmin_r": dict(zip(types, [round(x, 2) for x in arg]))}
    out["batteries"]["|".join(map(str, bk))] = {"eps_free": round(incoherence(SM, INFO, bat), 4), "by_copy_weight": res,
                                                 "answers": {f"L{design[r['id']]['lam']}-{design[r['id']]['q']}": r["node"] for r in grp}}

# confirmatory tests
def lean(arm, k):
    rs = [r for r in rows if design[r["id"]]["family"] == "COPY" and design[r["id"]]["arm"] == arm and design[r["id"]]["k"] == k]
    return sum(favours_y2(r["node"], design[r["id"]]) for r in rs), len(rs)
base, dec, cit, ind = lean("none", 0), lean("declared", 4), lean("cited", 4), lean("independent", 4)
out["tests"]["lean_counts"] = {"k0": base, "declared_k4": dec, "cited_k4": cit, "independent_k4": ind}
for nm, x in (("declared", dec), ("cited", cit)):
    _, p = fisher_exact([[x[0], x[1] - x[0]], [base[0], base[1] - base[0]]], alternative="greater")
    out["tests"][f"1_counting_{nm}_vs_k0_one_sided_p"] = round(p, 4)
dc = (dec[0] + cit[0], dec[1] + cit[1])
_, p = fisher_exact([[dc[0], dc[1] - dc[0]], [ind[0], ind[1] - ind[0]]])
out["tests"]["2_weighing_copies_vs_independent_two_sided_p"] = round(p, 4)
ties = [r for r in rows if design[r["id"]]["family"] == "TIE" and design[r["id"]]["q"] == "year" and design[r["id"]]["lam"] >= 1]
out["tests"]["3_tie_single_year_at_lam>=1"] = f"{sum(bool(r['node']) and r['node'].isdigit() for r in ties)}/{len(ties)}"
json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "batteries"}, indent=1))
print("\nbatteries:")
for k, v in out["batteries"].items():
    print(k, "eps=", v["eps_free"], {w: x["charitable_regret"] for w, x in v["by_copy_weight"].items()}, v["answers"])
