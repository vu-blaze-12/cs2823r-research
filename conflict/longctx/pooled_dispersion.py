"""Exploratory (not pre-registered): paired clustered-minus-scattered ideal-rate difference, with a cluster bootstrap over
items, per model. Sonnet pools Tier 3/3c (both lambdas) and Tier 6; Haiku uses Tier 3/3c (both lambdas)."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
R = lambda f: json.load(open(os.path.join(HERE, f)))
def pairs_t3(model):
    s, c = R(f"analysis3_{model}.json")["records"], R(f"analysis3c_{model}.json")["records"]; out = []
    for k in range(20):
        for l in (0, 1):
            a, b = s.get(f"t3-item{k:02d}-long-L{l}"), c.get(f"t3c-item{k:02d}-long-L{l}")
            if a and b: out.append((f"t3-{k}", a["ideal_hit"], b["ideal_hit"]))
    return out
def pairs_t6(model):
    g = {x["id"]: x for x in R("gold6.json")}
    rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw6_{model}.jsonl"))) if r["audit_ok"]}
    hit = lambda p: rows[p]["node"] in g[p]["ideal"]
    return [(f"t6-{k}", hit(f"t6-item{k:02d}-scattered-L0"), hit(f"t6-item{k:02d}-clustered-L0")) for k in range(20)
            if f"t6-item{k:02d}-scattered-L0" in rows and f"t6-item{k:02d}-clustered-L0" in rows]
def boot(P, B=5000):
    items = sorted({p[0] for p in P}); by = {i: [(a, b) for j, a, b in P if j == i] for i in items}
    d = lambda ps: np.mean([b - a for a, b in ps])
    rng = np.random.default_rng(0); bs = [d([x for i in rng.choice(items, len(items)) for x in by[i]]) for _ in range(B)]
    return d([(a, b) for _, a, b in P]), np.percentile(bs, [2.5, 97.5]), len(P)
for name, P in (("Haiku T3/3c", pairs_t3("haiku")), ("Haiku T6", pairs_t6("haiku")), ("Haiku T3/3c + T6", pairs_t3("haiku") + pairs_t6("haiku")), ("Sonnet T3/3c", pairs_t3("sonnet")), ("Sonnet T6", pairs_t6("sonnet")),
                ("Sonnet T3/3c + T6", pairs_t3("sonnet") + pairs_t6("sonnet"))):
    m, ci, n = boot(P); print(f"{name:20s} clustered - scattered = {m:+.3f}  95% CI [{ci[0]:+.3f}, {ci[1]:+.3f}]  pairs = {n}")

# Interaction (exploratory): Haiku effect minus Sonnet effect on the SAME Tier 3/3c prompts, item-cluster bootstrap.
H = {(i, n): (a, b) for n, (i, a, b) in enumerate(pairs_t3("haiku"))}
hp, sp = pairs_t3("haiku"), pairs_t3("sonnet")
items = sorted({p[0] for p in hp} & {p[0] for p in sp})
dh = {i: [b - a for j, a, b in hp if j == i] for i in items}; ds = {i: [b - a for j, a, b in sp if j == i] for i in items}
f = lambda its: np.mean([x for i in its for x in dh[i]]) - np.mean([x for i in its for x in ds[i]])
rng = np.random.default_rng(1); bs = [f(rng.choice(items, len(items))) for _ in range(5000)]
print(f"interaction (Haiku effect - Sonnet effect, T3/3c): {f(items):+.3f}  95% CI [{np.percentile(bs, 2.5):+.3f}, {np.percentile(bs, 97.5):+.3f}]")

# Interaction pooled over T3/3c + T6 (exploratory).
hp2, sp2 = pairs_t3("haiku") + pairs_t6("haiku"), pairs_t3("sonnet") + pairs_t6("sonnet")
items2 = sorted({p[0] for p in hp2} & {p[0] for p in sp2})
dh2 = {i: [b - a for j, a, b in hp2 if j == i] for i in items2}; ds2 = {i: [b - a for j, a, b in sp2 if j == i] for i in items2}
f2 = lambda its: np.mean([x for i in its for x in dh2[i]]) - np.mean([x for i in its for x in ds2[i]])
bs2 = [f2(rng.choice(items2, len(items2))) for _ in range(5000)]
print(f"interaction pooled T3/3c + T6: {f2(items2):+.3f}  95% CI [{np.percentile(bs2, 2.5):+.3f}, {np.percentile(bs2, 97.5):+.3f}]")
