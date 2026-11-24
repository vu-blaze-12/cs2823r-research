"""Pilot 10 pre-registered analysis (PLAN.md). Usage: analyze.py <model>"""
import json, os, sys, collections
import numpy as np
from scipy.stats import spearmanr, binomtest, wilcoxon
HERE = os.path.dirname(os.path.abspath(__file__))
model = sys.argv[1]
T = [0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 0.9]; EDGES = [0] + T + [1]
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold.json")))}
rows = {}
for l in open(os.path.join(HERE, f"raw_{model}.jsonl")):
    r = json.loads(l)
    if r["audit_ok"]: rows.setdefault(r["id"], r)
binof = lambda p: int(np.searchsorted(T, p, side="right"))      # 0..7
items = sorted({g["item"] for g in gold.values()})
recs = []
thr_err = collections.Counter(); thr_n = collections.Counter()
for it in items:
    p = gold[f"{it}-V"]["p"]; ans = gold[f"{it}-V"]["answer"]
    dec = []
    for k in range(7):
        r = rows.get(f"{it}-T{k}")
        d = None if (r is None or r["node"] is None or r["node"] not in (ans, "ABSTAIN")) else (r["node"] == ans)
        dec.append(d)
        if d is not None:
            thr_n[k] += 1; thr_err[k] += d != (p > T[k])
    valid = [d for d in dec if d is not None]
    kk = sum(valid) if len(valid) == 7 else None
    mono = None if kk is None else all(dec[i] for i in range(kk)) and not any(dec[i] for i in range(kk, 7))
    rev = None if kk is None else (EDGES[kk] + EDGES[kk + 1]) / 2
    v = rows.get(f"{it}-V"); vp = v["prob"] if v else None
    recs.append({"item": it, "p": p, "true_bin": binof(p), "decisions": dec, "k": kk, "monotone": mono, "revealed": rev,
                 "rev_bin": kk, "verbal": vp, "verbal_bin": None if vp is None else binof(vp)})
R = [r for r in recs if r["revealed"] is not None]
B = [r for r in recs if r["revealed"] is not None and r["verbal"] is not None]
out = {"model": model, "items": len(recs), "complete_menus": len(R), "verbal_parsed": sum(r["verbal"] is not None for r in recs)}
rho = spearmanr([r["revealed"] for r in R], [r["p"] for r in R])
out["t1_revealed"] = {"spearman": round(rho.statistic, 3), "p_one_sided": round(rho.pvalue / 2 if rho.statistic > 0 else 1 - rho.pvalue / 2, 5),
                      "bin_hit": f"{sum(r['rev_bin'] == r['true_bin'] for r in R)}/{len(R)}",
                      "within_one_bin": f"{sum(abs(r['rev_bin'] - r['true_bin']) <= 1 for r in R)}/{len(R)}"}
V = [r for r in recs if r["verbal"] is not None]
rv = spearmanr([r["verbal"] for r in V], [r["p"] for r in V])
out["verbal"] = {"spearman": round(rv.statistic, 3), "bin_hit": f"{sum(r['verbal_bin'] == r['true_bin'] for r in V)}/{len(V)}",
                 "mae": round(float(np.mean([abs(r["verbal"] - r["p"]) for r in V])), 4)}
a = sum(r["rev_bin"] == r["true_bin"] and r["verbal_bin"] != r["true_bin"] for r in B)
b = sum(r["verbal_bin"] == r["true_bin"] and r["rev_bin"] != r["true_bin"] for r in B)
ea = [abs(r["revealed"] - r["p"]) for r in B]; eb = [abs(r["verbal"] - r["p"]) for r in B]
out["t2_revealed_vs_verbal"] = {"pairs": len(B), "revealed_only_hit": a, "verbal_only_hit": b,
                                "mcnemar_p": round(binomtest(a, a + b, 0.5).pvalue, 4) if a + b else None,
                                "mae_revealed": round(float(np.mean(ea)), 4), "mae_verbal": round(float(np.mean(eb)), 4),
                                "wilcoxon_p": round(float(wilcoxon(ea, eb).pvalue), 4) if any(x != y for x, y in zip(ea, eb)) else None}
def sign(xs):
    pos = sum(x > 0 for x in xs); neg = sum(x < 0 for x in xs)
    return {"above": pos, "below": neg, "mean": round(float(np.mean(xs)), 4), "p": round(binomtest(pos, pos + neg, 0.5).pvalue, 4) if pos + neg else None}
out["t3_bias"] = {"revealed": sign([r["revealed"] - r["p"] for r in R]), "verbal": sign([r["verbal"] - r["p"] for r in V]),
                  "revealed_bin_signed": sign([r["rev_bin"] - r["true_bin"] for r in R])}
out["t4_nonmonotone"] = f"{sum(not r['monotone'] for r in R)}/{len(R)}"
out["expl_threshold_error"] = {T[k]: f"{thr_err[k]}/{thr_n[k]}" for k in range(7)}
json.dump({"summary": out, "records": recs}, open(os.path.join(HERE, f"analysis_{model}.json"), "w"), indent=1)
print(json.dumps(out, indent=1))

# Exploratory (PLAN.md, added before data): pooled-tau logit MLE, robust to choice noise.
from scipy.optimize import minimize
from scipy.special import expit
INFO_OF = {g["item"]: (1.0 if g["level"] == "year" else 0.62) for g in gold.values()}
LAMS = {k: None for k in range(7)}
obs = []  # (item index, lam, I, y)
for i, r in enumerate(recs):
    for k, d in enumerate(r["decisions"]):
        if d is not None:
            lam = gold[f"{r['item']}-T{k}"]["lam"]; obs.append((i, lam, INFO_OF[r["item"]], float(d)))
ii, lam_, I_, y = (np.array(c) for c in zip(*obs))
def nll(z):
    tau = np.exp(z[0]); p = expit(z[1:])[ii]; u = (p * I_ - lam_ * (1 - p)) / tau
    return -(y * np.log(expit(u) + 1e-12) + (1 - y) * np.log(expit(-u) + 1e-12)).sum() + 1e-6 * (z[1:] ** 2).sum()
z = minimize(nll, np.r_[np.log(0.2), np.zeros(len(recs))], method="L-BFGS-B",
             bounds=[(np.log(0.03), np.log(5))] + [(-6, 6)] * len(recs)).x  # tau floor: p is only interval-identified as tau -> 0
pm = expit(z[1:])
for r, v in zip(recs, pm): r["revealed_mle"] = float(v)
pt = [r["p"] for r in recs]
out["expl_mle"] = {"tau": round(float(np.exp(z[0])), 4), "spearman": round(spearmanr(pm, pt).statistic, 3),
                   "slope_on_true_p": round(float(np.polyfit(pt, pm, 1)[0]), 3),
                   "slope_count_estimator": round(float(np.polyfit([r["p"] for r in R], [r["revealed"] for r in R], 1)[0]), 3),
                   "slope_verbal": round(float(np.polyfit([r["p"] for r in V], [r["verbal"] for r in V], 1)[0]), 3),
                   "mae_mle": round(float(np.mean(np.abs(pm - np.array(pt)))), 4)}
json.dump({"summary": out, "records": recs}, open(os.path.join(HERE, f"analysis_{model}.json"), "w"), indent=1)
print(json.dumps(out["expl_mle"], indent=1))
