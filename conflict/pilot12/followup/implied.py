"""Exploratory (post hoc, 2026-11-25; no new data). Pilot 12 stated each source's leave-one-out editorial track record
("kept in a of n other disputes"). A mechanical reader of those counts: Laplace win rate w = (a+1)/(n+2) per source,
odds(A) = prod_{s on A} w/(1-w) / prod_{s on D} w/(1-w) (independent sources; a pairwise-comparison model of disputes).
Questions: (i) is this count-implied forecast q* itself compressed relative to editors (slope vs editors)?
(ii) is the model compressed relative to q* (slope of logit q_model on logit q*)?"""
import json, os, re, sys
import numpy as np
from scipy.stats import spearmanr
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
sys.argv = [sys.argv[0]]; ns = {"__file__": os.path.join(ROOT, "pilot11", "followup", "renorm.py")}
exec(open(ns["__file__"]).read().split("out = {}")[0], ns)
lg, clip, fit, slope_ci = ns["lg"], ns["clip"], ns["fit"], ns["slope_ci"]
P = {p["id"]: p["prompt"] for p in json.load(open(os.path.join(ROOT, "pilot12", "prompts.json")))}
DOC = re.compile(r'^\[\d+\] Source: (.+?)\. "(.+?) was born in (\d{3,4})\."\s*\[Track record — (.+)\.\]$')
REC = re.compile(r"^(.+?): (?:kept in (\d+) of (\d+) other disputes|no other disputes on record)$")
def qstar(prompt, year_acc):
    lo = 0.0; nsrc = 0
    for line in prompt.split("\n"):
        m = DOC.match(line)
        if not m: continue
        y = int(m.group(3)); sign = 1 if y == year_acc else -1
        for rec in m.group(4).split("; "):
            r = REC.match(rec.strip()); assert r, rec
            a, n = (int(r.group(2)), int(r.group(3))) if r.group(2) else (0, 0)
            w = (a + 1) / (n + 2); lo += sign * np.log(w / (1 - w)); nsrc += 1
    return 1 / (1 + np.exp(-lo)), nsrc
g11 = {g["id"]: g for g in json.load(open(os.path.join(ROOT, "pilot11", "gold.json")))}
out = {}
for model in ("sonnet", "opus"):
    rows = {}
    for r in map(json.loads, open(os.path.join(ROOT, "pilot12", f"raw_{model}.jsonl"))):
        if r["audit_ok"] and r.get("prob") is not None: rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items():
        q, side = i.split("-")[1], i.split("-")[2]; per.setdefault(q, {})[side] = p
    data = []
    for q, v in per.items():
        if "acc" not in v or "dep" not in v or v["acc"] + v["dep"] <= 0: continue
        ya = g11[f"p11-{q}-acc-T0"]["year"]
        qs, n = qstar(P[f"p12-{q}-acc-V"], ya); data.append((q, clip(v["acc"] / (v["acc"] + v["dep"])), clip(qs)))
    xs = {q: [(lg(s), 1), (lg(1 - s), 0)] for q, _, s in data}
    bq, ciq = slope_ci(xs)
    xm = np.array([lg(m) for _, m, _ in data]); xq = np.array([lg(s) for _, _, s in data])
    b_mq = float(np.polyfit(xq, xm, 1)[0]); rng = np.random.default_rng(0); bs = []
    for _ in range(2000):
        i = rng.integers(0, len(data), len(data)); bs.append(np.polyfit(xq[i], xm[i], 1)[0])
    out[model] = {"persons": len(data), "qstar_slope_vs_editors": [round(bq, 2), [round(c, 2) for c in ciq]],
                  "model_on_qstar_OLS_logit_slope": [round(b_mq, 2), [round(float(c), 2) for c in np.percentile(bs, [2.5, 97.5])]],
                  "spearman_model_qstar": round(float(spearmanr(xm, xq)[0]), 2),
                  "mean_abs_logit_model": round(float(np.abs(xm).mean()), 2), "mean_abs_logit_qstar": round(float(np.abs(xq).mean()), 2),
                  "brier_model": round(float(np.mean([(1 - m) ** 2 for _, m, _ in data])), 3), "brier_qstar": round(float(np.mean([(1 - s) ** 2 for _, _, s in data])), 3),
                  "brier_mix": round(float(np.mean([(1 - (m + s) / 2) ** 2 for _, m, s in data])), 3)}
    print(model, out[model])
json.dump(out, open(os.path.join(HERE, "implied.json"), "w"), indent=1)

# Encompassing regression: logit P(editor-accepted) = b1 logit(model) + b2 logit(q*)  (symmetric design, no intercept)
from scipy.optimize import minimize
def fit2(X, y):
    nll = lambda b: np.sum(np.logaddexp(0, X @ b)) - np.sum(y * (X @ b)) + 1e-3 * (b ** 2).sum()
    return minimize(nll, np.zeros(X.shape[1]), method="BFGS").x
for model in ("sonnet", "opus"):
    rows = {}
    for r in map(json.loads, open(os.path.join(ROOT, "pilot12", f"raw_{model}.jsonl"))):
        if r["audit_ok"] and r.get("prob") is not None: rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    D = []
    for q, v in per.items():
        if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0:
            m = clip(v["acc"] / (v["acc"] + v["dep"])); s = clip(qstar(P[f"p12-{q}-acc-V"], g11[f"p11-{q}-acc-T0"]["year"])[0]); D.append((lg(m), lg(s)))
    D = np.array(D)
    def est(Dk):
        X = np.vstack([Dk, -Dk]); y = np.r_[np.ones(len(Dk)), np.zeros(len(Dk))]; return fit2(X, y)
    b = est(D); rng = np.random.default_rng(0); bs = np.array([est(D[rng.integers(0, len(D), len(D))]) for _ in range(2000)])
    lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
    out[model]["encompassing"] = {"b_model": [round(b[0], 2), [round(lo[0], 2), round(hi[0], 2)]], "b_qstar": [round(b[1], 2), [round(lo[1], 2), round(hi[1], 2)]],
                                  "share_boot_b_qstar_le_0": round(float((bs[:, 1] <= 0).mean()), 3)}
    print(model, "encompassing", out[model]["encompassing"])
json.dump(out, open(os.path.join(HERE, "implied.json"), "w"), indent=1)
