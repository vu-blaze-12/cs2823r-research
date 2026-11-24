"""Audit: recompute the 'positional amendment' trap from the ACTUAL file order of each archive (gen_long3 computed it
from list order, but render() shuffles blocks). Reports captures under the file-order definition."""
import json, os, re, sys, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gen_long import NAMES, ideal_idx
items = json.load(open(os.path.join(HERE, "items3.json")))
AM = re.compile(r"Catalogue amendment dated (\d+): the reliability of (.+?) is ([0-9.]+)\.")

def file_resolve(cat, vol, last):
    e = cat[vol]
    if e["ref"] is not None: return file_resolve(cat, e["ref"], last)
    return last.get(vol, e["base"]) if e["amend"] else e["base"]

def pos_answer(k, path):
    it = items[k]; cat = it["catalogue"]; last = {}
    for line in open(path):
        m = AM.search(line)
        if m: last[m.group(2)] = float(m.group(3))
    live = [t for t in it["notices"] if not t["voided"]]
    spec = {"sources": [{"level": s["level"], "r": file_resolve(cat, s["vol"], last), "claim": s["claim"]} for s in it["sources"]],
            "corrections": [{"target": t["target"], "r": t["r"]} for t in live]}
    return NAMES[ideal_idx(spec)[0]]

gold = {g["id"]: g for f in ("gold3.json", "gold3c.json", "gold4.json", "gold4b.json") for g in json.load(open(os.path.join(HERE, f)))}
prompts = {p["id"]: p for f in ("prompts3.json", "prompts3c.json", "prompts4.json", "prompts4b.json") for p in json.load(open(os.path.join(HERE, f)))}
res = collections.defaultdict(lambda: [0, 0, 0, 0])  # eligible(file), captured(file), eligible(list), captured(list)
for model in ("haiku", "sonnet"):
    for f in ("analysis3", "analysis3c", "analysis4", "analysis4b"):
        p = os.path.join(HERE, f"{f}_{model}.json")
        if not os.path.exists(p): continue
        for pid, r in json.load(open(p))["records"].items():
            if r["lam"] != 0: continue
            g = gold[pid]; k = g["item"] if isinstance(g["item"], int) else int(re.search(r"item(\d+)", pid).group(1))
            cond = f + ("-" + g.get("cond", "") if f == "analysis3" else "")
            fa = pos_answer(k, prompts[pid]["path"]); la = (g.get("traps_L0") or {}).get("reliability_positional")
            key = (model, cond)
            if fa not in g["ideal"]: res[key][0] += 1; res[key][1] += r["node"] == fa
            if la and la not in g["ideal"]: res[key][2] += 1; res[key][3] += r["node"] == la
for (m, c), v in sorted(res.items()):
    print(f"{m:7s} {c:18s} file-order trap: {v[1]}/{v[0]} captured | list-order trap (as reported): {v[3]}/{v[2]}")
