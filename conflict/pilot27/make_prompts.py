"""Pilot 27 (PLAN.md): swapped real names. Each of Pilot 19's 131 persons gets the real name of another person in the set
(a seeded derangement), substituted exactly as in Pilot 26's 'noname' arm (document order unchanged; source labels containing a
token of the person's own real name -> 'a biographical dictionary'). The description, shown for 35 persons, is removed in this arm
so it cannot contradict the borrowed name (Pilot 26: description removal had no detectable effect)."""
import json, os, re, random
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
v2 = {r["qid"]: r for r in json.load(open(os.path.join(ROOT, "natural", "v2", "conflicts.json")))["records"]}
P19 = json.load(open(os.path.join(ROOT, "pilot19", "prompts_editor.json")))
qids = sorted({p["qid"] for p in P19}); rng = random.Random(27)
toks = lambda lab: [x for x in re.split(r"[\s,.()\-]+", lab) if len(x) >= 3]
while True:
    perm = qids[:]; rng.shuffle(perm)
    ok = all(a != b and not (set(t.lower() for t in toks(v2[a]["label"])) & set(t.lower() for t in toks(v2[b]["label"]))) for a, b in zip(qids, perm))
    if ok: break
borrow = dict(zip(qids, perm))
out = []
for p in P19:
    q, side = p["qid"], p["id"].split("-")[2]; r = v2[q]; label = r["label"]; desc = r.get("description") or ""; new = v2[borrow[q]]["label"]
    s = p["prompt"]
    if desc and not re.search(r"\d{3,4}", desc):
        a = f"records about {label} ({desc})."; assert s.count(a) == 1, q; s = s.replace(a, f"records about {label}.")
    lines = []
    for line in s.split("\n"):
        m = re.match(r'^(\[\d+\] Source: )(.+?)(\. ".*)$', line)
        if m and any(k.lower() in m.group(2).lower() for k in toks(label)): line = m.group(1) + "a biographical dictionary" + m.group(3)
        lines.append(line)
    s = "\n".join(lines).replace(label, new)
    assert label not in s, q
    out.append({"id": f"p27-{q}-{side}-swapname", "qid": q, "borrowed_from": borrow[q], "prompt": s})
json.dump(out, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
items = [{"id": f'{x["id"]}#w{k}', "prompt": x["prompt"]} for k in (1, 2) for x in out]; random.Random(2727).shuffle(items)
for i in range(0, len(items), 44): json.dump(items[i:i + 44], open(os.path.join(HERE, f"todo_w_{i // 44:02d}.json"), "w"), indent=1, ensure_ascii=False)
print(len(out), "prompts;", len(items), "queued;", (len(items) + 43) // 44, "batches"); print(out[0]["prompt"][:600])
