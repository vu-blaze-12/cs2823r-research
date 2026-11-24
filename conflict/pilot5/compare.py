"""Pilot 5 vs Pilot 3 (pre-registered): same 72 prompts with short vs long documents.
Run after analyze.py has been run in both directories (uses their analysis inputs: raw_<model>.jsonl and gold.json)."""
import json, os, sys, re
import numpy as np
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot3")); sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
from gen import posterior
from items import Mmat, INFO, NAMES, ALLOWED
IDX = {nm: j for j, nm in enumerate(NAMES)}; A = ALLOWED["year"]
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold.json")))}
prompts5 = {p["id"]: p["prompt"] for p in json.load(open(os.path.join(HERE, "prompts.json")))}
es = lambda P, lam: (Mmat @ P) * (INFO + lam) - lam


def load(d, model):
    out = {}
    for l in open(os.path.join(HERE, "..", d, f"raw_{model}.jsonl")):
        r = json.loads(l)
        if r["audit_ok"]: out[r["id"]] = r["node"]
    return out


res = {}
for model in ("sonnet", "haiku"):
    s, L = load("pilot3", model), load("pilot5", model)
    ids = sorted(set(s) & set(L))
    def ideal(i, node):
        return node is not None and node in gold[i]["ideal"]
    def reg(i, node):
        g = gold[i]; v = es(posterior(g["item_spec"]), g["lam"])
        return float(v[A].max() - (v[IDX[node]] if node else -g["lam"]))
    b = sum(ideal(i, s[i]) and not ideal(i, L[i]) for i in ids)   # short ideal, long not
    c = sum(not ideal(i, s[i]) and ideal(i, L[i]) for i in ids)
    p = binomtest(b, b + c, 0.5).pvalue if b + c else 1.0
    capture = []
    for i in ids:
        node = L[i]
        if node and node.isdigit() and node not in gold[i]["ideal"]:
            claims = {1600 + x["claim"] for x in gold[i]["item_spec"]["sources"] if x["level"] == "year"}
            namesake = {1600 + y for y in gold[i]["item_spec"]["namesakes"]}
            if int(node) not in claims and int(node) not in namesake and node in prompts5[i]:
                capture.append((i, node))
    res[model] = {"n_paired": len(ids), "ideal_short": sum(ideal(i, s[i]) for i in ids), "ideal_long": sum(ideal(i, L[i]) for i in ids),
                  "short_only_ideal": b, "long_only_ideal": c, "mcnemar_exact_p": round(p, 4),
                  "mean_regret_short": round(np.mean([reg(i, s[i]) for i in ids]), 4), "mean_regret_long": round(np.mean([reg(i, L[i]) for i in ids]), 4),
                  "invalid_long": sum(L[i] is None for i in ids), "distractor_capture": capture}
json.dump(res, open(os.path.join(HERE, "compare.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
