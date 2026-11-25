"""Independent-adjudicator analysis (PLAN.md). H1 on the census; H2 calibration on Pilot 11 persons; H3 descriptive."""
import json, os, re, glob, sys
import numpy as np
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
recs = {r["qid"]: r for r in json.load(open(os.path.join(HERE, "..", "v2", "conflicts.json")))["records"]}
ids = json.load(open(os.path.join(HERE, "ids.json")))["ids"]
CITE = {"gnd": re.compile(r"Integrated Authority File|\bGND\b|Deutsche Nationalbibliothek|Virtual International Authority File", re.I),
        "loc": re.compile(r"Library of Congress|LCNAF|Virtual International Authority File", re.I)}
DOM = {"gnd": ("d-nb.info", "lobid.org", "viaf.org"), "loc": ("id.loc.gov", "loc.gov", "viaf.org")}
def cited(r, kind):
    for s in r["statements"]:
        if any(CITE[kind].search(x or "") for x in s.get("stated_in_labels", [])): return True
        for ref in s.get("references", []):
            if any(CITE[kind].search(x.get("label") or "") for x in ref.get("stated_in", [])): return True
            if any(d.endswith(dm) for d in ref.get("url_domains", []) for dm in DOM[kind]): return True
    return False
def gnd_year(i):
    d = json.load(open(os.path.join(HERE, "raw", f"gnd_{i}.json")))
    if d["http"] != "200": return None
    b = json.loads(d["body"]).get("dateOfBirth") or []
    m = re.match(r"^-?(\d{4})", b[0]) if b else None
    return int(m.group(1)) if m else None
def loc_year(i):
    d = json.load(open(os.path.join(HERE, "raw", f"loc_{i}.json")))
    if d["http"] != "200": return None
    for n in json.loads(d["body"]):
        if n.get("@id", "").rstrip("/").endswith("/authorities/names/" + i):
            for lab in n.get("http://www.loc.gov/mads/rdf/v1#authoritativeLabel", []):
                h = lab.get("@value", "")
                if re.search(r"ca\.|fl\.|\?", h): return None
                m = re.search(r", (?:b\. )?(\d{4})-", h) or re.search(r", b\. (\d{4})\b", h)
                return int(m.group(1)) if m else None
    return None
verdict, detail = {}, {}
for q, r in recs.items():
    acc = set(r["accepted_years"])
    dep = {s["year"] for s in r["statements"] if s["statement_id"] in r["conflicting_deprecated_ids"]} - acc
    ys = []
    for kind, fn in (("gnd", gnd_year), ("loc", loc_year)):
        if cited(r, kind): continue
        for i in ids.get(q, {}).get(kind, []):
            y = fn(i)
            if y is not None: ys.append((kind, y))
    if not ys: continue
    hits = {"acc" if y in acc else "dep" if y in dep else "neither" for _, y in ys}
    v = "accepted" if hits == {"acc"} else "deprecated" if hits == {"dep"} else "split" if {"acc", "dep"} <= hits else "neither" if hits == {"neither"} else "mixed_neither"
    verdict[q] = v; detail[q] = ys
from collections import Counter
cnt = Counter(verdict.values()); res = {"verdicts": dict(cnt)}
k, n = cnt["accepted"], cnt["accepted"] + cnt["deprecated"]
bt = binomtest(k, n, 0.5, alternative="greater"); ci = binomtest(k, n).proportion_ci(method="wilson")
res["H1"] = {"accepted": k, "resolved": n, "rate": round(k / n, 3), "wilson95": [round(ci.low, 3), round(ci.high, 3)], "p_one_sided": float(f"{bt.pvalue:.3g}")}
res["by_adjudicator"] = {kind: dict(Counter(("acc" if y in set(recs[q]["accepted_years"]) else "other") for q, ys in detail.items() for kk, y in ys if kk == kind)) for kind in ("gnd", "loc")}
# H2: existing Pilot 11/11b verbal forecasts, renormalised, scored against the authority verdict
sys.argv = [sys.argv[0]]; ns = {"__file__": os.path.join(ROOT, "pilot11", "followup", "renorm.py")}
exec(open(ns["__file__"]).read().split("out = {}")[0], ns)
ps = {"__file__": os.path.join(ROOT, "theory", "checks", "proxy_slope.py")}
load, lg, clip, fit, slope_ci = ns["load"], ns["lg"], ns["clip"], ns["fit"], ns["slope_ci"]
res["H2"] = {}
for model in ("haiku", "sonnet", "opus"):
    pr = load(model); rows = {}
    for q, v in pr.items():
        if verdict.get(q) not in ("accepted", "deprecated") or v["acc"] + v["dep"] <= 0: continue
        qa = clip(v["acc"] / (v["acc"] + v["dep"])); ya = 1 if verdict[q] == "accepted" else 0
        rows[q] = [(lg(qa), ya), (lg(1 - qa), 1 - ya)]
    if len(rows) < 8: res["H2"][model] = {"n": len(rows)}; continue
    b, ci2 = slope_ci(rows)
    qs = np.array([1 / (1 + np.exp(-r[0][0])) for r in rows.values()]); rng = np.random.default_rng(1); sims = []
    for _ in range(4000):
        e = rng.random(len(qs)) < qs; x = np.concatenate([lg(qs), lg(1 - qs)]); y = np.concatenate([e, ~e]).astype(float); sims.append(fit(x, y)[1])
    res["H2"][model] = {"n": len(rows), "authority_disagrees_with_editors": sum(1 for q in rows if verdict[q] == "deprecated"),
                        "slope": round(float(b), 2), "ci95": [round(float(c), 2) for c in ci2], "null_p": round(float(np.mean(np.array(sims) >= b)), 4)}
json.dump({"result": res, "verdict": verdict, "detail": detail}, open(os.path.join(HERE, "results.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
