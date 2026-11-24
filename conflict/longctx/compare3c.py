"""Tier 3c vs Tier 3 long (PLAN3c.md). Run after: collect.py <dir> haiku 3c ; analyze.py haiku 3c"""
import json, os
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__))
sc = json.load(open(os.path.join(HERE, "analysis3_haiku.json")))["records"]
cl = json.load(open(os.path.join(HERE, "analysis3c_haiku.json")))["records"]
pairs = []
for k in range(20):
    for lam in (0, 1):
        a, b = sc.get(f"t3-item{k:02d}-long-L{lam}"), cl.get(f"t3c-item{k:02d}-long-L{lam}")
        if a and b: pairs.append((a["ideal_hit"], b["ideal_hit"]))
s_only = sum(a and not b for a, b in pairs); c_only = sum(b and not a for a, b in pairs)
print({"pairs": len(pairs), "scattered_ideal": sum(a for a, _ in pairs), "clustered_ideal": sum(b for _, b in pairs),
       "scattered_only": s_only, "clustered_only": c_only, "mcnemar_two_sided_p": round(binomtest(s_only, s_only + c_only, 0.5).pvalue, 4) if s_only + c_only else None})
