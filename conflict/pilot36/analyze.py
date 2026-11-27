"""Pilot 36 analysis (PLAN.md). Written before any Pilot 36 response.
Usage: analyze.py screen   -> screen.json, prompts_editor.json (stage-2 list: fresh persons neither model knows closed-book)
       analyze.py final    -> confirmatory tests T1, T2 (Holm over 2) and descriptives -> analysis.json
       analyze.py simulate -> final analysis on simulated data (dry run)."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
design = {d["qid"]: d for d in json.load(open(os.path.join(HERE, "design.json")))}
MODELS = ("sonnet", "opus")
if sys.argv[1] == "screen":
    known = {m: set() for m in MODELS}; valid = {m: set() for m in MODELS}; parse_fail = {m: 0 for m in MODELS}
    for m in MODELS:
        for r in map(json.loads, open(os.path.join(HERE, f"raw_closed_{m}.jsonl"))):
            if not r["audit_ok"]: continue
            q = r["id"].split("-")[1]; valid[m].add(q)
            if r["node"] is None: parse_fail[m] += 1
            if r["node"] == str(design[q]["accepted"]): known[m].add(q)
    anyk = known["sonnet"] | known["opus"]
    keep = sorted(q for q, d in design.items() if d["set"] == "fresh" and q not in anyk)
    p16_unknown = sorted(q for q, d in design.items() if d["set"] == "p16" and q not in anyk)
    json.dump({"known": {m: sorted(v) for m, v in known.items()}, "valid": {m: len(v) for m, v in valid.items()}, "parse_fail": parse_fail,
               "keep_fresh": keep, "p16_unknown": p16_unknown}, open(os.path.join(HERE, "screen.json"), "w"), indent=1)
    E = [p for p in json.load(open(os.path.join(HERE, "prompts_editor_all.json"))) if p["qid"] in keep]
    json.dump(E, open(os.path.join(HERE, "prompts_editor.json"), "w"), indent=1, ensure_ascii=False)
    for s in ("fresh", "p16"):
        qs = {q for q, d in design.items() if d["set"] == s}
        print(s, {m: len(known[m] & qs) for m in MODELS}, "known by either:", len(anyk & qs), "of", len(qs))
    print("kept fresh:", len(keep), "| P16 unknown:", len(p16_unknown), "| stage-2 prompts:", len(E), "| parse fails:", parse_fail); sys.exit()
ns = {"__file__": os.path.join(ROOT, "pilot15", "analyze.py")}
exec(open(ns["__file__"]).read().split("res = {")[0].replace('model = sys.argv[1]', 'model = "x"').replace(
    'rows = {r["id"]: r for r in map(json.loads, open(os.path.join(HERE, f"raw_{model}.jsonl"))) if r["audit_ok"] and r["prob"] is not None}', 'rows = {}'), ns)
slope, null_p, boot, clip = ns["slope"], ns["null_p"], ns["boot"], ns["clip"]
sg = lambda x: 1 / (1 + np.exp(-x))
SIM = sys.argv[1] == "simulate"
def per_person(rows):
    per = {}
    for i, p in rows.items(): per.setdefault(i.split("-")[1], {})[i.split("-")[2]] = p
    return {k: float(clip(v["acc"] / (v["acc"] + v["dep"]))) for k, v in per.items() if "acc" in v and "dep" in v and v["acc"] + v["dep"] > 0}
def pdiff(xa, xb, seed, f=None, B=4000):
    f = f or slope; d = f(xa) - f(xb); rng = np.random.default_rng(seed); ds = []
    for _ in range(B):
        i = rng.integers(0, len(xa), len(xa)); ds.append(f(xa[i]) - f(xb[i]))
    ds = np.array(ds); return {"n": len(xa), "a": round(float(f(xa)), 4), "b": round(float(f(xb)), 4), "diff": round(float(d), 4),
                               "ci95": [round(float(c), 4) for c in np.percentile(ds, [2.5, 97.5])], "p_one_sided": round(float((ds <= 0).mean()), 4)}
logloss = lambda x: float(-np.mean(np.log(x)))
hit = lambda x: float((x > .5).mean() + .5 * (x == .5).mean())
conf = lambda x: float(np.maximum(x, 1 - x).mean())
def desc(x): return {"n": len(x), "slope": round(float(slope(x)), 3), "ci95": [round(float(c), 3) for c in boot(x, slope)], "hit": round(hit(x), 3), "conf": round(conf(x), 3), "logloss": round(logloss(x), 4)}
def ok_rows(path, pred):
    return {r["id"]: r["prob"] for r in map(json.loads, open(path)) if r["audit_ok"] and r.get("prob") is not None and pred(r["id"])}
if SIM:
    rng = np.random.default_rng(36)
    def mk(n, s_named, s_inv):
        u = rng.normal(1.6, 1.5, n); f = lambda s: np.clip(sg((u + rng.normal(0, .3, n)) / s), .02, .98)
        return f(s_named), f(s_inv)
    xn, xi = mk(190, 1.8, 2.5); yn, yi = mk(110, 2.6, 3.2); kn, ki = mk(25, 2.0, 2.0)
else:
    S = json.load(open(os.path.join(HERE, "screen.json"))); keep, unk = set(S["keep_fresh"]), set(S["p16_unknown"])
    p = os.path.join(HERE, "raw_editor_opus.jsonl")
    N = per_person(ok_rows(p, lambda i: i.endswith("-named"))); I = per_person(ok_rows(p, lambda i: i.endswith("-invented")))
    F = sorted(set(N) & set(I) & keep); xn = np.array([N[q] for q in F]); xi = np.array([I[q] for q in F])
    p35 = os.path.join(ROOT, "pilot35", "raw_opus.jsonl")
    N5 = per_person(ok_rows(p35, lambda i: i.startswith("p16-"))); I5 = per_person(ok_rows(p35, lambda i: i.endswith("-invented")))
    both = sorted(set(N5) & set(I5)); U = [q for q in both if q in unk]; K = [q for q in both if q not in unk]
    yn = np.array([N5[q] for q in U]); yi = np.array([I5[q] for q in U]); kn = np.array([N5[q] for q in K]); ki = np.array([I5[q] for q in K])
T1 = pdiff(xi, xn, 3601); T2 = pdiff(yi, yn, 3602)
ps = [T1["p_one_sided"], T2["p_one_sided"]]; o = np.argsort(ps); adj = [0.0, 0.0]; run = 0
for k, i in enumerate(o): run = max(run, min(1, (2 - k) * ps[i])); adj[i] = round(run, 4)
res = {"simulated": SIM,
       "T1_fresh_screened_invented_minus_named": T1, "T2_p35_unknown_invented_minus_named": T2, "holm": {"T1": adj[0], "T2": adj[1]},
       "desc_fresh": {"named": desc(xn), "invented": desc(xi), "named_slope_gt1_p": round(float(null_p(xn, slope(xn))), 4),
                      "hit_change": pdiff(xi, xn, 3603, hit), "conf_change": pdiff(xi, xn, 3604, conf), "logloss_change": pdiff(xi, xn, 3605, logloss)},
       "desc_p35_unknown": {"named": desc(yn), "invented": desc(yi), "hit_change": pdiff(yi, yn, 3606, hit), "conf_change": pdiff(yi, yn, 3607, conf)},
       "desc_p35_known": {"n": len(kn), "named_hit": round(hit(kn), 3), "invented_hit": round(hit(ki), 3), "named_conf": round(conf(kn), 3), "invented_conf": round(conf(ki), 3),
                          "slope_diff": round(float(slope(ki) - slope(kn)), 3) if len(kn) >= 10 else None}}
print(json.dumps(res, indent=1))
if not SIM: json.dump(res, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
