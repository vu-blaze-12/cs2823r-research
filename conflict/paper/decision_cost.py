"""Exploratory (not pre-registered; asked by review round 3: does the underconfidence cost anything downstream?).
For each clean-channel Opus editor-question person (Pilots 30, 28 named, 36 named, 38), take q = P(accepted year) and
choose the paper's lambda-optimal node among {accepted year, deprecated year, their decade(s), century(ies), ABSTAIN}
(I = 1.00 / 0.62 / 0.23; wrong answer costs lambda). Compare realised scores, with the editors' accepted year as truth, of
(a) stated q and (b) q recalibrated by the slope fitted on the OTHER half of persons (2-fold cross-fitting, 200 random splits).
Persons are bootstrapped (2,000) for a CI on the per-person score difference (b - a), per lambda."""
import json, os, sys
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}; old = sys.argv; sys.argv = ["x", "x"]
exec(open(ns["__file__"]).read().split("res = {")[0].replace('rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
sys.argv = old; slope, clip = ns["slope"], ns["clip"]
lg = lambda p: np.log(p / (1 - p)); sg = lambda x: 1 / (1 + np.exp(-x))
def per(path, pred):
    P = {}
    for r in map(json.loads, open(os.path.join(ROOT, path))):
        if pred(r) and r["audit_ok"] and r.get("prob") is not None: P.setdefault(r["id"].split("-")[1], {}).setdefault(r["id"].split("-")[2], []).append(r["prob"])
    out = {}
    for q, v in P.items():
        if "acc" in v and "dep" in v:
            xs = [clip(a / (a + d)) for a, d in zip(v["acc"], v["dep"]) if a + d > 0]
            if xs: out[q] = float(np.clip(sg(np.mean([lg(x) for x in xs])), .02, .98))
    return out
years = {}
for r in J("natural", "v2", "conflicts.json")["records"]:
    S = {s["statement_id"]: s for s in r["statements"]}; years[r["qid"]] = (r["accepted_years"][0], min(S[i]["year"] for i in r["conflicting_deprecated_ids"]))
for d in J("pilot38", "design.json"): years[d["qid"]] = (d["accepted"], d["deprecated"])
X = {}
X.update(per("pilot30/raw.jsonl", lambda r: r["model"] == "opus"))
X.update(per("pilot28/raw.jsonl", lambda r: r["model"] == "opus" and not r["id"].endswith("-noname")))
X.update(per("pilot36/raw_editor_opus.jsonl", lambda r: r["id"].endswith("-named")))
X.update(per("pilot38/raw_editor_opus.jsonl", lambda r: True))
Q = sorted(q for q in X if q in years); x = np.array([X[q] for q in Q]); A = np.array([years[q][0] for q in Q]); D = np.array([years[q][1] for q in Q])
def score(qa, a, d, lam):
    """lambda-optimal node given P(a) = qa; realised score with a as truth."""
    opts = [(qa * 1.0 - lam * (1 - qa), 1.0), ((1 - qa) * 1.0 - lam * qa, -lam), (0.0, 0.0)]
    for unit, I in ((10, .62), (100, .23)):
        same = a // unit == d // unit
        pa = 1.0 if same else qa
        opts.append((pa * I - lam * (1 - pa), I))                     # node containing a
        if not same: opts.append(((1 - qa) * I - lam * qa, -lam))     # node containing d only
    return max(opts, key=lambda o: o[0])[1]
LAMS = (0.25, 0.5, 1.0, 2.0, 4.0); rng = np.random.default_rng(2823); res = {"persons": len(Q), "by_lambda": {}}
for lam in LAMS:
    base = np.array([score(x[i], A[i], D[i], lam) for i in range(len(Q))])
    rec = np.zeros(len(Q))
    for _ in range(200):
        m = rng.random(len(Q)) < .5
        for tr, te in ((m, ~m), (~m, m)):
            b = slope(x[tr]); xr = np.clip(sg(b * lg(x[te])), .02, .98)
            rec[te] += np.array([score(xr[k], a, d, lam) for k, a, d in zip(range(te.sum()), A[te], D[te])])
    rec /= 200; diff = rec - base
    bs = [diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(2000)]
    res["by_lambda"][str(lam)] = {"stated_mean": round(float(base.mean()), 4), "recalibrated_mean": round(float(rec.mean()), 4),
                                 "diff": round(float(diff.mean()), 4), "ci95": [round(float(c), 4) for c in np.percentile(bs, [2.5, 97.5])],
                                 "abstain_stated": round(float(np.mean(base == 0)), 3)}
print(json.dumps(res, indent=1)); json.dump(res, open(os.path.join(ROOT, "paper", "decision_cost.json"), "w"), indent=1)
