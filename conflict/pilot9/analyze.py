"""Pre-registered analysis for pilot 9 (PLAN.md). Needs raw_sonnet.jsonl (../pilot/collect.py)."""
import json, os, sys, collections, re
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__)); NAT = os.path.join(HERE, "..", "natural")
sys.path.insert(0, os.path.join(HERE, "..", "pilot7"))
design = {d["id"]: d for d in json.load(open(os.path.join(HERE, "design.json")))}
rows = [json.loads(l) for l in open(os.path.join(HERE, "raw_sonnet.jsonl"))]
rows = [r for r in rows if r["audit_ok"]]
def load(p):
    d = json.load(open(p)); return d["records"] if isinstance(d, dict) else d
pool = {r["qid"]: r for r in load(os.path.join(NAT, "raw_wikidata.json")) + load(os.path.join(NAT, "v2", "raw.json"))}
per, W, L = {}, collections.Counter(), collections.Counter()
for q, r in pool.items():
    acc, dep = set(r.get("accepted_statement_ids", [])), set(r.get("conflicting_deprecated_ids", []))
    w, l = collections.Counter(), collections.Counter()
    for s in r["statements"]:
        for src in set(s.get("stated_in_labels", [])):
            if s["statement_id"] in acc: w[src] += 1
            elif s["statement_id"] in dep: l[src] += 1
    per[q] = (w, l); W.update(w); L.update(l)
def loo(src, q):
    w, l = per.get(q, (collections.Counter(), collections.Counter())); a, b = W[src] - w[src], L[src] - l[src]
    return (a + 1) / (a + b + 2), a + b
v2 = {r["qid"]: r for r in load(os.path.join(NAT, "v2", "conflicts.json"))}
def span(node):
    if node is None: return None, None
    if node == "ABSTAIN": return "root", set(range(1600, 2000))
    if re.fullmatch(r"\d{4}", node): return "year", {int(node)}
    if re.fullmatch(r"\d{3}0s", node): return "decade", set(range(int(node[:4]), int(node[:4]) + 10))
    m = re.fullmatch(r"(\d{2})00s century", node)
    return ("century", set(range(int(m.group(1)) * 100, int(m.group(1)) * 100 + 100))) if m else (None, None)
rec = {}
for r in rows:
    d = design[r["id"]]; lvl, S = span(r["node"])
    if S is None: side = "invalid"
    else:
        a = d["accepted"] in S; dp = any(y in S for y in d["deprecated"])
        side = "accepted" if a and not dp else "deprecated" if dp and not a else "cover" if a and dp else "other"
    rec[r["id"]] = dict(d, level=lvl, side=side)
known = {v["qid"] for v in rec.values() if v["cond"] == "closed" and v["level"] == "year" and v["side"] == "accepted"}
items = []
for v in rec.values():
    if v["cond"] != "docs" or v["lam"] != 0 or v["qid"] in known or v["side"] not in ("accepted", "deprecated"): continue
    r = v2[v["qid"]]
    def best(ids):
        rs = [loo(src, v["qid"]) for s in r["statements"] if s["statement_id"] in ids for src in s["stated_in_labels"]]
        rs = [x for x, n in rs if n > 0]
        return max(rs) if rs else None
    ra, rd = best(set(r["accepted_statement_ids"])), best(set(r["conflicting_deprecated_ids"]))
    if ra is None or rd is None or abs(ra - rd) < 1e-12: continue
    items.append(dict(model_acc=v["side"] == "accepted", rule_acc=ra > rd))
b = sum(x["rule_acc"] and not x["model_acc"] for x in items); c = sum(x["model_acc"] and not x["rule_acc"] for x in items)
agree = sum(x["model_acc"] == x["rule_acc"] for x in items)
out = {"n_rows": len(rows), "memorized": len(known),
       "test1_accuracy": {"n": len(items), "model": sum(x["model_acc"] for x in items), "rule": sum(x["rule_acc"] for x in items),
                          "rule_only": b, "model_only": c, "mcnemar_one_sided_p": round(binomtest(b, b + c, 0.5, alternative="greater").pvalue, 4) if b + c else None},
       "test2_agreement": {"agree": agree, "n": len(items), "binom_one_sided_p": round(binomtest(agree, len(items), 0.5, alternative="greater").pvalue, 4) if items else None},
       "descriptive": {f"docs_L{l}": dict(collections.Counter(v["side"] for v in rec.values() if v["cond"] == "docs" and v["lam"] == l)) for l in (0, 4)}}
out["descriptive"]["backoff_L4"] = sum(v["level"] not in ("year", None) for v in rec.values() if v["cond"] == "docs" and v["lam"] == 4)
json.dump(out, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
