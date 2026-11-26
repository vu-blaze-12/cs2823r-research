"""Pilot 26 (PLAN.md): decompose the identity-cue effect. Built by exact text substitution on Pilot 19's named editor prompts
(document order unchanged). Arm 'noname': real name -> Pilot 20's invented name everywhere; source labels containing a token of the
real name -> 'a biographical dictionary' (as in Pilot 20); description kept. Arm 'nodesc': description removed from the question;
real name kept (only persons whose question shows a description)."""
import json, os, re, random
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
v2 = {r["qid"]: r for r in json.load(open(os.path.join(ROOT, "natural", "v2", "conflicts.json")))["records"]}
P19 = json.load(open(os.path.join(ROOT, "pilot19", "prompts_editor.json")))
P20 = {p["id"]: p["prompt"] for p in json.load(open(os.path.join(ROOT, "pilot20", "prompts.json")))}
out, skipped = [], []
for p in P19:
    q, side = p["qid"], p["id"].split("-")[2]; r = v2[q]; label = r["label"]; desc = r.get("description") or ""
    shown = bool(desc) and not re.search(r"\d{3,4}", desc)
    fn = re.search(r"records about (.+?)\. They kept", P20[f"p20-{q}-{side}-anon"]).group(1)
    s = p["prompt"]
    # noname
    t = s; toks = [x for x in re.split(r"[\s,.()\-]+", label) if len(x) >= 3]
    lines = []
    for line in t.split("\n"):
        m = re.match(r'^(\[\d+\] Source: )(.+?)(\. ".*)$', line)
        if m and any(k.lower() in m.group(2).lower() for k in toks): line = m.group(1) + "a biographical dictionary" + m.group(3)
        lines.append(line)
    t = "\n".join(lines).replace(label, fn)
    if label in t or (shown and any(k.lower() in desc.lower() for k in toks)): skipped.append((q, "noname-leak")); 
    else: out.append({"id": f"p26-{q}-{side}-noname", "qid": q, "prompt": t})
    # nodesc
    if shown:
        a = f"records about {label} ({desc})."; assert s.count(a) == 1, q
        out.append({"id": f"p26-{q}-{side}-nodesc", "qid": q, "prompt": s.replace(a, f"records about {label}.")})
json.dump(out, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
from collections import Counter
print(Counter(x["id"].split("-")[-1] for x in out), "skipped:", skipped)
items = [{"id": x["id"], "prompt": x["prompt"]} for x in out]; random.Random(26).shuffle(items)
for i in range(0, len(items), 44): json.dump(items[i:i + 44], open(os.path.join(HERE, f"todo_d_{i // 44:02d}.json"), "w"), indent=1, ensure_ascii=False)
print(len(items), "prompts;", (len(items) + 43) // 44, "batches")
