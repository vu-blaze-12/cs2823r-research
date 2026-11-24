"""Tier 5 confirmatory tests (PLAN5.md). Run after:
  collect.py <dir> sonnet 3 ; collect.py <dir> sonnet 3c ; analyze.py sonnet 3 ; analyze.py sonnet 3c"""
import json, os
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__))
L = lambda f: json.load(open(os.path.join(HERE, f)))["records"]
s3, s3c, h3 = L("analysis3_sonnet.json"), L("analysis3c_sonnet.json"), L("analysis3_haiku.json")


def mcnemar(pairs, name_a, name_b):
    """H1: a < b. pairs = [(a_hit, b_hit)]."""
    b_only = sum(b and not a for a, b in pairs); a_only = sum(a and not b for a, b in pairs)
    return {"pairs": len(pairs), f"{name_a}_ideal": sum(a for a, _ in pairs), f"{name_b}_ideal": sum(b for _, b in pairs),
            f"{name_b}_only": b_only, f"{name_a}_only": a_only,
            "p_one_sided": round(binomtest(b_only, a_only + b_only, 0.5, alternative="greater").pvalue, 4) if a_only + b_only else None}


ids = [(k, l) for k in range(20) for l in (0, 1)]
g = lambda d, key: d.get(key, {}).get("ideal_hit") if key in d else None
t1 = [(s3[f"t3-item{k:02d}-long-L{l}"]["ideal_hit"], s3[f"t3-item{k:02d}-short-L{l}"]["ideal_hit"]) for k, l in ids
      if f"t3-item{k:02d}-long-L{l}" in s3 and f"t3-item{k:02d}-short-L{l}" in s3]
t2 = [(s3[f"t3-item{k:02d}-long-L{l}"]["ideal_hit"], s3c[f"t3c-item{k:02d}-long-L{l}"]["ideal_hit"]) for k, l in ids
      if f"t3-item{k:02d}-long-L{l}" in s3 and f"t3c-item{k:02d}-long-L{l}" in s3c]
t3 = [(h3[f"t3-item{k:02d}-long-L{l}"]["ideal_hit"], s3[f"t3-item{k:02d}-long-L{l}"]["ideal_hit"]) for k, l in ids
      if f"t3-item{k:02d}-long-L{l}" in s3 and f"t3-item{k:02d}-long-L{l}" in h3]
out = {"test1_long_lt_short": mcnemar(t1, "long", "short"),
       "test2_scattered_lt_clustered": mcnemar(t2, "scattered", "clustered"),
       "test3_haiku_lt_sonnet_long": mcnemar(t3, "haiku", "sonnet")}
json.dump(out, open(os.path.join(HERE, "analysis5_sonnet.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
