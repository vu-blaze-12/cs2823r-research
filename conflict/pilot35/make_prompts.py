"""Pilot 35 (PLAN.md): invented-name versions of Pilot 16's 270 editor prompts (135 persons), built exactly as Pilot 26's
'noname' arm: real name -> invented name everywhere (Pilot 20's name lists, new seed, no reuse of Pilot 20 names), source labels
containing a token of the real name -> 'a biographical dictionary', document order and description unchanged."""
import json, os, re, random
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
v2 = {r["qid"]: r for r in json.load(open(os.path.join(ROOT, "natural", "v2", "conflicts.json")))["records"]}
P16 = json.load(open(os.path.join(ROOT, "pilot16", "prompts.json")))
src = open(os.path.join(ROOT, "pilot20", "make_prompts.py")).read()
FIRST = eval(re.search(r"FIRST = (\[.*?\])", src).group(1)); LAST = eval(re.search(r"LAST = (\[.*?\])", src).group(1))
used20 = {re.search(r"records about (.+?)\. They kept", p["prompt"]).group(1) for p in json.load(open(os.path.join(ROOT, "pilot20", "prompts.json"))) if p["id"].endswith("-anon")}
rng = random.Random(35); names, used = {}, set(used20)
toks = lambda lab: [x for x in re.split(r"[\s,.()\-]+", lab) if len(x) >= 3]
out, miss = [], []
for p in P16:
    q = p["id"].split("-")[1]; side = p["id"].split("-")[2]
    if q not in v2: miss.append(q); continue
    label = v2[q]["label"]
    if q not in names:
        while True:
            fn = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            if fn not in used: used.add(fn); names[q] = fn; break
    lines = []
    for line in p["prompt"].split("\n"):
        m = re.match(r'^(\[\d+\] Source: )(.+?)(\. ".*)$', line)
        if m and any(k.lower() in m.group(2).lower() for k in toks(label)): line = m.group(1) + "a biographical dictionary" + m.group(3)
        lines.append(line)
    t = "\n".join(lines).replace(label, names[q])
    if label in t: miss.append(q + "-leak"); continue
    out.append({"id": f"p35-{q}-{side}-invented", "qid": q, "prompt": t})
json.dump(out, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
print(len(out), "invented prompts;", len(set(o["qid"] for o in out)), "persons; missing:", miss[:5], len(miss))
