"""Errors vs decision margin (exploratory): margin = ES(best) - ES(second-best distinct node) under the exact posterior.
Pools the R1 pilots with exact gold (pilot 1, pilot 3, pilot 5 when present), per model."""
import json, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "pilot")); sys.path.insert(0, os.path.join(ROOT, "pilot3"))
from items import Mmat, INFO, NAMES, ALLOWED, posterior as post1
from gen import posterior as post3
IDX = {nm: j for j, nm in enumerate(NAMES)}


def margin_and_hit(P, lam, q, node, ideal):
    A = ALLOWED[q]; v = np.sort((Mmat @ P)[A] * (INFO[A] + lam) - lam)[::-1]
    m = v[0] - v[len(ideal)] if len(v) > len(ideal) else np.inf  # gap to the best non-ideal node
    return m, (node in ideal)


rows = []
for model, p1raw in (("sonnet", "pilot/raw_responses.jsonl"), ("haiku", "scale/haiku_p1_raw.jsonl")):
    g1 = {g["id"]: g for g in json.load(open(os.path.join(ROOT, "pilot/gold.json")))}
    for l in open(os.path.join(ROOT, p1raw)):
        r = json.loads(l)
        if not r["audit_ok"]: continue
        g = g1[r["id"]]; m, hit = margin_and_hit(post1([tuple(s) for s in g["sources"]]), g["lam"], g["q"], r["node"], g["ideal"])
        rows.append((model, "P1", m, hit))
    for pdir in ("pilot3", "pilot5"):
        path = os.path.join(ROOT, pdir, f"raw_{model}.jsonl")
        if not os.path.exists(path): continue
        gg = {g["id"]: g for g in json.load(open(os.path.join(ROOT, pdir, "gold.json")))}
        for l in open(path):
            r = json.loads(l)
            if not r["audit_ok"]: continue
            g = gg[r["id"]]; m, hit = margin_and_hit(post3(g["item_spec"]), g["lam"], "year", r["node"], g["ideal"])
            rows.append((model, pdir, m, hit))
bins = [0, 0.01, 0.03, 0.1, 0.3, np.inf]
for model in ("sonnet", "haiku"):
    for src in sorted({r[1] for r in rows if r[0] == model}):
        rs = [r for r in rows if r[0] == model and r[1] == src]
        cells = []
        for lo, hi in zip(bins, bins[1:]):
            b = [r for r in rs if lo <= r[2] < hi]
            cells.append(f"[{lo},{hi}): {sum(r[3] for r in b)}/{len(b)}")
        print(f"{model:6s} {src:6s} ideal by margin  " + "  ".join(cells))
