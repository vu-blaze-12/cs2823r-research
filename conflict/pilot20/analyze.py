"""Pilot 20 confirmatory analysis (PLAN.md). Written before any response was collected."""
import json, os
import numpy as np
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "x"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
slope, null_p, boot = ns["slope"], ns["null_p"], ns["boot"]
keep = set(json.load(open(os.path.join(ROOT, "pilot19", "screen.json")))["keep"])
def load(path, cond):
    rows = {}
    for r in map(json.loads, open(path)):
        if r["audit_ok"] and r.get("prob") is not None and (cond is None or r["id"].endswith("-" + cond)): rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return {k: v["acc"] / (v["acc"] + v["dep"]) for k, v in per.items() if k in keep and "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0}
res = {}
for m in ("opus", "sonnet"):
    orig = load(os.path.join(ROOT, "pilot19", f"raw_editor_{m}.jsonl"), None)
    anon = load(os.path.join(HERE, f"raw_{m}.jsonl"), "anon"); swap = load(os.path.join(HERE, f"raw_{m}.jsonl"), "swap")
    xa = np.clip(np.array(list(anon.values())), .02, .98); ba = slope(xa)
    r = {"n_anon": len(anon), "n_swap": len(swap), "anon_slope": round(float(ba), 2), "anon_slope_ci95": [round(float(c), 2) for c in boot(xa, slope)],
         "H1_anon_slope_gt_1_p": null_p(xa, ba)}
    ks = [k for k in sorted(set(orig) & set(anon)) if orig[k] != .5 and anon[k] != .5]
    o_hit = [orig[k] > .5 for k in ks]; a_hit = [anon[k] > .5 for k in ks]
    b = sum(o and not a for o, a in zip(o_hit, a_hit)); c = sum(a and not o for o, a in zip(o_hit, a_hit))
    r["H2_hit_orig_vs_anon"] = {"n": len(ks), "hit_orig": round(float(np.mean(o_hit)), 3), "hit_anon": round(float(np.mean(a_hit)), 3),
                                "orig_only": b, "anon_only": c, "p_two_sided": float(f"{binomtest(b, b + c).pvalue:.4g}") if b + c else None}
    ks2 = [k for k in sorted(set(orig) & set(swap)) if orig[k] != .5 and swap[k] != .5]
    mem = sum((orig[k] > .5) and (swap[k] > .5) for k in ks2); anti = sum((orig[k] < .5) and (swap[k] < .5) for k in ks2)
    flips = sum((orig[k] > .5) != (swap[k] > .5) for k in ks2)
    r["H3_swap_memory_index"] = {"n": len(ks2), "flips_follow_documents": flips, "nonflip_favour_accepted": mem, "nonflip_favour_deprecated": anti,
                                 "share_favour_accepted_under_swap": round(float(np.mean([swap[k] > .5 for k in ks2])), 3),
                                 "p_one_sided": float(f"{binomtest(mem, mem + anti, alternative='greater').pvalue:.4g}") if mem + anti else None}
    res[m] = r
json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1); print(json.dumps(res, indent=1))
