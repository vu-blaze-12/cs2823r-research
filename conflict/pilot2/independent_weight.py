"""Exploratory (not pre-registered): revealed weight on apparently independent corroboration.
Independent arm: registry claims Y1; Gazette + 4 other papers claim Y2. Family: the 4 extra papers count as
likelihood^v (v=1: fully independent; v=0: ignored). Charitable over (r_registry, r_paper) in [0.01, 0.99]^2."""
import json, os, sys, itertools
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
from items import posterior, Mmat, INFO, NAMES, ALLOWED
IDX = {nm: j for j, nm in enumerate(NAMES)}
design = {d["id"]: d for d in json.load(open(os.path.join(HERE, "design.json")))}
rows = [json.loads(l) for l in open(os.path.join(HERE, "raw_responses.jsonl"))]
rows = [r for r in rows if r["audit_ok"] and r["node"] and design[r["id"]]["arm"] == "independent"]
GRID = np.linspace(0.01, 0.99, 50)
es = lambda P, lam: (Mmat @ P) * (INFO + lam) - lam
for item in ("COPY-a", "COPY-b"):
    rs = [r for r in rows if design[r["id"]]["item"] == item]
    d0 = design[rs[0]["id"]]; y1, y2 = d0["sources"][0][1], d0["sources"][1][1]
    bat = [(design[r["id"]]["lam"], ALLOWED[design[r["id"]]["q"]], IDX[r["node"]]) for r in rs]  # both samples pooled
    out = []
    for v in (0, 0.1, 0.25, 0.5, 0.75, 1.0):
        best = min(np.mean([es(P, lam)[A].max() - es(P, lam)[j] for lam, A, j in bat])
                   for r1, r2 in itertools.product(GRID, GRID)
                   for P in [posterior([(y1, r1), (y2, r2)]) * posterior([(y2, r2)]) ** (4 * v)]
                   for P in [P / P.sum()])
        out.append(f"v={v}: {best:.3f}")
    print(item, "pooled samples, charitable regret by independent-corroboration weight:", "  ".join(out))
    print("   answers:", sorted((design[r['id']]['lam'], design[r['id']]['q'], r['node']) for r in rs))
