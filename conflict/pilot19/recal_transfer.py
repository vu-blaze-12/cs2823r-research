"""RECAL_PLAN.md: fit stretch k on Pilot 16 (per model), test on Pilot 19 fresh persons."""
import json, os, numpy as np
from scipy.optimize import minimize_scalar
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
lg = lambda p: np.log(p / (1 - p)); sg = lambda x: 1 / (1 + np.exp(-x))
def pairs(path, keep=None):
    rows = {}
    for r in map(json.loads, open(path)):
        if r["audit_ok"] and r.get("prob") is not None: rows.setdefault(r["id"], r["prob"])
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return np.array([min(max(v["acc"] / (v["acc"] + v["dep"]), .02), .98) for k, v in per.items()
                     if (keep is None or k in keep) and "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0])
keep = set(json.load(open(os.path.join(HERE, "screen.json")))["keep"]); out = {}
for m in ("opus", "sonnet", "haiku"):
    q16 = pairs(os.path.join(ROOT, "pilot16", f"raw_{m}.jsonl")); q19 = pairs(os.path.join(HERE, f"raw_editor_{m}.jsonl"), keep)
    k = minimize_scalar(lambda k: np.sum(np.logaddexp(0, -k * lg(q16))), bounds=(0.05, 20), method="bounded").x
    raw = -np.log(q19); cal = -np.log(sg(k * lg(q19))); d = raw - cal
    rng = np.random.default_rng(10); perm = np.array([(d * rng.choice([-1, 1], len(d))).mean() for _ in range(20000)])
    out[m] = {"k_fit_on_p16": round(float(k), 3), "n_p19": len(q19), "logloss_raw": round(float(raw.mean()), 4), "logloss_recal": round(float(cal.mean()), 4),
              "p_one_sided": round(float((np.sum(perm >= d.mean()) + 1) / (len(perm) + 1)), 4),
              "brier_raw": round(float(((1 - q19) ** 2).mean()), 4), "brier_recal": round(float(((1 - sg(k * lg(q19))) ** 2).mean()), 4),
              "k_oracle_on_p19": round(float(minimize_scalar(lambda kk: np.sum(np.logaddexp(0, -kk * lg(q19))), bounds=(0.05, 20), method="bounded").x), 3)}
    print(m, out[m])
json.dump(out, open(os.path.join(HERE, "recal_transfer.json"), "w"), indent=1)
