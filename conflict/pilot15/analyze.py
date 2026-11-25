"""Pilot 15 confirmatory analysis (PLAN.md). Usage: analyze.py <model>. Written before any response was collected."""
import json, os, sys, re
import numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, ".."); model = sys.argv[1]
K = {("sonnet", "plain"): 2.129, ("opus", "plain"): 2.413, ("sonnet", "track"): 2.316, ("opus", "track"): 2.247}   # fixed in PLAN.md
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold.json")))}
P = {p["id"]: p["prompt"] for p in json.load(open(os.path.join(HERE, "prompts.json")))}
rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}
lg = lambda p: np.log(p / (1 - p)); sg = lambda x: 1 / (1 + np.exp(-x)); clip = lambda p: min(max(p, 0.02), 0.98)
def fit(x, y, cols=1):
    X = x if x.ndim == 2 else x[:, None]
    nll = lambda b: np.sum(np.logaddexp(0, X @ b)) - np.sum(y * (X @ b)) + 1e-3 * (b ** 2).sum()
    return minimize(nll, np.zeros(X.shape[1]), method="BFGS").x
def pairs(cond):
    out = {}
    for q in sorted({g["qid"] for g in gold.values()}):
        a, d = rows.get(f"p15-{q}-acc-{cond}"), rows.get(f"p15-{q}-dep-{cond}")
        if a and d and a["prob"] + d["prob"] > 0: out[q] = clip(a["prob"] / (a["prob"] + d["prob"]))
    return out
def slope(qs):  # symmetric design: both claims, y = 1 for accepted; no intercept
    x = np.r_[lg(qs), -lg(qs)]; y = np.r_[np.ones(len(qs)), np.zeros(len(qs))]; return fit(x, y)[0]
def null_p(qs, b, B=4000):  # least favourable null of Proposition 9: editors' verdict ~ Bernoulli(q)
    rng = np.random.default_rng(1); sims = []
    for _ in range(B):
        e = rng.random(len(qs)) < qs; x = np.r_[lg(qs), -lg(qs)]; y = np.r_[e, ~e].astype(float); sims.append(fit(x, y)[0])
    return float(np.mean(np.array(sims) >= b))
def boot(qs, f, B=2000):
    rng = np.random.default_rng(0); return np.percentile([f(qs[rng.integers(0, len(qs), len(qs))]) for _ in range(B)], [2.5, 97.5])
# q* from the stated counts (Pilot 12 follow-up definition)
DOC = re.compile(r'^\[\d+\] Source: (.+?)\. "(.+?) was born in (\d{3,4})\."\s*\[Track record — (.+)\.\]$')
REC = re.compile(r"^(.+?): (?:kept in (\d+) of (\d+) other disputes|no other disputes on record)$")
def qstar(q):
    ya = gold[f"p15-{q}-acc-track"]["year"]; lo = 0.0
    for line in P[f"p15-{q}-acc-track"].split("\n"):
        m = DOC.match(line)
        if not m: continue
        sign = 1 if int(m.group(3)) == ya else -1
        for rec in m.group(4).split("; "):
            r = REC.match(rec.strip()); a, n = (int(r.group(2)), int(r.group(3))) if r.group(2) else (0, 0)
            w = (a + 1) / (n + 2); lo += sign * np.log(w / (1 - w))
    return clip(sg(lo))
res = {"model": model}
for cond in ("plain", "track"):
    pr = pairs(cond); qs = np.array(list(pr.values())); b = slope(qs)
    k = K[(model, cond)]; ll_raw = -np.log(qs); ll_cal = -np.log(sg(k * lg(qs)))
    dlt = ll_raw - ll_cal; rng = np.random.default_rng(2)
    perm = np.array([(dlt * rng.choice([-1, 1], len(dlt))).mean() for _ in range(20000)]); p_recal = float((np.sum(perm >= dlt.mean()) + 1) / (len(perm) + 1))
    res[cond] = {"persons": len(qs), "slope": round(float(b), 2), "slope_ci95": [round(float(c), 2) for c in boot(qs, slope)],
                 "H_slope_null_p": null_p(qs, b), "k_fixed": k, "logloss_raw": round(float(ll_raw.mean()), 4), "logloss_fixed_k": round(float(ll_cal.mean()), 4),
                 "H_recal_signflip_p": float(f"{p_recal:.4g}"), "brier_raw": round(float(((1 - qs) ** 2).mean()), 4),
                 "brier_fixed_k": round(float(((1 - sg(k * lg(qs))) ** 2).mean()), 4)}
# encompassing (track condition)
pr = pairs("track"); Q = list(pr)
D = np.array([[lg(pr[q]), lg(qstar(q))] for q in Q])
def enc(Dk): X = np.vstack([Dk, -Dk]); y = np.r_[np.ones(len(Dk)), np.zeros(len(Dk))]; return fit(X, y)
b2 = enc(D); rng = np.random.default_rng(0); bs = np.array([enc(D[rng.integers(0, len(D), len(D))]) for _ in range(2000)])
res["encompassing"] = {"b_model": round(float(b2[0]), 2), "b_qstar": round(float(b2[1]), 2), "b_qstar_ci95": [round(float(c), 2) for c in np.percentile(bs[:, 1], [2.5, 97.5])],
                       "boot_share_b_qstar_gt_0": round(float((bs[:, 1] > 0).mean()), 3)}
qs_star = np.array([qstar(q) for q in Q]); res["qstar_slope_vs_editors"] = round(float(slope(qs_star)), 2)
res["qstar_slope_ci95"] = [round(float(c), 2) for c in boot(qs_star, slope)]
json.dump(res, open(os.path.join(HERE, f"analysis_{model}.json"), "w"), indent=1); print(json.dumps(res, indent=1))
