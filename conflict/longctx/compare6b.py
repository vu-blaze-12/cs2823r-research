"""Follow-up 6b (PLAN6.md): Opus short > Sonnet short on Tier 6, paired McNemar one-sided; ladder incl. Haiku."""
import json, os
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__))
g = {x["id"]: x for x in json.load(open(os.path.join(HERE, "gold6.json")))}
def hits(model):
    p = os.path.join(HERE, f"raw6_{model}.jsonl")
    if not os.path.exists(p): return {}
    return {r["id"]: r["node"] in g[r["id"]]["ideal"] for r in map(json.loads, open(p)) if r["audit_ok"] and "-short-" in r["id"]}
H = {m: hits(m) for m in ("haiku", "sonnet", "opus")}
print({m: f"{sum(v.values())}/{len(v)}" for m, v in H.items()})
pr = [(H["sonnet"][k], H["opus"][k]) for k in H["opus"] if k in H["sonnet"]]
o = sum(b and not a for a, b in pr); s = sum(a and not b for a, b in pr)
print({"pairs": len(pr), "opus_only": o, "sonnet_only": s, "p_one_sided": round(binomtest(o, o + s, .5, alternative="greater").pvalue, 4) if o + s else None})
