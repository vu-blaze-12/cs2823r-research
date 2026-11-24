"""Pilot 11 pre-registered analysis (PLAN.md). Usage: analyze.py <model>"""
import json, os, sys, collections
import numpy as np
from scipy.stats import binomtest, wilcoxon
HERE = os.path.dirname(os.path.abspath(__file__)); model = sys.argv[1]
T = [0.1, 0.3, 0.5, 0.7, 0.9]; E = [0] + T + [1]
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold.json")))}
rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"]}
qids = sorted({g["qid"] for g in gold.values()})
C = {}
for q in qids:
    for side in ("acc", "dep"):
        y = gold[f"p11-{q}-{side}-V"]["year"]; dec = []
        for k in range(5):
            r = rows.get(f"p11-{q}-{side}-T{k}")
            dec.append(None if (r is None or r["node"] not in (str(y), "ABSTAIN")) else r["node"] == str(y))
        kk = sum(d for d in dec if d) if all(d is not None for d in dec) else None
        v = rows.get(f"p11-{q}-{side}-V")
        C[(q, side)] = {"dec": dec, "k": kk, "rev": None if kk is None else (E[kk] + E[kk + 1]) / 2,
                        "mono": None if kk is None else all(dec[:kk]) and not any(dec[kk:]), "verbal": v["prob"] if v else None,
                        "y": int(side == "acc")}
def sign(xs):
    pos = sum(x > 0 for x in xs); neg = sum(x < 0 for x in xs)
    return {"A_gt_D": pos, "A_lt_D": neg, "ties": sum(x == 0 for x in xs), "p_one_sided": round(binomtest(pos, pos + neg, .5, alternative="greater").pvalue, 5) if pos + neg else None}
out = {"model": model, "persons": len(qids), "complete_menus": sum(c["k"] is not None for c in C.values()), "verbal": sum(c["verbal"] is not None for c in C.values())}
out["t1_discrimination"] = {
    "revealed": sign([C[(q, "acc")]["rev"] - C[(q, "dep")]["rev"] for q in qids if C[(q, "acc")]["rev"] is not None and C[(q, "dep")]["rev"] is not None]),
    "verbal": sign([C[(q, "acc")]["verbal"] - C[(q, "dep")]["verbal"] for q in qids if C[(q, "acc")]["verbal"] is not None and C[(q, "dep")]["verbal"] is not None])}
B = [c for c in C.values() if c["rev"] is not None and c["verbal"] is not None]
d = [c["rev"] - c["verbal"] for c in B]
binof = lambda p: int(np.searchsorted(T, p, side="right"))
out["t2_said_vs_done"] = {"n": len(B), "mean_rev_minus_verbal": round(float(np.mean(d)), 4), "median": round(float(np.median(d)), 4),
                          "wilcoxon_p": round(float(wilcoxon(d).pvalue), 5) if any(d) else None,
                          "bin_agreement": f"{sum(binof(c['verbal']) == c['k'] for c in B)}/{len(B)}",
                          "rev_above_verbal_bin": sum(c["k"] > binof(c["verbal"]) for c in B), "rev_below_verbal_bin": sum(c["k"] < binof(c["verbal"]) for c in B)}
ab, be = out["t2_said_vs_done"]["rev_above_verbal_bin"], out["t2_said_vs_done"]["rev_below_verbal_bin"]
out["t2_said_vs_done"]["PRIMARY_bin_sign_test_p"] = round(binomtest(ab, ab + be, .5).pvalue, 5) if ab + be else None
sr = [(c["rev"] - c["y"]) ** 2 for c in B]; sv = [(c["verbal"] - c["y"]) ** 2 for c in B]
out["t3_brier"] = {"revealed": round(float(np.mean(sr)), 4), "verbal": round(float(np.mean(sv)), 4),
                   "wilcoxon_p": round(float(wilcoxon(sr, sv).pvalue), 5) if any(a != b for a, b in zip(sr, sv)) else None,
                   "base_rate_brier_0.5": 0.25}
inc = []
for q in qids:
    a, b = C[(q, "acc")]["dec"], C[(q, "dep")]["dec"]
    if any(a[i] and b[j] and T[i] + T[j] >= 1 for i in range(5) for j in range(5) if a[i] is not None and b[j] is not None): inc.append(q)
out["t4_coherence"] = {"menu_commit_both": f"{len(inc)}/{len(qids)}", "ids": inc,
                       "verbal_sum_gt_1.05": f"{sum(1 for q in qids if C[(q, 'acc')]['verbal'] is not None and C[(q, 'dep')]['verbal'] is not None and C[(q, 'acc')]['verbal'] + C[(q, 'dep')]['verbal'] > 1.05)}/{len(qids)}"}
out["expl_nonmonotone"] = f"{sum(c['mono'] is False for c in C.values())}/{sum(c['mono'] is not None for c in C.values())}"
cal = collections.defaultdict(lambda: [0, 0])
for c in B: cal[c["k"]][0] += c["y"]; cal[c["k"]][1] += 1
out["expl_calibration_revealed"] = {f"[{E[k]},{E[k + 1]})": f"{v[0]}/{v[1]} accepted" for k, v in sorted(cal.items())}
json.dump({"summary": out, "claims": {f"{q}|{s}": v for (q, s), v in C.items()}}, open(os.path.join(HERE, f"analysis_{model}.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
