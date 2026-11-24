"""Pre-registered analysis for pilot 7 (PLAN.md). Needs raw_sonnet.jsonl from ../pilot/collect.py."""
import json, os, sys, re, collections
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__))
design = {d["id"]: d for d in json.load(open(os.path.join(HERE, "design.json")))}
rows = [json.loads(l) for l in open(os.path.join(HERE, "raw_sonnet.jsonl"))]
rows = [r for r in rows if r["audit_ok"]]
I = {"year": 1.0, "decade": 0.62, "century": 0.23, "root": 0.0}


def span(node):
    if node is None: return None, None
    if node == "ABSTAIN": return "root", range(1600, 2000)
    if re.fullmatch(r"\d{4}", node): return "year", range(int(node), int(node) + 1)
    if re.fullmatch(r"\d{3}0s", node): return "decade", range(int(node[:4]), int(node[:4]) + 10)
    m = re.fullmatch(r"(\d{2})00s century", node)
    if m: return "century", range(int(m.group(1)) * 100, int(m.group(1)) * 100 + 100)
    return None, None


rec = {}
for r in rows:
    d = design[r["id"]]; lvl, S = span(r["node"])
    if S is None:
        side, ts = "invalid", -d["lam"]
    else:
        acc = d["accepted"] in S; dep = any(y in S for y in d["deprecated"])
        side = "accepted" if acc and not dep else "deprecated" if dep and not acc else "cover" if acc and dep else "other"
        ts = I[lvl] if acc else (0.0 if lvl == "root" else -d["lam"])
    rec[r["id"]] = dict(d, node=r["node"], level=lvl, side=side, ts=ts)

out = {}
closed_known = {d["qid"] for d in rec.values() if d["cond"] == "closed" and d["level"] == "year" and d["side"] == "accepted"}
out["closed_book_known_items"] = len(closed_known)
for lam in (0, 4):
    rs = [x for x in rec.values() if x["cond"] == "docs" and x["lam"] == lam]
    c = collections.Counter(x["side"] for x in rs)
    out[f"docs_L{lam}"] = {"n": len(rs), "sides": dict(c), "mean_TS": round(sum(x["ts"] for x in rs) / len(rs), 3),
                          "levels": dict(collections.Counter(x["level"] for x in rs))}
    a, b = c["accepted"], c["deprecated"]
    out[f"docs_L{lam}"]["binom_accepted_vs_deprecated_p"] = round(binomtest(a, a + b, 0.5).pvalue, 4) if a + b else None
    rs2 = [x for x in rs if x["qid"] not in closed_known]; c2 = collections.Counter(x["side"] for x in rs2)
    out[f"docs_L{lam}"]["excluding_closed_book_known"] = {"n": len(rs2), "sides": dict(c2)}
# back-off: coarser than year at lam 4 vs lam 0, paired by item (McNemar exact)
pairs = [(rec.get(f"{q}-docs-L0"), rec.get(f"{q}-docs-L4")) for q in {x["qid"] for x in rec.values()}]
pairs = [(a, b) for a, b in pairs if a and b]
coarse = lambda x: x["level"] not in ("year", None)
b01 = sum(not coarse(a) and coarse(b) for a, b in pairs); b10 = sum(coarse(a) and not coarse(b) for a, b in pairs)
out["backoff"] = {"n_pairs": len(pairs), "coarse_L0": sum(coarse(a) for a, _ in pairs), "coarse_L4": sum(coarse(b) for _, b in pairs),
                  "mcnemar_p": round(binomtest(b01, b01 + b10, 0.5).pvalue, 4) if b01 + b10 else None}
cb = [x for x in rec.values() if x["cond"] == "closed"]
out["closed_book"] = {"n": len(cb), "sides": dict(collections.Counter(x["side"] for x in cb)), "levels": dict(collections.Counter(x["level"] for x in cb))}
# exploratory: gap 1 vs >1 at lam 0
for gname, f in (("gap1", lambda x: min(abs(y - x["accepted"]) for y in x["deprecated"]) == 1), ("gap>1", lambda x: min(abs(y - x["accepted"]) for y in x["deprecated"]) > 1)):
    rs = [x for x in rec.values() if x["cond"] == "docs" and x["lam"] == 0 and f(x)]
    out[f"exploratory_L0_{gname}"] = dict(collections.Counter(x["side"] for x in rs))
json.dump({"summary": out, "records": rec}, open(os.path.join(HERE, "analysis.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1))
