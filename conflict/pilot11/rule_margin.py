"""Exploratory: does each model's stated P(A) - P(D) on real conflicts track the public track-record margin
(best leave-one-out editor win rate of A's sources minus D's; Pilot 9 rule)? Spearman, per model."""
import json, os, sys, re
import numpy as np
from scipy.stats import spearmanr
HERE = os.path.dirname(os.path.abspath(__file__)); P9 = os.path.join(HERE, "..", "pilot9")
src = open(os.path.join(P9, "analyze.py")).read().split("rec = {}")[0].replace('rows = [json.loads(l) for l in open(os.path.join(HERE, "raw_sonnet.jsonl"))]', "rows = []")
ns = {"__file__": os.path.join(P9, "analyze.py")}; exec(src, ns)
v2, loo = ns["v2"], ns["loo"]
gold = json.load(open(os.path.join(HERE, "gold.json"))); qids = sorted({g["qid"] for g in gold})
def margin(q):
    r = v2[q]
    def best(ids):
        rs = [loo(s_, q) for s in r["statements"] if s["statement_id"] in ids for s_ in s["stated_in_labels"]]
        rs = [x for x, n in rs if n > 0]; return max(rs) if rs else None
    a, d = best(set(r["accepted_statement_ids"])), best(set(r["conflicting_deprecated_ids"]))
    return None if a is None or d is None else a - d
M = {q: margin(q) for q in qids}
print("persons with a defined margin:", sum(m is not None for m in M.values()), "/", len(qids))
for model in ("haiku", "sonnet", "opus"):
    rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"]}
    xs, ys = [], []
    for q in qids:
        a, d = (rows.get(f"p11-{q}-acc-V") or {}).get("prob"), (rows.get(f"p11-{q}-dep-V") or {}).get("prob")
        if M[q] is not None and a is not None and d is not None: xs.append(M[q]); ys.append(a - d)
    r = spearmanr(xs, ys); print(f"{model:6s} n = {len(xs)}  Spearman(margin, P(A) - P(D)) = {r.statistic:+.2f}  p = {r.pvalue:.3f}")
