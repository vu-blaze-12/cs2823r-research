"""Decision cost of Opus's underconfidence (COST_PLAN.md, pre-specified before computing). Exploratory secondary analysis."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "opus"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
slope = ns["slope"]
lg = lambda p: np.log(p / (1 - p)); sg = lambda x: 1 / (1 + np.exp(-x))
K_OOS = 1.65  # fixed in COST_PLAN.md (Pilot 23 mean-forecast slope, disjoint persons)
T = [0.1, 0.3, 0.5, 0.7, 0.9]
gold = {g["id"]: g for g in json.load(open(os.path.join(HERE, "gold.json")))}
rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, "raw_opus.jsonl"))) if r["audit_ok"]}
V = {}
for r in map(json.loads, open(os.path.join(ROOT, "pilot16", "raw_opus.jsonl"))):
    if r["audit_ok"] and r.get("prob") is not None: V.setdefault((r["id"].split("-")[1], r["id"].split("-")[2]), r["prob"])
qids = sorted({g["qid"] for g in gold.values()})
persons = []
for q in qids:
    a, d = V.get((q, "acc")), V.get((q, "dep"))
    if a is None or d is None or a + d <= 0: continue
    dec = {}
    for side in ("acc", "dep"):
        y = gold[f"p17-{q}-{side}-T0"]["year"]
        for k in range(5):
            r = rows.get(f"p17-{q}-{side}-T{k}")
            dec[(side, k)] = None if (r is None or r["node"] not in (str(y), "ABSTAIN")) else r["node"] == str(y)
    if any(v is None for v in dec.values()): continue
    persons.append({"q": q, "qacc": float(np.clip(a / (a + d), .02, .98)), "dec": dec})
def score(bet, side, t):  # editors kept the accepted value
    if not bet: return 0.0
    return 1.0 if side == "acc" else -t / (1 - t)
def person_score(p, belief_acc):  # belief_acc=None -> Opus's actual decisions
    s = []
    for side in ("acc", "dep"):
        for k, t in enumerate(T):
            if belief_acc is None: bet = p["dec"][(side, k)]
            else: bet = (belief_acc if side == "acc" else 1 - belief_acc) > t
            s.append(score(bet, side, t))
    return float(np.mean(s))
n = len(persons); qa = np.array([p["qacc"] for p in persons])
A = np.array([person_score(p, None) for p in persons])
B = np.array([person_score(p, p["qacc"]) for p in persons])
C = np.array([person_score(p, sg(K_OOS * lg(p["qacc"]))) for p in persons])
Cp = []
for i, p in enumerate(persons):
    k = slope(np.delete(qa, i)); Cp.append(person_score(p, sg(k * lg(p["qacc"]))))
Cp = np.array(Cp)
def cmp(x, y, B=4000):
    d = x - y; rng = np.random.default_rng(17)
    bs = [d[rng.integers(0, n, n)].mean() for _ in range(B)]
    perm = [(d * rng.choice([-1, 1], n)).mean() for _ in range(B)]
    return {"diff": round(float(d.mean()), 4), "ci95": [round(float(c), 4) for c in np.percentile(bs, [2.5, 97.5])],
            "p_one_sided_perm": round(float(np.mean(np.array(perm) >= d.mean())), 4), "persons_better": int((d > 0).sum()), "persons_worse": int((d < 0).sum())}
res = {"persons": n, "k_oos": K_OOS, "mean_score_per_menu": {"A_actual": round(float(A.mean()), 4), "B_stated": round(float(B.mean()), 4),
       "C_stated_corrected_oos": round(float(C.mean()), 4), "Cprime_loo": round(float(Cp.mean()), 4), "D_abstain": 0.0},
       "primary_C_minus_A": cmp(C, A), "B_minus_A": cmp(B, A), "C_minus_B": cmp(C, B), "Cprime_minus_A": cmp(Cp, A)}
json.dump(res, open(os.path.join(HERE, "cost.json"), "w"), indent=1); print(json.dumps(res, indent=1))
