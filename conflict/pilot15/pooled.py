"""Exploratory: pooled recalibration slope over all 135 eligible persons (Pilot 11/12 sample of 40 + Pilot 15 fresh 95).
Same prompt construction; plain = Pilot 11 verbal + Pilot 15 plain; track = Pilot 12 + Pilot 15 track."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.argv = [sys.argv[0]] + (sys.argv[1:] if False else []); ns = {"__file__": os.path.join(HERE, "analyze.py")}
src = open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "sonnet"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}')
exec(src, ns); slope, boot, null_p, clip = ns["slope"], ns["boot"], ns["null_p"], ns["clip"]
def load(path, pre, suf):
    rows = {}
    for r in map(json.loads, open(path)):
        if r["audit_ok"] and r.get("prob") is not None and r["id"].endswith(suf): rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return {q: clip(v["acc"] / (v["acc"] + v["dep"])) for q, v in per.items() if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0}
out = {}
for model in sys.argv[1:] or ["sonnet", "opus"]:
    f15 = os.path.join(HERE, f"raw_{model}.jsonl")
    if not os.path.exists(f15): continue
    for cond, old in (("plain", ("pilot11", "-V")), ("track", ("pilot12", "-V"))):
        a = load(os.path.join(ROOT, old[0], f"raw_{model}.jsonl"), old[0], old[1]); b = load(f15, "p15", f"-{cond}")
        assert not set(a) & set(b)
        for name, d in (("old40", a), ("fresh95", b), ("pooled", {**a, **b})):
            qs = np.array(list(d.values())); s = slope(qs)
            out[f"{model}/{cond}/{name}"] = {"n": len(qs), "slope": round(float(s), 2), "ci95": [round(float(c), 2) for c in boot(qs, slope)]}
        out[f"{model}/{cond}/pooled"]["null_p"] = null_p(np.array(list({**a, **b}.values())), out[f"{model}/{cond}/pooled"]["slope"])
for k, v in out.items(): print(k, v)
json.dump(out, open(os.path.join(HERE, "pooled.json"), "w"), indent=1)
