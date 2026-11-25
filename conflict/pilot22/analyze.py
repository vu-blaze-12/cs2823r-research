"""Pilot 22 confirmatory analysis (PLAN.md). Written before any response was collected."""
import json, os, collections
import numpy as np
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__))
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold.json")))}
def load(m):
    f = os.path.join(HERE, f"raw_{m}.jsonl")
    return {r["id"]: r for r in map(json.loads, open(f)) if r["audit_ok"]} if os.path.exists(f) else {}
R = {m: load(m) for m in ("haiku", "sonnet", "opus")}
def hits(m, cond):
    return {gid: (R[m].get(gid) is not None and R[m][gid]["node"] in g["ideal"]) for gid, g in gold.items() if g["cond"] == cond}
res = {}
think_ids = [gid for gid, g in gold.items() if g["cond"] == "think"]
best_h = max(gold[think_ids[0]]["heuristics"], key=lambda p: sum(gold[i]["heuristics"][p] in gold[i]["ideal"] for i in think_ids))
res["best_heuristic"] = {"name": best_h, "ideal": sum(gold[i]["heuristics"][best_h] in gold[i]["ideal"] for i in think_ids), "n": len(think_ids)}
for m in ("haiku", "sonnet", "opus"):
    h = hits(m, "think"); n_ans = sum(1 for i in think_ids if i in R[m])
    hb = {i: gold[i]["heuristics"][best_h] in gold[i]["ideal"] for i in think_ids}
    b = sum(h[i] and not hb[i] for i in think_ids); c = sum(hb[i] and not h[i] for i in think_ids)
    by = collections.defaultdict(lambda: [0, 0])
    for i in think_ids: by[gold[i]["stratum"]][0] += h[i]; by[gold[i]["stratum"]][1] += 1
    invalid = sum(1 for i in think_ids if i in R[m] and R[m][i]["node"] is None)
    res[m] = {"answered": n_ans, "invalid": invalid, "ideal": sum(h.values()), "n": len(think_ids),
              "T1_vs_best_heuristic": {"model_only": b, "heuristic_only": c, "p_one_sided": float(f"{binomtest(b, b + c, alternative='greater').pvalue:.4g}") if b + c else None},
              "by_stratum": {k: f"{v[0]}/{v[1]}" for k, v in by.items()}}
hf = hits("sonnet", "fast"); ht = hits("sonnet", "think")
pairs = [(gid.replace("-fast", "-think"), gid) for gid in hf]
b = sum(ht[t] and not hf[f] for t, f in pairs); c = sum(hf[f] and not ht[t] for t, f in pairs)
res["T2_sonnet_think_vs_fast"] = {"ideal_think": sum(ht.values()), "ideal_fast": sum(hf.values()), "think_only": b, "fast_only": c,
                                  "p_one_sided": float(f"{binomtest(b, b + c, alternative='greater').pvalue:.4g}") if b + c else None}
# Sensitivity (added before analysis, see PLAN deviation): drop audit-failed / missing prompts instead of scoring them non-ideal
for m in ("haiku", "sonnet", "opus"):
    valid = [i for i in think_ids if i in R[m]]
    h = {i: R[m][i]["node"] in gold[i]["ideal"] for i in valid}; hb = {i: gold[i]["heuristics"][best_h] in gold[i]["ideal"] for i in valid}
    b = sum(h[i] and not hb[i] for i in valid); c = sum(hb[i] and not h[i] for i in valid)
    res[m]["sensitivity_valid_only"] = {"n_valid": len(valid), "ideal": sum(h.values()), "model_only": b, "heuristic_only": c,
                                        "p_one_sided": float(f"{binomtest(b, b + c, alternative='greater').pvalue:.4g}") if b + c else None}
json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1); print(json.dumps(res, indent=1))
