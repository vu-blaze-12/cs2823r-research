"""Pilot 33 confirmatory analysis (PLAN.md): Pilot 21's analysis with paths changed only (gold from pilot21; clean menu responses from pilot33/raw.jsonl;
verbal probabilities from Pilot 14 as before). Usage: analyze.py <model>. Written before any Pilot 33 response."""
import json, os, sys, numpy as np
from scipy.stats import binomtest, spearmanr
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, ".."); model = sys.argv[1]
E = [0.0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0]; binof = lambda p: sum(p >= t for t in [0.1, 0.3, 0.5, 0.7, 0.9])
gold = {g["id"]: g for g in json.load(open(os.path.join(ROOT, "pilot21", "gold.json")))}
rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, "raw.jsonl"))) if r["audit_ok"] and r["model"] == model}
V = {r["id"]: r["prob"] for r in map(json.loads, open(os.path.join(ROOT, "pilot14", f"raw_{model}.jsonl"))) if r["audit_ok"] and r.get("prob") is not None}
claims = sorted({g["p14_id"] for g in gold.values()}); C = []
for c in claims:
    dec = []
    for k in range(5):
        gid = c.replace("p14u-", "p21-") + f"-T{k}"; r = rows.get(gid); y = gold[gid]["year"]
        dec.append(None if (r is None or r["node"] not in (y, "ABSTAIN")) else r["node"] == y)
    if any(d is None for d in dec): continue
    kk = sum(dec); C.append({"claim": c, "k": kk, "mono": all(dec[:kk]) and not any(dec[kk:]), "rev": (E[kk] + E[kk + 1]) / 2,
                             "exact": gold[c.replace("p14u-", "p21-") + "-T0"]["p_exact"], "verbal": V.get(c)})
res = {"model": model, "claims_complete": len(C), "nonmonotone": sum(not c["mono"] for c in C)}
off = [c["k"] - binof(c["exact"]) for c in C]; up, dn = sum(o > 0 for o in off), sum(o < 0 for o in off)
res["A_revealed_above_exact"] = {"same_bin": sum(o == 0 for o in off), "above": up, "below": dn,
                                 "p_one_sided": float(f"{binomtest(up, up + dn, alternative='greater').pvalue:.4g}") if up + dn else None,
                                 "spearman_rev_exact": round(float(spearmanr([c["rev"] for c in C], [c["exact"] for c in C])[0]), 3)}
B = [c for c in C if c["verbal"] is not None]; ab = sum(c["k"] > binof(c["verbal"]) for c in B); be = sum(c["k"] < binof(c["verbal"]) for c in B)
res["B_said_vs_done"] = {"claims": len(B), "same_bin": len(B) - ab - be, "revealed_above_verbal": ab, "revealed_below_verbal": be,
                         "p_two_sided": float(f"{binomtest(ab, ab + be).pvalue:.4g}") if ab + be else None}
vo = [binof(c["verbal"]) - binof(c["exact"]) for c in B]
res["context_verbal_vs_exact_bins"] = {"above": sum(o > 0 for o in vo), "below": sum(o < 0 for o in vo), "same": sum(o == 0 for o in vo)}
json.dump(res, open(os.path.join(HERE, f"analysis_{model}.json"), "w"), indent=1); print(json.dumps(res, indent=1))
