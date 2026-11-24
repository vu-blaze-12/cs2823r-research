"""Which amendment-resolution rule reproduces each non-ideal lambda=0 answer? Rules use ACTUAL file order."""
import json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gen_long import NAMES, ideal_idx
items = json.load(open(os.path.join(HERE, "items3.json")))
AM = re.compile(r"Catalogue amendment dated (\d+): the reliability of (.+?) is ([0-9.]+)\.")
RULES = ("latest_dated", "earliest_dated", "first_in_file", "last_in_file", "ignore_amendments", "shallow_refs")

def answer(k, path, rule):
    it = items[k]; cat = it["catalogue"]; seq = collections.defaultdict(list)
    for line in open(path):
        m = AM.search(line)
        if m: seq[m.group(2)].append((int(m.group(1)), float(m.group(3))))
    def res(v, top=True):
        e = cat[v]
        if e["ref"] is not None:
            if rule == "shallow_refs" and top:
                t = cat[e["ref"]]; return t["base"] if t["base"] is not None else 0.5
            return res(e["ref"], False)
        s = seq.get(v)
        if not s or rule == "ignore_amendments": return e["base"]
        return {"latest_dated": max(s)[1], "earliest_dated": min(s)[1], "first_in_file": s[0][1], "last_in_file": s[-1][1],
                "shallow_refs": max(s)[1]}[rule]
    live = [t for t in it["notices"] if not t["voided"]]
    spec = {"sources": [{"level": s["level"], "r": res(s["vol"]), "claim": s["claim"]} for s in it["sources"]],
            "corrections": [{"target": t["target"], "r": t["r"]} for t in live]}
    return NAMES[ideal_idx(spec)[0]]

gold = {g["id"]: g for f in ("gold3.json", "gold3c.json", "gold4.json", "gold4b.json") for g in json.load(open(os.path.join(HERE, f)))}
prompts = {p["id"]: p for f in ("prompts3.json", "prompts3c.json", "prompts4.json", "prompts4b.json") for p in json.load(open(os.path.join(HERE, f)))}
for model in ("haiku", "sonnet"):
    tally = collections.Counter(); nerr = 0
    for f in ("analysis3", "analysis3c", "analysis4", "analysis4b"):
        p = os.path.join(HERE, f"{f}_{model}.json")
        if not os.path.exists(p): continue
        for pid, r in json.load(open(p))["records"].items():
            if r["lam"] != 0 or r["ideal_hit"] or r["node"] is None: continue
            g = gold[pid]; k = int(re.search(r"item(\d+)", pid).group(1)); nerr += 1
            hits = [ru for ru in RULES[1:] if answer(k, prompts[pid]["path"], ru) == r["node"]]
            for h in hits: tally[h] += 1
            if not hits: tally["none_of_these"] += 1
    print(model, "valid non-ideal lambda=0 answers:", nerr, dict(tally))
    # base rates: how often does each rule's answer differ from ideal at all (eligibility)
