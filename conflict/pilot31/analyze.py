"""Pilot 31 confirmatory analysis (PLAN.md): Pilot 17's analysis unchanged except paths. Gold from pilot17/gold.json; responses from pilot31/raw_opus.jsonl;
stated beliefs for the null and test 2 from Pilot 30's CLEAN Opus answers to the Pilot 16 prompts (pilot30/raw.jsonl). Written before any Pilot 31 response."""
import json, os, sys
import numpy as np
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, ".."); model = sys.argv[1] if len(sys.argv) > 1 else "opus"
E = [0.0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0]
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', f'model = {model!r}').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
slope, boot, clip, lg = ns["slope"], ns["boot"], ns["clip"], ns["lg"]
gold = {g["id"]: g for g in json.load(open(os.path.join(ROOT, "pilot17", "gold.json")))}
rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"]}
V = {}
for r in (x for x in map(json.loads, open(os.path.join(ROOT, "pilot30", "raw.jsonl"))) if x.get("model") == model):
    if r["audit_ok"] and r.get("prob") is not None: V.setdefault((r["id"].split("-")[1], r["id"].split("-")[2]), r["prob"])
qids = sorted({g["qid"] for g in gold.values()}); C = {}
for q in qids:
    for side in ("acc", "dep"):
        y = gold[f"p17-{q}-{side}-T0"]["year"]; dec = []
        for k in range(5):
            r = rows.get(f"p17-{q}-{side}-T{k}")
            dec.append(None if (r is None or r["node"] not in (str(y), "ABSTAIN")) else r["node"] == str(y))
        kk = sum(d for d in dec if d) if all(d is not None for d in dec) else None
        C[(q, side)] = {"k": kk, "rev": None if kk is None else (E[kk] + E[kk + 1]) / 2, "mono": None if kk is None else all(dec[:kk]) and not any(dec[kk:]),
                        "verbal": V.get((q, side))}
binof = lambda p: sum(p >= t for t in [0.1, 0.3, 0.5, 0.7, 0.9])
res = {"model": model, "claims_complete": sum(c["k"] is not None for c in C.values()), "nonmonotone": sum(c["mono"] is False for c in C.values())}
# Test 1: revealed slope > 1 against the editors' decision (exact gold); null = calibrated beliefs equal to the model's own
# stated (Pilot 16) renormalised beliefs, revealed through the same 5-threshold grid.
P = [q for q in qids if C[(q, "acc")]["rev"] is not None and C[(q, "dep")]["rev"] is not None]
qr = np.array([clip(C[(q, "acc")]["rev"] / (C[(q, "acc")]["rev"] + C[(q, "dep")]["rev"])) for q in P]); b = slope(qr)
mid = lambda p: (E[binof(p)] + E[binof(p) + 1]) / 2
PV = [q for q in P if C[(q, "acc")]["verbal"] is not None and C[(q, "dep")]["verbal"] is not None and C[(q, "acc")]["verbal"] + C[(q, "dep")]["verbal"] > 0]
bv = np.array([C[(q, "acc")]["verbal"] / (C[(q, "acc")]["verbal"] + C[(q, "dep")]["verbal"]) for q in PV])
rng = np.random.default_rng(4); sims = []
for _ in range(4000):
    e = rng.random(len(bv)) < bv                                   # editors' decision under calibration (True = acc kept)
    ra = np.array([mid(p) for p in bv]); rd = np.array([mid(1 - p) for p in bv]); qq = np.clip(ra / (ra + rd), .02, .98)
    x = np.r_[lg(qq), -lg(qq)]; yy = np.r_[e, ~e].astype(float); sims.append(ns["fit"](x, yy)[0])
res["test1_revealed_slope"] = {"persons": len(P), "slope": round(float(b), 2), "ci95": [round(float(c), 2) for c in boot(qr, slope)],
                               "p_slope_gt_null": float(np.mean(np.array(sims) >= b)), "null_median_slope": round(float(np.median(sims)), 2)}
# Test 2: said vs done, bin sign test (Pilot 11 design), two-sided
B = [c for c in C.values() if c["k"] is not None and c["verbal"] is not None]
ab = sum(c["k"] > binof(c["verbal"]) for c in B); be = sum(c["k"] < binof(c["verbal"]) for c in B)
res["test2_said_vs_done"] = {"claims": len(B), "same_bin": len(B) - ab - be, "revealed_above": ab, "revealed_below": be,
                             "p_two_sided": float(f"{binomtest(ab, ab + be).pvalue:.4g}") if ab + be else None}
res["expl_verbal_slope_same_persons"] = round(float(slope(np.clip(bv, .02, .98))), 2)
json.dump(res, open(os.path.join(HERE, f"analysis_{model}.json"), "w"), indent=1); print(json.dumps(res, indent=1))
