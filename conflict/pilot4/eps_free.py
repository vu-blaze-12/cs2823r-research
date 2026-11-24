"""Model-free incoherence (eps*, revealed/lp.py) per duel for each model (exploratory)."""
import json, os, sys
from scipy.sparse import csr_matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot")); sys.path.insert(0, os.path.join(HERE, "..", "revealed"))
from items import Mmat, INFO, NAMES, ALLOWED
from lp import incoherence
IDX = {nm: j for j, nm in enumerate(NAMES)}; A = ALLOWED["year"]; SM = csr_matrix(Mmat)
design = {d["id"]: d for d in json.load(open(os.path.join(HERE, "design.json")))}
for model in ("sonnet", "haiku"):
    duels = {}
    for l in open(os.path.join(HERE, f"raw_{model}.jsonl")):
        r = json.loads(l)
        if not r["audit_ok"] or r["node"] is None: continue
        d = design[r["id"]]; duels.setdefault((d["a"], d["b"], d["cb"]), []).append((d["lam"], A, IDX[r["node"]]))
    eps = {k: incoherence(SM, INFO, v) for k, v in duels.items()}
    bad = {f"{k[0]}|{k[1]}|{k[2]}": round(e, 3) for k, e in eps.items() if e > 1e-6}
    print(f"{model}: model-free incoherent duels {len(bad)}/{len(eps)}; mean eps* {sum(eps.values())/len(eps):.4f}; {bad}")
