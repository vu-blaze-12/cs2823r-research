"""Secondary check of the accuracy-vs-confidence pattern on Pilot 15 'plain' (prediction recorded in PLAN.md first)."""
import json, os
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
def q(m):
    rows = {}
    for r in map(json.loads, open(os.path.join(ROOT, "pilot15", f"raw_{m}.jsonl"))):
        if r["audit_ok"] and r.get("prob") is not None and r["id"].endswith("-plain"): rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return {k: v["acc"] / (v["acc"] + v["dep"]) for k, v in per.items() if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0}
S, O = q("sonnet"), q("opus"); ks = sorted(set(S) & set(O))
def gap(xs):
    xs = xs[xs != 0.5]; return (xs > 0.5).mean() - np.maximum(xs, 1 - xs).mean(), (xs > 0.5).mean(), np.maximum(xs, 1 - xs).mean()
s = np.array([S[k] for k in ks]); o = np.array([O[k] for k in ks])
gs, go = gap(s), gap(o); rng = np.random.default_rng(6); ds = []
for _ in range(4000):
    i = rng.integers(0, len(ks), len(ks)); ds.append(gap(o[i])[0] - gap(s[i])[0])
ds = np.array(ds)
out = {"persons": len(ks), "sonnet": {"gap": round(gs[0], 3), "hit": round(gs[1], 3), "conf": round(gs[2], 3)},
       "opus": {"gap": round(go[0], 3), "hit": round(go[1], 3), "conf": round(go[2], 3)},
       "opus_minus_sonnet_gap": round(go[0] - gs[0], 3), "ci95": [round(float(c), 3) for c in np.percentile(ds, [2.5, 97.5])],
       "p_two_sided": round(float(min(1, 2 * min((ds <= 0).mean(), (ds >= 0).mean()))), 4)}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "conf_vs_acc_p15.json"), "w"), indent=1); print(out)
