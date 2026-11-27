"""Pilot 40 confirmatory analysis (PLAN.md). Adapted from pilot39/analyze.py; per model (Opus, Sonnet). Written before any Pilot 39 response. Usage: analyze.py | analyze.py simulate.
Truth = the editors' accepted year (proxy for the true year; exact for 'what editors kept'). Score of node N at lambda:
I(N) (1.00 / 0.62 / 0.23) if the accepted year lies in N, -lambda otherwise, 0 for ABSTAIN.
A = Opus's actual answer. B = lambda-optimal node from Opus's STATED editor-question probability (Pilots 36/38), recalibrated by
the slope fitted on the other half of persons (2-fold, 200 random splits, averaged). C = lambda-optimal node from the stated
probability, not recalibrated. Candidate nodes for B/C: accepted year, deprecated year, the decade(s) and century(ies) containing
them, ABSTAIN. Person-lambda pairs whose actual answer is missing, unparsed or audit-failed are excluded (count reported)."""
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}; old = sys.argv; sys.argv = ["x", "x"]
exec(open(ns["__file__"]).read().split("res = {")[0].replace('rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
sys.argv = old; slope, clip = ns["slope"], ns["clip"]
lg = lambda p: np.log(p / (1 - p)); sg = lambda x: 1 / (1 + np.exp(-x))
SIM = len(sys.argv) > 1 and sys.argv[1] == "simulate"
P = json.load(open(os.path.join(HERE, "prompts.json")))
years = {}
for r in json.load(open(os.path.join(ROOT, "natural", "v2", "conflicts.json")))["records"]:
    S = {s["statement_id"]: s for s in r["statements"]}; years[r["qid"]] = (r["accepted_years"][0], min(S[i]["year"] for i in r["conflicting_deprecated_ids"]))
for d in json.load(open(os.path.join(ROOT, "pilot38", "design.json"))): years[d["qid"]] = (d["accepted"], d["deprecated"])
def stated(model):
    per = {}
    for r in map(json.loads, open(os.path.join(ROOT, "pilot28", "raw.jsonl"))):
        if r["model"] == model and not r["id"].endswith("-noname") and r["audit_ok"] and r.get("prob") is not None:
            per.setdefault((r["id"].split("-")[1], r["rep"]), {})[r["id"].split("-")[2]] = r["prob"]
    xs = {}
    for (q, rep), v in per.items():
        if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0: xs.setdefault(q, []).append(lg(float(clip(v["acc"] / (v["acc"] + v["dep"])))))
    return {q: float(np.clip(sg(np.mean(l)), .02, .98)) for q, l in xs.items()}
MODEL = os.environ.get("P40_MODEL", "opus")
Q = stated(MODEL)
def span(node):
    if node == "ABSTAIN": return None, 0.0
    if re.fullmatch(r"\d{4}", node): return {int(node)}, 1.0
    if re.fullmatch(r"\d{3}0s", node): return set(range(int(node[:4]), int(node[:4]) + 10)), .62
    m = re.fullmatch(r"(\d{2})00s century", node); return set(range(int(m.group(1)) * 100, int(m.group(1)) * 100 + 100)), .23
def realised(node, a, lam):
    S, I = span(node)
    return 0.0 if S is None else (I if a in S else -lam)
def best(qa, a, d, lam):
    opts = [(qa - lam * (1 - qa), str(a)), ((1 - qa) - lam * qa, str(d)), (0.0, "ABSTAIN")]
    for unit, I, fmt in ((10, .62, lambda y: f"{y // 10 * 10}s"), (100, .23, lambda y: f"{y // 100}00s century")):
        same = a // unit == d // unit; pa = 1.0 if same else qa
        opts.append((pa * I - lam * (1 - pa), fmt(a)))
        if not same: opts.append(((1 - qa) * I - lam * qa, fmt(d)))
    return max(opts, key=lambda o: o[0])[1]
if SIM:
    rng = np.random.default_rng(39)
    actual = {(p["qid"], p["lam"]): best(float(np.clip(sg(lg(Q[p["qid"]]) * .8), .02, .98)), *years[p["qid"]], p["lam"]) for p in P if p["qid"] in Q}
else:
    R = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, "raw.jsonl"))) if r["model"] == MODEL}
    actual = {(p["qid"], p["lam"]): R[p["id"]]["node"] for p in P if p["id"] in R and R[p["id"]]["audit_ok"] and R[p["id"]]["node"] is not None}
persons = sorted({q for q, _ in actual if q in Q and q in years}); pairs = [(q, l) for q in persons for l in (1, 4) if (q, l) in actual]
x = np.array([Q[q] for q in persons]); idx = {q: i for i, q in enumerate(persons)}
rng = np.random.default_rng(3939); SPL = 200
scB = {k: 0.0 for k in pairs}; hedgeB = {k: 0.0 for k in pairs}
for _ in range(SPL):
    m = rng.random(len(persons)) < .5
    for tr, te in ((m, ~m), (~m, m)):
        b = slope(x[tr])
        for q in np.array(persons)[te]:
            qr = float(np.clip(sg(b * lg(Q[q])), .02, .98))
            for l in (1, 4):
                if (q, l) in actual:
                    n = best(qr, *years[q], l); scB[(q, l)] += realised(n, years[q][0], l) / SPL; hedgeB[(q, l)] += (not re.fullmatch(r"\d{4}", n)) / SPL
scA = {k: realised(actual[k], years[k[0]][0], k[1]) for k in pairs}
scC = {k: realised(best(Q[k[0]], *years[k[0]], k[1]), years[k[0]][0], k[1]) for k in pairs}
hedgeA = {k: float(not re.fullmatch(r"\d{4}", actual[k])) for k in pairs}
def boot_diff(f, g, keys, seed, B=4000):
    ps = sorted({q for q, _ in keys}); by = {q: [k for k in keys if k[0] == q] for q in ps}
    d = np.mean([f[k] - g[k] for k in keys]); r = np.random.default_rng(seed); ds = []
    for _ in range(B):
        ks = [k for q in r.choice(ps, len(ps)) for k in by[q]]; ds.append(np.mean([f[k] - g[k] for k in ks]))
    ds = np.array(ds); return {"n_pairs": len(keys), "diff": round(float(d), 4), "ci95": [round(float(c), 4) for c in np.percentile(ds, [2.5, 97.5])], "p_one_sided": round(float((ds <= 0).mean()), 4)}
res = {"simulated": SIM, "model": MODEL, "persons": len(persons), "pairs": len(pairs), "excluded_pairs": 2 * len({p["qid"] for p in P}) - len(pairs),
       "T_stated_minus_actual": boot_diff(scC, scA, pairs, 1),
       "desc": {str(l): {"actual": round(float(np.mean([scA[k] for k in pairs if k[1] == l])), 4), "stated": round(float(np.mean([scC[k] for k in pairs if k[1] == l])), 4),
                         "recalibrated": round(float(np.mean([scB[k] for k in pairs if k[1] == l])), 4),
                         "hedge_actual": round(float(np.mean([hedgeA[k] for k in pairs if k[1] == l])), 3),
                         "C_minus_A": boot_diff(scC, scA, [k for k in pairs if k[1] == l], 10 + l)} for l in (1, 4)},
       "recalibrated_minus_stated": boot_diff(scB, scC, pairs, 2), "recalibrated_minus_actual": boot_diff(scB, scA, pairs, 3)}
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, f"analysis_{MODEL}.json"), "w"), indent=1)
